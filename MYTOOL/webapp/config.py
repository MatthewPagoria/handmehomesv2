"""
Centralized Configuration Management System for HomeHarvest

This module provides a comprehensive configuration management system that:
- Consolidates all scattered configuration from across the application
- Supports environment-based configuration (development, testing, production)
- Provides configuration validation and defaults
- Handles secure secrets management
- Enables dynamic configuration updates
"""

import os
import logging
import secrets
from typing import Dict, Any, Optional, Union
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv


class ConfigurationError(Exception):
    """Raised when configuration is invalid or missing"""
    pass


@dataclass
class DatabaseConfig:
    """Database configuration settings"""
    # File-based storage settings (current implementation)
    user_accounts_file: str = "user_accounts.json"
    user_accounts_lock_file: str = "user_accounts.json.lock"
    saved_properties_file: str = "saved_properties.json"
    
    # Future database settings (for when migrating to proper DB)
    url: Optional[str] = None
    pool_size: int = 5
    pool_timeout: int = 30
    pool_recycle: int = 3600
    echo: bool = False


@dataclass
class CacheConfig:
    """Caching configuration settings"""
    enabled: bool = True
    default_ttl: int = 3600  # 1 hour
    memory_cache_size: int = 1000
    memory_cache_mb: int = 100
    disk_cache_enabled: bool = True
    disk_cache_size_mb: int = 500
    disk_cache_path: str = "cache"
    redis_enabled: bool = False
    redis_url: Optional[str] = None


@dataclass
class SecurityConfig:
    """Security configuration settings"""
    secret_key: Optional[str] = None
    password_min_length: int = 8
    password_require_uppercase: bool = True
    password_require_lowercase: bool = True
    password_require_digits: bool = True
    password_require_special: bool = True
    session_timeout_hours: int = 24
    remember_cookie_duration_days: int = 30
    csrf_enabled: bool = True
    csrf_time_limit: int = 3600
    rate_limiting_enabled: bool = True
    max_login_attempts: int = 5
    lockout_duration_minutes: int = 15


@dataclass
class APIConfig:
    """External API configuration settings"""
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-3.5-turbo"
    openai_timeout: int = 30
    openai_max_retries: int = 3
    rentcast_api_key: Optional[str] = None
    rentcast_timeout: int = 15
    rentcast_max_retries: int = 2


@dataclass
class ApplicationConfig:
    """Application-specific configuration settings"""
    # User limits
    default_user_search_limit: int = 5
    admin_user_search_limit: int = 100
    max_saved_properties_per_user: int = 100
    
    # Email settings
    require_email_verification: bool = False
    
    # Performance settings
    max_concurrent_requests: int = 50
    request_timeout: int = 30
    
    # Analysis settings
    default_property_appreciation_rate: float = 3.0
    default_rent_growth_rate: float = 2.5
    default_expense_increase_rate: float = 2.0


@dataclass
class LoggingConfig:
    """Logging configuration settings"""
    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    file_enabled: bool = True
    file_path: str = "logs/app.log"
    file_max_bytes: int = 10485760  # 10MB
    file_backup_count: int = 5
    console_enabled: bool = True
    structured_logging: bool = True
    request_logging: bool = True


@dataclass
class InfrastructureConfig:
    """Infrastructure services configuration"""
    enabled: bool = True
    performance_monitoring: bool = True
    circuit_breaker_enabled: bool = True
    retry_enabled: bool = True
    fallback_enabled: bool = True
    health_check_interval: int = 30


class ConfigManager:
    """
    Centralized configuration manager for the HomeHarvest application.
    
    This class handles all configuration loading, validation, and management
    across different environments (development, testing, production).
    """
    
    def __init__(self, env: str = None):
        self.env = env or os.getenv('FLASK_ENV', 'development')
        self._config_cache: Dict[str, Any] = {}
        self._load_environment_variables()
        self._initialize_configs()
        self._validate_configs()
    
    def _load_environment_variables(self):
        """Load environment variables from .env file and system"""
        # Try to load from various .env file locations
        env_files = [
            '.env',
            'webapp/.env',
            '../.env',
            'pythonproject/env/.env'
        ]
        
        for env_file in env_files:
            if os.path.exists(env_file):
                load_dotenv(env_file)
                break
    
    def _initialize_configs(self):
        """Initialize all configuration sections"""
        self.database = self._create_database_config()
        self.cache = self._create_cache_config()
        self.security = self._create_security_config()
        self.api = self._create_api_config()
        self.application = self._create_application_config()
        self.logging = self._create_logging_config()
        self.infrastructure = self._create_infrastructure_config()
    
    def _create_database_config(self) -> DatabaseConfig:
        """Create database configuration"""
        return DatabaseConfig(
            user_accounts_file=os.getenv('USER_ACCOUNTS_FILE', 'user_accounts.json'),
            user_accounts_lock_file=os.getenv('USER_ACCOUNTS_LOCK_FILE', 'user_accounts.json.lock'),
            saved_properties_file=os.getenv('SAVED_PROPERTIES_FILE', 'saved_properties.json'),
            url=os.getenv('DATABASE_URL'),
            pool_size=int(os.getenv('DB_POOL_SIZE', 5)),
            pool_timeout=int(os.getenv('DB_POOL_TIMEOUT', 30)),
            pool_recycle=int(os.getenv('DB_POOL_RECYCLE', 3600)),
            echo=os.getenv('DB_ECHO', 'False').lower() == 'true'
        )
    
    def _create_cache_config(self) -> CacheConfig:
        """Create cache configuration"""
        return CacheConfig(
            enabled=os.getenv('CACHE_ENABLED', 'True').lower() == 'true',
            default_ttl=int(os.getenv('CACHE_TTL_SECONDS', 3600)),
            memory_cache_size=int(os.getenv('CACHE_MEMORY_SIZE', 1000)),
            memory_cache_mb=int(os.getenv('CACHE_MEMORY_MB', 100)),
            disk_cache_enabled=os.getenv('CACHE_DISK_ENABLED', 'True').lower() == 'true',
            disk_cache_size_mb=int(os.getenv('CACHE_DISK_SIZE_MB', 500)),
            disk_cache_path=os.getenv('CACHE_DISK_PATH', 'cache'),
            redis_enabled=os.getenv('REDIS_ENABLED', 'False').lower() == 'true',
            redis_url=os.getenv('REDIS_URL')
        )
    
    def _create_security_config(self) -> SecurityConfig:
        """Create security configuration"""
        # Generate secret key if not provided
        secret_key = os.getenv('FLASK_SECRET_KEY')
        if not secret_key:
            if self.env == 'production':
                raise ConfigurationError(
                    "FLASK_SECRET_KEY must be set in production environment"
                )
            secret_key = secrets.token_hex(32)
        
        return SecurityConfig(
            secret_key=secret_key,
            password_min_length=int(os.getenv('PASSWORD_MIN_LENGTH', 8)),
            password_require_uppercase=os.getenv('PASSWORD_REQUIRE_UPPERCASE', 'True').lower() == 'true',
            password_require_lowercase=os.getenv('PASSWORD_REQUIRE_LOWERCASE', 'True').lower() == 'true',
            password_require_digits=os.getenv('PASSWORD_REQUIRE_DIGITS', 'True').lower() == 'true',
            password_require_special=os.getenv('PASSWORD_REQUIRE_SPECIAL', 'True').lower() == 'true',
            session_timeout_hours=int(os.getenv('SESSION_TIMEOUT_HOURS', 24)),
            remember_cookie_duration_days=int(os.getenv('REMEMBER_COOKIE_DURATION_DAYS', 30)),
            csrf_enabled=os.getenv('CSRF_ENABLED', 'True').lower() == 'true',
            csrf_time_limit=int(os.getenv('CSRF_TIME_LIMIT', 3600)),
            rate_limiting_enabled=os.getenv('RATE_LIMITING_ENABLED', 'True').lower() == 'true',
            max_login_attempts=int(os.getenv('MAX_LOGIN_ATTEMPTS', 5)),
            lockout_duration_minutes=int(os.getenv('LOCKOUT_DURATION_MINUTES', 15))
        )
    
    def _create_api_config(self) -> APIConfig:
        """Create API configuration"""
        return APIConfig(
            openai_api_key=self._get_openai_api_key(),
            openai_model=os.getenv('OPENAI_MODEL', 'gpt-3.5-turbo'),
            openai_timeout=int(os.getenv('OPENAI_TIMEOUT', 30)),
            openai_max_retries=int(os.getenv('OPENAI_MAX_RETRIES', 3)),
            rentcast_api_key=os.getenv('RENTCAST_API_KEY'),
            rentcast_timeout=int(os.getenv('RENTCAST_TIMEOUT', 15)),
            rentcast_max_retries=int(os.getenv('RENTCAST_MAX_RETRIES', 2))
        )
    
    def _get_openai_api_key(self) -> Optional[str]:
        """Get OpenAI API key from multiple possible sources"""
        sources = ['OPENAI_API_KEY', 'OPENAI_API_TOKEN', 'OPENAI_SECRET_KEY']
        for source in sources:
            api_key = os.getenv(source)
            if api_key:
                return api_key.strip()
        return None
    
    def _create_application_config(self) -> ApplicationConfig:
        """Create application configuration"""
        return ApplicationConfig(
            default_user_search_limit=int(os.getenv('DEFAULT_USER_SEARCH_LIMIT', 5)),
            admin_user_search_limit=int(os.getenv('ADMIN_USER_SEARCH_LIMIT', 100)),
            max_saved_properties_per_user=int(os.getenv('MAX_SAVED_PROPERTIES_PER_USER', 100)),
            require_email_verification=os.getenv('REQUIRE_EMAIL_VERIFICATION', 'False').lower() == 'true',
            max_concurrent_requests=int(os.getenv('MAX_CONCURRENT_REQUESTS', 50)),
            request_timeout=int(os.getenv('REQUEST_TIMEOUT', 30)),
            default_property_appreciation_rate=float(os.getenv('DEFAULT_PROPERTY_APPRECIATION_RATE', 3.0)),
            default_rent_growth_rate=float(os.getenv('DEFAULT_RENT_GROWTH_RATE', 2.5)),
            default_expense_increase_rate=float(os.getenv('DEFAULT_EXPENSE_INCREASE_RATE', 2.0))
        )
    
    def _create_logging_config(self) -> LoggingConfig:
        """Create logging configuration"""
        return LoggingConfig(
            level=os.getenv('LOG_LEVEL', 'INFO').upper(),
            format=os.getenv('LOG_FORMAT', '%(asctime)s - %(name)s - %(levelname)s - %(message)s'),
            file_enabled=os.getenv('LOG_FILE_ENABLED', 'True').lower() == 'true',
            file_path=os.getenv('LOG_FILE_PATH', 'logs/app.log'),
            file_max_bytes=int(os.getenv('LOG_FILE_MAX_BYTES', 10485760)),
            file_backup_count=int(os.getenv('LOG_FILE_BACKUP_COUNT', 5)),
            console_enabled=os.getenv('LOG_CONSOLE_ENABLED', 'True').lower() == 'true',
            structured_logging=os.getenv('LOG_STRUCTURED', 'True').lower() == 'true',
            request_logging=os.getenv('LOG_REQUESTS', 'True').lower() == 'true'
        )
    
    def _create_infrastructure_config(self) -> InfrastructureConfig:
        """Create infrastructure configuration"""
        return InfrastructureConfig(
            enabled=os.getenv('INFRASTRUCTURE_ENABLED', 'True').lower() == 'true',
            performance_monitoring=os.getenv('PERFORMANCE_MONITORING', 'True').lower() == 'true',
            circuit_breaker_enabled=os.getenv('CIRCUIT_BREAKER_ENABLED', 'True').lower() == 'true',
            retry_enabled=os.getenv('RETRY_ENABLED', 'True').lower() == 'true',
            fallback_enabled=os.getenv('FALLBACK_ENABLED', 'True').lower() == 'true',
            health_check_interval=int(os.getenv('HEALTH_CHECK_INTERVAL', 30))
        )
    
    def _validate_configs(self):
        """Validate all configurations"""
        self._validate_security_config()
        self._validate_api_config()
        self._validate_logging_config()
        self._validate_paths()
    
    def _validate_security_config(self):
        """Validate security configuration"""
        if not self.security.secret_key:
            raise ConfigurationError("Secret key is required")
        
        if len(self.security.secret_key) < 32:
            raise ConfigurationError("Secret key must be at least 32 characters long")
        
        if self.security.password_min_length < 8:
            raise ConfigurationError("Password minimum length must be at least 8")
    
    def _validate_api_config(self):
        """Validate API configuration"""
        if self.api.openai_api_key:
            if not self.api.openai_api_key.startswith('sk-'):
                logging.warning("OpenAI API key format appears invalid (should start with 'sk-')")
            if len(self.api.openai_api_key) < 20:
                logging.warning("OpenAI API key appears too short")
    
    def _validate_logging_config(self):
        """Validate logging configuration"""
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if self.logging.level not in valid_levels:
            raise ConfigurationError(f"Invalid log level: {self.logging.level}")
    
    def _validate_paths(self):
        """Validate and create necessary directories"""
        paths_to_create = [
            os.path.dirname(self.logging.file_path),
            self.cache.disk_cache_path,
            'data_storage',
            'state_storage',
            'logs'
        ]
        
        for path in paths_to_create:
            if path:
                Path(path).mkdir(parents=True, exist_ok=True)
    
    def get_flask_config(self) -> Dict[str, Any]:
        """Get Flask-specific configuration dictionary"""
        is_production = self.env == 'production'
        
        return {
            # Core Flask settings
            'SECRET_KEY': self.security.secret_key,
            'ENV': self.env,
            'DEBUG': self.env == 'development',
            'TESTING': self.env == 'testing',
            
            # Session settings
            'PERMANENT_SESSION_LIFETIME': self.security.session_timeout_hours * 3600,
            'REMEMBER_COOKIE_DURATION': self.security.remember_cookie_duration_days * 86400,
            'REMEMBER_COOKIE_SECURE': is_production,
            'REMEMBER_COOKIE_HTTPONLY': True,
            'SESSION_COOKIE_SECURE': is_production,
            'SESSION_COOKIE_HTTPONLY': True,
            'SESSION_COOKIE_SAMESITE': 'Lax',
            
            # Application limits
            'MAX_SAVED_PROPERTIES_PER_USER': self.application.max_saved_properties_per_user,
            'DEFAULT_USER_SEARCH_LIMIT': self.application.default_user_search_limit,
            'ADMIN_USER_SEARCH_LIMIT': self.application.admin_user_search_limit,
            'REQUIRE_EMAIL_VERIFICATION': self.application.require_email_verification,
            
            # Performance settings
            'CACHE_TTL_SECONDS': self.cache.default_ttl,
            'MAX_CONCURRENT_REQUESTS': self.application.max_concurrent_requests,
            
            # CSRF settings
            'WTF_CSRF_ENABLED': self.security.csrf_enabled,
            'WTF_CSRF_TIME_LIMIT': self.security.csrf_time_limit,
            
            # File upload limits
            'MAX_CONTENT_LENGTH': 16 * 1024 * 1024,  # 16MB max file size
        }
    
    def get_logging_config(self) -> Dict[str, Any]:
        """Get logging configuration dictionary"""
        return {
            'version': 1,
            'disable_existing_loggers': False,
            'formatters': {
                'standard': {
                    'format': self.logging.format
                },
                'detailed': {
                    'format': '%(asctime)s - %(name)s - %(levelname)s - %(module)s - %(funcName)s - %(message)s'
                },
                'json': {
                    'format': '%(asctime)s %(name)s %(levelname)s %(message)s',
                    'class': 'pythonjsonlogger.jsonlogger.JsonFormatter'
                }
            },
            'handlers': {
                'console': {
                    'class': 'logging.StreamHandler',
                    'level': self.logging.level,
                    'formatter': 'standard',
                    'stream': 'ext://sys.stdout'
                },
                'file': {
                    'class': 'logging.handlers.RotatingFileHandler',
                    'level': self.logging.level,
                    'formatter': 'detailed',
                    'filename': self.logging.file_path,
                    'maxBytes': self.logging.file_max_bytes,
                    'backupCount': self.logging.file_backup_count
                },
                'json_file': {
                    'class': 'logging.handlers.RotatingFileHandler',
                    'level': self.logging.level,
                    'formatter': 'json',
                    'filename': f"{os.path.splitext(self.logging.file_path)[0]}.json.log",
                    'maxBytes': self.logging.file_max_bytes,
                    'backupCount': self.logging.file_backup_count
                }
            },
            'loggers': {
                '': {  # Root logger
                    'handlers': ['console', 'file'] + (['json_file'] if self.logging.structured_logging else []),
                    'level': self.logging.level,
                    'propagate': False
                },
                'werkzeug': {
                    'handlers': ['console'],
                    'level': 'WARNING',
                    'propagate': False
                }
            }
        }
    
    def is_production(self) -> bool:
        """Check if running in production environment"""
        return self.env == 'production'
    
    def is_development(self) -> bool:
        """Check if running in development environment"""
        return self.env == 'development'
    
    def is_testing(self) -> bool:
        """Check if running in testing environment"""
        return self.env == 'testing'
    
    def get_version(self) -> str:
        """Get application version"""
        return os.getenv('APP_VERSION', '3.1.0')
    
    def update_config(self, section: str, key: str, value: Any):
        """Dynamically update configuration"""
        if hasattr(self, section):
            config_section = getattr(self, section)
            if hasattr(config_section, key):
                setattr(config_section, key, value)
                self._config_cache.clear()  # Clear cache to force reload
            else:
                raise ConfigurationError(f"Invalid configuration key: {section}.{key}")
        else:
            raise ConfigurationError(f"Invalid configuration section: {section}")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert all configuration to dictionary"""
        return {
            'database': self.database.__dict__,
            'cache': self.cache.__dict__,
            'security': {k: v for k, v in self.security.__dict__.items() if k != 'secret_key'},
            'api': {k: v for k, v in self.api.__dict__.items() if 'key' not in k.lower()},
            'application': self.application.__dict__,
            'logging': self.logging.__dict__,
            'infrastructure': self.infrastructure.__dict__,
            'environment': self.env,
            'version': self.get_version()
        }


# Global configuration instance
config = ConfigManager()

# Convenience functions for common configuration access
def get_config() -> ConfigManager:
    """Get the global configuration instance"""
    return config

def get_flask_config() -> Dict[str, Any]:
    """Get Flask configuration dictionary"""
    return config.get_flask_config()

def get_database_config() -> DatabaseConfig:
    """Get database configuration"""
    return config.database

def get_cache_config() -> CacheConfig:
    """Get cache configuration"""
    return config.cache

def get_security_config() -> SecurityConfig:
    """Get security configuration"""
    return config.security

def get_api_config() -> APIConfig:
    """Get API configuration"""
    return config.api

def get_application_config() -> ApplicationConfig:
    """Get application configuration"""
    return config.application

def get_logging_config() -> LoggingConfig:
    """Get logging configuration"""
    return config.logging

def get_infrastructure_config() -> InfrastructureConfig:
    """Get infrastructure configuration"""
    return config.infrastructure

def is_production() -> bool:
    """Check if running in production"""
    return config.is_production()

def is_development() -> bool:
    """Check if running in development"""
    return config.is_development() 