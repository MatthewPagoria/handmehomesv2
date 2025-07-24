from flask import Blueprint, render_template, redirect, url_for, flash, jsonify, request, current_app
from flask_login import login_required, current_user
from functools import wraps
from datetime import datetime

admin = Blueprint('admin', __name__)

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_specific_admin():
            flash('Admin access required', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def init_admin(app):
    """Initialize admin functionality"""
    pass

@admin.route('/')
@admin.route('/admin')
@login_required
@admin_required
def index():
    """Admin dashboard"""
    return render_template('admin/dashboard.html', title='Admin Dashboard')

@admin.route('/api/users')
@login_required
@admin_required
def get_users():
    """Get all users with pagination"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    
    result = current_app.user_service.get_users_paginated(page, per_page)
    
    if result is None:
        return jsonify({'error': 'Failed to load users'}), 500
        
    return jsonify(result)

@admin.route('/api/users/<user_email>/update', methods=['POST'])
@login_required
@admin_required
def update_user(user_email):
    """Update user status, search cap, etc."""
    user = current_app.user_service.get_user(user_email)
    
    if not user:
        return jsonify({'success': False, 'error': 'User not found'}), 404
    
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': 'No update data provided'}), 400

    # Check if this is a hardcoded admin user
    hardcoded_admin_emails = ['matt_pagoria1@baylor.edu']
    is_hardcoded_admin = user_email in hardcoded_admin_emails
    
    update_data = {}
    
    if 'is_verified' in data:
        update_data['is_verified'] = bool(data['is_verified'])
    
    if 'is_admin' in data:
        if is_hardcoded_admin:
            # Don't allow changing admin status for hardcoded admins
            return jsonify({
                'success': False, 
                'error': 'Cannot change admin status for permanent administrators'
            }), 400
        update_data['is_admin'] = bool(data['is_admin'])
    
    if 'search_cap' in data:
        try:
            # Allow None/null for tier-based limits
            if data['search_cap'] is None or data['search_cap'] == '':
                update_data['searches_quota'] = None  # Use tier default
            else:
                search_cap = int(data['search_cap'])
                if search_cap < 0:
                    return jsonify({'success': False, 'error': 'Invalid search cap'}), 400
                update_data['searches_quota'] = search_cap
        except (ValueError, TypeError):
            return jsonify({'success': False, 'error': 'Invalid search cap format'}), 400

    if 'zip_search_cap' in data:
        try:
            # Allow None/null for tier-based limits
            if data['zip_search_cap'] is None or data['zip_search_cap'] == '':
                update_data['zip_search_cap'] = None  # Use tier default
            else:
                zip_search_cap = int(data['zip_search_cap'])
                if zip_search_cap < 0:
                    return jsonify({'success': False, 'error': 'Invalid ZIP search cap'}), 400
                update_data['zip_search_cap'] = zip_search_cap
        except (ValueError, TypeError):
            return jsonify({'success': False, 'error': 'Invalid ZIP search cap format'}), 400

    if not update_data:
        return jsonify({'success': False, 'error': 'No valid update fields provided'}), 400

    success, message = current_app.user_service.update_user(user_email, update_data)
    
    if success:
        # Build detailed success message
        updated_items = []
        if 'searches_quota' in update_data:
            limit_val = update_data['searches_quota']
            if limit_val is None:
                updated_items.append("regular search limit (set to tier default)")
            else:
                updated_items.append(f"regular search limit ({limit_val})")
        if 'zip_search_cap' in update_data:
            limit_val = update_data['zip_search_cap']
            if limit_val is None:
                updated_items.append("ZIP search limit (set to tier default)")
            else:
                updated_items.append(f"ZIP search limit ({limit_val})")
        if 'is_admin' in update_data:
            updated_items.append(f"admin status ({'Admin' if update_data['is_admin'] else 'User'})")
        if 'is_verified' in update_data:
            updated_items.append(f"verification status ({'Verified' if update_data['is_verified'] else 'Unverified'})")
        
        if updated_items:
            detail_message = f"Updated: {', '.join(updated_items)}"
        else:
            detail_message = "User updated successfully"
        
        # Add special message for hardcoded admins
        if is_hardcoded_admin:
            detail_message += ' (admin status is permanent and cannot be changed)'
        
        return jsonify({'success': True, 'message': detail_message})
    else:
        return jsonify({'success': False, 'error': message}), 500

@admin.route('/api/analytics')
@login_required
@admin_required
def get_analytics():
    """Get analytics data"""
    days = request.args.get('days', 30, type=int)
    analytics_data = current_app.user_service.get_analytics(days=days)
    
    if analytics_data is None:
        return jsonify({'error': 'Failed to load analytics'}), 500

    return jsonify(analytics_data)

@admin.route('/api/stats')
@login_required
@admin_required
def get_stats():
    """Get site statistics"""
    today = datetime.utcnow().date()
    analytics_data = current_app.user_service.get_analytics()

    if analytics_data and 'totals' in analytics_data:
        totals = analytics_data['totals']
        return jsonify({
            'date': str(today),
            'total_users': totals.get('total_users', 0),
            'verified_users': totals.get('verified_users', 0),
            'today_visits': 0,  # Placeholder
            'today_signups': 0, # Placeholder
            'searches_performed': 0 # Placeholder
        })
    return jsonify({
        'date': str(today),
        'total_users': 0,
        'verified_users': 0,
        'today_visits': 0,
        'today_signups': 0,
        'searches_performed': 0
    })

@admin.route('/api/users/<user_email>/reset_searches', methods=['POST'])
@login_required
@admin_required
def reset_user_searches(user_email):
    """Reset user's search count"""
    user = current_app.user_service.get_user(user_email)
    
    if not user:
        return jsonify({'success': False, 'error': 'User not found'}), 404
    
    success, message = current_app.user_service.reset_search_count(user_email)

    if success:
        return jsonify({'success': True, 'message': message})
    else:
        return jsonify({'success': False, 'error': message}), 500

# ============================================================================
# SUBSCRIPTION MANAGEMENT ROUTES
# ============================================================================

@admin.route('/subscriptions')
@login_required
@admin_required
def subscription_management():
    """Subscription management dashboard"""
    return render_template('admin/subscriptions.html', title='Subscription Management')

@admin.route('/api/users/<user_email>/grant-searches', methods=['POST'])
@login_required
@admin_required
def grant_bonus_searches(user_email):
    """Grant bonus free searches to a user"""
    try:
        data = request.get_json()
        search_amount = data.get('amount', 5)
        
        if not isinstance(search_amount, int) or search_amount <= 0:
            return jsonify({'success': False, 'error': 'Invalid search amount'}), 400
        
        user_manager = current_app.user_service.user_manager
        success = user_manager.grant_bonus_searches(user_email, search_amount)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Granted {search_amount} bonus searches to {user_email}'
            })
        else:
            return jsonify({'success': False, 'error': 'User not found'}), 404
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin.route('/api/users/<user_email>/trial-flag', methods=['POST'])
@login_required
@admin_required
def set_trial_flag(user_email):
    """Set or remove trial flag for a user"""
    try:
        data = request.get_json()
        is_trial = data.get('is_trial', False)
        
        user_manager = current_app.user_service.user_manager
        success = user_manager.set_trial_flag(user_email, is_trial)
        
        if success:
            status = 'added' if is_trial else 'removed'
            return jsonify({
                'success': True,
                'message': f'Trial flag {status} for {user_email}'
            })
        else:
            return jsonify({'success': False, 'error': 'User not found'}), 404
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin.route('/api/users/<user_email>/flags', methods=['POST'])
@login_required
@admin_required
def set_user_flag(user_email):
    """Set custom flags for a user"""
    try:
        data = request.get_json()
        flag_name = data.get('flag_name')
        flag_value = data.get('flag_value')
        
        if not flag_name:
            return jsonify({'success': False, 'error': 'Flag name is required'}), 400
        
        user_manager = current_app.user_service.user_manager
        success = user_manager.set_user_flag(user_email, flag_name, flag_value)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Flag {flag_name} set for {user_email}'
            })
        else:
            return jsonify({'success': False, 'error': 'User not found'}), 404
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin.route('/api/debug/auth-status')
@login_required
def debug_auth_status():
    """Debug endpoint to check authentication status"""
    try:
        return jsonify({
            'authenticated': current_user.is_authenticated,
            'user_email': current_user.email if current_user.is_authenticated else None,
            'is_admin': getattr(current_user, 'is_admin', False) if current_user.is_authenticated else False,
            'is_specific_admin': current_user.is_specific_admin() if current_user.is_authenticated else False,
            'can_access_admin': current_user.is_specific_admin() if current_user.is_authenticated else False,
            'subscription_tier': getattr(current_user, 'subscription_tier', None) if current_user.is_authenticated else None
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin.route('/api/users/bulk-update', methods=['POST'])
@login_required
@admin_required
def bulk_update_users():
    """Bulk update multiple users at once"""
    try:
        data = request.get_json()
        updates = data.get('updates', {})
        
        if not updates:
            return jsonify({'success': False, 'error': 'No updates provided'}), 400
        
        user_manager = current_app.user_service.user_manager
        updated_count = user_manager.bulk_update_users(updates)
        
        return jsonify({
            'success': True,
            'message': f'Successfully updated {updated_count} users',
            'updated_count': updated_count
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin.route('/api/subscription-analytics')
@login_required
@admin_required
def get_detailed_subscription_analytics():
    """Get detailed subscription analytics for admin dashboard"""
    try:
        user_manager = current_app.user_service.user_manager
        analytics = user_manager.get_subscription_analytics()
        
        return jsonify(analytics)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Update the existing get_all_subscriptions to include new fields
@admin.route('/api/subscriptions')
@login_required
@admin_required
def get_all_subscriptions():
    """Get all users with their subscription information"""
    try:
        users = current_app.user_service.get_all_users()
        subscription_data = []
        
        for user in users:
            subscription_info = {
                'email': user.email,
                'name': getattr(user, 'name', '') or f"{getattr(user, 'first_name', '')} {getattr(user, 'last_name', '')}".strip(),
                'subscription_tier': getattr(user, 'subscription_tier', None),
                'subscription_status': getattr(user, 'subscription_status', None),
                'search_count': getattr(user, 'search_count', 0),
                'search_cap': getattr(user, 'search_cap', 3),
                'freeSearchesRemaining': getattr(user, 'freeSearchesRemaining', 0),
                'flags': getattr(user, 'flags', {}),
                'bonusSearchesGranted': getattr(user, 'bonusSearchesGranted', 0),
                'lastBonusGrantedAt': getattr(user, 'lastBonusGrantedAt', None),
                'stripe_customer_id': getattr(user, 'stripe_customer_id', None),
                'created_at': getattr(user, 'created_at', None),
                'last_login': getattr(user, 'last_login', None),
                'is_trial_user': getattr(user, 'is_trial_user', lambda: False)(),
                'total_searches_available': getattr(user, 'get_total_searches_available', lambda: 0)()
            }
            subscription_data.append(subscription_info)
        
        return jsonify({'subscriptions': subscription_data})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin.route('/api/users/<user_email>/subscription', methods=['POST'])
@login_required
@admin_required 
def update_user_subscription(user_email):
    """Update user's subscription tier and status"""
    try:
        data = request.get_json()
        tier_id = data.get('tier_id')
        status = data.get('status', 'active')
        
        # Validate tier_id
        from subscription.config import SUBSCRIPTION_TIERS
        if tier_id not in SUBSCRIPTION_TIERS:
            return jsonify({'success': False, 'error': 'Invalid subscription tier'}), 400
        
        # Update user subscription
        user_manager = current_app.user_service.user_manager
        success = user_manager.update_user_subscription(user_email, tier_id, status)
        
        if success:
            return jsonify({
                'success': True, 
                'message': f'Updated {user_email} to {tier_id} plan'
            })
        else:
            return jsonify({'success': False, 'error': 'Failed to update subscription'}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin.route('/api/users/<user_email>/subscription', methods=['DELETE'])
@login_required
@admin_required
def cancel_user_subscription(user_email):
    """Cancel user's subscription (set to free tier)"""
    try:
        user_manager = current_app.user_service.user_manager
        success = user_manager.update_user_subscription(user_email, 'free', 'active')
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Cancelled subscription for {user_email} - moved to free tier'
            })
        else:
            return jsonify({'success': False, 'error': 'Failed to cancel subscription'}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin.route('/api/users/<user_email>/search-limit', methods=['POST'])
@login_required
@admin_required
def update_user_search_limit(user_email):
    """Update user's search limit"""
    try:
        data = request.get_json()
        search_cap = data.get('search_cap')
        
        if search_cap is None or not isinstance(search_cap, int) or search_cap < 0:
            return jsonify({'success': False, 'error': 'Invalid search cap'}), 400
        
        success, message = current_app.user_service.update_user(user_email, {'search_cap': search_cap})
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Updated search limit for {user_email} to {search_cap}'
            })
        else:
            return jsonify({'success': False, 'error': message}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin.route('/api/subscription-stats')
@login_required
@admin_required
def get_subscription_stats():
    """Get subscription statistics for admin dashboard"""
    try:
        user_manager = current_app.user_service.user_manager
        analytics = user_manager.get_subscription_analytics()
        
        # Transform analytics data to match frontend expectations
        stats = {
            'total_users': analytics['total_users'],
            'free_users': analytics['tier_distribution']['free'],
            'starter_users': analytics['tier_distribution']['starter'],
            'pro_users': analytics['tier_distribution']['pro'],
            'enterprise_users': analytics['tier_distribution']['enterprise'],
            'no_plan_users': analytics['tier_distribution']['no_plan'],
            'trial_users': analytics['trial_users'],
            'total_searches_used': analytics['total_searches_used'],
            'total_search_capacity': analytics['total_search_capacity'],
            'total_bonus_searches_granted': analytics['total_bonus_searches_granted'],
            'users_with_bonus_searches': analytics['users_with_bonus_searches'],
            'estimated_monthly_revenue': analytics['revenue_estimate'],
            'estimated_annual_revenue': analytics['revenue_estimate'] * 12
        }
        
        return jsonify(stats)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@admin.route('/api/users/<user_email>/grant-trial', methods=['POST'])
@login_required
@admin_required
def grant_user_trial(user_email):
    """Grant a trial subscription to a user"""
    try:
        data = request.get_json()
        trial_plan = data.get('trial_plan')
        trial_days = data.get('trial_days', 7)
        reason = data.get('reason', 'Admin granted trial')
        
        if not trial_plan:
            return jsonify({'success': False, 'error': 'Trial plan is required'}), 400
        
        if trial_plan not in ['starter', 'pro', 'enterprise']:
            return jsonify({'success': False, 'error': 'Invalid trial plan'}), 400
        
        if not isinstance(trial_days, int) or trial_days < 1 or trial_days > 90:
            return jsonify({'success': False, 'error': 'Trial days must be between 1 and 90'}), 400
        
        user_manager = current_app.user_service.user_manager
        
        # Check if user exists
        user = user_manager.get_user(user_email)
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404
        
        # Grant trial
        success, message = user_manager.grant_trial(
            user_email=user_email,
            trial_plan=trial_plan,
            trial_days=trial_days,
            granted_by=current_user.email,
            reason=reason
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': message,
                'trial_plan': trial_plan,
                'trial_days': trial_days
            })
        else:
            return jsonify({'success': False, 'error': message}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@admin.route('/api/users/<user_email>/end-trial', methods=['POST'])
@login_required
@admin_required
def end_user_trial(user_email):
    """Manually end a user's trial"""
    try:
        user_manager = current_app.user_service.user_manager
        
        success, message = user_manager.end_trial(
            user_email=user_email,
            ended_by=current_user.email
        )
        
        if success:
            return jsonify({'success': True, 'message': message})
        else:
            return jsonify({'success': False, 'error': message}), 500
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
