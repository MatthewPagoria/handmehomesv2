#!/usr/bin/env python3
"""
Database Table Creation Script for HandMeHomes
==============================================

This script creates all necessary tables in the PostgreSQL database.
Run this to initialize the database schema.
"""

import os
import sys
import psycopg2
from psycopg2.extras import RealDictCursor
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_database_tables():
    """Create all necessary database tables"""
    
    # Get database URL from environment
    db_url = os.environ.get('DATABASE_URL')
    if not db_url:
        logger.error("DATABASE_URL environment variable not found")
        return False
    
    try:
        # Connect to database
        logger.info("Connecting to PostgreSQL database...")
        conn = psycopg2.connect(db_url)
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        logger.info("Creating database tables...")
        
        # Create users table
        cursor.execute('''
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
        cursor.execute('''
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
        cursor.execute('''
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
        cursor.execute('''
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
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_subscription_tier ON users(subscription_tier)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_stripe_customer_id ON users(stripe_customer_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_subscriptions_user_id ON subscriptions(user_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_subscriptions_stripe_id ON subscriptions(stripe_subscription_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_saved_properties_user_id ON saved_properties(user_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_usage_records_user_id ON usage_records(user_id)')
        
        # Commit changes
        conn.commit()
        
        logger.info("✅ Database tables created successfully!")
        
        # Verify tables were created
        cursor.execute("""
            SELECT table_name FROM information_schema.tables 
            WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
        """)
        
        tables = cursor.fetchall()
        logger.info(f"✅ Created {len(tables)} tables: {[t['table_name'] for t in tables]}")
        
        cursor.close()
        conn.close()
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Error creating database tables: {e}")
        return False

if __name__ == '__main__':
    success = create_database_tables()
    if success:
        print("✅ Database tables created successfully!")
        print("Now run the auto-migration to populate with user data...")
    else:
        print("❌ Failed to create database tables")
        sys.exit(1) 