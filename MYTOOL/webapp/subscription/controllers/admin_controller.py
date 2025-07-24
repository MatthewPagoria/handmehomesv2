"""
Admin Controller
================

Administrative interface for subscription system management,
analytics, and business intelligence.
"""

from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash
from flask_login import login_required, current_user
from functools import wraps
import logging
from datetime import datetime, timedelta
from typing import Dict, Any

from ..models import db
from ..models.user import User
from ..models.subscription import Subscription, SubscriptionStatus
from ..models.billing import Invoice, InvoiceStatus
from ..models.usage import UsageRecord
from ..models.analytics import AnalyticsData, RevenueMetrics
from ..models.organization import Organization
from ..services.stripe_service import stripe_service
from ..services.billing_service import billing_service
from ..services.usage_service import usage_service
from ..services.analytics_service import analytics_service
from ..services.feature_gate import feature_gate_service
from .. import SUBSCRIPTION_TIERS

# Configure logging
logger = logging.getLogger(__name__)

# Create blueprint
admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


# ============================================================================
# Admin Authentication
# ============================================================================

def admin_required(f):
    """Decorator to require admin authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('Admin access required.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


# ============================================================================
# Dashboard and Overview
# ============================================================================

@admin_bp.route('/')
@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    """Admin dashboard with key metrics and insights"""
    try:
        # Generate executive dashboard
        dashboard_data = analytics_service.generate_executive_dashboard()
        
        # Get recent activity
        recent_subscriptions = Subscription.query.order_by(
            Subscription.created_at.desc()
        ).limit(10).all()
        
        recent_users = User.query.order_by(
            User.created_at.desc()
        ).limit(10).all()
        
        # Get system health metrics
        system_health = {
            'total_users': User.query.count(),
            'active_subscriptions': Subscription.query.filter_by(
                status=SubscriptionStatus.ACTIVE
            ).count(),
            'monthly_usage': UsageRecord.query.filter(
                UsageRecord.timestamp >= datetime.utcnow().replace(day=1)
            ).count(),
            'pending_invoices': Invoice.query.filter_by(
                status=InvoiceStatus.OPEN
            ).count()
        }
        
        return render_template('admin/dashboard.html',
                             dashboard_data=dashboard_data,
                             recent_subscriptions=[sub.to_dict() for sub in recent_subscriptions],
                             recent_users=[{
                                 'id': user.id,
                                 'email': user.email,
                                 'tier': user.subscription_tier,
                                 'created_at': user.created_at.isoformat()
                             } for user in recent_users],
                             system_health=system_health)
        
    except Exception as e:
        logger.error(f"❌ Error loading admin dashboard: {e}")
        flash('Error loading dashboard. Please try again.', 'error')
        return render_template('admin/error.html', error=str(e))


# ============================================================================
# User Management
# ============================================================================

@admin_bp.route('/users')
@login_required
@admin_required
def users():
    """User management interface"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        search = request.args.get('search', '')
        tier_filter = request.args.get('tier', '')
        status_filter = request.args.get('status', '')
        
        # Build query
        query = User.query
        
        if search:
            query = query.filter(
                db.or_(
                    User.email.contains(search),
                    User.name.contains(search)
                )
            )
        
        if tier_filter:
            query = query.filter_by(subscription_tier=tier_filter)
        
        if status_filter:
            query = query.filter_by(subscription_status=status_filter)
        
        # Paginate results
        users = query.order_by(User.created_at.desc()).paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        # Get user statistics
        user_stats = {
            'total': User.query.count(),
            'by_tier': {
                tier: User.query.filter_by(subscription_tier=tier).count()
                for tier in SUBSCRIPTION_TIERS.keys()
            },
            'new_this_month': User.query.filter(
                User.created_at >= datetime.utcnow().replace(day=1)
            ).count()
        }
        
        return render_template('admin/users.html',
                             users=users,
                             user_stats=user_stats,
                             search=search,
                             tier_filter=tier_filter,
                             status_filter=status_filter,
                             tiers=SUBSCRIPTION_TIERS)
        
    except Exception as e:
        logger.error(f"❌ Error loading users page: {e}")
        flash('Error loading users. Please try again.', 'error')
        return redirect(url_for('admin.dashboard'))


@admin_bp.route('/users/<int:user_id>')
@login_required
@admin_required
def user_detail(user_id):
    """Detailed user information"""
    try:
        user = User.query.get_or_404(user_id)
        
        # Get user's subscription
        subscription = Subscription.get_user_subscription(user_id)
        
        # Get usage analytics
        usage_analytics = usage_service.get_usage_analytics(user, period_days=30)
        
        # Get behavior analysis
        behavior_analysis = analytics_service.analyze_user_behavior(user, days=30)
        
        # Get billing information
        invoices = []
        if user.stripe_customer_id:
            try:
                stripe_invoices = stripe_service.list_invoices(user.stripe_customer_id, limit=10)
                invoices = [
                    {
                        'id': inv.id,
                        'amount': inv.amount_due / 100,
                        'status': inv.status,
                        'created': datetime.fromtimestamp(inv.created).isoformat()
                    }
                    for inv in stripe_invoices
                ]
            except Exception as e:
                logger.warning(f"⚠️ Could not load invoices for user {user_id}: {e}")
        
        # Get LTV calculation
        ltv_data = billing_service.get_customer_lifetime_value(user)
        
        return render_template('admin/user_detail.html',
                             user=user,
                             subscription=subscription.to_dict() if subscription else None,
                             usage_analytics=usage_analytics,
                             behavior_analysis=behavior_analysis,
                             invoices=invoices,
                             ltv_data=ltv_data)
        
    except Exception as e:
        logger.error(f"❌ Error loading user detail for user {user_id}: {e}")
        flash('Error loading user details. Please try again.', 'error')
        return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/impersonate', methods=['POST'])
@login_required
@admin_required
def impersonate_user(user_id):
    """Impersonate a user for support purposes"""
    try:
        user = User.query.get_or_404(user_id)
        
        # Log the impersonation
        logger.info(f"🔍 Admin {current_user.id} impersonating user {user_id}")
        
        # TODO: Implement secure impersonation logic
        # This would typically involve creating a special session
        
        flash(f'Impersonating user: {user.email}', 'info')
        return redirect(url_for('dashboard'))
        
    except Exception as e:
        logger.error(f"❌ Error impersonating user {user_id}: {e}")
        flash('Error impersonating user. Please try again.', 'error')
        return redirect(url_for('admin.user_detail', user_id=user_id))


# ============================================================================
# Subscription Management
# ============================================================================

@admin_bp.route('/subscriptions')
@login_required
@admin_required
def subscriptions():
    """Subscription management interface"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        status_filter = request.args.get('status', '')
        plan_filter = request.args.get('plan', '')
        
        # Build query
        query = Subscription.query
        
        if status_filter:
            query = query.filter_by(status=SubscriptionStatus(status_filter))
        
        if plan_filter:
            query = query.filter_by(plan_id=plan_filter)
        
        # Paginate results
        subscriptions = query.order_by(Subscription.created_at.desc()).paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        # Get subscription statistics
        subscription_stats = {
            'total': Subscription.query.count(),
            'active': Subscription.query.filter_by(status=SubscriptionStatus.ACTIVE).count(),
            'canceled': Subscription.query.filter_by(status=SubscriptionStatus.CANCELED).count(),
            'past_due': Subscription.query.filter_by(status=SubscriptionStatus.PAST_DUE).count(),
            'by_plan': {
                plan: Subscription.query.filter_by(plan_id=plan).count()
                for plan in SUBSCRIPTION_TIERS.keys()
            }
        }
        
        return render_template('admin/subscriptions.html',
                             subscriptions=subscriptions,
                             subscription_stats=subscription_stats,
                             status_filter=status_filter,
                             plan_filter=plan_filter,
                             tiers=SUBSCRIPTION_TIERS,
                             statuses=SubscriptionStatus)
        
    except Exception as e:
        logger.error(f"❌ Error loading subscriptions page: {e}")
        flash('Error loading subscriptions. Please try again.', 'error')
        return redirect(url_for('admin.dashboard'))


@admin_bp.route('/subscriptions/<int:subscription_id>/cancel', methods=['POST'])
@login_required
@admin_required
def cancel_subscription(subscription_id):
    """Cancel a subscription (admin action)"""
    try:
        subscription = Subscription.query.get_or_404(subscription_id)
        user = subscription.user
        
        data = request.get_json()
        immediate = data.get('immediate', False)
        reason = data.get('reason', f'Admin cancellation by {current_user.email}')
        
        result = billing_service.handle_subscription_cancellation(
            user=user,
            at_period_end=not immediate,
            reason=reason
        )
        
        if result['success']:
            logger.info(f"🔧 Admin {current_user.id} canceled subscription {subscription_id}")
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"❌ Error canceling subscription {subscription_id}: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


# ============================================================================
# Revenue and Analytics
# ============================================================================

@admin_bp.route('/analytics')
@login_required
@admin_required
def analytics():
    """Analytics and reporting dashboard"""
    try:
        # Get date range from request
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        if start_date:
            start_date = datetime.fromisoformat(start_date)
        else:
            start_date = datetime.utcnow() - timedelta(days=30)
        
        if end_date:
            end_date = datetime.fromisoformat(end_date)
        else:
            end_date = datetime.utcnow()
        
        # Get revenue report
        revenue_report = billing_service.generate_revenue_report(start_date, end_date)
        
        # Get MRR data
        mrr_data = analytics_service.calculate_mrr()
        
        # Get churn analysis
        churn_data = analytics_service.calculate_churn_rate(start_date, end_date)
        
        # Get LTV:CAC ratio
        ltv_cac_data = analytics_service.calculate_ltv_cac_ratio()
        
        # Get usage report
        usage_report = usage_service.get_system_usage_report(start_date, end_date)
        
        return render_template('admin/analytics.html',
                             revenue_report=revenue_report,
                             mrr_data=mrr_data,
                             churn_data=churn_data,
                             ltv_cac_data=ltv_cac_data,
                             usage_report=usage_report,
                             start_date=start_date.isoformat(),
                             end_date=end_date.isoformat())
        
    except Exception as e:
        logger.error(f"❌ Error loading analytics page: {e}")
        flash('Error loading analytics. Please try again.', 'error')
        return redirect(url_for('admin.dashboard'))


@admin_bp.route('/analytics/cohorts')
@login_required
@admin_required
def cohort_analysis():
    """Cohort analysis page"""
    try:
        cohort_period = request.args.get('period', 'monthly')
        
        cohort_data = analytics_service.analyze_user_cohorts(cohort_period)
        
        return render_template('admin/cohorts.html',
                             cohort_data=cohort_data,
                             cohort_period=cohort_period)
        
    except Exception as e:
        logger.error(f"❌ Error loading cohort analysis: {e}")
        flash('Error loading cohort analysis. Please try again.', 'error')
        return redirect(url_for('admin.analytics'))


# ============================================================================
# Billing and Invoices
# ============================================================================

@admin_bp.route('/billing')
@login_required
@admin_required
def billing():
    """Billing management interface"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 50, type=int)
        status_filter = request.args.get('status', '')
        
        # Build query
        query = Invoice.query
        
        if status_filter:
            query = query.filter_by(status=InvoiceStatus(status_filter))
        
        # Paginate results
        invoices = query.order_by(Invoice.created_at.desc()).paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        # Get billing statistics
        billing_stats = {
            'total_invoices': Invoice.query.count(),
            'paid_invoices': Invoice.query.filter_by(status=InvoiceStatus.PAID).count(),
            'open_invoices': Invoice.query.filter_by(status=InvoiceStatus.OPEN).count(),
            'overdue_invoices': len(Invoice.get_overdue_invoices()),
            'total_revenue': db.session.query(db.func.sum(Invoice.amount_paid)).filter_by(
                status=InvoiceStatus.PAID
            ).scalar() or 0
        }
        
        return render_template('admin/billing.html',
                             invoices=invoices,
                             billing_stats=billing_stats,
                             status_filter=status_filter,
                             statuses=InvoiceStatus)
        
    except Exception as e:
        logger.error(f"❌ Error loading billing page: {e}")
        flash('Error loading billing information. Please try again.', 'error')
        return redirect(url_for('admin.dashboard'))


@admin_bp.route('/billing/process-failed-payments', methods=['POST'])
@login_required
@admin_required
def process_failed_payments():
    """Process failed payments (admin trigger)"""
    try:
        result = billing_service.process_failed_payments()
        
        logger.info(f"🔧 Admin {current_user.id} triggered failed payment processing")
        
        return jsonify({
            'success': True,
            'message': f'Processed {result["retry_attempted"]} failed payments',
            'result': result
        })
        
    except Exception as e:
        logger.error(f"❌ Error processing failed payments: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


# ============================================================================
# Usage Management
# ============================================================================

@admin_bp.route('/usage')
@login_required
@admin_required
def usage():
    """Usage monitoring and management"""
    try:
        # Get usage report
        start_date = datetime.utcnow() - timedelta(days=30)
        end_date = datetime.utcnow()
        
        usage_report = usage_service.get_system_usage_report(start_date, end_date)
        
        # Get quota utilization
        quota_report = usage_service.get_quota_utilization_report()
        
        # Get top users by usage
        top_users = db.session.query(
            UsageRecord.user_id,
            User.email,
            User.subscription_tier,
            db.func.count(UsageRecord.id).label('usage_count'),
            db.func.sum(UsageRecord.total_cost).label('total_cost')
        ).join(User).filter(
            UsageRecord.timestamp >= start_date
        ).group_by(
            UsageRecord.user_id, User.email, User.subscription_tier
        ).order_by(
            db.func.count(UsageRecord.id).desc()
        ).limit(20).all()
        
        return render_template('admin/usage.html',
                             usage_report=usage_report,
                             quota_report=quota_report,
                             top_users=[{
                                 'user_id': user.user_id,
                                 'email': user.email,
                                 'tier': user.subscription_tier,
                                 'usage_count': user.usage_count,
                                 'total_cost': float(user.total_cost)
                             } for user in top_users])
        
    except Exception as e:
        logger.error(f"❌ Error loading usage page: {e}")
        flash('Error loading usage information. Please try again.', 'error')
        return redirect(url_for('admin.dashboard'))


@admin_bp.route('/usage/reset-quotas', methods=['POST'])
@login_required
@admin_required
def reset_quotas():
    """Reset expired quotas (admin trigger)"""
    try:
        result = usage_service.reset_expired_quotas()
        
        logger.info(f"🔧 Admin {current_user.id} triggered quota reset")
        
        return jsonify({
            'success': True,
            'message': f'Reset {result["quotas_reset"]} quotas for {result["users_reset"]} users',
            'result': result
        })
        
    except Exception as e:
        logger.error(f"❌ Error resetting quotas: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


# ============================================================================
# System Management
# ============================================================================

@admin_bp.route('/system')
@login_required
@admin_required
def system():
    """System management and configuration"""
    try:
        # Get system health metrics
        system_info = {
            'database_health': 'healthy',  # TODO: Add actual health checks
            'stripe_connection': 'connected',
            'webhook_status': 'operational',
            'cache_status': 'operational',
            'background_jobs': 'running'
        }
        
        # Get configuration info
        config_info = {
            'subscription_tiers': len(SUBSCRIPTION_TIERS),
            'stripe_mode': 'test',  # Based on keys
            'webhook_endpoints': [
                '/webhooks/stripe',
                '/webhooks/stripe/test'
            ]
        }
        
        return render_template('admin/system.html',
                             system_info=system_info,
                             config_info=config_info)
        
    except Exception as e:
        logger.error(f"❌ Error loading system page: {e}")
        flash('Error loading system information. Please try again.', 'error')
        return redirect(url_for('admin.dashboard'))


# ============================================================================
# API Endpoints (for AJAX requests)
# ============================================================================

@admin_bp.route('/api/metrics/daily', methods=['GET'])
@login_required
@admin_required
def api_daily_metrics():
    """Get daily metrics for charts"""
    try:
        days = request.args.get('days', 30, type=int)
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)
        
        # Get daily metrics
        daily_metrics = []
        current_date = start_date
        
        while current_date <= end_date:
            next_date = current_date + timedelta(days=1)
            
            # Get metrics for this day
            new_users = User.query.filter(
                User.created_at >= current_date,
                User.created_at < next_date
            ).count()
            
            usage_count = UsageRecord.query.filter(
                UsageRecord.timestamp >= current_date,
                UsageRecord.timestamp < next_date
            ).count()
            
            daily_metrics.append({
                'date': current_date.isoformat(),
                'new_users': new_users,
                'usage_count': usage_count
            })
            
            current_date = next_date
        
        return jsonify({
            'success': True,
            'metrics': daily_metrics
        })
        
    except Exception as e:
        logger.error(f"❌ Error getting daily metrics: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


# ============================================================================
# Error Handlers
# ============================================================================

@admin_bp.errorhandler(403)
def forbidden(error):
    """Handle forbidden errors in admin routes"""
    return render_template('admin/403.html'), 403


@admin_bp.errorhandler(404)
def not_found(error):
    """Handle not found errors in admin routes"""
    return render_template('admin/404.html'), 404


@admin_bp.errorhandler(500)
def internal_error(error):
    """Handle internal errors in admin routes"""
    logger.error(f"❌ Internal error in admin routes: {error}")
    return render_template('admin/500.html'), 500
