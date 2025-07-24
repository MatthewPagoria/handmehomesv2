"""
Subscription Management Models
=============================

Comprehensive models for managing user subscriptions, subscription history,
and subscription-related data.
"""

from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, ForeignKey, Enum, Numeric
from sqlalchemy.orm import relationship
from . import db
import json
from typing import Dict, List, Optional, Any
import enum


class SubscriptionStatus(enum.Enum):
    """Subscription status enumeration"""
    ACTIVE = "active"
    CANCELED = "canceled"
    PAST_DUE = "past_due"
    UNPAID = "unpaid"
    INCOMPLETE = "incomplete"
    INCOMPLETE_EXPIRED = "incomplete_expired"
    TRIALING = "trialing"
    PAUSED = "paused"


class Subscription(db.Model):
    """
    Subscription model for managing user subscriptions.
    
    This model tracks the complete subscription lifecycle including:
    - Stripe subscription integration
    - Billing periods and cycles
    - Subscription status changes
    - Feature access and quotas
    """
    
    __tablename__ = 'subscriptions'
    
    # Primary key
    id = Column(Integer, primary_key=True)
    
    # User relationship
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    
    # Stripe integration
    stripe_subscription_id = Column(String(255), unique=True, nullable=True, index=True)
    stripe_customer_id = Column(String(255), nullable=True, index=True)
    stripe_price_id = Column(String(255), nullable=True)
    stripe_product_id = Column(String(255), nullable=True)
    
    # Subscription details
    plan_id = Column(String(100), nullable=False, index=True)  # 'free', 'starter', 'pro', 'enterprise'
    status = Column(Enum(SubscriptionStatus), default=SubscriptionStatus.ACTIVE, nullable=False)
    
    # Billing information
    current_period_start = Column(DateTime, nullable=True)
    current_period_end = Column(DateTime, nullable=True)
    billing_cycle_anchor = Column(DateTime, nullable=True)
    cancel_at_period_end = Column(Boolean, default=False, nullable=False)
    canceled_at = Column(DateTime, nullable=True)
    ended_at = Column(DateTime, nullable=True)
    
    # Trial information
    trial_start = Column(DateTime, nullable=True)
    trial_end = Column(DateTime, nullable=True)
    
    # Pricing and billing
    unit_amount = Column(Numeric(10, 2), nullable=False, default=0.00)  # Price in dollars
    currency = Column(String(3), default='usd', nullable=False)
    interval = Column(String(20), default='month', nullable=False)  # 'day', 'week', 'month', 'year'
    interval_count = Column(Integer, default=1, nullable=False)
    
    # Usage and quotas
    searches_quota = Column(Integer, nullable=False, default=3)
    searches_used = Column(Integer, nullable=False, default=0)
    quota_reset_date = Column(DateTime, nullable=True)
    
    # Metadata and settings
    metadata = Column(Text, nullable=True)  # JSON stored as text
    description = Column(Text, nullable=True)
    proration_behavior = Column(String(50), default='create_prorations', nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship('User', back_populates='subscriptions')
    subscription_items = relationship('SubscriptionItem', back_populates='subscription', lazy='dynamic')
    
    def __init__(self, user_id: int, plan_id: str, **kwargs):
        """Initialize subscription with user and plan"""
        self.user_id = user_id
        self.plan_id = plan_id
        
        # Set defaults based on plan
        self._set_plan_defaults()
        
        # Apply any additional kwargs
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
    
    def __repr__(self):
        return f'<Subscription user_id={self.user_id} plan={self.plan_id} status={self.status.value}>'
    
    def _set_plan_defaults(self):
        """Set default values based on the subscription plan"""
        from .. import SUBSCRIPTION_TIERS
        
        plan_info = SUBSCRIPTION_TIERS.get(self.plan_id, SUBSCRIPTION_TIERS['free'])
        
        self.unit_amount = Decimal(str(plan_info['price']))
        self.searches_quota = plan_info['searches_per_month']
        self.description = f"{plan_info['name']} Plan"
        
        # Set billing period defaults
        if self.plan_id == 'free':
            self.current_period_start = datetime.utcnow()
            self.current_period_end = datetime.utcnow() + timedelta(days=30)
        else:
            # For paid plans, these will be set by Stripe
            pass
    
    # Subscription management methods
    
    def is_active(self) -> bool:
        """Check if subscription is currently active"""
        return self.status == SubscriptionStatus.ACTIVE
    
    def is_trial(self) -> bool:
        """Check if subscription is in trial period"""
        if not self.trial_end:
            return False
        return datetime.utcnow() < self.trial_end
    
    def is_past_due(self) -> bool:
        """Check if subscription is past due for payment"""
        return self.status == SubscriptionStatus.PAST_DUE
    
    def is_canceled(self) -> bool:
        """Check if subscription is canceled"""
        return self.status == SubscriptionStatus.CANCELED
    
    def days_until_renewal(self) -> int:
        """Get number of days until subscription renewal"""
        if not self.current_period_end:
            return 0
        
        delta = self.current_period_end - datetime.utcnow()
        return max(0, delta.days)
    
    def cancel(self, at_period_end: bool = True, reason: str = None) -> bool:
        """Cancel the subscription"""
        if at_period_end:
            self.cancel_at_period_end = True
        else:
            self.status = SubscriptionStatus.CANCELED
            self.canceled_at = datetime.utcnow()
            self.ended_at = datetime.utcnow()
        
        self.updated_at = datetime.utcnow()
        
        # Log the cancellation
        self._log_status_change('canceled', reason or 'User requested')
        
        db.session.commit()
        return True
    
    def reactivate(self) -> bool:
        """Reactivate a canceled subscription"""
        if self.status == SubscriptionStatus.CANCELED:
            self.status = SubscriptionStatus.ACTIVE
            self.cancel_at_period_end = False
            self.canceled_at = None
            self.ended_at = None
            self.updated_at = datetime.utcnow()
            
            # Log the reactivation
            self._log_status_change('reactivated', 'User requested')
            
            db.session.commit()
            return True
        
        return False
    
    def update_usage(self, searches_used: int) -> None:
        """Update the subscription usage"""
        self.searches_used = searches_used
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def reset_usage(self) -> None:
        """Reset usage counters for new billing period"""
        self.searches_used = 0
        self.quota_reset_date = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def get_usage_percentage(self) -> float:
        """Get usage as a percentage of quota"""
        if self.searches_quota == 0:
            return 0.0
        
        return (self.searches_used / self.searches_quota) * 100
    
    def get_remaining_quota(self) -> int:
        """Get remaining search quota"""
        return max(0, self.searches_quota - self.searches_used)
    
    # Billing and pricing methods
    
    def calculate_monthly_cost(self) -> Decimal:
        """Calculate the monthly cost including overages"""
        base_cost = self.unit_amount
        
        # Calculate overage charges
        overage_cost = Decimal('0.00')
        if self.searches_used > self.searches_quota:
            overage_searches = self.searches_used - self.searches_quota
            overage_cost = overage_searches * Decimal('1.00')  # $1 per overage
        
        return base_cost + overage_cost
    
    def get_next_billing_amount(self) -> Decimal:
        """Get the amount that will be charged on next billing"""
        return self.calculate_monthly_cost()
    
    def prorate_upgrade(self, new_plan_amount: Decimal) -> Decimal:
        """Calculate prorated amount for plan upgrade"""
        if not self.current_period_end:
            return new_plan_amount
        
        days_remaining = (self.current_period_end - datetime.utcnow()).days
        days_in_period = (self.current_period_end - self.current_period_start).days
        
        if days_in_period <= 0:
            return new_plan_amount
        
        # Calculate prorated amounts
        unused_current = (self.unit_amount * days_remaining) / days_in_period
        prorated_new = (new_plan_amount * days_remaining) / days_in_period
        
        return prorated_new - unused_current
    
    # Metadata and preferences
    
    def get_metadata(self) -> Dict[str, Any]:
        """Get subscription metadata as dictionary"""
        if not self.metadata:
            return {}
        try:
            return json.loads(self.metadata)
        except (json.JSONDecodeError, TypeError):
            return {}
    
    def set_metadata(self, metadata: Dict[str, Any]) -> None:
        """Set subscription metadata from dictionary"""
        self.metadata = json.dumps(metadata)
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def update_metadata(self, key: str, value: Any) -> None:
        """Update a single metadata field"""
        metadata = self.get_metadata()
        metadata[key] = value
        self.set_metadata(metadata)
    
    # Analytics and reporting
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert subscription to dictionary for API responses"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'plan_id': self.plan_id,
            'status': self.status.value,
            'stripe_subscription_id': self.stripe_subscription_id,
            'current_period_start': self.current_period_start.isoformat() if self.current_period_start else None,
            'current_period_end': self.current_period_end.isoformat() if self.current_period_end else None,
            'trial_end': self.trial_end.isoformat() if self.trial_end else None,
            'unit_amount': float(self.unit_amount),
            'currency': self.currency,
            'interval': self.interval,
            'searches_quota': self.searches_quota,
            'searches_used': self.searches_used,
            'usage_percentage': self.get_usage_percentage(),
            'remaining_quota': self.get_remaining_quota(),
            'cancel_at_period_end': self.cancel_at_period_end,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    def _log_status_change(self, new_status: str, reason: str = None) -> None:
        """Log subscription status changes"""
        history = SubscriptionHistory(
            subscription_id=self.id,
            user_id=self.user_id,
            old_status=self.status.value if self.status else None,
            new_status=new_status,
            reason=reason,
            changed_at=datetime.utcnow()
        )
        
        db.session.add(history)
        db.session.commit()
    
    # Class methods
    
    @classmethod
    def create_subscription(cls, user_id: int, plan_id: str, stripe_subscription_id: str = None, 
                          **kwargs) -> 'Subscription':
        """Create a new subscription"""
        subscription = cls(
            user_id=user_id,
            plan_id=plan_id,
            stripe_subscription_id=stripe_subscription_id,
            **kwargs
        )
        
        db.session.add(subscription)
        db.session.commit()
        
        return subscription
    
    @classmethod
    def get_by_stripe_id(cls, stripe_subscription_id: str) -> Optional['Subscription']:
        """Get subscription by Stripe subscription ID"""
        return cls.query.filter_by(stripe_subscription_id=stripe_subscription_id).first()
    
    @classmethod
    def get_active_subscriptions(cls) -> List['Subscription']:
        """Get all active subscriptions"""
        return cls.query.filter_by(status=SubscriptionStatus.ACTIVE).all()
    
    @classmethod
    def get_user_subscription(cls, user_id: int) -> Optional['Subscription']:
        """Get the current subscription for a user"""
        return cls.query.filter_by(user_id=user_id).order_by(cls.created_at.desc()).first()


class SubscriptionHistory(db.Model):
    """
    Subscription history model for tracking subscription changes.
    
    This model provides a complete audit trail of subscription modifications,
    cancellations, upgrades, and downgrades.
    """
    
    __tablename__ = 'subscription_history'
    
    # Primary key
    id = Column(Integer, primary_key=True)
    
    # References
    subscription_id = Column(Integer, ForeignKey('subscriptions.id'), nullable=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    
    # Change details
    old_status = Column(String(50), nullable=True)
    new_status = Column(String(50), nullable=False)
    old_plan = Column(String(100), nullable=True)
    new_plan = Column(String(100), nullable=True)
    
    # Change metadata
    reason = Column(String(255), nullable=True)
    changed_by = Column(String(100), nullable=True)  # 'user', 'admin', 'system', 'stripe'
    change_type = Column(String(50), nullable=True)  # 'upgrade', 'downgrade', 'cancel', 'reactivate'
    
    # Timestamps
    changed_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    subscription = relationship('Subscription')
    user = relationship('User')
    
    def __repr__(self):
        return f'<SubscriptionHistory user_id={self.user_id} {self.old_status} -> {self.new_status}>'
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert history record to dictionary"""
        return {
            'id': self.id,
            'subscription_id': self.subscription_id,
            'user_id': self.user_id,
            'old_status': self.old_status,
            'new_status': self.new_status,
            'old_plan': self.old_plan,
            'new_plan': self.new_plan,
            'reason': self.reason,
            'changed_by': self.changed_by,
            'change_type': self.change_type,
            'changed_at': self.changed_at.isoformat()
        }


class SubscriptionItem(db.Model):
    """
    Subscription item model for managing individual subscription line items.
    
    This model handles complex subscription scenarios with multiple
    products, add-ons, and usage-based billing.
    """
    
    __tablename__ = 'subscription_items'
    
    # Primary key
    id = Column(Integer, primary_key=True)
    
    # References
    subscription_id = Column(Integer, ForeignKey('subscriptions.id'), nullable=False)
    
    # Stripe integration
    stripe_subscription_item_id = Column(String(255), unique=True, nullable=True)
    stripe_price_id = Column(String(255), nullable=True)
    
    # Item details
    quantity = Column(Integer, default=1, nullable=False)
    unit_amount = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(3), default='usd', nullable=False)
    
    # Usage tracking (for usage-based billing)
    usage_records = Column(Integer, default=0, nullable=False)
    
    # Metadata
    metadata = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    subscription = relationship('Subscription', back_populates='subscription_items')
    
    def __repr__(self):
        return f'<SubscriptionItem subscription_id={self.subscription_id} amount={self.unit_amount}>'
    
    def calculate_amount(self) -> Decimal:
        """Calculate total amount for this subscription item"""
        return self.unit_amount * self.quantity
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert subscription item to dictionary"""
        return {
            'id': self.id,
            'subscription_id': self.subscription_id,
            'stripe_subscription_item_id': self.stripe_subscription_item_id,
            'stripe_price_id': self.stripe_price_id,
            'quantity': self.quantity,
            'unit_amount': float(self.unit_amount),
            'currency': self.currency,
            'usage_records': self.usage_records,
            'total_amount': float(self.calculate_amount()),
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
