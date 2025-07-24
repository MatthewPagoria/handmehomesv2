# Auth0 Configuration for HandMeHomes
# =====================================

import os
from urllib.parse import urlencode

# Auth0 Application Settings - NEW APPLICATION (Handmehomesreal)
AUTH0_DOMAIN = os.getenv('AUTH0_DOMAIN', "dev-7tiy508e2jxo7yxu.us.auth0.com")
AUTH0_CLIENT_ID = os.getenv('AUTH0_CLIENT_ID', "yuuO1YUkEj2pGDcZDn4a6W4BWrqR5xae")
AUTH0_CLIENT_SECRET = os.getenv('AUTH0_CLIENT_SECRET', "DfxpUkSYtKXjNmOBXCLRiewLnPUTBEGRjTqQGS4ivjUiN3sKluZtEyJ8X13bxY6A")

# Application URLs
AUTH0_CALLBACK_URL = "https://www.handmehomes.com/auth0/callback"
AUTH0_LOGOUT_URL = "https://www.handmehomes.com/"
AUTH0_BASE_URL = "https://www.handmehomes.com"

# Session Configuration
AUTH0_SECRET = os.getenv('AUTH0_SECRET', "handmehomes-auth0-secret-key-2025-production")

# Auth0 API Endpoints
AUTH0_AUTHORIZE_URL = f"https://{AUTH0_DOMAIN}/authorize"
AUTH0_TOKEN_URL = f"https://{AUTH0_DOMAIN}/oauth/token"
AUTH0_USERINFO_URL = f"https://{AUTH0_DOMAIN}/userinfo"
AUTH0_LOGOUT_ENDPOINT = f"https://{AUTH0_DOMAIN}/v2/logout"

# Scopes for user permissions
AUTH0_SCOPE = "openid profile email"

def get_auth0_login_url():
    """Generate Auth0 login URL"""
    params = {
        'response_type': 'code',
        'client_id': AUTH0_CLIENT_ID,
        'redirect_uri': AUTH0_CALLBACK_URL,
        'scope': AUTH0_SCOPE,
        'audience': f"https://{AUTH0_DOMAIN}/userinfo"
    }
    return f"{AUTH0_AUTHORIZE_URL}?{urlencode(params)}"

def get_auth0_logout_url():
    """Generate Auth0 logout URL"""
    params = {
        'client_id': AUTH0_CLIENT_ID,
        'returnTo': AUTH0_LOGOUT_URL
    }
    return f"{AUTH0_LOGOUT_ENDPOINT}?{urlencode(params)}"

# Print configuration status
print(f"🔧 Auth0 Configuration Loaded:")
print(f"   Domain: {AUTH0_DOMAIN}")
print(f"   Client ID: {AUTH0_CLIENT_ID[:8]}...")
print(f"   Callback URL: {AUTH0_CALLBACK_URL}")
print(f"   Logout URL: {AUTH0_LOGOUT_URL}") 