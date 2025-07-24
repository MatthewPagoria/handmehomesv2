#!/usr/bin/env python3
"""
Install Playwright browsers for production deployment
"""
import subprocess
import sys
import os

def install_playwright_browsers():
    """Install Playwright browsers with proper error handling"""
    try:
        print("🔍 Installing Playwright browsers...")
        
        # Install browsers
        result = subprocess.run([
            sys.executable, "-m", "playwright", "install", "chromium"
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✅ Playwright browsers installed successfully")
            print(result.stdout)
        else:
            print("❌ Failed to install Playwright browsers")
            print(result.stderr)
            
        # Also install system dependencies
        print("🔍 Installing system dependencies...")
        deps_result = subprocess.run([
            sys.executable, "-m", "playwright", "install-deps", "chromium"
        ], capture_output=True, text=True)
        
        if deps_result.returncode == 0:
            print("✅ Playwright system dependencies installed")
        else:
            print("⚠️  System dependencies installation failed (this might be okay)")
            print(deps_result.stderr)
            
    except Exception as e:
        print(f"❌ Error installing Playwright: {e}")
        return False
    
    return True

if __name__ == "__main__":
    install_playwright_browsers() 