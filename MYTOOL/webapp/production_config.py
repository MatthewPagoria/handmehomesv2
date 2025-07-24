"""
Production Configuration for HandMeHomes
========================================

This configuration file contains settings for production deployment
with PostgreSQL database and Redis cache.
"""

import os
from urllib.parse import urlparse
from datetime import timedelta

class ProductionConfig:
    """Production configuration class"""
    
    # Flask Configuration
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-here'
    
    # Database Configuration
    # Format: postgresql://username:password@host:port/database
    DATABASE_URL = os.environ.get('DATABASE_URL')
    
    # Redis Configuration
    # Format: redis://username:password@host:port/db
    REDIS_URL = os.environ.get('REDIS_URL')
    
    # SQLAlchemy Configuration
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
        'pool_size': 10,
        'max_overflow': 20
    }
    
    # Cache Configuration
    CACHE_TYPE = "redis"
    CACHE_REDIS_URL = REDIS_URL
    CACHE_DEFAULT_TIMEOUT = 300
    
    # Session Configuration
    SESSION_TYPE = 'redis'
    SESSION_REDIS = REDIS_URL
    SESSION_PERMANENT = False
    SESSION_USE_SIGNER = True
    SESSION_KEY_PREFIX = 'handmehomes:'
    PERMANENT_SESSION_LIFETIME = timedelta(days=31)
    
    # Security Configuration
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600
    
    # Mail Configuration (if using email features)
    MAIL_SERVER = os.environ.get('MAIL_SERVER')
    MAIL_PORT = int(os.environ.get('MAIL_PORT') or 587)
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() in ['true', 'on', '1']
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    
    # Stripe Configuration
    STRIPE_PUBLISHABLE_KEY = os.environ.get('STRIPE_PUBLISHABLE_KEY')
    STRIPE_SECRET_KEY = os.environ.get('STRIPE_SECRET_KEY')
    STRIPE_WEBHOOK_SECRET = os.environ.get('STRIPE_WEBHOOK_SECRET')
    
    # API Configuration
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
    RENTCAST_API_KEY = os.environ.get('RENTCAST_API_KEY')
    
    # Logging Configuration
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
    LOG_FILE = os.environ.get('LOG_FILE', 'logs/production.log')
    
    # Rate Limiting Configuration
    RATELIMIT_STORAGE_URL = REDIS_URL
    RATELIMIT_DEFAULT = "100 per hour"
    
    # File Upload Configuration
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER', 'uploads')
    
    # Production-specific settings
    DEBUG = False
    TESTING = False
    
    # SSL Configuration
    PREFERRED_URL_SCHEME = 'https'
    
    @classmethod
    def validate_config(cls):
        """Validate that all required environment variables are set"""
        required_vars = [
            'DATABASE_URL',
            'REDIS_URL', 
            'SECRET_KEY',
            'STRIPE_SECRET_KEY',
            'STRIPE_PUBLISHABLE_KEY',
            'OPENAI_API_KEY'
        ]
        
        missing_vars = []
        for var in required_vars:
            if not os.environ.get(var):
                missing_vars.append(var)
        
        if missing_vars:
            raise ValueError(f"Missing required environment variables: {', '.join(missing_vars)}")
        
        return True
    
    @classmethod
    def get_db_config(cls):
        """Get database configuration details"""
        if not cls.DATABASE_URL:
            raise ValueError("DATABASE_URL not set")
        
        parsed = urlparse(cls.DATABASE_URL)
        
        return {
            'host': parsed.hostname,
            'port': parsed.port or 5432,
            'database': parsed.path.lstrip('/'),
            'username': parsed.username,
            'password': parsed.password,
            'url': cls.DATABASE_URL
        }
    
    @classmethod
    def get_redis_config(cls):
        """Get Redis configuration details"""
        if not cls.REDIS_URL:
            raise ValueError("REDIS_URL not set")
        
        parsed = urlparse(cls.REDIS_URL)
        
        return {
            'host': parsed.hostname,
            'port': parsed.port or 6379,
            'db': parsed.path.lstrip('/') or '0',
            'password': parsed.password,
            'url': cls.REDIS_URL
        }


class DevelopmentConfig(ProductionConfig):
    """Development configuration (inherits from production for consistency)"""
    
    DEBUG = True
    TESTING = False
    
    # Use SQLite for development if no PostgreSQL URL provided
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///development.db'
    
    # Use simple cache for development
    CACHE_TYPE = "simple"
    CACHE_DEFAULT_TIMEOUT = 300
    
    # Session in filesystem for development
    SESSION_TYPE = 'filesystem'
    
    # Less strict security for development
    WTF_CSRF_ENABLED = False
    
    # Development-specific settings
    PREFERRED_URL_SCHEME = 'http'


class TestingConfig(ProductionConfig):
    """Testing configuration"""
    
    TESTING = True
    DEBUG = True
    
    # Use in-memory database for testing
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    
    # Disable CSRF for testing
    WTF_CSRF_ENABLED = False
    
    # Use simple cache for testing
    CACHE_TYPE = "simple"
    SESSION_TYPE = 'filesystem'


# Configuration mapping
config_map = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}


def get_config(config_name=None):
    """Get configuration class based on environment"""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')
    
    config_class = config_map.get(config_name, DevelopmentConfig)
    
    # Validate production config
    if config_name == 'production':
        config_class.validate_config()
    
    return config_class 