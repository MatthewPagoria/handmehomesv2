# Auth0 Service for HandMeHomes - COMPLETE REBUILD
# ================================================

import requests
import json
from urllib.parse import urlencode
from datetime import datetime
from auth0_config import (
    AUTH0_DOMAIN, AUTH0_CLIENT_ID, AUTH0_CLIENT_SECRET,
    AUTH0_CALLBACK_URL, AUTH0_TOKEN_URL, AUTH0_USERINFO_URL,
    get_auth0_login_url, get_auth0_logout_url
)

class Auth0Service:
    """Complete Auth0 service for HandMeHomes authentication"""
    
    def __init__(self):
        self.domain = AUTH0_DOMAIN
        self.client_id = AUTH0_CLIENT_ID
        self.client_secret = AUTH0_CLIENT_SECRET
        self.callback_url = AUTH0_CALLBACK_URL
        
        print(f"🔧 Auth0 Service initialized:")
        print(f"   Domain: {self.domain}")
        print(f"   Client ID: {self.client_id[:8]}...")
        print(f"   Callback URL: {self.callback_url}")
    
    def get_login_url(self):
        """Get the Auth0 login URL"""
        return get_auth0_login_url()
    
    def get_logout_url(self):
        """Get the Auth0 logout URL"""
        return get_auth0_logout_url()
    
    def exchange_code_for_tokens(self, authorization_code):
        """Exchange authorization code for access and ID tokens"""
        try:
            payload = {
                'grant_type': 'authorization_code',
                'client_id': self.client_id,
                'client_secret': self.client_secret,
                'code': authorization_code,
                'redirect_uri': self.callback_url
            }
            
            headers = {'content-type': 'application/x-www-form-urlencoded'}
            
            print(f"🔄 Exchanging code for tokens...")
            print(f"   Token URL: {AUTH0_TOKEN_URL}")
            print(f"   Client ID: {self.client_id[:8]}...")
            print(f"   Callback URL: {self.callback_url}")
            
            response = requests.post(AUTH0_TOKEN_URL, 
                                   data=payload, 
                                   headers=headers)
            
            if response.status_code == 200:
                tokens = response.json()
                print(f"✅ Token exchange successful")
                return tokens
            else:
                print(f"❌ Token exchange failed: {response.status_code} - {response.text}")
                print(f"   Response headers: {dict(response.headers)}")
                return None
                
        except Exception as e:
            print(f"❌ Error exchanging code for tokens: {e}")
            return None
    
    def get_user_info(self, access_token):
        """Get user information from Auth0"""
        try:
            headers = {'Authorization': f'Bearer {access_token}'}
            
            print(f"🔄 Getting user info from Auth0...")
            response = requests.get(AUTH0_USERINFO_URL, headers=headers)
            
            if response.status_code == 200:
                user_info = response.json()
                print(f"✅ User info retrieved: {user_info.get('email', 'No email')}")
                return user_info
            else:
                print(f"❌ Failed to get user info: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"❌ Error getting user info: {e}")
            return None
    
    def create_or_update_user_in_database(self, auth0_user_info):
        """Create or update user in PostgreSQL database using DatabaseUserManager"""
        try:
            from flask import current_app
            
            # Get the user manager from the app
            user_manager = current_app.user_service.user_manager
            
            # Extract user data from Auth0
            email = auth0_user_info.get('email')
            auth0_user_id = auth0_user_info.get('sub')
            name = auth0_user_info.get('name', '')
            given_name = auth0_user_info.get('given_name', '')
            family_name = auth0_user_info.get('family_name', '')
            
            print(f"🔄 Processing Auth0 user info:")
            print(f"   Email: {email}")
            print(f"   Auth0 ID: {auth0_user_id}")
            print(f"   Name: {name}")
            print(f"   Given name: {given_name}")
            print(f"   Family name: {family_name}")
            
            # Handle case where email is not available (Facebook users)
            if not email:
                print(f"⚠️ No email found in Auth0 user info")
                # Try to get email from metadata or create a placeholder
                if auth0_user_id:
                    # Check if user exists by Auth0 ID
                    existing_user = user_manager.get_user_by_auth0_id(auth0_user_id)
                    if existing_user:
                        print(f"✅ Found existing user by Auth0 ID: {existing_user.email}")
                        email = existing_user.email
                    else:
                        # Create a placeholder email for Facebook users without email
                        email = f"{auth0_user_id}@facebook.user"
                        print(f"📧 Created placeholder email: {email}")
                else:
                    print(f"❌ No Auth0 ID available, cannot create user")
                    return None
            
            # Check if user exists by email first
            existing_user = user_manager.get_user(email)
            
            if existing_user:
                # Update existing user with Auth0 info
                update_data = {
                    'auth0_user_id': auth0_user_id,
                    'auth0_metadata': json.dumps(auth0_user_info),
                    'name': name or existing_user.name,
                    'last_auth0_sync': datetime.utcnow().isoformat(),
                    'is_verified': True  # Auth0 users are pre-verified
                }
                
                print(f"🔄 Updating existing user: {email}")
                success = user_manager.update_user(email, **update_data)
                if success:
                    user = user_manager.get_user(email)
                    print(f"✅ User updated successfully: {email}")
                    return user
                else:
                    print(f"❌ Failed to update user: {email}")
                    return None
            else:
                # Create new user
                username = email.split('@')[0] if email else 'user'
                
                user_data = {
                    'username': username,
                    'email': email,
                    'password': None,  # No password for Auth0 users
                    'first_name': given_name,
                    'last_name': family_name,
                    'name': name,
                    'auth0_user_id': auth0_user_id,
                    'auth0_metadata': json.dumps(auth0_user_info),
                    'is_verified': True  # Auth0 users are pre-verified
                }
                
                print(f"🔄 Creating new user with data:")
                for key, value in user_data.items():
                    if key != 'password':
                        print(f"   {key}: {value}")
                
                success = user_manager.add_user(**user_data)
                if success:
                    user = user_manager.get_user(email)
                    print(f"✅ User created successfully: {email}")
                    return user
                else:
                    print(f"❌ Failed to create user: {email}")
                    return None
            
        except Exception as e:
            print(f"❌ Error creating/updating user in database: {e}")
            import traceback
            print(traceback.format_exc())
            return None
    
    def validate_token(self, token):
        """Validate Auth0 token (basic validation)"""
        try:
            if token and len(token) > 10:
                return True
            return False
        except Exception as e:
            print(f"❌ Error validating token: {e}")
            return False

# Global Auth0 service instance
auth0_service = Auth0Service() 