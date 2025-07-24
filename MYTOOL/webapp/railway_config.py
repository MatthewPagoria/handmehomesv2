"""
Railway Production Configuration for HandMeHomes
===============================================

This configuration uses the actual Railway database URLs for production deployment.
"""

import os

class RailwayProductionConfig:
    """Railway production configuration with actual connection URLs"""
    
    # Database Configuration (Railway URLs)
    DATABASE_URL = "postgresql://postgres:mYmhZjJDpPDoWNMERabvZCPLnMsTSXgN@turntable.proxy.rlwy.net:12920/railway"
    REDIS_URL = "redis://default:fZhOFxcBbvnkAdkiEnugOUiECMznqfNI@redis.railway.internal:6379"
    
    # Flask Configuration
    SECRET_KEY = os.environ.get('SECRET_KEY', 'handmehomes-super-secret-production-key-2024-railway')
    
    # SQLAlchemy Configuration
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
        'pool_size': 10,
        'max_overflow': 20,
        'connect_args': {
            'sslmode': 'prefer'
        }
    }
    
    # Redis Configuration
    CACHE_TYPE = "RedisCache"
    CACHE_REDIS_URL = REDIS_URL
    CACHE_DEFAULT_TIMEOUT = 300
    
    # Session Configuration
    SESSION_TYPE = 'redis'
    SESSION_REDIS = REDIS_URL
    SESSION_PERMANENT = False
    SESSION_USE_SIGNER = True
    SESSION_KEY_PREFIX = 'handmehomes:'
    
    # Production Settings
    DEBUG = False
    TESTING = False
    ENV = 'production'
    
    # Security Configuration
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600
    PREFERRED_URL_SCHEME = 'https'
    
    # Logging Configuration
    LOG_LEVEL = 'INFO'
    LOG_TO_STDOUT = True
    
    # Rate Limiting
    RATELIMIT_STORAGE_URL = REDIS_URL
    RATELIMIT_DEFAULT = "100 per hour"
    
    # Keep existing API keys (will be set as environment variables)
    STRIPE_SECRET_KEY = os.environ.get('STRIPE_SECRET_KEY')
    STRIPE_PUBLISHABLE_KEY = os.environ.get('STRIPE_PUBLISHABLE_KEY')
    STRIPE_WEBHOOK_SECRET = os.environ.get('STRIPE_WEBHOOK_SECRET')
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')

class RailwayDevelopmentConfig(RailwayProductionConfig):
    """Development configuration using Railway databases"""
    DEBUG = True
    TESTING = False
    WTF_CSRF_ENABLED = False
    LOG_LEVEL = 'DEBUG'

# Configuration mapping
railway_config = {
    'production': RailwayProductionConfig,
    'development': RailwayDevelopmentConfig,
    'default': RailwayProductionConfig
}

def get_railway_config(config_name=None):
    """Get Railway configuration"""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'production')
    
    return railway_config.get(config_name, RailwayProductionConfig) 