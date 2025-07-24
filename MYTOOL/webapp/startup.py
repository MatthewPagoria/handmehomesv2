#!/usr/bin/env python3
"""
Production startup script for HandMeHomes platform
Handles Playwright installation and environment setup
"""
import subprocess
import sys
import os
import time

def setup_playwright():
    """Setup Playwright for production environment"""
    print("🔍 Setting up Playwright for production...")
    
    try:
        # First, verify Playwright is installed
        print("Verifying Playwright installation...")
        verify_result = subprocess.run([
            sys.executable, "-c", "import playwright; print('Playwright module available')"
        ], capture_output=True, text=True, timeout=30)
        
        if verify_result.returncode != 0:
            print("❌ Playwright module not found in environment")
            print(verify_result.stderr)
            return False
        
        print("✅ Playwright module verified")
        
        # Install browsers
        print("Installing Playwright browsers...")
        result = subprocess.run([
            sys.executable, "-m", "playwright", "install", "chromium"
        ], capture_output=True, text=True, timeout=300)
        
        if result.returncode == 0:
            print("✅ Playwright browsers installed successfully")
            print(result.stdout)
        else:
            print("❌ Failed to install Playwright browsers:")
            print(result.stderr)
            # Don't return False here, app should still start
            
        # Install system dependencies (might fail in some environments)
        print("Installing system dependencies...")
        deps_result = subprocess.run([
            sys.executable, "-m", "playwright", "install-deps", "chromium"
        ], capture_output=True, text=True, timeout=300)
        
        if deps_result.returncode == 0:
            print("✅ System dependencies installed")
            print(deps_result.stdout)
        else:
            print("⚠️  System dependencies installation failed (continuing anyway)")
            print(deps_result.stderr)
            
        # Test if sync_playwright can be imported now
        print("Testing Playwright import...")
        test_result = subprocess.run([
            sys.executable, "-c", "from playwright.sync_api import sync_playwright; print('Playwright import successful')"
        ], capture_output=True, text=True, timeout=30)
        
        if test_result.returncode == 0:
            print("✅ Playwright import test passed")
            return True
        else:
            print("⚠️  Playwright import test failed (app will use fallback)")
            print(test_result.stderr)
            return False
            
    except subprocess.TimeoutExpired:
        print("⚠️  Playwright installation timed out (continuing anyway)")
        return False
    except Exception as e:
        print(f"⚠️  Playwright setup error: {e} (continuing anyway)")
        return False

def run_migration():
    """Run database migration"""
    print("🔍 Running database migration...")
    
    try:
        result = subprocess.run([
            sys.executable, "run_migration.py"
        ], capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print("✅ Database migration completed successfully")
            print(result.stdout)
        else:
            print("❌ Database migration failed:")
            print(result.stderr)
            return False
            
    except subprocess.TimeoutExpired:
        print("❌ Database migration timed out")
        return False
    except Exception as e:
        print(f"❌ Migration error: {e}")
        return False
    
    return True

def start_app():
    """Start the application"""
    print("🚀 Starting HandMeHomes application...")
    
    # Set environment variables
    os.environ['PYTHONPATH'] = '/app'
    
    # NUCLEAR OPTION: Ignore Railway's broken PORT variable and use hardcoded port
    port = '8080'  # Railway's standard port - hardcoded to avoid PORT variable issues
    print(f"🔧 Using hardcoded port to bypass Railway PORT issues: {port}")
    print(f"📝 Railway PORT variable was: {os.environ.get('PORT', 'not set')}")
    
    # Start gunicorn
    cmd = [
        'gunicorn', 
        '--bind', f'0.0.0.0:{port}',
        '--workers', '2',
        '--threads', '2',
        '--timeout', '120',
        '--preload',
        'app:app'
    ]
    
    print(f"Starting with command: {' '.join(cmd)}")
    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Application failed to start: {e}")
        sys.exit(1)

if __name__ == "__main__":
    print("🔧 HandMeHomes Production Startup")
    print("=" * 50)
    
    # Setup Playwright (optional - continues even if it fails)
    playwright_ready = setup_playwright()
    if playwright_ready:
        print("✅ Playwright is ready for advanced scraping")
    else:
        print("⚠️  Playwright fallback mode - basic scraping available")
    
    # Run migration (required)
    if not run_migration():
        print("❌ Migration failed - exiting")
        sys.exit(1)
    
    # Start the application
    start_app() 