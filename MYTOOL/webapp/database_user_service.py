"""
Database-based User Service for HandMeHomes
==========================================

This service replaces the JSON file-based user management with PostgreSQL database.
Compatible with existing codebase and maintains same interface.
"""

import os
import json
import logging
import uuid
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
import psycopg2
from psycopg2.extras import RealDictCursor
from contextlib import contextmanager

# Setup logging
logger = logging.getLogger(__name__)

# Custom JSON Encoder for datetime objects
class DateTimeJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)

def safe_json_dumps(obj):
    """Safely serialize objects to JSON, handling datetime objects"""
    return json.dumps(obj, cls=DateTimeJSONEncoder, default=str)

class DatabaseUser(UserMixin):
    """Database-based User class for Flask-Login integration"""
    
    def __init__(self, user_data: Dict[str, Any]):
        """Initialize user from database record"""
        # Store database ID as internal attribute to avoid Flask-Login conflicts
        self._db_id = user_data.get('id')
        self.email = user_data.get('email')
        self.username = user_data.get('username', '')
        self.first_name = user_data.get('first_name', '')
        self.last_name = user_data.get('last_name', '')
        self.name = user_data.get('name', f"{self.first_name} {self.last_name}".strip())
        self.password_hash = user_data.get('password_hash', '')
        self.phone_number = user_data.get('phone_number', '')
        
        # Account status - store with internal names to avoid Flask-Login conflicts
        self.is_admin = user_data.get('is_admin', False)
        self._is_active_db = user_data.get('is_active', True)  # Internal storage
        self.email_verified = user_data.get('is_verified', False)
        
        # Usage tracking
        self.search_count = user_data.get('searches_used_this_month', 0)
        self.search_cap = user_data.get('searches_quota', 3)
        self.zip_search_count = user_data.get('zip_search_count', 0)
        self.zip_search_cap = user_data.get('zip_search_cap')
        self.total_searches_all_time = user_data.get('total_searches_all_time', 0)
        
        # Subscription information
        self.subscription_tier = user_data.get('subscription_tier', 'free')
        self.subscription_status = user_data.get('subscription_status', 'active')
        self.stripe_customer_id = user_data.get('stripe_customer_id')
        
        # Timestamps
        self.created_at = user_data.get('created_at')
        self.last_login = user_data.get('last_login')
        self.last_usage_reset = user_data.get('last_usage_reset')
        
        # Legacy compatibility fields
        self.freeSearchesRemaining = 0  # For backward compatibility
        try:
            self.flags = json.loads(user_data.get('feature_flags', '{}'))
        except (json.JSONDecodeError, TypeError):
            self.flags = {}
        self.bonusSearchesGranted = 0
        self.lastBonusGrantedAt = None
        self.usage_period_start_date = self.last_usage_reset
        self.usage_reset_date = self.last_usage_reset
        
        # Saved properties will be loaded separately
        self.saved_properties = []
    
    @property
    def id(self):
        """Return database ID for compatibility"""
        return self._db_id
    
    def get_id(self):
        """Return user ID for Flask-Login - use email as the unique identifier"""
        return str(self.email)
    
    @property 
    def is_active(self):
        """Override Flask-Login's is_active to use database value"""
        return self._is_active_db
    
    def check_password(self, password):
        """Check if password is correct"""
        return check_password_hash(self.password_hash, password)
    
    def set_password(self, password):
        """Set user password"""
        self.password_hash = generate_password_hash(password)
    
    def is_specific_admin(self):
        """Check if user is admin (including hardcoded admin emails)"""
        return self.is_admin or self.email in ['matt_pagoria1@baylor.edu']
    
    def get_subscription_tier(self):
        """Get user's subscription tier, automatically assigning admin tier to admin users"""
        if self.is_specific_admin():
            return 'admin'
        return self.subscription_tier
    
    def can_search(self):
        """Check if user can perform a search"""
        # Admin users can always search
        if self.is_specific_admin():
            return True
        
        # Check if user has remaining searches
        return self.search_count < self.search_cap or self.freeSearchesRemaining > 0
    
    def _check_and_reset_usage_if_needed(self):
        """Check if usage needs to be reset (legacy compatibility)"""
        # In the database version, this is handled by the service
        return False
    
    def _initialize_usage_period(self):
        """Initialize usage period for new users"""
        if not self.usage_period_start_date:
            self.usage_period_start_date = datetime.now()
            self.usage_reset_date = datetime.now()
            self.last_usage_reset = datetime.now()
    
    def increment_search_count(self):
        """Increment user's search count and update database"""
        # Check and reset usage if needed before incrementing
        self._check_and_reset_usage_if_needed()
        
        # Use free searches first if available
        if self.freeSearchesRemaining > 0:
            self.freeSearchesRemaining -= 1
        else:
            # Use regular search cap
            self.search_count += 1
            
        # Update total searches all time
        self.total_searches_all_time += 1
        
        # Update the database
        try:
            # Import here to avoid circular import
            from flask import current_app
            if hasattr(current_app, 'user_service') and current_app.user_service:
                current_app.user_service.user_manager.update_user(
                    self.email, 
                    searches_used_this_month=self.search_count,
                    total_searches_all_time=self.total_searches_all_time
                )
        except Exception as e:
            print(f"[ERROR] Failed to update search count in database: {e}")
    
    def increment_zip_search_count(self):
        """Increment user's ZIP search count and update database"""
        # Check and reset usage if needed before incrementing
        self._check_and_reset_usage_if_needed()
        
        # Increment ZIP search count
        self.zip_search_count += 1
        
        # Update the database
        try:
            # Import here to avoid circular import
            from flask import current_app
            if hasattr(current_app, 'user_service') and current_app.user_service:
                current_app.user_service.user_manager.update_user(
                    self.email, 
                    zip_search_count=self.zip_search_count
                )
        except Exception as e:
            print(f"[ERROR] Failed to update ZIP search count in database: {e}")


class DatabaseUserManager:
    """
    Database-based user manager that replaces FileBasedUserManager.
    Maintains same interface for backward compatibility.
    """
    
    def __init__(self, database_url: str = None):
        """Initialize database user manager"""
        self.database_url = database_url or os.environ.get('DATABASE_URL')
        if not self.database_url:
            raise ValueError("Database URL is required")
        
        self.logger = logging.getLogger(__name__)
        
        # Test connection
        try:
            with self.get_db_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT 1")
            self.logger.info("Database connection successful")
        except Exception as e:
            self.logger.error(f"Database connection failed: {e}")
            raise
    
    @contextmanager
    def get_db_connection(self):
        """Get database connection with proper cleanup"""
        conn = None
        try:
            conn = psycopg2.connect(self.database_url)
            yield conn
        except Exception as e:
            if conn:
                conn.rollback()
            raise
        finally:
            if conn:
                conn.close()
    
    def get_user(self, email: str) -> Optional[DatabaseUser]:
        """Get user by email"""
        try:
            with self.get_db_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("""
                        SELECT * FROM users WHERE email = %s
                    """, (email,))
                    
                    user_data = cursor.fetchone()
                    if not user_data:
                        return None
                    
                    user = DatabaseUser(dict(user_data))
                    
                    # Load saved properties
                    user.saved_properties = self._get_user_properties(cursor, user._db_id)
                    
                    return user
        except Exception as e:
            self.logger.error(f"Error getting user {email}: {e}")
            return None
    
    def get_user_by_username(self, username: str) -> Optional[DatabaseUser]:
        """Get user by username"""
        try:
            with self.get_db_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("""
                        SELECT * FROM users WHERE username = %s
                    """, (username,))
                    
                    user_data = cursor.fetchone()
                    if not user_data:
                        return None
                    
                    user = DatabaseUser(dict(user_data))
                    user.saved_properties = self._get_user_properties(cursor, user._db_id)
                    
                    return user
        except Exception as e:
            self.logger.error(f"Error getting user by username {username}: {e}")
            return None
    
    def get_user_by_auth0_id(self, auth0_user_id: str) -> Optional[DatabaseUser]:
        """Get user by Auth0 user ID"""
        try:
            with self.get_db_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("""
                        SELECT * FROM users WHERE auth0_user_id = %s
                    """, (auth0_user_id,))
                    
                    user_data = cursor.fetchone()
                    if not user_data:
                        return None
                    
                    user = DatabaseUser(dict(user_data))
                    user.saved_properties = self._get_user_properties(cursor, user._db_id)
                    
                    return user
        except Exception as e:
            self.logger.error(f"Error getting user by Auth0 ID {auth0_user_id}: {e}")
            return None
    
    def authenticate_user(self, email: str, password: str) -> bool:
        """Authenticate user credentials"""
        user = self.get_user(email)
        if user and user.check_password(password):
            # Update last login
            self.update_user(email, last_login=datetime.now())
            return True
        return False
    
    def add_user(self, username: str, email: str, password: str = None, 
                 first_name: str = None, last_name: str = None,
                 is_admin: bool = False, search_cap: int = 3,
                 auth0_user_id: str = None, auth0_metadata: str = None,
                 is_verified: bool = False, name: str = None) -> bool:
        """Add a new user"""
        try:
            # Validate required fields
            if not email or email.strip() == '':
                self.logger.error(f"Cannot create user with NULL or empty email")
                print(f"[ERROR] ❌ Cannot create user with NULL or empty email")
                return False
            
            if not username or username.strip() == '':
                self.logger.error(f"Cannot create user with NULL or empty username")
                print(f"[ERROR] ❌ Cannot create user with NULL or empty username")
                return False
            
            print(f"[DEBUG] 🆕 Creating user:")
            print(f"   Email: {email}")
            print(f"   Username: {username}")
            print(f"   Auth0 ID: {auth0_user_id}")
            
            with self.get_db_connection() as conn:
                with conn.cursor() as cursor:
                    # Check if user already exists
                    cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
                    if cursor.fetchone():
                        print(f"[DEBUG] ⚠️ User already exists: {email}")
                        return False
                    
                    # Set search cap based on admin status
                    if is_admin:
                        search_cap = 999999
                        subscription_tier = 'admin'
                    else:
                        subscription_tier = 'free'
                    
                    # Insert new user
                    cursor.execute("""
                        INSERT INTO users (
                            email, username, password_hash, first_name, last_name, name,
                            is_admin, is_active, is_verified,
                            subscription_tier, subscription_status,
                            searches_used_this_month, searches_quota,
                            zip_search_count, total_searches_all_time,
                            auth0_user_id, auth0_metadata, last_auth0_sync,
                            created_at, last_usage_reset
                        ) VALUES (
                            %s, %s, %s, %s, %s, %s,
                            %s, %s, %s,
                            %s, %s,
                            %s, %s,
                            %s, %s,
                            %s, %s, %s,
                            %s, %s
                        )
                    """, (
                        email, username, generate_password_hash(password) if password else None,
                        first_name, last_name, name or f"{first_name or ''} {last_name or ''}".strip(),
                        is_admin, True, is_verified,
                        subscription_tier, 'active',
                        0, search_cap,
                        0, 0,
                        auth0_user_id, auth0_metadata, datetime.now() if auth0_user_id else None,
                        datetime.now(), datetime.now()
                    ))
                    
                    conn.commit()
                    self.logger.info(f"User {email} created successfully")
                    print(f"[DEBUG] ✅ User created successfully: {email}")
                    return True
                    
        except Exception as e:
            self.logger.error(f"Error adding user {email}: {e}")
            print(f"[ERROR] ❌ Failed to create user {email}: {e}")
            return False
    
    def _get_tier_defaults(self, tier_id: str) -> dict:
        """Get default search limits for a subscription tier"""
        tier_defaults = {
            'free': {'searches_quota': 3, 'zip_search_cap': 0},
            'starter': {'searches_quota': 20, 'zip_search_cap': 1},
            'pro': {'searches_quota': 75, 'zip_search_cap': 5},
            'enterprise': {'searches_quota': 200, 'zip_search_cap': 12},
            'admin': {'searches_quota': 999999, 'zip_search_cap': 999999}
        }
        return tier_defaults.get(tier_id, tier_defaults['free'])

    def update_user(self, email: str, **kwargs) -> bool:
        """Update user data"""
        try:
            with self.get_db_connection() as conn:
                with conn.cursor() as cursor:
                    # Get current user data to determine tier
                    cursor.execute("SELECT subscription_tier FROM users WHERE email = %s", (email,))
                    user_data = cursor.fetchone()
                    if not user_data:
                        return False
                    
                    current_tier = user_data[0] or 'free'
                    
                    # Build update query dynamically
                    allowed_fields = [
                        'username', 'first_name', 'last_name', 'name',
                        'is_verified', 'is_admin', 'phone_number',
                        'searches_used_this_month', 'searches_quota',
                        'zip_search_count', 'zip_search_cap',
                        'subscription_tier', 'subscription_status',
                        'stripe_customer_id', 'last_login',
                        'total_searches_all_time', 'last_usage_reset',
                        'preferences', 'feature_flags',
                        'auth0_user_id', 'auth0_metadata', 'last_auth0_sync'
                    ]
                    
                    update_fields = []
                    values = []
                    
                    for key, value in kwargs.items():
                        if key in allowed_fields:
                            # Apply tier defaults when value is None
                            if value is None and key in ['searches_quota', 'zip_search_cap']:
                                tier_defaults = self._get_tier_defaults(current_tier)
                                value = tier_defaults.get(key, tier_defaults['searches_quota'] if key == 'searches_quota' else 0)
                            
                            update_fields.append(f"{key} = %s")
                            values.append(value)
                    
                    if not update_fields:
                        return True
                    
                    # Add updated_at timestamp
                    update_fields.append("updated_at = %s")
                    values.append(datetime.now())
                    values.append(email)
                    
                    query = f"""
                        UPDATE users 
                        SET {', '.join(update_fields)}
                        WHERE email = %s
                    """
                    
                    cursor.execute(query, values)
                    conn.commit()
                    
                    # Handle admin privilege updates
                    if kwargs.get('is_admin') == True:
                        self.update_user_subscription(email, 'admin', 'active')
                    
                    return True
                    
        except Exception as e:
            self.logger.error(f"Error updating user {email}: {e}")
            return False
    
    def update_user_subscription(self, email: str, tier_id: str, 
                               status: str = 'active', 
                               stripe_customer_id: str = None) -> bool:
        """Update user's subscription tier and status"""
        try:
            with self.get_db_connection() as conn:
                with conn.cursor() as cursor:
                    # Get user
                    cursor.execute("SELECT id, is_admin FROM users WHERE email = %s", (email,))
                    user_data = cursor.fetchone()
                    if not user_data:
                        return False
                    
                    user_id, is_admin = user_data
                    
                    # Force admin tier for admin users
                    if is_admin or email in ['matt_pagoria1@baylor.edu']:
                        tier_id = 'admin'
                        status = 'active'
                    
                    # Set search quota based on tier
                    tier_quotas = {
                        'free': 3,
                        'starter': 20,
                        'pro': 75,
                        'enterprise': 200,
                        'admin': 999999
                    }
                    search_quota = tier_quotas.get(tier_id, 3)
                    
                    # Update user subscription
                    cursor.execute("""
                        UPDATE users 
                        SET subscription_tier = %s, subscription_status = %s, 
                            searches_quota = %s, stripe_customer_id = %s, updated_at = %s
                        WHERE email = %s
                    """, (tier_id, status, search_quota, stripe_customer_id, datetime.now(), email))
                    
                    # Update or create subscription record
                    cursor.execute("""
                        INSERT INTO subscriptions (user_id, plan_id, status, stripe_customer_id, created_at, updated_at)
                        VALUES (%s, %s, %s, %s, %s, %s)
                        ON CONFLICT (user_id) DO UPDATE SET
                            plan_id = EXCLUDED.plan_id,
                            status = EXCLUDED.status,
                            stripe_customer_id = EXCLUDED.stripe_customer_id,
                            updated_at = EXCLUDED.updated_at
                    """, (user_id, tier_id, status, stripe_customer_id, datetime.now(), datetime.now()))
                    
                    conn.commit()
                    return True
                    
        except Exception as e:
            self.logger.error(f"Error updating subscription for {email}: {e}")
            return False
    
    def get_all_users(self) -> List[DatabaseUser]:
        """Get all users"""
        try:
            with self.get_db_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("SELECT * FROM users ORDER BY created_at DESC")
                    users_data = cursor.fetchall()
                    
                    users = []
                    for user_data in users_data:
                        user = DatabaseUser(dict(user_data))
                        users.append(user)
                    
                    return users
        except Exception as e:
            self.logger.error(f"Error getting all users: {e}")
            return []
    
    def get_user_properties(self, email: str) -> List[Dict[str, Any]]:
        """Get all saved properties for a user using email directly"""
        try:
            with self.get_db_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    # Check if user_email column exists (after migration)
                    cursor.execute("""
                        SELECT column_name 
                        FROM information_schema.columns 
                        WHERE table_name = 'saved_properties' 
                        AND column_name = 'user_email'
                    """)
                    has_user_email = cursor.fetchone() is not None
                    
                    if has_user_email:
                        # Use email directly (new method)
                        self.logger.info(f"🔍 Using email-based lookup for {email}")
                        return self._get_user_properties_by_email(cursor, email)
                    else:
                        # Fallback to old method with user_id lookup
                        self.logger.info(f"🔍 Using legacy user_id lookup for {email}")
                        cursor.execute("""
                            SELECT u.id FROM users u WHERE u.email = %s
                        """, (email,))
                        
                        user_data = cursor.fetchone()
                        if not user_data:
                            return []
                        
                        return self._get_user_properties(cursor, user_data['id'])
        except Exception as e:
            self.logger.error(f"Error getting properties for {email}: {e}")
            return []
    
    def _get_user_properties_by_email(self, cursor, email: str) -> List[Dict[str, Any]]:
        """Get saved properties for a user using email directly (post-migration)"""
        try:
            cursor.execute("""
                SELECT property_id, address, city, state, zip_code,
                       property_data, analysis_data, notes, tags,
                       created_at, updated_at, user_email
                FROM saved_properties 
                WHERE user_email = %s 
                ORDER BY created_at DESC
            """, (email,))
            
            properties = []
            for row in cursor.fetchall():
                # Handle datetime fields - ensure they're datetime objects
                created_at = row['created_at']
                updated_at = row['updated_at']
                
                # Convert to datetime objects if they're strings
                if isinstance(created_at, str):
                    try:
                        created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                    except ValueError:
                        created_at = datetime.now()
                
                if isinstance(updated_at, str):
                    try:
                        updated_at = datetime.fromisoformat(updated_at.replace('Z', '+00:00'))
                    except ValueError:
                        updated_at = datetime.now()
                
                prop = {
                    'id': row['property_id'],
                    'address': row['address'],
                    'city': row['city'],
                    'state': row['state'],
                    'zip_code': row['zip_code'],
                    'notes': row['notes'],
                    'tags': row['tags'],
                    'created_at': created_at,
                    'updated_at': updated_at,
                    'user_email': row['user_email']
                }
                
                # Parse JSON data
                try:
                    if row['property_data']:
                        prop.update(json.loads(row['property_data']))
                    if row['analysis_data']:
                        prop['analysis'] = json.loads(row['analysis_data'])
                except json.JSONDecodeError:
                    pass
                
                properties.append(prop)
            
            return properties
        except Exception as e:
            self.logger.error(f"Error getting properties by email for {email}: {e}")
            return []
    
    def _get_user_properties(self, cursor, user_id: int) -> List[Dict[str, Any]]:
        """Get saved properties for a user (internal method)"""
        try:
            cursor.execute("""
                SELECT property_id, address, city, state, zip_code,
                       property_data, analysis_data, notes, tags,
                       created_at, updated_at
                FROM saved_properties 
                WHERE user_id = %s 
                ORDER BY created_at DESC
            """, (user_id,))
            
            properties = []
            for row in cursor.fetchall():
                # Handle datetime fields - ensure they're datetime objects
                created_at = row['created_at']
                updated_at = row['updated_at']
                
                # Convert to datetime objects if they're strings
                if isinstance(created_at, str):
                    try:
                        created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                    except ValueError:
                        created_at = datetime.now()
                
                if isinstance(updated_at, str):
                    try:
                        updated_at = datetime.fromisoformat(updated_at.replace('Z', '+00:00'))
                    except ValueError:
                        updated_at = datetime.now()
                
                prop = {
                    'id': row['property_id'],
                    'address': row['address'],
                    'city': row['city'],
                    'state': row['state'],
                    'zip_code': row['zip_code'],
                    'notes': row['notes'],
                    'tags': row['tags'],
                    'created_at': created_at,
                    'updated_at': updated_at
                }
                
                # Parse JSON data
                try:
                    if row['property_data']:
                        prop.update(json.loads(row['property_data']))
                    if row['analysis_data']:
                        prop['analysis'] = json.loads(row['analysis_data'])
                except json.JSONDecodeError:
                    pass
                
                properties.append(prop)
            
            return properties
        except Exception as e:
            self.logger.error(f"Error getting properties for user {user_id}: {e}")
            return []
    
    def save_property(self, email: str, property_data: Dict[str, Any]) -> bool:
        """Save a property for a user with proper datetime handling and email-based storage"""
        try:
            with self.get_db_connection() as conn:
                with conn.cursor() as cursor:
                    # Check if user_email column exists (after migration)
                    cursor.execute("""
                        SELECT column_name 
                        FROM information_schema.columns 
                        WHERE table_name = 'saved_properties' 
                        AND column_name = 'user_email'
                    """)
                    has_user_email = cursor.fetchone() is not None
                    
                    if has_user_email:
                        # Use email-based storage (new method)
                        return self._save_property_by_email(cursor, conn, email, property_data)
                    else:
                        # Fallback to legacy user_id method
                        return self._save_property_legacy(cursor, conn, email, property_data)
                        
        except Exception as e:
            import traceback
            self.logger.error(f"Error saving property for {email}: {e}")
            self.logger.error(f"Traceback: {traceback.format_exc()}")
            print(f"[ERROR] Database save_property failed for {email}: {e}")
            print(f"[ERROR] Traceback: {traceback.format_exc()}")
            return False
    
    def _save_property_by_email(self, cursor, conn, email: str, property_data: Dict[str, Any]) -> bool:
        """Save property using email directly (post-migration)"""
        try:
            # Verify user exists
            cursor.execute("SELECT email FROM users WHERE email = %s", (email,))
            user_data = cursor.fetchone()
            if not user_data:
                self.logger.error(f"User not found: {email}")
                return False
            
            # Extract property details
            property_id = property_data.get('id', f"prop_{datetime.now().timestamp()}")
            address = property_data.get('address', 'Unknown Address')
            city = property_data.get('city', '')
            state = property_data.get('state', '')
            zip_code = property_data.get('zip_code', '')
            notes = property_data.get('notes', '')
            tags = property_data.get('tags', '')
            
            # Create clean copies of data without datetime objects
            property_data_clean = {}
            analysis_data_clean = {}
            
            # Process property data - exclude datetime fields and store them separately
            for key, value in property_data.items():
                if key not in ['created_at', 'updated_at'] and not isinstance(value, datetime):
                    property_data_clean[key] = value
            
            # Separate analysis data
            analysis_data = property_data.get('analysis', {})
            for key, value in analysis_data.items():
                if not isinstance(value, datetime):
                    analysis_data_clean[key] = value
            
            # Also check calculations field for compatibility
            calculations_data = property_data.get('calculations', {})
            if calculations_data:
                for key, value in calculations_data.items():
                    if not isinstance(value, datetime):
                        analysis_data_clean[key] = value
            
            current_time = datetime.now()
            
            # Insert or update property using email directly
            cursor.execute("""
                INSERT INTO saved_properties (
                    user_email, property_id, address, city, state, zip_code,
                    property_data, analysis_data, notes, tags,
                    created_at, updated_at
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                ) ON CONFLICT (user_email, property_id) DO UPDATE SET
                    address = EXCLUDED.address,
                    city = EXCLUDED.city,
                    state = EXCLUDED.state,
                    zip_code = EXCLUDED.zip_code,
                    property_data = EXCLUDED.property_data,
                    analysis_data = EXCLUDED.analysis_data,
                    notes = EXCLUDED.notes,
                    tags = EXCLUDED.tags,
                    updated_at = EXCLUDED.updated_at
            """, (
                email, property_id, address, city, state, zip_code,
                safe_json_dumps(property_data_clean), safe_json_dumps(analysis_data_clean),
                notes, tags, current_time, current_time
            ))
            
            conn.commit()
            self.logger.info(f"Successfully saved property {property_id} for user {email} using email-based storage")
            return True
            
        except Exception as e:
            self.logger.error(f"Error in email-based save for {email}: {e}")
            return False
    
    def _save_property_legacy(self, cursor, conn, email: str, property_data: Dict[str, Any]) -> bool:
        """Save property using legacy user_id method (pre-migration)"""
        try:
            # Get user ID (legacy method)
            cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            user_data = cursor.fetchone()
            if not user_data:
                self.logger.error(f"User not found: {email}")
                return False
            
            user_id = user_data[0]
            
            # Extract property details
            property_id = property_data.get('id', f"prop_{datetime.now().timestamp()}")
            address = property_data.get('address', 'Unknown Address')
            city = property_data.get('city', '')
            state = property_data.get('state', '')
            zip_code = property_data.get('zip_code', '')
            notes = property_data.get('notes', '')
            tags = property_data.get('tags', '')
            
            # Create clean copies of data without datetime objects
            property_data_clean = {}
            analysis_data_clean = {}
            
            # Process property data - exclude datetime fields and store them separately
            for key, value in property_data.items():
                if key not in ['created_at', 'updated_at'] and not isinstance(value, datetime):
                    property_data_clean[key] = value
            
            # Separate analysis data
            analysis_data = property_data.get('analysis', {})
            for key, value in analysis_data.items():
                if not isinstance(value, datetime):
                    analysis_data_clean[key] = value
            
            # Also check calculations field for compatibility
            calculations_data = property_data.get('calculations', {})
            if calculations_data:
                for key, value in calculations_data.items():
                    if not isinstance(value, datetime):
                        analysis_data_clean[key] = value
            
            current_time = datetime.now()
            
            # Insert or update property with safe JSON serialization (legacy method)
            cursor.execute("""
                INSERT INTO saved_properties (
                    user_id, property_id, address, city, state, zip_code,
                    property_data, analysis_data, notes, tags,
                    created_at, updated_at
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                ) ON CONFLICT (user_id, property_id) DO UPDATE SET
                    address = EXCLUDED.address,
                    city = EXCLUDED.city,
                    state = EXCLUDED.state,
                    zip_code = EXCLUDED.zip_code,
                    property_data = EXCLUDED.property_data,
                    analysis_data = EXCLUDED.analysis_data,
                    notes = EXCLUDED.notes,
                    tags = EXCLUDED.tags,
                    updated_at = EXCLUDED.updated_at
            """, (
                user_id, property_id, address, city, state, zip_code,
                safe_json_dumps(property_data_clean), safe_json_dumps(analysis_data_clean),
                notes, tags, current_time, current_time
            ))
            
            conn.commit()
            self.logger.info(f"Successfully saved property {property_id} for user {email} using legacy user_id storage")
            return True
            
        except Exception as e:
            self.logger.error(f"Error in legacy save for {email}: {e}")
            return False
    
    def delete_property(self, email: str, property_id: str) -> bool:
        """Delete a saved property"""
        try:
            print(f"[DEBUG] 🗑️ Starting deletion for property {property_id} for user {email}")
            
            with self.get_db_connection() as conn:
                with conn.cursor() as cursor:
                    # Check if user_email column exists (after migration)
                    cursor.execute("""
                        SELECT column_name 
                        FROM information_schema.columns 
                        WHERE table_name = 'saved_properties' 
                        AND column_name = 'user_email'
                    """)
                    has_user_email = cursor.fetchone() is not None
                    
                    if has_user_email:
                        # Use email-based deletion (new method)
                        print(f"[DEBUG] 🔍 Using email-based deletion for {email}")
                        return self._delete_property_by_email(cursor, conn, email, property_id)
                    else:
                        # Fallback to legacy user_id method
                        print(f"[DEBUG] 🔍 Using legacy user_id deletion for {email}")
                        return self._delete_property_by_user_id(cursor, conn, email, property_id)
                    
        except Exception as e:
            print(f"[ERROR] ❌ Exception during property deletion: {str(e)}")
            import traceback
            print(f"[ERROR] Full traceback: {traceback.format_exc()}")
            self.logger.error(f"Error deleting property {property_id} for {email}: {e}")
            return False
    
    def _delete_property_by_email(self, cursor, conn, email: str, property_id: str) -> bool:
        """Delete property using email directly (post-migration)"""
        try:
            print(f"[DEBUG] 🔍 Verifying user exists: {email}")
            cursor.execute("SELECT email FROM users WHERE email = %s", (email,))
            user_data = cursor.fetchone()
            if not user_data:
                print(f"[ERROR] ❌ User not found for email: {email}")
                return False
            
            # List all properties for this user to debug
            print(f"[DEBUG] 🔍 Listing all properties for email {email}:")
            cursor.execute("""
                SELECT property_id, address FROM saved_properties 
                WHERE user_email = %s
                ORDER BY created_at DESC
            """, (email,))
            
            all_properties = cursor.fetchall()
            if all_properties:
                for prop in all_properties:
                    print(f"[DEBUG] 📋 Property: {prop[1]} (ID: {prop[0]})")
            else:
                print(f"[DEBUG] 📋 No properties found for email {email}")
            
            # Check if property exists before deletion
            print(f"[DEBUG] 🔍 Checking if property {property_id} exists for email {email}")
            cursor.execute("""
                SELECT property_id, address FROM saved_properties 
                WHERE user_email = %s AND property_id = %s
            """, (email, property_id))
            
            existing_property = cursor.fetchone()
            if not existing_property:
                print(f"[ERROR] ❌ Property {property_id} not found for email {email}")
                return False
            
            print(f"[DEBUG] ✅ Found property: {existing_property[1]} (ID: {existing_property[0]})")
            
            # Delete the property
            print(f"[DEBUG] 🗑️ Executing DELETE query...")
            cursor.execute("""
                DELETE FROM saved_properties 
                WHERE user_email = %s AND property_id = %s
            """, (email, property_id))
            
            deleted_count = cursor.rowcount
            print(f"[DEBUG] 📊 DELETE query affected {deleted_count} rows")
            
            conn.commit()
            print(f"[DEBUG] ✅ Transaction committed")
            
            success = deleted_count > 0
            print(f"[DEBUG] {'✅ SUCCESS' if success else '❌ FAILED'}: Property deletion {'succeeded' if success else 'failed'}")
            
            return success
            
        except Exception as e:
            print(f"[ERROR] ❌ Exception during email-based property deletion: {str(e)}")
            import traceback
            print(f"[ERROR] Full traceback: {traceback.format_exc()}")
            return False
    
    def _delete_property_by_user_id(self, cursor, conn, email: str, property_id: str) -> bool:
        """Delete property using user_id (legacy method)"""
        try:
            # Get user ID
            print(f"[DEBUG] 🔍 Looking up user ID for email: {email}")
            cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            user_data = cursor.fetchone()
            if not user_data:
                print(f"[ERROR] ❌ User not found for email: {email}")
                return False
            
            user_id = user_data[0]
            print(f"[DEBUG] ✅ Found user_id: {user_id}")
            
            # List all properties for this user to debug
            print(f"[DEBUG] 🔍 Listing all properties for user_id {user_id}:")
            cursor.execute("""
                SELECT property_id, address FROM saved_properties 
                WHERE user_id = %s
                ORDER BY created_at DESC
            """, (user_id,))
            
            all_properties = cursor.fetchall()
            if all_properties:
                for prop in all_properties:
                    print(f"[DEBUG] 📋 Property: {prop[1]} (ID: {prop[0]})")
            else:
                print(f"[DEBUG] 📋 No properties found for user_id {user_id}")
            
            # Check if property exists before deletion
            print(f"[DEBUG] 🔍 Checking if property {property_id} exists for user_id {user_id}")
            cursor.execute("""
                SELECT property_id, address FROM saved_properties 
                WHERE user_id = %s AND property_id = %s
            """, (user_id, property_id))
            
            existing_property = cursor.fetchone()
            if not existing_property:
                print(f"[ERROR] ❌ Property {property_id} not found for user_id {user_id}")
                return False
            
            print(f"[DEBUG] ✅ Found property: {existing_property[1]} (ID: {existing_property[0]})")
            
            # Delete the property
            print(f"[DEBUG] 🗑️ Executing DELETE query...")
            cursor.execute("""
                DELETE FROM saved_properties 
                WHERE user_id = %s AND property_id = %s
            """, (user_id, property_id))
            
            deleted_count = cursor.rowcount
            print(f"[DEBUG] 📊 DELETE query affected {deleted_count} rows")
            
            conn.commit()
            print(f"[DEBUG] ✅ Transaction committed")
            
            success = deleted_count > 0
            print(f"[DEBUG] {'✅ SUCCESS' if success else '❌ FAILED'}: Property deletion {'succeeded' if success else 'failed'}")
            
            return success
            
        except Exception as e:
            print(f"[ERROR] ❌ Exception during user_id-based property deletion: {str(e)}")
            import traceback
            print(f"[ERROR] Full traceback: {traceback.format_exc()}")
            return False
    
    def save_user_property(self, email: str, address: str, property_data=None, calculations=None, notes=''):
        """Save a property to a user's account (compatible with old FileBasedUserManager interface)"""
        # Create property data structure compatible with the old format
        property_data = property_data or {}
        calculations = calculations or {}
        
        property_id = str(uuid.uuid4())
        
        # Parse address to extract city, state, zip_code
        city, state, zip_code = '', '', ''
        try:
            # Address format: "1013 LA Vega St, Waco, TX 76705"
            if ',' in address:
                parts = [part.strip() for part in address.split(',')]
                if len(parts) >= 2:
                    # Last part might be "TX 76705" or just state
                    last_part = parts[-1].strip()
                    if ' ' in last_part:
                        # Split "TX 76705" into state and zip
                        state_zip = last_part.split()
                        state = state_zip[0] if len(state_zip) > 0 else ''
                        zip_code = state_zip[1] if len(state_zip) > 1 else ''
                    else:
                        state = last_part
                    
                    # Second to last part is usually city
                    if len(parts) >= 2:
                        city = parts[-2].strip()
        except Exception as e:
            self.logger.warning(f"Failed to parse address {address}: {e}")
        
        # Build the complete property data structure for save_property method
        # Note: removed created_at/updated_at as they're handled by the database
        complete_property_data = {
            'id': property_id,
            'address': address,
            'city': city,
            'state': state,
            'zip_code': zip_code,
            'property_data': property_data,
            'analysis': calculations,  # Use 'analysis' key as expected by save_property
            'calculations': calculations,  # Keep both for compatibility
            'notes': notes,
            'tags': '',
            'is_favorite': False
        }
        
        # Use the existing save_property method
        print(f"[DEBUG] About to call save_property with complete_property_data keys: {list(complete_property_data.keys())}")
        print(f"[DEBUG] Address: {address}, City: {city}, State: {state}, Zip: {zip_code}")
        
        success = self.save_property(email, complete_property_data)
        
        print(f"[DEBUG] save_property returned: {success}")
        
        if success:
            return complete_property_data
        else:
            return None
    
    def delete_user_property(self, email: str, property_id: str) -> bool:
        """Delete a saved property from a user's account (compatible with old FileBasedUserManager interface)"""
        return self.delete_property(email, property_id)
    
    def get_property_by_address(self, email: str, address: str):
        """Find a saved property by its address for a specific user"""
        try:
            with self.get_db_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    # Get user ID
                    cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
                    user_data = cursor.fetchone()
                    if not user_data:
                        return None
                    
                    user_id = user_data['id']
                    
                    # Find property by address
                    cursor.execute("""
                        SELECT property_id, address, city, state, zip_code, 
                               property_data, analysis_data, notes, tags,
                               created_at, updated_at
                        FROM saved_properties 
                        WHERE user_id = %s AND address = %s
                        LIMIT 1
                    """, (user_id, address))
                    
                    property_data = cursor.fetchone()
                    if not property_data:
                        return None
                    
                    # Parse JSON fields
                    try:
                        property_json = json.loads(property_data['property_data']) if property_data['property_data'] else {}
                        analysis_json = json.loads(property_data['analysis_data']) if property_data['analysis_data'] else {}
                    except (json.JSONDecodeError, TypeError):
                        property_json = {}
                        analysis_json = {}
                    
                    # Handle datetime fields - ensure they're datetime objects
                    created_at = property_data['created_at']
                    updated_at = property_data['updated_at']
                    
                    # Convert to datetime objects if they're strings
                    if isinstance(created_at, str):
                        try:
                            created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                        except ValueError:
                            created_at = datetime.now()
                    
                    if isinstance(updated_at, str):
                        try:
                            updated_at = datetime.fromisoformat(updated_at.replace('Z', '+00:00'))
                        except ValueError:
                            updated_at = datetime.now()
                    
                    # Return data in the format expected by the old system
                    return {
                        'id': property_data['property_id'],
                        'address': property_data['address'],
                        'city': property_data['city'],
                        'state': property_data['state'],
                        'zip_code': property_data['zip_code'],
                        'property_data': property_json,
                        'calculations': analysis_json,
                        'notes': property_data['notes'] or '',
                        'tags': property_data['tags'] or '',
                        'created_at': created_at,
                        'updated_at': updated_at,
                        'is_favorite': False  # Default for compatibility
                    }
                    
        except Exception as e:
            self.logger.error(f"Error finding property by address {address} for {email}: {e}")
            return None
    
    # Legacy compatibility methods
    def load_users(self) -> Dict[str, Dict[str, Any]]:
        """Load users in legacy format for backward compatibility"""
        users = self.get_all_users()
        user_dict = {}
        
        for user in users:
            user_dict[user.email] = {
                'username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'password_hash': user.password_hash,
                'is_admin': user.is_admin,
                'search_count': user.search_count,
                'search_cap': user.search_cap,
                'zip_search_count': user.zip_search_count,
                'zip_search_cap': user.zip_search_cap,
                'email_verified': user.email_verified,
                'created_at': user.created_at.isoformat() if user.created_at else None,
                'last_login': user.last_login.isoformat() if user.last_login else None,
                'phone_number': user.phone_number,
                'subscription_tier': user.subscription_tier,
                'subscription_status': user.subscription_status,
                'stripe_customer_id': user.stripe_customer_id,
                'saved_properties': user.saved_properties
            }
        
        return user_dict
    
    def save_users(self, users_data: Dict[str, Dict[str, Any]]):
        """Save users in legacy format (no-op for database version)"""
        # This is a no-op for the database version
        # All updates should go through the proper update methods
        pass 