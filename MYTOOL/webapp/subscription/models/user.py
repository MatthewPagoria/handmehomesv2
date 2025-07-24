"""
Enhanced User Model with Subscription Functionality
==================================================

Extends the base user model with comprehensive subscription management,
usage tracking, and billing information.
"""

from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, ForeignKey, Numeric
from sqlalchemy.orm import relationship, backref
from . import db
from flask_login import UserMixin
import json
import secrets
from typing import Dict, List, Optional, Any


class User(UserMixin, db.Model):
    """
    Enhanced User model with subscription functionality.
    
    This model extends the basic user functionality to include:
    - Subscription management
    - Usage tracking and quotas
    - Billing information
    - Feature access control
    - Analytics and preferences
    - Auth0 integration
    """
    
    __tablename__ = 'users'
    
    # Core user information
    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=True)  # Made nullable for Auth0 users
    name = Column(String(255), nullable=True)
    
    # Auth0 Integration Fields
    auth0_user_id = Column(String(255), nullable=True, unique=True, index=True)
    auth0_metadata = Column(Text, nullable=True)  # JSON stored as text
    last_auth0_sync = Column(DateTime, nullable=True)
    
    # Account status and verification
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    verification_token = Column(String(255), nullable=True)
    
    # Subscription information
    subscription_tier = Column(String(50), default='free', nullable=False, index=True)
    subscription_status = Column(String(50), default='active', nullable=False)
    stripe_customer_id = Column(String(255), nullable=True, unique=True, index=True)
    current_period_start = Column(DateTime, nullable=True)
    current_period_end = Column(DateTime, nullable=True)
    trial_end = Column(DateTime, nullable=True)
    
    # Usage tracking
    searches_used_this_month = Column(Integer, default=0, nullable=False)
    searches_quota = Column(Integer, default=3, nullable=False)  # Free tier default
    last_usage_reset = Column(DateTime, default=datetime.utcnow, nullable=False)
    total_searches_all_time = Column(Integer, default=0, nullable=False)
    
    # Billing preferences
    billing_email = Column(String(255), nullable=True)
    auto_renew = Column(Boolean, default=True, nullable=False)
    billing_cycle = Column(String(20), default='monthly', nullable=False)  # monthly, annual
    
    # Account timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    last_login = Column(DateTime, nullable=True)
    
    # Preferences and settings
    preferences = Column(Text, nullable=True)  # JSON stored as text
    feature_flags = Column(Text, nullable=True)  # JSON stored as text
    
    # Organization relationships (for Enterprise tier)
    organization_id = Column(Integer, ForeignKey('organizations.id'), nullable=True)
    organization_role = Column(String(50), nullable=True)  # 'owner', 'admin', 'member'
    
    # Relationships
    subscriptions = relationship('Subscription', backref='user', lazy='dynamic')
    usage_records = relationship('UsageRecord', backref='user', lazy='dynamic')
    invoices = relationship('Invoice', backref='user', lazy='dynamic')
    payment_methods = relationship('PaymentMethod', backref='user', lazy='dynamic')
    organization = relationship('Organization', backref='members', foreign_keys=[organization_id])
    
    def __init__(self, email, password_hash=None, name=None, **kwargs):
        """Initialize user with subscription defaults"""
        self.email = email
        self.password_hash = password_hash
        self.name = name or email.split('@')[0]
        
        # Set subscription defaults
        self.subscription_tier = 'free'
        self.subscription_status = 'active'
        self.searches_quota = 3  # Free tier
        self.searches_used_this_month = 0
        self.last_usage_reset = datetime.utcnow()
        
        # Apply any additional kwargs
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
    
    def __repr__(self):
        return f'<User {self.email} ({self.subscription_tier})>'
    
    # Auth0 Integration Methods
    
    def is_auth0_user(self) -> bool:
        """Check if user was created through Auth0"""
        return self.auth0_user_id is not None
    
    def get_auth0_metadata(self) -> Dict[str, Any]:
        """Get Auth0 metadata as dictionary"""
        if self.auth0_metadata:
            try:
                return json.loads(self.auth0_metadata)
            except json.JSONDecodeError:
                return {}
        return {}
    
    def set_auth0_metadata(self, metadata: Dict[str, Any]) -> None:
        """Set Auth0 metadata"""
        self.auth0_metadata = json.dumps(metadata)
        self.last_auth0_sync = datetime.utcnow()
    
    def get_auth0_profile_picture(self) -> Optional[str]:
        """Get user's profile picture from Auth0 metadata"""
        metadata = self.get_auth0_metadata()
        return metadata.get('picture')
    
    # Legacy compatibility methods (for existing codebase)
    
    @property
    def search_count(self) -> int:
        """Legacy property for backwards compatibility"""
        return self.searches_used_this_month
    
    @property
    def search_cap(self) -> int:
        """Legacy property for backwards compatibility"""
        return self.searches_quota
    
    def is_specific_admin(self) -> bool:
        """Legacy method for backwards compatibility"""
        return self.is_admin
        
    def can_search(self) -> bool:
        """Check if user has remaining searches in their quota"""
        # Reset monthly usage if needed
        self._reset_monthly_usage_if_needed()
        
        # Admin users have unlimited searches
        if self.is_admin:
            return True
        
        return self.searches_used_this_month < self.searches_quota
    
    def increment_search_count(self, search_type: str = 'address', cost: Decimal = None) -> bool:
        """Increment the user's search count and log the usage"""
        from .. import API_COSTS
        
        # Reset monthly usage if needed
        self._reset_monthly_usage_if_needed()
        
        # Check if user can perform search
        if not self.can_search() and not self.is_admin:
            return False
        
        # Calculate cost if not provided
        if cost is None:
            cost = Decimal(str(API_COSTS.get(f'{search_type}_search', 0.20)))
        
        # Increment counters
        self.searches_used_this_month += 1
        self.total_searches_all_time += 1
        self.updated_at = datetime.utcnow()
        
        return True
    
    def _reset_monthly_usage_if_needed(self) -> None:
        """Reset monthly usage counters if a new billing period has started"""
        now = datetime.utcnow()
        
        # Check if we need to reset based on billing cycle
        reset_needed = False
        
        if self.last_usage_reset is None:
            reset_needed = True
        elif self.billing_cycle == 'monthly':
            # Reset if it's been more than 30 days or if it's a new month
            days_since_reset = (now - self.last_usage_reset).days
            reset_needed = (days_since_reset >= 30) or (now.month != self.last_usage_reset.month)
        elif self.billing_cycle == 'annual':
            # Reset if it's been more than 365 days or if it's a new year
            days_since_reset = (now - self.last_usage_reset).days
            reset_needed = (days_since_reset >= 365) or (now.year != self.last_usage_reset.year)
        
        if reset_needed:
            self.searches_used_this_month = 0
            self.last_usage_reset = now
            self.updated_at = now
