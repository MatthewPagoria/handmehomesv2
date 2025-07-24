"""
API Controller
==============

RESTful API endpoints for subscription management, usage tracking,
and external integrations.
"""

from flask import Blueprint, request, jsonify, g
from flask_login import login_required, current_user
from functools import wraps
import os
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

from ..models import db
from ..models.user import User
from ..models.subscription import Subscription
from ..models.usage import UsageRecord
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
api_bp = Blueprint('api', __name__, url_prefix='/api/v1')


# ============================================================================
# API Authentication and Rate Limiting
# ============================================================================

def api_key_required(f):
    """Decorator to require API key authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Check for API key in headers
        api_key = request.headers.get('X-API-Key') or request.headers.get('Authorization', '').replace('Bearer ', '')
        
        if not api_key:
            return jsonify({'error': 'API key required'}), 401
        
        # Find organization by API key
        organization = Organization.get_by_api_key(api_key)
        
        if not organization:
            return jsonify({'error': 'Invalid API key'}), 401
        
        if not organization.is_active():
            return jsonify({'error': 'Organization suspended'}), 403
        
        # Store organization in request context
        g.organization = organization
        g.api_authenticated = True
        
        return f(*args, **kwargs)
    
    return decorated_function


def rate_limit_check():
    """Check API rate limits based on subscription tier"""
    if hasattr(g, 'organization'):
        # Organization API limits
        org = g.organization
        # TODO: Implement rate limiting logic
        pass
    elif current_user.is_authenticated:
        # User-based API limits
        tier = current_user.subscription_tier
        # TODO: Implement rate limiting logic
        pass


# ============================================================================
# Subscription Management API
# ============================================================================

@api_bp.route('/subscriptions', methods=['GET'])
@login_required
def get_subscriptions():
    """Get user's subscriptions"""
    try:
        subscriptions = Subscription.query.filter_by(user_id=current_user.id).all()
        
        return jsonify({
            'success': True,
            'subscriptions': [sub.to_dict() for sub in subscriptions]
        })
    
    except Exception as e:
        logger.error(f"❌ Error getting subscriptions for user {current_user.id}: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/subscriptions/<int:subscription_id>', methods=['GET'])
@login_required
def get_subscription(subscription_id):
    """Get specific subscription details"""
    try:
        subscription = Subscription.query.filter_by(
            id=subscription_id,
            user_id=current_user.id
        ).first()
        
        if not subscription:
            return jsonify({'success': False, 'error': 'Subscription not found'}), 404
        
        return jsonify({
            'success': True,
            'subscription': subscription.to_dict()
        })
    
    except Exception as e:
        logger.error(f"❌ Error getting subscription {subscription_id}: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/subscriptions/current', methods=['GET'])
@login_required
def get_current_subscription():
    """Get user's current active subscription"""
    try:
        subscription = Subscription.get_user_subscription(current_user.id)
        
        if not subscription:
            return jsonify({
                'success': True,
                'subscription': None,
                'tier': current_user.subscription_tier
            })
        
        return jsonify({
            'success': True,
            'subscription': subscription.to_dict(),
            'tier': current_user.subscription_tier
        })
    
    except Exception as e:
        logger.error(f"❌ Error getting current subscription for user {current_user.id}: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/subscriptions/upgrade', methods=['POST'])
@login_required
def upgrade_subscription():
    """Upgrade user's subscription"""
    try:
        data = request.get_json()
        plan_id = data.get('plan_id')
        payment_method_id = data.get('payment_method_id')
        
        if not plan_id or plan_id not in SUBSCRIPTION_TIERS:
            return jsonify({'success': False, 'error': 'Invalid plan_id'}), 400
        
        # Process upgrade
        result = billing_service.handle_subscription_upgrade(
            user=current_user,
            new_plan_id=plan_id,
            proration=data.get('proration', True)
        )
        
        return jsonify(result)
    
    except Exception as e:
        logger.error(f"❌ Error upgrading subscription for user {current_user.id}: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/subscriptions/cancel', methods=['POST'])
@login_required
def cancel_subscription():
    """Cancel user's subscription"""
    try:
        data = request.get_json()
        at_period_end = data.get('at_period_end', True)
        reason = data.get('reason', 'API cancellation')
        
        result = billing_service.handle_subscription_cancellation(
            user=current_user,
            at_period_end=at_period_end,
            reason=reason
        )
        
        return jsonify(result)
    
    except Exception as e:
        logger.error(f"❌ Error canceling subscription for user {current_user.id}: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


# ============================================================================
# Usage Tracking API
# ============================================================================

@api_bp.route('/usage/record', methods=['POST'])
@login_required
def record_usage():
    """Record a usage event"""
    try:
        data = request.get_json()
        usage_type = data.get('usage_type', 'property_analysis')
        quantity = data.get('quantity', 1)
        metadata = data.get('metadata', {})
        
        # Check quota before recording
        quota_check = usage_service.check_user_quota(current_user, usage_type, quantity)
        
        if not quota_check['allowed']:
            return jsonify({
                'success': False,
                'error': 'Quota exceeded',
                'quota_info': quota_check
            }), 403
        
        # Record the usage
        usage_record = usage_service.record_usage(
            user=current_user,
            usage_type=usage_type,
            quantity=quantity,
            metadata=metadata
        )
        
        return jsonify({
            'success': True,
            'usage_record': usage_record.to_dict(),
            'remaining_quota': quota_check['quota_available'] - quantity
        })
    
    except Exception as e:
        logger.error(f"❌ Error recording usage for user {current_user.id}: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/usage/quota', methods=['GET'])
@login_required
def get_usage_quota():
    """Get user's current usage and quota information"""
    try:
        quota_summary = usage_service.get_user_quota_summary(current_user)
        
        return jsonify({
            'success': True,
            'quota_summary': quota_summary
        })
    
    except Exception as e:
        logger.error(f"❌ Error getting usage quota for user {current_user.id}: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/usage/check', methods=['POST'])
@login_required
def check_usage_quota():
    """Check if user can perform a specific usage action"""
    try:
        data = request.get_json()
        usage_type = data.get('usage_type', 'property_analysis')
        quantity = data.get('quantity', 1)
        
        quota_check = usage_service.check_user_quota(current_user, usage_type, quantity)
        
        return jsonify({
            'success': True,
            'quota_check': quota_check
        })
    
    except Exception as e:
        logger.error(f"❌ Error checking usage quota for user {current_user.id}: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/usage/analytics', methods=['GET'])
@login_required
def get_usage_analytics():
    """Get user's usage analytics"""
    try:
        period_days = request.args.get('period_days', 30, type=int)
        
        analytics_data = usage_service.get_usage_analytics(current_user, period_days)
        
        return jsonify({
            'success': True,
            'analytics': analytics_data
        })
    
    except Exception as e:
        logger.error(f"❌ Error getting usage analytics for user {current_user.id}: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


# ============================================================================
# Feature Access API
# ============================================================================

@api_bp.route('/features/check/<feature>', methods=['GET'])
@login_required
def check_feature_access(feature):
    """Check if user can access a specific feature"""
    try:
        has_access = feature_gate_service.can_access_feature(current_user, feature)
        
        response_data = {
            'success': True,
            'feature': feature,
            'has_access': has_access,
            'user_tier': current_user.subscription_tier
        }
        
        if not has_access:
            # Generate upgrade prompt
            upgrade_prompt = feature_gate_service.generate_upgrade_prompt(
                user=current_user,
                feature=feature,
                context={'source': 'api_check'}
            )
            response_data['upgrade_prompt'] = upgrade_prompt
            
            # Track denied access
            feature_gate_service.track_feature_access(
                user=current_user,
                feature=feature,
                access_granted=False,
                context={'source': 'api_check'}
            )
        else:
            # Track successful access
            feature_gate_service.track_feature_access(
                user=current_user,
                feature=feature,
                access_granted=True,
                context={'source': 'api_check'}
            )
        
        return jsonify(response_data)
    
    except Exception as e:
        logger.error(f"❌ Error checking feature access for user {current_user.id}, feature {feature}: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/features/available', methods=['GET'])
@login_required
def get_available_features():
    """Get list of features available to user"""
    try:
        tier_info = SUBSCRIPTION_TIERS.get(current_user.subscription_tier, SUBSCRIPTION_TIERS['free'])
        
        available_features = []
        locked_features = []
        
        from .. import FEATURE_DEFINITIONS
        
        for feature_key, feature_info in FEATURE_DEFINITIONS.items():
            has_access = feature_gate_service.can_access_feature(current_user, feature_key)
            
            feature_data = {
                'key': feature_key,
                'name': feature_info['name'],
                'description': feature_info['description'],
                'category': feature_info['category']
            }
            
            if has_access:
                available_features.append(feature_data)
            else:
                locked_features.append(feature_data)
        
        return jsonify({
            'success': True,
            'user_tier': current_user.subscription_tier,
            'available_features': available_features,
            'locked_features': locked_features
        })
    
    except Exception as e:
        logger.error(f"❌ Error getting available features for user {current_user.id}: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


# ============================================================================
# Billing and Invoices API
# ============================================================================

@api_bp.route('/billing/invoices', methods=['GET'])
@login_required
def get_invoices():
    """Get user's invoices"""
    try:
        limit = request.args.get('limit', 10, type=int)
        
        if current_user.stripe_customer_id:
            stripe_invoices = stripe_service.list_invoices(current_user.stripe_customer_id, limit)
            
            invoices = [
                {
                    'id': inv.id,
                    'number': inv.number,
                    'amount_due': inv.amount_due / 100,
                    'amount_paid': inv.amount_paid / 100,
                    'status': inv.status,
                    'created': datetime.fromtimestamp(inv.created).isoformat(),
                    'due_date': datetime.fromtimestamp(inv.due_date).isoformat() if inv.due_date else None,
                    'pdf_url': inv.invoice_pdf
                }
                for inv in stripe_invoices
            ]
        else:
            invoices = []
        
        return jsonify({
            'success': True,
            'invoices': invoices
        })
    
    except Exception as e:
        logger.error(f"❌ Error getting invoices for user {current_user.id}: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/billing/payment-methods', methods=['GET'])
@login_required
def get_payment_methods():
    """Get user's payment methods"""
    try:
        payment_methods = []
        
        if current_user.stripe_customer_id:
            stripe_payment_methods = stripe_service.list_payment_methods(current_user.stripe_customer_id)
            
            payment_methods = [
                {
                    'id': pm.id,
                    'type': pm.type,
                    'card': {
                        'brand': pm.card.brand,
                        'last4': pm.card.last4,
                        'exp_month': pm.card.exp_month,
                        'exp_year': pm.card.exp_year
                    } if pm.type == 'card' else None,
                    'created': datetime.fromtimestamp(pm.created).isoformat()
                }
                for pm in stripe_payment_methods
            ]
        
        return jsonify({
            'success': True,
            'payment_methods': payment_methods
        })
    
    except Exception as e:
        logger.error(f"❌ Error getting payment methods for user {current_user.id}: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


# ============================================================================
# Analytics API (for Enterprise users)
# ============================================================================

@api_bp.route('/analytics/revenue', methods=['GET'])
@api_key_required
def get_revenue_analytics():
    """Get revenue analytics (Enterprise API)"""
    try:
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
        
        revenue_report = billing_service.generate_revenue_report(start_date, end_date)
        
        return jsonify({
            'success': True,
            'revenue_report': revenue_report
        })
    
    except Exception as e:
        logger.error(f"❌ Error getting revenue analytics: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/analytics/mrr', methods=['GET'])
@api_key_required
def get_mrr_analytics():
    """Get MRR analytics (Enterprise API)"""
    try:
        date = request.args.get('date')
        
        if date:
            date = datetime.fromisoformat(date)
        else:
            date = datetime.utcnow()
        
        mrr_data = analytics_service.calculate_mrr(date)
        
        return jsonify({
            'success': True,
            'mrr_data': mrr_data
        })
    
    except Exception as e:
        logger.error(f"❌ Error getting MRR analytics: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


# ============================================================================
# Organization API (Enterprise)
# ============================================================================

@api_bp.route('/organization', methods=['GET'])
@api_key_required
def get_organization():
    """Get organization information"""
    try:
        return jsonify({
            'success': True,
            'organization': g.organization.to_dict()
        })
    
    except Exception as e:
        logger.error(f"❌ Error getting organization info: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@api_bp.route('/organization/usage', methods=['GET'])
@api_key_required
def get_organization_usage():
    """Get organization usage statistics"""
    try:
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
        
        usage_report = usage_service.get_system_usage_report(start_date, end_date)
        
        return jsonify({
            'success': True,
            'usage_report': usage_report
        })
    
    except Exception as e:
        logger.error(f"❌ Error getting organization usage: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


# ============================================================================
# Health and Status API
# ============================================================================

@api_bp.route('/health', methods=['GET'])
def api_health():
    """API health check"""
    return jsonify({
        'status': 'healthy',
        'service': 'subscription_api',
        'version': '1.0.0',
        'timestamp': datetime.utcnow().isoformat()
    })


@api_bp.route('/status', methods=['GET'])
def api_status():
    """API status and configuration"""
    return jsonify({
        'api_version': '1.0.0',
        'endpoints': {
            'subscriptions': '/api/v1/subscriptions',
            'usage': '/api/v1/usage',
            'features': '/api/v1/features',
            'billing': '/api/v1/billing',
            'analytics': '/api/v1/analytics',
            'organization': '/api/v1/organization'
        },
        'authentication': {
            'user_auth': 'Session-based authentication required',
            'api_key': 'X-API-Key header required for organization endpoints'
        },
        'rate_limits': {
            'free': '100 requests/hour',
            'starter': '500 requests/hour', 
            'pro': '2000 requests/hour',
            'enterprise': '10000 requests/hour'
        }
    })


# ============================================================================
# Error Handlers
# ============================================================================

@api_bp.errorhandler(400)
def bad_request(error):
    """Handle bad request errors"""
    return jsonify({'success': False, 'error': 'Bad request'}), 400


@api_bp.errorhandler(401)
def unauthorized(error):
    """Handle unauthorized errors"""
    return jsonify({'success': False, 'error': 'Unauthorized'}), 401


@api_bp.errorhandler(403)
def forbidden(error):
    """Handle forbidden errors"""
    return jsonify({'success': False, 'error': 'Forbidden'}), 403


@api_bp.errorhandler(404)
def not_found(error):
    """Handle not found errors"""
    return jsonify({'success': False, 'error': 'Not found'}), 404


@api_bp.errorhandler(500)
def internal_error(error):
    """Handle internal server errors"""
    logger.error(f"❌ Internal error in API: {error}")
    return jsonify({'success': False, 'error': 'Internal server error'}), 500


# ============================================================================
# Request Middleware
# ============================================================================

@api_bp.before_request
def before_api_request():
    """Run before each API request"""
    # Log API requests for monitoring
    logger.debug(f"🔗 API request: {request.method} {request.path}")
    
    # Check rate limits
    rate_limit_check()
    
    # Add CORS headers for API endpoints
    if request.method == 'OPTIONS':
        return jsonify({'status': 'ok'})


@api_bp.after_request
def after_api_request(response):
    """Run after each API request"""
    # Add CORS headers
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization,X-API-Key')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    
    return response
