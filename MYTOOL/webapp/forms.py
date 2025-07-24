from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, TextAreaField, FileField
from wtforms.validators import DataRequired, EqualTo, Length, ValidationError, Optional
from flask_login import current_user


# Try to import Email validator, provide a custom validator if it fails
try:
    from wtforms.validators import Email
    email_validator_available = True
except ImportError:
    email_validator_available = False

    # Custom validator to use when email_validator is not available
    class EmailFallback:
        """
        Fallback validator when email_validator is not installed.
        This will always raise a validation error with instructions on how to install email_validator.
        """
        def __init__(self, message=None):
            self.message = message

        def __call__(self, form, field):
            raise ValidationError(
                "Email validation requires the email_validator package. "
                "Please install it with one of the following commands:\n"
                "1. python install_dependencies.py\n"
                "2. python install_email_validator.py\n"
                "3. pip install email-validator==2.0.0"
            )

    # Use the fallback validator when email_validator is not available
    Email = EmailFallback

class LoginForm(FlaskForm):
    """Form for user login"""
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Sign In')

class RegistrationForm(FlaskForm):
    """Form for user registration"""
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=64)])
    email = StringField('Email', validators=[DataRequired(), Email(), Length(max=120)])
    first_name = StringField('First Name', validators=[Length(max=64)])
    last_name = StringField('Last Name', validators=[Length(max=64)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=8)])
    password2 = PasswordField(
        'Repeat Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Register')

    def validate_username(self, username):
        """Validate that the username is not already taken"""
        # Use the app's user_manager (which will be Database or File based)
        from flask import current_app
        user_manager = current_app.user_service.user_manager
        user = user_manager.get_user_by_username(username.data)
        if user is not None:
            raise ValidationError('Please use a different username.')

    def validate_email(self, email):
        """Validate that the email is not already registered"""
        # Use the app's user_manager (which will be Database or File based)
        from flask import current_app
        user_manager = current_app.user_service.user_manager
        user = user_manager.get_user(email.data.lower())
        if user is not None:
            raise ValidationError('Please use a different email address.')

class ProfileForm(FlaskForm):
    """Form for updating user profile"""
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=64)])
    email = StringField('Email', validators=[DataRequired(), Email(), Length(max=120)])
    first_name = StringField('First Name', validators=[Length(max=64)])
    last_name = StringField('Last Name', validators=[Length(max=64)])
    profile_picture = FileField('Profile Picture', validators=[Optional()])
    submit = SubmitField('Update Profile')

    def __init__(self, *args, **kwargs):
        super(ProfileForm, self).__init__(*args, **kwargs)
        self.original_username = current_user.username
        self.original_email = current_user.email

    def validate_username(self, username):
        """Validate that the username is not already taken by another user"""
        if username.data != self.original_username:
            # Use the app's user_manager (which will be Database or File based)
            from flask import current_app
            user_manager = current_app.user_service.user_manager
            user = user_manager.get_user_by_username(username.data)
            if user is not None:
                raise ValidationError('Please use a different username.')

    def validate_email(self, email):
        """Validate that the email is not already registered by another user"""
        if email.data.lower() != self.original_email:
            # Use the app's user_manager (which will be Database or File based)
            from flask import current_app
            user_manager = current_app.user_service.user_manager
            user = user_manager.get_user(email.data.lower())
            if user is not None:
                raise ValidationError('Please use a different email address.')

class ResetPasswordRequestForm(FlaskForm):
    """Form for requesting a password reset"""
    email = StringField('Email', validators=[DataRequired(), Email()])
    submit = SubmitField('Request Password Reset')

class ResetPasswordForm(FlaskForm):
    """Form for resetting a password"""
    password = PasswordField('Password', validators=[DataRequired(), Length(min=8)])
    password2 = PasswordField(
        'Repeat Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Reset Password')

class ChangePasswordForm(FlaskForm):
    """Form for changing password while logged in"""
    current_password = PasswordField('Current Password', validators=[DataRequired()])
    password = PasswordField('New Password', validators=[DataRequired(), Length(min=8)])
    password2 = PasswordField(
        'Repeat New Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Change Password')

    def validate_current_password(self, current_password):
        """Validate that the current password is correct"""
        if not current_user.check_password(current_password.data):
            raise ValidationError('Current password is incorrect.')

class SavedPropertyForm(FlaskForm):
    """Form for saving a property with notes"""
    notes = TextAreaField('Notes', validators=[Length(max=1000)])
    submit = SubmitField('Save Property')

class UserManagementForm(FlaskForm):
    """Form for editing user status in admin panel"""
    is_verified = BooleanField('Verified')
    submit = SubmitField('Update User')

class AdminAnalyticsForm(FlaskForm):
    """Form for filtering analytics data"""
    period = StringField('Period', validators=[DataRequired()])
    submit = SubmitField('Update Analytics')
