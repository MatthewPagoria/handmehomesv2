"""
Usage Tracking Models
====================

Comprehensive models for tracking user usage, quotas, and billing metrics.
"""

from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, ForeignKey, Enum, Numeric
from sqlalchemy.orm import relationship
from sqlalchemy import func
from . import db
import json
from typing import Dict, List, Optional, Any
import enum


class UsageType(enum.Enum):
    """Usage type enumeration"""
    ADDRESS_SEARCH = "address_search"
    ZIP_SEARCH = "zip_search"
    PROPERTY_ANALYSIS = "property_analysis"
    MARKET_REPORT = "market_report"
    BULK_ANALYSIS = "bulk_analysis"
    API_CALL = "api_call"


class BillingPeriodType(enum.Enum):
    """Billing period type enumeration"""
    MONTHLY = "monthly"
    ANNUAL = "annual"
    WEEKLY = "weekly"
    DAILY = "daily"


class UsageRecord(db.Model):
    """
    Usage record model for tracking individual user actions.
    
    This model provides detailed tracking of all billable user activities
    including property searches, API calls, and other services.
    """
    
    __tablename__ = 'usage_records'
    
    # Primary key
    id = Column(Integer, primary_key=True)
    
    # User relationship
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    
    # Usage details
    usage_type = Column(Enum(UsageType), nullable=False, index=True)
    search_type = Column(String(50), nullable=True)  # Legacy compatibility
    description = Column(String(500), nullable=True)
    
    # Quantity and cost
    quantity = Column(Integer, default=1, nullable=False)
    unit_cost = Column(Numeric(10, 4), nullable=False, default=0.0000)
    total_cost = Column(Numeric(10, 2), nullable=False, default=0.00)
    cost = Column(Numeric(10, 2), nullable=False, default=0.00)  # Legacy compatibility
    
    # Billing period information
    billing_period_start = Column(DateTime, nullable=False, index=True)
    billing_period_end = Column(DateTime, nullable=False, index=True)
    billing_period_type = Column(Enum(BillingPeriodType), default=BillingPeriodType.MONTHLY, nullable=False)
    
    # Request metadata
    request_id = Column(String(255), nullable=True, index=True)
    session_id = Column(String(255), nullable=True)
    ip_address = Column(String(45), nullable=True)  # IPv6 compatible
    user_agent = Column(Text, nullable=True)
    
    # Geographic information
    country = Column(String(2), nullable=True)
    region = Column(String(100), nullable=True)
    city = Column(String(100), nullable=True)
    
    # Performance metrics
    response_time_ms = Column(Integer, nullable=True)
    api_provider = Column(String(100), nullable=True)  # 'homeharvest', 'rentspree', etc.
    
    # Processing status
    status = Column(String(50), default='completed', nullable=False)  # completed, failed, partial
    error_message = Column(Text, nullable=True)
    
    # Metadata
    metadata = Column(Text, nullable=True)  # JSON stored as text
    
    # Timestamps
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship('User', back_populates='usage_records')
    
    def __init__(self, user_id: int, usage_type: UsageType = None, search_type: str = None, 
                 cost: Decimal = None, **kwargs):
        """Initialize usage record with smart defaults"""
        self.user_id = user_id
        
        # Handle legacy search_type parameter
        if search_type and not usage_type:
            if search_type == 'address':
                self.usage_type = UsageType.ADDRESS_SEARCH
            elif search_type == 'zip':
                self.usage_type = UsageType.ZIP_SEARCH
            else:
                self.usage_type = UsageType.PROPERTY_ANALYSIS
            self.search_type = search_type
        else:
            self.usage_type = usage_type or UsageType.PROPERTY_ANALYSIS
        
        # Set cost values
        if cost:
            self.cost = cost
            self.total_cost = cost
            self.unit_cost = cost
        
        # Set billing period defaults
        now = datetime.utcnow()
        self.billing_period_start = kwargs.get('billing_period_start', now.replace(day=1))
        
        # Calculate end of month for billing period end
        if now.month == 12:
            next_month = now.replace(year=now.year + 1, month=1, day=1)
        else:
            next_month = now.replace(month=now.month + 1, day=1)
        self.billing_period_end = kwargs.get('billing_period_end', next_month - timedelta(days=1))
        
        # Apply any additional kwargs
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
    
    def __repr__(self):
        return f'<UsageRecord user_id={self.user_id} type={self.usage_type.value} cost=${self.total_cost}>'
    
    # Usage analysis methods
    
    def get_cost_per_unit(self) -> Decimal:
        """Get cost per unit of usage"""
        if self.quantity <= 0:
            return Decimal('0.00')
        return self.total_cost / self.quantity
    
    def is_current_billing_period(self) -> bool:
        """Check if usage record is in current billing period"""
        now = datetime.utcnow()
        return self.billing_period_start <= now <= self.billing_period_end
    
    def get_efficiency_score(self) -> float:
        """Get efficiency score based on response time"""
        if not self.response_time_ms:
            return 100.0
        
        # Score based on response time (lower is better)
        if self.response_time_ms < 1000:  # < 1 second
            return 100.0
        elif self.response_time_ms < 3000:  # < 3 seconds
            return 80.0
        elif self.response_time_ms < 5000:  # < 5 seconds
            return 60.0
        else:
            return 40.0
    
    # Metadata management
    
    def get_metadata(self) -> Dict[str, Any]:
        """Get usage metadata as dictionary"""
        if not self.metadata:
            return {}
        try:
            return json.loads(self.metadata)
        except (json.JSONDecodeError, TypeError):
            return {}
    
    def set_metadata(self, metadata: Dict[str, Any]) -> None:
        """Set usage metadata from dictionary"""
        self.metadata = json.dumps(metadata)
    
    def add_metadata(self, key: str, value: Any) -> None:
        """Add a single metadata field"""
        metadata = self.get_metadata()
        metadata[key] = value
        self.set_metadata(metadata)
    
    # Reporting and analytics
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert usage record to dictionary for API responses"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'usage_type': self.usage_type.value,
            'search_type': self.search_type,
            'description': self.description,
            'quantity': self.quantity,
            'unit_cost': float(self.unit_cost),
            'total_cost': float(self.total_cost),
            'billing_period_start': self.billing_period_start.isoformat(),
            'billing_period_end': self.billing_period_end.isoformat(),
            'billing_period_type': self.billing_period_type.value,
            'status': self.status,
            'response_time_ms': self.response_time_ms,
            'api_provider': self.api_provider,
            'efficiency_score': self.get_efficiency_score(),
            'country': self.country,
            'region': self.region,
            'city': self.city,
            'timestamp': self.timestamp.isoformat(),
            'created_at': self.created_at.isoformat()
        }
    
    # Class methods for analytics
    
    @classmethod
    def get_user_usage_summary(cls, user_id: int, start_date: datetime = None, 
                              end_date: datetime = None) -> Dict[str, Any]:
        """Get comprehensive usage summary for a user"""
        if not start_date:
            start_date = datetime.utcnow().replace(day=1)  # Start of current month
        if not end_date:
            end_date = datetime.utcnow()
        
        # Base query
        query = cls.query.filter(
            cls.user_id == user_id,
            cls.timestamp >= start_date,
            cls.timestamp <= end_date
        )
        
        # Total usage
        total_records = query.count()
        total_cost = query.with_entities(func.sum(cls.total_cost)).scalar() or Decimal('0.00')
        
        # Usage by type
        usage_by_type = {}
        type_query = query.with_entities(
            cls.usage_type,
            func.count(cls.id).label('count'),
            func.sum(cls.total_cost).label('cost')
        ).group_by(cls.usage_type)
        
        for record in type_query:
            usage_by_type[record.usage_type.value] = {
                'count': record.count,
                'cost': float(record.cost or 0)
            }
        
        # Daily usage breakdown
        daily_usage = {}
        daily_query = query.with_entities(
            func.date(cls.timestamp).label('date'),
            func.count(cls.id).label('count'),
            func.sum(cls.total_cost).label('cost')
        ).group_by(func.date(cls.timestamp))
        
        for record in daily_query:
            daily_usage[record.date.isoformat()] = {
                'count': record.count,
                'cost': float(record.cost or 0)
            }
        
        return {
            'user_id': user_id,
            'period_start': start_date.isoformat(),
            'period_end': end_date.isoformat(),
            'total_records': total_records,
            'total_cost': float(total_cost),
            'usage_by_type': usage_by_type,
            'daily_usage': daily_usage,
            'average_cost_per_usage': float(total_cost / total_records) if total_records > 0 else 0
        }
    
    @classmethod
    def get_system_usage_stats(cls, start_date: datetime = None, 
                              end_date: datetime = None) -> Dict[str, Any]:
        """Get system-wide usage statistics"""
        if not start_date:
            start_date = datetime.utcnow().replace(day=1)
        if not end_date:
            end_date = datetime.utcnow()
        
        query = cls.query.filter(
            cls.timestamp >= start_date,
            cls.timestamp <= end_date
        )
        
        # Total system usage
        total_records = query.count()
        total_cost = query.with_entities(func.sum(cls.total_cost)).scalar() or Decimal('0.00')
        unique_users = query.with_entities(func.count(func.distinct(cls.user_id))).scalar() or 0
        
        # Usage by type
        usage_by_type = {}
        type_query = query.with_entities(
            cls.usage_type,
            func.count(cls.id).label('count'),
            func.sum(cls.total_cost).label('cost'),
            func.avg(cls.response_time_ms).label('avg_response_time')
        ).group_by(cls.usage_type)
        
        for record in type_query:
            usage_by_type[record.usage_type.value] = {
                'count': record.count,
                'cost': float(record.cost or 0),
                'avg_response_time': int(record.avg_response_time or 0)
            }
        
        return {
            'period_start': start_date.isoformat(),
            'period_end': end_date.isoformat(),
            'total_records': total_records,
            'total_cost': float(total_cost),
            'unique_users': unique_users,
            'usage_by_type': usage_by_type,
            'average_cost_per_user': float(total_cost / unique_users) if unique_users > 0 else 0
        }


class UsageQuota(db.Model):
    """
    Usage quota model for managing user quotas and limits.
    
    This model defines usage limits and quotas for different
    subscription tiers and custom user allocations.
    """
    
    __tablename__ = 'usage_quotas'
    
    # Primary key
    id = Column(Integer, primary_key=True)
    
    # User relationship
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    
    # Quota details
    usage_type = Column(Enum(UsageType), nullable=False, index=True)
    quota_limit = Column(Integer, nullable=False)  # -1 for unlimited
    quota_used = Column(Integer, default=0, nullable=False)
    quota_period = Column(Enum(BillingPeriodType), default=BillingPeriodType.MONTHLY, nullable=False)
    
    # Period tracking
    period_start = Column(DateTime, nullable=False)
    period_end = Column(DateTime, nullable=False)
    last_reset_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Quota settings
    auto_reset = Column(Boolean, default=True, nullable=False)
    overage_allowed = Column(Boolean, default=False, nullable=False)
    overage_rate = Column(Numeric(10, 4), nullable=True)  # Cost per overage unit
    
    # Alerts and notifications
    alert_threshold_percent = Column(Integer, default=80, nullable=False)  # Alert at 80% usage
    alert_sent = Column(Boolean, default=False, nullable=False)
    overage_alert_sent = Column(Boolean, default=False, nullable=False)
    
    # Metadata
    metadata = Column(Text, nullable=True)
    description = Column(String(500), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship('User')
    
    def __repr__(self):
        return f'<UsageQuota user_id={self.user_id} type={self.usage_type.value} {self.quota_used}/{self.quota_limit}>'
    
    # Quota management methods
    
    def get_usage_percentage(self) -> float:
        """Get usage as percentage of quota"""
        if self.quota_limit <= 0:
            return 0.0
        return (self.quota_used / self.quota_limit) * 100
    
    def get_remaining_quota(self) -> int:
        """Get remaining quota (-1 if unlimited)"""
        if self.quota_limit == -1:
            return -1  # Unlimited
        return max(0, self.quota_limit - self.quota_used)
    
    def is_quota_exceeded(self) -> bool:
        """Check if quota is exceeded"""
        if self.quota_limit == -1:
            return False  # Unlimited
        return self.quota_used > self.quota_limit
    
    def is_near_limit(self) -> bool:
        """Check if quota is near the alert threshold"""
        if self.quota_limit == -1:
            return False  # Unlimited
        usage_percent = self.get_usage_percentage()
        return usage_percent >= self.alert_threshold_percent
    
    def can_use(self, quantity: int = 1) -> bool:
        """Check if user can use specified quantity"""
        if self.quota_limit == -1:
            return True  # Unlimited
        
        if self.overage_allowed:
            return True  # Overage allowed
        
        return (self.quota_used + quantity) <= self.quota_limit
    
    def consume_quota(self, quantity: int = 1) -> bool:
        """Consume quota and return success status"""
        if not self.can_use(quantity) and not self.overage_allowed:
            return False
        
        self.quota_used += quantity
        self.updated_at = datetime.utcnow()
        
        # Check if we need to send alerts
        if self.is_near_limit() and not self.alert_sent:
            self.alert_sent = True
            # Trigger alert notification (implement in service layer)
        
        if self.is_quota_exceeded() and not self.overage_alert_sent:
            self.overage_alert_sent = True
            # Trigger overage notification (implement in service layer)
        
        db.session.commit()
        return True
    
    def reset_quota(self) -> None:
        """Reset quota for new period"""
        self.quota_used = 0
        self.alert_sent = False
        self.overage_alert_sent = False
        self.last_reset_date = datetime.utcnow()
        
        # Update period dates
        self._update_period_dates()
        
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def _update_period_dates(self) -> None:
        """Update period start and end dates based on quota period"""
        now = datetime.utcnow()
        
        if self.quota_period == BillingPeriodType.MONTHLY:
            self.period_start = now.replace(day=1)
            if now.month == 12:
                self.period_end = now.replace(year=now.year + 1, month=1, day=1) - timedelta(days=1)
            else:
                self.period_end = now.replace(month=now.month + 1, day=1) - timedelta(days=1)
        elif self.quota_period == BillingPeriodType.WEEKLY:
            days_since_monday = now.weekday()
            self.period_start = now - timedelta(days=days_since_monday)
            self.period_end = self.period_start + timedelta(days=6)
        elif self.quota_period == BillingPeriodType.DAILY:
            self.period_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            self.period_end = self.period_start + timedelta(days=1) - timedelta(seconds=1)
        elif self.quota_period == BillingPeriodType.ANNUAL:
            self.period_start = now.replace(month=1, day=1)
            self.period_end = now.replace(year=now.year + 1, month=1, day=1) - timedelta(days=1)
    
    def needs_reset(self) -> bool:
        """Check if quota needs to be reset for new period"""
        if not self.auto_reset:
            return False
        
        now = datetime.utcnow()
        return now > self.period_end
    
    def calculate_overage_cost(self) -> Decimal:
        """Calculate cost of overage usage"""
        if not self.is_quota_exceeded() or not self.overage_rate:
            return Decimal('0.00')
        
        overage_quantity = self.quota_used - self.quota_limit
        return overage_quantity * self.overage_rate
    
    # Metadata management
    
    def get_metadata(self) -> Dict[str, Any]:
        """Get quota metadata as dictionary"""
        if not self.metadata:
            return {}
        try:
            return json.loads(self.metadata)
        except (json.JSONDecodeError, TypeError):
            return {}
    
    def set_metadata(self, metadata: Dict[str, Any]) -> None:
        """Set quota metadata from dictionary"""
        self.metadata = json.dumps(metadata)
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    # Reporting and analytics
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert quota to dictionary for API responses"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'usage_type': self.usage_type.value,
            'quota_limit': self.quota_limit,
            'quota_used': self.quota_used,
            'quota_period': self.quota_period.value,
            'usage_percentage': self.get_usage_percentage(),
            'remaining_quota': self.get_remaining_quota(),
            'is_quota_exceeded': self.is_quota_exceeded(),
            'is_near_limit': self.is_near_limit(),
            'overage_allowed': self.overage_allowed,
            'overage_cost': float(self.calculate_overage_cost()),
            'period_start': self.period_start.isoformat(),
            'period_end': self.period_end.isoformat(),
            'needs_reset': self.needs_reset(),
            'alert_threshold_percent': self.alert_threshold_percent,
            'description': self.description,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    # Class methods
    
    @classmethod
    def create_quota(cls, user_id: int, usage_type: UsageType, quota_limit: int, 
                    quota_period: BillingPeriodType = BillingPeriodType.MONTHLY, 
                    **kwargs) -> 'UsageQuota':
        """Create a new usage quota"""
        quota = cls(
            user_id=user_id,
            usage_type=usage_type,
            quota_limit=quota_limit,
            quota_period=quota_period,
            **kwargs
        )
        
        # Set period dates
        quota._update_period_dates()
        
        db.session.add(quota)
        db.session.commit()
        
        return quota
    
    @classmethod
    def get_user_quota(cls, user_id: int, usage_type: UsageType) -> Optional['UsageQuota']:
        """Get user quota for specific usage type"""
        return cls.query.filter_by(user_id=user_id, usage_type=usage_type).first()
    
    @classmethod
    def reset_expired_quotas(cls) -> int:
        """Reset all expired quotas that need auto-reset"""
        now = datetime.utcnow()
        expired_quotas = cls.query.filter(
            cls.auto_reset == True,
            cls.period_end < now
        ).all()
        
        count = 0
        for quota in expired_quotas:
            quota.reset_quota()
            count += 1
        
        return count
