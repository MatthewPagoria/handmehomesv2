"""
🚀 COMPREHENSIVE TIER GATING API SYSTEM
======================================

This module provides a complete API system for tier-based feature gating,
subscription management, and user access control.

Features:
- Feature access checking APIs
- Tier information and management
- Subscription status endpoints
- Usage tracking and analytics
- Upgrade flow APIs
- Admin subscription management
"""

from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import json

from tier_gating_system import tier_gating_system, SubscriptionTier, overlay_renderer
from user_accounts_manager import FileBasedUserManager


# Create the blueprint
api_tier_bp = Blueprint('api_tier', __name__)


class TierGatingAPI:
    """
    🎯 TIER GATING API CLASS
    
    Provides comprehensive API endpoints for the tier gating system.
    """
    
    def __init__(self, user_manager: FileBasedUserManager):
        self.user_manager = user_manager
        self.tier_gating = tier_gating_system
        self.overlay_renderer = overlay_renderer
    
    def get_user_tier_info(self, user=None) -> Dict[str, Any]:
        """Get comprehensive tier information for a user"""
        if user is None:
            user = current_user
        
        tier_summary = self.tier_gating.get_tier_summary(user)
        upgrade_suggestions = self.tier_gating.get_upgrade_suggestions(user)
        
        return {
            'user_tier': tier_summary['user_tier'],
            'is_admin': tier_summary['is_admin'],
            'subscription_active': True,
            'tier_info': {
                'total_features': tier_summary['total_features'],
                'unlocked_features': tier_summary['unlocked_count'],
                'locked_features': tier_summary['locked_count'],
                'access_percentage': tier_summary['access_percentage']
            },
            'feature_access': {
                'unlocked_by_category': tier_summary['unlocked_features'],
                'locked_by_category': tier_summary['locked_features']
            },
            'upgrade_info': upgrade_suggestions,
            'next_tier': tier_summary['next_tier']
        }
    
    def check_feature_access(self, feature_id: str, user=None) -> Dict[str, Any]:
        """Check if user can access a specific feature"""
        has_access = self.tier_gating.can_access_feature(feature_id, user)
        overlay_config = self.tier_gating.generate_overlay_config(feature_id, user)
        
        return {
            'feature_id': feature_id,
            'has_access': has_access,
            'overlay_config': overlay_config,
            'user_tier': self.tier_gating.get_user_tier(user).value
        }
    
    def get_all_features(self) -> Dict[str, Any]:
        """Get all available features with their tier requirements"""
        features_by_tier = {}
        
        for tier in SubscriptionTier:
            features = self.tier_gating.get_features_by_tier(tier)
            features_by_tier[tier.value] = [
                {
                    'id': f.id,
                    'name': f.name,
                    'description': f.description,
                    'category': f.category,
                    'priority': f.priority,
                    'required_tier': f.required_tier.value
                }
                for f in features
            ]
        
        return {
            'features_by_tier': features_by_tier,
            'total_features': len(self.tier_gating.features),
            'tier_hierarchy': [tier.value for tier in self.tier_gating.tier_hierarchy]
        }
    
    def get_usage_stats(self, user=None) -> Dict[str, Any]:
        """Get usage statistics for a user"""
        if user is None:
            user = current_user
        
        # Get basic usage from user object
        search_count = getattr(user, 'search_count', 0)
        search_cap = getattr(user, 'search_cap', 3)
        
        # Calculate usage metrics
        usage_percentage = (search_count / max(1, search_cap)) * 100
        searches_remaining = max(0, search_cap - search_count)
        
        # Get tier-specific limits
        user_tier = self.tier_gating.get_user_tier(user)
        tier_features = self.tier_gating.get_features_by_tier(user_tier)
        
        return {
            'search_usage': {
                'searches_used': search_count,
                'searches_limit': search_cap,
                'searches_remaining': searches_remaining,
                'usage_percentage': usage_percentage,
                'limit_type': 'tier_based' if user_tier != SubscriptionTier.ADMIN else 'unlimited'
            },
            'feature_usage': {
                'available_features': len(tier_features),
                'total_features': len(self.tier_gating.features),
                'access_percentage': self.tier_gating.get_tier_summary(user)['access_percentage']
            },
            'subscription_status': {
                'tier': user_tier.value,
                'active': True,
                'expires_at': None  # Would integrate with actual subscription system
            }
        }
    
    def track_feature_usage(self, feature_id: str, user=None) -> Dict[str, Any]:
        """Track usage of a specific feature"""
        if user is None:
            user = current_user
        
        # This would integrate with your analytics system
        # For now, just return success
        return {
            'success': True,
            'feature_id': feature_id,
            'user_email': user.email if hasattr(user, 'email') else 'unknown',
            'timestamp': datetime.now().isoformat()
        }


# Initialize the API
tier_api = TierGatingAPI(FileBasedUserManager())


@api_tier_bp.route('/feature/<feature_id>/check', methods=['GET'])
@login_required
def check_feature_access_endpoint(feature_id):
    """Check if user can access a specific feature"""
    try:
        result = tier_api.check_feature_access(feature_id)
        return jsonify({
            'success': True,
            'data': result
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_tier_bp.route('/feature/<feature_id>/overlay', methods=['GET'])
@login_required
def get_feature_overlay(feature_id):
    """Get overlay HTML for a specific feature"""
    try:
        overlay_html = overlay_renderer.render_overlay_html(feature_id)
        overlay_config = tier_gating_system.generate_overlay_config(feature_id)
        
        return jsonify({
            'success': True,
            'data': {
                'overlay_html': overlay_html,
                'overlay_config': overlay_config,
                'show_overlay': not tier_gating_system.can_access_feature(feature_id)
            }
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_tier_bp.route('/user/tier-info', methods=['GET'])
@login_required
def get_user_tier_info():
    """Get comprehensive tier information for the current user"""
    try:
        tier_info = tier_api.get_user_tier_info()
        return jsonify({
            'success': True,
            'data': tier_info
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_tier_bp.route('/user/usage-stats', methods=['GET'])
@login_required
def get_user_usage_stats():
    """Get usage statistics for the current user"""
    try:
        usage_stats = tier_api.get_usage_stats()
        return jsonify({
            'success': True,
            'data': usage_stats
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_tier_bp.route('/features/all', methods=['GET'])
def get_all_features():
    """Get all available features with their tier requirements"""
    try:
        features = tier_api.get_all_features()
        return jsonify({
            'success': True,
            'data': features
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_tier_bp.route('/features/user-accessible', methods=['GET'])
@login_required
def get_user_accessible_features():
    """Get features accessible to the current user"""
    try:
        unlocked_features = tier_gating_system.get_unlocked_features()
        locked_features = tier_gating_system.get_locked_features()
        
        return jsonify({
            'success': True,
            'data': {
                'unlocked_features': [
                    {
                        'id': f.id,
                        'name': f.name,
                        'description': f.description,
                        'category': f.category
                    }
                    for f in unlocked_features
                ],
                'locked_features': [
                    {
                        'id': f.id,
                        'name': f.name,
                        'description': f.description,
                        'category': f.category,
                        'required_tier': f.required_tier.value,
                        'upgrade_message': f.upgrade_message
                    }
                    for f in locked_features
                ]
            }
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_tier_bp.route('/feature/<feature_id>/track-usage', methods=['POST'])
@login_required
def track_feature_usage_endpoint(feature_id):
    """Track usage of a specific feature"""
    try:
        result = tier_api.track_feature_usage(feature_id)
        return jsonify({
            'success': True,
            'data': result
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_tier_bp.route('/overlay/css', methods=['GET'])
def get_overlay_css():
    """Get CSS for the overlay system"""
    try:
        css = overlay_renderer.get_overlay_css()
        return jsonify({
            'success': True,
            'data': {
                'css': css
            }
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_tier_bp.route('/overlay/javascript', methods=['GET'])
def get_overlay_javascript():
    """Get JavaScript for the overlay system"""
    try:
        js = overlay_renderer.get_overlay_javascript()
        return jsonify({
            'success': True,
            'data': {
                'javascript': js
            }
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_tier_bp.route('/upgrade/suggestions', methods=['GET'])
@login_required
def get_upgrade_suggestions():
    """Get upgrade suggestions for the current user"""
    try:
        suggestions = tier_gating_system.get_upgrade_suggestions()
        return jsonify({
            'success': True,
            'data': suggestions
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_tier_bp.route('/subscription/can-search', methods=['GET'])
@login_required
def can_user_search():
    """Check if user can perform a search"""
    try:
        # This would integrate with your existing search limit system
        usage_stats = tier_api.get_usage_stats()
        can_search = usage_stats['search_usage']['searches_remaining'] > 0
        
        return jsonify({
            'success': True,
            'data': {
                'can_search': can_search,
                'usage_stats': usage_stats['search_usage']
            }
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_tier_bp.route('/analytics/feature-views', methods=['POST'])
@login_required
def track_feature_view():
    """Track when a user views a feature (for analytics)"""
    try:
        data = request.get_json()
        feature_id = data.get('feature_id')
        
        if not feature_id:
            return jsonify({
                'success': False,
                'error': 'feature_id is required'
            }), 400
        
        # Track the view
        result = tier_api.track_feature_usage(feature_id)
        
        return jsonify({
            'success': True,
            'data': result
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_tier_bp.route('/analytics/upgrade-clicks', methods=['POST'])
@login_required
def track_upgrade_click():
    """Track when a user clicks an upgrade button"""
    try:
        data = request.get_json()
        feature_id = data.get('feature_id')
        target_tier = data.get('target_tier')
        
        # This would integrate with your analytics system
        # For now, just return success
        return jsonify({
            'success': True,
            'data': {
                'feature_id': feature_id,
                'target_tier': target_tier,
                'user_email': current_user.email if hasattr(current_user, 'email') else 'unknown',
                'timestamp': datetime.now().isoformat()
            }
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_tier_bp.route('/bulk-check', methods=['POST'])
@login_required
def bulk_check_features():
    """Check access to multiple features at once"""
    try:
        data = request.get_json()
        feature_ids = data.get('feature_ids', [])
        
        if not feature_ids:
            return jsonify({
                'success': False,
                'error': 'feature_ids array is required'
            }), 400
        
        results = {}
        for feature_id in feature_ids:
            results[feature_id] = tier_api.check_feature_access(feature_id)
        
        return jsonify({
            'success': True,
            'data': results
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@api_tier_bp.route('/health', methods=['GET'])
def tier_system_health():
    """Get health status of the tier gating system"""
    try:
        return jsonify({
            'success': True,
            'data': {
                'system_status': 'healthy',
                'features_loaded': len(tier_gating_system.features),
                'tiers_available': len(tier_gating_system.tier_hierarchy),
                'version': '1.0.0',
                'timestamp': datetime.now().isoformat()
            }
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# Add CORS headers if needed
@api_tier_bp.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

# Register the blueprint
def register_tier_api_blueprint(app):
    """Register the tier gating API blueprint"""
    app.register_blueprint(api_tier_bp, url_prefix='/api/tier') 