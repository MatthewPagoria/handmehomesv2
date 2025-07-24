"""
Analytics Service
=================

Comprehensive analytics service for business intelligence, revenue tracking,
and subscription metrics.
"""

from typing import Dict, List, Optional, Any, Union
from decimal import Decimal
from datetime import datetime, timedelta
import logging
from sqlalchemy import func, and_, or_, text
from ..models import db
from ..models.user import User
from ..models.subscription import Subscription, SubscriptionStatus
from ..models.billing import Invoice, InvoiceStatus
from ..models.usage import UsageRecord
from ..models.analytics import AnalyticsData, RevenueMetrics, MetricType, MetricPeriod
from ..models.organization import Organization

# Configure logging
logger = logging.getLogger(__name__)


class AnalyticsService:
    """
    Comprehensive analytics service for HandMeHomes subscription system.
    
    This service provides:
    - Revenue and financial analytics
    - Subscription metrics and KPIs
    - User behavior analytics
    - Churn and retention analysis
    - Business intelligence reporting
    """
    
    def __init__(self):
        """Initialize analytics service"""
        logger.info("📈 Analytics Service initialized")
    
    # ============================================================================
    # Revenue Analytics
    # ============================================================================
    
    def calculate_mrr(self, date: datetime = None) -> Dict[str, Any]:
        """
        Calculate Monthly Recurring Revenue (MRR).
        
        Args:
            date: Date to calculate MRR for (defaults to current date)
            
        Returns:
            Dict with MRR calculations
        """
        try:
            if not date:
                date = datetime.utcnow()
            
            logger.info(f"💰 Calculating MRR for {date.date()}")
            
            # Get all active subscriptions
            active_subscriptions = Subscription.query.filter(
                Subscription.status == SubscriptionStatus.ACTIVE,
                or_(
                    Subscription.current_period_start <= date,
                    Subscription.current_period_start.is_(None)
                ),
                or_(
                    Subscription.current_period_end >= date,
                    Subscription.current_period_end.is_(None)
                )
            ).all()
            
            # Calculate MRR by plan
            mrr_by_plan = {}
            total_mrr = Decimal('0.00')
            subscriber_count = 0
            
            for subscription in active_subscriptions:
                plan_id = subscription.plan_id
                monthly_amount = subscription.unit_amount
                
                # Convert to monthly if needed
                if subscription.interval == 'year':
                    monthly_amount = monthly_amount / 12
                elif subscription.interval == 'week':
                    monthly_amount = monthly_amount * 4.33  # Average weeks per month
                elif subscription.interval == 'day':
                    monthly_amount = monthly_amount * 30.44  # Average days per month
                
                if plan_id not in mrr_by_plan:
                    mrr_by_plan[plan_id] = {
                        'subscribers': 0,
                        'mrr': Decimal('0.00')
                    }
                
                mrr_by_plan[plan_id]['subscribers'] += 1
                mrr_by_plan[plan_id]['mrr'] += monthly_amount
                
                total_mrr += monthly_amount
                subscriber_count += 1
            
            # Calculate ARPU
            arpu = total_mrr / subscriber_count if subscriber_count > 0 else Decimal('0.00')
            
            # Get previous month for growth calculation
            prev_month = date.replace(day=1) - timedelta(days=1)
            prev_mrr_data = self.calculate_mrr(prev_month)
            prev_mrr = Decimal(str(prev_mrr_data.get('total_mrr', 0)))
            
            # Calculate growth
            mrr_growth = ((total_mrr - prev_mrr) / prev_mrr * 100) if prev_mrr > 0 else 0
            
            result = {
                'date': date.isoformat(),
                'total_mrr': float(total_mrr),
                'arr': float(total_mrr * 12),
                'subscriber_count': subscriber_count,
                'arpu': float(arpu),
                'mrr_growth_percent': float(mrr_growth),
                'previous_month_mrr': float(prev_mrr),
                'mrr_by_plan': {
                    plan: {
                        'subscribers': data['subscribers'],
                        'mrr': float(data['mrr']),
                        'percentage': float((data['mrr'] / total_mrr * 100)) if total_mrr > 0 else 0
                    }
                    for plan, data in mrr_by_plan.items()
                }
            }
            
            # Record metric
            AnalyticsData.record_metric(
                metric_name='monthly_recurring_revenue',
                metric_type=MetricType.REVENUE,
                value=total_mrr,
                period=MetricPeriod.MONTHLY,
                date=date
            )
            
            logger.info(f"💰 MRR calculated: ${total_mrr:.2f} ({subscriber_count} subscribers)")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error calculating MRR: {e}")
            return {'error': str(e)}
    
    def calculate_churn_rate(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """
        Calculate customer and revenue churn rates.
        
        Args:
            start_date: Period start date
            end_date: Period end date
            
        Returns:
            Dict with churn calculations
        """
        try:
            logger.info(f"📉 Calculating churn rate from {start_date.date()} to {end_date.date()}")
            
            # Get subscribers at start of period
            start_subscribers = Subscription.query.filter(
                Subscription.status == SubscriptionStatus.ACTIVE,
                Subscription.created_at < start_date
            ).count()
            
            # Get churned subscribers during period
            churned_subscriptions = Subscription.query.filter(
                Subscription.status == SubscriptionStatus.CANCELED,
                Subscription.canceled_at >= start_date,
                Subscription.canceled_at <= end_date
            ).all()
            
            churned_count = len(churned_subscriptions)
            churned_revenue = sum(sub.unit_amount for sub in churned_subscriptions)
            
            # Calculate rates
            customer_churn_rate = (churned_count / start_subscribers * 100) if start_subscribers > 0 else 0
            
            # Get total revenue at start of period for revenue churn calculation
            start_mrr = self.calculate_mrr(start_date)['total_mrr']
            revenue_churn_rate = (float(churned_revenue) / start_mrr * 100) if start_mrr > 0 else 0
            
            # Calculate retention rates
            customer_retention_rate = 100 - customer_churn_rate
            revenue_retention_rate = 100 - revenue_churn_rate
            
            result = {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'days': (end_date - start_date).days
                },
                'customer_churn': {
                    'start_subscribers': start_subscribers,
                    'churned_count': churned_count,
                    'churn_rate_percent': customer_churn_rate,
                    'retention_rate_percent': customer_retention_rate
                },
                'revenue_churn': {
                    'start_mrr': start_mrr,
                    'churned_revenue': float(churned_revenue),
                    'churn_rate_percent': revenue_churn_rate,
                    'retention_rate_percent': revenue_retention_rate
                },
                'churn_by_plan': self._calculate_churn_by_plan(churned_subscriptions)
            }
            
            # Record metrics
            AnalyticsData.record_metric(
                metric_name='customer_churn_rate',
                metric_type=MetricType.CHURN,
                value=Decimal(str(customer_churn_rate)),
                period=MetricPeriod.MONTHLY,
                date=end_date
            )
            
            AnalyticsData.record_metric(
                metric_name='revenue_churn_rate',
                metric_type=MetricType.CHURN,
                value=Decimal(str(revenue_churn_rate)),
                period=MetricPeriod.MONTHLY,
                date=end_date
            )
            
            logger.info(f"📉 Churn calculated: {customer_churn_rate:.1f}% customer, {revenue_churn_rate:.1f}% revenue")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error calculating churn rate: {e}")
            return {'error': str(e)}
    
    def _calculate_churn_by_plan(self, churned_subscriptions: List[Subscription]) -> Dict[str, Any]:
        """Calculate churn breakdown by subscription plan"""
        
        churn_by_plan = {}
        
        for subscription in churned_subscriptions:
            plan_id = subscription.plan_id
            if plan_id not in churn_by_plan:
                churn_by_plan[plan_id] = {
                    'count': 0,
                    'revenue': Decimal('0.00')
                }
            
            churn_by_plan[plan_id]['count'] += 1
            churn_by_plan[plan_id]['revenue'] += subscription.unit_amount
        
        # Convert to float for JSON serialization
        return {
            plan: {
                'count': data['count'],
                'revenue': float(data['revenue'])
            }
            for plan, data in churn_by_plan.items()
        }
    
    def calculate_ltv_cac_ratio(self) -> Dict[str, Any]:
        """
        Calculate Customer Lifetime Value to Customer Acquisition Cost ratio.
        
        Returns:
            Dict with LTV:CAC calculations
        """
        try:
            logger.info("💎 Calculating LTV:CAC ratio")
            
            # Get average customer lifetime (simplified calculation)
            # In production, use cohort analysis for more accuracy
            avg_customer_lifetime_months = 24  # Default estimate
            
            # Calculate average revenue per customer
            mrr_data = self.calculate_mrr()
            arpu = Decimal(str(mrr_data['arpu']))
            
            # Calculate LTV
            ltv = arpu * avg_customer_lifetime_months
            
            # Calculate CAC (simplified - total marketing spend / new customers)
            # In production, integrate with marketing attribution data
            monthly_marketing_spend = Decimal('10000.00')  # Assumed monthly spend
            
            # Get new customers this month
            start_of_month = datetime.utcnow().replace(day=1)
            new_customers = User.query.filter(
                User.created_at >= start_of_month,
                User.subscription_tier != 'free'
            ).count()
            
            cac = monthly_marketing_spend / new_customers if new_customers > 0 else Decimal('0.00')
            
            # Calculate ratio
            ltv_cac_ratio = ltv / cac if cac > 0 else Decimal('0.00')
            
            # Calculate payback period (months to recover CAC)
            payback_period = cac / arpu if arpu > 0 else Decimal('0.00')
            
            result = {
                'ltv': float(ltv),
                'cac': float(cac),
                'ltv_cac_ratio': float(ltv_cac_ratio),
                'payback_period_months': float(payback_period),
                'arpu': float(arpu),
                'avg_customer_lifetime_months': avg_customer_lifetime_months,
                'new_customers_this_month': new_customers,
                'monthly_marketing_spend': float(monthly_marketing_spend),
                'calculated_at': datetime.utcnow().isoformat()
            }
            
            # Record metric
            AnalyticsData.record_metric(
                metric_name='ltv_cac_ratio',
                metric_type=MetricType.CONVERSION,
                value=ltv_cac_ratio,
                period=MetricPeriod.MONTHLY
            )
            
            logger.info(f"💎 LTV:CAC ratio: {ltv_cac_ratio:.2f} (LTV: ${ltv:.2f}, CAC: ${cac:.2f})")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error calculating LTV:CAC ratio: {e}")
            return {'error': str(e)}
    
    # ============================================================================
    # User Analytics
    # ============================================================================
    
    def analyze_user_cohorts(self, cohort_period: str = 'monthly') -> Dict[str, Any]:
        """
        Perform cohort analysis on user retention.
        
        Args:
            cohort_period: 'monthly' or 'weekly'
            
        Returns:
            Dict with cohort analysis results
        """
        try:
            logger.info(f"👥 Analyzing user cohorts ({cohort_period})")
            
            # Get all users with their first purchase date
            users_with_subscriptions = db.session.query(
                User.id,
                User.created_at,
                func.min(Subscription.created_at).label('first_subscription')
            ).join(Subscription).group_by(User.id, User.created_at).all()
            
            # Group users by cohort
            cohorts = {}
            
            for user_data in users_with_subscriptions:
                user_id, created_at, first_subscription = user_data
                
                # Determine cohort key
                if cohort_period == 'monthly':
                    cohort_key = first_subscription.strftime('%Y-%m')
                else:  # weekly
                    # Get Monday of the week
                    monday = first_subscription - timedelta(days=first_subscription.weekday())
                    cohort_key = monday.strftime('%Y-%m-%d')
                
                if cohort_key not in cohorts:
                    cohorts[cohort_key] = {
                        'users': [],
                        'cohort_date': first_subscription
                    }
                
                cohorts[cohort_key]['users'].append({
                    'user_id': user_id,
                    'first_subscription': first_subscription
                })
            
            # Calculate retention for each cohort
            cohort_analysis = {}
            
            for cohort_key, cohort_data in cohorts.items():
                cohort_users = cohort_data['users']
                cohort_date = cohort_data['cohort_date']
                
                # Calculate retention for different periods
                retention_periods = [1, 3, 6, 12]  # months
                retention_data = {}
                
                for period in retention_periods:
                    check_date = cohort_date + timedelta(days=period * 30)
                    
                    # Count how many users are still active
                    if check_date <= datetime.utcnow():
                        active_users = 0
                        for user_info in cohort_users:
                            user_id = user_info['user_id']
                            
                            # Check if user had active subscription at check_date
                            active_subscription = Subscription.query.filter(
                                Subscription.user_id == user_id,
                                Subscription.status == SubscriptionStatus.ACTIVE,
                                Subscription.created_at <= check_date,
                                or_(
                                    Subscription.canceled_at.is_(None),
                                    Subscription.canceled_at > check_date
                                )
                            ).first()
                            
                            if active_subscription:
                                active_users += 1
                        
                        retention_rate = (active_users / len(cohort_users) * 100) if cohort_users else 0
                        retention_data[f'month_{period}'] = {
                            'active_users': active_users,
                            'retention_rate': retention_rate
                        }
                
                cohort_analysis[cohort_key] = {
                    'cohort_size': len(cohort_users),
                    'cohort_date': cohort_date.isoformat(),
                    'retention': retention_data
                }
            
            # Calculate average retention rates across cohorts
            avg_retention = {}
            for period in retention_periods:
                period_key = f'month_{period}'
                rates = [
                    cohort['retention'].get(period_key, {}).get('retention_rate', 0)
                    for cohort in cohort_analysis.values()
                    if period_key in cohort['retention']
                ]
                avg_retention[period_key] = sum(rates) / len(rates) if rates else 0
            
            result = {
                'cohort_period': cohort_period,
                'total_cohorts': len(cohorts),
                'cohort_analysis': cohort_analysis,
                'average_retention': avg_retention,
                'generated_at': datetime.utcnow().isoformat()
            }
            
            logger.info(f"👥 Cohort analysis complete: {len(cohorts)} cohorts analyzed")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error analyzing user cohorts: {e}")
            return {'error': str(e)}
    
    def analyze_user_behavior(self, user: User, days: int = 30) -> Dict[str, Any]:
        """
        Analyze individual user behavior and engagement.
        
        Args:
            user: User object
            days: Number of days to analyze
            
        Returns:
            Dict with user behavior analysis
        """
        try:
            logger.info(f"🔍 Analyzing behavior for user {user.id}")
            
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=days)
            
            # Get usage records
            usage_records = UsageRecord.query.filter(
                UsageRecord.user_id == user.id,
                UsageRecord.timestamp >= start_date,
                UsageRecord.timestamp <= end_date
            ).all()
            
            # Calculate engagement metrics
            total_sessions = len(set(record.session_id for record in usage_records if record.session_id))
            total_usage = len(usage_records)
            unique_days = len(set(record.timestamp.date() for record in usage_records))
            
            # Calculate patterns
            usage_by_hour = {}
            usage_by_day = {}
            usage_by_type = {}
            
            for record in usage_records:
                # Hour of day analysis
                hour = record.timestamp.hour
                usage_by_hour[hour] = usage_by_hour.get(hour, 0) + 1
                
                # Day of week analysis
                day = record.timestamp.strftime('%A')
                usage_by_day[day] = usage_by_day.get(day, 0) + 1
                
                # Usage type analysis
                usage_type = record.usage_type.value if hasattr(record, 'usage_type') else record.search_type
                usage_by_type[usage_type] = usage_by_type.get(usage_type, 0) + 1
            
            # Calculate engagement score (0-100)
            engagement_score = min(100, (
                (unique_days / days * 30) +  # Daily activity weight: 30%
                (min(total_usage, 50) / 50 * 40) +  # Usage frequency weight: 40%
                (min(total_sessions, 20) / 20 * 30)  # Session variety weight: 30%
            ))
            
            # Predict churn risk (simplified model)
            churn_risk_factors = []
            churn_score = 0
            
            if unique_days == 0:
                churn_risk_factors.append("No activity in period")
                churn_score += 40
            elif unique_days < days * 0.1:
                churn_risk_factors.append("Very low activity")
                churn_score += 25
            
            if user.searches_used_this_month == 0:
                churn_risk_factors.append("No searches this month")
                churn_score += 20
            
            if not user.last_login or (datetime.utcnow() - user.last_login).days > 7:
                churn_risk_factors.append("No recent login")
                churn_score += 15
            
            # Determine risk level
            if churn_score >= 50:
                churn_risk = 'high'
            elif churn_score >= 25:
                churn_risk = 'medium'
            else:
                churn_risk = 'low'
            
            result = {
                'user_id': user.id,
                'analysis_period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'days': days
                },
                'engagement_metrics': {
                    'total_usage': total_usage,
                    'total_sessions': total_sessions,
                    'unique_active_days': unique_days,
                    'engagement_score': engagement_score,
                    'usage_frequency': total_usage / days if days > 0 else 0
                },
                'usage_patterns': {
                    'by_hour': usage_by_hour,
                    'by_day_of_week': usage_by_day,
                    'by_type': usage_by_type,
                    'peak_hour': max(usage_by_hour.keys(), key=lambda k: usage_by_hour[k]) if usage_by_hour else None,
                    'most_active_day': max(usage_by_day.keys(), key=lambda k: usage_by_day[k]) if usage_by_day else None
                },
                'churn_analysis': {
                    'risk_level': churn_risk,
                    'risk_score': churn_score,
                    'risk_factors': churn_risk_factors
                },
                'subscription_info': {
                    'tier': user.subscription_tier,
                    'searches_used': user.searches_used_this_month,
                    'searches_quota': user.searches_quota,
                    'quota_utilization': (user.searches_used_this_month / user.searches_quota * 100) if user.searches_quota > 0 else 0
                }
            }
            
            logger.info(f"🔍 User behavior analysis complete for user {user.id}: {engagement_score:.1f} engagement score")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error analyzing user behavior for user {user.id}: {e}")
            return {'error': str(e)}
    
    # ============================================================================
    # Business Intelligence Dashboard
    # ============================================================================
    
    def generate_executive_dashboard(self) -> Dict[str, Any]:
        """
        Generate comprehensive executive dashboard with key metrics.
        
        Returns:
            Dict with executive dashboard data
        """
        try:
            logger.info("📊 Generating executive dashboard")
            
            # Current date
            now = datetime.utcnow()
            start_of_month = now.replace(day=1)
            start_of_last_month = (start_of_month - timedelta(days=1)).replace(day=1)
            
            # Revenue metrics
            current_mrr = self.calculate_mrr(now)
            last_month_mrr = self.calculate_mrr(start_of_last_month)
            
            # User metrics
            total_users = User.query.count()
            active_subscribers = User.query.filter(
                User.subscription_tier.in_(['starter', 'pro', 'enterprise'])
            ).count()
            
            new_users_this_month = User.query.filter(
                User.created_at >= start_of_month
            ).count()
            
            # Usage metrics
            total_usage_this_month = UsageRecord.query.filter(
                UsageRecord.timestamp >= start_of_month
            ).count()
            
            # Calculate conversion rate
            free_users = User.query.filter_by(subscription_tier='free').count()
            conversion_rate = (active_subscribers / total_users * 100) if total_users > 0 else 0
            
            # Get churn data
            churn_data = self.calculate_churn_rate(start_of_last_month, start_of_month)
            
            # Revenue growth
            mrr_growth = current_mrr.get('mrr_growth_percent', 0)
            
            # Top metrics summary
            dashboard = {
                'generated_at': now.isoformat(),
                'period': {
                    'current_month': now.strftime('%B %Y'),
                    'last_month': start_of_last_month.strftime('%B %Y')
                },
                'key_metrics': {
                    'mrr': {
                        'current': current_mrr.get('total_mrr', 0),
                        'previous': last_month_mrr.get('total_mrr', 0),
                        'growth_percent': mrr_growth,
                        'arr': current_mrr.get('arr', 0)
                    },
                    'subscribers': {
                        'total': active_subscribers,
                        'new_this_month': new_users_this_month,
                        'churn_rate': churn_data.get('customer_churn', {}).get('churn_rate_percent', 0),
                        'conversion_rate': conversion_rate
                    },
                    'usage': {
                        'total_this_month': total_usage_this_month,
                        'arpu': current_mrr.get('arpu', 0),
                        'ltv_cac': self.calculate_ltv_cac_ratio()
                    }
                },
                'subscription_breakdown': current_mrr.get('mrr_by_plan', {}),
                'user_breakdown': {
                    'total_users': total_users,
                    'free_users': free_users,
                    'paid_users': active_subscribers,
                    'conversion_rate': conversion_rate
                },
                'trends': {
                    'mrr_trend': self._get_mrr_trend(6),  # 6 months
                    'user_growth_trend': self._get_user_growth_trend(6),
                    'churn_trend': self._get_churn_trend(6)
                },
                'health_score': self._calculate_business_health_score(current_mrr, churn_data, conversion_rate)
            }
            
            logger.info(f"📊 Executive dashboard generated: ${current_mrr.get('total_mrr', 0):.2f} MRR, {active_subscribers} subscribers")
            return dashboard
            
        except Exception as e:
            logger.error(f"❌ Error generating executive dashboard: {e}")
            return {'error': str(e)}
    
    def _get_mrr_trend(self, months: int) -> List[Dict[str, Any]]:
        """Get MRR trend for the past N months"""
        
        trend = []
        now = datetime.utcnow()
        
        for i in range(months):
            date = now - timedelta(days=i * 30)
            mrr_data = self.calculate_mrr(date)
            
            trend.append({
                'month': date.strftime('%Y-%m'),
                'mrr': mrr_data.get('total_mrr', 0),
                'subscribers': mrr_data.get('subscriber_count', 0)
            })
        
        return list(reversed(trend))
    
    def _get_user_growth_trend(self, months: int) -> List[Dict[str, Any]]:
        """Get user growth trend for the past N months"""
        
        trend = []
        now = datetime.utcnow()
        
        for i in range(months):
            start_date = (now - timedelta(days=(i + 1) * 30)).replace(day=1)
            end_date = (now - timedelta(days=i * 30)).replace(day=1)
            
            new_users = User.query.filter(
                User.created_at >= start_date,
                User.created_at < end_date
            ).count()
            
            total_users = User.query.filter(
                User.created_at < end_date
            ).count()
            
            trend.append({
                'month': start_date.strftime('%Y-%m'),
                'new_users': new_users,
                'total_users': total_users
            })
        
        return list(reversed(trend))
    
    def _get_churn_trend(self, months: int) -> List[Dict[str, Any]]:
        """Get churn trend for the past N months"""
        
        trend = []
        now = datetime.utcnow()
        
        for i in range(months):
            start_date = (now - timedelta(days=(i + 1) * 30)).replace(day=1)
            end_date = (now - timedelta(days=i * 30)).replace(day=1)
            
            churn_data = self.calculate_churn_rate(start_date, end_date)
            
            trend.append({
                'month': start_date.strftime('%Y-%m'),
                'customer_churn_rate': churn_data.get('customer_churn', {}).get('churn_rate_percent', 0),
                'revenue_churn_rate': churn_data.get('revenue_churn', {}).get('churn_rate_percent', 0)
            })
        
        return list(reversed(trend))
    
    def _calculate_business_health_score(self, mrr_data: Dict, churn_data: Dict, conversion_rate: float) -> Dict[str, Any]:
        """Calculate overall business health score"""
        
        score = 100
        factors = []
        
        # MRR Growth (30 points)
        mrr_growth = mrr_data.get('mrr_growth_percent', 0)
        if mrr_growth > 20:
            mrr_score = 30
        elif mrr_growth > 10:
            mrr_score = 25
        elif mrr_growth > 5:
            mrr_score = 20
        elif mrr_growth > 0:
            mrr_score = 15
        else:
            mrr_score = 0
        
        factors.append({
            'factor': 'MRR Growth',
            'score': mrr_score,
            'value': f"{mrr_growth:.1f}%",
            'weight': 30
        })
        
        # Churn Rate (25 points)
        churn_rate = churn_data.get('customer_churn', {}).get('churn_rate_percent', 0)
        if churn_rate < 2:
            churn_score = 25
        elif churn_rate < 5:
            churn_score = 20
        elif churn_rate < 10:
            churn_score = 15
        elif churn_rate < 15:
            churn_score = 10
        else:
            churn_score = 0
        
        factors.append({
            'factor': 'Customer Churn',
            'score': churn_score,
            'value': f"{churn_rate:.1f}%",
            'weight': 25
        })
        
        # Conversion Rate (25 points)
        if conversion_rate > 10:
            conversion_score = 25
        elif conversion_rate > 7:
            conversion_score = 20
        elif conversion_rate > 5:
            conversion_score = 15
        elif conversion_rate > 3:
            conversion_score = 10
        else:
            conversion_score = 0
        
        factors.append({
            'factor': 'Conversion Rate',
            'score': conversion_score,
            'value': f"{conversion_rate:.1f}%",
            'weight': 25
        })
        
        # ARPU (20 points)
        arpu = mrr_data.get('arpu', 0)
        if arpu > 40:
            arpu_score = 20
        elif arpu > 30:
            arpu_score = 16
        elif arpu > 20:
            arpu_score = 12
        elif arpu > 10:
            arpu_score = 8
        else:
            arpu_score = 0
        
        factors.append({
            'factor': 'ARPU',
            'score': arpu_score,
            'value': f"${arpu:.2f}",
            'weight': 20
        })
        
        # Calculate total score
        total_score = mrr_score + churn_score + conversion_score + arpu_score
        
        # Determine grade
        if total_score >= 90:
            grade = 'A'
        elif total_score >= 80:
            grade = 'B'
        elif total_score >= 70:
            grade = 'C'
        elif total_score >= 60:
            grade = 'D'
        else:
            grade = 'F'
        
        return {
            'overall_score': total_score,
            'grade': grade,
            'factors': factors
        }


# Initialize the analytics service instance
analytics_service = AnalyticsService()
