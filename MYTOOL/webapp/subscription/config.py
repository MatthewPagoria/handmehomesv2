"""
HandMeHomes Subscription System Configuration
============================================

Complete configuration for the subscription system including:
- Stripe integration settings
- Subscription tier definitions
- Feature gate configurations
- Billing and payment settings
- API rate limiting
- Email templates
- Tax and legal settings
"""

import os
from datetime import datetime, timedelta
from typing import Dict, List, Any

# ============================================================================
# STRIPE CONFIGURATION
# ============================================================================

# Stripe API Keys (use environment variables for security)
STRIPE_CONFIG = {
    'publishable_key': os.getenv('STRIPE_PUBLISHABLE_KEY', ''),
    'secret_key': os.getenv('STRIPE_SECRET_KEY', ''),
    'webhook_secret': os.getenv('STRIPE_WEBHOOK_SECRET', ''),
    'mode': 'test',  # 'test' or 'live'
    'currency': 'usd',
    'country': 'US'
}

# ============================================================================
# SUBSCRIPTION TIER DEFINITIONS
# ============================================================================

SUBSCRIPTION_TIERS = {
    'free': {
        'id': 'free',
        'name': 'Free',
        'display_name': 'Free Tier',
        'price_monthly': 0.00,
        'price_yearly': 0.00,
        'stripe_price_id_monthly': None,
        'stripe_price_id_yearly': None,
        'searches_per_month': 3,
        'zip_searches_per_month': 0,
        'api_calls_per_month': 0,
        'team_members': 1,
        'priority_support': False,
        'features': [
            'basic_property_info',
            'basic_rent_estimate', 
            'property_photos'
        ],
        'description': 'Perfect for getting started with property analysis',
        'popular': False,
        'trial_days': 0
    },
    'starter': {
        'id': 'starter',
        'name': 'Starter',
        'display_name': 'Starter Plan',
        'price_monthly': 19.99,
        'price_yearly': 199.99,  # 2 months free
        'stripe_price_id_monthly': 'price_starter_monthly',
        'stripe_price_id_yearly': 'price_starter_yearly',
        'searches_per_month': 20,
        'zip_searches_per_month': 1,
        'api_calls_per_month': 100,
        'team_members': 1,
        'priority_support': False,
        'features': [
            'basic_property_info',
            'basic_rent_estimate',
            'property_photos',
            'cash_flow_analysis',
            'basic_projections_5yr',
            'expense_breakdown',
            'investment_metrics'
        ],
        'description': 'Great for individual investors analyzing multiple properties',
        'popular': False,
        'trial_days': 7
    },
    'pro': {
        'id': 'pro',
        'name': 'Pro',
        'display_name': 'Pro Plan',
        'price_monthly': 49.99,
        'price_yearly': 499.99,  # 2 months free
        'stripe_price_id_monthly': 'price_pro_monthly',
        'stripe_price_id_yearly': 'price_pro_yearly',
        'searches_per_month': 75,
        'zip_searches_per_month': 5,
        'api_calls_per_month': 500,
        'team_members': 3,
        'priority_support': False,
        'features': [
            'basic_property_info',
            'basic_rent_estimate',
            'property_photos',
            'cash_flow_analysis',
            'basic_projections_5yr',
            'expense_breakdown',
            'investment_metrics',
            'ai_insights',
            'advanced_projections_30yr',
            'sensitivity_analysis',
            'market_comparisons',
            'detailed_reports',
            'export_pdf'
        ],
        'description': 'Perfect for serious investors and small teams',
        'popular': True,
        'trial_days': 14
    },
    'enterprise': {
        'id': 'enterprise',
        'name': 'Enterprise',
        'display_name': 'Enterprise Plan',
        'price_monthly': 149.99,
        'price_yearly': 1499.99,  # 2 months free
        'stripe_price_id_monthly': 'price_enterprise_monthly',
        'stripe_price_id_yearly': 'price_enterprise_yearly',
        'searches_per_month': 200,
        'zip_searches_per_month': 12,
        'api_calls_per_month': 2000,
        'team_members': 10,
        'priority_support': True,
        'features': [
            'basic_property_info',
            'basic_rent_estimate',
            'property_photos',
            'cash_flow_analysis',
            'basic_projections_5yr',
            'expense_breakdown',
            'investment_metrics',
            'ai_insights',
            'advanced_projections_30yr',
            'sensitivity_analysis',
            'market_comparisons',
            'detailed_reports',
            'export_pdf',
            'team_management',
            'api_access',
            'white_label_reports',
            'priority_support',
            'custom_integrations'
        ],
        'description': 'Built for real estate professionals and large teams',
        'popular': False,
        'trial_days': 30
    },
    'admin': {
        'id': 'admin',
        'name': 'Admin',
        'display_name': 'Admin Access',
        'price_monthly': 0.00,
        'price_yearly': 0.00,
        'stripe_price_id_monthly': None,
        'stripe_price_id_yearly': None,
        'searches_per_month': -1,  # -1 means unlimited
        'zip_searches_per_month': -1,  # -1 means unlimited
        'api_calls_per_month': -1,  # -1 means unlimited
        'team_members': -1,  # -1 means unlimited
        'priority_support': True,
        'features': ['all_features'],  # Special flag for unlimited access
        'description': 'Full unrestricted access to all features - Admin only',
        'popular': False,
        'trial_days': 0,
        'admin_only': True  # Special flag to indicate this is admin-only
    }
}

# ============================================================================
# FEATURE GATE DEFINITIONS
# ============================================================================

FEATURE_GATES = {
    'basic_property_info': {
        'tiers': ['free', 'starter', 'pro', 'enterprise', 'admin'],
        'name': 'Basic Property Information',
        'description': 'Basic property information and listing details',
        'category': 'core'
    },
    'basic_rent_estimate': {
        'tiers': ['free', 'starter', 'pro', 'enterprise', 'admin'],
        'name': 'Basic Rent Estimate',
        'description': 'Basic rent estimation based on property size',
        'category': 'core'
    },
    'property_photos': {
        'tiers': ['free', 'starter', 'pro', 'enterprise', 'admin'],
        'name': 'Property Photos',
        'description': 'Property photos and gallery',
        'category': 'core'
    },
    'cash_flow_analysis': {
        'tiers': ['starter', 'pro', 'enterprise', 'admin'],
        'name': 'Cash Flow Analysis',
        'description': 'Detailed cash flow analysis and projections',
        'category': 'analysis',
        'upgrade_tier': 'starter',
        'upgrade_message': 'Unlock detailed cash flow analysis with investment metrics',
        'conversion_trigger': 'view_cash_flow'
    },
    'basic_projections_5yr': {
        'tiers': ['starter', 'pro', 'enterprise', 'admin'],
        'name': '5-Year Projections',
        'description': '5-year property and rent projections',
        'category': 'analysis',
        'upgrade_tier': 'starter',
        'upgrade_message': 'See how your investment performs over 5 years',
        'conversion_trigger': 'view_projections'
    },
    'expense_breakdown': {
        'tiers': ['starter', 'pro', 'enterprise', 'admin'],
        'name': 'Expense Breakdown',
        'description': 'Detailed expense breakdown and optimization suggestions',
        'category': 'analysis',
        'upgrade_tier': 'starter',
        'upgrade_message': 'Optimize your expenses with detailed breakdown',
        'conversion_trigger': 'view_expenses'
    },
    'investment_metrics': {
        'tiers': ['starter', 'pro', 'enterprise', 'admin'],
        'name': 'Investment Metrics',
        'description': 'Investment metrics like DSCR, cap rate, and ROI',
        'category': 'analysis',
        'upgrade_tier': 'starter',
        'upgrade_message': 'Make data-driven decisions with key investment metrics',
        'conversion_trigger': 'view_metrics'
    },
    'ai_insights': {
        'tiers': ['pro', 'enterprise', 'admin'],
        'name': 'AI Insights',
        'description': 'AI-powered market insights and recommendations',
        'category': 'advanced',
        'upgrade_tier': 'pro',
        'upgrade_message': 'Get AI-powered insights to maximize your returns',
        'conversion_trigger': 'request_ai_analysis'
    },
    'advanced_projections_30yr': {
        'tiers': ['pro', 'enterprise', 'admin'],
        'name': '30-Year Projections',
        'description': '30-year detailed projections with multiple scenarios',
        'category': 'advanced',
        'upgrade_tier': 'pro',
        'upgrade_message': 'Plan for the long term with 30-year projections',
        'conversion_trigger': 'view_long_term_projections'
    },
    'sensitivity_analysis': {
        'tiers': ['pro', 'enterprise', 'admin'],
        'name': 'Sensitivity Analysis',
        'description': 'Sensitivity analysis for different market conditions',
        'category': 'advanced',
        'upgrade_tier': 'pro',
        'upgrade_message': 'Test different scenarios with sensitivity analysis',
        'conversion_trigger': 'run_sensitivity_analysis'
    },
    'market_comparisons': {
        'tiers': ['pro', 'enterprise', 'admin'],
        'name': 'Market Comparisons',
        'description': 'Detailed market comparisons and competitive analysis',
        'category': 'advanced',
        'upgrade_tier': 'pro',
        'upgrade_message': 'Compare properties across different markets',
        'conversion_trigger': 'view_market_data'
    },
    'detailed_reports': {
        'tiers': ['pro', 'enterprise', 'admin'],
        'name': 'Detailed Reports',
        'description': 'Comprehensive property analysis reports',
        'category': 'reporting',
        'upgrade_tier': 'pro',
        'upgrade_message': 'Generate comprehensive property reports',
        'conversion_trigger': 'generate_report'
    },
    'export_pdf': {
        'tiers': ['pro', 'enterprise', 'admin'],
        'name': 'PDF Export',
        'description': 'Export analysis as professional PDF reports',
        'category': 'reporting',
        'upgrade_tier': 'pro',
        'upgrade_message': 'Export professional PDF reports for your clients',
        'conversion_trigger': 'export_pdf'
    },
    'team_management': {
        'tiers': ['enterprise', 'admin'],
        'name': 'Team Management',
        'description': 'Team member management and collaboration tools',
        'category': 'enterprise',
        'upgrade_tier': 'enterprise',
        'upgrade_message': 'Collaborate with your team on property analysis',
        'conversion_trigger': 'invite_team_member'
    },
    'api_access': {
        'tiers': ['enterprise', 'admin'],
        'name': 'API Access',
        'description': 'API access for custom integrations',
        'category': 'enterprise',
        'upgrade_tier': 'enterprise',
        'upgrade_message': 'Integrate HandMeHomes with your existing tools',
        'conversion_trigger': 'request_api_access'
    },
    'white_label_reports': {
        'tiers': ['enterprise', 'admin'],
        'name': 'White Label Reports',
        'description': 'White-label reports with your branding',
        'category': 'enterprise',
        'upgrade_tier': 'enterprise',
        'upgrade_message': 'Brand reports with your company logo and colors',
        'conversion_trigger': 'customize_branding'
    },
    'priority_support': {
        'tiers': ['enterprise', 'admin'],
        'name': 'Priority Support',
        'description': 'Priority customer support and dedicated account manager',
        'category': 'enterprise',
        'upgrade_tier': 'enterprise',
        'upgrade_message': 'Get priority support and a dedicated account manager',
        'conversion_trigger': 'contact_support'
    },
    'custom_integrations': {
        'tiers': ['enterprise', 'admin'],
        'name': 'Custom Integrations',
        'description': 'Custom integrations with your existing tools',
        'category': 'enterprise',
        'upgrade_tier': 'enterprise',
        'upgrade_message': 'Get custom integrations built for your workflow',
        'conversion_trigger': 'request_integration'
    }
}

# ============================================================================
# API COST CONFIGURATION
# ============================================================================

API_COSTS = {
    'address_search': 0.20,      # Cost per address search to HandMeHomes
    'zip_search': 25.00,         # Cost per zip code search
    'ai_analysis': 0.10,         # Cost per AI analysis call
    'pdf_generation': 0.05,      # Cost per PDF generation
    'market_data': 0.15,         # Cost per market data request
    'comparable_analysis': 0.30  # Cost per comparable property analysis
}

# Pricing strategy multipliers
PRICING_MULTIPLIERS = {
    'cost_margin': 3.0,          # 3x cost for profitability
    'value_premium': 1.5,        # 1.5x premium for value-added features
    'enterprise_premium': 2.0    # 2x premium for enterprise features  
}

# ============================================================================
# BILLING CONFIGURATION
# ============================================================================

BILLING_CONFIG = {
    'grace_period_days': 3,
    'dunning_emails': [1, 3, 7],  # Days after failed payment
    'cancel_after_days': 14,      # Auto-cancel after failed payment
    'proration': True,            # Enable proration for plan changes
    'invoice_prefix': 'HMH-',
    'tax_rates': {
        'US': {
            'default': 0.00,      # No tax by default
            'CA': 0.0875,        # California
            'NY': 0.08,          # New York
            'TX': 0.0625         # Texas
        }
    },
    'payment_methods': ['card', 'bank_account'],
    'currencies': ['usd'],
    'trial_period_days': {
        'starter': 7,
        'pro': 14,
        'enterprise': 30
    }
}

# ============================================================================
# EMAIL TEMPLATE CONFIGURATION
# ============================================================================

EMAIL_TEMPLATES = {
    'welcome': {
        'subject': 'Welcome to HandMeHomes - Your Real Estate Analysis Journey Begins!',
        'template': 'emails/welcome.html'
    },
    'trial_started': {
        'subject': 'Your {plan_name} trial has started - Explore premium features!',
        'template': 'emails/trial_started.html'
    },
    'trial_ending': {
        'subject': 'Your {plan_name} trial ends in {days} days',
        'template': 'emails/trial_ending.html'
    },
    'subscription_created': {
        'subject': 'Welcome to {plan_name} - Your subscription is active!',
        'template': 'emails/subscription_created.html'
    },
    'payment_succeeded': {
        'subject': 'Payment received - Thank you for using HandMeHomes',
        'template': 'emails/payment_succeeded.html'
    },
    'payment_failed': {
        'subject': 'Action required: Payment failed for your HandMeHomes subscription',
        'template': 'emails/payment_failed.html'
    },
    'subscription_cancelled': {
        'subject': 'Your HandMeHomes subscription has been cancelled',
        'template': 'emails/subscription_cancelled.html'
    },
    'upgrade_confirmation': {
        'subject': 'Subscription upgraded to {plan_name} - New features unlocked!',
        'template': 'emails/upgrade_confirmation.html'
    },
    'downgrade_confirmation': {
        'subject': 'Subscription changed to {plan_name}',
        'template': 'emails/downgrade_confirmation.html'
    },
    'usage_warning': {
        'subject': 'You\'re approaching your {plan_name} usage limit',
        'template': 'emails/usage_warning.html'
    },
    'usage_exceeded': {
        'subject': 'Usage limit exceeded - Upgrade to continue analyzing properties',
        'template': 'emails/usage_exceeded.html'
    }
}

# ============================================================================
# RATE LIMITING CONFIGURATION
# ============================================================================

RATE_LIMITS = {
    'api_requests': {
        'free': '10/hour',
        'starter': '100/hour',
        'pro': '500/hour',
        'enterprise': '2000/hour',
        'admin': '999999/hour'  # Unlimited for admin
    },
    'property_searches': {
        'free': '3/month',
        'starter': '20/month',
        'pro': '75/month',
        'enterprise': '200/month',
        'admin': '999999/month'  # Unlimited for admin
    },
    'zip_searches': {
        'free': '0/month',
        'starter': '1/month',
        'pro': '5/month',
        'enterprise': '12/month',
        'admin': '999999/month'  # Unlimited for admin
    },
    'pdf_exports': {
        'free': '0/month',
        'starter': '0/month',
        'pro': '50/month',
        'enterprise': '200/month',
        'admin': '999999/month'  # Unlimited for admin
    }
}

# ============================================================================
# ANALYTICS AND TRACKING
# ============================================================================

ANALYTICS_CONFIG = {
    'conversion_events': [
        'subscription_trial_started',
        'subscription_created',
        'subscription_upgraded',
        'subscription_cancelled',
        'payment_failed',
        'usage_limit_reached',
        'feature_gate_encountered'
    ],
    'metrics_retention_days': 365,
    'cohort_analysis_periods': ['weekly', 'monthly', 'quarterly'],
    'churn_prediction_features': [
        'days_since_last_login',
        'searches_per_week',
        'feature_usage_depth',
        'support_tickets_count',
        'payment_failures'
    ]
}

# ============================================================================
# SECURITY CONFIGURATION
# ============================================================================

SECURITY_CONFIG = {
    'webhook_tolerance': 300,     # 5 minutes
    'api_key_length': 32,
    'session_timeout': 3600,     # 1 hour
    'max_login_attempts': 5,
    'lockout_duration': 900,     # 15 minutes
    'password_requirements': {
        'min_length': 8,
        'require_uppercase': True,
        'require_lowercase': True,
        'require_numbers': True,
        'require_special': True
    }
}

# ============================================================================
# INTEGRATION SETTINGS
# ============================================================================

INTEGRATIONS = {
    'slack': {
        'enabled': False,
        'webhook_url': os.getenv('SLACK_WEBHOOK_URL'),
        'alerts': ['payment_failed', 'subscription_cancelled', 'trial_expired']
    },
    'hubspot': {
        'enabled': False,
        'api_key': os.getenv('HUBSPOT_API_KEY'),
        'sync_customers': True
    },
    'google_analytics': {
        'enabled': True,
        'tracking_id': os.getenv('GA_TRACKING_ID', 'UA-HANDMEHOMES-1'),
        'events': ANALYTICS_CONFIG['conversion_events']
    }
}

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_tier_config(tier_id: str) -> Dict[str, Any]:
    """Get configuration for a specific subscription tier"""
    return SUBSCRIPTION_TIERS.get(tier_id, SUBSCRIPTION_TIERS['free'])

def get_feature_access(tier_id: str) -> List[str]:
    """Get list of features accessible to a tier"""
    tier_config = get_tier_config(tier_id)
    return tier_config.get('features', [])

def can_access_feature(tier_id: str, feature_name: str) -> bool:
    """Check if a tier can access a specific feature"""
    return feature_name in get_feature_access(tier_id)

def get_upgrade_tier_for_feature(feature_name: str) -> str:
    """Get the minimum tier required for a feature"""
    feature_config = FEATURE_GATES.get(feature_name, {})
    tiers = feature_config.get('tiers', [])
    
    # Return the lowest tier that has access
    tier_order = ['free', 'starter', 'pro', 'enterprise']
    for tier in tier_order:
        if tier in tiers:
            return tier
    
    return 'enterprise'  # Default to highest tier if not found

def get_conversion_message(feature_name: str) -> tuple:
    """Get upgrade tier and message for a feature"""
    feature_config = FEATURE_GATES.get(feature_name, {})
    upgrade_tier = feature_config.get('upgrade_tier', 'pro')
    upgrade_message = feature_config.get('upgrade_message', 'Upgrade to unlock this feature')
    
    return upgrade_tier, upgrade_message

def calculate_usage_cost(tier_id: str, usage_stats: Dict[str, int]) -> float:
    """Calculate the cost of usage for internal cost tracking"""
    total_cost = 0.0
    
    # Calculate based on actual usage
    total_cost += usage_stats.get('address_searches', 0) * API_COSTS['address_search']
    total_cost += usage_stats.get('zip_searches', 0) * API_COSTS['zip_search']
    total_cost += usage_stats.get('ai_analyses', 0) * API_COSTS['ai_analysis']
    total_cost += usage_stats.get('pdf_generations', 0) * API_COSTS['pdf_generation']
    
    return total_cost

def get_tier_limits(tier_id: str) -> Dict[str, int]:
    """Get usage limits for a tier"""
    tier_config = get_tier_config(tier_id)
    
    return {
        'searches_per_month': tier_config.get('searches_per_month', 0),
        'zip_searches_per_month': tier_config.get('zip_searches_per_month', 0),
        'api_calls_per_month': tier_config.get('api_calls_per_month', 0),
        'team_members': tier_config.get('team_members', 1)
    }

# Export key configuration objects
__all__ = [
    'STRIPE_CONFIG',
    'SUBSCRIPTION_TIERS', 
    'FEATURE_GATES',
    'API_COSTS',
    'BILLING_CONFIG',
    'EMAIL_TEMPLATES',
    'RATE_LIMITS',
    'ANALYTICS_CONFIG',
    'SECURITY_CONFIG',
    'INTEGRATIONS',
    'get_tier_config',
    'get_feature_access',
    'can_access_feature',
    'get_upgrade_tier_for_feature',
    'get_conversion_message',
    'calculate_usage_cost',
    'get_tier_limits'
] 