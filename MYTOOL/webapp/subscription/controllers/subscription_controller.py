"""
Subscription Controller
======================

Flask controller for subscription management routes including plan selection,
upgrades, downgrades, and cancellations.
"""

from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash, session
from flask_login import login_required, current_user
from typing import Dict, Any
import logging
from datetime import datetime

from ..models import db
from ..models.user import User
from ..models.subscription import Subscription
from ..models.plan import SubscriptionPlan
from ..services.stripe_service import stripe_service
from ..services.billing_service import billing_service
from ..services.feature_gate import feature_gate_service
from .. import SUBSCRIPTION_TIERS, get_tier_info, get_upgrade_path, calculate_tier_value

# Configure logging
logger = logging.getLogger(__name__)

# Create blueprint
subscription_bp = Blueprint('subscription', __name__, url_prefix='/subscription')


# ============================================================================
# Plan Selection and Pricing
# ============================================================================

@subscription_bp.route('/plans')
def plans():
    """Display subscription plans and pricing"""
    try:
        # Get all public plans
        plans = SubscriptionPlan.get_public_plans()
        
        # If no plans in database, use configuration
        if not plans:
            plans_data = []
            for tier_id, tier_info in SUBSCRIPTION_TIERS.items():
                tier_info['tier_id'] = tier_id
                tier_info['value_analysis'] = calculate_tier_value(tier_id)
                plans_data.append(tier_info)
        else:
            plans_data = [plan.to_dict() for plan in plans]
        
        # Get user's current tier and upgrade path
        current_tier = None
        upgrade_recommendations = None
        
        if current_user.is_authenticated:
            current_tier = current_user.subscription_tier
            upgrade_recommendations = get_upgrade_path(current_tier)
        
        return render_template('subscription/plans.html',
                             plans=plans_data,
                             current_tier=current_tier,
                             upgrade_recommendations=upgrade_recommendations,
                             stripe_publishable_key=stripe_service.get_publishable_key())
        
    except Exception as e:
        logger.error(f"❌ Error displaying plans: {e}")
        flash('Error loading subscription plans. Please try again.', 'error')
        return redirect(url_for('dashboard'))


@subscription_bp.route('/compare')
def compare_plans():
    """Display detailed plan comparison"""
    try:
        # Get all plans with detailed features
        plans = []
        
        for tier_id, tier_info in SUBSCRIPTION_TIERS.items():
            plan_data = tier_info.copy()
            plan_data['tier_id'] = tier_id
            plan_data['value_analysis'] = calculate_tier_value(tier_id)
            
            # Get detailed features
            detailed_features = []
            for feature in tier_info['features']:
                if feature == 'all_features':
                    detailed_features.append({
                        'name': 'All Features',
                        'description': 'Complete access to all property analysis features',
                        'included': True
                    })
                else:
                    from .. import FEATURE_DEFINITIONS
                    feature_info = FEATURE_DEFINITIONS.get(feature, {
                        'name': feature.replace('_', ' ').title(),
                        'description': f'{feature.replace("_", " ").title()} feature'
                    })
                    feature_info['included'] = True
                    detailed_features.append(feature_info)
            
            plan_data['detailed_features'] = detailed_features
            plans.append(plan_data)
        
        return render_template('subscription/compare.html', plans=plans)
        
    except Exception as e:
        logger.error(f"❌ Error displaying plan comparison: {e}")
        flash('Error loading plan comparison. Please try again.', 'error')
        return redirect(url_for('subscription.plans'))


# ============================================================================
# Subscription Management
# ============================================================================

@subscription_bp.route('/dashboard')
@login_required
def dashboard():
    """User subscription dashboard"""
    try:
        # Get user's subscription information
        subscription = Subscription.get_user_subscription(current_user.id)
        tier_info = get_tier_info(current_user.subscription_tier)
        
        # Get usage information
        from ..services.usage_service import usage_service
        usage_summary = usage_service.get_user_quota_summary(current_user)
        
        # Get billing information
        invoices = []
        if subscription and subscription.stripe_subscription_id:
            try:
                invoices = stripe_service.list_invoices(current_user.stripe_customer_id, limit=5)
            except Exception as e:
                logger.warning(f"⚠️ Could not load invoices for user {current_user.id}: {e}")
        
        # Get upgrade opportunities
        upgrade_path = get_upgrade_path(current_user.subscription_tier)
        conversion_opportunities = feature_gate_service.get_conversion_opportunities(current_user)
        
        # Calculate subscription value
        tier_value = calculate_tier_value(current_user.subscription_tier)
        
        return render_template('subscription/dashboard.html',
                             subscription=subscription.to_dict() if subscription else None,
                             tier_info=tier_info,
                             usage_summary=usage_summary,
                             invoices=[{
                                 'id': inv.id,
                                 'amount': inv.amount_due / 100,
                                 'status': inv.status,
                                 'created': datetime.fromtimestamp(inv.created).isoformat(),
                                 'due_date': datetime.fromtimestamp(inv.due_date).isoformat() if inv.due_date else None
                             } for inv in invoices],
                             upgrade_path=upgrade_path,
                             conversion_opportunities=conversion_opportunities,
                             tier_value=tier_value)
        
    except Exception as e:
        logger.error(f"❌ Error loading subscription dashboard for user {current_user.id}: {e}")
        flash('Error loading subscription dashboard. Please try again.', 'error')
        return redirect(url_for('dashboard'))


@subscription_bp.route('/upgrade/<plan_id>')
@login_required
def upgrade_to_plan(plan_id):
    """Start upgrade process to a specific plan"""
    try:
        # Validate plan
        if plan_id not in SUBSCRIPTION_TIERS:
            flash('Invalid subscription plan selected.', 'error')
            return redirect(url_for('subscription.plans'))
        
        target_tier = get_tier_info(plan_id)
        current_tier = get_tier_info(current_user.subscription_tier)
        
        # Check if this is actually an upgrade
        tier_order = ['free', 'starter', 'pro', 'enterprise']
        current_index = tier_order.index(current_user.subscription_tier)
        target_index = tier_order.index(plan_id)
        
        if target_index <= current_index:
            flash('You can only upgrade to a higher tier. Use the downgrade option if needed.', 'warning')
            return redirect(url_for('subscription.dashboard'))
        
        # Check if user needs to add payment method
        needs_payment_method = not current_user.stripe_customer_id
        
        if current_user.stripe_customer_id:
            try:
                payment_methods = stripe_service.list_payment_methods(current_user.stripe_customer_id)
                needs_payment_method = len(payment_methods) == 0
            except Exception:
                needs_payment_method = True
        
        # Calculate upgrade costs
        price_difference = target_tier['price'] - current_tier['price']
        
        # Get current subscription for proration calculation
        current_subscription = Subscription.get_user_subscription(current_user.id)
        proration_amount = 0
        
        if current_subscription:
            proration_amount = float(current_subscription.prorate_upgrade(target_tier['price']))
        
        return render_template('subscription/upgrade.html',
                             current_tier=current_tier,
                             target_tier=target_tier,
                             target_plan_id=plan_id,
                             price_difference=price_difference,
                             proration_amount=proration_amount,
                             needs_payment_method=needs_payment_method,
                             stripe_publishable_key=stripe_service.get_publishable_key())
        
    except Exception as e:
        logger.error(f"❌ Error initiating upgrade for user {current_user.id} to {plan_id}: {e}")
        flash('Error starting upgrade process. Please try again.', 'error')
        return redirect(url_for('subscription.plans'))


@subscription_bp.route('/process-upgrade', methods=['POST'])
@login_required
def process_upgrade():
    """Process subscription upgrade"""
    try:
        data = request.get_json()
        plan_id = data.get('plan_id')
        payment_method_id = data.get('payment_method_id')
        
        if not plan_id or plan_id not in SUBSCRIPTION_TIERS:
            return jsonify({'success': False, 'message': 'Invalid plan selected'})
        
        # Ensure user has Stripe customer
        if not current_user.stripe_customer_id:
            if not payment_method_id:
                return jsonify({'success': False, 'message': 'Payment method required'})
            
            # Create Stripe customer
            customer = stripe_service.create_customer(current_user, payment_method_id)
            current_user.stripe_customer_id = customer.id
            db.session.commit()
        
        # Process the upgrade
        result = billing_service.handle_subscription_upgrade(
            user=current_user,
            new_plan_id=plan_id,
            proration=True
        )
        
        if result['success']:
            flash(f'Successfully upgraded to {plan_id.title()} plan!', 'success')
            
            # Track conversion
            session['upgrade_conversion'] = {
                'from_tier': result['old_plan'],
                'to_tier': plan_id,
                'timestamp': datetime.utcnow().isoformat()
            }
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"❌ Error processing upgrade for user {current_user.id}: {e}")
        return jsonify({'success': False, 'message': 'Error processing upgrade. Please try again.'})


@subscription_bp.route('/downgrade/<plan_id>')
@login_required
def downgrade_to_plan(plan_id):
    """Start downgrade process to a specific plan"""
    try:
        # Validate plan
        if plan_id not in SUBSCRIPTION_TIERS:
            flash('Invalid subscription plan selected.', 'error')
            return redirect(url_for('subscription.dashboard'))
        
        target_tier = get_tier_info(plan_id)
        current_tier = get_tier_info(current_user.subscription_tier)
        
        # Check if this is actually a downgrade
        tier_order = ['free', 'starter', 'pro', 'enterprise']
        current_index = tier_order.index(current_user.subscription_tier)
        target_index = tier_order.index(plan_id)
        
        if target_index >= current_index:
            flash('You can only downgrade to a lower tier. Use the upgrade option if needed.', 'warning')
            return redirect(url_for('subscription.dashboard'))
        
        # Get current subscription
        current_subscription = Subscription.get_user_subscription(current_user.id)
        
        # Calculate what user will lose
        current_features = current_tier['features']
        target_features = target_tier['features']
        
        lost_features = []
        if 'all_features' not in target_features:
            lost_features = [f for f in current_features if f not in target_features and f != 'all_features']
        
        # Calculate usage impact
        search_reduction = current_tier['searches_per_month'] - target_tier['searches_per_month']
        
        return render_template('subscription/downgrade.html',
                             current_tier=current_tier,
                             target_tier=target_tier,
                             target_plan_id=plan_id,
                             current_subscription=current_subscription.to_dict() if current_subscription else None,
                             lost_features=lost_features,
                             search_reduction=search_reduction)
        
    except Exception as e:
        logger.error(f"❌ Error initiating downgrade for user {current_user.id} to {plan_id}: {e}")
        flash('Error starting downgrade process. Please try again.', 'error')
        return redirect(url_for('subscription.dashboard'))


@subscription_bp.route('/process-downgrade', methods=['POST'])
@login_required
def process_downgrade():
    """Process subscription downgrade"""
    try:
        data = request.get_json()
        plan_id = data.get('plan_id')
        immediate = data.get('immediate', False)
        
        if not plan_id or plan_id not in SUBSCRIPTION_TIERS:
            return jsonify({'success': False, 'message': 'Invalid plan selected'})
        
        # Process the downgrade
        result = billing_service.handle_subscription_downgrade(
            user=current_user,
            new_plan_id=plan_id,
            at_period_end=not immediate
        )
        
        if result['success']:
            if immediate:
                flash(f'Successfully downgraded to {plan_id.title()} plan!', 'success')
            else:
                flash(f'Downgrade to {plan_id.title()} plan scheduled for end of current period.', 'info')
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"❌ Error processing downgrade for user {current_user.id}: {e}")
        return jsonify({'success': False, 'message': 'Error processing downgrade. Please try again.'})


@subscription_bp.route('/cancel')
@login_required
def cancel_subscription():
    """Show subscription cancellation page"""
    try:
        current_subscription = Subscription.get_user_subscription(current_user.id)
        
        if not current_subscription or current_subscription.plan_id == 'free':
            flash('You do not have an active paid subscription to cancel.', 'info')
            return redirect(url_for('subscription.dashboard'))
        
        # Get retention offers (simplified)
        retention_offers = [
            {
                'type': 'discount',
                'title': '50% Off Next 3 Months',
                'description': 'Keep your current plan at half price',
                'value': current_subscription.unit_amount * 3 * 0.5
            },
            {
                'type': 'pause',
                'title': 'Pause Your Subscription',
                'description': 'Take a break and reactivate anytime',
                'value': 0
            }
        ]
        
        return render_template('subscription/cancel.html',
                             subscription=current_subscription.to_dict(),
                             retention_offers=retention_offers)
        
    except Exception as e:
        logger.error(f"❌ Error loading cancellation page for user {current_user.id}: {e}")
        flash('Error loading cancellation page. Please try again.', 'error')
        return redirect(url_for('subscription.dashboard'))


@subscription_bp.route('/process-cancellation', methods=['POST'])
@login_required
def process_cancellation():
    """Process subscription cancellation"""
    try:
        data = request.get_json()
        immediate = data.get('immediate', False)
        reason = data.get('reason', 'User requested')
        
        # Process the cancellation
        result = billing_service.handle_subscription_cancellation(
            user=current_user,
            at_period_end=not immediate,
            reason=reason
        )
        
        if result['success']:
            if immediate:
                flash('Your subscription has been canceled immediately.', 'info')
            else:
                flash('Your subscription will be canceled at the end of the current billing period.', 'info')
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"❌ Error processing cancellation for user {current_user.id}: {e}")
        return jsonify({'success': False, 'message': 'Error processing cancellation. Please try again.'})


# ============================================================================
# Payment Method Management
# ============================================================================

@subscription_bp.route('/payment-methods')
@login_required
def payment_methods():
    """Manage payment methods"""
    try:
        payment_methods = []
        
        if current_user.stripe_customer_id:
            try:
                stripe_payment_methods = stripe_service.list_payment_methods(current_user.stripe_customer_id)
                payment_methods = [
                    {
                        'id': pm.id,
                        'type': pm.type,
                        'card': pm.card if pm.type == 'card' else None,
                        'created': datetime.fromtimestamp(pm.created).isoformat()
                    }
                    for pm in stripe_payment_methods
                ]
            except Exception as e:
                logger.warning(f"⚠️ Could not load payment methods for user {current_user.id}: {e}")
        
        return render_template('subscription/payment_methods.html',
                             payment_methods=payment_methods,
                             stripe_publishable_key=stripe_service.get_publishable_key())
        
    except Exception as e:
        logger.error(f"❌ Error loading payment methods for user {current_user.id}: {e}")
        flash('Error loading payment methods. Please try again.', 'error')
        return redirect(url_for('subscription.dashboard'))


@subscription_bp.route('/add-payment-method', methods=['POST'])
@login_required
def add_payment_method():
    """Add new payment method"""
    try:
        data = request.get_json()
        payment_method_id = data.get('payment_method_id')
        
        if not payment_method_id:
            return jsonify({'success': False, 'message': 'Payment method ID required'})
        
        # Ensure user has Stripe customer
        if not current_user.stripe_customer_id:
            customer = stripe_service.create_customer(current_user)
            current_user.stripe_customer_id = customer.id
            db.session.commit()
        
        # Attach payment method
        payment_method = stripe_service.attach_payment_method(
            payment_method_id=payment_method_id,
            customer_id=current_user.stripe_customer_id
        )
        
        # Set as default if it's the first payment method
        existing_methods = stripe_service.list_payment_methods(current_user.stripe_customer_id)
        if len(existing_methods) == 1:
            stripe_service.set_default_payment_method(
                customer_id=current_user.stripe_customer_id,
                payment_method_id=payment_method_id
            )
        
        return jsonify({
            'success': True,
            'message': 'Payment method added successfully',
            'payment_method_id': payment_method_id
        })
        
    except Exception as e:
        logger.error(f"❌ Error adding payment method for user {current_user.id}: {e}")
        return jsonify({'success': False, 'message': 'Error adding payment method. Please try again.'})


@subscription_bp.route('/remove-payment-method', methods=['POST'])
@login_required
def remove_payment_method():
    """Remove payment method"""
    try:
        data = request.get_json()
        payment_method_id = data.get('payment_method_id')
        
        if not payment_method_id:
            return jsonify({'success': False, 'message': 'Payment method ID required'})
        
        # Detach payment method
        stripe_service.detach_payment_method(payment_method_id)
        
        return jsonify({
            'success': True,
            'message': 'Payment method removed successfully'
        })
        
    except Exception as e:
        logger.error(f"❌ Error removing payment method for user {current_user.id}: {e}")
        return jsonify({'success': False, 'message': 'Error removing payment method. Please try again.'})


# ============================================================================
# Usage and Analytics
# ============================================================================

@subscription_bp.route('/usage')
@login_required
def usage_analytics():
    """Display user usage analytics"""
    try:
        from ..services.usage_service import usage_service
        
        # Get usage analytics
        usage_data = usage_service.get_usage_analytics(current_user, period_days=30)
        
        # Get quota information
        quota_summary = usage_service.get_user_quota_summary(current_user)
        
        return render_template('subscription/usage.html',
                             usage_data=usage_data,
                             quota_summary=quota_summary)
        
    except Exception as e:
        logger.error(f"❌ Error loading usage analytics for user {current_user.id}: {e}")
        flash('Error loading usage analytics. Please try again.', 'error')
        return redirect(url_for('subscription.dashboard'))


# ============================================================================
# Utility Routes
# ============================================================================

@subscription_bp.route('/setup-intent', methods=['POST'])
@login_required
def create_setup_intent():
    """Create setup intent for payment method collection"""
    try:
        # Ensure user has Stripe customer
        if not current_user.stripe_customer_id:
            customer = stripe_service.create_customer(current_user)
            current_user.stripe_customer_id = customer.id
            db.session.commit()
        
        # Create setup intent
        setup_intent = stripe_service.create_setup_intent(current_user.stripe_customer_id)
        
        return jsonify({
            'success': True,
            'client_secret': setup_intent.client_secret
        })
        
    except Exception as e:
        logger.error(f"❌ Error creating setup intent for user {current_user.id}: {e}")
        return jsonify({'success': False, 'message': 'Error setting up payment. Please try again.'})


@subscription_bp.route('/feature-check/<feature>')
@login_required
def check_feature_access(feature):
    """Check if user can access a specific feature"""
    try:
        has_access = feature_gate_service.can_access_feature(current_user, feature)
        
        if not has_access:
            # Generate upgrade prompt
            upgrade_prompt = feature_gate_service.generate_upgrade_prompt(
                user=current_user,
                feature=feature,
                context={'source': 'feature_check'}
            )
            
            # Track the denied access
            feature_gate_service.track_feature_access(
                user=current_user,
                feature=feature,
                access_granted=False,
                context={'source': 'feature_check'}
            )
            
            return jsonify({
                'has_access': False,
                'upgrade_prompt': upgrade_prompt
            })
        
        # Track successful access
        feature_gate_service.track_feature_access(
            user=current_user,
            feature=feature,
            access_granted=True,
            context={'source': 'feature_check'}
        )
        
        return jsonify({'has_access': True})
        
    except Exception as e:
        logger.error(f"❌ Error checking feature access for user {current_user.id}, feature {feature}: {e}")
        return jsonify({'has_access': False, 'error': 'Error checking feature access'})


# ============================================================================
# Error Handlers
# ============================================================================

@subscription_bp.errorhandler(404)
def not_found(error):
    """Handle 404 errors in subscription routes"""
    return render_template('subscription/404.html'), 404


@subscription_bp.errorhandler(500)
def internal_error(error):
    """Handle 500 errors in subscription routes"""
    logger.error(f"❌ Internal error in subscription routes: {error}")
    return render_template('subscription/500.html'), 500
