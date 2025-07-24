"""
HandMeHomes Stripe Integration Module
===================================

Integration module to connect the new Stripe subscription system
with the existing HandMeHomes application architecture.
"""

import os
import logging
from flask import Flask
from services.stripe_service import init_stripe_service, get_stripe_service
from services.subscription_models import get_subscription_manager
from routes.stripe_routes import stripe_bp
from middleware.subscription_enforcement import init_subscription_enforcement

# Configure logging
logger = logging.getLogger(__name__)

def integrate_stripe_system(app: Flask) -> Flask:
    """
    Integrate the complete Stripe subscription system with the HandMeHomes Flask app
    
    This function:
    1. Initializes Stripe service
    2. Registers Stripe routes
    3. Sets up subscription enforcement middleware
    4. Configures environment variables
    5. Sets up database integration
    
    Args:
        app: Flask application instance
        
    Returns:
        Flask app with Stripe integration
    """
    
    logger.info("Starting HandMeHomes Stripe integration")
    
    # 1. Initialize Stripe service
    try:
        stripe_secret_key = os.getenv('STRIPE_SECRET_KEY')
        stripe_webhook_secret = os.getenv('STRIPE_WEBHOOK_SECRET')
        
        if not stripe_secret_key:
            logger.warning("STRIPE_SECRET_KEY not found in environment variables")
            logger.info("Stripe integration will be disabled until API keys are provided")
            return app
        
        # Initialize Stripe service
        stripe_service = init_stripe_service(stripe_secret_key, stripe_webhook_secret)
        logger.info("Stripe service initialized successfully")
        
        # Store service in app context
        app.stripe_service = stripe_service
        
    except Exception as e:
        logger.error(f"Failed to initialize Stripe service: {e}")
        logger.info("Continuing without Stripe integration")
        return app
    
    # 2. Register Stripe routes
    try:
        app.register_blueprint(stripe_bp)
        logger.info("Stripe routes registered successfully")
    except Exception as e:
        logger.error(f"Failed to register Stripe routes: {e}")
        return app
    
    # 3. Initialize subscription enforcement middleware
    try:
        init_subscription_enforcement(app)
        logger.info("Subscription enforcement middleware initialized")
    except Exception as e:
        logger.error(f"Failed to initialize subscription enforcement: {e}")
        return app
    
    # 4. Set up subscription manager
    try:
        subscription_manager = get_subscription_manager()
        app.subscription_manager = subscription_manager
        logger.info("Subscription manager initialized")
    except Exception as e:
        logger.error(f"Failed to initialize subscription manager: {e}")
        return app
    
    # 5. Add Stripe configuration to app config
    try:
        app.config.update({
            'STRIPE_PUBLISHABLE_KEY': os.getenv('STRIPE_PUBLISHABLE_KEY'),
            'STRIPE_SECRET_KEY': os.getenv('STRIPE_SECRET_KEY'),
            'STRIPE_WEBHOOK_SECRET': os.getenv('STRIPE_WEBHOOK_SECRET'),
            'STRIPE_ENABLED': True
        })
        logger.info("Stripe configuration added to app config")
    except Exception as e:
        logger.error(f"Failed to add Stripe configuration: {e}")
        return app
    
    # 6. Update template context processor
    @app.context_processor
    def inject_stripe_context():
        """Inject Stripe-related context into templates"""
        return {
            'stripe_publishable_key': app.config.get('STRIPE_PUBLISHABLE_KEY'),
            'stripe_enabled': app.config.get('STRIPE_ENABLED', False)
        }
    
    logger.info("HandMeHomes Stripe integration completed successfully")
    return app

def setup_test_environment():
    """Set up test environment for Stripe integration"""
    
    logger.info("Setting up test environment for Stripe integration")
    
    # Set test environment variables if not already set
    test_env_vars = {
        'STRIPE_SECRET_KEY': 'sk_test_...',  # User will replace with actual key
        'STRIPE_PUBLISHABLE_KEY': 'pk_test_...',  # User will replace with actual key
        'STRIPE_WEBHOOK_SECRET': 'whsec_...',  # User will replace with actual secret
        'FLASK_ENV': 'development'
    }
    
    for key, value in test_env_vars.items():
        if not os.getenv(key):
            os.environ[key] = value
            logger.info(f"Set test environment variable: {key}")
    
    logger.info("Test environment setup completed")

def validate_stripe_configuration() -> dict:
    """
    Validate Stripe configuration and return status
    
    Returns:
        Dictionary with validation results
    """
    
    validation_results = {
        'valid': True,
        'issues': [],
        'warnings': [],
        'configuration': {}
    }
    
    # Check required environment variables
    required_vars = ['STRIPE_SECRET_KEY', 'STRIPE_PUBLISHABLE_KEY']
    optional_vars = ['STRIPE_WEBHOOK_SECRET']
    
    for var in required_vars:
        value = os.getenv(var)
        if not value:
            validation_results['valid'] = False
            validation_results['issues'].append(f"Missing required environment variable: {var}")
        else:
            validation_results['configuration'][var] = 'configured'
            
            # Validate key format
            if var == 'STRIPE_SECRET_KEY' and not value.startswith(('sk_test_', 'sk_live_')):
                validation_results['warnings'].append(f"Invalid format for {var} (should start with sk_test_ or sk_live_)")
            elif var == 'STRIPE_PUBLISHABLE_KEY' and not value.startswith(('pk_test_', 'pk_live_')):
                validation_results['warnings'].append(f"Invalid format for {var} (should start with pk_test_ or pk_live_)")
    
    for var in optional_vars:
        value = os.getenv(var)
        if value:
            validation_results['configuration'][var] = 'configured'
        else:
            validation_results['warnings'].append(f"Optional environment variable not set: {var}")
    
    # Check if keys are from the same environment (test/live)
    secret_key = os.getenv('STRIPE_SECRET_KEY', '')
    publishable_key = os.getenv('STRIPE_PUBLISHABLE_KEY', '')
    
    if secret_key and publishable_key:
        secret_is_test = secret_key.startswith('sk_test_')
        publishable_is_test = publishable_key.startswith('pk_test_')
        
        if secret_is_test != publishable_is_test:
            validation_results['valid'] = False
            validation_results['issues'].append("Secret key and publishable key are from different environments (test/live)")
        else:
            env_type = 'test' if secret_is_test else 'live'
            validation_results['configuration']['environment'] = env_type
    
    return validation_results

def create_sample_env_file():
    """Create a sample .env file for Stripe configuration"""
    
    env_content = """# HandMeHomes Stripe Configuration
# ================================

# Stripe API Keys (replace with your actual keys from dashboard.stripe.com)
STRIPE_SECRET_KEY=sk_test_your_secret_key_here
STRIPE_PUBLISHABLE_KEY=pk_test_your_publishable_key_here
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret_here

# Flask Configuration
FLASK_ENV=development
FLASK_SECRET_KEY=your-secret-key-for-sessions

# OpenAI Configuration (existing)
OPENAI_API_KEY=your-openai-api-key

# Optional: Email Configuration
SENDGRID_API_KEY=your-sendgrid-api-key
SUPPORT_EMAIL=support@handmehomes.com

# Database Configuration (for future PostgreSQL migration)
DATABASE_URL=postgresql://user:password@localhost/handmehomes
REDIS_URL=redis://localhost:6379/0
"""
    
    env_file_path = '.env.stripe.example'
    try:
        with open(env_file_path, 'w') as f:
            f.write(env_content)
        logger.info(f"Sample environment file created: {env_file_path}")
        return env_file_path
    except Exception as e:
        logger.error(f"Failed to create sample environment file: {e}")
        return None

def test_stripe_integration() -> dict:
    """
    Test the Stripe integration
    
    Returns:
        Dictionary with test results
    """
    
    test_results = {
        'success': True,
        'tests': [],
        'errors': []
    }
    
    try:
        # Test 1: Stripe service initialization
        try:
            stripe_service = get_stripe_service()
            test_results['tests'].append({
                'name': 'Stripe Service Initialization',
                'status': 'passed',
                'message': 'Stripe service initialized successfully'
            })
        except Exception as e:
            test_results['success'] = False
            test_results['tests'].append({
                'name': 'Stripe Service Initialization',
                'status': 'failed',
                'message': f'Failed to initialize Stripe service: {e}'
            })
            test_results['errors'].append(str(e))
        
        # Test 2: Subscription tiers
        try:
            stripe_service = get_stripe_service()
            tiers = stripe_service.get_subscription_tiers()
            if len(tiers) > 0:
                test_results['tests'].append({
                    'name': 'Subscription Tiers',
                    'status': 'passed',
                    'message': f'Found {len(tiers)} subscription tiers'
                })
            else:
                test_results['tests'].append({
                    'name': 'Subscription Tiers',
                    'status': 'warning',
                    'message': 'No subscription tiers found'
                })
        except Exception as e:
            test_results['success'] = False
            test_results['tests'].append({
                'name': 'Subscription Tiers',
                'status': 'failed',
                'message': f'Failed to get subscription tiers: {e}'
            })
            test_results['errors'].append(str(e))
        
        # Test 3: Subscription manager
        try:
            subscription_manager = get_subscription_manager()
            stats = subscription_manager.get_subscription_stats()
            test_results['tests'].append({
                'name': 'Subscription Manager',
                'status': 'passed',
                'message': f'Subscription manager working, {stats["total_subscriptions"]} total subscriptions'
            })
        except Exception as e:
            test_results['success'] = False
            test_results['tests'].append({
                'name': 'Subscription Manager',
                'status': 'failed',
                'message': f'Failed to initialize subscription manager: {e}'
            })
            test_results['errors'].append(str(e))
        
        # Test 4: Environment configuration
        validation = validate_stripe_configuration()
        if validation['valid']:
            test_results['tests'].append({
                'name': 'Environment Configuration',
                'status': 'passed',
                'message': 'All required environment variables are configured'
            })
        else:
            test_results['tests'].append({
                'name': 'Environment Configuration',
                'status': 'failed',
                'message': f'Configuration issues: {", ".join(validation["issues"])}'
            })
        
    except Exception as e:
        test_results['success'] = False
        test_results['errors'].append(f"Unexpected error during testing: {e}")
        logger.error(f"Error during Stripe integration testing: {e}")
    
    return test_results

def print_integration_status():
    """Print the current integration status"""
    
    print("\n" + "="*60)
    print("🏠 HandMeHomes Stripe Integration Status")
    print("="*60)
    
    # Validate configuration
    validation = validate_stripe_configuration()
    
    if validation['valid']:
        print("✅ Configuration: VALID")
    else:
        print("❌ Configuration: INVALID")
        for issue in validation['issues']:
            print(f"   • {issue}")
    
    if validation['warnings']:
        print("⚠️  Warnings:")
        for warning in validation['warnings']:
            print(f"   • {warning}")
    
    # Environment information
    env_type = validation['configuration'].get('environment', 'unknown')
    print(f"🔧 Environment: {env_type.upper()}")
    
    # Test integration
    print("\n🧪 Running Integration Tests...")
    test_results = test_stripe_integration()
    
    for test in test_results['tests']:
        status_icon = {
            'passed': '✅',
            'failed': '❌',
            'warning': '⚠️'
        }.get(test['status'], '❓')
        
        print(f"{status_icon} {test['name']}: {test['message']}")
    
    if test_results['success']:
        print("\n🎉 Stripe integration is ready!")
        print("\nNext steps:")
        print("1. Update your .env file with actual Stripe API keys")
        print("2. Run the setup script: python MYTOOL/webapp/scripts/setup_stripe_products.py")
        print("3. Set up webhooks in your Stripe dashboard")
        print("4. Test the checkout flow")
    else:
        print("\n💥 Integration has issues that need to be resolved")
        print("\nPlease fix the issues above and try again")
    
    print("="*60 + "\n")

# Command-line interface
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "validate":
            validation = validate_stripe_configuration()
            print(f"Validation results: {validation}")
        elif command == "test":
            test_results = test_stripe_integration()
            print(f"Test results: {test_results}")
        elif command == "status":
            print_integration_status()
        elif command == "create-env":
            env_file = create_sample_env_file()
            if env_file:
                print(f"Sample environment file created: {env_file}")
            else:
                print("Failed to create sample environment file")
        else:
            print("Available commands: validate, test, status, create-env")
    else:
        print_integration_status() 