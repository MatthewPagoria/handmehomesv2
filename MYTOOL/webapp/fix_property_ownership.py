#!/usr/bin/env python3
"""
Fix Property Ownership
======================

Transfer the saved property from matthewpagoria1@gmail.com to matt_pagoria1@baylor.edu
so the current user can access their saved property.
"""

import os
import logging
import psycopg2
from psycopg2.extras import RealDictCursor

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def get_db_connection():
    """Get Railway PostgreSQL connection"""
    db_url = None
    
    if os.environ.get('POSTGRES_URL'):
        db_url = os.environ.get('POSTGRES_URL')
    elif os.environ.get('DATABASE_URL') and 'postgresql' in os.environ.get('DATABASE_URL', ''):
        db_url = os.environ.get('DATABASE_URL')
    else:
        # Fallback to hardcoded Railway URL
        db_url = "postgresql://postgres:mYmhZjJDpPDoWNMERabvZCPLnMsTSXgN@turntable.proxy.rlwy.net:12920/railway"
        
    return psycopg2.connect(db_url)

def main():
    """Transfer property ownership"""
    logger.info("🔧 Fixing property ownership...")
    
    old_email = "matthewpagoria1@gmail.com"
    new_email = "matt_pagoria1@baylor.edu"
    
    try:
        with get_db_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                # Check current state
                cursor.execute("SELECT user_email, property_id, address FROM saved_properties")
                properties = cursor.fetchall()
                
                logger.info(f"📊 Current properties:")
                for prop in properties:
                    logger.info(f"   {prop['user_email']}: {prop['address']} (ID: {prop['property_id']})")
                
                # Verify target user exists
                cursor.execute("SELECT email FROM users WHERE email = %s", (new_email,))
                if not cursor.fetchone():
                    logger.error(f"❌ Target user {new_email} not found!")
                    return False
                
                # Transfer properties
                cursor.execute("""
                    UPDATE saved_properties 
                    SET user_email = %s 
                    WHERE user_email = %s
                """, (new_email, old_email))
                
                updated_count = cursor.rowcount
                logger.info(f"✅ Transferred {updated_count} properties from {old_email} to {new_email}")
                
                # Verify the change
                cursor.execute("SELECT user_email, property_id, address FROM saved_properties")
                properties = cursor.fetchall()
                
                logger.info(f"📊 Updated properties:")
                for prop in properties:
                    logger.info(f"   {prop['user_email']}: {prop['address']} (ID: {prop['property_id']})")
                
                conn.commit()
                logger.info("🎉 Property ownership fixed successfully!")
                return True
                
    except Exception as e:
        logger.error(f"❌ Error fixing property ownership: {e}")
        return False

if __name__ == "__main__":
    main() 