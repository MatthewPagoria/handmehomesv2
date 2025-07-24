"""
Analytics and Reporting Models
==============================

Models for business intelligence, revenue tracking, and analytics.
"""

from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, ForeignKey, Enum, Numeric
from sqlalchemy.orm import relationship
from sqlalchemy import func, and_, or_
from . import db
import json
from typing import Dict, List, Optional, Any
import enum


class MetricType(enum.Enum):
    """Metric type enumeration"""
    REVENUE = "revenue"
    USAGE = "usage"
    USER_GROWTH = "user_growth"
    CONVERSION = "conversion"
    CHURN = "churn"
    ENGAGEMENT = "engagement"
    COST = "cost"
    PERFORMANCE = "performance"


class MetricPeriod(enum.Enum):
    """Metric period enumeration"""
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"


class AnalyticsData(db.Model):
    """
    Analytics data model for storing business metrics.
    
    This model provides a flexible framework for storing
    various business intelligence metrics and KPIs.
    """
    
    __tablename__ = 'analytics_data'
    
    # Primary key
    id = Column(Integer, primary_key=True)
    
    # Metric identification
    metric_name = Column(String(255), nullable=False, index=True)
    metric_type = Column(Enum(MetricType), nullable=False, index=True)
    metric_period = Column(Enum(MetricPeriod), nullable=False, index=True)
    
    # Metric value
    value = Column(Numeric(15, 4), nullable=False)
    value_previous = Column(Numeric(15, 4), nullable=True)  # Previous period for comparison
    
    # Dimensions for filtering and grouping
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True, index=True)
    plan_id = Column(String(100), nullable=True, index=True)
    organization_id = Column(Integer, ForeignKey('organizations.id'), nullable=True, index=True)
    
    # Geographic dimensions
    country = Column(String(2), nullable=True)
    region = Column(String(100), nullable=True)
    
    # Time dimensions
    date = Column(DateTime, nullable=False, index=True)
    period_start = Column(DateTime, nullable=False, index=True)
    period_end = Column(DateTime, nullable=False, index=True)
    
    # Additional context
    description = Column(Text, nullable=True)
    metadata = Column(Text, nullable=True)  # JSON stored as text
    tags = Column(Text, nullable=True)  # Comma-separated tags
    
    # Data quality
    confidence_score = Column(Numeric(3, 2), nullable=True)  # 0.00 to 1.00
    is_estimated = Column(Boolean, default=False, nullable=False)
    data_source = Column(String(100), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship('User')
    organization = relationship('Organization')
    
    def __repr__(self):
        return f'<AnalyticsData {self.metric_name} {self.value} {self.date}>'
    
    # Metric calculation methods
    
    def get_change_from_previous(self) -> Dict[str, Any]:
        """Calculate change from previous period"""
        if not self.value_previous or self.value_previous == 0:
            return {
                'absolute_change': float(self.value),
                'percent_change': 0.0,
                'trend': 'new'
            }
        
        absolute_change = self.value - self.value_previous
        percent_change = (absolute_change / self.value_previous) * 100
        
        if absolute_change > 0:
            trend = 'up'
        elif absolute_change < 0:
            trend = 'down'
        else:
            trend = 'flat'
        
        return {
            'absolute_change': float(absolute_change),
            'percent_change': float(percent_change),
            'trend': trend
        }
    
    def get_quality_score(self) -> float:
        """Get data quality score"""
        if self.confidence_score:
            return float(self.confidence_score)
        
        # Calculate quality score based on various factors
        score = 1.0
        
        # Reduce score for estimated data
        if self.is_estimated:
            score *= 0.8
        
        # Reduce score for older data
        age_days = (datetime.utcnow() - self.created_at).days
        if age_days > 30:
            score *= 0.9
        elif age_days > 90:
            score *= 0.8
        
        return score
    
    # Metadata management
    
    def get_metadata(self) -> Dict[str, Any]:
        """Get metadata as dictionary"""
        if not self.metadata:
            return {}
        try:
            return json.loads(self.metadata)
        except (json.JSONDecodeError, TypeError):
            return {}
    
    def set_metadata(self, metadata: Dict[str, Any]) -> None:
        """Set metadata from dictionary"""
        self.metadata = json.dumps(metadata)
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def get_tags_list(self) -> List[str]:
        """Get tags as list"""
        if not self.tags:
            return []
        return [tag.strip() for tag in self.tags.split(',') if tag.strip()]
    
    def set_tags_list(self, tags: List[str]) -> None:
        """Set tags from list"""
        self.tags = ','.join(tags)
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def add_tag(self, tag: str) -> None:
        """Add a single tag"""
        tags = self.get_tags_list()
        if tag not in tags:
            tags.append(tag)
            self.set_tags_list(tags)
    
    # Reporting methods
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert analytics data to dictionary"""
        return {
            'id': self.id,
            'metric_name': self.metric_name,
            'metric_type': self.metric_type.value,
            'metric_period': self.metric_period.value,
            'value': float(self.value),
            'value_previous': float(self.value_previous) if self.value_previous else None,
            'change': self.get_change_from_previous(),
            'user_id': self.user_id,
            'plan_id': self.plan_id,
            'organization_id': self.organization_id,
            'country': self.country,
            'region': self.region,
            'date': self.date.isoformat(),
            'period_start': self.period_start.isoformat(),
            'period_end': self.period_end.isoformat(),
            'description': self.description,
            'metadata': self.get_metadata(),
            'tags': self.get_tags_list(),
            'confidence_score': float(self.confidence_score) if self.confidence_score else None,
            'quality_score': self.get_quality_score(),
            'is_estimated': self.is_estimated,
            'data_source': self.data_source,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    # Class methods for analytics
    
    @classmethod
    def record_metric(cls, metric_name: str, metric_type: MetricType, value: Decimal,
                     period: MetricPeriod, date: datetime = None, **kwargs) -> 'AnalyticsData':
        """Record a new metric value"""
        if not date:
            date = datetime.utcnow()
        
        # Calculate period boundaries
        period_start, period_end = cls._calculate_period_boundaries(date, period)
        
        # Check if metric already exists for this period
        existing = cls.query.filter_by(
            metric_name=metric_name,
            metric_type=metric_type,
            metric_period=period,
            period_start=period_start,
            period_end=period_end,
            user_id=kwargs.get('user_id'),
            plan_id=kwargs.get('plan_id'),
            organization_id=kwargs.get('organization_id')
        ).first()
        
        if existing:
            # Update existing metric
            existing.value_previous = existing.value
            existing.value = value
            existing.updated_at = datetime.utcnow()
            
            # Update other fields if provided
            for key, val in kwargs.items():
                if hasattr(existing, key):
                    setattr(existing, key, val)
            
            db.session.commit()
            return existing
        else:
            # Create new metric
            metric = cls(
                metric_name=metric_name,
                metric_type=metric_type,
                metric_period=period,
                value=value,
                date=date,
                period_start=period_start,
                period_end=period_end,
                **kwargs
            )
            
            db.session.add(metric)
            db.session.commit()
            return metric
    
    @classmethod
    def _calculate_period_boundaries(cls, date: datetime, period: MetricPeriod) -> tuple:
        """Calculate period start and end dates"""
        if period == MetricPeriod.HOURLY:
            start = date.replace(minute=0, second=0, microsecond=0)
            end = start + timedelta(hours=1) - timedelta(microseconds=1)
        elif period == MetricPeriod.DAILY:
            start = date.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(days=1) - timedelta(microseconds=1)
        elif period == MetricPeriod.WEEKLY:
            days_since_monday = date.weekday()
            start = (date - timedelta(days=days_since_monday)).replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(days=7) - timedelta(microseconds=1)
        elif period == MetricPeriod.MONTHLY:
            start = date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            if start.month == 12:
                end = start.replace(year=start.year + 1, month=1, day=1) - timedelta(microseconds=1)
            else:
                end = start.replace(month=start.month + 1, day=1) - timedelta(microseconds=1)
        elif period == MetricPeriod.QUARTERLY:
            quarter_start_month = ((date.month - 1) // 3) * 3 + 1
            start = date.replace(month=quarter_start_month, day=1, hour=0, minute=0, second=0, microsecond=0)
            if quarter_start_month == 10:  # Q4
                end = start.replace(year=start.year + 1, month=1, day=1) - timedelta(microseconds=1)
            else:
                end = start.replace(month=quarter_start_month + 3, day=1) - timedelta(microseconds=1)
        elif period == MetricPeriod.YEARLY:
            start = date.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
            end = start.replace(year=start.year + 1, month=1, day=1) - timedelta(microseconds=1)
        else:
            # Default to daily
            start = date.replace(hour=0, minute=0, second=0, microsecond=0)
            end = start + timedelta(days=1) - timedelta(microseconds=1)
        
        return start, end
    
    @classmethod
    def get_metric_history(cls, metric_name: str, metric_type: MetricType,
                          period: MetricPeriod, limit: int = 30, **filters) -> List['AnalyticsData']:
        """Get historical metric data"""
        query = cls.query.filter_by(
            metric_name=metric_name,
            metric_type=metric_type,
            metric_period=period
        )
        
        # Apply filters
        for key, value in filters.items():
            if hasattr(cls, key) and value is not None:
                query = query.filter(getattr(cls, key) == value)
        
        return query.order_by(cls.date.desc()).limit(limit).all()
    
    @classmethod
    def get_latest_metrics(cls, metric_type: MetricType = None, **filters) -> List['AnalyticsData']:
        """Get latest metrics of a specific type"""
        # Subquery to get the latest date for each metric
        subquery = db.session.query(
            cls.metric_name,
            func.max(cls.date).label('latest_date')
        )
        
        if metric_type:
            subquery = subquery.filter(cls.metric_type == metric_type)
        
        # Apply filters to subquery
        for key, value in filters.items():
            if hasattr(cls, key) and value is not None:
                subquery = subquery.filter(getattr(cls, key) == value)
        
        subquery = subquery.group_by(cls.metric_name).subquery()
        
        # Main query to get the actual records
        query = cls.query.join(
            subquery,
            and_(
                cls.metric_name == subquery.c.metric_name,
                cls.date == subquery.c.latest_date
            )
        )
        
        return query.all()


class RevenueMetrics(db.Model):
    """
    Revenue metrics model for detailed financial tracking.
    
    This model provides specialized revenue and financial
    metrics with enhanced calculation capabilities.
    """
    
    __tablename__ = 'revenue_metrics'
    
    # Primary key
    id = Column(Integer, primary_key=True)
    
    # Time period
    date = Column(DateTime, nullable=False, index=True)
    period_type = Column(Enum(MetricPeriod), nullable=False, index=True)
    period_start = Column(DateTime, nullable=False)
    period_end = Column(DateTime, nullable=False)
    
    # Revenue metrics
    mrr = Column(Numeric(12, 2), nullable=False, default=0.00)  # Monthly Recurring Revenue
    arr = Column(Numeric(12, 2), nullable=False, default=0.00)  # Annual Recurring Revenue
    total_revenue = Column(Numeric(12, 2), nullable=False, default=0.00)
    new_revenue = Column(Numeric(12, 2), nullable=False, default=0.00)
    expansion_revenue = Column(Numeric(12, 2), nullable=False, default=0.00)
    contraction_revenue = Column(Numeric(12, 2), nullable=False, default=0.00)
    churned_revenue = Column(Numeric(12, 2), nullable=False, default=0.00)
    
    # Subscription metrics
    total_subscribers = Column(Integer, nullable=False, default=0)
    new_subscribers = Column(Integer, nullable=False, default=0)
    churned_subscribers = Column(Integer, nullable=False, default=0)
    active_subscribers = Column(Integer, nullable=False, default=0)
    
    # Financial ratios
    arpu = Column(Numeric(10, 2), nullable=False, default=0.00)  # Average Revenue Per User
    ltv = Column(Numeric(12, 2), nullable=False, default=0.00)   # Lifetime Value
    cac = Column(Numeric(10, 2), nullable=False, default=0.00)   # Customer Acquisition Cost
    ltv_cac_ratio = Column(Numeric(6, 2), nullable=False, default=0.00)
    
    # Churn and retention
    revenue_churn_rate = Column(Numeric(5, 4), nullable=False, default=0.0000)  # As decimal
    customer_churn_rate = Column(Numeric(5, 4), nullable=False, default=0.0000)  # As decimal
    net_revenue_retention = Column(Numeric(5, 4), nullable=False, default=0.0000)
    gross_revenue_retention = Column(Numeric(5, 4), nullable=False, default=0.0000)
    
    # Growth metrics
    mrr_growth_rate = Column(Numeric(5, 4), nullable=False, default=0.0000)
    revenue_growth_rate = Column(Numeric(5, 4), nullable=False, default=0.0000)
    subscriber_growth_rate = Column(Numeric(5, 4), nullable=False, default=0.0000)
    
    # Cohort analysis
    cohort_month = Column(String(7), nullable=True)  # YYYY-MM format
    cohort_size = Column(Integer, nullable=True)
    cohort_revenue = Column(Numeric(12, 2), nullable=True)
    
    # Segmentation
    plan_id = Column(String(100), nullable=True, index=True)
    organization_id = Column(Integer, ForeignKey('organizations.id'), nullable=True, index=True)
    country = Column(String(2), nullable=True)
    
    # Metadata
    metadata = Column(Text, nullable=True)
    calculation_method = Column(String(100), nullable=True)
    data_source = Column(String(100), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    organization = relationship('Organization')
    
    def __repr__(self):
        return f'<RevenueMetrics {self.date} MRR=${self.mrr} ARR=${self.arr}>'
    
    # Calculation methods
    
    def calculate_ltv_cac_ratio(self) -> None:
        """Calculate LTV:CAC ratio"""
        if self.cac > 0:
            self.ltv_cac_ratio = self.ltv / self.cac
        else:
            self.ltv_cac_ratio = Decimal('0.00')
    
    def calculate_arr_from_mrr(self) -> None:
        """Calculate ARR from MRR"""
        self.arr = self.mrr * 12
    
    def calculate_growth_rates(self, previous_period: 'RevenueMetrics' = None) -> None:
        """Calculate growth rates compared to previous period"""
        if not previous_period:
            return
        
        # MRR growth rate
        if previous_period.mrr > 0:
            self.mrr_growth_rate = (self.mrr - previous_period.mrr) / previous_period.mrr
        
        # Revenue growth rate
        if previous_period.total_revenue > 0:
            self.revenue_growth_rate = (self.total_revenue - previous_period.total_revenue) / previous_period.total_revenue
        
        # Subscriber growth rate
        if previous_period.active_subscribers > 0:
            self.subscriber_growth_rate = (self.active_subscribers - previous_period.active_subscribers) / previous_period.active_subscribers
    
    def calculate_churn_rates(self, previous_period: 'RevenueMetrics' = None) -> None:
        """Calculate churn rates"""
        if not previous_period:
            return
        
        # Revenue churn rate
        if previous_period.mrr > 0:
            self.revenue_churn_rate = self.churned_revenue / previous_period.mrr
        
        # Customer churn rate
        if previous_period.active_subscribers > 0:
            self.customer_churn_rate = self.churned_subscribers / previous_period.active_subscribers
    
    def calculate_retention_rates(self, previous_period: 'RevenueMetrics' = None) -> None:
        """Calculate retention rates"""
        if not previous_period or previous_period.mrr == 0:
            return
        
        # Gross Revenue Retention (excludes expansion)
        retained_revenue = previous_period.mrr - self.churned_revenue - self.contraction_revenue
        self.gross_revenue_retention = retained_revenue / previous_period.mrr
        
        # Net Revenue Retention (includes expansion)
        net_retained_revenue = retained_revenue + self.expansion_revenue
        self.net_revenue_retention = net_retained_revenue / previous_period.mrr
    
    def calculate_arpu(self) -> None:
        """Calculate Average Revenue Per User"""
        if self.active_subscribers > 0:
            self.arpu = self.total_revenue / self.active_subscribers
        else:
            self.arpu = Decimal('0.00')
    
    # Health score calculations
    
    def get_health_score(self) -> Dict[str, Any]:
        """Calculate overall business health score"""
        score = 100
        factors = []
        
        # MRR Growth (25 points)
        mrr_growth_score = min(25, max(0, float(self.mrr_growth_rate) * 500))
        score_component = mrr_growth_score
        factors.append({
            'factor': 'MRR Growth',
            'score': mrr_growth_score,
            'weight': 25,
            'value': f"{float(self.mrr_growth_rate) * 100:.1f}%"
        })
        
        # Churn Rate (25 points) - lower is better
        churn_score = max(0, 25 - (float(self.customer_churn_rate) * 2500))
        score += churn_score - 25  # Subtract baseline
        factors.append({
            'factor': 'Customer Churn',
            'score': churn_score,
            'weight': 25,
            'value': f"{float(self.customer_churn_rate) * 100:.1f}%"
        })
        
        # LTV:CAC Ratio (25 points)
        ltv_cac_score = min(25, max(0, (float(self.ltv_cac_ratio) - 1) * 8.33))
        score += ltv_cac_score - 25  # Subtract baseline
        factors.append({
            'factor': 'LTV:CAC Ratio',
            'score': ltv_cac_score,
            'weight': 25,
            'value': f"{float(self.ltv_cac_ratio):.1f}"
        })
        
        # Net Revenue Retention (25 points)
        nrr_score = min(25, max(0, (float(self.net_revenue_retention) - 0.8) * 125))
        score += nrr_score - 25  # Subtract baseline
        factors.append({
            'factor': 'Net Revenue Retention',
            'score': nrr_score,
            'weight': 25,
            'value': f"{float(self.net_revenue_retention) * 100:.1f}%"
        })
        
        return {
            'overall_score': max(0, min(100, score)),
            'factors': factors,
            'grade': 'A' if score >= 90 else 'B' if score >= 80 else 'C' if score >= 70 else 'D' if score >= 60 else 'F'
        }
    
    # Reporting methods
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert revenue metrics to dictionary"""
        return {
            'id': self.id,
            'date': self.date.isoformat(),
            'period_type': self.period_type.value,
            'period_start': self.period_start.isoformat(),
            'period_end': self.period_end.isoformat(),
            
            # Revenue metrics
            'mrr': float(self.mrr),
            'arr': float(self.arr),
            'total_revenue': float(self.total_revenue),
            'new_revenue': float(self.new_revenue),
            'expansion_revenue': float(self.expansion_revenue),
            'contraction_revenue': float(self.contraction_revenue),
            'churned_revenue': float(self.churned_revenue),
            
            # Subscription metrics
            'total_subscribers': self.total_subscribers,
            'new_subscribers': self.new_subscribers,
            'churned_subscribers': self.churned_subscribers,
            'active_subscribers': self.active_subscribers,
            
            # Financial ratios
            'arpu': float(self.arpu),
            'ltv': float(self.ltv),
            'cac': float(self.cac),
            'ltv_cac_ratio': float(self.ltv_cac_ratio),
            
            # Churn and retention
            'revenue_churn_rate': float(self.revenue_churn_rate),
            'customer_churn_rate': float(self.customer_churn_rate),
            'net_revenue_retention': float(self.net_revenue_retention),
            'gross_revenue_retention': float(self.gross_revenue_retention),
            
            # Growth metrics
            'mrr_growth_rate': float(self.mrr_growth_rate),
            'revenue_growth_rate': float(self.revenue_growth_rate),
            'subscriber_growth_rate': float(self.subscriber_growth_rate),
            
            # Cohort analysis
            'cohort_month': self.cohort_month,
            'cohort_size': self.cohort_size,
            'cohort_revenue': float(self.cohort_revenue) if self.cohort_revenue else None,
            
            # Segmentation
            'plan_id': self.plan_id,
            'organization_id': self.organization_id,
            'country': self.country,
            
            # Health score
            'health_score': self.get_health_score(),
            
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    # Class methods
    
    @classmethod
    def create_revenue_snapshot(cls, date: datetime = None, period_type: MetricPeriod = MetricPeriod.MONTHLY,
                               **kwargs) -> 'RevenueMetrics':
        """Create a revenue metrics snapshot"""
        if not date:
            date = datetime.utcnow()
        
        # Calculate period boundaries
        period_start, period_end = AnalyticsData._calculate_period_boundaries(date, period_type)
        
        metrics = cls(
            date=date,
            period_type=period_type,
            period_start=period_start,
            period_end=period_end,
            **kwargs
        )
        
        # Calculate derived metrics
        metrics.calculate_arr_from_mrr()
        metrics.calculate_arpu()
        metrics.calculate_ltv_cac_ratio()
        
        db.session.add(metrics)
        db.session.commit()
        
        return metrics
    
    @classmethod
    def get_latest_metrics(cls, period_type: MetricPeriod = MetricPeriod.MONTHLY, **filters) -> Optional['RevenueMetrics']:
        """Get the latest revenue metrics"""
        query = cls.query.filter_by(period_type=period_type)
        
        # Apply filters
        for key, value in filters.items():
            if hasattr(cls, key) and value is not None:
                query = query.filter(getattr(cls, key) == value)
        
        return query.order_by(cls.date.desc()).first()
    
    @classmethod
    def get_metrics_history(cls, period_type: MetricPeriod = MetricPeriod.MONTHLY,
                           limit: int = 12, **filters) -> List['RevenueMetrics']:
        """Get historical revenue metrics"""
        query = cls.query.filter_by(period_type=period_type)
        
        # Apply filters
        for key, value in filters.items():
            if hasattr(cls, key) and value is not None:
                query = query.filter(getattr(cls, key) == value)
        
        return query.order_by(cls.date.desc()).limit(limit).all()
