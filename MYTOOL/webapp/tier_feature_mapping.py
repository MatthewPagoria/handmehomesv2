# COMPREHENSIVE TIER FEATURE MAPPING SYSTEM
# This module defines exactly which features each subscription tier can access

class TierFeatureMapping:
    """
    Comprehensive feature mapping for all subscription tiers.
    Defines exactly which features each tier can access.
    """
    
    # Define all possible features in the application
    ALL_FEATURES = {
        # ===== FREE TIER FEATURES =====
        'property_overview': {
            'name': 'Property Overview',
            'description': 'Basic property details (address, price, beds, baths, sqft)',
            'tier_required': 'free'
        },
        'property_photos': {
            'name': 'Property Photo Gallery', 
            'description': 'Property images with lightbox functionality',
            'tier_required': 'free'
        },
        'financial_summary': {
            'name': 'Financial Summary',
            'description': 'Estimated rent, mortgage, total expenses, and cash flow',
            'tier_required': 'free'
        },
        'cash_flow_summary': {
            'name': 'Cash Flow Summary',
            'description': 'Monthly/annual cash flow and cash-on-cash return',
            'tier_required': 'free'
        },
        
        # ===== STARTER TIER FEATURES ($20/month) =====
        'investment_metrics': {
            'name': 'Investment Metrics',
            'description': 'Calculate your DSCR ratio to see if you qualify for investor loans, plus cap rate and GRM analysis that banks and investors use to evaluate deals. These professional metrics help you compare properties against industry standards and identify the most profitable opportunities.',
            'tier_required': 'starter'
        },
        'break_even_analysis': {
            'name': 'Break-Even Analysis',
            'description': 'Discover exactly what rent you need to break even, achieve 5% ROI, or hit your 10% target return. This critical analysis shows you if current market rents can support your investment goals and helps you negotiate purchase prices accordingly.',
            'tier_required': 'starter'
        },
        'future_projections': {
            'name': 'Future Projections',
            'description': 'See how your property value and rental income will grow over 5-10 years based on historical market trends. Track your equity buildup as you pay down the mortgage and watch your net worth increase through property appreciation and cash flow.',
            'tier_required': 'starter'
        },
        'rent_estimate': {
            'name': 'Rent Estimate',
            'description': 'Get precise rental estimates based on comparable properties in your area, including detailed breakdowns by square footage and bedroom count. Access the actual comparable data that supports our rent estimates so you can confidently set competitive rental rates.',
            'tier_required': 'starter'
        },
        
        # ===== PRO TIER FEATURES ($50/month) =====
        'zip_search': {
            'name': 'ZIP Code Market Analysis',
            'description': 'Analyze entire ZIP code markets to find profitable investment properties. Get smart filtering, cost optimization, and comprehensive market analysis to discover deals in any area with budget-controlled property screening.',
            'tier_required': 'pro'
        },
        'ai_analysis': {
            'name': 'AI Investment Analysis',
            'description': 'Get AI-powered risk assessment that analyzes market trends, neighborhood dynamics, and investment potential to score each property\'s likelihood of success. Our advanced algorithms evaluate hundreds of data points to provide personalized investment recommendations and identify potential red flags before you buy.',
            'tier_required': 'pro'
        },
        'market_analysis': {
            'name': 'Market Analysis',
            'description': 'Understand local market dynamics with detailed rent pressure analysis, value-add opportunity identification, and vacancy survival metrics. This comprehensive analysis reveals whether your target area is appreciating, stagnating, or declining, helping you time your investments for maximum returns.',
            'tier_required': 'pro'
        },
        'value_add_blueprints': {
            'name': 'Value-Add Blueprints',
            'description': 'Identify specific renovation and improvement opportunities that can boost property value and rental income. Our analysis reveals which upgrades provide the highest ROI and helps you prioritize improvements that maximize your investment returns.',
            'tier_required': 'pro'
        },
        'risk_assessment': {
            'name': 'Risk Assessment',
            'description': 'Comprehensive risk analysis that evaluates market volatility, neighborhood trends, and property-specific factors to help you avoid costly mistakes. This analysis provides mitigation strategies and helps you build a more resilient real estate portfolio.',
            'tier_required': 'pro'
        },
        'dscr_qualification': {
            'name': 'DSCR Loan Qualification',
            'description': 'Determine your loan qualification status across different down payment scenarios for DSCR (Debt Service Coverage Ratio) loans. See exactly how much you need to put down to qualify for investor financing and plan your capital allocation accordingly.',
            'tier_required': 'pro'
        },
        'mortgage_analysis': {
            'name': 'Mortgage & Return Analysis',
            'description': 'Compare different loan terms, interest rates, and down payment scenarios to optimize your financing strategy. This analysis shows how different mortgage structures impact your returns and helps you choose the most profitable financing option.',
            'tier_required': 'pro'
        },
        'detailed_analysis': {
            'name': 'Detailed Analysis',
            'description': 'Master the tax advantages of real estate investing with detailed depreciation schedules, cost segregation opportunities, and advanced valuation methods. Learn how to maximize your tax benefits while accurately assessing property value using multiple appraisal approaches that professionals use.',
            'tier_required': 'pro'
        },
        'raw_output': {
            'name': 'Raw Output',
            'description': 'Access all the behind-the-scenes calculations and detailed methodology that powers our analysis engine. Perfect for advanced investors who want to understand every assumption, verify calculations, and customize inputs for their specific investment strategy.',
            'tier_required': 'pro'
        },
        'buy_hold_projections': {
            'name': 'Buy & Hold Projections',
            'description': 'Plan your complete 30-year wealth building strategy with detailed year-by-year projections, optimal sale timing analysis, and compound growth scenarios. See how property appreciation, mortgage paydown, and cash flow combine to build significant long-term wealth.',
            'tier_required': 'pro'
        }
    }
    
    # Define tier hierarchy levels
    TIER_LEVELS = {
        'free': 0,
        'starter': 1,
        'pro': 2,
        'admin': 999  # Admin always has access to everything
    }
    
    # Define what features each tier can access
    TIER_ACCESS = {
        'free': [
            'property_overview',
            'property_photos', 
            'financial_summary',
            'cash_flow_summary'
        ],
        'starter': [
            # All free features
            'property_overview',
            'property_photos',
            'financial_summary', 
            'cash_flow_summary',
            # Plus starter features
            'investment_metrics',
            'break_even_analysis',
            'future_projections',
            'rent_estimate'
        ],
        'pro': [
            # All previous features
            'property_overview',
            'property_photos',
            'financial_summary',
            'cash_flow_summary',
            'investment_metrics', 
            'break_even_analysis',
            'future_projections',
            'rent_estimate',
            # Plus pro features
            'zip_search',
            'ai_analysis',
            'market_analysis',
            'value_add_blueprints',
            'risk_assessment',
            'dscr_qualification',
            'mortgage_analysis',
            'detailed_analysis',
            'raw_output',
            'buy_hold_projections'
        ],
        'admin': list(ALL_FEATURES.keys())  # Admin gets everything
    }
    
    @classmethod
    def user_can_access_feature(cls, user_tier, feature_name):
        """
        Check if a user with the given tier can access a specific feature.
        
        Args:
            user_tier (str): User's subscription tier ('free', 'starter', 'pro', 'admin')
            feature_name (str): Name of the feature to check
            
        Returns:
            bool: True if user can access the feature, False otherwise
        """
        # Admin always has access
        if user_tier == 'admin':
            return True
            
        # Check if user's tier has access to this feature
        tier_features = cls.TIER_ACCESS.get(user_tier, [])
        return feature_name in tier_features
    
    @classmethod
    def get_user_features(cls, user_tier):
        """
        Get all features available to a user's tier.
        
        Args:
            user_tier (str): User's subscription tier
            
        Returns:
            list: List of feature names the user can access
        """
        return cls.TIER_ACCESS.get(user_tier, [])
    
    @classmethod
    def get_required_tier_for_feature(cls, feature_name):
        """
        Get the minimum tier required to access a feature.
        
        Args:
            feature_name (str): Name of the feature
            
        Returns:
            str: Minimum tier required ('free', 'starter', 'pro')
        """
        feature_info = cls.ALL_FEATURES.get(feature_name, {})
        return feature_info.get('tier_required', 'pro')
    
    @classmethod
    def get_feature_info(cls, feature_name):
        """
        Get detailed information about a feature.
        
        Args:
            feature_name (str): Name of the feature
            
        Returns:
            dict: Feature information including name, description, tier_required
        """
        return cls.ALL_FEATURES.get(feature_name, {})
    
    @classmethod
    def should_show_gate(cls, user_tier, feature_name):
        """
        Determine if a gating overlay should be shown for a feature.
        
        Args:
            user_tier (str): User's subscription tier
            feature_name (str): Name of the feature
            
        Returns:
            bool: True if gate should be shown, False if user has access
        """
        # Never show gates for admin users
        if user_tier == 'admin':
            return False
            
        # Show gate if user doesn't have access to the feature
        return not cls.user_can_access_feature(user_tier, feature_name)
    
    @classmethod
    def get_upgrade_tier_for_feature(cls, feature_name):
        """
        Get the tier a user needs to upgrade to for accessing a feature.
        
        Args:
            feature_name (str): Name of the feature
            
        Returns:
            str: Tier needed for access ('starter', 'pro')
        """
        required_tier = cls.get_required_tier_for_feature(feature_name)
        
        # Map to user-friendly upgrade targets
        upgrade_mapping = {
            'starter': 'starter',
            'pro': 'pro'
        }
        
        return upgrade_mapping.get(required_tier, 'pro')
    
    @classmethod
    def get_tier_display_name(cls, tier):
        """
        Get display name for a tier.
        
        Args:
            tier (str): Tier name
            
        Returns:
            str: Display name
        """
        display_names = {
            'free': 'Free',
            'starter': 'Starter',
            'pro': 'Pro', 
            'admin': 'Admin'
        }
        return display_names.get(tier, 'Pro')
    
    @classmethod
    def get_tier_benefits(cls, tier):
        """
        Get benefits/features for a specific tier.
        
        Args:
            tier (str): Tier name
            
        Returns:
            list: List of benefit descriptions
        """
        benefits = {
            'starter': [
                '20 searches/month',
                '1 zip code search/month',
                'Investment metrics',
                'Cash flow analysis',
                'Future projections'
            ],
            'pro': [
                '75 searches/month', 
                '5 zip code searches/month',
                'AI insights',
                'Advanced projections',
                'Market analysis',
                'Risk assessment'
            ]
        }
        return benefits.get(tier, [])


# Template helper functions for easy use in Jinja2 templates
def check_feature_access(user_tier, feature_name):
    """Template helper to check feature access"""
    return TierFeatureMapping.user_can_access_feature(user_tier, feature_name)

def should_gate_feature(user_tier, feature_name):
    """Template helper to determine if feature should be gated"""
    return TierFeatureMapping.should_show_gate(user_tier, feature_name)

def get_upgrade_tier(feature_name):
    """Template helper to get required upgrade tier"""
    return TierFeatureMapping.get_upgrade_tier_for_feature(feature_name)

def get_tier_name(tier):
    """Template helper to get tier display name"""
    return TierFeatureMapping.get_tier_display_name(tier)

def get_tier_benefits(tier):
    """Template helper to get tier benefits"""
    return TierFeatureMapping.get_tier_benefits(tier) 