"""
HomeHarvest Real Estate Analysis Application - Refactored Architecture

This is the main application file for the HomeHarvest real estate investment analysis platform.
It has been completely refactored to follow best practices:

- Modular architecture with separate controllers
- Centralized configuration management
- Comprehensive structured logging
- Production-grade security
- Clean separation of concerns

Architecture Components:
- config/: Centralized configuration management
- core/: Core infrastructure (logging, security)
- controllers/: Modular route handlers
- services/: Business logic services
"""

import sys
import os
import logging
import logging.config
from datetime import datetime
from flask import Flask, session, g, request
from flask.json.provider import JSONProvider
import json
import math
import pandas as pd

# Set environment variables for WeasyPrint (if needed)
os.environ.setdefault('LDFLAGS', "-L/opt/homebrew/lib -L/opt/homebrew/opt/libffi/lib")
os.environ.setdefault('CPPFLAGS', "-I/opt/homebrew/include -I/opt/homebrew/opt/libffi/include")
os.environ.setdefault('PKG_CONFIG_PATH', "/opt/homebrew/lib/pkgconfig:/opt/homebrew/share/pkgconfig:/opt/homebrew/opt/libffi/lib/pkgconfig")
os.environ.setdefault('DYLD_LIBRARY_PATH', "/opt/homebrew/lib:/opt/homebrew/opt/libffi/lib")

# Add parent directory to path for imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import configuration and core components
from config import get_config, get_flask_config
from core.logger import get_logger, log_request_response, setup_logging
from core.security import generate_csrf_token

# Import existing services and utilities
from extensions import login, limiter, init_app
from user_accounts_manager import FileBasedUserManager
from webapp.services.user_service import UserService

# Import modular controllers
from controllers import main_bp, api_bp, system_bp

# Import existing blueprints
from auth import auth as auth_blueprint
from user import user as user_blueprint
from zip_search import zip_search as zip_search_blueprint
from saved_properties import saved_properties_bp
from property_scanner import property_scanner
from admin import admin as admin_blueprint


class CustomJSONProvider(JSONProvider):
    """Custom JSON provider to handle special values like Infinity and NaN"""
    
    def _default(self, o):
        if isinstance(o, datetime):
            return o.isoformat()
        if isinstance(o, float):
            if math.isinf(o):
                return "Infinity" if o > 0 else "-Infinity"
            if math.isnan(o):
                return 0.0
        if hasattr(o, 'item'):  # Handle numpy types
            return o.item()
        # Fall back to default JSON serialization
        return super()._default(o)

    def dumps(self, obj, **kwargs):
        kwargs.setdefault('default', self._default)
        return json.dumps(obj, **kwargs)

    def loads(self, s, **kwargs):
        return json.loads(s, **kwargs)


def create_app(config_name: str = None) -> Flask:
    """
    Application factory pattern for creating Flask app instances.
    
    Args:
        config_name: Configuration environment name (development, testing, production)
        
    Returns:
        Configured Flask application instance
    """
    # Get logger for application creation
    logger = get_logger('app_factory')
    
    logger.info(
        "Starting HomeHarvest application creation",
        extra={
            'event_type': 'app_creation_start',
            'config_env': config_name
        }
    )
    
    # Create Flask app
    app = Flask(__name__)
    
    # Set custom JSON provider
    app.json = CustomJSONProvider(app)
    
    # Load configuration
    try:
        config = get_config()
        flask_config = get_flask_config()
        app.config.update(flask_config)
        
        logger.info(
            "Configuration loaded successfully",
            extra={
                'event_type': 'config_loaded',
                'environment': config.env,
                'debug': app.config.get('DEBUG', False)
            }
        )
    except Exception as e:
        logger.error(
            f"Failed to load configuration: {e}",
            extra={'event_type': 'config_error'},
            exc_info=True
        )
        raise
    
    # Check dependencies
    check_dependencies(logger)
    
    # Configure networking (urllib3)
    configure_networking(logger)
    
    # Initialize services
    initialize_services(app, logger)
    
    # Register blueprints
    register_blueprints(app, logger)
    
    # Configure error handlers
    configure_error_handlers(app, logger)
    
    # Configure request handlers
    configure_request_handlers(app, logger)
    
    # Configure template context processors
    configure_template_context(app, logger)
    
    logger.info(
        "HomeHarvest application created successfully",
        extra={
            'event_type': 'app_creation_complete',
            'environment': config.env,
            'version': config.get_version()
        }
    )
    
    return app


def check_dependencies(logger: logging.Logger):
    """Check for required dependencies and log warnings if missing"""
    
    # Check email_validator
    try:
        import importlib.util
        email_validator_spec = importlib.util.find_spec("email_validator")
        if email_validator_spec is None:
            logger.error(
                "email_validator package is not installed - forms requiring email validation will fail",
                extra={
                    'event_type': 'missing_dependency',
                    'package': 'email_validator',
                    'severity': 'high'
                }
            )
    except Exception as e:
        logger.warning(f"Could not check email_validator dependency: {e}")
    
    # Check dotenv
    try:
        import dotenv
        logger.debug("python-dotenv is available")
    except ImportError:
        logger.warning(
            "python-dotenv not installed - environment variables may not load correctly",
            extra={
                'event_type': 'missing_dependency',
                'package': 'python-dotenv',
                'severity': 'medium'
            }
        )


def configure_networking(logger: logging.Logger):
    """Configure urllib3 connection pooling"""
    try:
        import urllib3
        urllib3.PoolManager(maxsize=50)
        logger.debug("urllib3 connection pool configured")
    except ImportError:
        logger.warning("urllib3 not available for connection pool configuration")
    except Exception as e:
        logger.warning(f"Could not configure urllib3 connection pool: {e}")


def initialize_services(app: Flask, logger: logging.Logger):
    """Initialize application services and extensions"""
    
    logger.info("Initializing application services")
    
    # Initialize Flask extensions
    try:
        init_app(app)
        logger.debug("Flask extensions initialized")
    except Exception as e:
        logger.error(f"Failed to initialize Flask extensions: {e}", exc_info=True)
        raise
    
    # Initialize user management
    try:
        user_manager = FileBasedUserManager()
        user_service = UserService(user_manager)
        app.user_service = user_service
        app.user_manager = user_manager
        logger.debug("User management services initialized")
    except Exception as e:
        logger.error(f"Failed to initialize user management: {e}", exc_info=True)
        raise
    
    # Initialize infrastructure components (if available)
    try:
        config = get_config()
        if config.infrastructure.enabled:
            # Try to initialize infrastructure components
            try:
                from webapp.services.infrastructure import cached, measure_performance
                logger.info("Infrastructure components initialized")
            except ImportError:
                logger.info("Infrastructure components not available, running in simple mode")
        else:
            logger.info("Infrastructure components disabled by configuration")
    except Exception as e:
        logger.warning(f"Infrastructure initialization failed: {e}")
    
    logger.info("Service initialization completed")


def register_blueprints(app: Flask, logger: logging.Logger):
    """Register all application blueprints"""
    
    logger.info("Registering application blueprints")
    
    blueprints = [
        # New modular controllers
        (main_bp, None),
        (api_bp, None),
        (system_bp, None),
        
        # Existing blueprints
        (auth_blueprint, '/auth'),
        (user_blueprint, '/user'),
        (zip_search_blueprint, None),
        (saved_properties_bp, None),
        (property_scanner, None),
        (admin_blueprint, '/admin')
    ]
    
    for blueprint, url_prefix in blueprints:
        try:
            if url_prefix:
                app.register_blueprint(blueprint, url_prefix=url_prefix)
            else:
                app.register_blueprint(blueprint)
            
            logger.debug(
                f"Registered blueprint: {blueprint.name}",
                extra={
                    'event_type': 'blueprint_registered',
                    'blueprint': blueprint.name,
                    'url_prefix': url_prefix
                }
            )
        except Exception as e:
            logger.error(
                f"Failed to register blueprint {blueprint.name}: {e}",
                extra={
                    'event_type': 'blueprint_error',
                    'blueprint': blueprint.name
                },
                exc_info=True
            )
            raise
    
    logger.info(f"Successfully registered {len(blueprints)} blueprints")


def configure_error_handlers(app: Flask, logger: logging.Logger):
    """Configure global error handlers"""
    
    @app.errorhandler(404)
    def page_not_found(e):
        logger.warning(
            f"404 error: {request.url}",
            extra={
                'event_type': 'http_error',
                'status_code': 404,
                'url': request.url,
                'user_agent': request.headers.get('User-Agent', 'unknown')
            }
        )
        return render_template('404.html'), 404

    @app.errorhandler(500)
    def server_error(e):
        logger.error(
            f"500 error: {str(e)}",
            extra={
                'event_type': 'http_error',
                'status_code': 500,
                'url': request.url,
                'error': str(e)
            },
            exc_info=True
        )
        return render_template('500.html'), 500
    
    @app.errorhandler(Exception)
    def handle_exception(e):
        # Handle non-HTTP exceptions
        logger.error(
            f"Unhandled exception: {str(e)}",
            extra={
                'event_type': 'unhandled_exception',
                'exception_type': type(e).__name__,
                'url': request.url if request else 'unknown'
            },
            exc_info=True
        )
        return render_template('500.html'), 500
    
    logger.debug("Error handlers configured")


def configure_request_handlers(app: Flask, logger: logging.Logger):
    """Configure request lifecycle handlers"""
    
    @app.before_request
    def before_request():
        """Initialize request context and logging"""
        # Generate request ID for tracing
        if not hasattr(g, 'request_id'):
            import uuid
            g.request_id = str(uuid.uuid4())[:8]
        
        # Set user ID for logging context
        if hasattr(g, 'user') and g.user:
            g.user_id = g.user.email
        else:
            g.user_id = 'anonymous'
        
        # Log request start (for non-static requests)
        if not request.path.startswith('/static'):
            logger.debug(
                f"Request started: {request.method} {request.path}",
                extra={
                    'event_type': 'request_start',
                    'method': request.method,
                    'path': request.path,
                    'remote_addr': request.remote_addr,
                    'user_agent': request.headers.get('User-Agent', 'unknown')[:100]
                }
            )
    
    @app.after_request
    def after_request(response):
        """Log request completion"""
        if not request.path.startswith('/static'):
            logger.debug(
                f"Request completed: {request.method} {request.path} -> {response.status_code}",
                extra={
                    'event_type': 'request_complete',
                    'method': request.method,
                    'path': request.path,
                    'status_code': response.status_code,
                    'content_length': response.content_length or 0
                }
            )
        return response
    
    @login.user_loader
    def load_user(user_email):
        """Load user for Flask-Login"""
        try:
            return app.user_service.get_user_by_email(user_email)
        except Exception as e:
            logger.warning(f"Failed to load user {user_email}: {e}")
            return None
    
    logger.debug("Request handlers configured")


def configure_template_context(app: Flask, logger: logging.Logger):
    """Configure template context processors"""
    
    @app.context_processor
    def inject_template_vars():
        """Inject common variables into all templates"""
        config = get_config()
        return {
            'app_version': config.get_version(),
            'environment': config.env,
            'csrf_token': generate_csrf_token(),
            'current_year': datetime.now().year
        }
    
    logger.debug("Template context processors configured")


# Create the application instance
app = create_app()

# Development server runner
if __name__ == '__main__':
    logger = get_logger('app_runner')
    config = get_config()
    
    logger.info(
        "Starting HomeHarvest development server",
        extra={
            'event_type': 'dev_server_start',
            'environment': config.env,
            'debug': config.is_development()
        }
    )
    
    # Run development server
    app.run(
        host='127.0.0.1',
        port=5001,
        debug=config.is_development(),
        threaded=True
    ) 