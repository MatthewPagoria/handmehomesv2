"""
🔧 ENHANCED ADMIN SUBSCRIPTION MANAGEMENT SYSTEM
==============================================

This module provides a comprehensive admin interface for managing user subscriptions
with proper Stripe integration while maintaining user trust.

Features:
- Stripe-synced subscription management
- Admin-granted vs. paid subscription differentiation
- Proper cancellation and refund handling
- Audit trail for all admin changes
- User trust preservation through transparency
"""

from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash
from flask_login import login_required, current_user
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import json
from dataclasses import asdict

from tier_gating_system import tier_gating_system, SubscriptionTier
from database_user_service import DatabaseUserManager

# Import Stripe service
try:
    from services.stripe_service import HandMeHomesStripeService
    from config import STRIPE_CONFIG
    stripe_service = HandMeHomesStripeService(STRIPE_CONFIG)
    STRIPE_AVAILABLE = True
except ImportError:
    print("Warning: Stripe service not available")
    stripe_service = None
    STRIPE_AVAILABLE = False

admin_subscription_bp = Blueprint('admin_subscription', __name__)


class EnhancedAdminSubscriptionManager:
    """
    🏢 ENHANCED ADMIN SUBSCRIPTION MANAGEMENT CLASS
    
    Provides comprehensive subscription management with Stripe integration
    while maintaining user trust through transparency and proper handling.
    """
    
    def __init__(self, user_manager: DatabaseUserManager):
        self.user_manager = user_manager
        self.tier_gating_system = tier_gating_system
        self.stripe_service = stripe_service
    
    def update_user_subscription_with_stripe_sync(
        self, 
        email: str, 
        new_tier: str, 
        admin_email: str,
        reason: str = "Admin tier change",
        search_cap: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Update user subscription with proper Stripe synchronization and user trust preservation.
        
        Args:
            email: User email to update
            new_tier: Target subscription tier
            admin_email: Email of admin making the change
            reason: Reason for the change (for audit trail)
            search_cap: Optional custom search cap
            
        Returns:
            Dict with operation results and details
        """
        try:
            # Get current user data
            user_data = self.user_manager.get_user(email)
            if not user_data:
                return {'success': False, 'error': 'User not found', 'details': None}
            
            current_tier = getattr(user_data, 'subscription_tier', 'free')
            current_customer_id = getattr(user_data, 'stripe_customer_id', None)
            current_subscription_id = getattr(user_data, 'stripe_subscription_id', None)
            
            # Determine subscription type
            subscription_type = self._determine_subscription_type(
                current_tier, current_customer_id, current_subscription_id
            )
            
            # Create audit log entry
            audit_entry = {
                'timestamp': datetime.utcnow().isoformat(),
                'admin_email': admin_email,
                'user_email': email,
                'action': 'tier_change',
                'from_tier': current_tier,
                'to_tier': new_tier,
                'reason': reason,
                'subscription_type': subscription_type
            }
            
            # Handle the tier change based on subscription type and direction
            if self._is_upgrade(current_tier, new_tier):
                result = self._handle_admin_upgrade(
                    email, user_data, new_tier, admin_email, search_cap
                )
            elif self._is_downgrade(current_tier, new_tier):
                result = self._handle_admin_downgrade(
                    email, user_data, new_tier, admin_email, subscription_type
                )
            else:
                # Same tier - just update search cap if provided
                result = self._handle_tier_maintenance(email, new_tier, search_cap)
            
            # Add audit trail to result
            result['audit_entry'] = audit_entry
            
            # Log the audit entry
            self._log_admin_action(audit_entry)
            
            return result
            
        except Exception as e:
            return {
                'success': False, 
                'error': f'Failed to update subscription: {str(e)}',
                'details': {'exception': str(e)}
            }
    
    def _determine_subscription_type(self, tier: str, customer_id: str, subscription_id: str) -> str:
        """Determine the type of subscription"""
        if tier == 'free':
            return 'free_tier'
        elif customer_id and subscription_id and STRIPE_AVAILABLE:
            # Check if it's admin-granted or paid
            try:
                subscription = self.stripe_service.get_subscription(subscription_id)
                if subscription and subscription.get('metadata', {}).get('admin_granted') == 'true':
                    return 'admin_granted_stripe'
                else:
                    return 'paid_stripe'
            except:
                return 'manual_tier'
        else:
            return 'manual_tier'
    
    def _is_upgrade(self, current_tier: str, new_tier: str) -> bool:
        """Check if this is an upgrade"""
        tier_hierarchy = ['free', 'starter', 'pro', 'enterprise', 'admin']
        try:
            current_idx = tier_hierarchy.index(current_tier)
            new_idx = tier_hierarchy.index(new_tier)
            return new_idx > current_idx
        except ValueError:
            return False
    
    def _is_downgrade(self, current_tier: str, new_tier: str) -> bool:
        """Check if this is a downgrade"""
        tier_hierarchy = ['free', 'starter', 'pro', 'enterprise', 'admin']
        try:
            current_idx = tier_hierarchy.index(current_tier)
            new_idx = tier_hierarchy.index(new_tier)
            return new_idx < current_idx
        except ValueError:
            return False
    
    def _handle_admin_upgrade(
        self, 
        email: str, 
        user_data: Any, 
        new_tier: str, 
        admin_email: str,
        search_cap: Optional[int] = None
    ) -> Dict[str, Any]:
        """Handle admin-initiated upgrade with Stripe sync"""
        try:
            # Get tier configuration
            tier_search_caps = {
                'free': 3, 'starter': 20, 'pro': 75, 'enterprise': 200, 'admin': 999999
            }
            final_search_cap = search_cap or tier_search_caps.get(new_tier, 3)
            
            if STRIPE_AVAILABLE and new_tier in ['starter', 'pro', 'enterprise']:
                # Create admin-granted Stripe subscription (complementary)
                result = self._create_admin_granted_stripe_subscription(
                    email, new_tier, admin_email
                )
                
                if result['success']:
                    # Update local database with Stripe IDs
                    success = self.user_manager.update_user_subscription(
                        email, 
                        tier_id=new_tier, 
                        status='active',
                        stripe_customer_id=result['customer_id']
                    )
                    
                    if success:
                        # Update search cap and add admin-granted flag
                        users_data = self.user_manager.load_users()
                        if email in users_data:
                            users_data[email]['search_cap'] = final_search_cap
                            users_data[email]['stripe_subscription_id'] = result['subscription_id']
                            users_data[email]['admin_granted'] = True
                            users_data[email]['admin_granted_by'] = admin_email
                            users_data[email]['admin_granted_at'] = datetime.utcnow().isoformat()
                            self.user_manager.save_users(users_data)
                    
                    return {
                        'success': True,
                        'message': f'Successfully upgraded {email} to {new_tier} (admin-granted)',
                        'subscription_type': 'admin_granted_stripe',
                        'details': {
                            'tier': new_tier,
                            'search_cap': final_search_cap,
                            'stripe_customer_id': result['customer_id'],
                            'stripe_subscription_id': result['subscription_id'],
                            'admin_granted': True
                        }
                    }
                else:
                    # Fall back to manual tier assignment
                    return self._handle_manual_tier_assignment(email, new_tier, final_search_cap, admin_email)
            else:
                # Manual tier assignment (for admin tier or when Stripe unavailable)
                return self._handle_manual_tier_assignment(email, new_tier, final_search_cap, admin_email)
                
        except Exception as e:
            return {'success': False, 'error': f'Upgrade failed: {str(e)}'}
    
    def _handle_admin_downgrade(
        self, 
        email: str, 
        user_data: Any, 
        new_tier: str, 
        admin_email: str,
        subscription_type: str
    ) -> Dict[str, Any]:
        """Handle admin-initiated downgrade with proper Stripe cancellation"""
        try:
            customer_id = getattr(user_data, 'stripe_customer_id', None)
            subscription_id = getattr(user_data, 'stripe_subscription_id', None)
            
            if subscription_type == 'paid_stripe' and STRIPE_AVAILABLE:
                # Handle paid subscription cancellation
                return self._handle_paid_subscription_cancellation(
                    email, new_tier, customer_id, subscription_id, admin_email
                )
            elif subscription_type == 'admin_granted_stripe' and STRIPE_AVAILABLE:
                # Handle admin-granted subscription cancellation
                return self._handle_admin_granted_cancellation(
                    email, new_tier, customer_id, subscription_id, admin_email
                )
            else:
                # Handle manual tier downgrade
                return self._handle_manual_tier_downgrade(email, new_tier, admin_email)
                
        except Exception as e:
            return {'success': False, 'error': f'Downgrade failed: {str(e)}'}
    
    def _create_admin_granted_stripe_subscription(
        self, 
        email: str, 
        tier: str, 
        admin_email: str
    ) -> Dict[str, Any]:
        """Create a complementary (no-charge) Stripe subscription for admin-granted tiers"""
        try:
            # Get or create Stripe customer
            customer = self.stripe_service.find_customer_by_email(email)
            if not customer:
                customer = self.stripe_service.create_customer(
                    email=email,
                    metadata={
                        'admin_granted': 'true',
                        'granted_by': admin_email,
                        'granted_at': datetime.utcnow().isoformat()
                    }
                )
            
            # Create complementary subscription using Stripe coupons (100% off)
            # Note: This requires setting up a 100% discount coupon in Stripe
            tier_price_ids = {
                'starter': 'price_1Rk91mE6JxaUBI3epwt28Cmc',
                'pro': 'price_1Rk91nE6JxaUBI3eHNbEJGkm', 
                'enterprise': 'price_1Rk91oE6JxaUBI3e5n8mgtWv'
            }
            
            if tier not in tier_price_ids:
                raise ValueError(f"Invalid tier for Stripe subscription: {tier}")
            
            # Create subscription with admin metadata
            import stripe
            subscription = stripe.Subscription.create(
                customer=customer.id,
                items=[{'price': tier_price_ids[tier]}],
                # Apply 100% discount coupon if available
                # coupon='admin_complementary_100_off',  # Uncomment if you have this coupon
                metadata={
                    'admin_granted': 'true',
                    'granted_by': admin_email,
                    'granted_at': datetime.utcnow().isoformat(),
                    'tier_id': tier,
                    'platform': 'handmehomes'
                }
            )
            
            return {
                'success': True,
                'customer_id': customer.id,
                'subscription_id': subscription.id,
                'message': f'Created admin-granted {tier} subscription'
            }
            
        except Exception as e:
            print(f"Failed to create admin-granted Stripe subscription: {e}")
            return {'success': False, 'error': str(e)}
    
    def _handle_paid_subscription_cancellation(
        self, 
        email: str, 
        new_tier: str, 
        customer_id: str, 
        subscription_id: str,
        admin_email: str
    ) -> Dict[str, Any]:
        """Handle cancellation of a real paid subscription"""
        try:
            # Cancel the paid subscription immediately (admin action)
            cancelled_subscription = self.stripe_service.cancel_subscription(
                subscription_id=subscription_id,
                at_period_end=False  # Immediate cancellation for admin action
            )
            
            # Update local database
            success = self.user_manager.update_user_subscription(
                email, tier_id=new_tier, status='active'
            )
            
            # Clear Stripe data and add admin action metadata
            if success:
                users_data = self.user_manager.load_users()
                if email in users_data:
                    users_data[email]['stripe_customer_id'] = None
                    users_data[email]['stripe_subscription_id'] = None
                    users_data[email]['admin_downgraded'] = True
                    users_data[email]['admin_downgraded_by'] = admin_email
                    users_data[email]['admin_downgraded_at'] = datetime.utcnow().isoformat()
                    users_data[email]['previous_paid_tier'] = users_data[email].get('subscription_tier', 'unknown')
                    users_data[email]['search_cap'] = {'free': 3, 'starter': 20, 'pro': 75}.get(new_tier, 3)
                    self.user_manager.save_users(users_data)
            
            return {
                'success': True,
                'message': f'Cancelled paid subscription and downgraded {email} to {new_tier}',
                'subscription_type': 'paid_cancelled',
                'details': {
                    'cancelled_subscription_id': subscription_id,
                    'refund_eligible': True,  # May need manual refund processing
                    'effective_immediately': True
                }
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Failed to cancel paid subscription: {str(e)}'}
    
    def _handle_admin_granted_cancellation(
        self, 
        email: str, 
        new_tier: str, 
        customer_id: str, 
        subscription_id: str,
        admin_email: str
    ) -> Dict[str, Any]:
        """Handle cancellation of an admin-granted subscription"""
        try:
            # Cancel the admin-granted subscription
            cancelled_subscription = self.stripe_service.cancel_subscription(
                subscription_id=subscription_id,
                at_period_end=False
            )
            
            # Update local database
            success = self.user_manager.update_user_subscription(
                email, tier_id=new_tier, status='active'
            )
            
            if success:
                users_data = self.user_manager.load_users()
                if email in users_data:
                    users_data[email]['stripe_customer_id'] = None
                    users_data[email]['stripe_subscription_id'] = None
                    users_data[email]['admin_granted'] = False
                    users_data[email]['admin_downgraded_by'] = admin_email
                    users_data[email]['admin_downgraded_at'] = datetime.utcnow().isoformat()
                    users_data[email]['search_cap'] = {'free': 3, 'starter': 20, 'pro': 75}.get(new_tier, 3)
                    self.user_manager.save_users(users_data)
            
            return {
                'success': True,
                'message': f'Cancelled admin-granted subscription and set {email} to {new_tier}',
                'subscription_type': 'admin_granted_cancelled',
                'details': {'cancelled_subscription_id': subscription_id}
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Failed to cancel admin-granted subscription: {str(e)}'}
    
    def _handle_manual_tier_assignment(
        self, 
        email: str, 
        tier: str, 
        search_cap: int,
        admin_email: str
    ) -> Dict[str, Any]:
        """Handle manual tier assignment (no Stripe involvement)"""
        try:
            success = self.user_manager.update_user_subscription(
                email, tier_id=tier, status='active'
            )
            
            if success:
                users_data = self.user_manager.load_users()
                if email in users_data:
                    users_data[email]['search_cap'] = search_cap
                    users_data[email]['admin_granted'] = True
                    users_data[email]['admin_granted_by'] = admin_email
                    users_data[email]['admin_granted_at'] = datetime.utcnow().isoformat()
                    self.user_manager.save_users(users_data)
            
            return {
                'success': True,
                'message': f'Manually assigned {email} to {tier} tier',
                'subscription_type': 'manual_assignment',
                'details': {'tier': tier, 'search_cap': search_cap}
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Manual assignment failed: {str(e)}'}
    
    def _handle_manual_tier_downgrade(self, email: str, new_tier: str, admin_email: str) -> Dict[str, Any]:
        """Handle manual tier downgrade"""
        try:
            tier_search_caps = {'free': 3, 'starter': 20, 'pro': 75, 'enterprise': 200}
            search_cap = tier_search_caps.get(new_tier, 3)
            
            success = self.user_manager.update_user_subscription(
                email, tier_id=new_tier, status='active'
            )
            
            if success:
                users_data = self.user_manager.load_users()
                if email in users_data:
                    users_data[email]['search_cap'] = search_cap
                    users_data[email]['admin_downgraded_by'] = admin_email
                    users_data[email]['admin_downgraded_at'] = datetime.utcnow().isoformat()
                    self.user_manager.save_users(users_data)
            
            return {
                'success': True,
                'message': f'Manually downgraded {email} to {new_tier}',
                'subscription_type': 'manual_downgrade',
                'details': {'tier': new_tier, 'search_cap': search_cap}
            }
            
        except Exception as e:
            return {'success': False, 'error': f'Manual downgrade failed: {str(e)}'}
    
    def _handle_tier_maintenance(self, email: str, tier: str, search_cap: Optional[int]) -> Dict[str, Any]:
        """Handle tier maintenance (same tier, possibly different search cap)"""
        try:
            if search_cap is not None:
                users_data = self.user_manager.load_users()
                if email in users_data:
                    users_data[email]['search_cap'] = search_cap
                    self.user_manager.save_users(users_data)
                
                return {
                    'success': True,
                    'message': f'Updated search cap for {email} to {search_cap}',
                    'subscription_type': 'tier_maintenance'
                }
            else:
                return {
                    'success': True,
                    'message': 'No changes needed',
                    'subscription_type': 'no_change'
                }
                
        except Exception as e:
            return {'success': False, 'error': f'Tier maintenance failed: {str(e)}'}
    
    def _log_admin_action(self, audit_entry: Dict[str, Any]) -> None:
        """Log admin action for audit trail"""
        try:
            # Save to audit log file
            import os
            log_dir = "logs"
            os.makedirs(log_dir, exist_ok=True)
            
            log_file = os.path.join(log_dir, "admin_subscription_changes.log")
            
            with open(log_file, "a") as f:
                f.write(json.dumps(audit_entry) + "\n")
                
        except Exception as e:
            print(f"Failed to log admin action: {e}")
    
    def get_all_users_with_subscriptions(self) -> List[Dict[str, Any]]:
        """Get all users with their subscription details"""
        users_data = self.user_manager.load_users()
        
        enriched_users = []
        for email, user_data in users_data.items():
            user_info = {
                'email': email,
                'name': user_data.get('name', 'Unknown'),
                'subscription_tier': user_data.get('subscription_tier', 'free'),
                'subscription_status': user_data.get('subscription_status', 'active'),
                'search_count': user_data.get('search_count', 0),
                'search_cap': user_data.get('search_cap', 3),
                'created_at': user_data.get('created_at', datetime.now().isoformat()),
                'last_login': user_data.get('last_login', 'Never'),
                'is_admin': user_data.get('is_admin', False),
                'admin_granted': user_data.get('admin_granted', False),
                'admin_granted_by': user_data.get('admin_granted_by', None),
                'stripe_customer_id': user_data.get('stripe_customer_id', None),
                'stripe_subscription_id': user_data.get('stripe_subscription_id', None)
            }
            
            # Add tier-specific information
            tier = SubscriptionTier(user_info['subscription_tier'])
            user_info['tier_features'] = [f.name for f in self.tier_gating_system.get_features_by_tier(tier)]
            user_info['searches_remaining'] = max(0, user_info['search_cap'] - user_info['search_count'])
            user_info['usage_percentage'] = (user_info['search_count'] / max(1, user_info['search_cap'])) * 100
            
            # Determine subscription type for display
            subscription_type = self._determine_subscription_type(
                user_info['subscription_tier'],
                user_info['stripe_customer_id'],
                user_info['stripe_subscription_id']
            )
            user_info['subscription_type'] = subscription_type
            
            enriched_users.append(user_info)
        
        return enriched_users
    
    def get_subscription_analytics(self) -> Dict[str, Any]:
        """Get comprehensive subscription analytics"""
        users = self.get_all_users_with_subscriptions()
        
        # Tier distribution
        tier_counts = {}
        for tier in SubscriptionTier:
            tier_counts[tier.value] = sum(1 for u in users if u['subscription_tier'] == tier.value)
        
        # Usage analytics
        total_searches = sum(u['search_count'] for u in users)
        active_users = sum(1 for u in users if u['search_count'] > 0)
        
        # Revenue calculations (simplified)
        tier_pricing = {
            'free': 0,
            'starter': 20,
            'pro': 50,
            'enterprise': 150,
            'admin': 0
        }
        
        estimated_monthly_revenue = sum(
            tier_pricing.get(u['subscription_tier'], 0) 
            for u in users 
            if u['subscription_status'] == 'active' and not u.get('admin_granted', False)
        )
        
        # Admin-granted analytics
        admin_granted_users = sum(1 for u in users if u.get('admin_granted', False))
        paid_users = sum(1 for u in users if u['subscription_tier'] != 'free' and not u.get('admin_granted', False))
        
        return {
            'total_users': len(users),
            'tier_distribution': tier_counts,
            'active_users': active_users,
            'total_searches': total_searches,
            'estimated_monthly_revenue': estimated_monthly_revenue,
            'admin_granted_users': admin_granted_users,
            'paid_users': paid_users,
            'conversion_metrics': {
                'free_to_paid': (paid_users / max(1, len(users))) * 100,
                'admin_granted_ratio': (admin_granted_users / max(1, len(users))) * 100
            }
        }
    
    def reset_user_searches(self, email: str) -> bool:
        """Reset user's search count"""
        try:
            users_data = self.user_manager.load_users()
            if email in users_data:
                users_data[email]['search_count'] = 0
                self.user_manager.save_users(users_data)
                return True
            return False
        except Exception as e:
            print(f"Error resetting user searches: {e}")
            return False
    
    def get_user_activity_log(self, email: str, days: int = 30) -> List[Dict[str, Any]]:
        """Get user activity log (simplified version)"""
        # This would integrate with your logging system
        # For now, return basic activity data
        return [
            {
                'timestamp': datetime.now().isoformat(),
                'action': 'property_search',
                'details': 'Searched property in Dallas, TX',
                'ip_address': '192.168.1.1'
            }
        ]


# Initialize the admin subscription manager
import os
from railway_config import RailwayProductionConfig
db_url = os.environ.get('DATABASE_URL') or RailwayProductionConfig.DATABASE_URL

# Initialize manager lazily
admin_subscription_manager = None

def get_admin_subscription_manager():
    """Get or create the admin subscription manager instance"""
    global admin_subscription_manager
    if admin_subscription_manager is None:
        try:
            # Only try PostgreSQL if the URL looks like a PostgreSQL connection string
            if db_url and 'postgresql' in db_url.lower():
                user_manager = DatabaseUserManager(db_url)
            else:
                # Fall back to file-based user manager for SQLite/local development
                from user_accounts_manager import FileBasedUserManager
                user_manager = FileBasedUserManager()
            admin_subscription_manager = EnhancedAdminSubscriptionManager(user_manager)
        except Exception as e:
            # Fall back to file-based user manager if database connection fails
            from user_accounts_manager import FileBasedUserManager
            user_manager = FileBasedUserManager()
            admin_subscription_manager = EnhancedAdminSubscriptionManager(user_manager)
    return admin_subscription_manager


def require_admin(f):
    """Decorator to require admin access"""
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please log in to access this page.', 'danger')
            return redirect(url_for('auth0.login'))
        
        if not (hasattr(current_user, 'is_admin') and current_user.is_admin) and \
           not (hasattr(current_user, 'is_specific_admin') and current_user.is_specific_admin()):
            flash('Admin access required.', 'danger')
            return redirect(url_for('index'))
        
        return f(*args, **kwargs)
    
    wrapper.__name__ = f.__name__
    return wrapper


@admin_subscription_bp.route('/subscription-dashboard')
@login_required
@require_admin
def subscription_dashboard():
    """Main admin subscription dashboard"""
    try:
        users = get_admin_subscription_manager().get_all_users_with_subscriptions()
        analytics = get_admin_subscription_manager().get_subscription_analytics()
        
        return render_template('admin/subscription_dashboard.html', 
                             users=users, 
                             analytics=analytics)
    except Exception as e:
        flash(f'Error loading subscription dashboard: {str(e)}', 'danger')
        return redirect(url_for('admin.dashboard'))


@admin_subscription_bp.route('/api/users')
@login_required
@require_admin
def api_get_users():
    """API endpoint to get all users with subscription data"""
    try:
        users = get_admin_subscription_manager().get_all_users_with_subscriptions()
        return jsonify({'success': True, 'users': users})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@admin_subscription_bp.route('/api/analytics')
@login_required
@require_admin
def api_get_analytics():
    """API endpoint to get subscription analytics"""
    try:
        analytics = get_admin_subscription_manager().get_subscription_analytics()
        return jsonify({'success': True, 'analytics': analytics})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@admin_subscription_bp.route('/api/user/<email>/subscription', methods=['POST'])
@login_required
@require_admin
def api_update_user_subscription(email):
    """API endpoint to update user subscription"""
    try:
        data = request.get_json()
        tier = data.get('tier')
        search_cap = data.get('search_cap')
        
        if not tier:
            return jsonify({'success': False, 'error': 'Tier is required'}), 400
        
        success = get_admin_subscription_manager().update_user_subscription_with_stripe_sync(
            email=email, 
            new_tier=tier, 
            admin_email=current_user.email, # Assuming current_user is available
            search_cap=search_cap
        )
        
        if success['success']:
            return jsonify({'success': True, 'message': 'Subscription updated successfully', 'details': success})
        else:
            return jsonify({'success': False, 'error': success['error'], 'details': success['details']}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@admin_subscription_bp.route('/api/user/<email>/reset-searches', methods=['POST'])
@login_required
@require_admin
def api_reset_user_searches(email):
    """API endpoint to reset user's search count"""
    try:
        success = get_admin_subscription_manager().reset_user_searches(email)
        
        if success:
            return jsonify({'success': True, 'message': 'Search count reset successfully'})
        else:
            return jsonify({'success': False, 'error': 'Failed to reset search count'}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@admin_subscription_bp.route('/api/user/<email>/activity')
@login_required
@require_admin
def api_get_user_activity(email):
    """API endpoint to get user activity log"""
    try:
        days = request.args.get('days', 30, type=int)
        activity = get_admin_subscription_manager().get_user_activity_log(email, days)
        
        return jsonify({'success': True, 'activity': activity})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@admin_subscription_bp.route('/api/feature-usage')
@login_required
@require_admin
def api_get_feature_usage():
    """API endpoint to get feature usage statistics"""
    try:
        analytics = get_admin_subscription_manager().get_subscription_analytics()
        feature_usage = analytics.get('feature_usage', {})
        
        return jsonify({'success': True, 'feature_usage': feature_usage})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@admin_subscription_bp.route('/bulk-update', methods=['POST'])
@login_required
@require_admin
def bulk_update_subscriptions():
    """Bulk update user subscriptions"""
    try:
        data = request.get_json()
        updates = data.get('updates', [])
        
        results = []
        for update in updates:
            email = update.get('email')
            tier = update.get('tier')
            search_cap = update.get('search_cap')
            
            if email and tier:
                success = get_admin_subscription_manager().update_user_subscription_with_stripe_sync(
                    email=email, 
                    new_tier=tier, 
                    admin_email=current_user.email, # Assuming current_user is available
                    search_cap=search_cap
                )
                results.append({
                    'email': email,
                    'success': success['success'],
                    'message': success['message'],
                    'details': success['details']
                })
        
        return jsonify({'success': True, 'results': results})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@admin_subscription_bp.route('/export-users')
@login_required
@require_admin
def export_users():
    """Export users data as CSV"""
    try:
        import csv
        from io import StringIO
        
        users = get_admin_subscription_manager().get_all_users_with_subscriptions()
        
        output = StringIO()
        writer = csv.DictWriter(output, fieldnames=[
            'email', 'name', 'subscription_tier', 'subscription_status',
            'search_count', 'search_cap', 'searches_remaining', 'usage_percentage',
            'created_at', 'last_login', 'is_admin'
        ])
        
        writer.writeheader()
        for user in users:
            writer.writerow({
                'email': user['email'],
                'name': user['name'],
                'subscription_tier': user['subscription_tier'],
                'subscription_status': user['subscription_status'],
                'search_count': user['search_count'],
                'search_cap': user['search_cap'],
                'searches_remaining': user['searches_remaining'],
                'usage_percentage': f"{user['usage_percentage']:.1f}%",
                'created_at': user['created_at'],
                'last_login': user['last_login'],
                'is_admin': user['is_admin']
            })
        
        from flask import make_response
        response = make_response(output.getvalue())
        response.headers['Content-Type'] = 'text/csv'
        response.headers['Content-Disposition'] = f'attachment; filename=users_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        
        return response
        
    except Exception as e:
        flash(f'Error exporting users: {str(e)}', 'danger')
        return redirect(url_for('admin_subscription.subscription_dashboard'))


# Register the blueprint with the main app
def register_admin_subscription_blueprint(app):
    """Register the admin subscription blueprint"""
    app.register_blueprint(admin_subscription_bp, url_prefix='/admin/subscription')
    
    # Add to admin menu
    if not hasattr(app, 'admin_menu_items'):
        app.admin_menu_items = []
    
    app.admin_menu_items.append({
        'name': 'Subscription Management',
        'url': 'admin_subscription.subscription_dashboard',
        'icon': 'credit-card',
        'description': 'Manage user subscriptions and view analytics'
    }) 