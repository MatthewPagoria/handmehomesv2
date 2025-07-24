#!/usr/bin/env python3
"""
Railway Startup Script for HandMeHomes
======================================

This script handles database migration and app startup for Railway deployment.
"""

import os
import sys
import logging
import subprocess
import time

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_database_connection():
    """Test database connection"""
    try:
        import psycopg2
        db_url = "postgresql://postgres:mYmhZjJDpPDoWNMERabvZCPLnMsTSXgN@turntable.proxy.rlwy.net:12920/railway"
        
        conn = psycopg2.connect(db_url)
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()
        conn.close()
        
        logger.info("✅ Database connection successful")
        return True
    except Exception as e:
        logger.error(f"❌ Database connection failed: {e}")
        return False

def run_migration():
    """Run database migration"""
    try:
        logger.info("🔄 Running database migration...")
        
        # Run migration script
        result = subprocess.run([sys.executable, 'run_migration.py'], 
                              capture_output=True, text=True, timeout=300)
        
        if result.returncode == 0:
            logger.info("✅ Migration completed successfully")
            return True
        else:
            logger.error(f"❌ Migration failed: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        logger.error("❌ Migration timed out after 5 minutes")
        return False
    except Exception as e:
        logger.error(f"❌ Migration error: {e}")
        return False

def start_app():
    """Start the Flask application"""
    try:
        logger.info("🚀 Starting HandMeHomes application...")
        
        # Import and run app
        from app import app
        
        port = int(os.environ.get('PORT', 5000))
        
        logger.info(f"🌐 Starting server on port {port}")
        app.run(host='0.0.0.0', port=port, debug=False)
        
    except Exception as e:
        logger.error(f"❌ Failed to start app: {e}")
        sys.exit(1)

def main():
    """Main startup function"""
    logger.info("🏠 HandMeHomes Railway Startup")
    logger.info("=" * 50)
    
    # Check if this is development or production
    is_development = os.environ.get('FLASK_ENV') == 'development'
    
    if not is_development:
        # Wait for database to be ready
        logger.info("⏳ Waiting for database to be ready...")
        for i in range(30):  # Wait up to 30 seconds
            if test_database_connection():
                break
            time.sleep(1)
        else:
            logger.error("❌ Database never became ready")
            sys.exit(1)
        
        # Run migration
        if not run_migration():
            logger.error("❌ Migration failed - cannot start app")
            sys.exit(1)
    
    # Start the application
    start_app()

if __name__ == '__main__':
    main() 