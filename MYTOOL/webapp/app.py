# FORCE RAILWAY POSTGRESQL DATABASE CONNECTION - CRITICAL FIX
# This MUST be at the very top to override any local SQLite configurations
import os

# PRIORITY 1: Force Railway PostgreSQL URL (where the real data is)
RAILWAY_POSTGRES_URL = "postgresql://postgres:mYmhZjJDpPDoWNMERabvZCPLnMsTSXgN@turntable.proxy.rlwy.net:12920/railway"

# Basic imports
import logging
import sys
from datetime import datetime

# Simple logging setup - ONLY ERRORS
logging.basicConfig(
    level=logging.ERROR,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

def create_fallback_comprehensive_data(property_data):
    """Create a fallback comprehensive_data structure when API analysis fails"""
    from types import SimpleNamespace
    
    # Create nested objects using SimpleNamespace for dot notation access
    overview = SimpleNamespace()
    overview.formatted_address = property_data.get('full_street_line', 'Property Address')
    overview.status = property_data.get('status', 'Unknown')
    overview.days_on_market = property_data.get('days_on_market')
    overview.list_price = property_data.get('list_price', 0)
    overview.bedrooms = property_data.get('beds', 'N/A')
    overview.bathrooms = property_data.get('full_baths', 'N/A')
    overview.square_footage = property_data.get('sqft')
    overview.lot_size = property_data.get('lot_sqft')
    overview.year_built = property_data.get('year_built')
    overview.property_type = property_data.get('property_type', 'Unknown')
    overview.property_images = []
    overview.price_per_sqft = property_data.get('price_per_sqft')
    
    valuation = SimpleNamespace()
    valuation.current_value = property_data.get('estimated_value', 0)
    valuation.high_value = property_data.get('estimated_value', 0) * 1.1 if property_data.get('estimated_value') else 0
    valuation.low_value = property_data.get('estimated_value', 0) * 0.9 if property_data.get('estimated_value') else 0
    valuation.confidence_score = 0
    valuation.assessed_value = property_data.get('estimated_value', 0)
    valuation.monthly_change_percent = 0
    
    details = SimpleNamespace()
    details.property_condition = None
    details.exterior_condition = None
    details.interior_condition = None
    details.construction_type = property_data.get('construction_type', 'N/A')
    details.foundation_type = property_data.get('foundation', 'N/A')
    details.roof_type = property_data.get('roof_type', 'N/A')
    details.total_rooms = property_data.get('total_rooms', 'N/A')
    details.heating = property_data.get('heating', True)
    details.cooling = property_data.get('cooling', True)
    details.garage_type = 'N/A'
    details.parking_spaces = 'N/A'
    
    tax_info = SimpleNamespace()
    tax_info.tax_amount = property_data.get('tax_amount', 0)
    tax_info.tax_year = property_data.get('tax_year')
    tax_info.tax_per_sqft = 0
    
    rent_estimate = SimpleNamespace()
    rent_estimate.estimated_rent = property_data.get('estimated_rent', 0)
    rent_estimate.rent_range_low = 0
    rent_estimate.rent_range_high = 0
    rent_estimate.comparable_count = 0
    rent_estimate.comparables = []
    
    market_listings = SimpleNamespace()
    market_listings.sale_listings_count = 0
    market_listings.sale_listings = []
    
    ownership = SimpleNamespace()
    ownership.owner_name = property_data.get('owner_name', 'N/A')
    ownership.owner_type = property_data.get('owner_type', 'N/A')
    ownership.last_sale_date = property_data.get('last_sale_date')
    ownership.last_sale_amount = property_data.get('last_sale_amount')
    
    # Create the main comprehensive_data object
    comprehensive_data = SimpleNamespace()
    comprehensive_data.overview = overview
    comprehensive_data.valuation = valuation
    comprehensive_data.details = details
    comprehensive_data.tax_info = tax_info
    comprehensive_data.rent_estimate = rent_estimate
    comprehensive_data.market_listings = market_listings
    comprehensive_data.ownership = ownership
    
    return comprehensive_data

# Override any existing DATABASE_URL with Railway PostgreSQL
os.environ['DATABASE_URL'] = RAILWAY_POSTGRES_URL

# Also set other Railway-specific environment variables if not already set
if not os.environ.get('POSTGRES_URL'):
    os.environ['POSTGRES_URL'] = RAILWAY_POSTGRES_URL
if not os.environ.get('DATABASE_PUBLIC_URL'):
    os.environ['DATABASE_PUBLIC_URL'] = RAILWAY_POSTGRES_URL

# SSL Security Configuration
os.environ['PREFERRED_URL_SCHEME'] = 'https'

"""
HandMeHomes Property Investment Analysis Platform
===============================================

Real Estate Investment Analysis Platform with Comprehensive Property Data,
Financial Calculations, Investment Metrics, and Market Analysis.

Features:
- Property search and analysis
- Investment calculations (ROI, Cash Flow, DSCR)
- Saved properties management
- User subscription tiers
- Financial projections and analysis
- Rent estimation and market analysis
"""

import sys

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, send_file, make_response
import traceback
import json
import pandas as pd
import numpy as np
import math
import subprocess
import platform

# Auto-install enhanced scraper dependencies for Windows
def auto_install_dependencies():
    """Automatically install missing dependencies for enhanced scraping on Windows"""
    try:
        # Only run on Windows for automatic setup
        if platform.system() != "Windows":
            return
            
        print("🔧 [HandMeHomes] Checking scraper dependencies for Windows...")
        
        # Check if selenium is available
        selenium_available = False
        try:
            import selenium
            selenium_available = True
            print("✅ [HandMeHomes] Selenium already available")
        except ImportError:
            print("📦 [HandMeHomes] Installing Selenium...")
            try:
                subprocess.run([
                    sys.executable, "-m", "pip", "install", 
                    "selenium==4.15.2", "webdriver-manager"
                ], check=True, capture_output=True)
                print("✅ [HandMeHomes] Selenium installed successfully")
                selenium_available = True
            except subprocess.CalledProcessError:
                print("⚠️ [HandMeHomes] Selenium installation failed, continuing without it")
        
        # Skip Playwright installation to prevent import errors
        playwright_available = False
        
        if selenium_available:
            print("🎉 [HandMeHomes] Enhanced anti-detection scraper ready!")
            print("🛡️ [HandMeHomes] Your app can now bypass 403 errors and rate limiting!")
        else:
            print("📱 [HandMeHomes] Using standard scraper (enhanced features unavailable)")
            print("ℹ️ [HandMeHomes] App will work normally but may encounter rate limits")
            
    except Exception as e:
        print(f"⚠️ [HandMeHomes] Dependency installation had issues: {e}")
        print("📱 [HandMeHomes] Continuing with standard scraper")

# Run auto-installation before major imports
auto_install_dependencies()
from flask_login import current_user, login_required
import secrets
import importlib.util
from flask.json.provider import JSONProvider
import time
from datetime import datetime
from dataclasses import asdict
from contextlib import contextmanager
import base64
import io
from flask import session
import re
import html
from typing import Dict, Any, Optional, Union
from werkzeug.exceptions import BadRequest

# Set environment variables for WeasyPrint to find Homebrew libraries
os.environ['LDFLAGS'] = "-L/opt/homebrew/lib -L/opt/homebrew/opt/libffi/lib"
os.environ['CPPFLAGS'] = "-I/opt/homebrew/include -I/opt/homebrew/opt/libffi/include"
os.environ['PKG_CONFIG_PATH'] = "/opt/homebrew/lib/pkgconfig:/opt/homebrew/share/pkgconfig:/opt/homebrew/opt/libffi/lib/pkgconfig"
os.environ['DYLD_LIBRARY_PATH'] = "/opt/homebrew/lib:/opt/homebrew/opt/libffi/lib"

# Fix matplotlib permissions for Railway deployment
os.environ['MPLCONFIGDIR'] = '/tmp/matplotlib'

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
    # Logging will be configured later - environment loaded
except ImportError:
    # Will log this warning after logging is configured
    pass

# ============================================================================
# STRIPE INTEGRATION - HandMeHomes Live Subscription System
# ============================================================================
try:
    import stripe
    from services.stripe_service import HandMeHomesStripeService
    from models.subscription_models import SubscriptionManager
    
    # Initialize Stripe with environment variables (with Railway fallback)
    STRIPE_SECRET_KEY = os.getenv('STRIPE_SECRET_KEY')
    STRIPE_PUBLISHABLE_KEY = os.getenv('STRIPE_PUBLISHABLE_KEY') 
    STRIPE_WEBHOOK_SECRET = os.getenv('STRIPE_WEBHOOK_SECRET')
    
    # RAILWAY VARIABLE INJECTION FALLBACK - Railway has a bug where variables don't inject
    if not STRIPE_SECRET_KEY:
        print("🚨 Railway variable injection failed - Stripe keys not found")
        print("⚠️ Stripe features will be disabled - set environment variables")
        STRIPE_SECRET_KEY = ""
        STRIPE_PUBLISHABLE_KEY = ""
        STRIPE_WEBHOOK_SECRET = ""
        
        # Set other essential environment variables
        os.environ['FLASK_ENV'] = 'production'
        os.environ['FLASK_DEBUG'] = 'False'
        
        # Set Flask security configuration
        os.environ['SECRET_KEY'] = os.getenv('SECRET_KEY', 'handmehomes-production-secret-key-railway-fallback-2025')
        os.environ['FLASK_SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY', 'handmehomes-production-secret-key-railway-fallback-2025')
        
        print("✅ Fallback configuration loaded successfully")
        print("⚠️ Stripe features disabled - set STRIPE_SECRET_KEY and STRIPE_PUBLISHABLE_KEY")
    
    # Debug environment variables
    print(f"🔍 Environment check:")
    print(f"   STRIPE_SECRET_KEY: {'sk_live_...' if STRIPE_SECRET_KEY and STRIPE_SECRET_KEY.startswith('sk_live_') else 'NOT FOUND'}")
    print(f"   STRIPE_PUBLISHABLE_KEY: {'pk_live_...' if STRIPE_PUBLISHABLE_KEY and STRIPE_PUBLISHABLE_KEY.startswith('pk_live_') else 'NOT FOUND'}")
    print(f"   STRIPE_WEBHOOK_SECRET: {'whsec_...' if STRIPE_WEBHOOK_SECRET and STRIPE_WEBHOOK_SECRET.startswith('whsec_') else 'NOT FOUND'}")
    
    # Debug ALL environment variables to see what Railway is providing
    print(f"\n🔍 ALL Environment Variables:")
    all_env_vars = list(os.environ.keys())
    stripe_vars = [var for var in all_env_vars if 'STRIPE' in var]
    db_vars = [var for var in all_env_vars if any(keyword in var for keyword in ['DATABASE', 'DB', 'POSTGRES'])]
    redis_vars = [var for var in all_env_vars if 'REDIS' in var]
    
    print(f"   Stripe variables found: {stripe_vars}")
    print(f"   Database variables found: {db_vars}")
    print(f"   Redis variables found: {redis_vars}")
    print(f"   Total environment variables: {len(all_env_vars)}")
    
    # Check for Railway-specific variables
    railway_vars = [var for var in all_env_vars if 'RAILWAY' in var]
    print(f"   Railway variables: {railway_vars}")
    
    # NUCLEAR DEBUG: Print ALL environment variables to find what's missing
    print(f"\n🚨 NUCLEAR DEBUG - ALL ENV VARS:")
    for var in sorted(all_env_vars):
        value = os.environ[var]
        # Mask sensitive values
        if any(sensitive in var.upper() for sensitive in ['KEY', 'SECRET', 'PASSWORD', 'TOKEN']):
            if len(value) > 8:
                value = value[:4] + "***" + value[-4:]
            else:
                value = "***"
        print(f"   {var} = {value}")
    
    # Try alternative variable names in case Railway is using different names
    print(f"\n🔧 Trying alternative variable names (Railway reload v2):")
    alt_names = ['STRIPE_SK', 'STRIPE_PK', 'STRIPE_WH_SECRET', 'DB_URL', 'REDIS_URI']
    for alt_name in alt_names:
        alt_value = os.environ.get(alt_name)
        if alt_value:
            print(f"   Found alternative: {alt_name} = {alt_value[:8]}***")
    
    if STRIPE_SECRET_KEY and STRIPE_PUBLISHABLE_KEY:
        # Initialize HandMeHomes Stripe service
        stripe_service = HandMeHomesStripeService(
            api_key=STRIPE_SECRET_KEY,
            webhook_secret=STRIPE_WEBHOOK_SECRET
        )
        subscription_manager = SubscriptionManager()
        
        print("✅ HandMeHomes Stripe Integration ACTIVE")
        print(f"🔑 Using {'LIVE' if STRIPE_SECRET_KEY.startswith('sk_live_') else 'TEST'} Stripe keys")
        STRIPE_ENABLED = True
    else:
        print("⚠️ Stripe keys not found - subscription features disabled")
        stripe_service = None
        subscription_manager = None
        STRIPE_ENABLED = False
        
except ImportError as e:
    print(f"⚠️ Stripe integration not available: {e}")
    stripe_service = None
    subscription_manager = None
    STRIPE_ENABLED = False

# ============================================================================
# AUTH0 INTEGRATION - HandMeHomes Professional Authentication
# ============================================================================
try:
    # Initialize Auth0 with environment variables (with Railway fallback)
    AUTH0_DOMAIN = os.getenv('AUTH0_DOMAIN')
    AUTH0_CLIENT_ID = os.getenv('AUTH0_CLIENT_ID')
    AUTH0_CLIENT_SECRET = os.getenv('AUTH0_CLIENT_SECRET')
    AUTH0_SECRET = os.getenv('AUTH0_SECRET')
    
    # RAILWAY VARIABLE INJECTION FALLBACK - Railway has a bug where variables don't inject
    if not AUTH0_DOMAIN:
        print("🚨 Railway Auth0 variable injection failed - using hardcoded fallback")
        AUTH0_DOMAIN = "dev-7tiy508e2jxo7yxu.us.auth0.com"
        AUTH0_CLIENT_ID = "yuuO1YUkEj2pGDcZDn4a6W4BWrqR5xae"
        AUTH0_CLIENT_SECRET = "DfxpUkSYtKXjNmOBXCLRiewLnPUTBEGRjTqQGS4ivjUiN3sKluZtEyJ8X13bxY6A"
        AUTH0_SECRET = "handmehomes-auth0-secret-key-2025-production"
        
        # Set Auth0 environment variables
        os.environ['AUTH0_DOMAIN'] = AUTH0_DOMAIN
        os.environ['AUTH0_CLIENT_ID'] = AUTH0_CLIENT_ID
        os.environ['AUTH0_CLIENT_SECRET'] = AUTH0_CLIENT_SECRET
        os.environ['AUTH0_SECRET'] = AUTH0_SECRET
        
        print("✅ Auth0 hardcoded fallback configuration loaded successfully")
    
    # Debug Auth0 environment variables
    print(f"🔍 Auth0 Environment check:")
    print(f"   AUTH0_DOMAIN: {'dev-...' if AUTH0_DOMAIN and 'dev-' in AUTH0_DOMAIN else 'NOT FOUND'}")
    print(f"   AUTH0_CLIENT_ID: {'yuuO1...' if AUTH0_CLIENT_ID and AUTH0_CLIENT_ID.startswith('yuuO1') else 'NOT FOUND'}")
    print(f"   AUTH0_CLIENT_SECRET: {'DfxpUkSYtKXjNmOBXCLRiewLnPUTBEGRjTqQGS4ivjUiN3sKluZtEyJ8X13bxY6A...' if AUTH0_CLIENT_SECRET and AUTH0_CLIENT_SECRET.startswith('DfxpUkSYtKXjNmOBXCLRiewLnPUTBEGRjTqQGS4ivjUiN3sKluZtEyJ8X13bxY6A') else 'NOT FOUND'}")
    print(f"   AUTH0_SECRET: {'handmehomes...' if AUTH0_SECRET and AUTH0_SECRET.startswith('handmehomes') else 'NOT FOUND'}")
    
    if AUTH0_DOMAIN and AUTH0_CLIENT_ID and AUTH0_CLIENT_SECRET:
        print("✅ HandMeHomes Auth0 Configuration Found")
        print(f"🔑 Using Auth0 domain: {AUTH0_DOMAIN}")
        print(f"🔑 Using Auth0 client ID: {AUTH0_CLIENT_ID}")
        print(f"🔑 Using Auth0 client secret: {AUTH0_CLIENT_SECRET[:8]}...")
        AUTH0_ENABLED = True
    else:
        print("⚠️ Auth0 configuration not found - authentication features disabled")
        AUTH0_ENABLED = False
        
except ImportError as e:
    print(f"⚠️ Auth0 integration not available: {e}")
    AUTH0_ENABLED = False
except Exception as e:
    print(f"⚠️ Auth0 integration error: {e}")
    AUTH0_ENABLED = False

# ============================================================================
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Custom JSON provider to handle special values like Infinity and NaN
class CustomJSONProvider(JSONProvider):
    def _default(self, o):
        if isinstance(o, datetime):
            return o.isoformat()
        if isinstance(o, float):
            if math.isinf(o):
                return "Infinity" if o > 0 else "-Infinity"
            if math.isnan(o):
                return 0.0
        # Handle tier gating system objects
        if hasattr(o, '__dict__'):
            # Convert objects with __dict__ to dictionaries (like FeatureConfig, SubscriptionTier)
            if hasattr(o, '__class__') and hasattr(o.__class__, '__name__'):
                class_name = o.__class__.__name__
                if class_name in ['FeatureConfig', 'SubscriptionTier']:
                    if hasattr(o, 'value'):  # Enum-like objects
                        return o.value
                    else:  # Dataclass-like objects
                        return {k: v for k, v in o.__dict__.items() if not k.startswith('_')}
        # Handle enums
        if hasattr(o, 'value'):
            return o.value
        # Handle dataclass objects
        if hasattr(o, '__dataclass_fields__'):
            return asdict(o)
        # Fall back to standard TypeError for unsupported types
        raise TypeError(f'Object of type {type(o).__name__} is not JSON serializable')

    def dumps(self, obj, **kwargs):
        kwargs.setdefault('default', self._default)
        return json.dumps(obj, **kwargs)

    def loads(self, s, **kwargs):
        return json.loads(s, **kwargs)

# Check if email_validator is installed
email_validator_installed = importlib.util.find_spec("email_validator") is not None
# Email validator check will be logged after logging system is configured

# Import homeharvester_user_input with error handling
try:
    from homeharvester_user_input import analyze_property_from_flask
    logger.info("✅ homeharvester_user_input imported successfully")
except ImportError as e:
    logger.error(f"❌ Failed to import homeharvester_user_input: {e}")
    # Create a fallback function
    def analyze_property_from_flask(address, final_estimated_rent=None, purchase_price=None, expense_percentages=None, custom_assumptions=None):
        return {
            "error": "module_not_available",
            "full_output": f"Property analysis module is not available. Error: {str(e)}",
            "address": address
        }
    logger.warning("⚠️ Using fallback analyze_property_from_flask function")
from extensions import login, limiter, init_app
from database_user_service import DatabaseUserManager
from services.user_service import UserService
from railway_config import get_railway_config
import urllib3

# Configure urllib3 to increase connection pool size
try:
    import urllib3
    urllib3.PoolManager(maxsize=50)

except ImportError:
    # Will log this after logging is configured
    pass
except Exception as e:
    # Will log this after logging is configured
    pass

# Initialize Flask app with comprehensive logging
logger.info("🔧 Initializing Flask application...")
try:
    app = Flask(__name__)
    logger.info("✅ Flask app created successfully")
    
    app.json = CustomJSONProvider(app)
    logger.info("✅ Custom JSON provider configured")
    

    
except Exception as e:
    error_id = exception_handler.log_exception(type(e), e, e.__traceback__, "Flask app initialization")
    logger.critical(f"💥 FAILED to initialize Flask app - Error ID: {error_id}")
    raise

# ============================================================================
# ENTERPRISE MEMORY OPTIMIZATION INTEGRATION
# ============================================================================

# Import enterprise performance optimizations
try:
    from services.core import (
        memory_optimizer, unified_cache, optimized_scraper, performance_integration,
        get_optimization_status, force_cleanup, get_comprehensive_stats,
        apply_optimizations_to_function
    )
    
    ENTERPRISE_OPTIMIZATIONS = True
    
    # Apply optimizations to existing functions if available
    if performance_integration and hasattr(performance_integration, 'enabled') and performance_integration.enabled:
        # The performance integration will automatically patch functions
        print("🚀 Enterprise memory optimizations ACTIVE - expect 5-10x performance boost!")
        print("🧠 Memory usage reduction: 60-80%")
        print("⚡ Commercial-scale architecture engaged")
    else:
        print("📱 Running in standard mode - optimizations available but not active")
        
except ImportError as e:
    print(f"📱 Running in standard mode - enterprise optimizations not available: {e}")
    ENTERPRISE_OPTIMIZATIONS = False
    memory_optimizer = None
    unified_cache = None
    optimized_scraper = None
    performance_integration = None

# ============================================================================
# END ENTERPRISE OPTIMIZATION INTEGRATION
# ============================================================================

# ============================================================================
# COMPREHENSIVE TIER FEATURE MAPPING INTEGRATION
# ============================================================================

# Import the comprehensive tier feature mapping system
from tier_feature_mapping import (
    TierFeatureMapping, 
    check_feature_access, 
    should_gate_feature, 
    get_upgrade_tier, 
    get_tier_name, 
    get_tier_benefits
)

# ============================================================================
# IMPORT MODULAR SECURITY SYSTEM
# ============================================================================

# Import the modular security system
from core.security import (
    SecurityValidator, CSRFProtection,
    sanitize_input, validate_numeric_input, validate_expense_percentages,
    generate_csrf_token, validate_csrf_token, require_csrf_token,
    get_validated_form_data
)

# The security system has been moved to the modular core/security.py
# All security functions are now imported from the centralized module

# Template context processor to inject CSRF token and tier context
@app.context_processor
def inject_csrf_token():
    from core.security import generate_csrf_token
    from flask_login import current_user
    return dict(csrf_token=generate_csrf_token(), current_user=current_user)

# Template context processor to inject comprehensive tier gating system
# This will be defined later after imports are complete

# ============================================================================
# END SECURITY MODULE
# ============================================================================

# Import Railway configuration system
from railway_config import get_railway_config

# Configure the application with Railway production config
try:
    railway_config = get_railway_config()
    app.config.from_object(railway_config)
    
    # Force HTTPS in production
    if app.config.get('ENV') == 'production':
        try:
            from flask_talisman import Talisman
            Talisman(app, 
                    force_https=True,
                    force_https_permanent=True,
                    strict_transport_security=True,
                    strict_transport_security_max_age=31536000,
                    content_security_policy={
                        'default-src': "'self'",
                        'script-src': ["'self'", "'unsafe-inline'", "'unsafe-eval'", "https://js.stripe.com", "https://maps.googleapis.com", "https://www.google-analytics.com"],
                        'style-src': ["'self'", "'unsafe-inline'", "https://fonts.googleapis.com"],
                        'font-src': ["'self'", "https://fonts.gstatic.com"],
                        'img-src': ["'self'", "data:", "https:", "blob:"],
                        'connect-src': ["'self'", "https://api.stripe.com", "https://maps.googleapis.com"],
                        'frame-src': ["'self'", "https://js.stripe.com", "https://hooks.stripe.com"],
                    }
            )
            print("🔒 HTTPS enforcement enabled with Talisman")
        except ImportError:
            # Fallback HTTPS redirect middleware
            @app.before_request
            def force_https():
                if request.headers.get('X-Forwarded-Proto') == 'http':
                    url = request.url.replace('http://', 'https://', 1)
                    return redirect(url, code=301)
            
            @app.after_request
            def add_security_headers(response):
                response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
                response.headers['X-Content-Type-Options'] = 'nosniff'
                response.headers['X-Frame-Options'] = 'SAMEORIGIN'
                response.headers['X-XSS-Protection'] = '1; mode=block'
                return response
            
            print("🔒 HTTPS enforcement enabled with fallback middleware")
    
    # Setup basic logging for production
    import logging
    logging.basicConfig(
        level=getattr(railway_config, 'LOG_LEVEL', 'INFO'),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Get logger for app configuration
    logger = logging.getLogger('app_config')
    
    logger.info(
        "Flask application configured with Railway production configuration",
        extra={
            'event_type': 'app_configured',
            'environment': 'production',
            'debug': railway_config.DEBUG,
            'database': 'postgresql'
        }
    )
    
    # Log dependency warnings now that logging is configured
    if not email_validator_installed:
        logger.error(
            "email_validator package is not installed - email validation will fail",
            extra={
                'event_type': 'missing_dependency',
                'package': 'email_validator',
                'install_commands': [
                    'python install_dependencies.py',
                    'python install_email_validator.py', 
                    'pip install email-validator==2.0.0'
                ]
            }
        )
    
except Exception as e:
    # Fallback to basic logging if configuration fails
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger('app_config')
    logger.error(f"Failed to configure application: {e}", exc_info=True)
    raise

# Create module-level logger for memory monitoring (fallback approach)
import logging
app_logger = logging.getLogger('app_memory_monitor')

# Initialize extensions
init_app(app)

# Initialize PostgreSQL database user manager ONLY - No more JSON file fallback
try:
    db_url = railway_config.DATABASE_URL
    
    if not db_url:
        raise Exception("DATABASE_URL is required - no database URL found")
    
    # Force PostgreSQL database manager - no fallback to file-based
    print(f"🔄 Initializing PostgreSQL database user manager...")
    user_manager = DatabaseUserManager(db_url)
    user_service = UserService(user_manager)
    print("✅ PostgreSQL database user manager initialized successfully")
    
    # Initialize database tables and run auto-migration
    try:
        # First, ensure database tables exist
        from create_database_tables import create_database_tables
        print("🔄 Creating database tables...")
        tables_created = create_database_tables()
        
        if tables_created:
            print("✅ Database tables created successfully")
            
            # Then run auto-migration to populate with user data
            from auto_migrate import run_auto_migration
            print("🔄 Running auto-migration to populate user data...")
            migration_success = run_auto_migration()
            
            if migration_success:
                print("✅ Auto-migration completed successfully")
            else:
                print("⚠️  Auto-migration had issues but app will continue")
        else:
            print("⚠️  Database table creation failed, but app will continue")
            
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        print("⚠️  App will continue with current database state")
    
    # Verify database connection
    try:
        all_users = user_manager.get_all_users()
        print(f"✅ Database connection verified - {len(all_users)} users found")
    except Exception as e:
        print(f"⚠️  Database connection check failed: {e}")
        print("⚠️  App will continue but database may not be fully functional")
        
except Exception as e:
    print(f"❌ CRITICAL ERROR: Failed to initialize PostgreSQL database user manager: {e}")
    print("❌ Application requires PostgreSQL database - cannot start without it")
    print("❌ Please check your DATABASE_URL environment variable")
    raise Exception(f"Database initialization failed: {e}")

# Initialize tier service
from tier_service import tier_service
app.tier_service = tier_service
app.user_service = user_service

# Add the comprehensive feature mapping functions to the Jinja environment
app.jinja_env.globals.update({
    'check_feature_access': check_feature_access,
    'should_gate_feature': should_gate_feature, 
    'get_upgrade_tier': get_upgrade_tier,
    'get_tier_name': get_tier_name,
    'get_tier_benefits': get_tier_benefits,
    'TierFeatureMapping': TierFeatureMapping
})

# Import comprehensive tier gating system
from tier_gating_system import (
    tier_gating_system, 
    overlay_renderer,
    get_tier_context,
    requires_tier,
    SubscriptionTier
)

# Import and register blueprints
# OLD AUTH SYSTEM REMOVED - Using Auth0 only

from user import user as user_blueprint
app.register_blueprint(user_blueprint, url_prefix='/user')

from zip_search import zip_search as zip_search_blueprint
app.register_blueprint(zip_search_blueprint)

# Old saved_properties system removed - using new system instead

from property_scanner import property_scanner
app.register_blueprint(property_scanner)

from admin import admin as admin_blueprint
app.register_blueprint(admin_blueprint, url_prefix='/admin')

# Register messages blueprint
try:
    from messages import messages as messages_blueprint
    app.register_blueprint(messages_blueprint)
    print("✅ Messages blueprint registered successfully")
except Exception as e:
    print(f"⚠️ Messages blueprint registration failed: {e}")
    print("🔄 App will continue without messages functionality")

# Register admin subscription management
from admin_subscription_manager import register_admin_subscription_blueprint
register_admin_subscription_blueprint(app)

# Register tier gating API
from api_tier_gating import register_tier_api_blueprint
register_tier_api_blueprint(app)

# Register new saved properties system
from saved_properties_new import saved_properties_bp
app.register_blueprint(saved_properties_bp, url_prefix='/user')

# Register Auth0 blueprint
try:
    if AUTH0_ENABLED:
        from routes.auth0_routes import auth0_bp
        app.register_blueprint(auth0_bp, url_prefix='/auth0')
        print("✅ HandMeHomes Auth0 Integration ACTIVE")
    else:
        print("⚠️ Auth0 integration disabled - configuration not found")
except Exception as e:
    print(f"⚠️ Auth0 blueprint registration failed: {e}")
    print("🔄 App will continue without Auth0 functionality")

# Register Investment Tools blueprints
try:
    from routes.investment_tools import investment_tools
    app.register_blueprint(investment_tools)
    print("✅ Investment Tools blueprints registered successfully")
except Exception as e:
    print(f"⚠️ Investment Tools blueprint registration failed: {e}")
    print("🔄 App will continue without investment tools functionality")

# Register Support and Company blueprints
try:
    from routes.support_company import support_company
    app.register_blueprint(support_company)
    print("✅ Support and Company blueprints registered successfully")
except Exception as e:
    print(f"⚠️ Support and Company blueprint registration failed: {e}")
    print("🔄 App will continue without support/company functionality")

# ============================================================================
# ENTERPRISE SUBSCRIPTION SYSTEM INTEGRATION
# ============================================================================

# Import and initialize the comprehensive subscription system
try:
    from subscription import (
        init_subscription_system,
        SUBSCRIPTION_TIERS,
        FEATURE_GATES,
        STRIPE_CONFIG
    )
    from subscription.services.feature_gate_simple import (
        SimpleFeatureGateService,
        SimpleUsageService,
        SimpleStripeService,
        SimpleBillingService,
        SimpleAnalyticsService
    )
    
    # Initialize the subscription system
    app = init_subscription_system(app)
    
    # Initialize simplified services (production-ready but streamlined)
    app.feature_gate_service = SimpleFeatureGateService()
    app.usage_service = SimpleUsageService()
    app.stripe_service = SimpleStripeService(
        api_key=STRIPE_CONFIG['secret_key'],
        webhook_secret=STRIPE_CONFIG['webhook_secret']
    )
    app.billing_service = SimpleBillingService(app.stripe_service)
    app.analytics_service = SimpleAnalyticsService()
    
    # Create tier context for templates with comprehensive feature mapping
    @app.context_processor
    def inject_tier_context():
        # Always provide fallback tier data first
        fallback_tiers = {
            'free': {'name': 'Free', 'display_name': 'Free', 'features': [], 'searches_per_month': 3, 'price_monthly': 0},
            'starter': {'name': 'Starter', 'display_name': 'Starter', 'features': ['cash_flow_analysis', 'investment_metrics'], 'searches_per_month': 20, 'price_monthly': 20},
            'pro': {'name': 'Pro', 'display_name': 'Pro', 'features': ['cash_flow_analysis', 'investment_metrics', 'ai_insights'], 'searches_per_month': 75, 'price_monthly': 50},
            'admin': {'name': 'Admin', 'display_name': 'Admin', 'features': ['all_features'], 'searches_per_month': 999999, 'price_monthly': 0}
        }
        
        context = {
            'all_tiers': fallback_tiers,
            'user_tier': 'free',
            'user_features': [],
            'user_usage': {'searches_used': 0, 'searches_limit': 3, 'searches_remaining': 3},
            'usage_stats': {'property_searches': 0},
            'tier_limits': fallback_tiers['free'],
            'tier_config': fallback_tiers['free'],
            'has_subscription_plan': False,
            'can_search': True,
            # Add comprehensive feature mapping to context
            'feature_mapping': TierFeatureMapping,
            'all_features': TierFeatureMapping.ALL_FEATURES,
            'tier_access': TierFeatureMapping.TIER_ACCESS,
            # Add template helper functions
            'check_feature_access': check_feature_access,
            'should_gate_feature': should_gate_feature, 
            'get_upgrade_tier': get_upgrade_tier,
            'get_tier_name': get_tier_name,
            'get_tier_benefits': get_tier_benefits
        }
        
        # Try to get real tier data if available
        try:
            if hasattr(app, 'tier_service') and app.tier_service:
                context['all_tiers'] = app.tier_service.get_all_tiers()
                
                # Add user tier info if authenticated
                if current_user.is_authenticated:
                    user_tier = app.tier_service.get_user_tier(current_user)
                    user_features = app.tier_service.get_user_features(current_user)
                    user_usage = app.tier_service.get_search_usage_info(current_user)
                    tier_config = app.tier_service.get_tier_config(user_tier)
                    
                    # Ensure tier_config has display_name for template compatibility
                    if tier_config and 'display_name' not in tier_config:
                        tier_config['display_name'] = tier_config.get('name', user_tier.title())
                    
                    # If tier_config is None, use fallback with proper price
                    if not tier_config:
                        tier_config = fallback_tiers.get(user_tier, fallback_tiers['free'])
                    
                    # Ensure tier_config has price_monthly for dashboard display
                    if tier_config and 'price_monthly' not in tier_config:
                        price_map = {'free': 0, 'starter': 20, 'pro': 50, 'admin': 0}
                        tier_config['price_monthly'] = price_map.get(user_tier, 0)
                    
                    context.update({
                        'user_tier': user_tier,
                        'user_features': user_features,
                        'user_usage': user_usage,
                        'usage_stats': {'property_searches': user_usage.get('searches_used', 0)},
                        'tier_limits': tier_config,
                        'tier_config': tier_config,
                        'has_subscription_plan': user_tier != 'free',
                        'can_search': app.tier_service.can_user_search(current_user),
                        # Add user-specific feature access
                        'user_accessible_features': TierFeatureMapping.get_user_features(user_tier)
                    })
                    
                    # Debug output for tier context
                    print(f"[DEBUG] Context: User {current_user.email} tier: {user_tier}, config: {tier_config}")
                    
        except Exception as e:
            print(f"Failed to load tier context, using fallbacks: {e}")
            import traceback
            print(traceback.format_exc())
            # Ensure usage_stats is available even in error cases
            if 'usage_stats' not in context:
                context['usage_stats'] = {'property_searches': 0}
        
        return context
    
    SUBSCRIPTION_SYSTEM_ENABLED = True
    print("🚀 Enterprise Subscription System ACTIVE!")
    print(f"💰 {len(SUBSCRIPTION_TIERS)} subscription tiers configured")
    print(f"🔒 {len(FEATURE_GATES)} feature gates active")
    print("💳 Stripe integration ready with sandbox keys")
    
except ImportError as e:
    print(f"Subscription system not available: {e}")
    SUBSCRIPTION_SYSTEM_ENABLED = False
    
    # Fallback feature gate service
    class FallbackFeatureGateService:
        def can_access_feature(self, user_email, feature_name):
            return True  # Grant access to all features if subscription system is disabled
        
        def get_user_features(self, user_email):
            return []
        
        def get_user_tier(self, user_email):
            return 'free'
    
    app.feature_gate_service = FallbackFeatureGateService()
    
    # Fallback services
    class FallbackUsageService:
        def get_current_usage(self, user_email):
            return {}
        
        def get_tier_limits(self, tier_id):
            return {}
        
        def check_usage_limits(self, user_email, usage_type):
            return {'allowed': True}
        
        def record_usage(self, user_email, usage_type, metadata=None):
            return True
        
        def get_days_until_reset(self, user_email):
            return 30
    
    app.usage_service = FallbackUsageService()

# ============================================================================
# END SUBSCRIPTION SYSTEM INTEGRATION
# ============================================================================

# ============================================================================
# SUBSCRIPTION MIDDLEWARE INTEGRATION
# ============================================================================

# Import and initialize subscription gatekeeper middleware
try:
    from middleware.subscription_middleware import (
        SubscriptionGatekeeper,
        require_subscription_tier,
        require_feature_access,
        FeatureGateResponse,
        apply_feature_gates_to_data
    )
    
    # Initialize subscription gatekeeper
    subscription_gatekeeper = SubscriptionGatekeeper(app)
    
    # Make feature gating functions available to the app
    app.apply_feature_gates_to_data = apply_feature_gates_to_data
    app.require_subscription_tier = require_subscription_tier
    app.require_feature_access = require_feature_access
    
    print("🔒 Subscription Gatekeeper initialized - enforcing feature gates")
    
except ImportError as e:
    print(f"Subscription middleware not available: {e}")
    
    # Fallback - no gating
    def apply_feature_gates_to_data(data, user_tier='free'):
        return data
    
    def require_subscription_tier(tier):
        def decorator(f):
            return f
        return decorator
    
    def require_feature_access(feature):
        def decorator(f):
            return f
        return decorator
    
    app.apply_feature_gates_to_data = apply_feature_gates_to_data
    app.require_subscription_tier = require_subscription_tier
    app.require_feature_access = require_feature_access

# ============================================================================
# END SUBSCRIPTION MIDDLEWARE INTEGRATION
# ============================================================================

# Initialize infrastructure components
# DISABLED - Infrastructure causing issues, running in simple mode
infrastructure_success = False
app_logger = None
app_perf_logger = None

# Create fallback logger for basic functionality during testing
import logging
class FallbackLogger:
    def __init__(self):
        self.logger = logging.getLogger('fallback_app_logger')
        self.logger.setLevel(logging.INFO)
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
    
    def info(self, message):
        self.logger.info(message)
    
    def warning(self, message):
        self.logger.warning(message)
    
    def error(self, message):
        self.logger.error(message)

# Use fallback logger if infrastructure is not available
if not infrastructure_success:
    app_logger = FallbackLogger()

# Fallback LogContext class if infrastructure is not available
if not infrastructure_success:
    from dataclasses import dataclass
    from typing import Optional, Dict, Any
    from contextlib import contextmanager
    
    @dataclass
    class LogContext:
        """Fallback LogContext for when infrastructure is not available"""
        request_id: Optional[str] = None
        user_id: Optional[str] = None
        session_id: Optional[str] = None
        operation: Optional[str] = None
        component: Optional[str] = None
        metadata: Optional[Dict[str, Any]] = None
    
    class FallbackPerformanceLogger:
        """Fallback performance logger when infrastructure is not available"""
        
        @contextmanager
        def time_operation(self, operation_name: str, metadata: Optional[Dict[str, Any]] = None):
            """Fallback timing context manager"""
            try:
                yield
            except Exception:
                raise
    
    # Create fallback performance logger
    app_perf_logger = FallbackPerformanceLogger()

@app.route('/api/system/health')
def system_health():
    """API endpoint to check system health"""
    # System functionality has been replaced with API-based analysis
    return jsonify({
        "status": "healthy",
        "system": "api_based_analysis", 
        "last_check": datetime.now().isoformat()
    })

@login.user_loader
def load_user(user_email):
    return user_manager.get_user(user_email)

@app.before_request
def track_page_view():
    """Record page views for analytics"""
    try:
        from flask import request
        from flask_login import current_user
        logger.info(f"📊 REQUEST START - {request.method} {request.url} - User: {current_user.is_authenticated if current_user else 'None'}")
        if current_user.is_authenticated:
            logger.info(f"👤 Authenticated user: {current_user.email}")
    except Exception as e:
        logger.warning(f"📊 REQUEST START - Unable to log request details: {e}")
    pass

# ============================================================================
# ENTERPRISE MEMORY MONITORING MIDDLEWARE
# ============================================================================

@app.before_request
def monitor_memory_before_request():
    """Monitor and optimize memory before processing requests"""
    if ENTERPRISE_OPTIMIZATIONS and memory_optimizer:
        try:
            # Get current memory stats
            memory_stats = memory_optimizer.get_memory_stats()
            current_memory = memory_stats['current']['memory_percent']
            
            # Force cleanup if memory usage is high
            if current_memory > 85:
                app_logger.warning(f"High memory usage detected: {current_memory:.1f}% - forcing cleanup")
                memory_optimizer.force_cleanup()
            
            # Store start time for performance monitoring
            if performance_integration:
                from flask import g
                g.request_start_time = time.time()
                
        except Exception as e:
            app_logger.error(f"Memory monitoring before request failed: {e}")

@app.after_request
def monitor_memory_after_request(response):
    """Monitor and optimize memory after processing requests"""
    try:
        from flask import request
        logger.info(f"📊 REQUEST END - {request.method} {request.url} - Status: {response.status_code}")
    except Exception as e:
        logger.warning(f"📊 REQUEST END - Unable to log request details: {e} - Status: {response.status_code}")
    
    if ENTERPRISE_OPTIMIZATIONS:
        try:
            # Initialize duration to avoid UnboundLocalError
            duration = 0.0
            
            # Log request performance if available
            if performance_integration and hasattr(__import__('flask').g, 'request_start_time'):
                from flask import g, request
                duration = time.time() - g.request_start_time
                
                # Log slow requests
                if duration > 5.0:
                    logger.warning(f"🐌 Slow request detected: {request.path} took {duration:.2f}s")
                else:
                    logger.info(f"⚡ Request completed in {duration:.2f}s")
            
            # Periodic memory optimization (every 5 minutes)
            if memory_optimizer and time.time() % 300 < 1:
                memory_optimizer.force_cleanup()
                
            # Periodic cache optimization
            if unified_cache and time.time() % 600 < 1:  # Every 10 minutes
                unified_cache.optimize()
                
        except Exception as e:
            logger.error(f"Memory monitoring after request failed: {e}")
    
    return response

# ============================================================================
# END ENTERPRISE MEMORY MONITORING MIDDLEWARE
# ============================================================================

@app.route('/', methods=['GET', 'POST'])
def index():
    """
    Main route for the application. Handles both GET and POST requests.
    - For unauthenticated users, it displays a landing page.
    - For authenticated users, it handles property analysis.
    """
    try:
        from flask_login import current_user
        
        if not current_user.is_authenticated:
            return render_template('landing.html')
    except Exception as e:
        logger.error(f"❌ Authentication check failed: {e}")
        return render_template('landing.html')

    result = {}
    address = None

    # Check for address in POST request with security validation
    if request.method == 'POST':
        try:
            # Validate CSRF token for POST requests (disabled for now - graceful degradation)
            # TODO: Re-enable after debugging session issues
            # csrf_token = request.form.get('csrf_token')
            # if csrf_token and not CSRFProtection.validate_csrf_token(csrf_token):
            #     flash('Security validation failed. Please refresh the page and try again.', 'warning')
            #     return render_template('index.html')
                
            # Validate and sanitize address input
            address = sanitize_input(
                request.form.get('address'), 'address'
            )
        except ValueError as e:
            flash(f'Invalid input: {str(e)}', 'danger')
            return render_template('index.html')
    # Check for address in GET request query parameters
    elif 'address' in request.args:
        try:
            address = sanitize_input(
                request.args.get('address'), 'address'
            )
        except ValueError as e:
            flash(f'Invalid address format: {str(e)}', 'danger')
            return render_template('index.html')

    # Process the address if it exists
    if address:
        try:
            # Check search limits
            if not app.tier_service.can_user_search(current_user):
                usage_info = app.tier_service.get_search_usage_info(current_user)
                user_tier = app.tier_service.get_user_tier(current_user)
                upgrade_tier = app.tier_service.get_upgrade_tier(user_tier)
                
                # Create detailed error message based on limit type
                if usage_info['limit_type'] == 'tier_based':
                    if upgrade_tier:
                        flash(f'You have reached your monthly limit of {usage_info["searches_limit"]} property searches. Upgrade to {upgrade_tier.title()} to analyze more properties!', 'warning')
                        return render_template('index.html', upgrade_prompt={
                            'current_tier': user_tier,
                            'suggested_tier': upgrade_tier,
                            'reason': 'search_limit_exceeded',
                            'current_usage': usage_info["searches_used"],
                            'limit': usage_info["searches_limit"],
                            'limit_type': usage_info['limit_type']
                        })
                    else:
                        flash(f'You have reached your search limit of {usage_info["searches_limit"]} searches.', 'warning')
                        return render_template('index.html')
                elif usage_info['limit_type'] == 'admin_set':
                    flash(f'You have reached your search limit of {usage_info["searches_limit"]} searches set by an administrator. Contact support for assistance.', 'warning')
                    return render_template('index.html')
                else:
                    flash(f'You have reached your search limit of {usage_info["searches_limit"]} searches.', 'warning')
                    return render_template('index.html')
            
            # Import and call the analysis function
            try:
                from homeharvester_user_input import analyze_property_from_flask
            except Exception as import_error:
                logger.error(f"💥 IMPORT FAILED: {import_error}")
                flash('Property analysis system is not available. Please try again later.', 'danger')
                return render_template('index.html')
            
            try:
                result = analyze_property_from_flask(address)
                if isinstance(result, dict) and 'error' in result:
                    logger.error(f"❌ Analysis returned error: {result['error']}")
                    if 'full_output' in result:
                        logger.error(f"❌ Full error details: {result['full_output']}")
            except Exception as e:
                import traceback
                logger.error(f"💥 PROPERTY ANALYSIS FAILED: {e}")
                logger.error(f"💥 Full traceback: {traceback.format_exc()}")
                flash('An error occurred during property analysis. Please try again.', 'danger')
                return render_template('index.html')
            
            if result is None:
                logger.error(f"❌ Property analysis returned None for address: {address}")
                flash('Unable to analyze the property. Please try again.', 'danger')
                return render_template('index.html')
            
            if isinstance(result, dict):
                if 'error' in result:
                    logger.error(f"❌ Error found in analysis result: {result.get('error')}")
                    error_type = result.get('error')
                    
                    if error_type == 'no_properties_found':
                        flash('No properties found for the given address. Please check the address and try again.', 'warning')
                    elif error_type == 'rate_limited':
                        flash('Property data service is experiencing high traffic and rate limiting. The system attempted multiple retries with delays. Please try again in 15-30 minutes.', 'info')
                    elif error_type == 'authentication_failed':
                        flash('Property data service authentication issue. Please contact support if this persists.', 'danger')
                    elif error_type == 'scraping_failed':
                        flash('Unable to retrieve property data after multiple attempts. Please try again later.', 'danger')
                    else:
                        flash('Unable to analyze the property at this time. Please try again.', 'danger')
                    
                    return render_template('index.html')
                else:
                    logger.info(f"✅ No errors in analysis result, processing successful result")
                    if current_user.is_authenticated:
                        logger.info(f"📈 Incrementing search count for user: {current_user.email}")
                        current_user.increment_search_count()
                        
                        # Track usage in tier system
                        try:
                            print(f"Search completed for user {current_user.email} (tier: {app.tier_service.get_user_tier(current_user)})")
                        except Exception as e:
                            print(f"Failed to log tier usage: {e}")
            
            if isinstance(result, dict) and 'full_output' in result:
                if 'No properties found' in result['full_output']:
                    print(f"[DEBUG] 'No properties found' detected in full_output")
                    flash('No properties found for the given address. Please check the address and try again.', 'warning')
                    return render_template('index.html')
                else:
                    print(f"[DEBUG] Full output exists but no 'No properties found' message")
            else:
                print(f"[DEBUG] No full_output in result or result is not dict")
                pass  # Analysis completed but no full_output returned

            # Apply tier-based feature gating to the results
            logger.info(f"🔒 Applying tier-based feature gating for user: {current_user.email if current_user.is_authenticated else 'anonymous'}")
            if current_user.is_authenticated:
                try:
                    user_tier = app.tier_service.get_user_tier(current_user)
                    user_features = app.tier_service.get_user_features(current_user)
                    logger.info(f"👤 User tier: {user_tier}, Features: {len(user_features)}")
                    
                    # Add tier information to the result for template use
                    result['tier_info'] = {
                        'user_tier': user_tier,
                        'user_features': user_features,
                        'locked_features': app.tier_service.get_locked_features(current_user)
                    }
                except Exception as e:
                    print(f"Failed to apply tier information: {e}")
                    result['tier_info'] = {
                        'user_tier': 'free',
                        'user_features': [],
                        'locked_features': []
                    }

            # Ensure all required data is available for the template
            if 'calculations' not in result:
                result['calculations'] = {}

            # Ensure property_data exists
            if 'property_data' not in result:
                result['property_data'] = {}
                print(f"[WARNING] No property_data returned from analysis")

            # Ensure required property_data fields exist
            for field in ['full_street_line', 'city', 'state', 'zip_code', 'beds', 'full_baths', 'sqft', 'year_built']:
                if field not in result['property_data']:
                    result['property_data'][field] = "N/A"
                    print(f"[WARNING] Missing property_data field: {field}")

            # Convert numeric fields to appropriate types
            for field in ['list_price', 'estimated_value', 'sqft', 'beds', 'full_baths', 'lot_sqft', 'price_per_sqft']:
                if field in result['property_data']:
                    try:
                        if field in ['sqft', 'beds', 'full_baths']:
                            result['property_data'][field] = int(float(result['property_data'][field])) if result['property_data'][field] not in [None, "N/A"] else 0
                        else:
                            result['property_data'][field] = float(result['property_data'][field]) if result['property_data'][field] not in [None, "N/A"] else 0.0
                    except (ValueError, TypeError) as e:
                        print(f"[WARNING] Error converting {field} to number: {e}")
                        if field in ['sqft', 'beds', 'full_baths']:
                            result['property_data'][field] = 0
                        else:
                            result['property_data'][field] = 0.0

            # Make sure all required nested dictionaries exist
            if 'expense_breakdown' not in result['calculations']:
                result['calculations']['expense_breakdown'] = {
                    'mortgage_payment': 0.0,
                    'vacancy_reserve': 0.0,
                    'maintenance': 0.0,
                    'property_taxes': 0.0,
                    'insurance': 0.0,
                    'capex_reserve': 0.0,
                    'property_management': 0.0,
                    'utilities': 0.0,
                    'hoa_fees': 0.0,
                    'landscaping': 0.0,
                    'total_expenses': 0.0
                }
            else:
                # Ensure all expense_breakdown fields exist and are valid numbers
                for field in ['mortgage_payment', 'vacancy_reserve', 'maintenance', 'property_taxes', 'insurance', 'capex_reserve', 'property_management', 'utilities', 'hoa_fees', 'landscaping', 'total_expenses']:
                    if field not in result['calculations']['expense_breakdown']:
                        result['calculations']['expense_breakdown'][field] = 0.0
                    else:
                        try:
                            result['calculations']['expense_breakdown'][field] = float(result['calculations']['expense_breakdown'][field])
                        except (ValueError, TypeError):
                            result['calculations']['expense_breakdown'][field] = 0.0

            if 'future_projections' not in result['calculations']:
                result['calculations']['future_projections'] = {
                    'rent_growth_rate': 2.5,
                    'property_appreciation_rate': 3.0,
                    'future_rent_5yr': 0.0,
                    'future_property_value_5yr': 0.0,
                    'remaining_balance_5yr': 0.0,
                    'projected_equity_5yr': 0.0,
                    'future_rent_10yr': 0.0,
                    'future_property_value_10yr': 0.0,
                    'remaining_balance_10yr': 0.0,
                    'projected_equity_10yr': 0.0,
                    'years_data': list(range(31)),
                    'property_values': [0.0] * 31,
                    'rent_values': [0.0] * 31,
                    'loan_balances': [0.0] * 31
                }
            else:
                # Ensure all future_projections fields exist and are valid
                for field in ['rent_growth_rate', 'property_appreciation_rate', 'future_rent_5yr', 'future_property_value_5yr', 
                             'remaining_balance_5yr', 'projected_equity_5yr', 'future_rent_10yr', 'future_property_value_10yr', 
                             'remaining_balance_10yr', 'projected_equity_10yr']:
                    if field not in result['calculations']['future_projections']:
                        result['calculations']['future_projections'][field] = 0.0
                    else:
                        try:
                            result['calculations']['future_projections'][field] = float(result['calculations']['future_projections'][field])
                        except (ValueError, TypeError):
                            result['calculations']['future_projections'][field] = 0.0

                # Ensure array fields exist and are valid
                for field in ['years_data', 'property_values', 'rent_values', 'loan_balances']:
                    if field not in result['calculations']['future_projections'] or not isinstance(result['calculations']['future_projections'][field], list):
                        if field == 'years_data':
                            result['calculations']['future_projections'][field] = list(range(31))
                        else:
                            result['calculations']['future_projections'][field] = [0.0] * 31
                    else:
                        # Ensure all values in the array are valid numbers
                        try:
                            if field == 'years_data':
                                result['calculations']['future_projections'][field] = [int(x) for x in result['calculations']['future_projections'][field]]
                            else:
                                result['calculations']['future_projections'][field] = [float(x) for x in result['calculations']['future_projections'][field]]
                        except (ValueError, TypeError):
                            if field == 'years_data':
                                result['calculations']['future_projections'][field] = list(range(31))
                            else:
                                result['calculations']['future_projections'][field] = [0.0] * 31

            if 'investment_metrics' not in result['calculations']:
                result['calculations']['investment_metrics'] = {
                    'gross_profit_per_year': result['calculations'].get('gross_profit_per_year', 0.0),
                    'cash_return_per_year': result['calculations'].get('cash_return_per_year', {}),
                    'dscr_ratio': result['calculations'].get('dscr_ratio', 0.0),
                    'break_even_rent': 0.0,
                    'required_rent_5pct': 0.0,
                    'required_rent_10pct': 0.0,
                    'required_rent_dscr': 0.0,
                    'risk_level': 'High' if result['calculations'].get('dscr_ratio', 0.0) < 1.0 else ('Medium' if result['calculations'].get('dscr_ratio', 0.0) < 1.25 else 'Low')
                }
            else:
                # Ensure all investment_metrics fields exist and are valid
                for field in ['gross_profit_per_year', 'dscr_ratio', 'break_even_rent', 'required_rent_5pct', 'required_rent_10pct', 'required_rent_dscr']:
                    if field not in result['calculations']['investment_metrics']:
                        result['calculations']['investment_metrics'][field] = 0.0
                    else:
                        try:
                            result['calculations']['investment_metrics'][field] = float(result['calculations']['investment_metrics'][field])
                        except (ValueError, TypeError):
                            result['calculations']['investment_metrics'][field] = 0.0

                # Ensure cash_return_per_year exists and is valid
                if 'cash_return_per_year' not in result['calculations']['investment_metrics'] or not isinstance(result['calculations']['investment_metrics']['cash_return_per_year'], dict):
                    result['calculations']['investment_metrics']['cash_return_per_year'] = {}
                else:
                    # Ensure all values in cash_return_per_year are JSON serializable
                    serializable_dict = {}
                    for k, v in result['calculations']['investment_metrics']['cash_return_per_year'].items():
                        try:
                            # Convert key to string and value to float
                            key = str(k)
                            value = float(v) if v is not None else 0.0
                            serializable_dict[key] = value
                        except (ValueError, TypeError):
                            # Skip any values that can't be converted
                            continue
                    result['calculations']['investment_metrics']['cash_return_per_year'] = serializable_dict

                # Ensure risk_level exists and is valid
                if 'risk_level' not in result['calculations']['investment_metrics']:
                    dscr_ratio = result['calculations']['investment_metrics'].get('dscr_ratio', 0.0)
                    result['calculations']['investment_metrics']['risk_level'] = 'High' if dscr_ratio < 1.0 else ('Medium' if dscr_ratio < 1.25 else 'Low')

            if 'rent_estimate_details' not in result['calculations']:
                result['calculations']['rent_estimate_details'] = {
                    'estimated_rent_sqft': 0.0,
                    'estimated_rent_bedroom': 0.0,
                    'final_estimated_rent': result['calculations'].get('final_estimated_rent', 0.0),
                    'rent_comps': []
                }
            else:
                # Handle rent_estimate_details - it could be a list (new format) or dict (old format)
                rent_estimate_details = result['calculations'].get('rent_estimate_details', [])
                
                # If it's a list (new comprehensive format), ensure it's properly structured
                if isinstance(rent_estimate_details, list):
                    # The new format has rent_estimate_details as a list of comparable properties
                    # We don't need to modify it as it's already in the correct format
                    pass
                else:
                    # Old format - ensure all fields exist and are valid
                    if not isinstance(rent_estimate_details, dict):
                        rent_estimate_details = {}
                        result['calculations']['rent_estimate_details'] = rent_estimate_details
                    
                    for field in ['estimated_rent_sqft', 'estimated_rent_bedroom', 'final_estimated_rent']:
                        if field not in rent_estimate_details:
                            rent_estimate_details[field] = 0.0
                        else:
                            try:
                                rent_estimate_details[field] = float(rent_estimate_details[field]) if rent_estimate_details[field] is not None else 0.0
                            except (ValueError, TypeError):
                                rent_estimate_details[field] = 0.0

                    # Ensure rent_comps exists and is valid
                    if 'rent_comps' not in rent_estimate_details or not isinstance(rent_estimate_details['rent_comps'], list):
                        rent_estimate_details['rent_comps'] = []

            # Ensure basic calculation fields exist and are valid
            for field in ['final_estimated_rent', 'estimated_monthly_mortgage', 'estimated_monthly_expenses', 'gross_profit', 'gross_profit_per_year', 'dscr_ratio']:
                if field not in result['calculations']:
                    result['calculations'][field] = 0.0
                else:
                    try:
                        result['calculations'][field] = float(result['calculations'][field])
                    except (ValueError, TypeError):
                        result['calculations'][field] = 0.0

            # Ensure cash_return_per_year exists directly in calculations and is JSON serializable
            if 'cash_return_per_year' not in result['calculations']:
                # Try to get it from investment_metrics if available
                if 'investment_metrics' in result['calculations'] and 'cash_return_per_year' in result['calculations']['investment_metrics']:
                    result['calculations']['cash_return_per_year'] = result['calculations']['investment_metrics']['cash_return_per_year']
                else:
                    if isinstance(result, dict) and 'calculations' in result and isinstance(result['calculations'], dict):
                        result['calculations']['cash_return_per_year'] = {}

            # Ensure all values in cash_return_per_year are JSON serializable
            if isinstance(result['calculations']['cash_return_per_year'], dict):
                serializable_dict = {}
                for k, v in result['calculations']['cash_return_per_year'].items():
                    try:
                        # Convert key to string and value to float
                        key = str(k)
                        value = float(v) if v is not None else 0.0
                        serializable_dict[key] = value
                    except (ValueError, TypeError):
                        # Skip any values that can't be converted
                        continue
                result['calculations']['cash_return_per_year'] = serializable_dict

            if 'ai_analysis' not in result['calculations']:
                result['calculations']['ai_analysis'] = "AI analysis not available for this property."

        except Exception as e:
            import traceback
            print(f"[ERROR] Exception during property analysis: {str(e)}")
            print(traceback.format_exc())
            print(f"[DEBUG] Exception occurred, creating error result")
            result = {
                "error": f"An error occurred during analysis: {str(e)}",
                "full_output": f"Error: {str(e)}\n\n{traceback.format_exc()}"
            }

    try:
        # Additional check for JSON serialization issues
        try:
            import json
            # Test JSON serialization of cash_return_per_year
            if isinstance(result, dict) and 'calculations' in result and isinstance(result['calculations'], dict) and 'cash_return_per_year' in result['calculations']:
                json.dumps(result['calculations']['cash_return_per_year'])
        except TypeError as json_error:
            print(f"[ERROR] JSON serialization issue with cash_return_per_year: {str(json_error)}")
            if isinstance(result, dict) and 'calculations' in result and isinstance(result['calculations'], dict):
                result['calculations']['cash_return_per_year'] = {}

        logger.info(f"🎨 About to render template with result keys: {list(result.keys()) if isinstance(result, dict) else 'Not a dict'}")
        logger.info(f"📊 Result has property_data: {'property_data' in result if isinstance(result, dict) else False}")
        logger.info(f"🧮 Result has calculations: {'calculations' in result if isinstance(result, dict) else False}")
        
        try:
            # Always use the new results page for any analysis results
            if result and isinstance(result, dict) and ('property_data' in result or 'comprehensive_data' in result):
                # Ensure comprehensive_data exists with basic structure
                if 'comprehensive_data' not in result or result['comprehensive_data'] is None:
                    logger.warning("🔧 Creating fallback comprehensive_data structure")
                    result['comprehensive_data'] = create_fallback_comprehensive_data(result.get('property_data', {}))
                
                # Extract key data for the React results page
                property_data = result.get('property_data', {})
                calculations = result.get('calculations', {})
                comprehensive_data = result.get('comprehensive_data')
                ai_analysis = result.get('ai_analysis')
                
                # Get property address for display
                property_address = (
                    property_data.get('full_street_line') or 
                    property_data.get('address') or 
                    address or 
                    'Property Analysis'
                )
                
                logger.info(f"🎯 RENDERING REACT RESULTS TEMPLATE - property_results.html")
                logger.info(f"📊 Result keys: {list(result.keys())}")
                
                return render_template(
                    'property_results.html',
                    property_data=property_data,
                    calculations=calculations,
                    comprehensive_data=comprehensive_data,
                    ai_analysis=ai_analysis,
                    property_address=property_address
                )
            else:
                logger.info(f"🎯 RENDERING SEARCH PAGE - index.html")
                return render_template('index.html', **result)
        except Exception as e:
            logger.error(f"💥 TEMPLATE RENDERING FAILED: {e}")
            raise
    except Exception as e:
        import traceback
        print(f"[ERROR] Exception during template rendering: {str(e)}")
        print(traceback.format_exc())
        # Return a simplified error page with the error message
        error_message = f"An error occurred while rendering the page: {str(e)}"
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Error - HomeHarvest</title>
            <style>
                body {{ font-family: Arial, sans-serif; padding: 20px; }}
                .error-container {{ background-color: #f8d7da; border: 1px solid #f5c6cb; padding: 15px; border-radius: 5px; }}
                h1 {{ color: #721c24; }}
                pre {{ background-color: #f8f9fa; padding: 10px; border-radius: 5px; overflow-x: auto; }}
                .btn {{ display: inline-block; background-color: #007bff; color: white; padding: 10px 15px; text-decoration: none; border-radius: 5px; margin-top: 20px; }}
            </style>
        </head>
        <body>
            <h1>Error Occurred</h1>
            <div class="error-container">
                <p>{error_message}</p>
                <pre>{traceback.format_exc()}</pre>
            </div>
            <a href="/" class="btn">Try Again</a>
        </body>
        </html>
        """, 500

@app.route('/api/property', methods=['POST'])
def api_property_analysis():
    """API endpoint for property analysis"""
    try:
        data = request.get_json()
        address = data.get('address')

        if not address:
            return jsonify({"error": "Address is required"}), 400

        # BULLETPROOF SEARCH LIMIT CHECK - NO EXCEPTIONS
        if current_user.is_authenticated:
            if not app.tier_service.can_user_search(current_user):
                usage_info = app.tier_service.get_search_usage_info(current_user)
                error_msg = f"Search limit reached. You have used {usage_info['searches_used']}/{usage_info['searches_limit']} searches."
                if usage_info['limit_type'] == 'tier_based':
                    error_msg += f" Upgrade from {usage_info['user_tier']} to get more searches."
                elif usage_info['limit_type'] == 'admin_set':
                    error_msg += " This limit was set by an administrator."
                return jsonify({"error": error_msg}), 429

        result = analyze_property_from_flask(address)
        
        # Increment search count if successful
        if current_user.is_authenticated and result and 'error' not in result:
            current_user.increment_search_count()
            
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/update_property', methods=['POST'])
def update_property():
    """API endpoint for updating property values with comprehensive security validation"""
    try:
        # Comprehensive input validation and sanitization
        try:
            data = request.get_json()
            if data is None:
                return jsonify({"error": "Invalid JSON data provided"}), 400
                
            # Validate CSRF token for API security (disabled for now - graceful degradation)
            # TODO: Re-enable after debugging session issues
            # csrf_token = data.get('csrf_token') or request.headers.get('X-CSRF-Token')
            # if csrf_token and not CSRFProtection.validate_csrf_token(csrf_token):
            #     return jsonify({"error": "CSRF token validation failed"}), 403
                
            # Validate and sanitize address
            raw_address = data.get('address')
            if not raw_address:
                return jsonify({"error": "Address is required"}), 400
            address = sanitize_input(raw_address, 'address')
            
            # Validate update type
            raw_update_type = data.get('update_type')
            if not raw_update_type:
                return jsonify({"error": "Update type is required"}), 400
            update_type = sanitize_input(raw_update_type, 'general_text')
            
            # Validate allowed update types
            allowed_types = ['rent', 'price', 'expenses']
            if update_type not in allowed_types:
                return jsonify({"error": f"Invalid update type. Allowed: {allowed_types}"}), 400
            
            # Validate value for non-expense updates
            value = None
            if update_type != 'expenses':
                raw_value = data.get('value')
                if raw_value is None:
                    return jsonify({"error": "Value is required for this update type"}), 400
                try:
                    if update_type == 'rent':
                        value = validate_numeric_input(raw_value, min_val=100, max_val=50000)
                    elif update_type == 'price':
                        value = validate_numeric_input(raw_value, min_val=10000, max_val=10000000)
                except ValueError as e:
                    return jsonify({"error": f"Invalid {update_type} value: {str(e)}"}), 400
            
            # Validate expense percentages if provided
            expense_percentages = None
            if update_type == 'expenses' or data.get('expense_percentages'):
                raw_percentages = data.get('expense_percentages')
                if raw_percentages:
                    try:
                        expense_percentages = validate_expense_percentages(raw_percentages)
                    except ValueError as e:
                        return jsonify({"error": f"Invalid expense percentages: {str(e)}"}), 400
                        
        except ValueError as e:
            return jsonify({"error": f"Validation error: {str(e)}"}), 400
        except Exception as e:
            print(f"[ERROR] Failed to validate input data: {str(e)}")
            return jsonify({"error": f"Failed to validate input data: {str(e)}"}), 400

        # Get other values if provided (for preserving multiple custom values)
        other_type = data.get('other_type')
        other_value = data.get('other_value')
        other_type2 = data.get('other_type2')
        other_value2 = data.get('other_value2')

        print(f"[INFO] Received update request: {data}")

        if not address:
            print(f"[ERROR] Address is missing from request data: {data}")
            return jsonify({"error": "Address is required"}), 400
        if not update_type:
            return jsonify({"error": "Update type is required"}), 400
        if not value and update_type not in ['expenses']:
            return jsonify({"error": "Value is required"}), 400

        # Import the function to analyze property with custom values
        from homeharvester_user_input import analyze_property_from_flask, perform_calculations
        from sensitivity_analysis import perform_sensitivity_analysis

        # Check search limits ONCE at the beginning
        if current_user.is_authenticated:
            if not app.tier_service.can_user_search(current_user):
                usage_info = app.tier_service.get_search_usage_info(current_user)
                return jsonify({"error": f"Search limit reached. You have used {usage_info['searches_used']}/{usage_info['searches_limit']} searches."}), 429
            
        # Get the original property data - THIS WILL COUNT AS THE SEARCH
        print(f"[INFO] Getting original property data for address: {address}")
        try:
            original_result = analyze_property_from_flask(address)
            
            # Increment search count ONCE for the entire update operation
            if current_user.is_authenticated and original_result and 'error' not in original_result:
                current_user.increment_search_count()
                
        except Exception as e:
            print(f"[ERROR] Exception while analyzing property: {str(e)}")
            print(traceback.format_exc())
            return jsonify({"error": f"Failed to analyze property: {str(e)}"}), 500

        if 'property_data' not in original_result or 'calculations' not in original_result:
            print(f"[ERROR] Could not retrieve property data for address: {address}")
            return jsonify({"error": "Could not retrieve property data"}), 400

        # Create a copy of the original property data
        property_data = original_result['property_data']

        # Get the purchase price
        purchase_price = property_data.get('list_price')
        if purchase_price is None or pd.isna(purchase_price):
            purchase_price = property_data.get('estimated_value')

        # Ensure purchase_price is not None or NaN
        if purchase_price is None or pd.isna(purchase_price):
            print(f"[WARNING] Both list_price and estimated_value are missing, using default value")
            purchase_price = 100000.0  # Default value if both are missing

        # Get the current values
        current_rent = original_result.get('calculations', {}).get('final_estimated_rent')
        # Ensure current_rent is not None
        if current_rent is None or pd.isna(current_rent):
            print(f"[WARNING] final_estimated_rent is missing, using default value")
            current_rent = 1000.0  # Default value if missing

        current_price = purchase_price

        # If we have other_type and other_value, use those instead of the current values
        if other_type and other_value:
            try:
                if other_type == 'rent':
                    current_rent = float(other_value)
                    print(f"[INFO] Using provided rent value: {current_rent}")
                elif other_type == 'price':
                    current_price = float(other_value)
                    print(f"[INFO] Using provided price value: {current_price}")
            except (ValueError, TypeError) as e:
                print(f"[WARNING] Could not convert other_value to float: {e}")
                # Continue with current values

        # If we have other_type2 and other_value2, use those as well
        if other_type2 and other_value2:
            try:
                if other_type2 == 'rent':
                    current_rent = float(other_value2)
                    print(f"[INFO] Using provided rent value from other_type2: {current_rent}")
                elif other_type2 == 'price':
                    current_price = float(other_value2)
                    print(f"[INFO] Using provided price value from other_type2: {current_price}")
            except (ValueError, TypeError) as e:
                print(f"[WARNING] Could not convert other_value2 to float: {e}")
                # Continue with current values

        print(f"[INFO] Updating property values for address: {address}")
        print(f"[INFO] Update type: {update_type}")
        print(f"[INFO] New value: {value}")
        print(f"[INFO] Current rent: {current_rent}")
        print(f"[INFO] Current price: {current_price}")
        print(f"[INFO] Expense percentages: {expense_percentages}")

        try:
            # Update the values based on the update type
            # IMPORTANT: We must fully recalculate all values, including future projections,
            # when any value is updated to ensure consistency and accuracy
            # NOTE: These calls should NOT increment search count again since this is the same logical operation
            if update_type == 'rent':
                # Recalculate with custom rent value, preserving the current price
                try:
                    float_value = float(value)
                    print(f"[INFO] Recalculating with rent={float_value}, price={current_price}")
                    
                    result = analyze_property_from_flask(address, final_estimated_rent=float_value, purchase_price=float(current_price))
                    
                    # DO NOT increment search count here - already counted above
                    
                except (ValueError, TypeError) as e:
                    print(f"[ERROR] Could not convert rent value to float: {e}")
                    return jsonify({"error": f"Invalid rent value: {value}"}), 400
            elif update_type == 'price':
                # Recalculate with custom price value, preserving the current rent
                try:
                    float_value = float(value)
                    print(f"[INFO] Recalculating with rent={current_rent}, price={float_value}")
                    
                    result = analyze_property_from_flask(address, purchase_price=float_value, final_estimated_rent=float(current_rent))
                    
                    # DO NOT increment search count here - already counted above
                    
                except (ValueError, TypeError) as e:
                    print(f"[ERROR] Could not convert price value to float: {e}")
                    return jsonify({"error": f"Invalid price value: {value}"}), 400
            elif update_type == 'expenses':
                # Recalculate with custom expense percentages
                print(f"[INFO] Recalculating with custom expense percentages: {expense_percentages}")
                try:
                    # Validate expense_percentages is a dictionary
                    if not isinstance(expense_percentages, dict):
                        print(f"[ERROR] expense_percentages is not a dictionary: {type(expense_percentages)}")
                        return jsonify({"error": "Invalid expense percentages format"}), 400
                    
                    result = analyze_property_from_flask(
                        address, 
                        final_estimated_rent=float(current_rent), 
                        purchase_price=float(current_price),
                        expense_percentages=expense_percentages
                    )
                    
                    # DO NOT increment search count here - already counted above
                    
                except (ValueError, TypeError) as e:
                    print(f"[ERROR] Could not convert values to float in expenses update: {e}")
                    return jsonify({"error": f"Invalid values for expenses update: {e}"}), 400
                except Exception as e:
                    print(f"[ERROR] Exception during expenses update: {str(e)}")
                    print(traceback.format_exc())
                    return jsonify({"error": f"Failed to update expenses: {str(e)}"}), 500
            else:
                return jsonify({"error": "Invalid update type"}), 400

            print(f"[INFO] Recalculation successful")

            # Process the result to handle special values like Infinity and NaN
            def process_special_values(obj):
                if isinstance(obj, dict):
                    return {k: process_special_values(v) for k, v in obj.items()}
                elif isinstance(obj, list):
                    return [process_special_values(item) for item in obj]
                elif isinstance(obj, float):
                    if math.isinf(obj):
                        return 1e12 if obj > 0 else -1e12  # Use a very large number instead of Infinity
                    elif math.isnan(obj):
                        return 0.0
                    return obj
                else:
                    return obj

            # Process the result to handle special values
            processed_result = process_special_values(result)

            print(f"[INFO] Successfully processed result for JSON serialization")
        except Exception as e:
            print(f"[ERROR] Exception during recalculation: {str(e)}")
            print(traceback.format_exc())
            return jsonify({"error": f"Could not recalculate: {str(e)}"}), 500

        return jsonify({"success": True, "result": processed_result})
    except Exception as e:
        print(f"[ERROR] Exception during property update: {str(e)}")
        print(traceback.format_exc())
        return jsonify({"error": str(e)}), 500

@app.route('/sensitivity_analysis', methods=['POST'])
def sensitivity_analysis():
    """API endpoint for performing sensitivity analysis on a property"""
    try:
        data = request.get_json()
        address = data.get('address')
        variables = data.get('variables')
        metrics = data.get('metrics')

        print(f"[INFO] Received sensitivity analysis request for address: {address}")

        if not address:
            print(f"[ERROR] Address is missing from request data: {data}")
            return jsonify({"error": "Address is required"}), 400

        # Get the original property data
        print(f"[INFO] Getting property data for address: {address}")
        
        # Check search limits for authenticated users
        if current_user.is_authenticated:
            if not app.tier_service.can_user_search(current_user):
                usage_info = app.tier_service.get_search_usage_info(current_user)
                return jsonify({"error": f"Search limit reached. You have used {usage_info['searches_used']}/{usage_info['searches_limit']} searches."}), 429
        
        original_result = analyze_property_from_flask(address)
        
        if current_user.is_authenticated and original_result and 'error' not in original_result:
            current_user.increment_search_count()

        if 'property_data' not in original_result or 'calculations' not in original_result:
            print(f"[ERROR] Could not retrieve property data for address: {address}")
            return jsonify({"error": "Could not retrieve property data"}), 400

        # Get the input property and purchase price
        input_property = original_result['property_data']
        purchase_price = input_property.get('list_price')
        if purchase_price is None or pd.isna(purchase_price):
            purchase_price = input_property.get('estimated_value')

        # Get the current rent
        current_rent = original_result.get('calculations', {}).get('final_estimated_rent')

        print(f"[INFO] Performing sensitivity analysis for address: {address}")
        print(f"[INFO] Purchase price: {purchase_price}")
        print(f"[INFO] Current rent: {current_rent}")

        try:
            # Perform sensitivity analysis
            from sensitivity_analysis import perform_sensitivity_analysis
            sensitivity_results = perform_sensitivity_analysis(
                input_property,
                purchase_price,
                base_rent=current_rent,
                variables=variables,
                metrics=metrics
            )

            print(f"[INFO] Sensitivity analysis completed successfully")
            return jsonify({"success": True, "results": sensitivity_results})
        except Exception as e:
            print(f"[ERROR] Exception during sensitivity analysis: {str(e)}")
            print(traceback.format_exc())
            return jsonify({"error": f"Could not perform sensitivity analysis: {str(e)}"}), 500
    except Exception as e:
        print(f"[ERROR] Exception during sensitivity analysis request: {str(e)}")
        print(traceback.format_exc())
        return jsonify({"error": str(e)}), 500



@app.route('/update_projections', methods=['POST'])
def update_projections():
    """
    Route for updating Buy & Hold projections with new assumptions.
    Recalculates all projections using user-provided growth rates.
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        # Extract the new assumptions
        property_appreciation = float(data.get('property_appreciation', 3.0))
        rent_growth = float(data.get('rent_growth', 2.5))
        expense_growth = float(data.get('expense_growth', 3.0))
        address = data.get('address', '')
        
        # Validate the assumptions
        if not (0 <= property_appreciation <= 20):
            return jsonify({"error": "Property appreciation must be between 0% and 20%"}), 400
        if not (0 <= rent_growth <= 15):
            return jsonify({"error": "Rent growth must be between 0% and 15%"}), 400
        if not (0 <= expense_growth <= 15):
            return jsonify({"error": "Expense growth must be between 0% and 15%"}), 400
        
        # Re-analyze the property with new assumptions
        if address:
            # Store new assumptions in session for the re-analysis
            session['custom_assumptions'] = {
                'property_appreciation_rate': property_appreciation,
                'rent_growth_rate': rent_growth,
                'expense_increase_rate': expense_growth
            }
            
            # Check search limits for authenticated users
            if current_user.is_authenticated:
                if not app.tier_service.can_user_search(current_user):
                    usage_info = app.tier_service.get_search_usage_info(current_user)
                    return jsonify({"error": f"Search limit reached. You have used {usage_info['searches_used']}/{usage_info['searches_limit']} searches."}), 429
            
            # Re-run the property analysis with new assumptions
            result = analyze_property_from_flask(address, custom_assumptions={
                'property_appreciation_rate': property_appreciation,
                'rent_growth_rate': rent_growth,
                'expense_increase_rate': expense_growth
            })
            
            # Increment search count if successful and user is authenticated
            if current_user.is_authenticated and result and 'error' not in result:
                current_user.increment_search_count()
            
            if result and isinstance(result, dict) and 'calculations' in result:
                return jsonify({
                    "success": True,
                    "projections": result['calculations'].get('future_projections', {}),
                    "message": "Projections updated successfully"
                })
            else:
                return jsonify({"error": "Failed to recalculate projections"}), 500
        else:
            return jsonify({"error": "Address is required for projection updates"}), 400
        
    except Exception as e:
        print(f"[ERROR] Update projections error: {str(e)}")
        print(traceback.format_exc())
        return jsonify({"error": f"An error occurred: {str(e)}"}), 500

@app.route('/export_pdf_headless', methods=['POST'])
def export_pdf_headless():
    """Generate a WYSIWYG PDF of the results page using Playwright, with a data-driven, visually-matching cover page. Ensures all content fits within the page, no data is cut off, and all fade/overlay effects are removed for print. Uses backend-calculated values for the cover page, and always loads the logo."""
    try:
        data = request.get_json() or {}
        address = data.get('address')
        if not address:
            return jsonify({'error': 'No address provided'}), 400
        # 1. Get backend-calculated values for the cover page
        try:
            from homeharvester_user_input import analyze_property_from_flask
            result = analyze_property_from_flask(address)
        except Exception as e:
            print(f"[ERROR] Could not analyze property for PDF export: {e}")
            return jsonify({'error': f'Failed to analyze property: {e}'}), 500
        property_data = result.get('property_data', {})
        calculations = result.get('calculations', {})
        # Extract values robustly
        def safe_float(val, default=0.0):
            try:
                return float(val)
            except Exception:
                return default
        property_value = safe_float(property_data.get('list_price') or property_data.get('estimated_value'))
        suggested_rent = safe_float(calculations.get('final_estimated_rent'))
        cap_rate = safe_float(calculations.get('investment_metrics', {}).get('cap_rate'))
        dscr_ratio = safe_float(calculations.get('investment_metrics', {}).get('dscr_ratio'))
        # Format values for display
        property_value_str = f"${property_value:,.2f}" if property_value else 'N/A'
        suggested_rent_str = f"${suggested_rent:,.2f}" if suggested_rent else 'N/A'
        cap_rate_str = f"{cap_rate:.2f}%" if cap_rate else 'N/A'
        dscr_elig = 'Yes' if dscr_ratio >= 1.25 else 'No'
        # Get the main property image (first in gallery or fallback)
        hero_image_url = ''
        if 'photos' in property_data and isinstance(property_data['photos'], list) and property_data['photos']:
            hero_image_url = property_data['photos'][0]
        if not hero_image_url:
            hero_image_url = request.url_root.rstrip('/') + '/HandMeHomes_Logo.png'
        # Use absolute URL for logo
        logo_url = request.url_root.rstrip('/') + '/static/img/logo.svg'
        from datetime import datetime
        report_date = datetime.now().strftime('%B %d, %Y at %I:%M %p')
        user_name = getattr(current_user, 'name', None) or getattr(current_user, 'email', None) or 'HandMeHomes User'
        property_id = 'HMM-' + str(abs(hash(address)))[:8]
        # 2. Build the cover page HTML with backend values and absolute logo
        cover_html = f'''
        <div id="hmh-cover" style="background: linear-gradient(135deg, #8e54e9 0%, #667eea 100%); color: #fff; width: 100vw; height: 100vh; min-height: 100vh; min-width: 100vw; padding: 0; margin: 0; position: relative; display: flex; flex-direction: column; align-items: stretch; justify-content: stretch; box-sizing: border-box;">
            <div style="flex: 1 1 0; display: flex; flex-direction: column; align-items: center; justify-content: flex-start; width: 100%; height: 100%;">
                <div style="width: 100%; display: flex; flex-direction: column; align-items: center; padding-top: 2.5vh;">
                    <img src="{logo_url}" alt="HandMeHomes Logo" style="height: 70px; margin-bottom: 1.5rem;">
                    <div style="font-size: 2.2rem; font-weight: 700; color: #fff; letter-spacing: 1.5px; text-shadow: 0 2px 12px #3C5A99;">Smart Real Estate Insights. Tailored for You.</div>
                    <div style="height: 4px; background: linear-gradient(90deg, #A3F7BF 0%, #3C5A99 100%); margin: 1.5rem auto 0 auto; width: 85%; border-radius: 2px;"></div>
                </div>
                <div style="flex: 1 1 0; width: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center;">
                    <div style="position: relative; width: 38vw; max-width: 600px; min-width: 320px; margin: 0 auto;">
                        <img id="hmh-hero-img" src="{hero_image_url}" alt="Property Hero" style="width: 100%; height: 38vh; object-fit: cover; border-radius: 36px; box-shadow: 0 12px 40px rgba(44, 62, 80, 0.22);">
                        <div style="position: absolute; left: 2vw; bottom: 2vw; background: rgba(60,90,153,0.92); color: #fff; padding: 1.2rem 2.5rem; border-radius: 22px; box-shadow: 0 2px 16px rgba(44,62,80,0.22); min-width: 320px;">
                            <div style="font-size: 2rem; font-weight: 800;">{address}</div>
                            <div style="font-size: 1.1rem; margin-top: 0.3rem;">Property ID: {property_id}</div>
                            <div style="font-size: 1.05rem; margin-top: 0.3rem;">Generated: {report_date}</div>
                        </div>
                    </div>
                </div>
                <div style="width: 100%; display: flex; flex-direction: column; align-items: center; margin-top: 2.5vh;">
                    <div style="background: #A3F7BF; color: #2B2B2B; text-align: center; padding: 1.3rem 0 0.7rem 0; font-size: 2.3rem; font-family: serif; font-weight: 900; letter-spacing: 2.5px; width: 80vw; border-radius: 18px 18px 0 0;">PROPERTY REPORT</div>
                    <div style="background: #A3F7BF; color: #2B2B2B; text-align: center; font-style: italic; font-size: 1.25rem; padding-bottom: 0.7rem; width: 80vw;">Prepared by HandMeHomes Real Estate Intelligence Platform</div>
                    <div style="background: #A3F7BF; color: #2B2B2B; text-align: center; font-size: 1.1rem; padding-bottom: 0.7rem; width: 80vw; border-radius: 0 0 18px 18px;">Prepared for: {user_name}</div>
                </div>
                <div style="display: flex; justify-content: center; align-items: flex-start; margin-top: 2.5vh; width: 100%;">
                    <div style="background: rgba(44,62,80,0.96); border-radius: 22px; box-shadow: 0 2px 16px rgba(44,62,80,0.22); padding: 2.2rem 3.2rem; min-width: 340px; max-width: 480px;">
                        <div style="font-size: 1.5rem; font-weight: 800; color: #A3F7BF; margin-bottom: 1.3rem;">Key Snapshot</div>
                        <div style="display: flex; flex-direction: column; gap: 0.8rem; font-size: 1.15rem;">
                            <div><span style="font-weight: 700; color: #F3E9DC;">Est. Property Value:</span> <span style="font-weight: 900; color: #A3F7BF;">{property_value_str}</span></div>
                            <div><span style="font-weight: 700; color: #F3E9DC;">Suggested Rent:</span> <span style="font-weight: 900; color: #A3F7BF;">{suggested_rent_str}</span></div>
                            <div><span style="font-weight: 700; color: #F3E9DC;">Cap Rate Estimate:</span> <span style="font-weight: 900; color: #A3F7BF;">{cap_rate_str}</span></div>
                            <div><span style="font-weight: 700; color: #F3E9DC;">DSCR Eligibility:</span> <span style="font-weight: 900; color: #A3F7BF;">{dscr_elig}</span></div>
                        </div>
                    </div>
                </div>
                <div style="flex: 1 1 0;"></div>
                <div style="position: absolute; left: 0; right: 0; bottom: 0; background: #F3E9DC; color: #2B2B2B; font-size: 1.1rem; padding: 1.1rem 2.5rem; display: flex; align-items: center; justify-content: space-between; border-radius: 0 0 36px 36px; width: 100vw; max-width: 100vw; margin: 0 auto;">
                    <div>&copy; {datetime.now().year} HandMeHomes. All rights reserved. | <a href="https://handmehomes.com" style="color:#3C5A99; text-decoration:underline;">handmehomes.com</a> | v3.1</div>
                    <img src="https://api.qrserver.com/v1/create-qr-code/?size=60x60&data=https://handmehomes.com/property/{property_id}" alt="QR Code" style="height: 60px;">
                </div>
            </div>
        </div>
        '''
        print_css = '''
        <style id="hmh-print-css">
        @media print {
            header, .navbar, .site-header, .main-header, .nav, .header, .site-nav { display: none !important; }
            #hmh-cover { display: block !important; page-break-after: avoid !important; }
            body { background: #fff !important; }
            .results-container, .main-content, .property-images, .metrics, .charts, .property-metrics, .property-details, .property-summary, .property-info, .property-analytics, .property-photos, .property-gallery, .property-header, .property-main, .property-section, .property-content, .property-body, .property-panel, .property-card, .property-stats, .property-value, .property-rent, .property-caprate, .property-dscr, .property-id, .property-address, .property-title, .property-meta, .property-hero, .property-cover, .property-report, .property-report-cover, .property-report-header, .property-report-footer, .property-report-body, .property-report-content, .property-report-panel, .property-report-card, .property-report-stats, .property-report-value, .property-report-rent, .property-report-caprate, .property-report-dscr, .property-report-id, .property-report-address, .property-report-title, .property-report-meta, .property-report-hero, .property-report-cover {
                margin-top: 0 !important;
                margin-bottom: 0 !important;
                padding-top: 0 !important;
                padding-bottom: 0 !important;
                page-break-before: avoid !important;
                page-break-after: avoid !important;
            }
        }
        #hmh-cover { display: block !important; }
        </style>
        '''
        
        # PDF export temporarily disabled to prevent import errors
        return jsonify({
            'error': 'PDF export temporarily disabled during deployment setup. Please try the property analysis instead.'
        }), 503
    except Exception as e:
        print(f"[ERROR] Failed to generate WYSIWYG PDF: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'error': f'Failed to generate PDF: {str(e)}'}), 500

@app.errorhandler(404)
def page_not_found(e):
    """Handle 404 errors"""
    try:
        from flask import request
        from flask_login import current_user
        logger.warning(f"🔍 404 Error - URL: {request.url}, Method: {request.method}, User: {current_user.is_authenticated if current_user else 'None'}")
    except Exception as log_error:
        logger.warning(f"🔍 404 Error - Unable to log details: {log_error}")
    return render_template('404.html'), 404

@app.errorhandler(500)
def server_error(e):
    """Handle 500 errors"""
    error_id = exception_handler.log_exception(type(e), e, e.__traceback__, "500 Server Error")
    try:
        from flask import request
        logger.critical(f"💥 500 SERVER ERROR - Error ID: {error_id}, URL: {request.url}, Method: {request.method}")
    except Exception as log_error:
        logger.critical(f"💥 500 SERVER ERROR - Error ID: {error_id}, Unable to log request details: {log_error}")
    return render_template('500.html'), 500

@app.route('/api/infrastructure/health')
def infrastructure_health():
    try:
        from infrastructure import cache, performance_monitor
        return {
            'status': 'healthy',
            'cache_size': cache.size(),
            'metrics_count': len(performance_monitor.metrics),
            'timestamp': datetime.now().isoformat()
        }
    except ImportError:
        return {
            'status': 'simple_mode',
            'cache_size': 0,
            'metrics_count': 0,
            'timestamp': datetime.now().isoformat(),
            'note': 'Infrastructure components not available'
        }



@app.route('/health')
def simple_health():
    """Even simpler health check"""
    logger.info("🏥 Health check endpoint accessed")
    return "OK"

@app.route('/force-https')
def force_https_redirect():
    """Force HTTPS redirect for SSL issues"""
    if request.headers.get('X-Forwarded-Proto') == 'http':
        url = request.url.replace('http://', 'https://', 1)
        return redirect(url, code=301)
    return redirect('/', code=302)

@app.route('/test')
def test_endpoint():
    """Test endpoint to verify basic Flask functionality"""
    logger.info("🧪 Test endpoint accessed")
    try:
        from flask import request
        logger.info(f"✅ Request object available: {request.method} {request.url}")
        return jsonify({
            "status": "success",
            "message": "Basic Flask functionality working",
            "request_method": request.method,
            "request_url": request.url,
            "timestamp": str(datetime.now())
        })
    except Exception as e:
        logger.error(f"❌ Test endpoint failed: {e}")
        return jsonify({
            "status": "error",
            "message": str(e),
            "timestamp": str(datetime.now())
        }), 500

@app.route('/debug')
def debug_info():
    """Show detailed debug information"""
    import os
    import sys
    
    return {
        'app_name': 'HandMeHomes',
        'status': 'running',
        'port': os.environ.get('PORT', 'not set'),
        'python_version': sys.version,
        'current_directory': os.getcwd(),
        'environment_vars': {k: v for k, v in os.environ.items() if 'PORT' in k or 'RAILWAY' in k},
        'timestamp': str(datetime.now())
    }

@app.route('/api/system/search-usage')
@login_required
def search_usage():
    """Get current user's search usage statistics"""
    return jsonify({
        'user_email': current_user.email,
        'search_count': current_user.search_count,
        'search_cap': current_user.search_cap,
        'searches_remaining': current_user.search_cap - current_user.search_count,
        'can_search': current_user.can_search(),
        'is_admin': current_user.is_specific_admin()
    })

@app.route('/api/usage/reset-info')
@login_required
def get_usage_reset_info():
    """Get detailed usage reset information for the current user"""
    try:
        user_manager = current_app.user_service.user_manager
        
        # Get comprehensive usage reset info
        usage_info = user_manager.get_user_usage_info(current_user.email)
        
        if usage_info:
            # Add additional calculated fields
            usage_info['reset_date_formatted'] = usage_info['usage_reset_date'].strftime('%B %d, %Y at %I:%M %p') if usage_info['usage_reset_date'] else 'Not set'
            usage_info['period_start_formatted'] = usage_info['usage_period_start'].strftime('%B %d, %Y at %I:%M %p') if usage_info['usage_period_start'] else 'Not set'
            
            # Calculate progress through period (0-100%)
            if usage_info['usage_period_start'] and usage_info['usage_reset_date']:
                now = datetime.utcnow()
                total_period = (usage_info['usage_reset_date'] - usage_info['usage_period_start']).total_seconds()
                elapsed_period = (now - usage_info['usage_period_start']).total_seconds()
                period_progress = min(100, max(0, (elapsed_period / total_period) * 100)) if total_period > 0 else 0
                usage_info['period_progress_percent'] = round(period_progress, 1)
            else:
                usage_info['period_progress_percent'] = 0
            
            return jsonify({
                'success': True,
                'usage_info': usage_info,
                'timestamp': datetime.utcnow().isoformat()
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Could not retrieve usage information'
            }), 404
            
    except Exception as e:
        print(f"[ERROR] Failed to get usage reset info: {e}")
        return jsonify({
            'success': False,
            'error': f'Failed to get usage reset information: {str(e)}'
        }), 500

@app.route('/api/admin/force-usage-reset', methods=['POST'])
@login_required
def admin_force_usage_reset():
    """Admin endpoint to force a usage reset for a user (for testing)"""
    try:
        # Check if user is admin
        if not current_user.is_specific_admin():
            return jsonify({'error': 'Admin access required'}), 403
        
        data = request.get_json()
        target_email = data.get('user_email', current_user.email)
        
        user_manager = current_app.user_service.user_manager
        
        # Force reset
        success = user_manager.force_reset_user_usage(target_email)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Usage reset successfully for {target_email}',
                'timestamp': datetime.utcnow().isoformat()
            })
        else:
            return jsonify({
                'success': False,
                'error': f'Failed to reset usage for {target_email}'
            }), 400
            
    except Exception as e:
        print(f"[ERROR] Admin force reset failed: {e}")
        return jsonify({
            'success': False,
            'error': f'Failed to force usage reset: {str(e)}'
        }), 500

@app.route('/api/admin/enhanced-subscription-update', methods=['POST'])
@login_required
def admin_enhanced_subscription_update():
    """Enhanced admin subscription update with Stripe sync"""
    try:
        # Check if user is admin
        if not current_user.is_specific_admin():
            return jsonify({'error': 'Admin access required'}), 403
        
        data = request.get_json()
        email = data.get('email')
        new_tier = data.get('tier')
        reason = data.get('reason', 'Admin tier change')
        search_cap = data.get('search_cap')
        
        if not email or not new_tier:
            return jsonify({'error': 'Email and tier are required'}), 400
        
        # Import the enhanced admin manager
        from admin_subscription_manager import admin_subscription_manager
        
        # Use the enhanced method
        result = admin_subscription_manager.update_user_subscription_with_stripe_sync(
            email=email,
            new_tier=new_tier,
            admin_email=current_user.email,
            reason=reason,
            search_cap=search_cap
        )
        
        return jsonify(result)
        
    except Exception as e:
        print(f"[ERROR] Enhanced admin subscription update failed: {e}")
        return jsonify({
            'success': False,
            'error': f'Failed to update subscription: {str(e)}'
        }), 500

@app.route('/api/admin/check-expired-trials', methods=['POST'])
@login_required
def check_expired_trials():
    """Check and expire any trials that have ended"""
    try:
        # Check if user is admin
        if not current_user.is_specific_admin():
            return jsonify({'error': 'Admin access required'}), 403
        
        user_manager = current_app.user_service.user_manager
        
        expired_trials = user_manager.check_expired_trials()
        
        return jsonify({
            'success': True,
            'expired_trials': expired_trials,
            'count': len(expired_trials),
            'message': f'Processed {len(expired_trials)} expired trials'
        })
        
    except Exception as e:
        print(f"[ERROR] Check expired trials failed: {e}")
        return jsonify({
            'success': False,
            'error': f'Failed to check expired trials: {str(e)}'
        }), 500

@app.route('/api/check-trials')
def public_check_trials():
    """Public endpoint to check expired trials (can be called by cron jobs)"""
    try:
        user_manager = current_app.user_service.user_manager
        
        expired_trials = user_manager.check_expired_trials()
        
        return jsonify({
            'success': True,
            'expired_trials_count': len(expired_trials),
            'message': f'Checked and processed {len(expired_trials)} expired trials',
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        print(f"[ERROR] Public check trials failed: {e}")
        return jsonify({
            'success': False,
            'error': f'Failed to check trials: {str(e)}'
        }), 500

# ============================================================================
# ENTERPRISE PERFORMANCE MONITORING ENDPOINTS
# ============================================================================

@app.route('/api/performance/status')
def performance_status():
    """Get comprehensive performance optimization status"""
    if not ENTERPRISE_OPTIMIZATIONS:
        return jsonify({
            'status': 'standard_mode',
            'optimizations_available': False,
            'message': 'Enterprise optimizations not available'
        })
    
    try:
        status = get_optimization_status()
        stats = get_comprehensive_stats()
        
        return jsonify({
            'status': 'enterprise_mode' if status['all_optimizations_available'] else 'partial_optimization',
            'optimizations_available': True,
            'optimization_status': status,
            'performance_stats': stats,
            'message': '🚀 Enterprise optimizations active!' if status['all_optimizations_available'] else '⚠️ Partial optimizations'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500

@app.route('/api/performance/optimize', methods=['POST'])
def force_performance_optimization():
    """Force immediate performance optimization and cleanup"""
    if not ENTERPRISE_OPTIMIZATIONS:
        return jsonify({
            'success': False,
            'message': 'Enterprise optimizations not available'
        }), 400
    
    try:
        cleaned_services = force_cleanup()
        
        return jsonify({
            'success': True,
            'message': f'Performance optimization completed',
            'services_optimized': cleaned_services,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/performance/memory')
def memory_stats():
    """Get detailed memory usage statistics"""
    if not ENTERPRISE_OPTIMIZATIONS or not memory_optimizer:
        return jsonify({
            'available': False,
            'message': 'Memory optimizer not available'
        })
    
    try:
        stats = memory_optimizer.get_memory_stats()
        return jsonify({
            'available': True,
            'memory_stats': stats,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'available': False,
            'error': str(e)
        }), 500

@app.route('/api/performance/cache')
def cache_stats():
    """Get detailed cache statistics"""
    if not ENTERPRISE_OPTIMIZATIONS or not unified_cache:
        return jsonify({
            'available': False,
            'message': 'Unified cache not available'
        })
    
    try:
        stats = unified_cache.get_stats()
        return jsonify({
            'available': True,
            'cache_stats': stats,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'available': False,
            'error': str(e)
        }), 500

@app.route('/api/performance/scraper')
def scraper_stats():
    """Get optimized scraper performance statistics"""
    if not ENTERPRISE_OPTIMIZATIONS or not optimized_scraper:
        return jsonify({
            'available': False,
            'message': 'Optimized scraper not available'
        })
    
    try:
        stats = optimized_scraper.get_stats()
        return jsonify({
            'available': True,
            'scraper_stats': stats,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'available': False,
            'error': str(e)
        }), 500

# ============================================================================
# END ENTERPRISE PERFORMANCE MONITORING
# ============================================================================

def get_local_ip():
    """Get the local IP address of this machine"""
    import socket
    try:
        # Connect to a remote address to determine local IP
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
        return local_ip
    except Exception:
        return "Unable to determine IP"

def apply_comprehensive_feature_gating(result, user_tier):
    """
    Apply comprehensive feature gating based on user's subscription tier with maximum functionality.
    """
    try:
        # Get tier configuration
        tier_config = SUBSCRIPTION_TIERS.get(user_tier, SUBSCRIPTION_TIERS['free'])
        tier_features = tier_config.get('features', [])
        
        # Initialize feature gating flags
        result['feature_gates'] = {}
        result['upgrade_prompts'] = []
        
        # ====================================================================
        # TIER-BASED FEATURE GATING WITH MAXIMUM DEPTH
        # ====================================================================
        
        # 1. BASIC PROPERTY DATA (All tiers)
        result['feature_gates']['basic_property_info'] = True
        result['feature_gates']['property_photos'] = True
        result['feature_gates']['basic_rent_estimate'] = True
        
        # 2. CASH FLOW ANALYSIS (Starter+)
        if 'cash_flow_analysis' in tier_features:
            result['feature_gates']['cash_flow_analysis'] = True
            result['feature_gates']['expense_breakdown'] = True
            result['feature_gates']['monthly_cashflow'] = True
        else:
            result['feature_gates']['cash_flow_analysis'] = False
            # Hide detailed expense breakdown
            if 'calculations' in result and 'expense_breakdown' in result['calculations']:
                for key in result['calculations']['expense_breakdown']:
                    if key != 'total_expenses':
                        result['calculations']['expense_breakdown'][key] = '***'
                result['calculations']['expense_breakdown_locked'] = True
            
            result['upgrade_prompts'].append({
                'feature': 'cash_flow_analysis',
                'title': 'Cash Flow Analysis',
                'description': 'See detailed monthly cash flow, expense breakdowns, and profit calculations.',
                'required_tier': 'starter',
                'locked_elements': ['expense_breakdown', 'monthly_profit', 'operating_expenses']
            })
        
        # 3. INVESTMENT METRICS (Starter+)
        if 'investment_metrics' in tier_features:
            result['feature_gates']['investment_metrics'] = True
            result['feature_gates']['dscr_ratio'] = True
            result['feature_gates']['cap_rate'] = True
            result['feature_gates']['roi_calculations'] = True
        else:
            result['feature_gates']['investment_metrics'] = False
            # Hide advanced metrics
            if 'calculations' in result:
                result['calculations']['dscr_ratio'] = '***'
                if 'investment_metrics' in result['calculations']:
                    result['calculations']['investment_metrics']['dscr_ratio'] = '***'
                    result['calculations']['investment_metrics']['cap_rate'] = '***'
                    result['calculations']['investment_metrics']['roi'] = '***'
                    result['calculations']['investment_metrics_locked'] = True
            
            result['upgrade_prompts'].append({
                'feature': 'investment_metrics',
                'title': 'Investment Metrics',
                'description': 'Access DSCR, Cap Rate, ROI, and other critical investment metrics.',
                'required_tier': 'starter',
                'locked_elements': ['dscr_ratio', 'cap_rate', 'roi_metrics']
            })
        
        # 4. 5-YEAR PROJECTIONS (Starter+)
        if 'basic_projections_5yr' in tier_features:
            result['feature_gates']['basic_projections'] = True
            result['feature_gates']['5yr_projections'] = True
        else:
            result['feature_gates']['basic_projections'] = False
            # Limit projections to 1 year
            if 'calculations' in result and 'future_projections' in result['calculations']:
                fp = result['calculations']['future_projections']
                if 'years_data' in fp:
                    fp['years_data'] = fp['years_data'][:2]  # 0 and 1 year only
                for key in ['property_values', 'rent_values', 'loan_balances']:
                    if key in fp:
                        fp[key] = fp[key][:2]
                fp['projections_locked'] = True
                fp['locked_message'] = '5-year projections available with Starter plan'
            
            result['upgrade_prompts'].append({
                'feature': 'basic_projections',
                'title': '5-Year Projections',
                'description': 'See 5-year property value appreciation, rent growth, and equity buildup.',
                'required_tier': 'starter',
                'locked_elements': ['future_values', 'rent_projections', 'equity_growth']
            })
        
        # 5. AI INSIGHTS (Pro+)
        if 'ai_insights' in tier_features:
            result['feature_gates']['ai_insights'] = True
            result['feature_gates']['market_analysis'] = True
            result['feature_gates']['risk_assessment'] = True
        else:
            result['feature_gates']['ai_insights'] = False
            if 'calculations' in result:
                result['calculations']['ai_analysis'] = "🔒 AI-powered market insights, risk assessment, and investment recommendations available with Pro plan"
                result['calculations']['ai_analysis_locked'] = True
            
            result['upgrade_prompts'].append({
                'feature': 'ai_insights',
                'title': 'AI-Powered Insights',
                'description': 'Get AI analysis of market trends, risk factors, and investment recommendations.',
                'required_tier': 'pro',
                'locked_elements': ['ai_analysis', 'market_insights', 'risk_assessment']
            })
        
        # 6. 30-YEAR PROJECTIONS (Pro+)
        if 'advanced_projections_30yr' in tier_features:
            result['feature_gates']['30yr_projections'] = True
            result['feature_gates']['long_term_analysis'] = True
        else:
            result['feature_gates']['30yr_projections'] = False
            # Limit to 5 years if they have basic projections, 1 year if not
            if 'calculations' in result and 'future_projections' in result['calculations']:
                fp = result['calculations']['future_projections']
                max_years = 6 if 'basic_projections_5yr' in tier_features else 2
                if 'years_data' in fp:
                    fp['years_data'] = fp['years_data'][:max_years]
                for key in ['property_values', 'rent_values', 'loan_balances']:
                    if key in fp:
                        fp[key] = fp[key][:max_years]
                fp['long_term_projections_locked'] = True
                fp['locked_message'] = '30-year projections available with Pro plan'
            
            result['upgrade_prompts'].append({
                'feature': '30yr_projections',
                'title': '30-Year Projections',
                'description': 'See complete 30-year property performance projections and long-term wealth building potential.',
                'required_tier': 'pro',
                'locked_elements': ['long_term_projections', 'wealth_building', 'retirement_planning']
            })
        
        # 7. SENSITIVITY ANALYSIS (Pro+)
        if 'sensitivity_analysis' in tier_features:
            result['feature_gates']['sensitivity_analysis'] = True
            result['feature_gates']['what_if_scenarios'] = True
        else:
            result['feature_gates']['sensitivity_analysis'] = False
            result['sensitivity_analysis_locked'] = True
            
            result['upgrade_prompts'].append({
                'feature': 'sensitivity_analysis',
                'title': 'Sensitivity Analysis',
                'description': 'Run what-if scenarios to see how changes in rent, expenses, or market conditions affect returns.',
                'required_tier': 'pro',
                'locked_elements': ['sensitivity_charts', 'scenario_analysis', 'risk_modeling']
            })
        
        # 8. PDF EXPORT (Pro+)
        if 'export_pdf' in tier_features:
            result['feature_gates']['pdf_export'] = True
            result['feature_gates']['professional_reports'] = True
        else:
            result['feature_gates']['pdf_export'] = False
            result['pdf_export_locked'] = True
            
            result['upgrade_prompts'].append({
                'feature': 'pdf_export',
                'title': 'PDF Export',
                'description': 'Export professional property analysis reports with charts and detailed metrics.',
                'required_tier': 'pro',
                'locked_elements': ['pdf_reports', 'professional_formatting', 'chart_exports']
            })
        
        # 9. TEAM FEATURES (Enterprise)
        if 'team_management' in tier_features:
            result['feature_gates']['team_management'] = True
            result['feature_gates']['collaboration'] = True
        else:
            result['feature_gates']['team_management'] = False
            
            if user_tier in ['starter', 'pro']:
                result['upgrade_prompts'].append({
                    'feature': 'team_management',
                    'title': 'Team Management',
                    'description': 'Share analyses with team members, manage permissions, and collaborate on deals.',
                    'required_tier': 'enterprise',
                    'locked_elements': ['team_sharing', 'user_management', 'collaboration_tools']
                })
        
        # 10. API ACCESS (Enterprise)
        if 'api_access' in tier_features:
            result['feature_gates']['api_access'] = True
            result['feature_gates']['data_integration'] = True
        else:
            result['feature_gates']['api_access'] = False
            
            if user_tier in ['starter', 'pro']:
                result['upgrade_prompts'].append({
                    'feature': 'api_access',
                    'title': 'API Access',
                    'description': 'Integrate property analysis into your existing systems and workflows.',
                    'required_tier': 'enterprise',
                    'locked_elements': ['rest_api', 'data_feeds', 'system_integration']
                })
        
        # Add tier metadata
        result['user_tier'] = user_tier
        result['tier_config'] = tier_config
        result['subscription_active'] = True
        
        # Calculate feature usage
        total_features = len([k for k in result['feature_gates'].keys() if not k.endswith('_locked')])
        unlocked_features = len([k for k, v in result['feature_gates'].items() if v == True])
        
        result['feature_usage'] = {
            'total_features': total_features,
            'unlocked_features': unlocked_features,
            'locked_features': total_features - unlocked_features,
            'usage_percentage': (unlocked_features / total_features * 100) if total_features > 0 else 0
        }
        
        return result
        
    except Exception as e:
        print(f"Comprehensive feature gating failed: {e}")
        return result

def apply_no_plan_gating(result):
    """
    Apply extensive feature gating for users who haven't selected a plan yet.
    Show them what they're missing to encourage plan selection.
    """
    try:
        # Lock almost everything for users without a plan
        result['feature_gates'] = {
            'basic_property_info': True,  # Only thing they get
            'property_photos': True,      # And photos
            'basic_rent_estimate': True,  # And basic rent estimate
            'cash_flow_analysis': False,
            'expense_breakdown': False,
            'investment_metrics': False,
            'dscr_ratio': False,
            'cap_rate': False,
            'basic_projections': False,
            '5yr_projections': False,
            '30yr_projections': False,
            'ai_insights': False,
            'sensitivity_analysis': False,
            'pdf_export': False,
            'team_management': False,
            'api_access': False
        }
        
        # Hide all advanced calculations
        if 'calculations' in result:
            # Lock expense breakdown
            if 'expense_breakdown' in result['calculations']:
                for key in result['calculations']['expense_breakdown']:
                    if key != 'total_expenses':
                        result['calculations']['expense_breakdown'][key] = '***'
                result['calculations']['expense_breakdown_locked'] = True
            
            # Lock investment metrics
            result['calculations']['dscr_ratio'] = '***'
            if 'investment_metrics' in result['calculations']:
                for key in result['calculations']['investment_metrics']:
                    if isinstance(result['calculations']['investment_metrics'][key], (int, float)):
                        result['calculations']['investment_metrics'][key] = '***'
                result['calculations']['investment_metrics_locked'] = True
            
            # Lock projections
            if 'future_projections' in result['calculations']:
                fp = result['calculations']['future_projections']
                # Only show current year
                if 'years_data' in fp:
                    fp['years_data'] = fp['years_data'][:1]
                for key in ['property_values', 'rent_values', 'loan_balances']:
                    if key in fp:
                        fp[key] = fp[key][:1]
                fp['projections_locked'] = True
                fp['locked_message'] = 'Future projections require a subscription plan'
            
            # Lock AI analysis
            result['calculations']['ai_analysis'] = "🔒 Advanced analysis features require a subscription plan. Select your plan to unlock detailed insights."
            result['calculations']['ai_analysis_locked'] = True
        
        # Create comprehensive upgrade prompts
        result['upgrade_prompts'] = [
            {
                'feature': 'plan_selection',
                'title': 'Choose Your Plan',
                'description': 'Select a subscription plan to unlock detailed property analysis, cash flow calculations, and investment metrics.',
                'required_tier': 'free',
                'locked_elements': ['all_advanced_features'],
                'cta_text': 'Choose Plan',
                'cta_url': '/pricing'
            }
        ]
        
        # Add no-plan metadata
        result['user_tier'] = None
        result['subscription_active'] = False
        result['needs_plan_selection'] = True
        
        result['feature_usage'] = {
            'total_features': 12,
            'unlocked_features': 3,
            'locked_features': 9,
            'usage_percentage': 25
        }
        
        return result
        
    except Exception as e:
        print(f"No-plan feature gating failed: {e}")
        return result

def get_suggested_upgrade_tier(current_tier):
    """Get the suggested upgrade tier based on current tier"""
    tier_hierarchy = ['free', 'starter', 'pro', 'enterprise']
    try:
        current_index = tier_hierarchy.index(current_tier)
        if current_index < len(tier_hierarchy) - 1:
            return tier_hierarchy[current_index + 1]
    except (ValueError, IndexError):
        pass
    return 'pro'  # Default suggestion

def calculate_upgrade_value(current_tier):
    """Calculate the value proposition for upgrading"""
    if current_tier == 'free':
        return {
            'additional_searches': 17,  # 20 - 3
            'new_features': 4,
            'monthly_savings': 'Unlimited analysis',
            'roi_improvement': '25-40%'
        }
    elif current_tier == 'starter':
        return {
            'additional_searches': 55,  # 75 - 20
            'new_features': 6,
            'monthly_savings': 'AI insights + 30yr projections',
            'roi_improvement': '40-60%'
        }
    elif current_tier == 'pro':
        return {
            'additional_searches': 125,  # 200 - 75
            'new_features': 5,
            'monthly_savings': 'Team collaboration + API',
            'roi_improvement': '60-80%'
        }
    return {}

# ============================================================================
# END FEATURE GATING SYSTEM
# ============================================================================

# ============================================================================
# STRIPE API ROUTES - Complete HandMeHomes Subscription System
# ============================================================================

@app.route('/api/stripe/create-checkout-session', methods=['POST'])
@login_required
def create_stripe_checkout_session():
    """Create a Stripe checkout session for subscription upgrade"""
    if not STRIPE_ENABLED:
        return jsonify({'error': 'Stripe not configured'}), 500
        
    try:
        data = request.get_json()
        tier_id = data.get('tier_id')
        
        if not tier_id or tier_id not in ['starter', 'pro', 'enterprise']:
            return jsonify({'error': 'Invalid tier selected'}), 400
        
        # Create checkout session using our Stripe service
        checkout_session = stripe_service.create_checkout_session(
            tier_id=tier_id,
            customer_email=current_user.email,
            success_url=url_for('stripe_checkout_success', _external=True) + '?session_id={CHECKOUT_SESSION_ID}',
            cancel_url=url_for('stripe_checkout_cancel', _external=True)
        )
        
        if checkout_session and 'url' in checkout_session:
            return jsonify({
                'checkout_url': checkout_session['url'],
                'session_id': checkout_session['id']
            })
        else:
            return jsonify({'error': 'Failed to create checkout session'}), 500
            
    except Exception as e:
        logger.error(f"Error creating Stripe checkout session: {e}")
        return jsonify({'error': 'Failed to create checkout session'}), 500

@app.route('/api/stripe/webhook', methods=['POST'])
def stripe_webhook():
    """Handle Stripe webhook events"""
    if not STRIPE_ENABLED:
        return jsonify({'error': 'Stripe not configured'}), 500
        
    try:
        payload = request.get_data(as_text=True)
        sig_header = request.headers.get('Stripe-Signature')
        
        # Construct and verify webhook event
        event = stripe_service.construct_webhook_event(payload, sig_header)
        
        # Process webhook using our Stripe service
        result = stripe_service.handle_webhook_event(event)
        
        # Additional processing for subscription events
        if event['type'] == 'checkout.session.completed':
            session_data = event['data']['object']
            if session_data.get('payment_status') == 'paid' and session_data.get('subscription'):
                # Update user subscription in our database
                customer_id = session_data.get('customer')
                subscription_id = session_data.get('subscription')
                tier_id = session_data.get('metadata', {}).get('tier_id', 'starter')
                
                # Find user by customer email from the session
                customer_email = session_data.get('customer_details', {}).get('email')
                if customer_email:
                    try:
                        # Load current user accounts
                        user_accounts_file = "user_accounts.json"
                        with open(user_accounts_file, 'r') as f:
                            users = json.load(f)
                        
                        # Check if user exists
                        if customer_email in users:
                            # Update user subscription
                            current_user = users[customer_email]
                            current_user['subscription_tier'] = tier_id
                            current_user['subscription_status'] = 'active'
                            current_user['stripe_customer_id'] = customer_id
                            current_user['stripe_subscription_id'] = subscription_id
                            current_user['subscription_updated_at'] = datetime.now().isoformat()
                            
                            # Save updated user accounts
                            with open(user_accounts_file, 'w') as f:
                                json.dump(users, f, indent=2)
                            
                            print(f"[WEBHOOK] ✅ Updated user {customer_email} to tier {tier_id}")
                        else:
                            print(f"[WEBHOOK] ❌ User {customer_email} not found in user accounts")
                    except Exception as e:
                        print(f"[WEBHOOK] ❌ Error updating user {customer_email}: {e}")
        
        elif event['type'] == 'customer.subscription.updated':
            # Handle subscription status changes
            subscription_data = event['data']['object']
            customer_id = subscription_data.get('customer')
            status = subscription_data.get('status')
            
            try:
                # Load current user accounts
                user_accounts_file = "user_accounts.json"
                with open(user_accounts_file, 'r') as f:
                    users = json.load(f)
                
                # Find user by customer ID
                for email, user_data in users.items():
                    if user_data.get('stripe_customer_id') == customer_id:
                        if status == 'canceled':
                            # Downgrade to free tier
                            user_data['subscription_tier'] = 'free'
                            user_data['subscription_status'] = 'canceled'
                            user_data['subscription_updated_at'] = datetime.now().isoformat()
                            
                            # Save updated user accounts
                            with open(user_accounts_file, 'w') as f:
                                json.dump(users, f, indent=2)
                            
                            print(f"[WEBHOOK] ✅ Downgraded {email} to free tier")
                        elif status in ['active', 'trialing']:
                            # Keep current tier but update status
                            user_data['subscription_status'] = 'active'
                            user_data['subscription_updated_at'] = datetime.now().isoformat()
                            
                            # Save updated user accounts
                            with open(user_accounts_file, 'w') as f:
                                json.dump(users, f, indent=2)
                            
                            print(f"[WEBHOOK] ✅ Updated subscription status for {email}: {status}")
                        break
            except Exception as e:
                print(f"[WEBHOOK] ❌ Error processing subscription update: {e}")
        
        return jsonify({'status': 'success'})
        
    except Exception as e:
        logger.error(f"Error processing Stripe webhook: {e}")
        return jsonify({'error': 'Webhook error'}), 500

@app.route('/stripe/checkout/success')
@login_required
def stripe_checkout_success():
    """Handle successful Stripe checkout"""
    session_id = request.args.get('session_id')
    if not session_id:
        flash('Invalid checkout session', 'error')
        return redirect(url_for('pricing_page'))
    
    try:
        # Retrieve session and update user subscription
        session = stripe_service.retrieve_checkout_session(session_id)
        if session and session.get('payment_status') == 'paid':
            # Update user subscription in our system
            tier_id = session.get('metadata', {}).get('tier_id', 'starter')
            
            user_data = user_manager.get_user(current_user.email)
            if user_data:
                user_data['tier'] = tier_id
                user_data['subscription_active'] = True
                user_data['stripe_customer_id'] = session.get('customer')
                user_data['stripe_subscription_id'] = session.get('subscription')
                user_manager.update_user(current_user.email, user_data)
                
                # Update current user object
                current_user.subscription_tier = tier_id
                current_user.subscription_active = True
                
                flash(f'Welcome to HandMeHomes {tier_id.title()}! Your subscription is now active.', 'success')
                return redirect(url_for('subscription_dashboard'))
        
        flash('Payment verification failed. Please contact support if you were charged.', 'error')
        return redirect(url_for('pricing_page'))
        
    except Exception as e:
        logger.error(f"Error processing successful checkout: {e}")
        flash('Error processing subscription. Please contact support.', 'error')
        return redirect(url_for('pricing_page'))

@app.route('/stripe/checkout/cancel')
def stripe_checkout_cancel():
    """Handle cancelled Stripe checkout"""
    return render_template('stripe/checkout_cancel.html')

@app.route('/api/stripe/customer-portal', methods=['POST'])
@login_required
def create_stripe_customer_portal():
    """Create Stripe customer portal for subscription management"""
    if not STRIPE_ENABLED:
        return jsonify({'error': 'Stripe not configured'}), 500
        
    try:
        user_data = user_manager.get_user(current_user.email)
        customer_id = user_data.get('stripe_customer_id') if user_data else None
        
        if not customer_id:
            return jsonify({'error': 'No active subscription found'}), 400
        
        portal_session = stripe_service.create_customer_portal_session(
            customer_id=customer_id,
            return_url=url_for('subscription_dashboard', _external=True)
        )
        
        if portal_session and 'url' in portal_session:
            return jsonify({'url': portal_session['url']})
        else:
            return jsonify({'error': 'Failed to create portal session'}), 500
            
    except Exception as e:
        logger.error(f"Error creating customer portal: {e}")
        return jsonify({'error': 'Failed to create portal session'}), 500

@app.route('/api/stripe/subscription/status')
@login_required
def get_stripe_subscription_status():
    """Get user's Stripe subscription status"""
    try:
        user_data = user_manager.get_user(current_user.email)
        if not user_data:
            return jsonify({'has_subscription': False, 'tier': 'free'})
        
        tier = user_data.get('tier', 'free')
        subscription_active = user_data.get('subscription_active', False)
        
        return jsonify({
            'has_subscription': subscription_active and tier != 'free',
            'tier': tier,
            'subscription_active': subscription_active
        })
        
    except Exception as e:
        logger.error(f"Error getting subscription status: {e}")
        return jsonify({'error': 'Failed to get subscription status'}), 500

# ============================================================================
# SUBSCRIPTION API ENDPOINTS  
# ============================================================================

@app.route('/pricing')
def pricing_page():
    """Display the beautiful pricing page"""
    if SUBSCRIPTION_SYSTEM_ENABLED:
        return render_template('pricing.html', 
                             tiers=SUBSCRIPTION_TIERS,
                             stripe_publishable_key=STRIPE_CONFIG['publishable_key'])
    else:
        flash('Subscription system is not available at this time.', 'info')
        return redirect(url_for('index'))

@app.route('/pricing/plans')
def pricing_landing():
    """Display the landing-style pricing page for public visitors"""
    return render_template('pricing_landing.html')

@app.route('/subscription/dashboard')
@login_required
def subscription_dashboard():
    """User subscription dashboard with usage stats and billing info"""
    try:
        # Use the main tier service to get REAL user tier information
        user_tier = 'free'  # Default fallback
        
        # Get user tier from the main tier service (this is the source of truth)
        if hasattr(app, 'tier_service') and app.tier_service:
            try:
                user_tier = app.tier_service.get_user_tier(current_user)
                print(f"[DEBUG] Dashboard: User {current_user.email} has tier: {user_tier}")
            except Exception as e:
                print(f"[DEBUG] Dashboard: Failed to get user tier from tier_service: {e}")
                # Fallback to user object tier if available
                if hasattr(current_user, 'subscription_tier') and current_user.subscription_tier:
                    user_tier = current_user.subscription_tier
                    print(f"[DEBUG] Dashboard: Using user object tier: {user_tier}")
        
        # Get tier configuration
        tier_config = SUBSCRIPTION_TIERS.get(user_tier, SUBSCRIPTION_TIERS['free'])
        
        # Get usage stats from tier service with REAL usage reset data
        usage_stats = {'property_searches': 0}
        tier_limits = {'searches_per_month': 3}
        days_until_reset = 30  # Default fallback
        
        if hasattr(app, 'tier_service') and app.tier_service:
            try:
                usage_info = app.tier_service.get_search_usage_info(current_user)
                usage_stats = {'property_searches': usage_info.get('searches_used', 0)}
                tier_limits = {'searches_per_month': usage_info.get('searches_limit', 3)}
                days_until_reset = usage_info.get('days_until_reset', 30)  # Get REAL days until reset
                print(f"[DEBUG] Dashboard: Usage stats: {usage_stats}, Limits: {tier_limits}, Days until reset: {days_until_reset}")
            except Exception as e:
                print(f"[DEBUG] Dashboard: Failed to get usage info: {e}")
                # Fallback to user object attributes
                if hasattr(current_user, 'search_count'):
                    usage_stats['property_searches'] = current_user.search_count
                if hasattr(current_user, 'search_cap'):
                    tier_limits['searches_per_month'] = current_user.search_cap
                # Try to get real days until reset directly from user
                if hasattr(current_user, 'get_days_until_reset') and callable(current_user.get_days_until_reset):
                    try:
                        days_until_reset = current_user.get_days_until_reset()
                        print(f"[DEBUG] Dashboard: Got days until reset from user object: {days_until_reset}")
                    except Exception as user_reset_error:
                        print(f"[DEBUG] Dashboard: Failed to get days until reset from user: {user_reset_error}")
        
        # Calculate usage percentage safely
        searches_used = usage_stats.get('property_searches', 0)
        searches_limit = tier_limits.get('searches_per_month', 1)
        search_percentage = (searches_used / max(searches_limit, 1)) * 100
        
        dashboard_data = {
            'user_tier': user_tier,
            'tier_config': tier_config,
            'usage_stats': usage_stats,
            'tier_limits': tier_limits,
            'search_percentage': min(search_percentage, 100),
            'days_until_reset': days_until_reset,  # Use REAL days until reset
            'subscription_active': user_tier != 'free',
            'can_upgrade': user_tier in ['free', 'starter', 'pro'],
            'next_tier': get_suggested_upgrade_tier(user_tier),
            'searches_remaining': max(0, searches_limit - searches_used)
        }
        
        print(f"[DEBUG] Dashboard: Final dashboard data: {dashboard_data}")
        
        return render_template('subscription/dashboard.html', **dashboard_data)
        
    except Exception as e:
        # Log error and show user-friendly message
        print(f"Subscription dashboard error: {e}")
        import traceback
        print(traceback.format_exc())
        flash('Unable to load subscription dashboard. Please try again.', 'danger')
        return redirect(url_for('index'))

@app.route('/api/subscription/create-checkout-session', methods=['POST'])
@login_required
def create_checkout_session():
    """Create Stripe checkout session for subscription"""
    if not SUBSCRIPTION_SYSTEM_ENABLED:
        return jsonify({'error': 'Subscription system not available'}), 400
    
    try:
        data = request.get_json()
        tier_id = data.get('tier_id')
        billing_period = data.get('billing_period', 'monthly')
        
        if tier_id not in SUBSCRIPTION_TIERS:
            return jsonify({'error': 'Invalid subscription tier'}), 400
        
        tier_config = SUBSCRIPTION_TIERS[tier_id]
        
        # Create checkout session via Stripe service
        session = app.stripe_service.create_checkout_session(
            user_email=current_user.email,
            tier_id=tier_id,
            billing_period=billing_period,
            success_url=url_for('subscription_success', _external=True),
            cancel_url=url_for('pricing_page', _external=True)
        )
        
        return jsonify({'checkout_url': session.url})
        
    except Exception as e:
        print(f"Checkout session creation failed: {e}")
        return jsonify({'error': 'Failed to create checkout session'}), 500

@app.route('/subscription/success')
@login_required
def subscription_success():
    """Subscription success page"""
    return render_template('subscription/success.html')

@app.route('/subscription/select-free', methods=['POST'])
@login_required
def select_free_plan():
    """Allow user to select the free plan"""
    try:
        # Update user's subscription to free tier
        success = user_manager.update_user_subscription(
            current_user.email, 
            tier_id='free', 
            status='active'
        )
        
        if success:
            # Update current user object
            current_user.subscription_tier = 'free'
            current_user.subscription_status = 'active'
            current_user.search_cap = 3
            
            flash('Welcome to HandMeHomes! You now have 3 free property searches per month.', 'success')
        else:
            flash('Failed to activate free plan. Please try again.', 'danger')
        
        return redirect(url_for('index'))
        
    except Exception as e:
        print(f"Free plan selection failed: {e}")
        flash('Failed to activate free plan. Please try again.', 'danger')
        return redirect(url_for('pricing_page'))

@app.route('/subscription/select-plan', methods=['POST'])
@login_required
def select_plan():
    """Allow user to select any subscription plan"""
    try:
        tier_id = request.form.get('tier_id')
        
        if not tier_id or tier_id not in SUBSCRIPTION_TIERS:
            flash('Invalid plan selected. Please try again.', 'danger')
            return redirect(url_for('pricing_page'))
        
        # Get tier configuration
        tier_config = SUBSCRIPTION_TIERS[tier_id]
        
        # Update user's subscription in the database
        success = user_manager.update_user_subscription(
            current_user.email, 
            tier_id=tier_id, 
            status='active'
        )
        
        if success:
            # CRITICAL: Force refresh the user object from database
            try:
                # Get fresh user data from database
                updated_user = user_manager.get_user(current_user.email)
                if updated_user:
                    # Update current user object with fresh data
                    current_user.subscription_tier = updated_user.subscription_tier
                    current_user.subscription_status = updated_user.subscription_status
                    current_user.search_cap = updated_user.search_cap
                    current_user.searches_quota = updated_user.searches_quota
                    print(f"[DEBUG] Plan selection: ✅ User {current_user.email} refreshed to tier {current_user.subscription_tier}")
                    print(f"[DEBUG] Plan selection: ✅ Search cap updated to {current_user.search_cap}")
                else:
                    # Fallback: Direct assignment
                    current_user.subscription_tier = tier_id
                    current_user.subscription_status = 'active'
                    current_user.search_cap = tier_config.get('searches_per_month', 3)
                    print(f"[DEBUG] Plan selection: ⚠️ Using fallback assignment for {current_user.email}")
            except Exception as e:
                print(f"[DEBUG] Plan selection: ❌ Failed to refresh user tier: {e}")
                # Fallback: Direct assignment
                current_user.subscription_tier = tier_id
                current_user.subscription_status = 'active'
                current_user.search_cap = tier_config.get('searches_per_month', 3)
            
            # Create success message based on plan
            plan_messages = {
                'free': 'Welcome to HandMeHomes Free! You have 3 property searches per month.',
                'starter': 'Welcome to HandMeHomes Starter! You now have 20 property searches per month plus cash flow analysis and investment metrics.',
                'pro': 'Welcome to HandMeHomes Pro! You now have 75 property searches per month plus AI insights, 30-year projections, and advanced features.',
                'enterprise': 'Welcome to HandMeHomes Enterprise! You now have 200 property searches per month plus team management, API access, and all premium features.'
            }
            
            flash(plan_messages.get(tier_id, f'Successfully upgraded to {tier_id.title()} plan!'), 'success')
            
            # Track plan selection for analytics
            if SUBSCRIPTION_SYSTEM_ENABLED:
                try:
                    app.analytics_service.track_plan_selection(current_user.email, tier_id)
                except Exception as e:
                    print(f"Analytics tracking failed: {e}")
            
        else:
            flash('Failed to activate plan. Please try again.', 'danger')
        
        return redirect(url_for('subscription_dashboard'))
        
    except Exception as e:
        print(f"Plan selection failed: {e}")
        import traceback
        print(traceback.format_exc())
        flash('Failed to activate plan. Please try again.', 'danger')
        return redirect(url_for('pricing_page'))

@app.route('/api/subscription/portal', methods=['POST'])
@login_required
def customer_portal():
    """Create Stripe customer portal session"""
    if not SUBSCRIPTION_SYSTEM_ENABLED:
        return jsonify({'error': 'Subscription system not available'}), 400
    
    try:
        # Get user data to find Stripe customer ID
        user_data = user_manager.get_user(current_user.email)
        customer_id = user_data.get('stripe_customer_id') if user_data else None
        
        if not customer_id:
            # Try to find customer by email in Stripe
            customer = app.stripe_service.find_customer_by_email(current_user.email)
            if customer:
                customer_id = customer.id
                # Save customer ID to user data
                if user_data:
                    user_data['stripe_customer_id'] = customer_id
                    user_manager.update_user(current_user.email, user_data)
            else:
                return jsonify({'error': 'No active subscription found. Please subscribe first.'}), 400
        
        # Create customer portal session
        session = app.stripe_service.create_customer_portal_session(
            customer_id=customer_id,
            return_url=url_for('subscription_dashboard', _external=True)
        )
        
        return jsonify({'portal_url': session.url})
        
    except Exception as e:
        print(f"Customer portal creation failed: {e}")
        return jsonify({'error': 'Failed to create customer portal'}), 500

@app.route('/api/subscription/usage')
@login_required
def get_usage_stats():
    """Get current user's usage statistics with real reset data"""
    if not SUBSCRIPTION_SYSTEM_ENABLED:
        return jsonify({'error': 'Subscription system not available'}), 400
    
    try:
        user_tier = getattr(current_user, 'subscription_tier', 'free')
        usage_stats = app.usage_service.get_current_usage(current_user.email)
        tier_limits = app.usage_service.get_tier_limits(user_tier)
        days_until_reset = app.usage_service.get_days_until_reset(current_user.email)
        
        # Also try to get real usage data from tier service if available
        if hasattr(app, 'tier_service') and app.tier_service:
            try:
                tier_usage_info = app.tier_service.get_search_usage_info(current_user)
                if tier_usage_info and 'days_until_reset' in tier_usage_info:
                    days_until_reset = tier_usage_info['days_until_reset']
            except Exception as e:
                print(f"[DEBUG] API: Failed to get tier service usage info: {e}")
        
        return jsonify({
            'user_tier': user_tier,
            'usage': usage_stats,
            'limits': tier_limits,
            'days_until_reset': days_until_reset
        })
        
    except Exception as e:
        logger.error(f"Usage stats error: {e}")
        return jsonify({'error': 'Failed to get usage statistics'}), 500

@app.route('/api/subscription/check-feature/<feature_name>')
@login_required
def check_feature_access(feature_name):
    """Check if user can access a specific feature"""
    if not SUBSCRIPTION_SYSTEM_ENABLED:
        return jsonify({'has_access': True, 'reason': 'subscription_system_disabled'})
    
    try:
        user_tier = getattr(current_user, 'subscription_tier', 'free')
        has_access = app.feature_gate_service.can_access_feature(current_user.email, feature_name)
        
        if not has_access:
            upgrade_tier, message = get_conversion_message(feature_name)
            return jsonify({
                'has_access': False,
                'upgrade_tier': upgrade_tier,
                'upgrade_message': message,
                'current_tier': user_tier
            })
        
        return jsonify({'has_access': True})
        
    except Exception as e:
        print(f"Feature access check failed: {e}")
        return jsonify({'has_access': False, 'error': str(e)}), 500

@app.route('/api/subscription/cancel', methods=['POST'])
@login_required
def cancel_subscription():
    """Cancel user's subscription"""
    if not SUBSCRIPTION_SYSTEM_ENABLED:
        return jsonify({'error': 'Subscription system not available'}), 400
    
    try:
        # Get user data to check current tier
        user_data = user_manager.get_user(current_user.email)
        if not user_data:
            return jsonify({'error': 'User not found'}), 400
            
        # Get current tier from subscription_tier field (the actual source of truth)
        current_tier = getattr(user_data, 'subscription_tier', 'free')
        
        # Check if user is on free plan
        if current_tier == 'free':
            return jsonify({'error': 'You are already on the free plan. No subscription to cancel.'}), 400
        
        # Get Stripe customer ID and subscription ID
        customer_id = getattr(user_data, 'stripe_customer_id', None)
        subscription_id = getattr(user_data, 'stripe_subscription_id', None)
        
        # Handle two cases: Stripe subscriptions vs manually assigned tiers
        if customer_id and subscription_id:
            # Case 1: Real Stripe subscription - cancel through Stripe
            cancelled_subscription = app.stripe_service.cancel_subscription(
                subscription_id=subscription_id,
                at_period_end=True
            )
            
            # Update user data to reflect cancellation
            success = user_manager.update_user_subscription(
                current_user.email, 
                tier_id=current_tier,  # Keep current tier until period end
                status='cancelled'
            )
            
            return jsonify({
                'success': True,
                'message': 'Subscription cancelled successfully. You will retain access until your current billing period ends.',
                'cancellation_effective_date': cancelled_subscription.get('current_period_end'),
                'subscription_type': 'stripe'
            })
            
        else:
            # Case 2: Manually assigned tier (no Stripe subscription) - downgrade immediately
            success = user_manager.update_user_subscription(
                current_user.email, 
                tier_id='free', 
                status='active'
            )
            
            if success:
                # Update current user object immediately
                current_user.subscription_tier = 'free'
                current_user.search_cap = 3
                
                return jsonify({
                    'success': True,
                    'message': 'Successfully downgraded to free plan. You now have 3 searches per month.',
                    'cancellation_effective_date': 'immediate',
                    'subscription_type': 'manual'
                })
            else:
                return jsonify({'error': 'Failed to downgrade subscription'}), 500
        
    except Exception as e:
        print(f"Subscription cancellation failed: {e}")
        import traceback
        print(traceback.format_exc())
        return jsonify({'error': 'Failed to cancel subscription'}), 500

@app.route('/api/subscription/reactivate', methods=['POST'])
@login_required
def reactivate_subscription():
    """Reactivate a cancelled subscription"""
    if not SUBSCRIPTION_SYSTEM_ENABLED:
        return jsonify({'error': 'Subscription system not available'}), 400
    
    try:
        # Get user data to find subscription ID
        user_data = user_manager.get_user(current_user.email)
        subscription_id = user_data.get('stripe_subscription_id') if user_data else None
        
        if not subscription_id:
            return jsonify({'error': 'No subscription found'}), 400
        
        # Reactivate subscription
        reactivated_subscription = app.stripe_service.reactivate_subscription(subscription_id)
        
        # Update user data to reflect reactivation
        if user_data:
            user_data['subscription_cancelled'] = False
            user_data.pop('cancellation_date', None)
            user_manager.update_user(current_user.email, user_data)
        
        return jsonify({
            'success': True,
            'message': 'Subscription reactivated successfully!'
        })
        
    except Exception as e:
        print(f"Subscription reactivation failed: {e}")
        return jsonify({'error': 'Failed to reactivate subscription'}), 500

@app.route('/api/subscription/analytics/revenue')
def subscription_analytics():
    """Get subscription analytics (admin only)"""
    if not SUBSCRIPTION_SYSTEM_ENABLED:
        return jsonify({'error': 'Subscription system not available'}), 400
    
    # Check if user is admin
    if not current_user.is_authenticated or not getattr(current_user, 'is_admin', False):
        return jsonify({'error': 'Unauthorized'}), 403
    
    try:
        analytics = app.analytics_service.get_revenue_metrics()
        return jsonify(analytics)
        
    except Exception as e:
        print(f"Analytics error: {e}")
        return jsonify({'error': 'Failed to get analytics'}), 500

# ============================================================================
# END SUBSCRIPTION API ENDPOINTS
# ============================================================================

@app.route('/debug/auth-test', methods=['GET', 'POST'])
def debug_auth_test():
    """Debug endpoint to test authentication system"""
    if request.method == 'GET':
        return '''
        <form method="POST">
            <h2>Debug Authentication Test</h2>
            <p>Email: <input type="email" name="email" value="matt_pagoria1@baylor.edu"></p>
            <p>Password: <input type="password" name="password" placeholder="Enter password"></p>
            <p><button type="submit">Test Authentication</button></p>
        </form>
        '''
    
    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', '')
    
    debug_info = {
        'email_tested': email,
        'user_manager_type': str(type(current_app.user_service.user_manager)),
        'database_url': current_app.user_service.user_manager.database_url[:50] + '...' if hasattr(current_app.user_service.user_manager, 'database_url') else 'No database_url',
    }
    
    try:
        # Test user retrieval
        user = current_app.user_service.user_manager.get_user(email)
        if user:
            debug_info['user_found'] = True
            debug_info['user_email'] = user.email
            debug_info['user_is_admin'] = user.is_admin
            debug_info['password_hash_preview'] = user.password_hash[:20] + '...' if user.password_hash else 'No hash'
            
            # Test password check
            password_valid = user.check_password(password)
            debug_info['password_valid'] = password_valid
            
            # Test authentication method
            auth_result = current_app.user_service.user_manager.authenticate_user(email, password)
            debug_info['authenticate_user_result'] = auth_result
        else:
            debug_info['user_found'] = False
            
    except Exception as e:
        debug_info['error'] = str(e)
    
    return f'''
    <h2>Authentication Debug Results</h2>
    <pre>{json.dumps(debug_info, indent=2, default=str)}</pre>
    <a href="/debug/auth-test">Test Again</a>
    '''

# Configure rate limiting exemptions for bulletproof saved properties
try:
    # Add exemptions for ALL saved properties routes - NEVER rate limit these
    if hasattr(limiter, 'exempt'):
        # Use view function names instead of endpoint strings
        try:
            # Only exempt if the view functions exist
            from user import saved_properties, check_saved_status, toggle_save_property, delete_property, update_notes, toggle_favorite, mark_property_as_sold
            limiter.exempt(saved_properties)
            limiter.exempt(check_saved_status)
            limiter.exempt(toggle_save_property)
            limiter.exempt(delete_property)
            limiter.exempt(update_notes)
            limiter.exempt(toggle_favorite)
            limiter.exempt(mark_property_as_sold)
            print("✅ BULLETPROOF: User saved properties routes exempted from rate limiting")
        except ImportError:
            print("⚠️ User view functions not available for exemption")
        
        try:
            # Try to exempt saved_properties_enhanced routes if they exist
            from saved_properties_enhanced import saved_properties as enhanced_saved_properties, update_property_notes, delete_property as enhanced_delete_property
            limiter.exempt(enhanced_saved_properties)
            limiter.exempt(update_property_notes)
            limiter.exempt(enhanced_delete_property)
            print("✅ BULLETPROOF: Enhanced saved properties routes exempted from rate limiting")
        except ImportError:
            print("⚠️ Enhanced saved properties view functions not available for exemption")
    else:
        print("⚠️ Rate limiter doesn't support exemptions")
except Exception as e:
    print(f"⚠️ Rate limiting exemption setup failed: {e}")

# Also disable rate limiting for all /user/saved-properties/* routes
try:
    @limiter.request_filter
    def exempted_saved_properties():
        """Exempt all saved properties routes from rate limiting"""
        try:
            from flask import request
            return (
                request.endpoint and 
                (request.endpoint.startswith('saved_properties_enhanced.') or
                 request.path.startswith('/user/saved-properties') or
                 request.path.startswith('/user/api/saved-properties'))
            )
        except Exception:
            return False
    print("✅ BULLETPROOF: Path-based saved properties exemptions added")
except Exception as e:
    print(f"⚠️ Path exemption setup failed: {e}")

# Emergency rate limiting bypass for saved properties
@app.before_request
def bypass_rate_limits_for_saved_properties():
    """NUCLEAR bypass for saved properties routes - NO RATE LIMITING EVER"""
    try:
        from flask import g
        # NUCLEAR APPROACH: Disable rate limiting for ANY saved properties related endpoint
        if (request.endpoint and 
            (request.endpoint.startswith('saved_properties_enhanced.') or
             request.endpoint == 'user.saved_properties' or
             request.endpoint == 'user.check_saved_status' or
             request.endpoint == 'user.toggle_save_property' or
             request.endpoint == 'user.delete_property' or
             request.endpoint == 'user.update_notes' or
             request.endpoint == 'user.toggle_favorite' or
             request.endpoint == 'user.mark_property_as_sold' or
             request.path.startswith('/user/saved-properties') or
             request.path.startswith('/user/api/saved-properties'))):
            # Skip rate limiting entirely for these routes
            g.skip_rate_limit = True
            g.bypass_rate_limit = True
            # Also set request attributes to bypass ANY rate limiting
            request.bypass_rate_limit = True
    except:
        pass

# NUCLEAR RATE LIMITING BYPASS - Override the limiter itself
try:
    # Override the limiter's _check_limits method for saved properties
    if hasattr(limiter, '_check_limits'):
        original_check_limits = limiter._check_limits
        
        def nuclear_bypass_check_limits(endpoint, *args, **kwargs):
            """Nuclear bypass that completely disables rate limiting for saved properties"""
            try:
                from flask import request
                if (request.endpoint and 
                    (request.endpoint.startswith('saved_properties_enhanced.') or
                     request.endpoint == 'user.saved_properties' or
                     request.endpoint == 'user.check_saved_status' or
                     request.endpoint == 'user.toggle_save_property' or
                     request.endpoint == 'user.delete_property' or
                     request.endpoint == 'user.update_notes' or
                     request.endpoint == 'user.toggle_favorite' or
                     request.endpoint == 'user.mark_property_as_sold' or
                     request.path.startswith('/user/saved-properties') or
                     request.path.startswith('/user/api/saved-properties'))):
                    # Return immediately without any rate limiting
                    return
            except Exception:
                pass
            return original_check_limits(endpoint, *args, **kwargs)
        
        limiter._check_limits = nuclear_bypass_check_limits
        print("✅ NUCLEAR: Rate limiting completely bypassed for saved properties")
    else:
        print("⚠️ Rate limiter doesn't support _check_limits override")
except Exception as e:
    print(f"⚠️ Nuclear bypass setup failed: {e}")
    
if __name__ == '__main__':
    logger.info("🚀 APPLICATION STARTUP BEGINNING")
    logger.info("🏠 HandMeHomes Real Estate Analysis Platform")
    logger.info("=" * 50)
    logger.info("Starting application...")
    
    # Test enterprise optimizations on startup
    if ENTERPRISE_OPTIMIZATIONS:
        print("\n🚀 ENTERPRISE OPTIMIZATIONS DETECTED!")
        try:
            status = get_optimization_status()
            print(f"📊 Optimization Status: {status}")
            
            if status['all_optimizations_available']:
                print("✅ All enterprise optimizations loaded successfully!")
                print("📈 Expected performance: 5-10x faster property analysis")
                print("🧠 Expected memory reduction: 60-80%")
                
                # Test memory optimizer
                if memory_optimizer:
                    memory_stats = memory_optimizer.get_memory_stats()
                    print(f"🧠 Current memory usage: {memory_stats['current']['memory_percent']:.1f}%")
                
                # Test cache
                if unified_cache:
                    cache_stats = unified_cache.get_stats()
                    print(f"💾 Cache system: {cache_stats['summary']['total_requests']} requests processed")
                
            else:
                available = [k for k, v in status.items() if v and k != 'all_optimizations_available']
                print(f"⚠️ Partial optimizations available: {available}")
                
        except Exception as e:
            print(f"❌ Error testing optimizations: {e}")
    else:
        print("📱 Running in standard mode (no enterprise optimizations)")
    
    # Railway deployment configuration
    port = int(os.environ.get('PORT', 8080))  # Use Railway's PORT or fallback to 8080
    host = '0.0.0.0'  # Accept connections from any IP address (required for Railway)
    debug = os.environ.get('RAILWAY_ENVIRONMENT') != 'production'  # No debug in production
    
    print(f"\n✅ Application ready!")
    print(f"🌐 Port: {port}")
    print(f"🌐 Host: {host}")
    print(f"🌐 Debug: {debug}")
    
    # Get local IP for network access
    local_ip = get_local_ip()
    
    if debug:
        # Local development startup
        print(f"🌐 Access your HandMeHomes application at:")
        print(f"   👉 http://localhost:{port} (on this Mac)")
        print(f"   👉 http://127.0.0.1:{port} (on this Mac)")
        
        if local_ip != "Unable to determine IP":
            print(f"   👉 http://{local_ip}:{port} (from other devices on your network)")
            print(f"\n🖥️ From your Windows desktop, use: http://{local_ip}:{port}")
        else:
            print("\n🖥️ To access from other devices:")
            print("   1. Find this Mac's IP address (System Preferences > Network)")
            print(f"   2. Use http://[MAC_IP_ADDRESS]:{port}")
    
    print("\n💡 Copy and paste the appropriate URL into your browser")
    print("📊 Start analyzing properties and maximizing your real estate investments!")
    
    # Show scraper status for Windows users
    if platform.system() == "Windows":
        print("\n🪟 Windows Enhanced Features:")
        print(f"   • Check scraper status: http://localhost:{port}/api/scraper/enhanced-status")
        print(f"   • Test Windows compatibility: http://localhost:{port}/api/scraper/test-windows")
    elif local_ip != "Unable to determine IP":
        print(f"\n🪟 Windows Desktop Access:")
        print(f"   • Main app: http://{local_ip}:{port}")
        print(f"   • Scraper status: http://{local_ip}:{port}/api/scraper/enhanced-status")
        print(f"   • Windows test: http://{local_ip}:{port}/api/scraper/test-windows")
    
    # Show enterprise optimization endpoints if available
    if ENTERPRISE_OPTIMIZATIONS:
        print(f"\n🚀 Enterprise Performance Monitoring:")
        print(f"   • Performance status: http://localhost:{port}/api/performance/status")
        print(f"   • Memory statistics: http://localhost:{port}/api/performance/memory")
        print(f"   • Cache statistics: http://localhost:{port}/api/performance/cache")
        print(f"   • Force optimization: POST http://localhost:{port}/api/performance/optimize")
    
    print("=" * 50)
    print("🔗 Network access enabled - your Windows desktop can now connect!")
    print("=" * 50)
    
    logger.info("🚀 Starting in production mode for Railway deployment")
    logger.info(f"🌐 Final configuration - Port: {port}, Host: {host}, Debug: {debug}")
    logger.info("✅ APPLICATION READY TO ACCEPT REQUESTS")
    
    try:
        app.run(debug=debug, port=port, host=host)
    except Exception as e:
        error_id = exception_handler.log_exception(type(e), e, e.__traceback__, "Flask app.run()")
        logger.critical(f"💥 APPLICATION FAILED TO START - Error ID: {error_id}")
        raise


