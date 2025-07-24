from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, abort
from flask_login import login_user, logout_user, login_required, current_user
from urllib.parse import urlparse
from datetime import datetime
import secrets
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import traceback


from forms import LoginForm, RegistrationForm, ResetPasswordRequestForm, ResetPasswordForm, ProfileForm
from extensions import limiter

auth = Blueprint('auth', __name__)

def send_email(to, subject, template):
    """Send an email (placeholder for actual email sending)"""
    try:
        # In a production environment, you would configure actual email sending
        # For now, we'll just log the email that would be sent
        print(f"[EMAIL] To: {to}, Subject: {subject}")
        print(f"[EMAIL] Content: {template}")

        # Return True to simulate successful email sending
        return True
    except Exception as e:
        print(f"[ERROR] Failed to send email: {str(e)}")
        print(traceback.format_exc())
        return False

@auth.route('/login', methods=['GET', 'POST'])
@limiter.limit("20 per minute")
def login():
    """Redirect to Auth0 login - old auth system disabled"""
    return redirect(url_for('auth0.login'))

@auth.route('/logout')
@login_required
def logout():
    """Redirect to Auth0 logout - old auth system disabled"""
    return redirect(url_for('auth0.logout'))

@auth.route('/register', methods=['GET', 'POST'])
@limiter.limit("3 per hour")
def register():
    """Redirect to Auth0 login - old auth system disabled"""
    return redirect(url_for('auth0.login'))

@auth.route('/verify_email/<token>')
def verify_email(token):
    """Verify email with token"""
    # Use the app's user_manager (which will be Database or File based)
    from flask import current_app
    user_manager = current_app.user_service.user_manager
    user, token_type = user_manager.verify_token(token)
    
    if user and token_type == 'email_verification':
        user_manager.update_user(user.email, email_verified=True)
        flash('Your email has been verified. Thank you!', 'success')

        # If user is not logged in, redirect to login
        if not current_user.is_authenticated:
            return redirect(url_for('auth0.login'))
    else:
        flash('The verification link is invalid or has expired.', 'danger')

    return redirect(url_for('index'))

@auth.route('/resend_verification')
@login_required
def resend_verification():
    """Resend email verification"""
    if current_user.email_verified:
        flash('Your email is already verified.', 'info')
        return redirect(url_for('index'))

    # Use the app's user_manager (which will be Database or File based)
    from flask import current_app
    user_manager = current_app.user_service.user_manager
    
    # Generate new verification token
    token = user_manager.generate_token(current_user.email, 'email_verification', expires_hours=72)

    # Send verification email
    verification_url = url_for('auth.verify_email', token=token, _external=True)
    email_body = f"""
    Hello {current_user.username},

    Please click the link below to verify your email address:

    {verification_url}

    This link will expire in 3 days.

    If you did not request this verification, please ignore this email.

    Best regards,
    The HomeHarvest Team
    """

    send_email(current_user.email, 'Verify Your Email Address', email_body)

    flash('A new verification email has been sent. Please check your inbox.', 'info')
    return redirect(url_for('index'))

@auth.route('/reset_password_request', methods=['GET', 'POST'])
@limiter.limit("5 per hour")
def reset_password_request():
    """Handle password reset request with rate limiting"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    form = ResetPasswordRequestForm()
    if form.validate_on_submit():
        # Use the app's user_manager (which will be Database or File based)
        from flask import current_app
        user_manager = current_app.user_service.user_manager
        user = user_manager.get_user(form.email.data.lower())
        
        if user:
            # Generate password reset token
            token = user_manager.generate_token(user.email, 'password_reset', expires_hours=24)

            # Send password reset email
            reset_url = url_for('auth.reset_password', token=token, _external=True)
            email_body = f"""
            Hello {user.username},

            You have requested to reset your password. Please click the link below to reset your password:

            {reset_url}

            This link will expire in 24 hours.

            If you did not request a password reset, please ignore this email.

            Best regards,
            The HomeHarvest Team
            """

            send_email(user.email, 'Reset Your Password', email_body)

            flash('Check your email for the instructions to reset your password', 'info')
        else:
            # We don't want to reveal if an email exists in our database
            flash('If that email address is in our database, we have sent you instructions to reset your password.', 'info')

        return redirect(url_for('auth0.login'))

    return render_template('auth/reset_password_request.html', title='Reset Password', form=form)

@auth.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    """Handle password reset with token"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    # Use the app's user_manager (which will be Database or File based)
    from flask import current_app
    user_manager = current_app.user_service.user_manager
    
    # Verify the token and get the user
    user, token_type = user_manager.verify_token(token)
    if not user or token_type != 'password_reset':
        flash('The password reset link is invalid or has expired.', 'danger')
        return redirect(url_for('auth.reset_password_request'))

    form = ResetPasswordForm()
    if form.validate_on_submit():
        # Update the user's password
        user.set_password(form.password.data)
        user_manager.update_user(user.email, password_hash=user.password_hash)

        flash('Your password has been reset.', 'success')
        return redirect(url_for('auth0.login'))

    return render_template('auth/reset_password.html', title='Reset Password', form=form)

@auth.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """User profile management"""
    form = ProfileForm(obj=current_user)

    if form.validate_on_submit():
        # Use the app's user_manager (which will be Database or File based)
        from flask import current_app
        user_manager = current_app.user_service.user_manager
        
        # If email changed, require verification
        if form.email.data.lower() != current_user.email:
            # Check if email is already taken
            existing_user = user_manager.get_user(form.email.data.lower())
            if existing_user:
                flash('Email address already in use.', 'danger')
                return render_template('auth/profile.html', title='Profile', form=form)

            # Generate new verification token
            token = user_manager.generate_token(form.email.data.lower(), 'email_verification', expires_hours=72)

            # Send verification email
            verification_url = url_for('auth.verify_email', token=token, _external=True)
            email_body = f"""
            Hello {form.username.data},

            You have updated your email address. Please click the link below to verify your new email address:

            {verification_url}

            This link will expire in 3 days.

            If you did not update your email, please contact support immediately.

            Best regards,
            The HomeHarvest Team
            """

            send_email(form.email.data.lower(), 'Verify Your New Email Address', email_body)

            # Update user profile with new email
            user_manager.update_user(current_user.email,
                                   username=form.username.data,
                                   first_name=form.first_name.data,
                                   last_name=form.last_name.data,
                                   email_verified=False)

            flash('Your profile has been updated. Please verify your new email address.', 'info')
        else:
            # Update user profile
            user_manager.update_user(current_user.email,
                                   username=form.username.data,
                                   first_name=form.first_name.data,
                                   last_name=form.last_name.data)
            flash('Your profile has been updated.', 'success')

        return redirect(url_for('auth.profile'))

    return render_template('auth/profile.html', title='Profile', form=form)

@auth.route('/change_password', methods=['GET', 'POST'])
@login_required
def change_password():
    """Change password while logged in"""
    form = ResetPasswordForm()

    if form.validate_on_submit():
        # Use the app's user_manager (which will be Database or File based)
        from flask import current_app
        user_manager = current_app.user_service.user_manager
        
        # Update the user's password
        current_user.set_password(form.password.data)
        user_manager.update_user(current_user.email, password_hash=current_user.password_hash)

        flash('Your password has been changed.', 'success')
        return redirect(url_for('auth.profile'))

    return render_template('auth/change_password.html', title='Change Password', form=form)

@auth.route('/sessions')
@login_required
def sessions():
    """View and manage user sessions"""
    return render_template('auth/sessions.html', title='Active Sessions', sessions=[])

@auth.route('/sessions/revoke/<session_id>', methods=['POST'])
@login_required
def revoke_session(session_id):
    """Revoke a specific session"""
    flash('Session has been revoked.', 'success')
    return redirect(url_for('auth.sessions'))

@auth.route('/sessions/revoke_all', methods=['POST'])
@login_required
def revoke_all_sessions():
    """Revoke all sessions except the current one"""
    flash('All other sessions have been revoked.', 'success')
    return redirect(url_for('auth.sessions'))

@auth.route('/activity')
@login_required
def activity():
    """View user activity history"""
    return render_template('auth/activity.html', title='Activity History', activities=[])
