"""
HandMeHomes Stripe Routes
========================

Flask routes for Stripe integration including:
- Checkout session creation
- Subscription management
- Customer portal
- Webhook handling
"""

import os
import json
import logging
from datetime import datetime
from flask import Blueprint, request, jsonify, redirect, url_for, flash, render_template, session
from flask_login import current_user, login_required
from werkzeug.exceptions import BadRequest
from typing import Dict, Any, Optional

from services.stripe_service import get_stripe_service, HandMeHomesStripeService
from services.subscription_models import get_subscription_manager
from core.security import validate_csrf_token, generate_csrf_token

# Configure logging
logger = logging.getLogger(__name__)

# Create Blueprint
stripe_bp = Blueprint('stripe', __name__, url_prefix='/api/stripe')

# ============================================================================
# Checkout Session Routes
# ============================================================================

@stripe_bp.route('/create-checkout-session', methods=['POST'])
@login_required
def create_checkout_session():
    """Create a Stripe checkout session for subscription signup"""
    
    try:
        # Validate CSRF token
        csrf_token = request.form.get('csrf_token') or request.json.get('csrf_token')
        if not validate_csrf_token(csrf_token):
            return jsonify({
                'error': 'Invalid CSRF token',
                'code': 'CSRF_ERROR'
            }), 400
        
        # Get request data
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form.to_dict()
        
        tier_id = data.get('tier_id')
        if not tier_id:
            return jsonify({
                'error': 'tier_id is required',
                'code': 'MISSING_TIER_ID'
            }), 400
        
        # Validate tier_id
        stripe_service = get_stripe_service()
        tier = stripe_service.get_tier_by_id(tier_id)
        
        if not tier:
            return jsonify({
                'error': f'Invalid tier_id: {tier_id}',
                'code': 'INVALID_TIER_ID'
            }), 400
        
        if tier_id == 'free':
            return jsonify({
                'error': 'Cannot create checkout session for free tier',
                'code': 'FREE_TIER_ERROR'
            }), 400
        
        # Check if user already has an active subscription
        subscription_manager = get_subscription_manager()
        existing_subscription = subscription_manager.get_subscription_by_email(current_user.email)
        
        if existing_subscription and existing_subscription.is_active():
            return jsonify({
                'error': 'You already have an active subscription',
                'code': 'EXISTING_SUBSCRIPTION',
                'current_tier': existing_subscription.tier_id
            }), 400
        
        # Create or get Stripe customer
        customer = stripe_service.find_customer_by_email(current_user.email)
        if not customer:
            customer = stripe_service.create_customer(
                email=current_user.email,
                name=getattr(current_user, 'name', None) or current_user.email,
                metadata={
                    'user_id': getattr(current_user, 'id', current_user.email),
                    'platform': 'handmehomes'
                }
            )
        
        # Create checkout session
        try:
            # Build URLs
            success_url = url_for('stripe.checkout_success', _external=True) + '?session_id={CHECKOUT_SESSION_ID}'
            cancel_url = url_for('stripe.checkout_cancel', _external=True)
            
            # Optional trial period
            trial_days = data.get('trial_days')
            if trial_days:
                try:
                    trial_days = int(trial_days)
                    if trial_days <= 0 or trial_days > 30:
                        trial_days = None
                except (ValueError, TypeError):
                    trial_days = None
            
            checkout_session = stripe_service.create_checkout_session(
                tier_id=tier_id,
                customer_email=current_user.email,
                success_url=success_url,
                cancel_url=cancel_url,
                customer_id=customer.id,
                trial_period_days=trial_days
            )
            
            logger.info(f"Created checkout session {checkout_session.id} for user {current_user.email}")
            
            return jsonify({
                'checkout_session_id': checkout_session.id,
                'checkout_url': checkout_session.url,
                'tier_name': tier.name,
                'tier_price': float(tier.price),
                'trial_days': trial_days
            })
            
        except Exception as e:
            logger.error(f"Failed to create checkout session: {e}")
            return jsonify({
                'error': 'Failed to create checkout session',
                'code': 'CHECKOUT_SESSION_ERROR',
                'details': str(e)
            }), 500
    
    except Exception as e:
        logger.error(f"Checkout session creation error: {e}")
        return jsonify({
            'error': 'Internal server error',
            'code': 'INTERNAL_ERROR'
        }), 500

@stripe_bp.route('/checkout/success')
@login_required
def checkout_success():
    """Handle successful checkout"""
    
    session_id = request.args.get('session_id')
    if not session_id:
        flash('Invalid checkout session', 'error')
        return redirect(url_for('index'))
    
    try:
        stripe_service = get_stripe_service()
        
        # Retrieve the checkout session
        import stripe
        checkout_session = stripe.checkout.Session.retrieve(session_id)
        
        if checkout_session.payment_status == 'paid':
            # Get subscription details
            subscription = stripe.Subscription.retrieve(checkout_session.subscription)
            tier_id = subscription.metadata.get('tier_id')
            
            # Create local subscription record
            subscription_manager = get_subscription_manager()
            
            # Get or create customer record
            customer = subscription_manager.get_customer_by_email(current_user.email)
            if not customer:
                customer = subscription_manager.create_customer(
                    email=current_user.email,
                    name=getattr(current_user, 'name', None),
                    stripe_customer_id=checkout_session.customer
                )
            
            # Create subscription record
            tier = stripe_service.get_tier_by_id(tier_id)
            local_subscription = subscription_manager.create_subscription(
                customer_id=customer.id,
                customer_email=current_user.email,
                tier_id=tier_id,
                searches_quota=tier.searches_per_month,
                stripe_subscription_id=subscription.id,
                stripe_customer_id=checkout_session.customer
            )
            
            logger.info(f"Subscription created successfully for {current_user.email}")
            
            flash(f'Welcome to HandMeHomes {tier.name}! Your subscription is now active.', 'success')
            return render_template('stripe/checkout_success.html', 
                                 tier=tier, 
                                 subscription=local_subscription)
        else:
            flash('Payment was not completed successfully', 'error')
            return redirect(url_for('pricing'))
    
    except Exception as e:
        logger.error(f"Checkout success handling error: {e}")
        flash('There was an error processing your subscription', 'error')
        return redirect(url_for('pricing'))

@stripe_bp.route('/checkout/cancel')
@login_required
def checkout_cancel():
    """Handle cancelled checkout"""
    
    flash('Checkout was cancelled', 'info')
    return render_template('stripe/checkout_cancel.html')

# ============================================================================
# Subscription Management Routes
# ============================================================================

@stripe_bp.route('/subscription/status')
@login_required
def subscription_status():
    """Get current subscription status"""
    
    try:
        subscription_manager = get_subscription_manager()
        subscription = subscription_manager.get_subscription_by_email(current_user.email)
        
        if not subscription:
            return jsonify({
                'has_subscription': False,
                'tier': 'free',
                'status': 'none'
            })
        
        stripe_service = get_stripe_service()
        tier = stripe_service.get_tier_by_id(subscription.tier_id)
        
        return jsonify({
            'has_subscription': True,
            'subscription_id': subscription.id,
            'tier': subscription.tier_id,
            'tier_name': tier.name if tier else subscription.tier_id,
            'status': subscription.status.value,
            'searches_used': subscription.searches_used,
            'searches_quota': subscription.searches_quota,
            'searches_remaining': subscription.get_remaining_searches(),
            'usage_percentage': subscription.get_usage_percentage(),
            'current_period_end': subscription.current_period_end.isoformat() if subscription.current_period_end else None,
            'cancel_at_period_end': subscription.cancel_at_period_end,
            'is_trial': subscription.is_trial(),
            'days_until_renewal': subscription.days_until_renewal()
        })
    
    except Exception as e:
        logger.error(f"Subscription status error: {e}")
        return jsonify({
            'error': 'Failed to get subscription status',
            'code': 'SUBSCRIPTION_STATUS_ERROR'
        }), 500

@stripe_bp.route('/subscription/cancel', methods=['POST'])
@login_required
def cancel_subscription():
    """Cancel user's subscription"""
    
    try:
        # Validate CSRF token
        csrf_token = request.form.get('csrf_token') or request.json.get('csrf_token')
        if not validate_csrf_token(csrf_token):
            return jsonify({
                'error': 'Invalid CSRF token',
                'code': 'CSRF_ERROR'
            }), 400
        
        subscription_manager = get_subscription_manager()
        subscription = subscription_manager.get_subscription_by_email(current_user.email)
        
        if not subscription:
            return jsonify({
                'error': 'No active subscription found',
                'code': 'NO_SUBSCRIPTION'
            }), 404
        
        # Get cancellation preference
        data = request.get_json() if request.is_json else request.form.to_dict()
        at_period_end = data.get('at_period_end', 'true').lower() == 'true'
        
        # Cancel in Stripe
        stripe_service = get_stripe_service()
        if subscription.stripe_subscription_id:
            stripe_service.cancel_subscription(subscription.stripe_subscription_id, at_period_end)
        
        # Update local subscription
        subscription_manager.cancel_subscription(subscription.id, at_period_end)
        
        logger.info(f"Subscription cancelled for {current_user.email}")
        
        message = ('Your subscription will be cancelled at the end of the current billing period' 
                  if at_period_end else 'Your subscription has been cancelled immediately')
        
        return jsonify({
            'success': True,
            'message': message,
            'cancelled_at_period_end': at_period_end
        })
    
    except Exception as e:
        logger.error(f"Subscription cancellation error: {e}")
        return jsonify({
            'error': 'Failed to cancel subscription',
            'code': 'CANCELLATION_ERROR'
        }), 500

@stripe_bp.route('/subscription/reactivate', methods=['POST'])
@login_required
def reactivate_subscription():
    """Reactivate a cancelled subscription"""
    
    try:
        # Validate CSRF token
        csrf_token = request.form.get('csrf_token') or request.json.get('csrf_token')
        if not validate_csrf_token(csrf_token):
            return jsonify({
                'error': 'Invalid CSRF token',
                'code': 'CSRF_ERROR'
            }), 400
        
        subscription_manager = get_subscription_manager()
        subscription = subscription_manager.get_subscription_by_email(current_user.email)
        
        if not subscription:
            return jsonify({
                'error': 'No subscription found',
                'code': 'NO_SUBSCRIPTION'
            }), 404
        
        if not subscription.cancel_at_period_end:
            return jsonify({
                'error': 'Subscription cannot be reactivated',
                'code': 'CANNOT_REACTIVATE'
            }), 400
        
        # Reactivate in Stripe
        stripe_service = get_stripe_service()
        if subscription.stripe_subscription_id:
            stripe_service.reactivate_subscription(subscription.stripe_subscription_id)
        
        # Update local subscription
        subscription_manager.update_subscription(subscription.id, 
                                               cancel_at_period_end=False,
                                               canceled_at=None)
        
        logger.info(f"Subscription reactivated for {current_user.email}")
        
        return jsonify({
            'success': True,
            'message': 'Your subscription has been reactivated'
        })
    
    except Exception as e:
        logger.error(f"Subscription reactivation error: {e}")
        return jsonify({
            'error': 'Failed to reactivate subscription',
            'code': 'REACTIVATION_ERROR'
        }), 500

# ============================================================================
# Customer Portal Route
# ============================================================================

@stripe_bp.route('/customer-portal', methods=['POST'])
@login_required
def customer_portal():
    """Redirect to Stripe customer portal"""
    
    try:
        # Validate CSRF token
        csrf_token = request.form.get('csrf_token') or request.json.get('csrf_token')
        if not validate_csrf_token(csrf_token):
            return jsonify({
                'error': 'Invalid CSRF token',
                'code': 'CSRF_ERROR'
            }), 400
        
        # Get customer's Stripe customer ID
        subscription_manager = get_subscription_manager()
        subscription = subscription_manager.get_subscription_by_email(current_user.email)
        
        if not subscription or not subscription.stripe_customer_id:
            return jsonify({
                'error': 'No subscription found',
                'code': 'NO_SUBSCRIPTION'
            }), 404
        
        # Create customer portal session
        stripe_service = get_stripe_service()
        return_url = url_for('index', _external=True)
        
        portal_session = stripe_service.create_customer_portal_session(
            subscription.stripe_customer_id,
            return_url
        )
        
        return jsonify({
            'url': portal_session.url
        })
    
    except Exception as e:
        logger.error(f"Customer portal error: {e}")
        return jsonify({
            'error': 'Failed to create customer portal session',
            'code': 'PORTAL_ERROR'
        }), 500

# ============================================================================
# Webhook Route
# ============================================================================

@stripe_bp.route('/webhook', methods=['POST'])
def stripe_webhook():
    """Handle Stripe webhooks"""
    
    payload = request.get_data(as_text=True)
    sig_header = request.headers.get('Stripe-Signature')
    
    try:
        stripe_service = get_stripe_service()
        event = stripe_service.construct_webhook_event(payload, sig_header)
        
        # Handle the event
        result = stripe_service.handle_webhook_event(event)
        
        # Additional handling for specific events
        if event['type'] == 'customer.subscription.created':
            # Subscription created - update local records
            subscription_data = event['data']['object']
            _handle_subscription_created_webhook(subscription_data)
        
        elif event['type'] == 'customer.subscription.updated':
            # Subscription updated - sync with local records
            subscription_data = event['data']['object']
            _handle_subscription_updated_webhook(subscription_data)
        
        elif event['type'] == 'customer.subscription.deleted':
            # Subscription deleted - update local records
            subscription_data = event['data']['object']
            _handle_subscription_deleted_webhook(subscription_data)
        
        elif event['type'] == 'invoice.payment_succeeded':
            # Payment succeeded - reset usage if needed
            invoice_data = event['data']['object']
            _handle_payment_succeeded_webhook(invoice_data)
        
        elif event['type'] == 'invoice.payment_failed':
            # Payment failed - handle gracefully
            invoice_data = event['data']['object']
            _handle_payment_failed_webhook(invoice_data)
        
        logger.info(f"Webhook {event['type']} handled successfully")
        
        return jsonify({
            'status': 'success',
            'event_type': event['type'],
            'result': result
        })
    
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return jsonify({
            'error': 'Webhook handling failed',
            'code': 'WEBHOOK_ERROR'
        }), 400

# ============================================================================
# Webhook Helper Functions
# ============================================================================

def _handle_subscription_created_webhook(subscription_data: Dict[str, Any]):
    """Handle subscription created webhook"""
    try:
        subscription_manager = get_subscription_manager()
        stripe_service = get_stripe_service()
        
        # Extract subscription details
        stripe_subscription_id = subscription_data['id']
        stripe_customer_id = subscription_data['customer']
        
        # Get customer from Stripe
        customer = stripe_service.get_customer(stripe_customer_id)
        if not customer:
            logger.error(f"Customer not found for subscription {stripe_subscription_id}")
            return
        
        # Get tier information from price
        price_id = subscription_data['items']['data'][0]['price']['id']
        tier = stripe_service.get_subscription_tier_from_price_id(price_id)
        
        if not tier:
            logger.error(f"Tier not found for price {price_id}")
            return
        
        # Create or update local subscription
        existing_subscription = subscription_manager.get_subscription_by_email(customer.email)
        
        if not existing_subscription:
            # Create new subscription
            local_customer = subscription_manager.get_customer_by_email(customer.email)
            if not local_customer:
                local_customer = subscription_manager.create_customer(
                    email=customer.email,
                    name=customer.name,
                    stripe_customer_id=stripe_customer_id
                )
            
            subscription_manager.create_subscription(
                customer_id=local_customer.id,
                customer_email=customer.email,
                tier_id=tier.id,
                searches_quota=tier.searches_per_month,
                stripe_subscription_id=stripe_subscription_id,
                stripe_customer_id=stripe_customer_id
            )
        
        logger.info(f"Subscription created webhook handled for {customer.email}")
        
    except Exception as e:
        logger.error(f"Error handling subscription created webhook: {e}")

def _handle_subscription_updated_webhook(subscription_data: Dict[str, Any]):
    """Handle subscription updated webhook"""
    try:
        subscription_manager = get_subscription_manager()
        
        stripe_subscription_id = subscription_data['id']
        status = subscription_data['status']
        
        # Find local subscription
        subscriptions = subscription_manager._load_json_file(
            subscription_manager.subscriptions_file,
            subscription_manager.subscriptions_lock
        )
        
        for sub_id, sub_data in subscriptions.items():
            if sub_data.get('stripe_subscription_id') == stripe_subscription_id:
                # Update subscription status
                subscription_manager.update_subscription(
                    sub_id,
                    status=status,
                    cancel_at_period_end=subscription_data.get('cancel_at_period_end', False)
                )
                break
        
        logger.info(f"Subscription updated webhook handled for {stripe_subscription_id}")
        
    except Exception as e:
        logger.error(f"Error handling subscription updated webhook: {e}")

def _handle_subscription_deleted_webhook(subscription_data: Dict[str, Any]):
    """Handle subscription deleted webhook"""
    try:
        subscription_manager = get_subscription_manager()
        
        stripe_subscription_id = subscription_data['id']
        
        # Find and cancel local subscription
        subscriptions = subscription_manager._load_json_file(
            subscription_manager.subscriptions_file,
            subscription_manager.subscriptions_lock
        )
        
        for sub_id, sub_data in subscriptions.items():
            if sub_data.get('stripe_subscription_id') == stripe_subscription_id:
                subscription_manager.cancel_subscription(sub_id, at_period_end=False)
                break
        
        logger.info(f"Subscription deleted webhook handled for {stripe_subscription_id}")
        
    except Exception as e:
        logger.error(f"Error handling subscription deleted webhook: {e}")

def _handle_payment_succeeded_webhook(invoice_data: Dict[str, Any]):
    """Handle payment succeeded webhook"""
    try:
        subscription_manager = get_subscription_manager()
        
        subscription_id = invoice_data.get('subscription')
        if not subscription_id:
            return
        
        # Find local subscription and reset usage if it's a recurring payment
        subscriptions = subscription_manager._load_json_file(
            subscription_manager.subscriptions_file,
            subscription_manager.subscriptions_lock
        )
        
        for sub_id, sub_data in subscriptions.items():
            if sub_data.get('stripe_subscription_id') == subscription_id:
                # Reset usage for new billing period
                subscription_manager.reset_usage(sub_id)
                break
        
        logger.info(f"Payment succeeded webhook handled for subscription {subscription_id}")
        
    except Exception as e:
        logger.error(f"Error handling payment succeeded webhook: {e}")

def _handle_payment_failed_webhook(invoice_data: Dict[str, Any]):
    """Handle payment failed webhook"""
    try:
        subscription_id = invoice_data.get('subscription')
        if not subscription_id:
            return
        
        # Log payment failure for monitoring
        logger.warning(f"Payment failed for subscription {subscription_id}")
        
        # You might want to send an email notification here
        # or update subscription status to past_due
        
    except Exception as e:
        logger.error(f"Error handling payment failed webhook: {e}")

# ============================================================================
# Utility Routes
# ============================================================================

@stripe_bp.route('/tiers')
def get_tiers():
    """Get all subscription tiers"""
    
    try:
        stripe_service = get_stripe_service()
        tiers = stripe_service.get_subscription_tiers()
        
        return jsonify({
            'tiers': {
                tier_id: {
                    'id': tier.id,
                    'name': tier.name,
                    'price': float(tier.price),
                    'currency': tier.currency,
                    'interval': tier.interval,
                    'searches_per_month': tier.searches_per_month,
                    'features': tier.features,
                    'description': tier.description,
                    'popular': tier.popular
                }
                for tier_id, tier in tiers.items()
            }
        })
    
    except Exception as e:
        logger.error(f"Error getting tiers: {e}")
        return jsonify({
            'error': 'Failed to get subscription tiers',
            'code': 'TIERS_ERROR'
        }), 500 