# Auth0 Database Migration Script
# ===============================

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import your database configuration
from auth0_config import AUTH0_DOMAIN

def migrate_auth0_fields():
    """Add Auth0 fields to the users table"""
    
    # Force Railway PostgreSQL URL (same as in app.py)
    RAILWAY_POSTGRES_URL = "postgresql://postgres:mYmhZjJDpPDoWNMERabvZCPLnMsTSXgN@turntable.proxy.rlwy.net:12920/railway"
    
    # Use Railway PostgreSQL URL
    database_url = os.getenv('DATABASE_URL', RAILWAY_POSTGRES_URL)
    
    # Override any local SQLite configurations
    if 'sqlite' in database_url.lower():
        print("🔄 Overriding SQLite with Railway PostgreSQL...")
        database_url = RAILWAY_POSTGRES_URL
    
    print(f"🔗 Connecting to database: {database_url[:50]}...")
    
    try:
        # Create database engine
        engine = create_engine(database_url)
        
        with engine.connect() as conn:
            print("🔧 Starting Auth0 database migration...")
            
            # Check if columns already exist
            check_columns_query = """
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'users' 
            AND column_name IN ('auth0_user_id', 'auth0_metadata', 'last_auth0_sync')
            """
            
            result = conn.execute(text(check_columns_query))
            existing_columns = [row[0] for row in result]
            
            print(f"📋 Existing Auth0 columns: {existing_columns}")
            
            # Add auth0_user_id column if it doesn't exist
            if 'auth0_user_id' not in existing_columns:
                print("➕ Adding auth0_user_id column...")
                conn.execute(text("""
                    ALTER TABLE users 
                    ADD COLUMN auth0_user_id VARCHAR(255) UNIQUE
                """))
                conn.execute(text("CREATE INDEX idx_users_auth0_user_id ON users(auth0_user_id)"))
                print("✅ auth0_user_id column added")
            else:
                print("✅ auth0_user_id column already exists")
            
            # Add auth0_metadata column if it doesn't exist
            if 'auth0_metadata' not in existing_columns:
                print("➕ Adding auth0_metadata column...")
                conn.execute(text("""
                    ALTER TABLE users 
                    ADD COLUMN auth0_metadata TEXT
                """))
                print("✅ auth0_metadata column added")
            else:
                print("✅ auth0_metadata column already exists")
            
            # Add last_auth0_sync column if it doesn't exist
            if 'last_auth0_sync' not in existing_columns:
                print("➕ Adding last_auth0_sync column...")
                conn.execute(text("""
                    ALTER TABLE users 
                    ADD COLUMN last_auth0_sync TIMESTAMP
                """))
                print("✅ last_auth0_sync column added")
            else:
                print("✅ last_auth0_sync column already exists")
            
            # Make password_hash nullable for Auth0 users
            print("🔧 Making password_hash nullable for Auth0 users...")
            conn.execute(text("""
                ALTER TABLE users 
                ALTER COLUMN password_hash DROP NOT NULL
            """))
            print("✅ password_hash is now nullable")
            
            # Commit the changes
            conn.commit()
            
            print("🎉 Auth0 database migration completed successfully!")
            
            # Verify the migration
            verify_query = """
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns 
            WHERE table_name = 'users' 
            AND column_name IN ('auth0_user_id', 'auth0_metadata', 'last_auth0_sync', 'password_hash')
            ORDER BY column_name
            """
            
            result = conn.execute(text(verify_query))
            print("\n📊 Migration verification:")
            for row in result:
                print(f"   {row[0]}: {row[1]} (nullable: {row[2]})")
            
            # Count existing users
            count_query = "SELECT COUNT(*) FROM users"
            result = conn.execute(text(count_query))
            user_count = result.scalar()
            print(f"\n👥 Total users in database: {user_count}")
            
    except OperationalError as e:
        print(f"❌ Database connection error: {e}")
        print(f"🔧 Trying to connect to: {database_url[:50]}...")
        return False
    except Exception as e:
        print(f"❌ Migration error: {e}")
        return False
    
    return True

def create_auth0_sync_log_table():
    """Create auth0_sync_log table for tracking synchronization"""
    
    # Force Railway PostgreSQL URL
    RAILWAY_POSTGRES_URL = "postgresql://postgres:mYmhZjJDpPDoWNMERabvZCPLnMsTSXgN@turntable.proxy.rlwy.net:12920/railway"
    database_url = os.getenv('DATABASE_URL', RAILWAY_POSTGRES_URL)
    
    # Override any local SQLite configurations
    if 'sqlite' in database_url.lower():
        database_url = RAILWAY_POSTGRES_URL
    
    try:
        engine = create_engine(database_url)
        
        with engine.connect() as conn:
            print("\n🔧 Creating auth0_sync_log table...")
            
            # Check if table exists
            check_table_query = """
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'auth0_sync_log'
            )
            """
            
            result = conn.execute(text(check_table_query))
            table_exists = result.scalar()
            
            if not table_exists:
                # Create auth0_sync_log table
                create_table_query = """
                CREATE TABLE auth0_sync_log (
                    id SERIAL PRIMARY KEY,
                    auth0_user_id VARCHAR(255),
                    sync_type VARCHAR(50),
                    sync_data JSONB,
                    created_at TIMESTAMP DEFAULT NOW(),
                    status VARCHAR(20)
                )
                """
                
                conn.execute(text(create_table_query))
                conn.commit()
                print("✅ auth0_sync_log table created")
            else:
                print("✅ auth0_sync_log table already exists")
                
    except Exception as e:
        print(f"❌ Error creating auth0_sync_log table: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("🚀 HandMeHomes Auth0 Database Migration")
    print("=" * 50)
    
    # Run migrations
    success1 = migrate_auth0_fields()
    success2 = create_auth0_sync_log_table()
    
    if success1 and success2:
        print("\n🎉 All migrations completed successfully!")
        print("\n📋 Next steps:")
        print("1. Update your Auth0 application settings")
        print("2. Deploy to Railway to test the integration")
        print("3. Test the authentication flow")
    else:
        print("\n❌ Some migrations failed. Please check the errors above.")
        sys.exit(1) 