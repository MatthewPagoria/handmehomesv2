"""
HandMeHomes Subscription Database Models
======================================

Comprehensive database models for subscription management, customer data,
and billing information. Supports both JSON-based storage (current) and
PostgreSQL migration (future).
"""

import json
import os
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict
from enum import Enum
import logging
from pathlib import Path
import filelock
import uuid

# Configure logging
logger = logging.getLogger(__name__)

class SubscriptionStatus(Enum):
    """Subscription status enumeration"""
    ACTIVE = "active"
    CANCELED = "canceled"
    PAST_DUE = "past_due"
    UNPAID = "unpaid"
    INCOMPLETE = "incomplete"
    INCOMPLETE_EXPIRED = "incomplete_expired"
    TRIALING = "trialing"
    PAUSED = "paused"

class PaymentStatus(Enum):
    """Payment status enumeration"""
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    PENDING = "pending"
    REFUNDED = "refunded"
    PARTIAL_REFUND = "partial_refund"

@dataclass
class SubscriptionTierConfig:
    """Subscription tier configuration"""
    id: str
    name: str
    price: Decimal
    currency: str
    interval: str
    searches_per_month: int
    features: List[str]
    description: str
    stripe_price_id: Optional[str] = None
    stripe_product_id: Optional[str] = None
    popular: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            'id': self.id,
            'name': self.name,
            'price': float(self.price),
            'currency': self.currency,
            'interval': self.interval,
            'searches_per_month': self.searches_per_month,
            'features': self.features,
            'description': self.description,
            'stripe_price_id': self.stripe_price_id,
            'stripe_product_id': self.stripe_product_id,
            'popular': self.popular
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SubscriptionTierConfig':
        """Create from dictionary"""
        return cls(
            id=data['id'],
            name=data['name'],
            price=Decimal(str(data['price'])),
            currency=data['currency'],
            interval=data['interval'],
            searches_per_month=data['searches_per_month'],
            features=data['features'],
            description=data['description'],
            stripe_price_id=data.get('stripe_price_id'),
            stripe_product_id=data.get('stripe_product_id'),
            popular=data.get('popular', False)
        )

@dataclass
class Customer:
    """Customer data model"""
    id: str
    email: str
    name: Optional[str] = None
    stripe_customer_id: Optional[str] = None
    created_at: datetime = None
    updated_at: datetime = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow()
        if self.updated_at is None:
            self.updated_at = datetime.utcnow()
        if self.metadata is None:
            self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            'id': self.id,
            'email': self.email,
            'name': self.name,
            'stripe_customer_id': self.stripe_customer_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Customer':
        """Create from dictionary"""
        return cls(
            id=data['id'],
            email=data['email'],
            name=data.get('name'),
            stripe_customer_id=data.get('stripe_customer_id'),
            created_at=datetime.fromisoformat(data['created_at']) if data.get('created_at') else None,
            updated_at=datetime.fromisoformat(data['updated_at']) if data.get('updated_at') else None,
            metadata=data.get('metadata', {})
        )

@dataclass
class Subscription:
    """Subscription data model"""
    id: str
    customer_id: str
    customer_email: str
    tier_id: str
    status: SubscriptionStatus
    stripe_subscription_id: Optional[str] = None
    stripe_customer_id: Optional[str] = None
    current_period_start: datetime = None
    current_period_end: datetime = None
    cancel_at_period_end: bool = False
    canceled_at: Optional[datetime] = None
    trial_start: Optional[datetime] = None
    trial_end: Optional[datetime] = None
    searches_used: int = 0
    searches_quota: int = 0
    created_at: datetime = None
    updated_at: datetime = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow()
        if self.updated_at is None:
            self.updated_at = datetime.utcnow()
        if self.metadata is None:
            self.metadata = {}
        if self.current_period_start is None:
            self.current_period_start = datetime.utcnow()
        if self.current_period_end is None:
            self.current_period_end = datetime.utcnow() + timedelta(days=30)
    
    def is_active(self) -> bool:
        """Check if subscription is active"""
        return self.status == SubscriptionStatus.ACTIVE
    
    def is_trial(self) -> bool:
        """Check if subscription is in trial period"""
        if not self.trial_end:
            return False
        return datetime.utcnow() < self.trial_end
    
    def days_until_renewal(self) -> int:
        """Get number of days until renewal"""
        if not self.current_period_end:
            return 0
        delta = self.current_period_end - datetime.utcnow()
        return max(0, delta.days)
    
    def get_usage_percentage(self) -> float:
        """Get usage as percentage of quota"""
        if self.searches_quota == 0:
            return 0.0
        return (self.searches_used / self.searches_quota) * 100
    
    def get_remaining_searches(self) -> int:
        """Get remaining searches"""
        return max(0, self.searches_quota - self.searches_used)
    
    def can_search(self) -> bool:
        """Check if user can perform searches"""
        return self.get_remaining_searches() > 0
    
    def increment_usage(self, amount: int = 1) -> None:
        """Increment usage counter"""
        self.searches_used += amount
        self.updated_at = datetime.utcnow()
    
    def reset_usage(self) -> None:
        """Reset usage counter for new period"""
        self.searches_used = 0
        self.updated_at = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            'id': self.id,
            'customer_id': self.customer_id,
            'customer_email': self.customer_email,
            'tier_id': self.tier_id,
            'status': self.status.value,
            'stripe_subscription_id': self.stripe_subscription_id,
            'stripe_customer_id': self.stripe_customer_id,
            'current_period_start': self.current_period_start.isoformat() if self.current_period_start else None,
            'current_period_end': self.current_period_end.isoformat() if self.current_period_end else None,
            'cancel_at_period_end': self.cancel_at_period_end,
            'canceled_at': self.canceled_at.isoformat() if self.canceled_at else None,
            'trial_start': self.trial_start.isoformat() if self.trial_start else None,
            'trial_end': self.trial_end.isoformat() if self.trial_end else None,
            'searches_used': self.searches_used,
            'searches_quota': self.searches_quota,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Subscription':
        """Create from dictionary"""
        return cls(
            id=data['id'],
            customer_id=data['customer_id'],
            customer_email=data['customer_email'],
            tier_id=data['tier_id'],
            status=SubscriptionStatus(data['status']),
            stripe_subscription_id=data.get('stripe_subscription_id'),
            stripe_customer_id=data.get('stripe_customer_id'),
            current_period_start=datetime.fromisoformat(data['current_period_start']) if data.get('current_period_start') else None,
            current_period_end=datetime.fromisoformat(data['current_period_end']) if data.get('current_period_end') else None,
            cancel_at_period_end=data.get('cancel_at_period_end', False),
            canceled_at=datetime.fromisoformat(data['canceled_at']) if data.get('canceled_at') else None,
            trial_start=datetime.fromisoformat(data['trial_start']) if data.get('trial_start') else None,
            trial_end=datetime.fromisoformat(data['trial_end']) if data.get('trial_end') else None,
            searches_used=data.get('searches_used', 0),
            searches_quota=data.get('searches_quota', 0),
            created_at=datetime.fromisoformat(data['created_at']) if data.get('created_at') else None,
            updated_at=datetime.fromisoformat(data['updated_at']) if data.get('updated_at') else None,
            metadata=data.get('metadata', {})
        )

@dataclass
class PaymentRecord:
    """Payment record data model"""
    id: str
    subscription_id: str
    customer_id: str
    amount: Decimal
    currency: str
    status: PaymentStatus
    stripe_payment_intent_id: Optional[str] = None
    stripe_invoice_id: Optional[str] = None
    description: Optional[str] = None
    created_at: datetime = None
    updated_at: datetime = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow()
        if self.updated_at is None:
            self.updated_at = datetime.utcnow()
        if self.metadata is None:
            self.metadata = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            'id': self.id,
            'subscription_id': self.subscription_id,
            'customer_id': self.customer_id,
            'amount': float(self.amount),
            'currency': self.currency,
            'status': self.status.value,
            'stripe_payment_intent_id': self.stripe_payment_intent_id,
            'stripe_invoice_id': self.stripe_invoice_id,
            'description': self.description,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PaymentRecord':
        """Create from dictionary"""
        return cls(
            id=data['id'],
            subscription_id=data['subscription_id'],
            customer_id=data['customer_id'],
            amount=Decimal(str(data['amount'])),
            currency=data['currency'],
            status=PaymentStatus(data['status']),
            stripe_payment_intent_id=data.get('stripe_payment_intent_id'),
            stripe_invoice_id=data.get('stripe_invoice_id'),
            description=data.get('description'),
            created_at=datetime.fromisoformat(data['created_at']) if data.get('created_at') else None,
            updated_at=datetime.fromisoformat(data['updated_at']) if data.get('updated_at') else None,
            metadata=data.get('metadata', {})
        )

class SubscriptionManager:
    """
    Subscription management system with JSON-based storage
    
    Handles all subscription operations including:
    - Customer management
    - Subscription lifecycle
    - Usage tracking
    - Payment records
    """
    
    def __init__(self, data_dir: str = "data_storage"):
        """Initialize subscription manager"""
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        
        # File paths
        self.customers_file = self.data_dir / "customers.json"
        self.subscriptions_file = self.data_dir / "subscriptions.json"
        self.payments_file = self.data_dir / "payments.json"
        
        # Lock files for thread safety
        self.customers_lock = str(self.customers_file) + ".lock"
        self.subscriptions_lock = str(self.subscriptions_file) + ".lock"
        self.payments_lock = str(self.payments_file) + ".lock"
        
        # Initialize files
        self._initialize_files()
        
        logger.info("Subscription manager initialized")
    
    def _initialize_files(self):
        """Initialize JSON files if they don't exist"""
        for file_path in [self.customers_file, self.subscriptions_file, self.payments_file]:
            if not file_path.exists():
                with open(file_path, 'w') as f:
                    json.dump({}, f)
    
    def _load_json_file(self, file_path: Path, lock_file: str) -> Dict[str, Any]:
        """Load JSON file with thread safety"""
        try:
            with filelock.FileLock(lock_file):
                if file_path.exists():
                    with open(file_path, 'r') as f:
                        return json.load(f)
                return {}
        except Exception as e:
            logger.error(f"Error loading {file_path}: {e}")
            return {}
    
    def _save_json_file(self, file_path: Path, lock_file: str, data: Dict[str, Any]) -> bool:
        """Save JSON file with thread safety"""
        try:
            with filelock.FileLock(lock_file):
                with open(file_path, 'w') as f:
                    json.dump(data, f, indent=2, default=str)
                return True
        except Exception as e:
            logger.error(f"Error saving {file_path}: {e}")
            return False
    
    # ============================================================================
    # Customer Management
    # ============================================================================
    
    def create_customer(self, email: str, name: str = None, stripe_customer_id: str = None) -> Customer:
        """Create a new customer"""
        customer = Customer(
            id=str(uuid.uuid4()),
            email=email,
            name=name,
            stripe_customer_id=stripe_customer_id
        )
        
        customers = self._load_json_file(self.customers_file, self.customers_lock)
        customers[customer.id] = customer.to_dict()
        
        if self._save_json_file(self.customers_file, self.customers_lock, customers):
            logger.info(f"Created customer: {customer.id} for {email}")
            return customer
        else:
            raise Exception("Failed to save customer data")
    
    def get_customer(self, customer_id: str) -> Optional[Customer]:
        """Get customer by ID"""
        customers = self._load_json_file(self.customers_file, self.customers_lock)
        customer_data = customers.get(customer_id)
        
        if customer_data:
            return Customer.from_dict(customer_data)
        return None
    
    def get_customer_by_email(self, email: str) -> Optional[Customer]:
        """Get customer by email"""
        customers = self._load_json_file(self.customers_file, self.customers_lock)
        
        for customer_data in customers.values():
            if customer_data.get('email') == email:
                return Customer.from_dict(customer_data)
        return None
    
    def update_customer(self, customer_id: str, **kwargs) -> Optional[Customer]:
        """Update customer information"""
        customers = self._load_json_file(self.customers_file, self.customers_lock)
        
        if customer_id not in customers:
            return None
        
        customer_data = customers[customer_id]
        for key, value in kwargs.items():
            if hasattr(Customer, key):
                customer_data[key] = value
        
        customer_data['updated_at'] = datetime.utcnow().isoformat()
        customers[customer_id] = customer_data
        
        if self._save_json_file(self.customers_file, self.customers_lock, customers):
            return Customer.from_dict(customer_data)
        return None
    
    # ============================================================================
    # Subscription Management
    # ============================================================================
    
    def create_subscription(
        self,
        customer_id: str,
        customer_email: str,
        tier_id: str,
        searches_quota: int,
        stripe_subscription_id: str = None,
        stripe_customer_id: str = None,
        trial_days: int = None
    ) -> Subscription:
        """Create a new subscription"""
        
        subscription = Subscription(
            id=str(uuid.uuid4()),
            customer_id=customer_id,
            customer_email=customer_email,
            tier_id=tier_id,
            status=SubscriptionStatus.ACTIVE,
            stripe_subscription_id=stripe_subscription_id,
            stripe_customer_id=stripe_customer_id,
            searches_quota=searches_quota
        )
        
        # Set trial period if specified
        if trial_days:
            subscription.trial_start = datetime.utcnow()
            subscription.trial_end = datetime.utcnow() + timedelta(days=trial_days)
            subscription.status = SubscriptionStatus.TRIALING
        
        subscriptions = self._load_json_file(self.subscriptions_file, self.subscriptions_lock)
        subscriptions[subscription.id] = subscription.to_dict()
        
        if self._save_json_file(self.subscriptions_file, self.subscriptions_lock, subscriptions):
            logger.info(f"Created subscription: {subscription.id} for {customer_email}")
            return subscription
        else:
            raise Exception("Failed to save subscription data")
    
    def get_subscription(self, subscription_id: str) -> Optional[Subscription]:
        """Get subscription by ID"""
        subscriptions = self._load_json_file(self.subscriptions_file, self.subscriptions_lock)
        subscription_data = subscriptions.get(subscription_id)
        
        if subscription_data:
            return Subscription.from_dict(subscription_data)
        return None
    
    def get_customer_subscriptions(self, customer_id: str) -> List[Subscription]:
        """Get all subscriptions for a customer"""
        subscriptions = self._load_json_file(self.subscriptions_file, self.subscriptions_lock)
        customer_subscriptions = []
        
        for subscription_data in subscriptions.values():
            if subscription_data.get('customer_id') == customer_id:
                customer_subscriptions.append(Subscription.from_dict(subscription_data))
        
        return customer_subscriptions
    
    def get_subscription_by_email(self, email: str) -> Optional[Subscription]:
        """Get active subscription by email"""
        subscriptions = self._load_json_file(self.subscriptions_file, self.subscriptions_lock)
        
        for subscription_data in subscriptions.values():
            if (subscription_data.get('customer_email') == email and 
                subscription_data.get('status') == SubscriptionStatus.ACTIVE.value):
                return Subscription.from_dict(subscription_data)
        return None
    
    def update_subscription(self, subscription_id: str, **kwargs) -> Optional[Subscription]:
        """Update subscription information"""
        subscriptions = self._load_json_file(self.subscriptions_file, self.subscriptions_lock)
        
        if subscription_id not in subscriptions:
            return None
        
        subscription_data = subscriptions[subscription_id]
        for key, value in kwargs.items():
            if hasattr(Subscription, key):
                if key == 'status' and isinstance(value, str):
                    subscription_data[key] = value
                elif key in ['current_period_start', 'current_period_end', 'canceled_at', 'trial_start', 'trial_end']:
                    subscription_data[key] = value.isoformat() if isinstance(value, datetime) else value
                else:
                    subscription_data[key] = value
        
        subscription_data['updated_at'] = datetime.utcnow().isoformat()
        subscriptions[subscription_id] = subscription_data
        
        if self._save_json_file(self.subscriptions_file, self.subscriptions_lock, subscriptions):
            return Subscription.from_dict(subscription_data)
        return None
    
    def cancel_subscription(self, subscription_id: str, at_period_end: bool = True) -> Optional[Subscription]:
        """Cancel a subscription"""
        update_data = {
            'cancel_at_period_end': at_period_end
        }
        
        if not at_period_end:
            update_data['status'] = SubscriptionStatus.CANCELED.value
            update_data['canceled_at'] = datetime.utcnow()
        
        return self.update_subscription(subscription_id, **update_data)
    
    def increment_usage(self, subscription_id: str, amount: int = 1) -> Optional[Subscription]:
        """Increment subscription usage"""
        subscription = self.get_subscription(subscription_id)
        if subscription:
            subscription.increment_usage(amount)
            return self.update_subscription(subscription_id, 
                                         searches_used=subscription.searches_used,
                                         updated_at=subscription.updated_at)
        return None
    
    def reset_usage(self, subscription_id: str) -> Optional[Subscription]:
        """Reset subscription usage"""
        return self.update_subscription(subscription_id, searches_used=0)
    
    # ============================================================================
    # Payment Management
    # ============================================================================
    
    def create_payment_record(
        self,
        subscription_id: str,
        customer_id: str,
        amount: Decimal,
        currency: str,
        status: PaymentStatus,
        stripe_payment_intent_id: str = None,
        stripe_invoice_id: str = None,
        description: str = None
    ) -> PaymentRecord:
        """Create a payment record"""
        
        payment = PaymentRecord(
            id=str(uuid.uuid4()),
            subscription_id=subscription_id,
            customer_id=customer_id,
            amount=amount,
            currency=currency,
            status=status,
            stripe_payment_intent_id=stripe_payment_intent_id,
            stripe_invoice_id=stripe_invoice_id,
            description=description
        )
        
        payments = self._load_json_file(self.payments_file, self.payments_lock)
        payments[payment.id] = payment.to_dict()
        
        if self._save_json_file(self.payments_file, self.payments_lock, payments):
            logger.info(f"Created payment record: {payment.id} for ${amount}")
            return payment
        else:
            raise Exception("Failed to save payment data")
    
    def get_payment_record(self, payment_id: str) -> Optional[PaymentRecord]:
        """Get payment record by ID"""
        payments = self._load_json_file(self.payments_file, self.payments_lock)
        payment_data = payments.get(payment_id)
        
        if payment_data:
            return PaymentRecord.from_dict(payment_data)
        return None
    
    def get_subscription_payments(self, subscription_id: str) -> List[PaymentRecord]:
        """Get all payment records for a subscription"""
        payments = self._load_json_file(self.payments_file, self.payments_lock)
        subscription_payments = []
        
        for payment_data in payments.values():
            if payment_data.get('subscription_id') == subscription_id:
                subscription_payments.append(PaymentRecord.from_dict(payment_data))
        
        return subscription_payments
    
    # ============================================================================
    # Analytics and Reporting
    # ============================================================================
    
    def get_subscription_stats(self) -> Dict[str, Any]:
        """Get subscription statistics"""
        subscriptions = self._load_json_file(self.subscriptions_file, self.subscriptions_lock)
        
        stats = {
            'total_subscriptions': len(subscriptions),
            'active_subscriptions': 0,
            'canceled_subscriptions': 0,
            'trial_subscriptions': 0,
            'by_tier': {},
            'total_searches_used': 0,
            'total_searches_available': 0
        }
        
        for subscription_data in subscriptions.values():
            status = subscription_data.get('status')
            tier_id = subscription_data.get('tier_id')
            
            if status == SubscriptionStatus.ACTIVE.value:
                stats['active_subscriptions'] += 1
            elif status == SubscriptionStatus.CANCELED.value:
                stats['canceled_subscriptions'] += 1
            elif status == SubscriptionStatus.TRIALING.value:
                stats['trial_subscriptions'] += 1
            
            # Tier statistics
            if tier_id not in stats['by_tier']:
                stats['by_tier'][tier_id] = 0
            stats['by_tier'][tier_id] += 1
            
            # Usage statistics
            stats['total_searches_used'] += subscription_data.get('searches_used', 0)
            stats['total_searches_available'] += subscription_data.get('searches_quota', 0)
        
        return stats
    
    def get_revenue_stats(self) -> Dict[str, Any]:
        """Get revenue statistics"""
        payments = self._load_json_file(self.payments_file, self.payments_lock)
        
        stats = {
            'total_payments': len(payments),
            'total_revenue': 0.0,
            'successful_payments': 0,
            'failed_payments': 0,
            'by_currency': {}
        }
        
        for payment_data in payments.values():
            amount = payment_data.get('amount', 0)
            currency = payment_data.get('currency', 'usd')
            status = payment_data.get('status')
            
            if status == PaymentStatus.SUCCEEDED.value:
                stats['successful_payments'] += 1
                stats['total_revenue'] += amount
                
                if currency not in stats['by_currency']:
                    stats['by_currency'][currency] = 0
                stats['by_currency'][currency] += amount
            elif status == PaymentStatus.FAILED.value:
                stats['failed_payments'] += 1
        
        return stats


# Global instance
subscription_manager = None

def get_subscription_manager() -> SubscriptionManager:
    """Get global subscription manager instance"""
    global subscription_manager
    if subscription_manager is None:
        subscription_manager = SubscriptionManager()
    return subscription_manager 