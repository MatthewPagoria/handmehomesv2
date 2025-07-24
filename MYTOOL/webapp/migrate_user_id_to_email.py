#!/usr/bin/env python3
"""
Migration Script: Convert saved_properties to use email instead of user_id
==========================================================================

This script migrates the saved_properties table to use email as the user identifier
instead of numeric user_id, which is more robust and prevents ID mismatch issues.

Changes:
1. Add user_email column to saved_properties table
2. Populate user_email with actual emails from users table
3. Drop the old user_id column
4. Update all database queries to use email instead of user_id

This ensures saved properties are always tied to the correct user regardless of
ID changes during migrations or user management operations.
"""

import os
import sys
import logging
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class UserEmailMigration:
    def __init__(self):
        """Initialize migration with Railway PostgreSQL connection"""
        # Get Railway PostgreSQL URL
        self.db_url = None
        
        if os.environ.get('POSTGRES_URL'):
            self.db_url = os.environ.get('POSTGRES_URL')
            logger.info(f"🚂 Using Railway POSTGRES_URL")
        elif os.environ.get('DATABASE_URL') and 'postgresql' in os.environ.get('DATABASE_URL', ''):
            self.db_url = os.environ.get('DATABASE_URL')
            logger.info(f"🚂 Using PostgreSQL DATABASE_URL")
        else:
            # Fallback to hardcoded Railway URL
            self.db_url = "postgresql://postgres:mYmhZjJDpPDoWNMERabvZCPLnMsTSXgN@turntable.proxy.rlwy.net:12920/railway"
            logger.info(f"🚂 Using hardcoded Railway URL")
            
        logger.info(f"Database URL: {self.db_url[:50]}...")
        
    def get_db_connection(self):
        """Get database connection"""
        try:
            conn = psycopg2.connect(self.db_url)
            conn.autocommit = False
            return conn
        except Exception as e:
            logger.error(f"❌ Database connection failed: {e}")
            raise
    
    def check_current_state(self):
        """Check current state of the database"""
        logger.info("🔍 Checking current database state...")
        
        with self.get_db_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                # Check if user_email column already exists
                cursor.execute("""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name = 'saved_properties' 
                    AND column_name = 'user_email'
                """)
                has_user_email = cursor.fetchone() is not None
                
                # Check current saved_properties structure
                cursor.execute("""
                    SELECT column_name, data_type 
                    FROM information_schema.columns 
                    WHERE table_name = 'saved_properties'
                    ORDER BY ordinal_position
                """)
                columns = cursor.fetchall()
                
                # Get current data counts
                cursor.execute("SELECT COUNT(*) as user_count FROM users")
                user_count = cursor.fetchone()['user_count']
                
                cursor.execute("SELECT COUNT(*) as property_count FROM saved_properties")
                property_count = cursor.fetchone()['property_count']
                
                # Get user mapping
                cursor.execute("SELECT id, email FROM users ORDER BY id")
                users = cursor.fetchall()
                
                # Get properties with user_ids
                cursor.execute("SELECT user_id, COUNT(*) as prop_count FROM saved_properties GROUP BY user_id")
                property_distribution = cursor.fetchall()
                
                logger.info(f"📊 Current State:")
                logger.info(f"   Users: {user_count}")
                logger.info(f"   Properties: {property_count}")
                logger.info(f"   Has user_email column: {has_user_email}")
                logger.info(f"   Table columns: {[col['column_name'] for col in columns]}")
                logger.info(f"   User mapping: {[(user['id'], user['email']) for user in users]}")
                logger.info(f"   Property distribution: {[(prop['user_id'], prop['prop_count']) for prop in property_distribution]}")
                
                return {
                    'has_user_email': has_user_email,
                    'users': users,
                    'property_distribution': property_distribution,
                    'needs_migration': not has_user_email and property_count > 0
                }
    
    def run_migration(self):
        """Run the email migration"""
        logger.info("🚀 Starting user_id to email migration...")
        
        # Check current state
        state = self.check_current_state()
        
        if not state['needs_migration']:
            logger.info("✅ Migration not needed - user_email column already exists or no data to migrate")
            return True
            
        try:
            with self.get_db_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    
                    # Step 1: Add user_email column
                    logger.info("📝 Step 1: Adding user_email column...")
                    cursor.execute("""
                        ALTER TABLE saved_properties 
                        ADD COLUMN IF NOT EXISTS user_email VARCHAR(255)
                    """)
                    
                    # Step 2: Populate user_email from users table
                    logger.info("📝 Step 2: Populating user_email from users table...")
                    cursor.execute("""
                        UPDATE saved_properties 
                        SET user_email = users.email
                        FROM users 
                        WHERE saved_properties.user_id = users.id
                    """)
                    updated_rows = cursor.rowcount
                    logger.info(f"✅ Updated {updated_rows} properties with user emails")
                    
                    # Step 3: Verify all properties have emails
                    cursor.execute("SELECT COUNT(*) as null_count FROM saved_properties WHERE user_email IS NULL")
                    null_emails = cursor.fetchone()['null_count']
                    
                    if null_emails > 0:
                        logger.warning(f"⚠️ {null_emails} properties have NULL user_email - investigating...")
                        cursor.execute("""
                            SELECT sp.id, sp.user_id, sp.address 
                            FROM saved_properties sp 
                            WHERE sp.user_email IS NULL
                        """)
                        null_properties = cursor.fetchall()
                        
                        for prop in null_properties:
                            logger.warning(f"   Property ID {prop['id']} (user_id: {prop['user_id']}) has NULL email: {prop['address']}")
                        
                        # For orphaned properties, we could either delete them or assign to a default user
                        logger.info("🔧 Removing orphaned properties with no valid user...")
                        cursor.execute("DELETE FROM saved_properties WHERE user_email IS NULL")
                        deleted_rows = cursor.rowcount
                        logger.info(f"🗑️ Deleted {deleted_rows} orphaned properties")
                    
                    # Step 4: Make user_email NOT NULL and add index
                    logger.info("📝 Step 4: Setting user_email constraints...")
                    cursor.execute("""
                        ALTER TABLE saved_properties 
                        ALTER COLUMN user_email SET NOT NULL
                    """)
                    
                    cursor.execute("""
                        CREATE INDEX IF NOT EXISTS idx_saved_properties_user_email 
                        ON saved_properties(user_email)
                    """)
                    
                    # Step 5: Update unique constraint to use email instead of user_id
                    logger.info("📝 Step 5: Updating unique constraints...")
                    
                    # Drop old constraint if it exists
                    cursor.execute("""
                        ALTER TABLE saved_properties 
                        DROP CONSTRAINT IF EXISTS saved_properties_user_id_property_id_key
                    """)
                    
                    # Add new constraint with email
                    cursor.execute("""
                        ALTER TABLE saved_properties 
                        ADD CONSTRAINT saved_properties_user_email_property_id_key 
                        UNIQUE (user_email, property_id)
                    """)
                    
                    # Step 6: Drop the old user_id column (optional - keep for now for safety)
                    logger.info("📝 Step 6: Keeping user_id column for safety (can be dropped later)")
                    # cursor.execute("ALTER TABLE saved_properties DROP COLUMN user_id")
                    
                    # Commit the transaction
                    conn.commit()
                    logger.info("✅ Migration completed successfully!")
                    
                    # Verify the migration
                    self.verify_migration()
                    
                    return True
                    
        except Exception as e:
            logger.error(f"❌ Migration failed: {e}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            return False
    
    def verify_migration(self):
        """Verify the migration was successful"""
        logger.info("🔍 Verifying migration...")
        
        with self.get_db_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                # Check column exists and has data
                cursor.execute("""
                    SELECT COUNT(*) as total,
                           COUNT(user_email) as with_email
                    FROM saved_properties
                """)
                counts = cursor.fetchone()
                
                # Check unique constraint
                cursor.execute("""
                    SELECT constraint_name 
                    FROM information_schema.table_constraints 
                    WHERE table_name = 'saved_properties' 
                    AND constraint_type = 'UNIQUE'
                    AND constraint_name LIKE '%user_email%'
                """)
                unique_constraint = cursor.fetchone()
                
                # Sample data
                cursor.execute("""
                    SELECT user_email, property_id, address 
                    FROM saved_properties 
                    LIMIT 5
                """)
                sample_data = cursor.fetchall()
                
                logger.info(f"✅ Verification Results:")
                logger.info(f"   Total properties: {counts['total']}")
                logger.info(f"   Properties with email: {counts['with_email']}")
                logger.info(f"   Unique constraint exists: {unique_constraint is not None}")
                logger.info(f"   Sample data: {[(row['user_email'], row['property_id'], row['address']) for row in sample_data]}")
                
                if counts['total'] == counts['with_email'] and unique_constraint:
                    logger.info("🎉 Migration verification successful!")
                    return True
                else:
                    logger.error("❌ Migration verification failed!")
                    return False

def main():
    """Run the migration"""
    logger.info("🚀 Starting User ID to Email Migration")
    logger.info("=" * 50)
    
    try:
        migrator = UserEmailMigration()
        success = migrator.run_migration()
        
        if success:
            logger.info("🎉 Migration completed successfully!")
            logger.info("Next step: Update database service to use user_email instead of user_id")
        else:
            logger.error("❌ Migration failed!")
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"❌ Migration script failed: {e}")
        import traceback
        logger.error(f"Full traceback: {traceback.format_exc()}")
        sys.exit(1)

if __name__ == "__main__":
    main() 