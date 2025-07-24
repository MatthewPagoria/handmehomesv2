from functools import wraps
from flask import request, jsonify, redirect, url_for, flash, session
from flask_login import current_user
import json
from datetime import datetime

class SubscriptionGatekeeper:
    """Comprehensive subscription and feature gating middleware"""
    
    def __init__(self, app=None):
        self.app = app
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize the middleware with Flask app"""
        self.app = app
        app.before_request(self.before_request_handler)
    
    def before_request_handler(self):
        """Check subscription status before every request"""
        # Skip subscription checks for auth, static, and admin routes
        excluded_paths = [
            '/auth/', '/static/', '/favicon.ico', 
            '/pricing', '/api/system/', '/admin/'
        ]
        
        # Allow access to pricing and basic info pages
        if any(request.path.startswith(path) for path in excluded_paths):
            return
        
        # For main application routes, enforce subscription gating
        if request.endpoint in ['index', 'update_property', 'sensitivity_analysis', 'export_pdf_headless']:
            return self.enforce_subscription_gate()
    
    def enforce_subscription_gate(self):
        """Enforce subscription requirements for main app features"""
        # Redirect unauthenticated users to landing page with signup prompt
        if not current_user.is_authenticated:
            if request.method == 'POST' or request.is_json:
                return jsonify({
                    'error': 'authentication_required',
                    'message': 'Please sign up for a free account to start analyzing properties',
                    'redirect': url_for('auth0.login')
                }), 401
            
            # For GET requests, show locked interface
            session['subscription_gate'] = {
                'locked': True,
                'message': 'Sign up for your free account to start analyzing properties',
                'cta': 'Get Started Free',
                'redirect': url_for('auth0.login')
            }
            return
        
        # Check if user has valid subscription (including free)
        user_tier = getattr(current_user, 'subscription_tier', None)
        if not user_tier:
            # Force user to select a plan (even free)
            if request.method == 'POST' or request.is_json:
                return jsonify({
                    'error': 'subscription_required',
                    'message': 'Please select a subscription plan to continue',
                    'redirect': url_for('pricing_page')
                }), 402
            
            session['subscription_gate'] = {
                'locked': True,
                'message': 'Select your plan to start analyzing properties',
                'cta': 'Choose Plan',
                'redirect': url_for('pricing_page')
            }
            return

def require_subscription_tier(required_tier):
    """Decorator to require specific subscription tier"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return jsonify({
                    'error': 'authentication_required',
                    'message': 'Please sign up to access this feature'
                }), 401
            
            user_tier = getattr(current_user, 'subscription_tier', 'free')
            tier_hierarchy = ['free', 'starter', 'pro', 'enterprise']
            
            try:
                user_level = tier_hierarchy.index(user_tier)
                required_level = tier_hierarchy.index(required_tier)
                
                if user_level < required_level:
                    return jsonify({
                        'error': 'subscription_upgrade_required',
                        'current_tier': user_tier,
                        'required_tier': required_tier,
                        'message': f'Upgrade to {required_tier.title()} plan to access this feature',
                        'upgrade_url': url_for('pricing_page')
                    }), 402
                    
            except ValueError:
                return jsonify({
                    'error': 'invalid_subscription',
                    'message': 'Invalid subscription configuration'
                }), 500
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def require_feature_access(feature_name):
    """Decorator to require access to specific feature"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return jsonify({
                    'error': 'authentication_required',
                    'message': 'Please sign up to access this feature'
                }), 401
            
            # Get feature gate service from app
            feature_gate_service = getattr(current_user._get_current_object(), '_get_current_object', lambda: None)
            if hasattr(current_user, 'app'):
                feature_gate_service = getattr(current_user.app, 'feature_gate_service', None)
            
            # Check feature access
            has_access = True  # Default fallback
            try:
                from flask import current_app
                if hasattr(current_app, 'feature_gate_service'):
                    has_access = current_app.feature_gate_service.can_access_feature(
                        current_user.email, feature_name
                    )
            except:
                pass
            
            if not has_access:
                user_tier = getattr(current_user, 'subscription_tier', 'free')
                return jsonify({
                    'error': 'feature_locked',
                    'feature': feature_name,
                    'current_tier': user_tier,
                    'message': f'This feature requires a higher subscription plan',
                    'upgrade_url': url_for('pricing_page')
                }), 402
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

class FeatureGateResponse:
    """Helper class to create feature-gated API responses"""
    
    @staticmethod
    def create_locked_response(feature_name, current_tier='free', required_tier='starter'):
        """Create a response for locked features"""
        upgrade_messages = {
            'starter': 'Unlock advanced analysis with Starter plan - only $19/month',
            'pro': 'Get complete insights with Pro plan - $49/month',
            'enterprise': 'Access enterprise features - $149/month'
        }
        
        return {
            'locked': True,
            'feature': feature_name,
            'current_tier': current_tier,
            'required_tier': required_tier,
            'upgrade_message': upgrade_messages.get(required_tier, f'Upgrade to {required_tier} plan'),
            'upgrade_url': url_for('pricing_page'),
            'preview_data': FeatureGateResponse.get_feature_preview(feature_name)
        }
    
    @staticmethod
    def get_feature_preview(feature_name):
        """Get preview data for locked features"""
        previews = {
            'cash_flow_analysis': {
                'sample_data': {'monthly_cash_flow': '***', 'annual_roi': '***'},
                'description': 'See detailed cash flow breakdown and ROI calculations'
            },
            'investment_metrics': {
                'sample_data': {'dscr_ratio': '***', 'cap_rate': '***', 'irr': '***'},
                'description': 'Advanced investment metrics including DSCR, Cap Rate, and IRR'
            },
            'ai_insights': {
                'sample_data': {'market_analysis': 'AI-powered analysis available...', 'risk_assessment': '***'},
                'description': 'AI-powered market insights and risk assessments'
            },
            'sensitivity_analysis': {
                'sample_data': {'scenario_count': '***', 'best_case_roi': '***'},
                'description': 'What-if analysis with multiple scenarios'
            },
            'long_term_projections': {
                'sample_data': {'30_year_equity': '***', 'appreciation_forecast': '***'},
                'description': '30-year property value and equity projections'
            }
        }
        
        return previews.get(feature_name, {
            'description': 'Premium feature available with subscription upgrade'
        })

def apply_feature_gates_to_data(data, user_tier='free'):
    """Apply feature gates to property analysis data"""
    from subscription.config import SUBSCRIPTION_TIERS, FEATURE_GATES
    
    # Get user's accessible features
    tier_config = SUBSCRIPTION_TIERS.get(user_tier, SUBSCRIPTION_TIERS['free'])
    user_features = tier_config.get('features', [])
    
    # Apply gates to different data sections
    gated_data = data.copy()
    
    # Cash flow analysis gating
    if 'cash_flow_analysis' not in user_features and 'calculations' in gated_data:
        if 'expense_breakdown' in gated_data['calculations']:
            gated_data['calculations']['expense_breakdown_locked'] = FeatureGateResponse.create_locked_response(
                'cash_flow_analysis', user_tier, 'starter'
            )
    
    # Investment metrics gating
    if 'investment_metrics' not in user_features and 'calculations' in gated_data:
        if 'investment_metrics' in gated_data['calculations']:
            gated_data['calculations']['investment_metrics_locked'] = FeatureGateResponse.create_locked_response(
                'investment_metrics', user_tier, 'starter'
            )
    
    # AI insights gating
    if 'ai_insights' not in user_features and 'calculations' in gated_data:
        gated_data['calculations']['ai_analysis_locked'] = FeatureGateResponse.create_locked_response(
            'ai_insights', user_tier, 'pro'
        )
    
    # Long-term projections gating
    if 'advanced_projections_30yr' not in user_features and 'calculations' in gated_data:
        if 'future_projections' in gated_data['calculations']:
            gated_data['calculations']['long_term_projections_locked'] = FeatureGateResponse.create_locked_response(
                'long_term_projections', user_tier, 'pro'
            )
    
    return gated_data 