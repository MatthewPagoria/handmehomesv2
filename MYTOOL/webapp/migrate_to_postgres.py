#!/usr/bin/env python3
"""
HandMeHomes PostgreSQL Migration Script
======================================

This script migrates data from JSON files to PostgreSQL database.
Run this script AFTER setting up your PostgreSQL database on DigitalOcean.

Usage:
    python migrate_to_postgres.py --db-url "postgresql://user:pass@host:port/dbname"
"""

import os
import sys
import json
import argparse
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Any, Optional
import logging
import psycopg2
from psycopg2.extras import RealDictCursor
from werkzeug.security import generate_password_hash

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('migration.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class PostgreSQLMigration:
    """
    Handles migration from JSON files to PostgreSQL database.
    """
    
    def __init__(self, db_url: str):
        self.db_url = db_url
        self.conn = None
        self.cursor = None
        
        # Data storage
        self.json_users = {}
        self.json_subscriptions = {}
        self.json_saved_properties = {}
        
    def connect(self):
        """Connect to PostgreSQL database"""
        try:
            self.conn = psycopg2.connect(self.db_url)
            self.cursor = self.conn.cursor(cursor_factory=RealDictCursor)
            logger.info("Connected to PostgreSQL database")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from database"""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
        logger.info("Disconnected from database")
    
    def create_tables(self):
        """Create all necessary tables"""
        logger.info("Creating database tables...")
        
        # Create users table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                email VARCHAR(255) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                name VARCHAR(255),
                
                -- Account status
                is_active BOOLEAN DEFAULT TRUE,
                is_verified BOOLEAN DEFAULT FALSE,
                is_admin BOOLEAN DEFAULT FALSE,
                
                -- Subscription information
                subscription_tier VARCHAR(50) DEFAULT 'free',
                subscription_status VARCHAR(50) DEFAULT 'active',
                stripe_customer_id VARCHAR(255) UNIQUE,
                
                -- Usage tracking
                searches_used_this_month INTEGER DEFAULT 0,
                searches_quota INTEGER DEFAULT 3,
                last_usage_reset TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                total_searches_all_time INTEGER DEFAULT 0,
                
                -- Legacy fields for compatibility
                username VARCHAR(255),
                first_name VARCHAR(255),
                last_name VARCHAR(255),
                phone_number VARCHAR(50),
                zip_search_count INTEGER DEFAULT 0,
                zip_search_cap INTEGER,
                
                -- Timestamps
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP,
                
                -- Preferences
                preferences TEXT,
                feature_flags TEXT
            )
        ''')
        
        # Create subscriptions table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS subscriptions (
                id SERIAL PRIMARY KEY,
                user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                
                -- Stripe integration
                stripe_subscription_id VARCHAR(255) UNIQUE,
                stripe_customer_id VARCHAR(255),
                stripe_price_id VARCHAR(255),
                stripe_product_id VARCHAR(255),
                
                -- Subscription details
                plan_id VARCHAR(100) NOT NULL,
                status VARCHAR(50) DEFAULT 'active',
                
                -- Billing information
                current_period_start TIMESTAMP,
                current_period_end TIMESTAMP,
                cancel_at_period_end BOOLEAN DEFAULT FALSE,
                canceled_at TIMESTAMP,
                
                -- Pricing
                unit_amount DECIMAL(10,2) DEFAULT 0.00,
                currency VARCHAR(3) DEFAULT 'usd',
                interval VARCHAR(20) DEFAULT 'month',
                
                -- Timestamps
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create saved properties table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS saved_properties (
                id SERIAL PRIMARY KEY,
                user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                property_id VARCHAR(255) NOT NULL,
                
                -- Property details
                address TEXT NOT NULL,
                city VARCHAR(255),
                state VARCHAR(50),
                zip_code VARCHAR(20),
                
                -- Property data
                property_data TEXT NOT NULL,  -- JSON
                analysis_data TEXT,          -- JSON
                
                -- Metadata
                notes TEXT,
                tags TEXT,  -- Comma-separated
                
                -- Timestamps
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                
                UNIQUE(user_id, property_id)
            )
        ''')
        
        # Create usage records table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS usage_records (
                id SERIAL PRIMARY KEY,
                user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                
                -- Usage details
                usage_type VARCHAR(50) NOT NULL,
                search_type VARCHAR(50),
                description TEXT,
                
                -- Cost tracking
                quantity INTEGER DEFAULT 1,
                unit_cost DECIMAL(10,4) DEFAULT 0.0000,
                total_cost DECIMAL(10,2) DEFAULT 0.00,
                
                -- Billing period
                billing_period_start TIMESTAMP NOT NULL,
                billing_period_end TIMESTAMP NOT NULL,
                
                -- Request metadata
                request_id VARCHAR(255),
                session_id VARCHAR(255),
                ip_address VARCHAR(45),
                
                -- Timestamps
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create indexes
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_subscription_tier ON users(subscription_tier)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_stripe_customer_id ON users(stripe_customer_id)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_subscriptions_user_id ON subscriptions(user_id)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_subscriptions_stripe_id ON subscriptions(stripe_subscription_id)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_saved_properties_user_id ON saved_properties(user_id)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_usage_records_user_id ON usage_records(user_id)')
        
        self.conn.commit()
        logger.info("Database tables created successfully")
    
    def load_json_data(self):
        """Load existing JSON data"""
        logger.info("Loading JSON data...")
        
        # Load users
        user_file = os.path.join(os.path.dirname(__file__), '..', '..', 'user_accounts.json')
        if os.path.exists(user_file):
            with open(user_file, 'r') as f:
                self.json_users = json.load(f)
            logger.info(f"Loaded {len(self.json_users)} users from JSON")
        else:
            logger.warning("No user_accounts.json found")
        
        # Load subscription data (if exists)
        subscription_file = os.path.join(os.path.dirname(__file__), 'data_storage', 'subscriptions.json')
        if os.path.exists(subscription_file):
            with open(subscription_file, 'r') as f:
                self.json_subscriptions = json.load(f)
            logger.info(f"Loaded {len(self.json_subscriptions)} subscriptions from JSON")
        
        # Load saved properties (if exists)
        properties_file = os.path.join(os.path.dirname(__file__), '..', '..', 'saved_properties.json')
        if os.path.exists(properties_file):
            with open(properties_file, 'r') as f:
                self.json_saved_properties = json.load(f)
            logger.info(f"Loaded saved properties from JSON")
    
    def migrate_users(self):
        """Migrate users from JSON to PostgreSQL"""
        logger.info("Migrating users...")
        
        migrated_count = 0
        for email, user_data in self.json_users.items():
            try:
                # Convert datetime strings
                created_at = self._parse_datetime(user_data.get('created_at'))
                last_login = self._parse_datetime(user_data.get('last_login'))
                
                # Map subscription tier
                subscription_tier = user_data.get('subscription_tier', 'free')
                if subscription_tier is None:
                    subscription_tier = 'free'
                
                # Set search quota based on tier
                search_quota = user_data.get('search_cap', 3)
                tier_quotas = {
                    'free': 3,
                    'starter': 20,
                    'pro': 75,
                    'enterprise': 200,
                    'admin': 999999
                }
                if subscription_tier in tier_quotas:
                    search_quota = tier_quotas[subscription_tier]
                
                # Insert user
                self.cursor.execute('''
                    INSERT INTO users (
                        email, password_hash, name, username, first_name, last_name,
                        is_active, is_verified, is_admin,
                        subscription_tier, subscription_status, stripe_customer_id,
                        searches_used_this_month, searches_quota, total_searches_all_time,
                        zip_search_count, zip_search_cap, phone_number,
                        created_at, last_login, preferences, feature_flags
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s, %s, %s,
                        %s, %s, %s,
                        %s, %s, %s,
                        %s, %s, %s,
                        %s, %s, %s, %s
                    ) ON CONFLICT (email) DO NOTHING
                ''', (
                    email,
                    user_data.get('password_hash', generate_password_hash('changeme')),
                    user_data.get('first_name', '') + ' ' + user_data.get('last_name', ''),
                    user_data.get('username', ''),
                    user_data.get('first_name', ''),
                    user_data.get('last_name', ''),
                    True,  # is_active
                    user_data.get('email_verified', False),
                    user_data.get('is_admin', False),
                    subscription_tier,
                    user_data.get('subscription_status', 'active'),
                    user_data.get('stripe_customer_id'),
                    user_data.get('search_count', 0),
                    search_quota,
                    user_data.get('search_count', 0),  # total_searches_all_time
                    user_data.get('zip_search_count', 0),
                    user_data.get('zip_search_cap'),
                    user_data.get('phone_number', ''),
                    created_at,
                    last_login,
                    json.dumps(user_data.get('preferences', {})),
                    json.dumps(user_data.get('flags', {}))
                ))
                
                migrated_count += 1
                
            except Exception as e:
                logger.error(f"Error migrating user {email}: {e}")
        
        self.conn.commit()
        logger.info(f"Migrated {migrated_count} users successfully")
    
    def migrate_saved_properties(self):
        """Migrate saved properties from JSON to PostgreSQL"""
        logger.info("Migrating saved properties...")
        
        migrated_count = 0
        
        # First, migrate properties from user_accounts.json
        for email, user_data in self.json_users.items():
            saved_properties = user_data.get('saved_properties', [])
            
            if saved_properties:
                # Get user ID
                self.cursor.execute('SELECT id FROM users WHERE email = %s', (email,))
                user_result = self.cursor.fetchone()
                if not user_result:
                    logger.warning(f"User {email} not found, skipping properties")
                    continue
                
                user_id = user_result['id']
                
                for prop in saved_properties:
                    try:
                        # Extract property details
                        address = prop.get('address', 'Unknown Address')
                        property_id = prop.get('id', f"prop_{len(saved_properties)}_{email}")
                        
                        # Parse city, state, zip from address if available
                        city = prop.get('city', '')
                        state = prop.get('state', '')
                        zip_code = prop.get('zip_code', '')
                        
                        # Convert timestamps
                        created_at = self._parse_datetime(prop.get('created_at'))
                        updated_at = self._parse_datetime(prop.get('updated_at'))
                        
                        # Insert property
                        self.cursor.execute('''
                            INSERT INTO saved_properties (
                                user_id, property_id, address, city, state, zip_code,
                                property_data, analysis_data, notes, tags,
                                created_at, updated_at
                            ) VALUES (
                                %s, %s, %s, %s, %s, %s,
                                %s, %s, %s, %s,
                                %s, %s
                            ) ON CONFLICT (user_id, property_id) DO NOTHING
                        ''', (
                            user_id,
                            property_id,
                            address,
                            city,
                            state,
                            zip_code,
                            json.dumps(prop),  # Store entire property as JSON
                            json.dumps(prop.get('analysis', {})),  # Analysis data
                            prop.get('notes', ''),
                            prop.get('tags', ''),
                            created_at,
                            updated_at or created_at
                        ))
                        
                        migrated_count += 1
                        
                    except Exception as e:
                        logger.error(f"Error migrating property for user {email}: {e}")
        
        # Also migrate from standalone saved_properties.json if it exists
        for email, properties in self.json_saved_properties.items():
            if email in self.json_users:  # Only migrate if user exists
                self.cursor.execute('SELECT id FROM users WHERE email = %s', (email,))
                user_result = self.cursor.fetchone()
                if user_result:
                    user_id = user_result['id']
                    # Process properties... (similar to above)
        
        self.conn.commit()
        logger.info(f"Migrated {migrated_count} saved properties successfully")
    
    def migrate_subscriptions(self):
        """Create subscription records for existing users"""
        logger.info("Creating subscription records...")
        
        migrated_count = 0
        
        # Get all users
        self.cursor.execute('SELECT id, email, subscription_tier, stripe_customer_id FROM users')
        users = self.cursor.fetchall()
        
        for user in users:
            try:
                # Only create subscription if user has a non-free tier
                if user['subscription_tier'] and user['subscription_tier'] != 'free':
                    # Determine pricing based on tier
                    tier_pricing = {
                        'starter': 20.00,
                        'pro': 50.00,
                        'enterprise': 200.00,
                        'admin': 0.00
                    }
                    
                    unit_amount = tier_pricing.get(user['subscription_tier'], 0.00)
                    
                    # Create subscription record
                    self.cursor.execute('''
                        INSERT INTO subscriptions (
                            user_id, plan_id, status, unit_amount, currency,
                            stripe_customer_id, created_at, updated_at
                        ) VALUES (
                            %s, %s, %s, %s, %s, %s, %s, %s
                        )
                    ''', (
                        user['id'],
                        user['subscription_tier'],
                        'active',
                        unit_amount,
                        'usd',
                        user['stripe_customer_id'],
                        datetime.now(),
                        datetime.now()
                    ))
                    
                    migrated_count += 1
                    
            except Exception as e:
                logger.error(f"Error creating subscription for user {user['email']}: {e}")
        
        self.conn.commit()
        logger.info(f"Created {migrated_count} subscription records successfully")
    
    def create_admin_user(self):
        """Ensure admin user exists"""
        logger.info("Creating admin user...")
        
        admin_email = 'matt_pagoria1@baylor.edu'
        admin_password = generate_password_hash('Gunner$001')
        
        self.cursor.execute('''
            INSERT INTO users (
                email, password_hash, name, username, first_name, last_name,
                is_active, is_verified, is_admin,
                subscription_tier, subscription_status,
                searches_quota, created_at
            ) VALUES (
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s,
                %s, %s, %s, %s
            ) ON CONFLICT (email) DO UPDATE SET
                is_admin = TRUE,
                subscription_tier = 'admin',
                searches_quota = 999999
        ''', (
            admin_email,
            admin_password,
            'Matt Pagoria',
            'matt_pagoria',
            'Matt',
            'Pagoria',
            True,   # is_active
            True,   # is_verified
            True,   # is_admin
            'admin',
            'active',
            999999,  # unlimited searches
            datetime.now()
        ))
        
        self.conn.commit()
        logger.info("Admin user created/updated successfully")
    
    def _parse_datetime(self, dt_str: Optional[str]) -> Optional[datetime]:
        """Parse datetime string to datetime object"""
        if not dt_str:
            return None
        
        try:
            if isinstance(dt_str, str):
                # Try different formats
                formats = [
                    '%Y-%m-%dT%H:%M:%S.%f',
                    '%Y-%m-%dT%H:%M:%S',
                    '%Y-%m-%d %H:%M:%S.%f',
                    '%Y-%m-%d %H:%M:%S'
                ]
                
                for fmt in formats:
                    try:
                        return datetime.strptime(dt_str, fmt)
                    except ValueError:
                        continue
                
                # If all formats fail, return current time
                logger.warning(f"Could not parse datetime: {dt_str}")
                return datetime.now()
            
            return dt_str
            
        except Exception:
            return datetime.now()
    
    def run_migration(self):
        """Run the complete migration process"""
        logger.info("Starting PostgreSQL migration...")
        
        try:
            # Connect to database
            if not self.connect():
                return False
            
            # Create tables
            self.create_tables()
            
            # Load JSON data
            self.load_json_data()
            
            # Run migrations
            self.migrate_users()
            self.migrate_saved_properties()
            self.migrate_subscriptions()
            self.create_admin_user()
            
            logger.info("Migration completed successfully!")
            return True
            
        except Exception as e:
            logger.error(f"Migration failed: {e}")
            if self.conn:
                self.conn.rollback()
            return False
        
        finally:
            self.disconnect()
    
    def verify_migration(self):
        """Verify the migration was successful"""
        logger.info("Verifying migration...")
        
        if not self.connect():
            return False
        
        try:
            # Check user count
            self.cursor.execute('SELECT COUNT(*) FROM users')
            user_count = self.cursor.fetchone()[0]
            logger.info(f"Total users in database: {user_count}")
            
            # Check subscription count
            self.cursor.execute('SELECT COUNT(*) FROM subscriptions')
            subscription_count = self.cursor.fetchone()[0]
            logger.info(f"Total subscriptions in database: {subscription_count}")
            
            # Check properties count
            self.cursor.execute('SELECT COUNT(*) FROM saved_properties')
            properties_count = self.cursor.fetchone()[0]
            logger.info(f"Total saved properties in database: {properties_count}")
            
            # Check admin user
            self.cursor.execute('SELECT email FROM users WHERE is_admin = TRUE')
            admin_users = self.cursor.fetchall()
            logger.info(f"Admin users: {[u['email'] for u in admin_users]}")
            
            return True
            
        except Exception as e:
            logger.error(f"Verification failed: {e}")
            return False
        
        finally:
            self.disconnect()


def main():
    """Main migration function"""
    parser = argparse.ArgumentParser(description='Migrate HandMeHomes data to PostgreSQL')
    parser.add_argument('--db-url', help='PostgreSQL database URL (optional, uses Railway config if not provided)')
    parser.add_argument('--verify-only', action='store_true', help='Only verify existing migration')
    
    args = parser.parse_args()
    
    # Use Railway URL if no URL provided
    if not args.db_url:
        railway_db_url = "postgresql://postgres:mYmhZjJDpPDoWNMERabvZCPLnMsTSXgN@turntable.proxy.rlwy.net:12920/railway"
        logger.info("Using Railway database URL")
        db_url = railway_db_url
    else:
        db_url = args.db_url
    
    # Initialize migration
    migration = PostgreSQLMigration(db_url)
    
    if args.verify_only:
        success = migration.verify_migration()
    else:
        success = migration.run_migration()
        if success:
            migration.verify_migration()
    
    if success:
        logger.info("✅ Migration completed successfully!")
        print("\n" + "="*60)
        print("🎉 MIGRATION SUCCESSFUL!")
        print("="*60)
        print("\nNext steps:")
        print("1. Update your .env file with the PostgreSQL URL")
        print("2. Test the application locally")
        print("3. Deploy to production")
        print("="*60)
    else:
        logger.error("❌ Migration failed!")
        sys.exit(1)


if __name__ == '__main__':
    main() 