"""
System Controller for HomeHarvest Application

Handles system-level endpoints including:
- Health checks and monitoring
- System status and metrics
- Infrastructure monitoring
"""

import os
import sys
from datetime import datetime
from flask import Blueprint, jsonify
from flask_login import current_user, login_required

# Add the parent directory to Python path for imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from config import get_config
from database_user_service import DatabaseUserManager
from railway_config import RailwayProductionConfig

# Initialize database user manager
db_url = os.environ.get('DATABASE_URL') or RailwayProductionConfig.DATABASE_URL

# Create logger
import logging
logger = logging.getLogger('homeharvest.system')

# Create Blueprint
system_bp = Blueprint('system', __name__, url_prefix='/api/system')


@system_bp.route('/health')
def system_health():
    """Comprehensive system health check for production monitoring"""
    logger.info(
        "System health check requested",
        extra={'event_type': 'system_health_check'}
    )
    
    health_status = {
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '3.1.0',
        'components': {}
    }
    
    # Check OpenAI Configuration
    try:
        from homeharvester_user_input import get_openai_client
        openai_client = get_openai_client()
        health_status['components']['openai'] = {
            'status': 'configured' if openai_client else 'not_configured',
            'available': openai_client is not None
        }
        logger.debug("OpenAI health check completed")
    except Exception as e:
        health_status['components']['openai'] = {
            'status': 'error',
            'error': str(e),
            'available': False
        }
        logger.warning(f"OpenAI health check failed: {e}")
    
    # Check User Management System
    try:
        user_manager = DatabaseUserManager(db_url)
        users_data = user_manager.load_users()
        health_status['components']['user_management'] = {
            'status': 'healthy',
            'total_users': len(users_data),
            'available': True
        }
        logger.debug(f"User management health check completed - {len(users_data)} users")
    except Exception as e:
        health_status['components']['user_management'] = {
            'status': 'error',
            'error': str(e),
            'available': False
        }
        logger.error(f"User management health check failed: {e}")
    
    # Check Environment Configuration
    config = get_config()
    required_env_vars = ['OPENAI_API_KEY']
    optional_env_vars = ['FLASK_SECRET_KEY', 'FLASK_ENV']
    
    env_status = {}
    for var in required_env_vars:
        env_status[var] = 'set' if os.getenv(var) else 'missing'
    
    for var in optional_env_vars:
        env_status[var] = 'set' if os.getenv(var) else 'default'
    
    health_status['components']['environment'] = {
        'status': 'healthy' if all(os.getenv(var) for var in required_env_vars) else 'degraded',
        'variables': env_status
    }
    
    # Check Configuration System
    try:
        config_dict = config.to_dict()
        health_status['components']['configuration'] = {
            'status': 'healthy',
            'environment': config.env,
            'logging_level': config.logging.level,
            'cache_enabled': config.cache.enabled
        }
        logger.debug("Configuration system health check completed")
    except Exception as e:
        health_status['components']['configuration'] = {
            'status': 'error',
            'error': str(e),
            'available': False
        }
        logger.error(f"Configuration system health check failed: {e}")
    
    # Overall status
    component_statuses = [comp.get('status', 'unknown') for comp in health_status['components'].values()]
    if any(status == 'error' for status in component_statuses):
        health_status['status'] = 'unhealthy'
    elif any(status == 'degraded' for status in component_statuses):
        health_status['status'] = 'degraded'
    
    # Log overall health status
    logger.info(
        f"System health check completed - Status: {health_status['status']}",
        extra={
            'event_type': 'system_health_result',
            'status': health_status['status'],
            'components': len(health_status['components'])
        }
    )
    
    return jsonify(health_status)


@system_bp.route('/search-usage')
@login_required
def search_usage():
    """Get current user's search usage statistics"""
    logger.info(
        f"Search usage requested for user: {current_user.email}",
        extra={
            'event_type': 'search_usage_request',
            'user_id': current_user.email
        }
    )
    
    try:
        usage_data = {
            'user_email': current_user.email,
            'search_count': current_user.search_count,
            'search_cap': current_user.search_cap,
            'searches_remaining': max(0, current_user.search_cap - current_user.search_count),
            'usage_percentage': (current_user.search_count / current_user.search_cap) * 100 if current_user.search_cap > 0 else 0,
            'is_admin': current_user.is_specific_admin(),
            'timestamp': datetime.now().isoformat()
        }
        
        logger.info(
            f"Search usage data retrieved for user: {current_user.email}",
            extra={
                'event_type': 'search_usage_success',
                'user_id': current_user.email,
                'search_count': current_user.search_count,
                'search_cap': current_user.search_cap
            }
        )
        
        return jsonify(usage_data)
        
    except Exception as e:
        logger.error(
            f"Error retrieving search usage for user {current_user.email}: {str(e)}",
            extra={
                'event_type': 'search_usage_error',
                'user_id': current_user.email,
                'error': str(e)
            },
            exc_info=True
        )
        return jsonify({"error": "Failed to retrieve search usage"}), 500


@system_bp.route('/metrics')
def system_metrics():
    """Get system performance metrics"""
    logger.info(
        "System metrics requested",
        extra={'event_type': 'system_metrics_request'}
    )
    
    try:
        config = get_config()
        
        # Basic system information
        metrics = {
            'timestamp': datetime.now().isoformat(),
            'application': {
                'version': config.get_version(),
                'environment': config.env,
                'uptime_info': 'Not implemented',  # Would require tracking startup time
            },
            'configuration': {
                'logging_level': config.logging.level,
                'cache_enabled': config.cache.enabled,
                'infrastructure_enabled': config.infrastructure.enabled,
                'csrf_enabled': config.security.csrf_enabled
            },
            'limits': {
                'default_search_limit': config.application.default_user_search_limit,
                'admin_search_limit': config.application.admin_user_search_limit,
                'max_saved_properties': config.application.max_saved_properties_per_user
            }
        }
        
        # User statistics (if available)
        try:
            user_manager = DatabaseUserManager(db_url)
            users_data = user_manager.load_users()
            
            total_users = len(users_data)
            admin_users = sum(1 for user in users_data.values() if user.get('is_admin', False))
            verified_users = sum(1 for user in users_data.values() if user.get('email_verified', False))
            
            metrics['users'] = {
                'total': total_users,
                'admins': admin_users,
                'verified': verified_users,
                'unverified': total_users - verified_users
            }
            
        except Exception as e:
            logger.warning(f"Could not retrieve user statistics: {e}")
            metrics['users'] = {'error': 'Could not retrieve user statistics'}
        
        logger.info(
            "System metrics retrieved successfully",
            extra={
                'event_type': 'system_metrics_success',
                'total_users': metrics.get('users', {}).get('total', 0)
            }
        )
        
        return jsonify(metrics)
        
    except Exception as e:
        logger.error(
            f"Error retrieving system metrics: {str(e)}",
            extra={
                'event_type': 'system_metrics_error',
                'error': str(e)
            },
            exc_info=True
        )
        return jsonify({"error": "Failed to retrieve system metrics"}), 500


@system_bp.route('/status')
def system_status():
    """Get basic system status (lightweight health check)"""
    logger.debug(
        "System status requested",
        extra={'event_type': 'system_status_request'}
    )
    
    try:
        config = get_config()
        
        status = {
            'status': 'operational',
            'timestamp': datetime.now().isoformat(),
            'version': config.get_version(),
            'environment': config.env,
            'services': {
                'web_server': 'operational',
                'configuration': 'operational',
                'logging': 'operational'
            }
        }
        
        return jsonify(status)
        
    except Exception as e:
        logger.error(
            f"Error retrieving system status: {str(e)}",
            extra={
                'event_type': 'system_status_error',
                'error': str(e)
            }
        )
        return jsonify({
            'status': 'error',
            'timestamp': datetime.now().isoformat(),
            'error': str(e)
        }), 500


@system_bp.route('/infrastructure/health')
def infrastructure_health():
    """Infrastructure-specific health check"""
    logger.info(
        "Infrastructure health check requested",
        extra={'event_type': 'infrastructure_health_request'}
    )
    
    try:
        config = get_config()
        
        health_data = {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'infrastructure_enabled': config.infrastructure.enabled,
            'components': {}
        }
        
        # Check if infrastructure is enabled
        if not config.infrastructure.enabled:
            health_data['status'] = 'disabled'
            health_data['message'] = 'Infrastructure services are disabled'
            return jsonify(health_data)
        
        # Check individual infrastructure components
        try:
            # Cache system
            health_data['components']['cache'] = {
                'enabled': config.cache.enabled,
                'status': 'operational' if config.cache.enabled else 'disabled'
            }
            
            # Performance monitoring
            health_data['components']['performance_monitoring'] = {
                'enabled': config.infrastructure.performance_monitoring,
                'status': 'operational' if config.infrastructure.performance_monitoring else 'disabled'
            }
            
            # Circuit breakers
            health_data['components']['circuit_breakers'] = {
                'enabled': config.infrastructure.circuit_breaker_enabled,
                'status': 'operational' if config.infrastructure.circuit_breaker_enabled else 'disabled'
            }
            
            # Logging system
            health_data['components']['logging'] = {
                'level': config.logging.level,
                'file_enabled': config.logging.file_enabled,
                'structured': config.logging.structured_logging,
                'status': 'operational'
            }
            
        except Exception as e:
            health_data['components']['error'] = str(e)
            health_data['status'] = 'degraded'
        
        logger.info(
            f"Infrastructure health check completed - Status: {health_data['status']}",
            extra={
                'event_type': 'infrastructure_health_result',
                'status': health_data['status'],
                'enabled': config.infrastructure.enabled
            }
        )
        
        return jsonify(health_data)
        
    except Exception as e:
        logger.error(
            f"Infrastructure health check failed: {str(e)}",
            extra={
                'event_type': 'infrastructure_health_error',
                'error': str(e)
            },
            exc_info=True
        )
        return jsonify({
            'status': 'error',
            'timestamp': datetime.now().isoformat(),
            'error': str(e)
        }), 500 