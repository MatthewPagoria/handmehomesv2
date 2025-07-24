"""
Bulletproof Subscription Tier Service
=====================================

This service provides a simple, reliable tier management system that works
with the existing user management infrastructure without breaking functionality.
"""

from typing import Dict, List, Optional, Any
from datetime import datetime


class TierService:
    """
    Simplified tier service that manages subscription tiers and feature access.
    
    This service is designed to be bulletproof and work with the existing
    user management system without requiring complex database migrations.
    """
    
    # Tier definitions with strict feature access rules
    TIERS = {
        'free': {
            'name': 'Free',
            'display_name': 'Free',
            'price': 0.00,
            'searches_per_month': 3,
            'zip_searches_per_month': 0,  # No ZIP searches for free tier
            'features': {
                'property_overview': True,
                'property_photos': True,
                'financial_summary': True,
                'cash_flow_summary': True,
                'investment_metrics': False,
                'break_even_analysis': False,
                'future_projections': False,
                'rent_estimate': False,
                'ai_analysis': False,
                'market_analysis': False,
                'value_add_blueprints': False,
                'risk_assessment': False,
                'dscr_qualification': False,
                'mortgage_analysis': False,
                'detailed_analysis': False,
                'raw_output': False,
                'buy_hold_projections': False,
                'pdf_export': False,
                'sensitivity_analysis': False,
                'zip_search': False  # ZIP search not available for free tier
            }
        },
        'starter': {
            'name': 'Starter',
            'display_name': 'Starter',
            'price': 20.00,
            'searches_per_month': 20,
            'zip_searches_per_month': 1,  # Updated: 1 ZIP search per month for starter
            'features': {
                'property_overview': True,
                'property_photos': True,
                'financial_summary': True,
                'cash_flow_summary': True,
                'investment_metrics': True,
                'break_even_analysis': True,
                'future_projections': True,
                'rent_estimate': True,
                'ai_analysis': False,
                'market_analysis': False,
                'value_add_blueprints': False,
                'risk_assessment': False,
                'dscr_qualification': False,
                'mortgage_analysis': False,
                'detailed_analysis': False,
                'raw_output': False,
                'buy_hold_projections': False,
                'pdf_export': False,
                'sensitivity_analysis': False,
                'zip_search': True  # ZIP search available for starter
            }
        },
        'pro': {
            'name': 'Pro',
            'display_name': 'Pro',
            'price': 50.00,
            'searches_per_month': 75,
            'zip_searches_per_month': 5,  # Updated: 5 ZIP searches per month for pro
            'features': {
                'property_overview': True,
                'property_photos': True,
                'financial_summary': True,
                'cash_flow_summary': True,
                'investment_metrics': True,
                'break_even_analysis': True,
                'future_projections': True,
                'rent_estimate': True,
                'ai_analysis': True,
                'market_analysis': True,
                'value_add_blueprints': True,
                'risk_assessment': True,
                'dscr_qualification': True,
                'mortgage_analysis': True,
                'detailed_analysis': True,
                'raw_output': True,
                'buy_hold_projections': True,
                'pdf_export': True,
                'sensitivity_analysis': True,
                'zip_search': True  # ZIP search available for pro
            }
        },
        'enterprise': {
            'name': 'Enterprise',
            'display_name': 'Enterprise',
            'price': 100.00,
            'searches_per_month': 200,
            'zip_searches_per_month': 12,  # 12 ZIP searches per month for enterprise
            'features': {
                'property_overview': True,
                'property_photos': True,
                'financial_summary': True,
                'cash_flow_summary': True,
                'investment_metrics': True,
                'break_even_analysis': True,
                'future_projections': True,
                'rent_estimate': True,
                'ai_analysis': True,
                'market_analysis': True,
                'value_add_blueprints': True,
                'risk_assessment': True,
                'dscr_qualification': True,
                'mortgage_analysis': True,
                'detailed_analysis': True,
                'raw_output': True,
                'buy_hold_projections': True,
                'pdf_export': True,
                'sensitivity_analysis': True,
                'zip_search': True,  # ZIP search available for enterprise
                'team_management': True,
                'api_access': True,
                'white_label': True,
                'priority_support': True
            }
        },
        'admin': {
            'name': 'Admin',
            'display_name': 'Admin',
            'price': 0.00,
            'searches_per_month': 999999,  # Unlimited
            'zip_searches_per_month': 999999,  # Unlimited ZIP searches for admin
            'features': {
                'property_overview': True,
                'property_photos': True,
                'financial_summary': True,
                'cash_flow_summary': True,
                'investment_metrics': True,
                'break_even_analysis': True,
                'future_projections': True,
                'rent_estimate': True,
                'ai_analysis': True,
                'market_analysis': True,
                'value_add_blueprints': True,
                'risk_assessment': True,
                'dscr_qualification': True,
                'mortgage_analysis': True,
                'detailed_analysis': True,
                'raw_output': True,
                'buy_hold_projections': True,
                'pdf_export': True,
                'sensitivity_analysis': True,
                'zip_search': True  # ZIP search available for admin
            }
        }
    }
    
    def __init__(self):
        """Initialize the tier service"""
        pass
    
    def get_user_tier(self, user) -> str:
        """
        Get the user's current tier.
        
        Args:
            user: User object (can be None for unauthenticated users)
            
        Returns:
            str: User's tier ('free', 'starter', 'pro', 'admin')
        """
        if not user:
            return 'free'
        
        # Use the user's get_subscription_tier method if available (handles admin auto-assignment)
        if hasattr(user, 'get_subscription_tier') and callable(user.get_subscription_tier):
            tier = user.get_subscription_tier()
        elif hasattr(user, 'subscription_tier'):
            tier = user.subscription_tier
        else:
            return 'free'
        
        # If user hasn't selected a tier yet, they're considered 'free'
        if tier is None:
            return 'free'
        
        # Validate tier exists
        if tier not in self.TIERS:
            return 'free'
        
        return tier
    
    def refresh_user_tier(self, user):
        """
        Force refresh user tier information from the database.
        
        This method ensures that the user object has the most up-to-date tier information.
        It's useful after subscription changes to ensure the session is updated.
        
        Args:
            user: User object to refresh
            
        Returns:
            str: Updated user tier
        """
        if not user or not hasattr(user, 'email'):
            return 'free'
        
        try:
            # Import here to avoid circular imports
            from user_accounts_manager import FileBasedUserManager
            
            # Get fresh user data from database
            user_manager = FileBasedUserManager()
            fresh_user = user_manager.get_user(user.email)
            
            if fresh_user:
                # Update the current user object with fresh data
                user.subscription_tier = fresh_user.subscription_tier
                user.subscription_status = fresh_user.subscription_status
                user.search_cap = fresh_user.search_cap
                user.search_count = fresh_user.search_count
                
                print(f"[DEBUG] Tier service: Refreshed user {user.email} with tier {user.subscription_tier}")
                
                return self.get_user_tier(user)
            else:
                print(f"[DEBUG] Tier service: Failed to refresh user {user.email} - not found in database")
                return 'free'
                
        except Exception as e:
            print(f"[DEBUG] Tier service: Error refreshing user tier: {e}")
            return self.get_user_tier(user)
    
    def has_feature_access(self, user, feature_name: str) -> bool:
        """
        Check if a user has access to a specific feature.
        
        Args:
            user: User object
            feature_name: Name of the feature to check
            
        Returns:
            bool: True if user has access, False otherwise
        """
        user_tier = self.get_user_tier(user)
        tier_config = self.TIERS.get(user_tier, self.TIERS['free'])
        
        return tier_config['features'].get(feature_name, False)
    
    def get_tier_config(self, tier_name: str) -> Dict[str, Any]:
        """
        Get configuration for a specific tier.
        
        Args:
            tier_name: Name of the tier
            
        Returns:
            Dict containing tier configuration
        """
        return self.TIERS.get(tier_name, self.TIERS['free'])
    
    def get_user_features(self, user) -> List[str]:
        """
        Get list of features the user has access to.
        
        Args:
            user: User object
            
        Returns:
            List of feature names the user can access
        """
        user_tier = self.get_user_tier(user)
        tier_config = self.TIERS.get(user_tier, self.TIERS['free'])
        
        return [feature for feature, has_access in tier_config['features'].items() if has_access]
    
    def get_locked_features(self, user) -> List[str]:
        """
        Get list of features the user doesn't have access to.
        
        Args:
            user: User object
            
        Returns:
            List of feature names the user cannot access
        """
        user_tier = self.get_user_tier(user)
        tier_config = self.TIERS.get(user_tier, self.TIERS['free'])
        
        return [feature for feature, has_access in tier_config['features'].items() if not has_access]
    
    def get_upgrade_tier(self, current_tier: str) -> Optional[str]:
        """
        Get the next tier that a user can upgrade to.
        
        Args:
            current_tier: Current tier name
            
        Returns:
            Next tier name or None if already at highest tier
        """
        tier_hierarchy = ['free', 'starter', 'pro', 'enterprise', 'admin']
        
        try:
            current_index = tier_hierarchy.index(current_tier)
            if current_index < len(tier_hierarchy) - 1:
                return tier_hierarchy[current_index + 1]
        except ValueError:
            pass
        
        return None
    
    def get_tier_info_for_feature(self, feature_name: str) -> Dict[str, Any]:
        """
        Get information about which tier is required for a feature.
        
        Args:
            feature_name: Name of the feature
            
        Returns:
            Dict with tier information
        """
        for tier_name, tier_config in self.TIERS.items():
            if tier_config['features'].get(feature_name, False):
                return {
                    'required_tier': tier_name,
                    'tier_name': tier_config['name'],
                    'tier_price': tier_config['price']
                }
        
        return {
            'required_tier': 'pro',
            'tier_name': 'Pro',
            'tier_price': 50.00
        }
    
    def can_user_search(self, user) -> bool:
        """
        BULLETPROOF search limit enforcement for both tier limits and admin-set limits.
        
        Args:
            user: User object
            
        Returns:
            bool: True if user can search, False otherwise
        """
        if not user:
            return False
        
        # Admin users can always search (but still respect their admin-set caps if any)
        is_admin = (hasattr(user, 'is_admin') and user.is_admin) or \
                  (hasattr(user, 'is_specific_admin') and callable(user.is_specific_admin) and user.is_specific_admin())
        
        # Users with admin tier get unlimited access
        user_tier = self.get_user_tier(user)
        if user_tier == 'admin':
            return True
        
        # Get current search count and limits
        search_count = getattr(user, 'search_count', 0)
        
        # Check admin-set search cap first (this overrides tier limits)
        admin_search_cap = getattr(user, 'search_cap', None)
        if admin_search_cap is not None:
            # Admin-set cap takes precedence, but admins can bypass their own caps
            if not is_admin and search_count >= admin_search_cap:
                return False
        
        # Check tier-based limits
        user_tier = self.get_user_tier(user)
        tier_config = self.TIERS.get(user_tier, self.TIERS['free'])
        tier_search_limit = tier_config['searches_per_month']
        
        # If no admin cap is set, use tier limit
        if admin_search_cap is None:
            if not is_admin and search_count >= tier_search_limit:
                return False
        
        # Double-check with user's can_search method if available
        if hasattr(user, 'can_search') and callable(user.can_search):
            user_can_search = user.can_search()
            if not is_admin and not user_can_search:
                return False
        
        return True
    
    def get_search_usage_info(self, user) -> Dict[str, Any]:
        """
        Get comprehensive search usage information respecting both tier and admin limits.
        
        Args:
            user: User object
            
        Returns:
            Dict with search usage info including real usage reset data
        """
        if not user:
            return {
                'searches_used': 0,
                'searches_limit': 0,
                'searches_remaining': 0,
                'can_search': False,
                'limit_type': 'none',
                'days_until_reset': 30
            }
        
        # Check if user is admin
        is_admin = (hasattr(user, 'is_admin') and user.is_admin) or \
                  (hasattr(user, 'is_specific_admin') and callable(user.is_specific_admin) and user.is_specific_admin())
        
        # Get real usage reset information from user manager
        days_until_reset = 30  # Default fallback
        try:
            from user_accounts_manager import FileBasedUserManager
            user_manager = FileBasedUserManager()
            usage_info = user_manager.get_user_usage_info(user.email)
            if usage_info:
                days_until_reset = usage_info.get('days_until_reset', 30)
        except Exception as e:
            print(f"[DEBUG] Failed to get usage reset info: {e}")
            # Try to get it directly from user object if available
            if hasattr(user, 'get_days_until_reset') and callable(user.get_days_until_reset):
                days_until_reset = user.get_days_until_reset()
        
        # Get current search count
        searches_used = getattr(user, 'search_count', 0)
        
        # Get admin-set search cap
        admin_search_cap = getattr(user, 'search_cap', None)
        
        # Get tier-based limits
        user_tier = self.get_user_tier(user)
        tier_config = self.TIERS.get(user_tier, self.TIERS['free'])
        tier_search_limit = tier_config['searches_per_month']
        
        # Admin tier users get unlimited access
        if user_tier == 'admin':
            return {
                'searches_used': searches_used,
                'searches_limit': 999999,  # Unlimited
                'searches_remaining': 999999,
                'can_search': True,
                'limit_type': 'unlimited',
                'user_tier': user_tier,
                'is_admin': is_admin,
                'tier_limit': tier_search_limit,
                'admin_cap': admin_search_cap,
                'days_until_reset': days_until_reset
            }
        
        # Determine which limit applies
        if admin_search_cap is not None:
            # Admin-set cap takes precedence
            searches_limit = admin_search_cap
            limit_type = 'admin_set'
        else:
            # Use tier limit
            searches_limit = tier_search_limit
            limit_type = 'tier_based'
        
        searches_remaining = max(0, searches_limit - searches_used)
        
        return {
            'searches_used': searches_used,
            'searches_limit': searches_limit,
            'searches_remaining': searches_remaining,
            'can_search': self.can_user_search(user),
            'limit_type': limit_type,
            'user_tier': user_tier,
            'is_admin': is_admin,
            'tier_limit': tier_search_limit,
            'admin_cap': admin_search_cap,
            'days_until_reset': days_until_reset
        }
    
    def get_all_tiers(self) -> Dict[str, Dict[str, Any]]:
        """
        Get all available tiers.
        
        Returns:
            Dict of all tier configurations
        """
        return self.TIERS.copy()
    
    def should_show_upgrade_prompt(self, user, feature_name: str) -> bool:
        """
        Check if an upgrade prompt should be shown for a feature.
        
        Args:
            user: User object
            feature_name: Name of the feature
            
        Returns:
            bool: True if upgrade prompt should be shown
        """
        return not self.has_feature_access(user, feature_name)
    
    def get_upgrade_message(self, user, feature_name: str) -> str:
        """
        Get upgrade message for a specific feature.
        
        Args:
            user: User object
            feature_name: Name of the feature
            
        Returns:
            str: Upgrade message
        """
        if self.has_feature_access(user, feature_name):
            return ""
        
        tier_info = self.get_tier_info_for_feature(feature_name)
        current_tier = self.get_user_tier(user)
        
        if current_tier == 'free':
            return f"Upgrade to {tier_info['tier_name']} to unlock this feature"
        elif current_tier == 'starter':
            return f"Upgrade to {tier_info['tier_name']} to access advanced features"
        else:
            return f"This feature requires {tier_info['tier_name']} plan"
    
    def can_user_zip_search(self, user) -> bool:
        """
        BULLETPROOF ZIP search limit enforcement for both tier limits and admin-set limits.
        
        Args:
            user: User object
            
        Returns:
            bool: True if user can search, False otherwise
        """
        if not user:
            return False
        
        # Check if user has ZIP search feature access first
        if not self.has_feature_access(user, 'zip_search'):
            return False
        
        # Admin users can always search (but still respect their admin-set caps if any)
        is_admin = (hasattr(user, 'is_admin') and user.is_admin) or \
                  (hasattr(user, 'is_specific_admin') and callable(user.is_specific_admin) and user.is_specific_admin())
        
        # Users with admin tier get unlimited access
        user_tier = self.get_user_tier(user)
        if user_tier == 'admin':
            return True
        
        # Get current ZIP search count and limits
        zip_search_count = getattr(user, 'zip_search_count', 0)
        
        # Check admin-set ZIP search cap first (this overrides tier limits)
        admin_zip_search_cap = getattr(user, 'zip_search_cap', None)
        if admin_zip_search_cap is not None:
            # Admin-set cap takes precedence, but admins can bypass their own caps
            if not is_admin and zip_search_count >= admin_zip_search_cap:
                return False
        
        # Check tier-based limits
        tier_config = self.TIERS.get(user_tier, self.TIERS['free'])
        tier_zip_search_limit = tier_config['zip_searches_per_month']
        
        # If no admin cap is set, use tier limit
        if admin_zip_search_cap is None:
            if not is_admin and zip_search_count >= tier_zip_search_limit:
                return False
        
        return True
    
    def get_zip_search_usage_info(self, user) -> Dict[str, Any]:
        """
        Get comprehensive ZIP search usage information respecting both tier and admin limits.
        
        Args:
            user: User object
            
        Returns:
            Dict with ZIP search usage info including real usage reset data
        """
        if not user:
            return {
                'zip_searches_used': 0,
                'zip_searches_limit': 0,
                'zip_searches_remaining': 0,
                'can_zip_search': False,
                'has_feature_access': False,
                'limit_type': 'none',
                'days_until_reset': 30
            }
        
        # Check if user has ZIP search feature access
        has_feature_access = self.has_feature_access(user, 'zip_search')
        
        # Check if user is admin
        is_admin = (hasattr(user, 'is_admin') and user.is_admin) or \
                  (hasattr(user, 'is_specific_admin') and callable(user.is_specific_admin) and user.is_specific_admin())
        
        # Get real usage reset information from user manager
        days_until_reset = 30  # Default fallback
        try:
            from user_accounts_manager import FileBasedUserManager
            user_manager = FileBasedUserManager()
            usage_info = user_manager.get_user_usage_info(user.email)
            if usage_info:
                days_until_reset = usage_info.get('days_until_reset', 30)
        except Exception as e:
            print(f"[DEBUG] Failed to get usage reset info: {e}")
            # Try to get it directly from user object if available
            if hasattr(user, 'get_days_until_reset') and callable(user.get_days_until_reset):
                days_until_reset = user.get_days_until_reset()
        
        # Get current ZIP search count
        zip_searches_used = getattr(user, 'zip_search_count', 0)
        
        # Get admin-set ZIP search cap
        admin_zip_search_cap = getattr(user, 'zip_search_cap', None)
        
        # Get tier-based limits
        user_tier = self.get_user_tier(user)
        tier_config = self.TIERS.get(user_tier, self.TIERS['free'])
        tier_zip_search_limit = tier_config['zip_searches_per_month']
        
        # Users with admin tier OR admin flag get unlimited access
        if user_tier == 'admin' or is_admin:
            return {
                'zip_searches_used': zip_searches_used,
                'zip_searches_limit': 999999,  # Unlimited
                'zip_searches_remaining': 999999,
                'can_zip_search': True,
                'has_feature_access': True,
                'limit_type': 'unlimited',
                'user_tier': user_tier,
                'is_admin': is_admin,
                'tier_limit': tier_zip_search_limit,
                'admin_cap': admin_zip_search_cap,
                'days_until_reset': days_until_reset
            }
        
        # Determine which limit applies
        if admin_zip_search_cap is not None:
            # Admin-set cap takes precedence
            zip_searches_limit = admin_zip_search_cap
            limit_type = 'admin_set'
        else:
            # Use tier limit
            zip_searches_limit = tier_zip_search_limit
            limit_type = 'tier_based'
        
        zip_searches_remaining = max(0, zip_searches_limit - zip_searches_used)
        
        return {
            'zip_searches_used': zip_searches_used,
            'zip_searches_limit': zip_searches_limit,
            'zip_searches_remaining': zip_searches_remaining,
            'can_zip_search': self.can_user_zip_search(user),
            'has_feature_access': has_feature_access,
            'limit_type': limit_type,
            'user_tier': user_tier,
            'is_admin': is_admin,
            'tier_limit': tier_zip_search_limit,
            'admin_cap': admin_zip_search_cap,
            'days_until_reset': days_until_reset
        }


# Create global instance
tier_service = TierService() 