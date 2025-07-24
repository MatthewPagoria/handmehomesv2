from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, jsonify
from flask_login import login_required, current_user
from datetime import datetime
from message_manager import MessageManager
from database_user_service import DatabaseUserManager
import json
import os
from railway_config import RailwayProductionConfig

# Initialize database user manager for user operations only
db_url = os.environ.get('DATABASE_URL') or RailwayProductionConfig.DATABASE_URL

messages = Blueprint('messages', __name__)

def get_user_manager():
    """Get the user manager instance for user operations"""
    try:
        # Only try PostgreSQL if the URL looks like a PostgreSQL connection string
        if db_url and 'postgresql' in db_url.lower():
            return DatabaseUserManager(db_url)
        else:
            # Fall back to file-based user manager for SQLite/local development
            from user_accounts_manager import FileBasedUserManager
            return FileBasedUserManager()
    except Exception as e:
        # Fall back to file-based user manager if database connection fails
        from user_accounts_manager import FileBasedUserManager
        return FileBasedUserManager()

# Initialize managers lazily
user_manager = None

def get_user_manager_instance():
    """Get or create the user manager instance"""
    global user_manager
    if user_manager is None:
        user_manager = get_user_manager()
    return user_manager

# Initialize the message manager with absolute paths for message operations
try:
    # Use app directory for file storage (Railway deployment fix)
    app_root = os.path.dirname(__file__)  # /app directory
    messages_file = os.path.join(app_root, 'support_messages.json')
    replies_file = os.path.join(app_root, 'support_replies.json')
    
    message_manager = MessageManager(messages_file, replies_file)
    print(f"[INFO] Support messaging system initialized successfully")
    print(f"[INFO] Messages file: {messages_file}")
    print(f"[INFO] Replies file: {replies_file}")
except Exception as e:
    print(f"[ERROR] Failed to initialize message manager: {e}")
    raise

@messages.route('/messages')
@login_required
def user_messages():
    """User messages page - shows user's support tickets"""
    user_messages = message_manager.get_user_messages(current_user.email)
    
    # Mark messages as read when user views them
    for msg in user_messages:
        if msg.unread_by_user:
            message_manager.mark_message_read_by_user(msg.message_id, current_user.email)
    
    return render_template('messages/user_messages.html', messages=user_messages)

@messages.route('/messages/<message_id>')
@login_required
def view_message(message_id):
    """View a specific message and its replies"""
    message = message_manager.get_message(message_id)
    
    if not message:
        flash('Message not found.', 'error')
        return redirect(url_for('messages.user_messages'))
    
    # Check if user has permission to view this message
    if not current_user.is_specific_admin() and message.user_email != current_user.email:
        flash('You do not have permission to view this message.', 'error')
        return redirect(url_for('messages.user_messages'))
    
    # Get replies for this message
    replies = message_manager.get_message_replies(message_id)
    
    # Mark message as read
    if message.user_email == current_user.email:
        message_manager.mark_message_read_by_user(message_id, current_user.email)
    elif current_user.is_specific_admin():
        message_manager.mark_message_read_by_admin(message_id)
    
    return render_template('messages/view_message.html', message=message, replies=replies)

@messages.route('/messages/create', methods=['GET', 'POST'])
@login_required
def create_message():
    """Create a new support message"""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        body = request.form.get('body', '').strip()
        priority = request.form.get('priority', 'medium')
        
        if not title or not body:
            flash('Title and message body are required', 'error')
            return render_template('messages/create_message.html')
        
        # Ensure we have a valid user email
        if not current_user.email:
            flash('User email not found. Please log in again.', 'error')
            return redirect(url_for('auth0.login'))
        
        success, result = message_manager.create_message(
            user_email=current_user.email,
            title=title,
            body=body,
            priority=priority
        )
        
        if success:
            # Send automated welcome message
            try:
                message_manager.send_automated_welcome_message(result)
                print(f"[INFO] Automated welcome message sent for ticket {result}")
            except Exception as e:
                print(f"[WARNING] Failed to send automated welcome message: {e}")
            
            flash('Your message has been sent successfully! Our support team will review it soon.', 'success')
            if current_user.is_specific_admin():
                return redirect(url_for('messages.admin_messages'))
            else:
                return redirect(url_for('messages.user_messages'))
        else:
            flash(f'Error creating message: {result}', 'error')
    
    return render_template('messages/create_message.html')

@messages.route('/messages/<message_id>/reply', methods=['POST'])
@login_required
def reply_to_message(message_id):
    """Reply to a message"""
    message = message_manager.get_message(message_id)
    
    if not message:
        return jsonify({'success': False, 'error': 'Message not found'}), 404
    
    # Check permissions
    if not current_user.is_specific_admin() and message.user_email != current_user.email:
        return jsonify({'success': False, 'error': 'Permission denied'}), 403
    
    # Prevent replies to closed tickets (except for admin internal notes)
    if message.status == 'closed' and not current_user.is_specific_admin():
        return jsonify({'success': False, 'error': 'Cannot reply to closed tickets. Please create a new support ticket if you need further assistance.'}), 403
    
    body = request.json.get('body', '').strip()
    is_internal = request.json.get('is_internal', False)
    
    if not body:
        return jsonify({'success': False, 'error': 'Reply body is required'}), 400
    
    success, result = message_manager.create_reply(
        message_id=message_id,
        author_email=current_user.email,
        body=body,
        is_admin=current_user.is_specific_admin(),
        is_internal=is_internal
    )
    
    if success:
        return jsonify({'success': True, 'reply_id': result})
    else:
        return jsonify({'success': False, 'error': result}), 500

@messages.route('/admin/messages')
@login_required
def admin_messages():
    """Admin messages page - shows all support tickets"""
    if not current_user.is_specific_admin():
        flash('Admin access required', 'error')
        return redirect(url_for('messages.user_messages'))
    
    # Debug: Print current user and admin status
    print(f"[DEBUG] Admin user: {current_user.email}")
    print(f"[DEBUG] Is admin: {current_user.is_specific_admin()}")
    
    # Get filter parameters
    status_filter = request.args.get('status', 'all')
    priority_filter = request.args.get('priority', 'all')
    
    print(f"[DEBUG] Filters requested - Status: '{status_filter}', Priority: '{priority_filter}'")
    
    all_messages = message_manager.get_all_messages()
    
    # Debug: Print message count and details
    print(f"[DEBUG] Total messages found: {len(all_messages)}")
    for msg in all_messages:
        print(f"[DEBUG] Message: {msg.message_id} - {msg.title} - Status: '{msg.status}' - Priority: '{msg.priority}'")
    
    # Apply filters
    if status_filter != 'all':
        print(f"[DEBUG] Applying status filter: '{status_filter}'")
        filtered_by_status = [msg for msg in all_messages if msg.status == status_filter]
        print(f"[DEBUG] Messages after status filter: {len(filtered_by_status)}")
        all_messages = filtered_by_status
    
    if priority_filter != 'all':
        print(f"[DEBUG] Applying priority filter: '{priority_filter}'")
        filtered_by_priority = [msg for msg in all_messages if msg.priority == priority_filter]
        print(f"[DEBUG] Messages after priority filter: {len(filtered_by_priority)}")
        all_messages = filtered_by_priority
    
    print(f"[DEBUG] Final filtered messages count: {len(all_messages)}")
    
    # Get statistics
    stats = message_manager.get_message_statistics()
    print(f"[DEBUG] Stats: {stats}")
    
    return render_template('messages/admin_messages.html', 
                         messages=all_messages, 
                         stats=stats,
                         status_filter=status_filter,
                         priority_filter=priority_filter)

@messages.route('/admin/messages/<message_id>/status', methods=['POST'])
@login_required
def update_message_status(message_id):
    """Update message status (admin only)"""
    if not current_user.is_specific_admin():
        return jsonify({'success': False, 'error': 'Admin access required'}), 403
    
    new_status = request.json.get('status')
    
    if new_status not in ['open', 'in_progress', 'resolved', 'closed']:
        return jsonify({'success': False, 'error': 'Invalid status'}), 400
    
    current_message = message_manager.get_message(message_id)
    if not current_message:
        return jsonify({'success': False, 'error': 'Message not found'}), 404
    
    old_status = current_message.status
    
    success = message_manager.update_message_status(
        message_id=message_id,
        status=new_status,
        admin_email=current_user.email
    )
    
    if success:
        # Send automated closure message if ticket is being closed
        if new_status == 'closed' and old_status != 'closed':
            try:
                message_manager.send_automated_closure_message(message_id)
                print(f"[INFO] Automated closure message sent for ticket {message_id}")
            except Exception as e:
                print(f"[WARNING] Failed to send automated closure message: {e}")
        
        return jsonify({'success': True})
    else:
        return jsonify({'success': False, 'error': 'Failed to update status'}), 500

@messages.route('/admin/messages/<message_id>/delete', methods=['POST'])
@login_required
def delete_message(message_id):
    """Delete a message (admin only)"""
    if not current_user.is_specific_admin():
        return jsonify({'success': False, 'error': 'Admin access required'}), 403
    
    success = message_manager.delete_message(message_id)
    
    if success:
        return jsonify({'success': True})
    else:
        return jsonify({'success': False, 'error': 'Failed to delete message'}), 500

@messages.route('/messages/<message_id>/delete', methods=['POST'])
@login_required
def delete_user_message(message_id):
    """Delete a user's own message"""
    message = message_manager.get_message(message_id)
    
    if not message:
        return jsonify({'success': False, 'error': 'Message not found'}), 404
    
    # Check if user can delete this message (only their own messages)
    if message.user_email != current_user.email:
        return jsonify({'success': False, 'error': 'You can only delete your own messages'}), 403
    
    success = message_manager.delete_message(message_id)
    
    if success:
        return jsonify({'success': True})
    else:
        return jsonify({'success': False, 'error': 'Failed to delete message'}), 500

# API Routes
@messages.route('/api/messages/unread-count')
@login_required
def get_unread_count():
    """Get unread message count for current user"""
    count = message_manager.get_unread_count_for_user(current_user.email)
    return jsonify({'count': count})

@messages.route('/api/messages/admin/unread-count')
@login_required
def get_admin_unread_count():
    """Get unread message count for admin"""
    if not current_user.is_specific_admin():
        return jsonify({'error': 'Admin access required'}), 403
    
    count = message_manager.get_unread_count_for_admin()
    return jsonify({'count': count})

@messages.route('/api/messages/search')
@login_required
def search_messages():
    """Search messages"""
    query = request.args.get('q', '').strip()
    
    if not query:
        return jsonify({'results': []})
    
    if current_user.is_specific_admin():
        results = message_manager.search_messages(query)
    else:
        results = message_manager.search_messages(query, current_user.email)
    
    # Convert to JSON format
    results_json = []
    for msg in results:
        results_json.append({
            'message_id': msg.message_id,
            'title': msg.title,
            'body': msg.body[:200] + '...' if len(msg.body) > 200 else msg.body,
            'status': msg.status,
            'priority': msg.priority,
            'created_at': msg.created_at,
            'user_email': msg.user_email if current_user.is_specific_admin() else None
        })
    
    return jsonify({'results': results_json})

@messages.route('/api/messages/stats')
@login_required
def get_message_stats():
    """Get message statistics (admin only)"""
    if not current_user.is_specific_admin():
        return jsonify({'error': 'Admin access required'}), 403
    
    stats = message_manager.get_message_statistics()
    return jsonify(stats)

@messages.route('/debug/messages')
@login_required
def debug_messages_route():
    """Debug route to test message system"""
    print(f"[DEBUG] Debug route accessed by: {current_user.email}")
    print(f"[DEBUG] Is admin: {current_user.is_specific_admin()}")
    
    # Test message manager directly
    try:
        all_messages = message_manager.get_all_messages()
        print(f"[DEBUG] MessageManager found {len(all_messages)} messages")
        
        debug_info = {
            'current_user': current_user.email,
            'is_admin': current_user.is_specific_admin(),
            'messages_count': len(all_messages),
            'messages': []
        }
        
        for msg in all_messages:
            debug_info['messages'].append({
                'id': msg.message_id,
                'title': msg.title,
                'user': msg.user_email,
                'status': msg.status,
                'priority': msg.priority,
                'unread_by_admin': msg.unread_by_admin
            })
            
        stats = message_manager.get_message_statistics()
        debug_info['stats'] = stats
        
        return f"<pre>{json.dumps(debug_info, indent=2)}</pre>"
        
    except Exception as e:
        import traceback
        return f"<pre>Error: {str(e)}\n\nTraceback:\n{traceback.format_exc()}</pre>"

@messages.route('/admin/messages-simple')
@login_required
def admin_messages_simple():
    """Simple admin messages page - bypasses template issues"""
    if not current_user.is_specific_admin():
        return "Access denied - admin required", 403
    
    try:
        all_messages = message_manager.get_all_messages()
        stats = message_manager.get_message_statistics()
        
        # Create simple HTML directly
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Admin Messages - Simple View</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }}
                .container {{ max-width: 1000px; margin: 0 auto; background: white; padding: 20px; border-radius: 10px; }}
                .message {{ border: 1px solid #ddd; padding: 15px; margin: 10px 0; border-radius: 5px; background: #fafafa; }}
                .message-header {{ font-weight: bold; color: #333; font-size: 1.2em; }}
                .message-meta {{ font-size: 0.9em; color: #666; margin: 5px 0; }}
                .message-body {{ margin: 10px 0; line-height: 1.4; }}
                .stats {{ background: #e3f2fd; padding: 15px; margin: 20px 0; border-radius: 5px; }}
                .success {{ background: #d4edda; color: #155724; padding: 10px; border-radius: 5px; margin-bottom: 20px; }}
                .unread {{ background: #fff3cd; border-left: 4px solid #ffc107; }}
                .actions {{ margin-top: 10px; }}
                .btn {{ padding: 5px 10px; margin: 2px; background: #007bff; color: white; border: none; border-radius: 3px; cursor: pointer; }}
                .btn-danger {{ background: #dc3545; }}
                .btn-success {{ background: #28a745; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🔧 Admin Messages - Simple View</h1>
                
                <div class="success">
                    ✅ SUCCESS: Found {len(all_messages)} message(s) in the system!
                </div>
                
                <div class="stats">
                    <h3>📊 Statistics</h3>
                    <p><strong>Total Messages:</strong> {stats['total_messages']}</p>
                    <p><strong>Open Messages:</strong> {stats['open_messages']}</p>
                    <p><strong>Unread by Admin:</strong> {stats['unread_by_admin']}</p>
                    <p><strong>Priority Breakdown:</strong> 
                       Low: {stats['by_priority']['low']}, 
                       Medium: {stats['by_priority']['medium']}, 
                       High: {stats['by_priority']['high']}, 
                       Urgent: {stats['by_priority']['urgent']}
                    </p>
                </div>
                
                <h2>📝 Messages</h2>
        """
        
        if all_messages:
            for message in all_messages:
                unread_class = "unread" if message.unread_by_admin else ""
                html += f"""
                <div class="message {unread_class}">
                    <div class="message-header">{message.title}</div>
                    <div class="message-meta">
                        <strong>From:</strong> {message.user_email} | 
                        <strong>Status:</strong> {message.status} | 
                        <strong>Priority:</strong> {message.priority} | 
                        <strong>Created:</strong> {message.created_at}
                    </div>
                    <div class="message-body">{message.body}</div>
                    {"<div style='color: #e74c3c; font-weight: bold;'>🔴 UNREAD BY ADMIN</div>" if message.unread_by_admin else ""}
                    <div class="actions">
                        <button class="btn" onclick="updateStatus('{message.message_id}', 'in_progress')">Mark In Progress</button>
                        <button class="btn btn-success" onclick="updateStatus('{message.message_id}', 'resolved')">Mark Resolved</button>
                        <button class="btn btn-danger" onclick="deleteMessage('{message.message_id}')">Delete</button>
                        <a href="/messages/{message.message_id}" class="btn">View Details</a>
                    </div>
                </div>
                """
        else:
            html += "<p>No messages found.</p>"
            
        html += """
                <div style="margin-top: 30px; padding: 15px; background: #f8f9fa; border-radius: 5px;">
                    <h3>🔗 Navigation</h3>
                    <p><a href="/admin/messages">← Back to Regular Admin Messages</a></p>
                    <p><a href="/admin">← Back to Admin Dashboard</a></p>
                </div>
            </div>
            
            <script>
                function updateStatus(messageId, newStatus) {
                    fetch(`/admin/messages/${messageId}/status`, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ status: newStatus })
                    })
                    .then(response => response.json())
                    .then(data => {
                        if (data.success) {
                            location.reload();
                        } else {
                            alert('Error updating status: ' + data.error);
                        }
                    });
                }
                
                function deleteMessage(messageId) {
                    if (confirm('Are you sure you want to delete this message?')) {
                        fetch(`/admin/messages/${messageId}/delete`, {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' }
                        })
                        .then(response => response.json())
                        .then(data => {
                            if (data.success) {
                                location.reload();
                            } else {
                                alert('Error deleting message: ' + data.error);
                            }
                        });
                    }
                }
            </script>
        </body>
        </html>
        """
        
        return html
        
    except Exception as e:
        import traceback
        return f"<pre>Error: {str(e)}\n\nTraceback:\n{traceback.format_exc()}</pre>"

def format_datetime(dt_string):
    """Format datetime string for display"""
    try:
        dt = datetime.fromisoformat(dt_string)
        return dt.strftime('%B %d, %Y at %I:%M %p')
    except:
        return dt_string

def time_ago(dt_string):
    """Calculate time ago from datetime string"""
    try:
        dt = datetime.fromisoformat(dt_string)
        now = datetime.utcnow()
        diff = now - dt
        
        if diff.days > 7:
            return dt.strftime('%B %d, %Y')
        elif diff.days > 0:
            return f"{diff.days} day{'s' if diff.days > 1 else ''} ago"
        elif diff.seconds > 3600:
            hours = diff.seconds // 3600
            return f"{hours} hour{'s' if hours > 1 else ''} ago"
        elif diff.seconds > 60:
            minutes = diff.seconds // 60
            return f"{minutes} minute{'s' if minutes > 1 else ''} ago"
        else:
            return "Just now"
    except:
        return dt_string

# Template filters
@messages.app_template_filter('format_datetime')
def format_datetime_filter(dt_string):
    return format_datetime(dt_string)

@messages.app_template_filter('time_ago')
def time_ago_filter(dt_string):
    return time_ago(dt_string) 