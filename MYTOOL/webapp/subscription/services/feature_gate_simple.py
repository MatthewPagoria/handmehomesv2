"""
Simplified Feature Gate Service
==============================

Works with the existing user system and subscription configuration
without requiring full database setup.
"""

from ..config import SUBSCRIPTION_TIERS, FEATURE_GATES, get_conversion_message


class SimpleFeatureGateService:
    """
    Simplified feature gate service that works with configuration
    and the existing user system.
    """
    
    def __init__(self):
        self.tiers = SUBSCRIPTION_TIERS
        self.gates = FEATURE_GATES
    
    def get_user_tier(self, user_email: str) -> str:
        """Get user's subscription tier (defaults to free)"""
        # For now, all users are free tier
        # This can be enhanced later with database lookup
        return 'free'
    
    def can_access_feature(self, user_email: str, feature_name: str) -> bool:
        """Check if user can access a specific feature"""
        user_tier = self.get_user_tier(user_email)
        feature_config = self.gates.get(feature_name, {})
        allowed_tiers = feature_config.get('tiers', [])
        
        return user_tier in allowed_tiers
    
    def get_user_features(self, user_email: str) -> list:
        """Get list of features user can access"""
        user_tier = self.get_user_tier(user_email)
        tier_config = self.tiers.get(user_tier, self.tiers['free'])
        
        return tier_config.get('features', [])
    
    def get_upgrade_message(self, feature_name: str) -> dict:
        """Get upgrade message for a locked feature"""
        upgrade_tier, message = get_conversion_message(feature_name)
        
        return {
            'feature': feature_name,
            'message': message,
            'upgrade_tier': upgrade_tier,
            'tier_config': self.tiers.get(upgrade_tier, self.tiers['starter'])
        }
    
    def check_feature_access_with_prompt(self, user_email: str, feature_name: str) -> dict:
        """Check feature access and return upgrade prompt if needed"""
        has_access = self.can_access_feature(user_email, feature_name)
        
        if has_access:
            return {'has_access': True}
        else:
            return {
                'has_access': False,
                'upgrade_prompt': self.get_upgrade_message(feature_name)
            }


class SimpleUsageService:
    """
    Simplified usage service that works with existing user system.
    """
    
    def __init__(self):
        self.tiers = SUBSCRIPTION_TIERS
    
    def get_tier_limits(self, tier_id: str) -> dict:
        """Get usage limits for a tier"""
        tier_config = self.tiers.get(tier_id, self.tiers['free'])
        
        return {
            'searches_per_month': tier_config.get('searches_per_month', 3),
            'zip_searches_per_month': tier_config.get('zip_searches_per_month', 0),
            'api_calls_per_month': tier_config.get('api_calls_per_month', 0),
            'team_members': tier_config.get('team_members', 1)
        }
    
    def get_current_usage(self, user_email: str) -> dict:
        """Get current usage stats (simplified)"""
        # For now, return placeholder values
        # This can be enhanced with actual tracking
        return {
            'property_searches': 0,
            'zip_searches': 0,
            'api_calls': 0,
            'pdf_exports': 0
        }
    
    def check_usage_limits(self, user_email: str, usage_type: str) -> dict:
        """Check if user has remaining usage quota"""
        user_tier = 'free'  # Default for now
        limits = self.get_tier_limits(user_tier)
        current = self.get_current_usage(user_email)
        
        limit_key = f"{usage_type}s_per_month"
        current_key = f"{usage_type}s"
        
        limit = limits.get(limit_key, 0)
        used = current.get(current_key, 0)
        
        return {
            'allowed': used < limit,
            'used': used,
            'limit': limit,
            'remaining': max(0, limit - used)
        }
    
    def record_usage(self, user_email: str, usage_type: str, metadata: dict = None) -> bool:
        """Record usage (simplified - just return True for now)"""
        # This would normally update database
        # For now, just return success
        return True
    
    def get_days_until_reset(self, user_email: str) -> int:
        """Get days until usage resets using real user data"""
        try:
            # Import user manager to get real reset data
            from user_accounts_manager import FileBasedUserManager
            user_manager = FileBasedUserManager()
            
            # Get usage info with real reset date
            usage_info = user_manager.get_user_usage_info(user_email)
            if usage_info:
                return usage_info.get('days_until_reset', 30)
            
            # Fallback: try to get user directly
            user = user_manager.get_user(user_email)
            if user and hasattr(user, 'get_days_until_reset'):
                return user.get_days_until_reset()
                
        except Exception as e:
            print(f"[DEBUG] SimpleUsageService: Failed to get real reset data: {e}")
        
        # Default fallback
        return 30


class SimpleStripeService:
    """
    Simplified Stripe service placeholder.
    """
    
    def __init__(self, api_key: str = None, webhook_secret: str = None):
        self.api_key = api_key
        self.webhook_secret = webhook_secret
    
    def create_checkout_session(self, **kwargs):
        """Placeholder for Stripe checkout session"""
        return {'url': '/pricing'}  # Redirect to pricing for now
    
    def create_customer_portal_session(self, **kwargs):
        """Placeholder for customer portal"""
        return {'url': '/subscription/dashboard'}


class SimpleBillingService:
    """
    Simplified billing service placeholder.
    """
    
    def __init__(self, stripe_service):
        self.stripe_service = stripe_service


class SimpleAnalyticsService:
    """
    Simplified analytics service placeholder.
    """
    
    def get_revenue_metrics(self):
        """Placeholder revenue metrics"""
        return {
            'mrr': 0,
            'arr': 0,
            'customers': 0,
            'growth_rate': 0
        } 