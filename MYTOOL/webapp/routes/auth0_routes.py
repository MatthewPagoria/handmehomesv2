# Auth0 Routes for HandMeHomes - COMPLETE REBUILD
# ===============================================

from flask import Blueprint, redirect, request, session, url_for, flash, current_app
from flask_login import login_user, logout_user, current_user
from services.auth0_service import auth0_service
from database_user_service import DatabaseUser
from datetime import datetime
import json

# Create Auth0 blueprint
auth0_bp = Blueprint('auth0', __name__)

@auth0_bp.route('/login')
def login():
    """Redirect to Auth0 login"""
    if current_user.is_authenticated:
        print(f"🔄 User already authenticated: {current_user.email}")
        return redirect(url_for('index'))
    
    # Store the intended destination
    next_page = request.args.get('next')
    if next_page:
        session['next'] = next_page
        print(f"🔄 Stored next page: {next_page}")
    
    # Get Auth0 login URL
    login_url = auth0_service.get_login_url()
    print(f"🔄 Redirecting to Auth0 login: {login_url}")
    
    # Redirect to Auth0
    return redirect(login_url)

@auth0_bp.route('/callback')
def callback():
    """Handle Auth0 callback"""
    try:
        print(f"🔄 Auth0 callback received")
        
        # Get the authorization code from Auth0
        code = request.args.get('code')
        error = request.args.get('error')
        error_description = request.args.get('error_description')
        
        if error:
            print(f"❌ Auth0 error: {error} - {error_description}")
            flash(f'Authentication error: {error_description or error}', 'error')
            return redirect(url_for('index'))
        
        if not code:
            print(f"❌ No authorization code received")
            flash('No authorization code received from Auth0', 'error')
            return redirect(url_for('index'))
        
        print(f"🔄 Authorization code received: {code[:10]}...")
        
        # Exchange code for tokens
        tokens = auth0_service.exchange_code_for_tokens(code)
        if not tokens:
            print(f"❌ Failed to exchange code for tokens")
            flash('Failed to exchange authorization code for tokens', 'error')
            return redirect(url_for('index'))
        
        # Get user info from Auth0
        user_info = auth0_service.get_user_info(tokens['access_token'])
        if not user_info:
            print(f"❌ Failed to get user info from Auth0")
            flash('Failed to get user information from Auth0', 'error')
            return redirect(url_for('index'))
        
        print(f"🔄 User info received: {user_info.get('email', 'No email')}")
        
        # Store tokens in session (for API calls)
        session['auth0_access_token'] = tokens['access_token']
        session['auth0_id_token'] = tokens.get('id_token')
        
        # Create or update user in database
        user = auth0_service.create_or_update_user_in_database(user_info)
        if not user:
            print(f"❌ Failed to create/update user in database")
            flash('Failed to create or update user in database', 'error')
            return redirect(url_for('index'))
        
        # Log the user in
        login_user(user)
        print(f"✅ User logged in: {user.email}")
        
        # Update last login
        from flask import current_app
        current_app.user_service.user_manager.update_user(
            user.email, 
            last_login=datetime.utcnow().isoformat()
        )
        
        # Redirect to intended destination or home
        next_page = session.pop('next', None)
        if next_page:
            print(f"🔄 Redirecting to intended destination: {next_page}")
            return redirect(next_page)
        
        print(f"✅ Auth0 authentication successful for: {user.email}")
        flash(f'Welcome to HandMeHomes, {user.name}!', 'success')
        return redirect(url_for('index'))
        
    except Exception as e:
        print(f"❌ Auth0 callback error: {e}")
        import traceback
        print(traceback.format_exc())
        flash('An error occurred during authentication', 'error')
        return redirect(url_for('index'))

@auth0_bp.route('/logout')
def logout():
    """Logout user and redirect to Auth0 logout"""
    if current_user.is_authenticated:
        print(f"🔄 Logging out user: {current_user.email}")
        # Clear session data
        session.clear()
        logout_user()
    
    # Redirect to Auth0 logout
    logout_url = auth0_service.get_logout_url()
    print(f"🔄 Redirecting to Auth0 logout: {logout_url}")
    return redirect(logout_url)

@auth0_bp.route('/profile')
def profile():
    """Display user profile with Auth0 information"""
    if not current_user.is_authenticated:
        flash('Please log in to view your profile', 'info')
        return redirect(url_for('auth0.login'))
    
    # Get Auth0 metadata
    auth0_metadata = {}
    try:
        if hasattr(current_user, 'auth0_metadata') and current_user.auth0_metadata:
            auth0_metadata = json.loads(current_user.auth0_metadata)
    except:
        pass
    
    profile_data = {
        'user_id': current_user.id,
        'email': current_user.email,
        'name': current_user.name,
        'subscription_tier': current_user.subscription_tier,
        'is_admin': current_user.is_admin,
        'auth0_user_id': getattr(current_user, 'auth0_user_id', None),
        'auth0_metadata': auth0_metadata,
        'last_login': current_user.last_login.isoformat() if current_user.last_login else None
    }
    
    return profile_data

@auth0_bp.route('/auth0/webhook', methods=['POST'])
def auth0_webhook():
    """Handle Auth0 webhooks for user updates"""
    try:
        # Verify webhook signature (implement proper verification in production)
        data = request.get_json()
        
        if not data:
            return {'error': 'No data received'}, 400
        
        event_type = data.get('type')
        print(f"🔄 Auth0 webhook received: {event_type}")
        
        if event_type == 'user.updated':
            # Handle user profile updates
            user_id = data.get('user_id')
            user_info = data.get('user', {})
            
            # Find user by Auth0 ID
            user_manager = current_app.user_service.user_manager
            user = user_manager.get_user_by_auth0_id(user_id)
            
            if user:
                # Update user metadata
                update_data = {
                    'auth0_metadata': json.dumps(user_info),
                    'last_auth0_sync': datetime.utcnow().isoformat()
                }
                user_manager.update_user(user.email, **update_data)
                current_app.logger.info(f'Updated user {user.email} from Auth0 webhook')
                print(f"✅ User updated from webhook: {user.email}")
        
        return {'status': 'success'}, 200
        
    except Exception as e:
        print(f"❌ Auth0 webhook error: {e}")
        current_app.logger.error(f'Auth0 webhook error: {e}')
        return {'error': 'Internal server error'}, 500

# Helper function to check if user is authenticated via Auth0
def is_auth0_authenticated():
    """Check if current user is authenticated via Auth0"""
    return current_user.is_authenticated and hasattr(current_user, 'auth0_user_id') and current_user.auth0_user_id

# Helper function to get Auth0 user metadata
def get_auth0_user_metadata():
    """Get current user's Auth0 metadata"""
    if current_user.is_authenticated and hasattr(current_user, 'auth0_metadata') and current_user.auth0_metadata:
        try:
            return json.loads(current_user.auth0_metadata)
        except:
            return {}
    return {} 