"""
Comprehensive Logging System for HomeHarvest Application

This module provides structured logging with:
- Request tracking and correlation IDs
- Performance monitoring
- Security event logging
- Error tracking and analysis
- Environment-based log levels
- Multiple output formats (console, file, structured JSON)
"""

import logging
import logging.handlers
import logging.config
import os
import json
import time
import threading
import uuid
from datetime import datetime
from typing import Dict, Any, Optional, Union
from functools import wraps
from contextlib import contextmanager
from flask import request, g, has_request_context

from config import get_logging_config, get_config


class RequestIDFilter(logging.Filter):
    """Add request ID to log records for request tracing"""
    
    def filter(self, record):
        if has_request_context():
            if not hasattr(g, 'request_id'):
                g.request_id = str(uuid.uuid4())[:8]
            record.request_id = g.request_id
            record.user_id = getattr(g, 'user_id', 'anonymous')
        else:
            record.request_id = 'no-request'
            record.user_id = 'system'
        return True


class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging"""
    
    def format(self, record):
        log_entry = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno,
            'request_id': getattr(record, 'request_id', 'no-request'),
            'user_id': getattr(record, 'user_id', 'system')
        }
        
        # Add exception info if present
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)
        
        # Add extra fields
        if hasattr(record, 'extra_data'):
            log_entry.update(record.extra_data)
        
        return json.dumps(log_entry)


class SecurityEventFilter(logging.Filter):
    """Filter for security-related events"""
    
    SECURITY_EVENTS = [
        'login_attempt',
        'login_failure',
        'logout',
        'password_change',
        'unauthorized_access',
        'csrf_failure',
        'rate_limit_exceeded',
        'validation_error'
    ]
    
    def filter(self, record):
        # Only pass through security events
        return getattr(record, 'event_type', None) in self.SECURITY_EVENTS


class PerformanceLogger:
    """Performance logging utility"""
    
    def __init__(self, logger_name: str = 'performance'):
        self.logger = logging.getLogger(logger_name)
    
    @contextmanager
    def time_operation(self, operation_name: str, extra_data: Optional[Dict[str, Any]] = None):
        """Context manager for timing operations"""
        start_time = time.time()
        request_id = getattr(g, 'request_id', 'no-request') if has_request_context() else 'no-request'
        
        try:
            self.logger.info(
                f"Starting operation: {operation_name}",
                extra={
                    'event_type': 'operation_start',
                    'operation': operation_name,
                    'request_id': request_id,
                    'extra_data': extra_data or {}
                }
            )
            yield
            
        except Exception as e:
            duration = time.time() - start_time
            self.logger.error(
                f"Operation failed: {operation_name} in {duration:.3f}s",
                extra={
                    'event_type': 'operation_error',
                    'operation': operation_name,
                    'duration': duration,
                    'error': str(e),
                    'request_id': request_id,
                    'extra_data': extra_data or {}
                },
                exc_info=True
            )
            raise
            
        else:
            duration = time.time() - start_time
            level = logging.WARNING if duration > 5.0 else logging.INFO
            self.logger.log(
                level,
                f"Operation completed: {operation_name} in {duration:.3f}s",
                extra={
                    'event_type': 'operation_complete',
                    'operation': operation_name,
                    'duration': duration,
                    'request_id': request_id,
                    'extra_data': extra_data or {}
                }
            )
    
    def log_performance_metric(self, metric_name: str, value: Union[int, float], 
                             unit: str = '', extra_data: Optional[Dict[str, Any]] = None):
        """Log a performance metric"""
        self.logger.info(
            f"Performance metric: {metric_name} = {value} {unit}",
            extra={
                'event_type': 'performance_metric',
                'metric_name': metric_name,
                'metric_value': value,
                'metric_unit': unit,
                'extra_data': extra_data or {}
            }
        )


class SecurityLogger:
    """Security event logging utility"""
    
    def __init__(self, logger_name: str = 'security'):
        self.logger = logging.getLogger(logger_name)
    
    def log_login_attempt(self, email: str, success: bool, ip_address: str = None):
        """Log login attempt"""
        level = logging.INFO if success else logging.WARNING
        message = f"Login {'successful' if success else 'failed'} for {email}"
        
        self.logger.log(
            level,
            message,
            extra={
                'event_type': 'login_attempt',
                'email': email,
                'success': success,
                'ip_address': ip_address or 'unknown',
                'user_agent': request.headers.get('User-Agent', 'unknown') if has_request_context() else 'unknown'
            }
        )
    
    def log_unauthorized_access(self, resource: str, user_id: str = None, ip_address: str = None):
        """Log unauthorized access attempt"""
        self.logger.warning(
            f"Unauthorized access to {resource}",
            extra={
                'event_type': 'unauthorized_access',
                'resource': resource,
                'user_id': user_id or 'anonymous',
                'ip_address': ip_address or 'unknown'
            }
        )
    
    def log_validation_error(self, field: str, error: str, value: str = None):
        """Log input validation error"""
        self.logger.warning(
            f"Validation error on field {field}: {error}",
            extra={
                'event_type': 'validation_error',
                'field': field,
                'error': error,
                'value_provided': bool(value)  # Don't log actual value for security
            }
        )
    
    def log_csrf_failure(self, endpoint: str, user_id: str = None):
        """Log CSRF token validation failure"""
        self.logger.error(
            f"CSRF validation failed for endpoint {endpoint}",
            extra={
                'event_type': 'csrf_failure',
                'endpoint': endpoint,
                'user_id': user_id or 'anonymous'
            }
        )
    
    def log_rate_limit_exceeded(self, identifier: str, limit: int, window: int):
        """Log rate limit exceeded"""
        self.logger.warning(
            f"Rate limit exceeded for {identifier}: {limit} requests per {window}s",
            extra={
                'event_type': 'rate_limit_exceeded',
                'identifier': identifier,
                'limit': limit,
                'window': window
            }
        )


class LoggerMixin:
    """Mixin class to add logging capabilities to other classes"""
    
    @property
    def logger(self):
        """Get logger for this class"""
        if not hasattr(self, '_logger'):
            self._logger = get_logger(self.__class__.__name__)
        return self._logger


def setup_logging():
    """Setup application logging configuration"""
    config = get_config()
    logging_config = config.get_logging_config_dict()
    
    # Add custom filters
    logging_config['filters'] = {
        'request_id': {
            '()': RequestIDFilter
        },
        'security_events': {
            '()': SecurityEventFilter
        }
    }
    
    # Add JSON formatter for structured logging
    if config.logging.structured_logging:
        logging_config['formatters']['json'] = {
            '()': JSONFormatter
        }
    
    # Update handlers to include filters
    for handler_name in logging_config['handlers']:
        if handler_name != 'security':
            logging_config['handlers'][handler_name]['filters'] = ['request_id']
    
    # Add security-specific handler
    if config.logging.file_enabled:
        security_log_path = os.path.join(
            os.path.dirname(config.logging.file_path),
            'security.log'
        )
        logging_config['handlers']['security'] = {
            'class': 'logging.handlers.RotatingFileHandler',
            'level': 'INFO',
            'formatter': 'json' if config.logging.structured_logging else 'detailed',
            'filename': security_log_path,
            'maxBytes': config.logging.file_max_bytes,
            'backupCount': config.logging.file_backup_count,
            'filters': ['security_events', 'request_id']
        }
    
    # Add performance-specific handler
    if config.logging.file_enabled:
        performance_log_path = os.path.join(
            os.path.dirname(config.logging.file_path),
            'performance.log'
        )
        logging_config['handlers']['performance'] = {
            'class': 'logging.handlers.RotatingFileHandler',
            'level': 'INFO',
            'formatter': 'json' if config.logging.structured_logging else 'detailed',
            'filename': performance_log_path,
            'maxBytes': config.logging.file_max_bytes,
            'backupCount': config.logging.file_backup_count,
            'filters': ['request_id']
        }
    
    # Add specific loggers
    logging_config['loggers'].update({
        'security': {
            'handlers': ['console'] + (['security'] if config.logging.file_enabled else []),
            'level': 'INFO',
            'propagate': False
        },
        'performance': {
            'handlers': ['console'] + (['performance'] if config.logging.file_enabled else []),
            'level': 'INFO',
            'propagate': False
        },
        'homeharvest': {
            'handlers': ['console'] + (['file'] if config.logging.file_enabled else []),
            'level': config.logging.level,
            'propagate': False
        }
    })
    
    # Apply configuration
    logging.config.dictConfig(logging_config)
    
    # Get logger and log initialization
    logger = logging.getLogger('homeharvest.setup')
    logger.info(
        "Logging system initialized",
        extra={
            'event_type': 'system_startup',
            'logging_level': config.logging.level,
            'file_enabled': config.logging.file_enabled,
            'structured_logging': config.logging.structured_logging
        }
    )


def get_logger(name: str) -> logging.Logger:
    """Get a logger with the specified name"""
    return logging.getLogger(f'homeharvest.{name}')


def log_function_call(logger_name: str = None, level: int = logging.DEBUG):
    """Decorator to log function calls"""
    def decorator(func):
        logger = get_logger(logger_name or func.__module__)
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Don't log sensitive information
            safe_args = [str(arg)[:100] if not isinstance(arg, (dict, list)) else type(arg).__name__ for arg in args]
            safe_kwargs = {k: (v if k not in ['password', 'secret', 'token', 'key'] else '[REDACTED]') for k, v in kwargs.items()}
            
            logger.log(
                level,
                f"Calling {func.__name__}",
                extra={
                    'event_type': 'function_call',
                    'function': func.__name__,
                    'module': func.__module__,
                    'args_count': len(args),
                    'kwargs_keys': list(safe_kwargs.keys())
                }
            )
            
            try:
                result = func(*args, **kwargs)
                logger.log(
                    level,
                    f"Function {func.__name__} completed successfully",
                    extra={
                        'event_type': 'function_success',
                        'function': func.__name__,
                        'module': func.__module__
                    }
                )
                return result
            except Exception as e:
                logger.error(
                    f"Function {func.__name__} raised {type(e).__name__}: {str(e)}",
                    extra={
                        'event_type': 'function_error',
                        'function': func.__name__,
                        'module': func.__module__,
                        'error_type': type(e).__name__,
                        'error_message': str(e)
                    },
                    exc_info=True
                )
                raise
        
        return wrapper
    return decorator


def log_request_response(logger_name: str = 'request'):
    """Decorator to log HTTP request/response details"""
    def decorator(func):
        logger = get_logger(logger_name)
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not has_request_context():
                return func(*args, **kwargs)
            
            start_time = time.time()
            
            # Log request
            logger.info(
                f"Request: {request.method} {request.path}",
                extra={
                    'event_type': 'request_start',
                    'method': request.method,
                    'path': request.path,
                    'remote_addr': request.remote_addr,
                    'user_agent': request.headers.get('User-Agent', 'unknown'),
                    'content_length': request.content_length or 0
                }
            )
            
            try:
                response = func(*args, **kwargs)
                duration = time.time() - start_time
                
                # Determine status code
                status_code = getattr(response, 'status_code', 200)
                if hasattr(response, 'status'):
                    try:
                        status_code = int(response.status.split()[0])
                    except (ValueError, AttributeError):
                        pass
                
                # Log response
                level = logging.WARNING if status_code >= 400 else logging.INFO
                logger.log(
                    level,
                    f"Response: {status_code} for {request.method} {request.path} in {duration:.3f}s",
                    extra={
                        'event_type': 'request_complete',
                        'method': request.method,
                        'path': request.path,
                        'status_code': status_code,
                        'duration': duration,
                        'response_size': getattr(response, 'content_length', 0) or 0
                    }
                )
                
                return response
                
            except Exception as e:
                duration = time.time() - start_time
                logger.error(
                    f"Request error: {type(e).__name__} for {request.method} {request.path} in {duration:.3f}s",
                    extra={
                        'event_type': 'request_error',
                        'method': request.method,
                        'path': request.path,
                        'duration': duration,
                        'error_type': type(e).__name__,
                        'error_message': str(e)
                    },
                    exc_info=True
                )
                raise
        
        return wrapper
    return decorator


# Convenience functions for common logging patterns
def log_info(message: str, logger_name: str = 'app', **extra):
    """Log info message with extra data"""
    logger = get_logger(logger_name)
    logger.info(message, extra={'extra_data': extra})


def log_warning(message: str, logger_name: str = 'app', **extra):
    """Log warning message with extra data"""
    logger = get_logger(logger_name)
    logger.warning(message, extra={'extra_data': extra})


def log_error(message: str, logger_name: str = 'app', exc_info: bool = False, **extra):
    """Log error message with extra data"""
    logger = get_logger(logger_name)
    logger.error(message, extra={'extra_data': extra}, exc_info=exc_info)


def log_debug(message: str, logger_name: str = 'app', **extra):
    """Log debug message with extra data"""
    logger = get_logger(logger_name)
    logger.debug(message, extra={'extra_data': extra})


# Initialize logging when module is imported
try:
    setup_logging()
except Exception as e:
    # Fallback to basic logging if setup fails
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    logging.getLogger('homeharvest.logger').error(
        f"Failed to setup advanced logging, using basic logging: {e}"
    ) 