"""
Subscription Plan Models
=======================

Models for managing subscription plans, features, and pricing.
"""

from datetime import datetime
from decimal import Decimal
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, ForeignKey, Enum, Numeric
from sqlalchemy.orm import relationship
from . import db
import json
from typing import Dict, List, Optional, Any
import enum


class PlanInterval(enum.Enum):
    """Plan billing interval enumeration"""
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    YEAR = "year"


class PlanStatus(enum.Enum):
    """Plan status enumeration"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ARCHIVED = "archived"
    DRAFT = "draft"


class FeatureType(enum.Enum):
    """Feature type enumeration"""
    BOOLEAN = "boolean"      # True/False feature
    NUMERIC = "numeric"      # Numeric limit (searches, users, etc.)
    TEXT = "text"           # Text-based feature
    JSON = "json"           # Complex JSON feature


class SubscriptionPlan(db.Model):
    """
    Subscription plan model for managing subscription tiers.
    
    This model defines available subscription plans with their
    pricing, features, and limits.
    """
    
    __tablename__ = 'subscription_plans'
    
    # Primary key
    id = Column(Integer, primary_key=True)
    
    # Plan identification
    plan_id = Column(String(100), unique=True, nullable=False, index=True)  # 'free', 'starter', 'pro', etc.
    name = Column(String(255), nullable=False)
    display_name = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)
    
    # Stripe integration
    stripe_product_id = Column(String(255), nullable=True)
    stripe_price_id = Column(String(255), nullable=True)
    
    # Pricing information
    price = Column(Numeric(10, 2), nullable=False, default=0.00)
    currency = Column(String(3), default='usd', nullable=False)
    billing_interval = Column(Enum(PlanInterval), default=PlanInterval.MONTH, nullable=False)
    interval_count = Column(Integer, default=1, nullable=False)  # e.g., every 3 months
    
    # Trial settings
    trial_period_days = Column(Integer, nullable=True)
    
    # Plan status and visibility
    status = Column(Enum(PlanStatus), default=PlanStatus.ACTIVE, nullable=False)
    is_public = Column(Boolean, default=True, nullable=False)  # Visible to customers
    is_legacy = Column(Boolean, default=False, nullable=False)  # No longer offered to new customers
    
    # Usage limits
    searches_per_month = Column(Integer, nullable=False, default=0)
    max_team_members = Column(Integer, nullable=True)  # For enterprise plans
    max_organizations = Column(Integer, nullable=True)
    
    # Feature flags
    features = Column(Text, nullable=True)  # JSON list of features
    
    # Ordering and display
    sort_order = Column(Integer, default=0, nullable=False)
    is_featured = Column(Boolean, default=False, nullable=False)
    is_popular = Column(Boolean, default=False, nullable=False)
    
    # Marketing information
    marketing_title = Column(String(255), nullable=True)
    marketing_subtitle = Column(String(500), nullable=True)
    call_to_action = Column(String(100), nullable=True)  # "Get Started", "Upgrade", etc.
    
    # Metadata
    metadata = Column(Text, nullable=True)  # JSON stored as text
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    plan_features = relationship('PlanFeature', back_populates='plan', lazy='dynamic')
    subscriptions = relationship('Subscription', backref='plan', lazy='dynamic')
    
    def __init__(self, plan_id: str, name: str, price: Decimal, **kwargs):
        """Initialize subscription plan"""
        self.plan_id = plan_id
        self.name = name
        self.price = price
        self.display_name = kwargs.get('display_name', name)
        
        # Apply any additional kwargs
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
    
    def __repr__(self):
        return f'<SubscriptionPlan {self.plan_id} ${self.price}/{self.billing_interval.value}>'
    
    # Plan management methods
    
    def is_active(self) -> bool:
        """Check if plan is currently active"""
        return self.status == PlanStatus.ACTIVE
    
    def is_available_for_signup(self) -> bool:
        """Check if plan is available for new signups"""
        return self.is_active() and self.is_public and not self.is_legacy
    
    def get_monthly_price(self) -> Decimal:
        """Get equivalent monthly price regardless of billing interval"""
        if self.billing_interval == PlanInterval.MONTH:
            return self.price / self.interval_count
        elif self.billing_interval == PlanInterval.YEAR:
            return (self.price / self.interval_count) / 12
        elif self.billing_interval == PlanInterval.WEEK:
            return (self.price / self.interval_count) * 4.33  # Average weeks per month
        elif self.billing_interval == PlanInterval.DAY:
            return (self.price / self.interval_count) * 30.44  # Average days per month
        else:
            return self.price
    
    def get_annual_price(self) -> Decimal:
        """Get equivalent annual price"""
        return self.get_monthly_price() * 12
    
    def calculate_savings_vs_monthly(self, monthly_plan: 'SubscriptionPlan') -> Dict[str, Any]:
        """Calculate savings compared to monthly plan"""
        if self.billing_interval == PlanInterval.MONTH:
            return {'savings_amount': Decimal('0.00'), 'savings_percent': 0.0}
        
        annual_cost_this = self.get_annual_price()
        annual_cost_monthly = monthly_plan.get_annual_price()
        
        savings_amount = annual_cost_monthly - annual_cost_this
        savings_percent = (savings_amount / annual_cost_monthly) * 100 if annual_cost_monthly > 0 else 0
        
        return {
            'savings_amount': savings_amount,
            'savings_percent': float(savings_percent)
        }
    
    # Feature management
    
    def get_features_list(self) -> List[str]:
        """Get list of features for this plan"""
        if not self.features:
            return []
        try:
            return json.loads(self.features)
        except (json.JSONDecodeError, TypeError):
            return []
    
    def set_features_list(self, features: List[str]) -> None:
        """Set list of features for this plan"""
        self.features = json.dumps(features)
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def has_feature(self, feature: str) -> bool:
        """Check if plan has a specific feature"""
        features_list = self.get_features_list()
        return feature in features_list or 'all_features' in features_list
    
    def add_feature(self, feature: str) -> None:
        """Add a feature to the plan"""
        features_list = self.get_features_list()
        if feature not in features_list:
            features_list.append(feature)
            self.set_features_list(features_list)
    
    def remove_feature(self, feature: str) -> None:
        """Remove a feature from the plan"""
        features_list = self.get_features_list()
        if feature in features_list:
            features_list.remove(feature)
            self.set_features_list(features_list)
    
    def get_detailed_features(self) -> List[Dict[str, Any]]:
        """Get detailed feature information including limits"""
        features = []
        for plan_feature in self.plan_features:
            features.append(plan_feature.to_dict())
        return features
    
    # Metadata management
    
    def get_metadata(self) -> Dict[str, Any]:
        """Get plan metadata as dictionary"""
        if not self.metadata:
            return {}
        try:
            return json.loads(self.metadata)
        except (json.JSONDecodeError, TypeError):
            return {}
    
    def set_metadata(self, metadata: Dict[str, Any]) -> None:
        """Set plan metadata from dictionary"""
        self.metadata = json.dumps(metadata)
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def update_metadata(self, key: str, value: Any) -> None:
        """Update a single metadata field"""
        metadata = self.get_metadata()
        metadata[key] = value
        self.set_metadata(metadata)
    
    # Marketing and display
    
    def get_display_price(self) -> str:
        """Get formatted display price"""
        if self.price == 0:
            return "Free"
        
        price_str = f"${self.price:.2f}"
        
        if self.billing_interval == PlanInterval.MONTH:
            return f"{price_str}/month"
        elif self.billing_interval == PlanInterval.YEAR:
            return f"{price_str}/year"
        elif self.billing_interval == PlanInterval.WEEK:
            return f"{price_str}/week"
        elif self.billing_interval == PlanInterval.DAY:
            return f"{price_str}/day"
        else:
            return price_str
    
    def get_marketing_badges(self) -> List[str]:
        """Get marketing badges for this plan"""
        badges = []
        if self.is_popular:
            badges.append("Most Popular")
        if self.is_featured:
            badges.append("Featured")
        if self.trial_period_days and self.trial_period_days > 0:
            badges.append(f"{self.trial_period_days}-Day Free Trial")
        return badges
    
    # Analytics and reporting
    
    def get_subscriber_count(self) -> int:
        """Get number of active subscribers to this plan"""
        from .subscription import SubscriptionStatus
        return self.subscriptions.filter_by(status=SubscriptionStatus.ACTIVE).count()
    
    def get_revenue_metrics(self, start_date: datetime = None, end_date: datetime = None) -> Dict[str, Any]:
        """Get revenue metrics for this plan"""
        from .subscription import SubscriptionStatus
        
        # Active subscriptions
        active_subs = self.subscriptions.filter_by(status=SubscriptionStatus.ACTIVE).count()
        
        # Monthly recurring revenue
        mrr = active_subs * self.get_monthly_price()
        
        # Annual recurring revenue
        arr = mrr * 12
        
        return {
            'active_subscriptions': active_subs,
            'monthly_recurring_revenue': float(mrr),
            'annual_recurring_revenue': float(arr),
            'average_revenue_per_user': float(self.get_monthly_price())
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert plan to dictionary for API responses"""
        return {
            'id': self.id,
            'plan_id': self.plan_id,
            'name': self.name,
            'display_name': self.display_name,
            'description': self.description,
            'price': float(self.price),
            'currency': self.currency,
            'billing_interval': self.billing_interval.value,
            'interval_count': self.interval_count,
            'display_price': self.get_display_price(),
            'monthly_price': float(self.get_monthly_price()),
            'annual_price': float(self.get_annual_price()),
            'trial_period_days': self.trial_period_days,
            'status': self.status.value,
            'is_public': self.is_public,
            'is_legacy': self.is_legacy,
            'is_active': self.is_active(),
            'is_available_for_signup': self.is_available_for_signup(),
            'searches_per_month': self.searches_per_month,
            'max_team_members': self.max_team_members,
            'max_organizations': self.max_organizations,
            'features': self.get_features_list(),
            'detailed_features': self.get_detailed_features(),
            'sort_order': self.sort_order,
            'is_featured': self.is_featured,
            'is_popular': self.is_popular,
            'marketing_title': self.marketing_title,
            'marketing_subtitle': self.marketing_subtitle,
            'call_to_action': self.call_to_action,
            'marketing_badges': self.get_marketing_badges(),
            'subscriber_count': self.get_subscriber_count(),
            'stripe_product_id': self.stripe_product_id,
            'stripe_price_id': self.stripe_price_id,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    # Class methods
    
    @classmethod
    def create_plan(cls, plan_id: str, name: str, price: Decimal, **kwargs) -> 'SubscriptionPlan':
        """Create a new subscription plan"""
        plan = cls(plan_id=plan_id, name=name, price=price, **kwargs)
        db.session.add(plan)
        db.session.commit()
        return plan
    
    @classmethod
    def get_by_plan_id(cls, plan_id: str) -> Optional['SubscriptionPlan']:
        """Get plan by plan ID"""
        return cls.query.filter_by(plan_id=plan_id).first()
    
    @classmethod
    def get_public_plans(cls) -> List['SubscriptionPlan']:
        """Get all public plans available for signup"""
        return cls.query.filter_by(
            status=PlanStatus.ACTIVE,
            is_public=True,
            is_legacy=False
        ).order_by(cls.sort_order).all()
    
    @classmethod
    def get_featured_plans(cls) -> List['SubscriptionPlan']:
        """Get featured plans"""
        return cls.query.filter_by(
            status=PlanStatus.ACTIVE,
            is_public=True,
            is_featured=True
        ).order_by(cls.sort_order).all()


class PlanFeature(db.Model):
    """
    Plan feature model for detailed feature definitions.
    
    This model provides granular control over plan features
    with support for boolean, numeric, and complex features.
    """
    
    __tablename__ = 'plan_features'
    
    # Primary key
    id = Column(Integer, primary_key=True)
    
    # Plan relationship
    plan_id = Column(Integer, ForeignKey('subscription_plans.id'), nullable=False)
    
    # Feature identification
    feature_key = Column(String(100), nullable=False, index=True)
    feature_name = Column(String(255), nullable=False)
    feature_description = Column(Text, nullable=True)
    
    # Feature type and value
    feature_type = Column(Enum(FeatureType), nullable=False)
    
    # Value fields (only one should be populated based on feature_type)
    boolean_value = Column(Boolean, nullable=True)
    numeric_value = Column(Integer, nullable=True)
    text_value = Column(Text, nullable=True)
    json_value = Column(Text, nullable=True)
    
    # Feature configuration
    is_unlimited = Column(Boolean, default=False, nullable=False)  # For numeric features
    is_core_feature = Column(Boolean, default=False, nullable=False)  # Core vs add-on
    is_visible = Column(Boolean, default=True, nullable=False)  # Show in plan comparison
    
    # Display information
    display_order = Column(Integer, default=0, nullable=False)
    display_format = Column(String(255), nullable=True)  # e.g., "{value} searches per month"
    icon = Column(String(100), nullable=True)  # Icon class or name
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    plan = relationship('SubscriptionPlan', back_populates='plan_features')
    
    def __repr__(self):
        return f'<PlanFeature {self.feature_key} plan_id={self.plan_id}>'
    
    # Feature value methods
    
    def get_value(self) -> Any:
        """Get the feature value based on its type"""
        if self.feature_type == FeatureType.BOOLEAN:
            return self.boolean_value
        elif self.feature_type == FeatureType.NUMERIC:
            return self.numeric_value if not self.is_unlimited else -1
        elif self.feature_type == FeatureType.TEXT:
            return self.text_value
        elif self.feature_type == FeatureType.JSON:
            try:
                return json.loads(self.json_value) if self.json_value else None
            except (json.JSONDecodeError, TypeError):
                return None
        return None
    
    def set_value(self, value: Any) -> None:
        """Set the feature value based on its type"""
        # Clear all value fields first
        self.boolean_value = None
        self.numeric_value = None
        self.text_value = None
        self.json_value = None
        
        if self.feature_type == FeatureType.BOOLEAN:
            self.boolean_value = bool(value)
        elif self.feature_type == FeatureType.NUMERIC:
            if value == -1 or value == "unlimited":
                self.is_unlimited = True
                self.numeric_value = None
            else:
                self.is_unlimited = False
                self.numeric_value = int(value)
        elif self.feature_type == FeatureType.TEXT:
            self.text_value = str(value)
        elif self.feature_type == FeatureType.JSON:
            self.json_value = json.dumps(value)
        
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def get_display_value(self) -> str:
        """Get formatted display value for UI"""
        value = self.get_value()
        
        if self.feature_type == FeatureType.BOOLEAN:
            return "✓" if value else "✗"
        elif self.feature_type == FeatureType.NUMERIC:
            if self.is_unlimited:
                return "Unlimited"
            elif self.display_format:
                return self.display_format.format(value=value)
            else:
                return str(value)
        elif self.feature_type == FeatureType.TEXT:
            return str(value) if value else ""
        elif self.feature_type == FeatureType.JSON:
            return json.dumps(value) if value else ""
        
        return ""
    
    def is_enabled(self) -> bool:
        """Check if feature is enabled"""
        if self.feature_type == FeatureType.BOOLEAN:
            return bool(self.boolean_value)
        elif self.feature_type == FeatureType.NUMERIC:
            return self.is_unlimited or (self.numeric_value is not None and self.numeric_value > 0)
        elif self.feature_type == FeatureType.TEXT:
            return bool(self.text_value)
        elif self.feature_type == FeatureType.JSON:
            return bool(self.json_value)
        
        return False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert feature to dictionary for API responses"""
        return {
            'id': self.id,
            'plan_id': self.plan_id,
            'feature_key': self.feature_key,
            'feature_name': self.feature_name,
            'feature_description': self.feature_description,
            'feature_type': self.feature_type.value,
            'value': self.get_value(),
            'display_value': self.get_display_value(),
            'is_unlimited': self.is_unlimited,
            'is_core_feature': self.is_core_feature,
            'is_visible': self.is_visible,
            'is_enabled': self.is_enabled(),
            'display_order': self.display_order,
            'display_format': self.display_format,
            'icon': self.icon,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    # Class methods
    
    @classmethod
    def create_feature(cls, plan_id: int, feature_key: str, feature_name: str, 
                      feature_type: FeatureType, value: Any, **kwargs) -> 'PlanFeature':
        """Create a new plan feature"""
        feature = cls(
            plan_id=plan_id,
            feature_key=feature_key,
            feature_name=feature_name,
            feature_type=feature_type,
            **kwargs
        )
        
        feature.set_value(value)
        
        db.session.add(feature)
        db.session.commit()
        
        return feature
    
    @classmethod
    def get_plan_feature(cls, plan_id: int, feature_key: str) -> Optional['PlanFeature']:
        """Get specific feature for a plan"""
        return cls.query.filter_by(plan_id=plan_id, feature_key=feature_key).first()
