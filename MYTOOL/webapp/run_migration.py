#!/usr/bin/env python3
"""
Simple Migration Runner for Railway Deployment
==============================================

This script runs the PostgreSQL migration automatically.
"""

import os
import sys
import subprocess
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def run_migration():
    """Run the PostgreSQL migration"""
    try:
        logger.info("🚀 Starting HandMeHomes PostgreSQL migration...")
        
        # Import and run migration directly
        from migrate_to_postgres import PostgreSQLMigration
        from railway_config import get_railway_config
        
        # Get Railway configuration
        config = get_railway_config()
        db_url = config.DATABASE_URL
        
        logger.info(f"Using database URL: {db_url[:50]}...")  # Show first 50 chars for security
        
        # Run migration
        migration = PostgreSQLMigration(db_url)
        success = migration.run_migration()
        
        if success:
            logger.info("✅ Migration completed successfully!")
            migration.verify_migration()
            return True
        else:
            logger.error("❌ Migration failed!")
            return False
            
    except Exception as e:
        logger.error(f"💥 Migration error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

def main():
    """Main function"""
    logger.info("HandMeHomes Database Migration")
    logger.info("=" * 40)
    
    success = run_migration()
    
    if success:
        logger.info("🎉 Database is ready for production!")
        sys.exit(0)
    else:
        logger.error("💥 Migration failed - check logs above")
        sys.exit(1)

if __name__ == '__main__':
    main() 