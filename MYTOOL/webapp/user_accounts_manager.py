import json
import os
import uuid
import secrets
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from filelock import FileLock, Timeout

class JSONUser(UserMixin):
    """JSON-based User class for Flask-Login integration"""
    def __init__(self, email, user_data):
        self.email = email
        self.username = user_data.get('username', '')
        self.first_name = user_data.get('first_name', '')
        self.last_name = user_data.get('last_name', '')
        self.password_hash = user_data.get('password_hash', '')
        self.is_admin = user_data.get('is_admin', False)
        self.search_count = user_data.get('search_count', 0)
        self.search_cap = user_data.get('search_cap', 5)
        self.email_verified = user_data.get('email_verified', False)
        self.created_at = self._convert_datetime_field(user_data.get('created_at'))
        self.last_login = self._convert_datetime_field(user_data.get('last_login'))
        self.phone_number = user_data.get('phone_number', '')
        self.profile_picture = user_data.get('profile_picture', '')
        self.saved_properties = user_data.get('saved_properties', [])
        
        # Subscription-related fields
        self.subscription_tier = user_data.get('subscription_tier', None)  # None means no plan selected
        self.subscription_status = user_data.get('subscription_status', 'inactive')
        self.stripe_customer_id = user_data.get('stripe_customer_id', None)
        self.subscription_created_at = self._convert_datetime_field(user_data.get('subscription_created_at'))
        self.subscription_updated_at = self._convert_datetime_field(user_data.get('subscription_updated_at'))
        
        # ZIP search tracking fields
        self.zip_search_count = user_data.get('zip_search_count', 0)
        self.zip_search_cap = user_data.get('zip_search_cap', None)  # Admin-set cap, None means use tier limits
        
        # Advanced subscription management fields
        self.freeSearchesRemaining = user_data.get('freeSearchesRemaining', 0)
        self.flags = user_data.get('flags', {})
        self.bonusSearchesGranted = user_data.get('bonusSearchesGranted', 0)
        self.lastBonusGrantedAt = self._convert_datetime_field(user_data.get('lastBonusGrantedAt'))
        
        # NEW: Usage reset tracking fields
        self.usage_period_start_date = self._convert_datetime_field(user_data.get('usage_period_start_date'))
        self.usage_reset_date = self._convert_datetime_field(user_data.get('usage_reset_date'))
        
        # Initialize usage period if not set
        if not self.usage_period_start_date or not self.usage_reset_date:
            self._initialize_usage_period()
        
    def get_id(self):
        return self.email
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def is_specific_admin(self):
        return self.is_admin or self.email in ['matt_pagoria1@baylor.edu']
    
    def get_subscription_tier(self):
        """Get user's subscription tier, automatically assigning admin tier to admin users"""
        # Admin users get admin tier automatically, regardless of their subscription_tier setting
        if self.is_specific_admin():
            return 'admin'
        return self.subscription_tier
    
    def can_search(self):
        # Automatically check and reset usage if needed
        self._check_and_reset_usage_if_needed()
        
        # Check if user has remaining searches in regular cap OR free searches remaining
        return self.search_count < self.search_cap or self.freeSearchesRemaining > 0
    
    def has_subscription_plan(self):
        """Check if user has selected any subscription plan (including free)"""
        return self.subscription_tier is not None
    
    def is_trial_user(self):
        """Check if user has trial flag set"""
        return self.flags.get('trialUser', False)
    
    def get_total_searches_available(self):
        """Get total searches available (regular + free bonus)"""
        regular_remaining = max(0, self.search_cap - self.search_count)
        return regular_remaining + self.freeSearchesRemaining
    
    def _convert_datetime_field(self, datetime_str):
        """Convert datetime string to datetime object"""
        if datetime_str:
            try:
                if isinstance(datetime_str, str):
                    return datetime.fromisoformat(datetime_str)
                return datetime_str
            except (ValueError, TypeError):
                return None
        return None
    
    def _initialize_usage_period(self):
        """Initialize the usage period dates for new users or users without dates"""
        now = datetime.utcnow()
        self.usage_period_start_date = now
        self.usage_reset_date = now + timedelta(days=30)
    
    def _check_and_reset_usage_if_needed(self):
        """Check if usage reset is needed and perform reset if necessary"""
        now = datetime.utcnow()
        
        # If reset date has passed, reset the usage
        if self.usage_reset_date and now >= self.usage_reset_date:
            self._reset_usage_period()
            return True
        return False
    
    def increment_search_count(self):
        """Increment user's search count, checking for reset first"""
        # Check and reset usage if needed before incrementing
        self._check_and_reset_usage_if_needed()
        
        # Use free searches first if available
        if self.freeSearchesRemaining > 0:
            self.freeSearchesRemaining -= 1
        else:
            # Use regular search cap
            self.search_count += 1
    
    def increment_zip_search_count(self):
        """Increment user's ZIP search count, checking for reset first"""
        # Check and reset usage if needed before incrementing
        self._check_and_reset_usage_if_needed()
        
        # Increment ZIP search count
        self.zip_search_count += 1
    
    def _reset_usage_period(self):
        """Reset the usage period and search counts"""
        now = datetime.utcnow()
        self.search_count = 0  # Reset search count
        self.zip_search_count = 0  # Reset ZIP search count
        self.usage_period_start_date = now
        self.usage_reset_date = now + timedelta(days=30)
        
        # Note: We don't reset freeSearchesRemaining as those are bonus searches
        # that should persist across reset periods
    
    def get_days_until_reset(self):
        """Get the number of days until the next usage reset"""
        if not self.usage_reset_date:
            return 30  # Default fallback
        
        now = datetime.utcnow()
        if now >= self.usage_reset_date:
            # Reset is overdue, should be 0
            return 0
        
        time_remaining = self.usage_reset_date - now
        days_remaining = time_remaining.days
        
        # If less than a day but still some hours, show as 1 day
        if days_remaining == 0 and time_remaining.seconds > 0:
            days_remaining = 1
            
        return max(0, days_remaining)
    
    def get_usage_reset_info(self):
        """Get comprehensive usage reset information"""
        return {
            'days_until_reset': self.get_days_until_reset(),
            'usage_period_start': self.usage_period_start_date,
            'usage_reset_date': self.usage_reset_date,
            'searches_used': self.search_count,
            'searches_limit': self.search_cap,
            'searches_remaining': max(0, self.search_cap - self.search_count),
            'free_searches_remaining': self.freeSearchesRemaining
        }


class FileBasedUserManager:
    def __init__(self, file_path="user_accounts.json"):
        # Use app directory for file storage (Railway deployment fix)
        app_root = os.path.dirname(__file__)  # /app directory
        self.file_path = os.path.join(app_root, file_path)
        self.lock_path = self.file_path + ".lock"
        self.lock = FileLock(self.lock_path, timeout=5)
        self.ensure_files_exist()
        self.migrate_properties_to_users()
    
    def migrate_properties_to_users(self):
        """
        One-time migration script to move properties from saved_properties.json
        into the user_accounts.json file under each user.
        """
        old_properties_path = os.path.join(os.path.dirname(self.file_path), "saved_properties.json")
        migrated_properties_path = old_properties_path + ".migrated"

        if not os.path.exists(old_properties_path):
            return

        print("--- Running migration: Moving saved properties into user accounts ---")

        try:
            with open(old_properties_path, 'r') as f:
                properties_data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            print("Could not read old properties file. Aborting migration.")
            return

        users_data = self.load_users()

        for email, properties in properties_data.items():
            if email in users_data:
                if 'saved_properties' not in users_data[email] or not users_data[email]['saved_properties']:
                    users_data[email]['saved_properties'] = properties
                    print(f"Migrated {len(properties)} properties for user {email}")
                else:
                    print(f"User {email} already has properties. Skipping migration for this user.")
            else:
                print(f"User {email} from properties file not found in user accounts. Skipping.")
        
        self.save_users(users_data)

        try:
            os.rename(old_properties_path, migrated_properties_path)
            print(f"--- Migration complete. Renamed {old_properties_path} to {migrated_properties_path} ---")
        except OSError as e:
            print(f"Error renaming old properties file: {e}")
            print("Please remove 'saved_properties.json' manually.")

    def ensure_files_exist(self):
        if not os.path.exists(self.file_path):
            self.save_users({})
    
    def load_users(self):
        try:
            with self.lock:
                with open(self.file_path, 'r') as f:
                    return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}
        except Timeout:
            print("[ERROR] Could not acquire lock to load users. The file is locked by another process.")
            return {}
    
    def save_users(self, users_data):
        try:
            with self.lock:
                with open(self.file_path, 'w') as f:
                    json.dump(users_data, f, indent=2, default=str)
        except Timeout:
            print("[ERROR] Could not acquire lock to save users. The file is locked by another process.")
    
    def get_user(self, email):
        """Get user by email"""
        users_data = self.load_users()
        if email in users_data:
            user_data = users_data[email]
            
            # Ensure admin users have proper admin tier and unlimited searches
            is_admin = user_data.get('is_admin', False) or email in ['matt_pagoria1@baylor.edu']
            if is_admin:
                # Auto-assign admin tier and unlimited searches if not already set
                if user_data.get('subscription_tier') != 'admin' or user_data.get('search_cap', 0) < 999999:
                    user_data['subscription_tier'] = 'admin'
                    user_data['subscription_status'] = 'active'
                    user_data['search_cap'] = 999999  # Unlimited for admin
                    user_data['subscription_updated_at'] = datetime.utcnow().isoformat()
                    users_data[email] = user_data
                    self.save_users(users_data)
            
            # Initialize usage reset fields if they don't exist
            needs_save = False
            if not user_data.get('usage_period_start_date') or not user_data.get('usage_reset_date'):
                now = datetime.utcnow()
                user_data['usage_period_start_date'] = now.isoformat()
                user_data['usage_reset_date'] = (now + timedelta(days=30)).isoformat()
                needs_save = True
            
            # Create user object
            user = JSONUser(email, user_data)
            
            # Check if usage reset is needed
            if user._check_and_reset_usage_if_needed():
                # Reset occurred, update the data
                user_data['search_count'] = user.search_count
                user_data['zip_search_count'] = user.zip_search_count
                user_data['usage_period_start_date'] = user.usage_period_start_date.isoformat()
                user_data['usage_reset_date'] = user.usage_reset_date.isoformat()
                needs_save = True
            
            # Save changes if needed
            if needs_save:
                users_data[email] = user_data
                self.save_users(users_data)
            
            return user
        return None
    
    def get_user_by_username(self, username):
        """Get user by username"""
        users_data = self.load_users()
        for email, user_data in users_data.items():
            if user_data.get('username') == username:
                return JSONUser(email, user_data)
        return None
    
    def authenticate_user(self, email, password):
        """Check credentials against JSON file"""
        users_data = self.load_users()
        
        if email in users_data:
            user_data = users_data[email]
            return check_password_hash(user_data['password_hash'], password)
        
        return False
    
    def add_user(self, username, email, password, first_name=None, last_name=None, is_admin=False, search_cap=5):
        """Add a new user to the file"""
        users_data = self.load_users()
        
        if email in users_data:
            return False
        
        users_data[email] = {
            'username': username,
            'password_hash': generate_password_hash(password),
            'first_name': first_name,
            'last_name': last_name,
            'is_admin': is_admin,
            'search_count': 0,
            'search_cap': search_cap,
            'zip_search_count': 0,
            'zip_search_cap': None,
            'email_verified': False,
            'created_at': datetime.utcnow().isoformat(),
            'last_login': None,
            'phone_number': '',
            'profile_picture': '',
            'tokens': {},
            'saved_properties': [],
            'subscription_tier': None,
            'subscription_status': 'inactive',
            'stripe_customer_id': None,
            'subscription_created_at': None,
            'subscription_updated_at': None,
            'freeSearchesRemaining': 0,
            'flags': {},
            'bonusSearchesGranted': 0,
            'lastBonusGrantedAt': None,
            'usage_period_start_date': None,
            'usage_reset_date': None
        }
        
        self.save_users(users_data)
        return True
    
    def update_user(self, email, **kwargs):
        """Update user data"""
        users_data = self.load_users()
        
        if email in users_data:
            allowed_fields = [
                'username', 'first_name', 'last_name', 'email_verified', 'is_admin', 
                'search_count', 'search_cap', 'zip_search_count', 'zip_search_cap',
                'last_login', 'phone_number', 'profile_picture', 
                'password_hash', 'subscription_tier', 'subscription_status', 'stripe_customer_id',
                'subscription_created_at', 'subscription_updated_at', 'freeSearchesRemaining',
                'flags', 'bonusSearchesGranted', 'lastBonusGrantedAt',
                'usage_period_start_date', 'usage_reset_date'
            ]
            for key, value in kwargs.items():
                if key in allowed_fields:
                    users_data[email][key] = value
            
            # Auto-assign admin tier and unlimited searches when is_admin is set to True
            if kwargs.get('is_admin') == True:
                users_data[email]['subscription_tier'] = 'admin'
                users_data[email]['subscription_status'] = 'active'
                users_data[email]['search_cap'] = 999999  # Unlimited regular searches
                users_data[email]['zip_search_cap'] = None  # Remove ZIP search cap for unlimited
                users_data[email]['subscription_updated_at'] = datetime.utcnow().isoformat()
            
            self.save_users(users_data)
            return True
        return False
    
    def update_user_subscription(self, email, tier_id, status='active', stripe_customer_id=None):
        """Update user's subscription tier and status"""
        users_data = self.load_users()
        
        if email in users_data:
            # Check if user is admin - if so, force admin tier and unlimited searches
            is_admin = users_data[email].get('is_admin', False) or email in ['matt_pagoria1@baylor.edu']
            
            if is_admin:
                users_data[email]['subscription_tier'] = 'admin'
                users_data[email]['subscription_status'] = 'active'
                users_data[email]['search_cap'] = 999999  # Unlimited for admin
            else:
                users_data[email]['subscription_tier'] = tier_id
                users_data[email]['subscription_status'] = status
                
                # Update search cap based on tier
                tier_search_caps = {
                    'free': 3,
                    'starter': 20,
                    'pro': 75,
                    'enterprise': 200,
                    'admin': 999999  # Unlimited for admin
                }
                users_data[email]['search_cap'] = tier_search_caps.get(tier_id, 3)
            
            users_data[email]['subscription_updated_at'] = datetime.utcnow().isoformat()
            
            if stripe_customer_id:
                users_data[email]['stripe_customer_id'] = stripe_customer_id
            
            if not users_data[email].get('subscription_created_at') and status == 'active':
                users_data[email]['subscription_created_at'] = datetime.utcnow().isoformat()
            
            self.save_users(users_data)
            return True
        return False
    
    def get_user_subscription_info(self, email):
        """Get user's subscription information"""
        users_data = self.load_users()
        if email in users_data:
            user_data = users_data[email]
            return {
                'tier': user_data.get('subscription_tier'),
                'status': user_data.get('subscription_status', 'inactive'),
                'stripe_customer_id': user_data.get('stripe_customer_id'),
                'created_at': user_data.get('subscription_created_at'),
                'updated_at': user_data.get('subscription_updated_at'),
                'search_cap': user_data.get('search_cap', 3),
                'zip_search_cap': user_data.get('zip_search_cap')
            }
        return None
    
    def increment_search_count(self, email):
        """Increment user's search count, using free searches first if available and handling resets"""
        users_data = self.load_users()
        
        if email in users_data:
            user_data = users_data[email]
            
            # Create temporary user object to check for reset
            temp_user = JSONUser(email, user_data)
            reset_occurred = temp_user._check_and_reset_usage_if_needed()
            
            # If reset occurred, update the data
            if reset_occurred:
                user_data['search_count'] = 0
                user_data['zip_search_count'] = 0
                user_data['usage_period_start_date'] = temp_user.usage_period_start_date.isoformat()
                user_data['usage_reset_date'] = temp_user.usage_reset_date.isoformat()
            
            # Use free searches first if available
            if user_data.get('freeSearchesRemaining', 0) > 0:
                user_data['freeSearchesRemaining'] = user_data['freeSearchesRemaining'] - 1
            else:
                # Use regular search cap
                user_data['search_count'] = user_data.get('search_count', 0) + 1
            
            self.save_users(users_data)
    
    def increment_zip_search_count(self, email):
        """Increment user's ZIP search count, handling resets"""
        users_data = self.load_users()
        
        if email in users_data:
            user_data = users_data[email]
            
            # Create temporary user object to check for reset
            temp_user = JSONUser(email, user_data)
            reset_occurred = temp_user._check_and_reset_usage_if_needed()
            
            # If reset occurred, update the data
            if reset_occurred:
                user_data['search_count'] = 0
                user_data['zip_search_count'] = 0
                user_data['usage_period_start_date'] = temp_user.usage_period_start_date.isoformat()
                user_data['usage_reset_date'] = temp_user.usage_reset_date.isoformat()
            
            # Increment ZIP search count
            user_data['zip_search_count'] = user_data.get('zip_search_count', 0) + 1
            
            self.save_users(users_data)
    
    def reset_search_count(self, email):
        """Reset user's search count"""
        users_data = self.load_users()
        
        if email in users_data:
            users_data[email]['search_count'] = 0
            self.save_users(users_data)
    
    def reset_zip_search_count(self, email):
        """Reset user's ZIP search count"""
        users_data = self.load_users()
        
        if email in users_data:
            users_data[email]['zip_search_count'] = 0
            self.save_users(users_data)
    
    def grant_bonus_searches(self, email, amount):
        """Grant bonus free searches to a user"""
        users_data = self.load_users()
        
        if email in users_data:
            current_bonus = users_data[email].get('freeSearchesRemaining', 0)
            users_data[email]['freeSearchesRemaining'] = current_bonus + amount
            users_data[email]['bonusSearchesGranted'] = users_data[email].get('bonusSearchesGranted', 0) + amount
            users_data[email]['lastBonusGrantedAt'] = datetime.utcnow().isoformat()
            self.save_users(users_data)
            return True
        return False
    
    def set_trial_flag(self, email, is_trial):
        """Set or remove trial flag for a user"""
        users_data = self.load_users()
        
        if email in users_data:
            if 'flags' not in users_data[email]:
                users_data[email]['flags'] = {}
            users_data[email]['flags']['trialUser'] = is_trial
            self.save_users(users_data)
            return True
        return False
    
    def set_user_flag(self, email, flag_name, value):
        """Set a custom flag for a user"""
        users_data = self.load_users()
        
        if email in users_data:
            if 'flags' not in users_data[email]:
                users_data[email]['flags'] = {}
            users_data[email]['flags'][flag_name] = value
            self.save_users(users_data)
            return True
        return False
    
    def get_user_flags(self, email):
        """Get all flags for a user"""
        users_data = self.load_users()
        if email in users_data:
            return users_data[email].get('flags', {})
        return {}
    
    def bulk_update_users(self, updates):
        """Bulk update multiple users at once"""
        users_data = self.load_users()
        updated_count = 0
        
        for email, update_data in updates.items():
            if email in users_data:
                allowed_fields = [
                    'subscription_tier', 'subscription_status', 'search_cap', 
                    'freeSearchesRemaining', 'flags', 'bonusSearchesGranted',
                    'usage_period_start_date', 'usage_reset_date'
                ]
                
                for key, value in update_data.items():
                    if key in allowed_fields:
                        if key == 'flags':
                            # Handle flags specially to merge with existing flags
                            if 'flags' not in users_data[email]:
                                users_data[email]['flags'] = {}
                            users_data[email]['flags'].update(value)
                        else:
                            users_data[email][key] = value
                
                updated_count += 1
        
        if updated_count > 0:
            self.save_users(users_data)
        
        return updated_count
    
    def grant_trial(self, user_email: str, trial_plan: str, trial_days: int, 
                   granted_by: str, reason: str = "Admin granted trial"):
        """Grant a trial subscription to a user"""
        from datetime import datetime, timedelta
        
        users_data = self.load_users()
        
        if user_email not in users_data:
            return False, "User not found"
        
        user_data = users_data[user_email]
        
        # Check if user already has an active trial
        if user_data.get('trial_active', False):
            trial_end = user_data.get('trial_end_date')
            if trial_end:
                try:
                    trial_end_dt = datetime.fromisoformat(trial_end)
                    if trial_end_dt > datetime.utcnow():
                        return False, "User already has an active trial"
                except:
                    pass
        
        # Store previous plan for reversion
        current_tier = user_data.get('subscription_tier', 'free')
        current_search_cap = user_data.get('search_cap', 3)
        
        # Calculate trial end date
        trial_start = datetime.utcnow()
        trial_end = trial_start + timedelta(days=trial_days)
        
        # Set trial plan search caps
        trial_search_caps = {
            'starter': 20,
            'pro': 75,
            'enterprise': 200
        }
        
        # Update user with trial information
        user_data.update({
            'trial_active': True,
            'trial_plan': trial_plan,
            'trial_start_date': trial_start.isoformat(),
            'trial_end_date': trial_end.isoformat(),
            'trial_days': trial_days,
            'trial_granted_by': granted_by,
            'trial_reason': reason,
            'trial_granted_at': trial_start.isoformat(),
            
            # Store previous plan for reversion
            'previous_tier': current_tier,
            'previous_search_cap': current_search_cap,
            
            # Set trial plan as current
            'subscription_tier': trial_plan,
            'search_cap': trial_search_caps.get(trial_plan, 20),
            
            # Mark as trial user
            'is_trial_user': True,
            'subscription_status': 'trial'
        })
        
        users_data[user_email] = user_data
        
        if self.save_users(users_data):
            return True, f"Trial granted successfully. User has {trial_plan} access for {trial_days} days."
        else:
            return False, "Failed to save trial information"
    
    def end_trial(self, user_email: str, ended_by: str = "system"):
        """End a user's trial and revert to previous plan"""
        users_data = self.load_users()
        
        if user_email not in users_data:
            return False, "User not found"
        
        user_data = users_data[user_email]
        
        if not user_data.get('trial_active', False):
            return False, "User does not have an active trial"
        
        # Revert to previous plan
        previous_tier = user_data.get('previous_tier', 'free')
        previous_search_cap = user_data.get('previous_search_cap', 3)
        
        # Update user data
        user_data.update({
            'trial_active': False,
            'trial_ended_at': datetime.utcnow().isoformat(),
            'trial_ended_by': ended_by,
            
            # Revert to previous plan
            'subscription_tier': previous_tier,
            'search_cap': previous_search_cap,
            'is_trial_user': False,
            'subscription_status': 'active' if previous_tier != 'free' else 'free'
        })
        
        users_data[user_email] = user_data
        
        if self.save_users(users_data):
            return True, f"Trial ended. User reverted to {previous_tier} plan."
        else:
            return False, "Failed to end trial"
    
    def check_expired_trials(self):
        """Check for expired trials and automatically revert users"""
        from datetime import datetime
        
        users_data = self.load_users()
        expired_trials = []
        
        for email, user_data in users_data.items():
            if user_data.get('trial_active', False):
                trial_end = user_data.get('trial_end_date')
                if trial_end:
                    try:
                        trial_end_dt = datetime.fromisoformat(trial_end)
                        if trial_end_dt <= datetime.utcnow():
                            # Trial has expired
                            success, message = self.end_trial(email, "system_expiration")
                            if success:
                                expired_trials.append({
                                    'email': email,
                                    'trial_plan': user_data.get('trial_plan'),
                                    'reverted_to': user_data.get('previous_tier', 'free')
                                })
                    except ValueError:
                        # Invalid date format, end trial
                        self.end_trial(email, "system_cleanup")
        
        return expired_trials
    
    def get_subscription_analytics(self):
        """Get detailed subscription analytics for admin dashboard"""
        users_data = self.load_users()
        
        analytics = {
            'total_users': len(users_data),
            'tier_distribution': {'free': 0, 'starter': 0, 'pro': 0, 'enterprise': 0, 'no_plan': 0},
            'trial_users': 0,
            'total_bonus_searches_granted': 0,
            'total_searches_used': 0,
            'total_search_capacity': 0,
            'users_with_bonus_searches': 0,
            'revenue_estimate': 0
        }
        
        tier_prices = {'starter': 19.99, 'pro': 49.99, 'enterprise': 149.99}
        
        for email, user_data in users_data.items():
            tier = user_data.get('subscription_tier')
            search_count = user_data.get('search_count', 0)
            search_cap = user_data.get('search_cap', 3)
            free_searches = user_data.get('freeSearchesRemaining', 0)
            bonus_granted = user_data.get('bonusSearchesGranted', 0)
            flags = user_data.get('flags', {})
            
            # Tier distribution
            if tier in analytics['tier_distribution']:
                analytics['tier_distribution'][tier] += 1
            else:
                analytics['tier_distribution']['no_plan'] += 1
            
            # Trial users
            if flags.get('trialUser', False):
                analytics['trial_users'] += 1
            
            # Search analytics
            analytics['total_searches_used'] += search_count
            analytics['total_search_capacity'] += search_cap
            analytics['total_bonus_searches_granted'] += bonus_granted
            
            if free_searches > 0:
                analytics['users_with_bonus_searches'] += 1
            
            # Revenue estimate
            if tier in tier_prices:
                analytics['revenue_estimate'] += tier_prices[tier]
        
        return analytics
    
    def can_user_search(self, email):
        """Check if user is within search cap"""
        users_data = self.load_users()
        
        if email in users_data:
            user_data = users_data[email]
            search_count = user_data.get('search_count', 0)
            search_cap = user_data.get('search_cap', 5)
            return search_count < search_cap
        
        return False
    
    def generate_token(self, email, token_type, expires_hours=24):
        """Generate a token for email verification or password reset"""
        users_data = self.load_users()
        
        if email in users_data:
            token = secrets.token_urlsafe(32)
            expires_at = (datetime.utcnow() + timedelta(hours=expires_hours)).isoformat()
            
            if 'tokens' not in users_data[email]:
                users_data[email]['tokens'] = {}
            
            users_data[email]['tokens'][token] = {
                'type': token_type,
                'expires_at': expires_at,
                'used': False
            }
            
            self.save_users(users_data)
            return token
        return None
    
    def verify_token(self, token):
        """Verify and use a token"""
        users_data = self.load_users()
        
        for email, user_data in users_data.items():
            tokens = user_data.get('tokens', {})
            if token in tokens:
                token_data = tokens[token]
                if not token_data.get('used', False):
                    expires_at = datetime.fromisoformat(token_data['expires_at'])
                    if datetime.utcnow() < expires_at:
                        token_data['used'] = True
                        self.save_users(users_data)
                        return JSONUser(email, user_data), token_data['type']
        return None, None
    
    def get_all_users(self):
        """Get all users"""
        users_data = self.load_users()
        return [JSONUser(email, user_data) for email, user_data in users_data.items()]
    
    def get_user_properties(self, email):
        """Get all saved properties for a user"""
        user_data = self.load_users().get(email, {})
        user_properties = user_data.get('saved_properties', [])
        
        for prop in user_properties:
            if 'created_at' in prop and isinstance(prop['created_at'], str):
                try:
                    prop['created_at'] = datetime.fromisoformat(prop['created_at'])
                except (ValueError, TypeError):
                    print(f"[WARNING] Failed to convert created_at for property {prop.get('id', 'unknown')}")
            
            if 'updated_at' in prop and isinstance(prop['updated_at'], str):
                try:
                    prop['updated_at'] = datetime.fromisoformat(prop['updated_at'])
                except (ValueError, TypeError):
                    print(f"[WARNING] Failed to convert updated_at for property {prop.get('id', 'unknown')}")

        return sorted(user_properties, key=lambda p: p.get('created_at', datetime.min), reverse=True)
    
    def save_user_property(self, email, address, property_data=None, calculations=None, notes=''):
        """Save a property to a user's account"""
        users_data = self.load_users()
        if email not in users_data:
            return None

        if 'saved_properties' not in users_data[email]:
            users_data[email]['saved_properties'] = []

        property_id = str(uuid.uuid4())
        new_property = {
            'id': property_id,
            'address': address,
            'property_data': property_data or {},
            'calculations': calculations or {},
            'notes': notes,
            'created_at': datetime.utcnow().isoformat(),
            'updated_at': datetime.utcnow().isoformat(),
            'is_favorite': False
        }
        users_data[email]['saved_properties'].append(new_property)
        self.save_users(users_data)
        return new_property
    
    def delete_user_property(self, email, property_id):
        """Delete a saved property from a user's account"""
        users_data = self.load_users()
        if email in users_data and 'saved_properties' in users_data[email]:
            original_len = len(users_data[email]['saved_properties'])
            users_data[email]['saved_properties'] = [p for p in users_data[email]['saved_properties'] if p['id'] != property_id]
            if len(users_data[email]['saved_properties']) < original_len:
                self.save_users(users_data)
                return True
        return False
    
    def update_property_notes(self, email, property_id, notes):
        """Update the notes for a specific saved property"""
        users_data = self.load_users()
        if email in users_data and 'saved_properties' in users_data[email]:
            for prop in users_data[email]['saved_properties']:
                if prop['id'] == property_id:
                    prop['notes'] = notes
                    prop['updated_at'] = datetime.utcnow().isoformat()
                    self.save_users(users_data)
                    return True
        return False
    
    def get_property_by_address(self, email, address):
        """Find a saved property by its address for a specific user"""
        users_data = self.load_users()
        if email in users_data and 'saved_properties' in users_data[email]:
            for prop in users_data[email]['saved_properties']:
                if prop['address'] == address:
                    return prop
        return None

    def toggle_property_favorite(self, email, property_id):
        """Toggle the favorite status of a saved property"""
        users_data = self.load_users()
        if email in users_data and 'saved_properties' in users_data[email]:
            for prop in users_data[email]['saved_properties']:
                if prop['id'] == property_id:
                    prop['is_favorite'] = not prop.get('is_favorite', False)
                    prop['updated_at'] = datetime.utcnow().isoformat()
                    self.save_users(users_data)
                    return True
        return False

    def mark_property_as_sold(self, email, property_id):
        """Mark a property as sold and move it to sold properties"""
        users_data = self.load_users()
        if email in users_data and 'saved_properties' in users_data[email]:
            # Find the property
            property_to_move = None
            for prop in users_data[email]['saved_properties']:
                if prop['id'] == property_id:
                    property_to_move = prop.copy()
                    break
            
            if property_to_move:
                # Remove from saved properties
                users_data[email]['saved_properties'] = [
                    p for p in users_data[email]['saved_properties'] if p['id'] != property_id
                ]
                
                # Add to sold properties
                if 'sold_properties' not in users_data[email]:
                    users_data[email]['sold_properties'] = []
                
                property_to_move['sold_at'] = datetime.utcnow().isoformat()
                property_to_move['updated_at'] = datetime.utcnow().isoformat()
                users_data[email]['sold_properties'].append(property_to_move)
                
                self.save_users(users_data)
                return True
        return False

    def get_sold_properties(self, email):
        """Get all sold properties for a user"""
        user_data = self.load_users().get(email, {})
        sold_properties = user_data.get('sold_properties', [])
        
        for prop in sold_properties:
            if 'sold_at' in prop and isinstance(prop['sold_at'], str):
                try:
                    prop['sold_at'] = datetime.fromisoformat(prop['sold_at'])
                except (ValueError, TypeError):
                    print(f"[WARNING] Failed to convert sold_at for property {prop.get('id', 'unknown')}")
            
            if 'updated_at' in prop and isinstance(prop['updated_at'], str):
                try:
                    prop['updated_at'] = datetime.fromisoformat(prop['updated_at'])
                except (ValueError, TypeError):
                    print(f"[WARNING] Failed to convert updated_at for property {prop.get('id', 'unknown')}")

        return sorted(sold_properties, key=lambda p: p.get('sold_at', datetime.min), reverse=True)

    def get_user_usage_info(self, email):
        """Get detailed usage information for a user"""
        user = self.get_user(email)
        if user:
            return user.get_usage_reset_info()
        return None
    
    def force_reset_user_usage(self, email):
        """Manually force a usage reset for a user (admin function)"""
        users_data = self.load_users()
        
        if email in users_data:
            now = datetime.utcnow()
            user_data = users_data[email]
            user_data['search_count'] = 0
            user_data['zip_search_count'] = 0
            user_data['usage_period_start_date'] = now.isoformat()
            user_data['usage_reset_date'] = (now + timedelta(days=30)).isoformat()
            self.save_users(users_data)
            return True
        return False
