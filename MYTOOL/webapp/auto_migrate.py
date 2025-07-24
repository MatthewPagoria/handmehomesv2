#!/usr/bin/env python3
"""
Auto-Migration Script for HandMeHomes
=====================================

This script automatically migrates user data from JSON files to PostgreSQL
when the application starts. It runs safely and only migrates data if needed.
"""

import os
import json
import logging
from datetime import datetime
from typing import Dict, Any
from werkzeug.security import check_password_hash, generate_password_hash
import psycopg2
from psycopg2.extras import RealDictCursor

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AutoMigration:
    """
    Auto-migration class that safely migrates data on app startup
    """
    
    def __init__(self, db_url: str = None):
        self.db_url = db_url or os.environ.get('DATABASE_URL')
        if not self.db_url:
            raise ValueError("Database URL is required")
        
        self.conn = None
        self.cursor = None
        
    def connect(self):
        """Connect to the database"""
        try:
            self.conn = psycopg2.connect(self.db_url)
            self.cursor = self.conn.cursor(cursor_factory=RealDictCursor)
            return True
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from the database"""
        if self.cursor:
            self.cursor.close()
        if self.conn:
            self.conn.close()
        
    def should_migrate(self) -> bool:
        """
        Check if migration is needed by checking if users table exists and has data
        """
        try:
            if not self.connect():
                logger.error("Cannot connect to database")
                return False
            
            # Check if users table exists
            self.cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'users'
                );
            """)
            
            table_exists = self.cursor.fetchone()[0]
            
            if not table_exists:
                logger.info("Users table does not exist, migration needed")
                return True
            
            # Check if users table has data
            self.cursor.execute("SELECT COUNT(*) FROM users;")
            user_count = self.cursor.fetchone()[0]
            
            logger.info(f"Users table has {user_count} records")
            
            if user_count == 0:
                logger.info("Users table is empty, migration needed")
                return True
            else:
                logger.info("Users table has data, no migration needed")
                return False
                
        except Exception as e:
            logger.error(f"Error checking if migration needed: {e}")
            return False
        finally:
            self.disconnect()
    
    def migrate_users_from_json(self) -> bool:
        """
        Migrate users from user_accounts.json to PostgreSQL
        """
        try:
            # Load JSON data
            json_file = os.path.join(os.path.dirname(__file__), 'user_accounts.json')
            if not os.path.exists(json_file):
                logger.error(f"JSON file not found: {json_file}")
                return False
                
            with open(json_file, 'r') as f:
                users_data = json.load(f)
            
            logger.info(f"Loaded {len(users_data)} users from JSON file")
            
            if not self.connect():
                return False
            
            migrated_count = 0
            
            for email, user_data in users_data.items():
                try:
                    # Check if user already exists
                    self.cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
                    existing_user = self.cursor.fetchone()
                    
                    if existing_user:
                        logger.info(f"User {email} already exists, skipping")
                        continue
                    
                    # Prepare user data for insertion
                    created_at = self._parse_datetime(user_data.get('created_at'))
                    last_login = self._parse_datetime(user_data.get('last_login'))
                    
                    # Insert user - password_hash is already in the correct format
                    self.cursor.execute("""
                        INSERT INTO users (
                            email, password_hash, name, is_admin, is_active, is_verified,
                            subscription_tier, subscription_status, stripe_customer_id,
                            searches_used_this_month, searches_quota, created_at, last_login
                        ) VALUES (
                            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                        )
                    """, (
                        email,
                        user_data.get('password_hash'),  # Use existing hash directly
                        f"{user_data.get('first_name', '')} {user_data.get('last_name', '')}".strip(),
                        user_data.get('is_admin', False),
                        True,  # is_active
                        user_data.get('email_verified', False),
                        user_data.get('subscription_tier', 'free'),
                        user_data.get('subscription_status', 'active'),
                        user_data.get('stripe_customer_id'),
                        user_data.get('search_count', 0),
                        user_data.get('search_cap', 3),
                        created_at,
                        last_login
                    ))
                    
                    migrated_count += 1
                    logger.info(f"Migrated user: {email}")
                    
                except Exception as e:
                    logger.error(f"Error migrating user {email}: {e}")
                    continue
            
            self.conn.commit()
            logger.info(f"Successfully migrated {migrated_count} users")
            
            return migrated_count > 0
            
        except Exception as e:
            logger.error(f"Migration failed: {e}")
            if self.conn:
                self.conn.rollback()
            return False
        finally:
            self.disconnect()
    
    def _parse_datetime(self, datetime_str):
        """Parse datetime string to datetime object"""
        if not datetime_str:
            return None
        try:
            if isinstance(datetime_str, str):
                return datetime.fromisoformat(datetime_str.replace('Z', '+00:00'))
            return datetime_str
        except (ValueError, TypeError):
            return None
    
    def run_auto_migration(self) -> bool:
        """
        Run the auto-migration process
        """
        try:
            logger.info("Starting auto-migration process...")
            
            if not self.should_migrate():
                logger.info("No migration needed")
                return True
            
            logger.info("Migration needed, starting user migration...")
            result = self.migrate_users_from_json()
            
            if result:
                logger.info("Auto-migration completed successfully")
            else:
                logger.error("Auto-migration failed")
            
            return result
            
        except Exception as e:
            logger.error(f"Auto-migration error: {e}")
            return False

def run_auto_migration():
    """
    Entry point for auto-migration
    """
    try:
        migration = AutoMigration()
        return migration.run_auto_migration()
    except Exception as e:
        logger.error(f"Failed to run auto-migration: {e}")
        return False

if __name__ == "__main__":
    success = run_auto_migration()
    exit(0 if success else 1) 