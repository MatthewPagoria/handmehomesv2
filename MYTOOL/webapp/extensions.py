import os
from flask_login import LoginManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# Initialize extensions
login = LoginManager()
limiter = Limiter(key_func=get_remote_address)

def init_app(app):
    """Initialize Flask extensions"""
    login.init_app(app)
    
    # Configure Flask-Limiter to use Redis if available (fixes in-memory storage warning)
    redis_url = os.environ.get('REDIS_URL') or app.config.get('RATELIMIT_STORAGE_URL')
    if redis_url:
        # Configure limiter to use Redis storage
        from flask_limiter.util import get_remote_address
        limiter = Limiter(
            key_func=get_remote_address,
            storage_uri=redis_url,
            default_limits=["100 per hour"]
        )
        print("✅ Flask-Limiter configured with Redis storage")
    else:
        print("⚠️ Flask-Limiter using in-memory storage (Redis not available)")
    
    limiter.init_app(app)

    # Setup login manager - Using Auth0
    login.login_view = 'auth0.login'
    login.login_message = 'Please log in to access this page.'
    login.login_message_category = 'info'
