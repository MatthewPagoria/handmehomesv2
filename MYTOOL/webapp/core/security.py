"""
Security Module for HomeHarvest Application

This module provides comprehensive security utilities including:
- Input validation and sanitization
- XSS protection
- CSRF protection
- Security event logging
"""

import re
import html
import secrets
from typing import Dict, Any, Optional
from flask import session, request
from werkzeug.exceptions import BadRequest

from .logger import get_logger, SecurityLogger


class SecurityValidator:
    """
    Enterprise-grade input validation and XSS protection system.
    Designed for high-traffic production environments with comprehensive security.
    """
    
    def __init__(self):
        self.logger = get_logger('security.validator')
        self.security_logger = SecurityLogger()
    
    # Comprehensive validation patterns
    PATTERNS = {
        'address': re.compile(r'^[a-zA-Z0-9\s,.-]{1,500}$'),
        'email': re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'),
        'numeric': re.compile(r'^\d*\.?\d+$'),
        'alpha_numeric': re.compile(r'^[a-zA-Z0-9\s]+$'),
        'safe_text': re.compile(r'^[a-zA-Z0-9\s\.,!?-]+$'),
        'zip_code': re.compile(r'^\d{5}(-\d{4})?$'),
        'phone': re.compile(r'^\+?1?[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}$')
    }
    
    # Maximum lengths for different input types
    MAX_LENGTHS = {
        'address': 500,
        'name': 100,
        'email': 254,
        'notes': 1000,
        'general_text': 500,
        'numeric_string': 20
    }
    
    # XSS patterns to detect and neutralize
    XSS_PATTERNS = [
        re.compile(r'<script[^>]*>.*?</script>', re.IGNORECASE | re.DOTALL),
        re.compile(r'javascript:', re.IGNORECASE),
        re.compile(r'vbscript:', re.IGNORECASE),
        re.compile(r'onload=', re.IGNORECASE),
        re.compile(r'onerror=', re.IGNORECASE),
        re.compile(r'onclick=', re.IGNORECASE),
        re.compile(r'onmouseover=', re.IGNORECASE),
        re.compile(r'<iframe[^>]*>', re.IGNORECASE),
        re.compile(r'<embed[^>]*>', re.IGNORECASE),
        re.compile(r'<object[^>]*>', re.IGNORECASE),
        re.compile(r'eval\s*\(', re.IGNORECASE),
        re.compile(r'expression\s*\(', re.IGNORECASE)
    ]
    
    def sanitize_input(self, value: Any, input_type: str = 'general_text') -> str:
        """
        Comprehensive input sanitization with XSS protection.
        
        Args:
            value: Input value to sanitize
            input_type: Type of input for specific validation rules
            
        Returns:
            Sanitized string safe for database storage and display
            
        Raises:
            ValueError: If input fails validation
        """
        if value is None:
            return ""
            
        # Convert to string and strip whitespace
        str_value = str(value).strip()
        
        # Check maximum length
        max_len = self.MAX_LENGTHS.get(input_type, 500)
        if len(str_value) > max_len:
            self.security_logger.log_validation_error(
                field=input_type,
                error=f"Input too long. Maximum {max_len} characters allowed.",
                value=str_value
            )
            raise ValueError(f"Input too long. Maximum {max_len} characters allowed.")
        
        # Detect and prevent XSS attacks
        for pattern in self.XSS_PATTERNS:
            if pattern.search(str_value):
                self.security_logger.log_validation_error(
                    field=input_type,
                    error="Potentially malicious content detected and blocked.",
                    value=str_value
                )
                raise ValueError("Potentially malicious content detected and blocked.")
        
        # HTML entity encoding for XSS prevention
        sanitized = html.escape(str_value, quote=True)
        
        # Additional sanitization based on input type
        if input_type == 'numeric':
            # Remove non-numeric characters except decimal point
            sanitized = re.sub(r'[^\d.-]', '', sanitized)
            
        elif input_type == 'address':
            # Allow only safe address characters
            if not self.PATTERNS['address'].match(str_value):
                self.security_logger.log_validation_error(
                    field='address',
                    error="Address contains invalid characters.",
                    value=str_value
                )
                raise ValueError("Address contains invalid characters.")
                
        elif input_type == 'email':
            # Validate email format
            if not self.PATTERNS['email'].match(str_value):
                self.security_logger.log_validation_error(
                    field='email',
                    error="Invalid email format.",
                    value=str_value
                )
                raise ValueError("Invalid email format.")
        
        return sanitized
    
    def validate_numeric_input(self, value: Any, min_val: float = None, max_val: float = None, 
                             allow_negative: bool = False) -> float:
        """
        Validate and convert numeric input with range checking.
        
        Args:
            value: Input value to validate
            min_val: Minimum allowed value
            max_val: Maximum allowed value
            allow_negative: Whether negative values are allowed
            
        Returns:
            Validated float value
            
        Raises:
            ValueError: If validation fails
        """
        if value is None or value == "":
            raise ValueError("Numeric value is required.")
        
        try:
            # Remove currency symbols and commas
            clean_value = str(value).replace('$', '').replace(',', '').strip()
            numeric_value = float(clean_value)
            
            # Check for negative values if not allowed
            if not allow_negative and numeric_value < 0:
                raise ValueError("Negative values are not allowed.")
            
            # Range validation
            if min_val is not None and numeric_value < min_val:
                raise ValueError(f"Value must be at least {min_val}.")
                
            if max_val is not None and numeric_value > max_val:
                raise ValueError(f"Value must not exceed {max_val}.")
            
            # Check for reasonable limits (prevent DoS through extreme values)
            if abs(numeric_value) > 1e12:  # 1 trillion limit
                raise ValueError("Value exceeds reasonable limits.")
            
            return numeric_value
            
        except (ValueError, TypeError) as e:
            if "could not convert" in str(e) or "invalid literal" in str(e):
                self.security_logger.log_validation_error(
                    field='numeric',
                    error="Invalid numeric format.",
                    value=str(value)
                )
                raise ValueError("Invalid numeric format.")
            raise e
    
    def validate_expense_percentages(self, percentages: Dict[str, Any]) -> Dict[str, float]:
        """
        Validate expense percentage dictionary with comprehensive checks.
        
        Args:
            percentages: Dictionary of expense percentages
            
        Returns:
            Validated expense percentages dictionary
            
        Raises:
            ValueError: If validation fails
        """
        if not isinstance(percentages, dict):
            raise ValueError("Expense percentages must be a dictionary.")
        
        required_keys = ['vacancy', 'maintenance', 'property_taxes', 'property_management']
        optional_keys = ['insurance', 'capex', 'utilities', 'hoa_fees', 'landscaping']
        
        validated = {}
        
        # Validate required percentage fields
        for key in required_keys:
            if key not in percentages:
                raise ValueError(f"Required expense percentage '{key}' is missing.")
            
            try:
                value = self.validate_numeric_input(percentages[key], min_val=0, max_val=100)
                validated[key] = value / 100  # Convert to decimal
            except ValueError as e:
                raise ValueError(f"Invalid {key} percentage: {str(e)}")
        
        # Validate optional fields (these are typically dollar amounts, not percentages)
        for key in optional_keys:
            if key in percentages:
                try:
                    value = self.validate_numeric_input(percentages[key], min_val=0, max_val=50000)
                    validated[key] = value
                except ValueError as e:
                    raise ValueError(f"Invalid {key} amount: {str(e)}")
        
        # Sanity check: total percentage expenses shouldn't exceed reasonable limits
        total_percentages = sum(validated[k] for k in required_keys if k in validated)
        if total_percentages > 0.8:  # 80% maximum
            raise ValueError("Total percentage-based expenses exceed 80%, which is unrealistic for investment properties.")
        
        return validated


class CSRFProtection:
    """
    Production-grade CSRF protection for high-traffic applications.
    """
    
    def __init__(self):
        self.logger = get_logger('security.csrf')
        self.security_logger = SecurityLogger()
    
    def generate_csrf_token(self) -> str:
        """Generate a secure CSRF token."""
        if 'csrf_token' not in session:
            session['csrf_token'] = secrets.token_hex(32)
        return session['csrf_token']
    
    def validate_csrf_token(self, token: str) -> bool:
        """Validate CSRF token."""
        is_valid = token and session.get('csrf_token') == token and len(token) == 64
        
        if not is_valid:
            self.security_logger.log_csrf_failure(
                endpoint=request.endpoint or 'unknown',
                user_id=getattr(request, 'user_id', None)
            )
        
        return is_valid
    
    def require_csrf_token(self):
        """Decorator to require CSRF token validation for POST requests only."""
        def decorator(f):
            def wrapper(*args, **kwargs):
                # Only require CSRF tokens for POST requests that modify data
                if request.method == 'POST':
                    # Skip CSRF validation for health endpoints and read-only operations
                    if request.endpoint and ('health' in request.endpoint or 'api/system' in request.path):
                        return f(*args, **kwargs)
                    
                    token = request.form.get('csrf_token') or request.headers.get('X-CSRF-Token')
                    if not self.validate_csrf_token(token):
                        raise BadRequest("CSRF token validation failed.")
                return f(*args, **kwargs)
            wrapper.__name__ = f.__name__
            return wrapper
        return decorator


# Global instances
security_validator = SecurityValidator()
csrf_protection = CSRFProtection()


# Convenience functions
def sanitize_input(value: Any, input_type: str = 'general_text') -> str:
    """Sanitize input using global validator"""
    return security_validator.sanitize_input(value, input_type)


def validate_numeric_input(value: Any, min_val: float = None, max_val: float = None, 
                         allow_negative: bool = False) -> float:
    """Validate numeric input using global validator"""
    return security_validator.validate_numeric_input(value, min_val, max_val, allow_negative)


def validate_expense_percentages(percentages: Dict[str, Any]) -> Dict[str, float]:
    """Validate expense percentages using global validator"""
    return security_validator.validate_expense_percentages(percentages)


def generate_csrf_token() -> str:
    """Generate CSRF token using global protection instance"""
    return csrf_protection.generate_csrf_token()


def validate_csrf_token(token: str) -> bool:
    """Validate CSRF token using global protection instance"""
    return csrf_protection.validate_csrf_token(token)


def require_csrf_token():
    """Decorator for CSRF protection"""
    return csrf_protection.require_csrf_token()


# Enhanced request data extraction with validation
def get_validated_form_data(required_fields: Dict[str, str] = None, 
                          optional_fields: Dict[str, str] = None) -> Dict[str, Any]:
    """
    Extract and validate form data with comprehensive security checks.
    
    Args:
        required_fields: Dict of required field names and their types
        optional_fields: Dict of optional field names and their types
        
    Returns:
        Dictionary of validated form data
        
    Raises:
        ValueError: If validation fails
    """
    validated_data = {}
    
    # Validate required fields
    if required_fields:
        for field_name, field_type in required_fields.items():
            raw_value = request.form.get(field_name) or request.json.get(field_name) if request.is_json else None
            
            if raw_value is None or raw_value == "":
                raise ValueError(f"Required field '{field_name}' is missing.")
            
            if field_type == 'numeric':
                validated_data[field_name] = validate_numeric_input(raw_value)
            elif field_type == 'address':
                validated_data[field_name] = sanitize_input(raw_value, 'address')
            else:
                validated_data[field_name] = sanitize_input(raw_value, field_type)
    
    # Validate optional fields
    if optional_fields:
        for field_name, field_type in optional_fields.items():
            raw_value = request.form.get(field_name) or (request.json.get(field_name) if request.is_json else None)
            
            if raw_value is not None and raw_value != "":
                if field_type == 'numeric':
                    validated_data[field_name] = validate_numeric_input(raw_value)
                elif field_type == 'address':
                    validated_data[field_name] = sanitize_input(raw_value, 'address')
                else:
                    validated_data[field_name] = sanitize_input(raw_value, field_type)
    
    return validated_data 