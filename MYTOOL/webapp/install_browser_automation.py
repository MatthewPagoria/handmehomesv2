"""
Browser Automation Installation Script for Windows

This script helps install and configure Selenium and Playwright for 
enhanced anti-detection scraping capabilities on Windows systems.
"""

import subprocess
import sys
import os
import platform
import logging
from pathlib import Path

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def run_command(command, description=""):
    """Run a shell command and return success status"""
    try:
        logger.info(f"Running: {description or command}")
        
        # Use shell=True on Windows for better compatibility
        use_shell = platform.system() == "Windows"
        
        result = subprocess.run(
            command.split() if not use_shell else command,
            shell=use_shell,
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
        )
        
        if result.returncode == 0:
            logger.info(f"✅ Success: {description or command}")
            if result.stdout:
                logger.info(f"Output: {result.stdout.strip()}")
            return True
        else:
            logger.error(f"❌ Failed: {description or command}")
            if result.stderr:
                logger.error(f"Error: {result.stderr.strip()}")
            if result.stdout:
                logger.info(f"Output: {result.stdout.strip()}")
            return False
            
    except subprocess.TimeoutExpired:
        logger.error(f"⏰ Timeout: {description or command}")
        return False
    except Exception as e:
        logger.error(f"💥 Exception running {description or command}: {e}")
        return False

def check_python_version():
    """Check if Python version is compatible"""
    version = sys.version_info
    logger.info(f"Python version: {version.major}.{version.minor}.{version.micro}")
    
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        logger.error("❌ Python 3.8+ is required for browser automation")
        return False
    
    logger.info("✅ Python version is compatible")
    return True

def install_selenium():
    """Install Selenium and WebDriver components"""
    logger.info("🔧 Installing Selenium...")
    
    # Install selenium
    if not run_command("pip install selenium==4.15.2", "Installing Selenium"):
        return False
    
    # Install webdriver-manager for automatic driver management
    if not run_command("pip install webdriver-manager", "Installing WebDriver Manager"):
        return False
    
    logger.info("✅ Selenium installation completed")
    return True

def install_playwright():
    """Install Playwright and browser binaries"""
    logger.info("🎭 Installing Playwright...")
    
    # Install playwright
    if not run_command("pip install playwright==1.40.0", "Installing Playwright"):
        return False
    
    # Install browser binaries (this might take a while)
    logger.info("📥 Installing browser binaries (this may take several minutes)...")
    if not run_command("playwright install chromium", "Installing Chromium browser"):
        logger.warning("⚠️ Chromium installation failed, but continuing...")
    
    # Install additional dependencies for Windows
    if platform.system() == "Windows":
        logger.info("🪟 Installing Windows-specific browser dependencies...")
        run_command("playwright install-deps", "Installing browser dependencies")
    
    logger.info("✅ Playwright installation completed")
    return True

def test_selenium():
    """Test Selenium installation"""
    logger.info("🧪 Testing Selenium installation...")
    
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from webdriver_manager.chrome import ChromeDriverManager
        from selenium.webdriver.chrome.service import Service
        
        # Set up Chrome options for headless mode
        options = Options()
        options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        
        # Use webdriver-manager to automatically handle driver installation
        service = Service(ChromeDriverManager().install())
        
        # Try to create a WebDriver instance
        driver = webdriver.Chrome(service=service, options=options)
        driver.get("https://www.google.com")
        title = driver.title
        driver.quit()
        
        logger.info(f"✅ Selenium test successful - Page title: {title}")
        return True
        
    except Exception as e:
        logger.error(f"❌ Selenium test failed: {e}")
        return False

def test_playwright():
    """Test Playwright installation"""
    logger.info("🧪 Testing Playwright installation...")
    
    try:
        from playwright.sync_api import sync_playwright
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto("https://www.google.com")
            title = page.title()
            browser.close()
            
        logger.info(f"✅ Playwright test successful - Page title: {title}")
        return True
        
    except Exception as e:
        logger.error(f"❌ Playwright test failed: {e}")
        return False

def create_status_report(selenium_status, playwright_status):
    """Create a status report file"""
    status_file = Path(__file__).parent / "browser_automation_status.txt"
    
    with open(status_file, 'w') as f:
        f.write("Browser Automation Installation Status Report\n")
        f.write("=" * 50 + "\n\n")
        f.write(f"Installation Date: {subprocess.run(['date'], capture_output=True, text=True, shell=True).stdout.strip()}\n")
        f.write(f"Platform: {platform.system()} {platform.release()}\n")
        f.write(f"Python Version: {sys.version}\n\n")
        
        f.write("Component Status:\n")
        f.write(f"Selenium: {'✅ WORKING' if selenium_status else '❌ FAILED'}\n")
        f.write(f"Playwright: {'✅ WORKING' if playwright_status else '❌ FAILED'}\n\n")
        
        if selenium_status or playwright_status:
            f.write("✅ Browser automation is ready for enhanced scraping!\n")
        else:
            f.write("❌ Browser automation setup failed. Check logs for details.\n")
    
    logger.info(f"📄 Status report saved to: {status_file}")

def main():
    """Main installation process"""
    logger.info("🚀 Starting Browser Automation Installation for Windows")
    logger.info("=" * 60)
    
    # Check prerequisites
    if not check_python_version():
        sys.exit(1)
    
    # Track installation status
    selenium_success = False
    playwright_success = False
    
    # Install components
    logger.info("\n📦 Installing Browser Automation Components...")
    
    # Install Selenium
    if install_selenium():
        selenium_success = test_selenium()
    
    # Install Playwright
    if install_playwright():
        playwright_success = test_playwright()
    
    # Generate report
    logger.info("\n📊 Installation Summary:")
    logger.info(f"Selenium: {'✅ Ready' if selenium_success else '❌ Failed'}")
    logger.info(f"Playwright: {'✅ Ready' if playwright_success else '❌ Failed'}")
    
    create_status_report(selenium_success, playwright_success)
    
    if selenium_success or playwright_success:
        logger.info("\n🎉 Browser automation is ready!")
        logger.info("Your HandMeHomes application can now use enhanced anti-detection scraping!")
        
        if not selenium_success:
            logger.warning("⚠️  Selenium failed but Playwright is working")
        if not playwright_success:
            logger.warning("⚠️  Playwright failed but Selenium is working")
            
        logger.info("\n🔧 To test the enhanced scraper, visit:")
        logger.info("http://localhost:5000/api/scraper/enhanced-status")
        logger.info("http://localhost:5000/api/scraper/test-windows")
    else:
        logger.error("\n💥 Browser automation setup failed!")
        logger.error("The application will fall back to standard scraping methods.")
        logger.error("Check the error messages above and try running again.")
        sys.exit(1)

if __name__ == "__main__":
    main() 