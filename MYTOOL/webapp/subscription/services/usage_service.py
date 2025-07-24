"""
Usage Service
=============

Comprehensive usage tracking service for monitoring user activity,
quota management, and usage-based billing.
"""

from typing import Dict, List, Optional, Any, Union
from decimal import Decimal
from datetime import datetime, timedelta
import logging
from sqlalchemy import func, and_, or_
from ..models import db
from ..models.user import User
from ..models.usage import UsageRecord, UsageQuota, UsageType, BillingPeriodType
from ..models.subscription import Subscription
from .. import API_COSTS

# Configure logging
logger = logging.getLogger(__name__)


class UsageService:
    """
    Comprehensive usage service for HandMeHomes subscription system.
    
    This service provides:
    - Usage tracking and recording
    - Quota management and enforcement
    - Usage analytics and reporting
    - Automated quota resets
    - Usage-based billing calculations
    """
    
    def __init__(self):
        """Initialize usage service"""
        self.api_costs = API_COSTS
        logger.info("📊 Usage Service initialized")
    
    # ============================================================================
    # Usage Recording and Tracking
    # ============================================================================
    
    def record_usage(self, user: User, usage_type: str, quantity: int = 1, 
                    cost: Decimal = None, metadata: Dict[str, Any] = None) -> UsageRecord:
        """
        Record a usage event for a user.
        
        Args:
            user: User object
            usage_type: Type of usage ('address_search', 'zip_search', etc.)
            quantity: Number of units used
            cost: Cost of the usage (calculated if not provided)
            metadata: Additional metadata for the usage record
            
        Returns:
            UsageRecord object
        """
        try:
            # Convert string usage type to enum if needed
            if isinstance(usage_type, str):
                if usage_type == 'address':
                    usage_type_enum = UsageType.ADDRESS_SEARCH
                elif usage_type == 'zip':
                    usage_type_enum = UsageType.ZIP_SEARCH
                else:
                    usage_type_enum = UsageType.PROPERTY_ANALYSIS
            else:
                usage_type_enum = usage_type
            
            # Calculate cost if not provided
            if cost is None:
                cost = self._calculate_usage_cost(usage_type, quantity)
            
            # Create usage record
            usage_record = UsageRecord(
                user_id=user.id,
                usage_type=usage_type_enum,
                search_type=usage_type if isinstance(usage_type, str) else usage_type.value,
                quantity=quantity,
                unit_cost=cost / quantity if quantity > 0 else cost,
                total_cost=cost,
                cost=cost,  # Legacy compatibility
                timestamp=datetime.utcnow()
            )
            
            # Add metadata if provided
            if metadata:
                usage_record.set_metadata(metadata)
            
            db.session.add(usage_record)
            
            # Update user usage counters
            self._update_user_usage_counters(user, usage_type, quantity)
            
            # Check and update quotas
            self._check_and_update_quotas(user, usage_type_enum, quantity)
            
            db.session.commit()
            
            logger.info(f"📝 Recorded usage: {usage_type} x{quantity} for user {user.id} (cost: ${cost:.2f})")
            return usage_record
            
        except Exception as e:
            logger.error(f"❌ Error recording usage for user {user.id}: {e}")
            db.session.rollback()
            raise
    
    def _calculate_usage_cost(self, usage_type: str, quantity: int) -> Decimal:
        """Calculate the cost for a usage event"""
        
        # Map usage types to API costs
        cost_mapping = {
            'address': 'address_search',
            'zip': 'zip_search',
            'address_search': 'address_search',
            'zip_search': 'zip_search',
            UsageType.ADDRESS_SEARCH: 'address_search',
            UsageType.ZIP_SEARCH: 'zip_search'
        }
        
        cost_key = cost_mapping.get(usage_type, 'address_search')
        unit_cost = Decimal(str(self.api_costs.get(cost_key, 0.20)))
        
        return unit_cost * quantity
    
    def _update_user_usage_counters(self, user: User, usage_type: str, quantity: int) -> None:
        """Update user's usage counters"""
        
        # Update monthly search count
        user.searches_used_this_month += quantity
        user.total_searches_all_time += quantity
        user.updated_at = datetime.utcnow()
    
    def _check_and_update_quotas(self, user: User, usage_type: UsageType, quantity: int) -> None:
        """Check and update user quotas"""
        
        # Get or create quota for this usage type
        quota = UsageQuota.get_user_quota(user.id, usage_type)
        
        if not quota:
            # Create default quota based on user's subscription
            subscription = Subscription.get_user_subscription(user.id)
            default_limit = subscription.searches_quota if subscription else 3
            
            quota = UsageQuota.create_quota(
                user_id=user.id,
                usage_type=usage_type,
                quota_limit=default_limit,
                quota_period=BillingPeriodType.MONTHLY
            )
        
        # Reset quota if needed
        if quota.needs_reset():
            quota.reset_quota()
        
        # Consume quota
        quota.consume_quota(quantity)
    
    # ============================================================================
    # Quota Management
    # ============================================================================
    
    def check_user_quota(self, user: User, usage_type: str, quantity: int = 1) -> Dict[str, Any]:
        """
        Check if user can perform a usage action within their quota.
        
        Args:
            user: User object
            usage_type: Type of usage to check
            quantity: Quantity to check
            
        Returns:
            Dict with quota check results
        """
        try:
            # Convert to enum if needed
            if isinstance(usage_type, str):
                if usage_type == 'address':
                    usage_type_enum = UsageType.ADDRESS_SEARCH
                elif usage_type == 'zip':
                    usage_type_enum = UsageType.ZIP_SEARCH
                else:
                    usage_type_enum = UsageType.PROPERTY_ANALYSIS
            else:
                usage_type_enum = usage_type
            
            # Admin users have unlimited access
            if user.is_admin:
                return {
                    'allowed': True,
                    'quota_available': -1,  # Unlimited
                    'quota_used': user.searches_used_this_month,
                    'quota_limit': -1,
                    'usage_percentage': 0,
                    'user_tier': user.subscription_tier,
                    'message': 'Admin user - unlimited access'
                }
            
            # Get quota
            quota = UsageQuota.get_user_quota(user.id, usage_type_enum)
            
            if not quota:
                # Use subscription-based check
                remaining = user.get_remaining_searches()
                allowed = remaining >= quantity
                
                return {
                    'allowed': allowed,
                    'quota_available': remaining,
                    'quota_used': user.searches_used_this_month,
                    'quota_limit': user.searches_quota,
                    'usage_percentage': (user.searches_used_this_month / user.searches_quota * 100) if user.searches_quota > 0 else 0,
                    'user_tier': user.subscription_tier,
                    'message': 'Using subscription-based quota' if allowed else f'Quota exceeded. Used {user.searches_used_this_month}/{user.searches_quota} searches.'
                }
            
            # Reset quota if needed
            if quota.needs_reset():
                quota.reset_quota()
            
            # Check quota
            allowed = quota.can_use(quantity)
            
            return {
                'allowed': allowed,
                'quota_available': quota.get_remaining_quota(),
                'quota_used': quota.quota_used,
                'quota_limit': quota.quota_limit,
                'usage_percentage': quota.get_usage_percentage(),
                'overage_allowed': quota.overage_allowed,
                'overage_cost': float(quota.calculate_overage_cost()),
                'user_tier': user.subscription_tier,
                'message': 'Quota available' if allowed else f'Quota exceeded. Used {quota.quota_used}/{quota.quota_limit} units.'
            }
            
        except Exception as e:
            logger.error(f"❌ Error checking quota for user {user.id}: {e}")
            return {
                'allowed': False,
                'error': str(e),
                'message': 'Error checking quota'
            }
    
    def get_user_quota_summary(self, user: User) -> Dict[str, Any]:
        """
        Get comprehensive quota summary for a user.
        
        Args:
            user: User object
            
        Returns:
            Dict with quota information
        """
        try:
            # Get all quotas for user
            quotas = UsageQuota.query.filter_by(user_id=user.id).all()
            
            quota_summary = {}
            total_usage_cost = Decimal('0.00')
            
            for quota in quotas:
                quota_data = quota.to_dict()
                quota_summary[quota.usage_type.value] = quota_data
                
                # Add cost information
                if quota.is_quota_exceeded() and quota.overage_rate:
                    total_usage_cost += quota.calculate_overage_cost()
            
            # Get subscription information
            subscription = Subscription.get_user_subscription(user.id)
            
            return {
                'user_id': user.id,
                'user_tier': user.subscription_tier,
                'quotas': quota_summary,
                'subscription_info': {
                    'searches_quota': user.searches_quota,
                    'searches_used': user.searches_used_this_month,
                    'searches_remaining': user.get_remaining_searches(),
                    'usage_percentage': (user.searches_used_this_month / user.searches_quota * 100) if user.searches_quota > 0 else 0
                },
                'billing_info': {
                    'total_overage_cost': float(total_usage_cost),
                    'billing_cycle': subscription.billing_cycle if subscription else 'monthly'
                },
                'last_updated': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Error getting quota summary for user {user.id}: {e}")
            return {'error': str(e)}
    
    def reset_expired_quotas(self) -> Dict[str, Any]:
        """
        Reset all expired quotas across the system.
        
        This method is typically called by a scheduled job.
        
        Returns:
            Dict with reset results
        """
        try:
            logger.info("🔄 Resetting expired quotas")
            
            reset_count = UsageQuota.reset_expired_quotas()
            
            # Also reset user monthly counters if needed
            users_reset = self._reset_user_monthly_counters()
            
            result = {
                'quotas_reset': reset_count,
                'users_reset': users_reset,
                'timestamp': datetime.utcnow().isoformat()
            }
            
            logger.info(f"�� Quota reset complete: {reset_count} quotas, {users_reset} users")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error resetting expired quotas: {e}")
            return {'error': str(e)}
    
    def _reset_user_monthly_counters(self) -> int:
        """Reset monthly usage counters for users who need it"""
        
        reset_count = 0
        
        try:
            # Get users who need monthly reset
            now = datetime.utcnow()
            users = User.query.filter(
                or_(
                    User.last_usage_reset.is_(None),
                    func.extract('month', User.last_usage_reset) != now.month,
                    func.extract('year', User.last_usage_reset) != now.year
                )
            ).all()
            
            for user in users:
                user._reset_monthly_usage_if_needed()
                reset_count += 1
            
            db.session.commit()
            return reset_count
            
        except Exception as e:
            logger.error(f"❌ Error resetting user monthly counters: {e}")
            return reset_count
    
    # ============================================================================
    # Usage Analytics and Reporting
    # ============================================================================
    
    def get_usage_analytics(self, user: User, period_days: int = 30) -> Dict[str, Any]:
        """
        Get detailed usage analytics for a user.
        
        Args:
            user: User object
            period_days: Number of days to analyze
            
        Returns:
            Dict with usage analytics
        """
        try:
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=period_days)
            
            # Get usage records for period
            usage_records = UsageRecord.query.filter(
                UsageRecord.user_id == user.id,
                UsageRecord.timestamp >= start_date,
                UsageRecord.timestamp <= end_date
            ).all()
            
            # Calculate summary statistics
            total_usage = len(usage_records)
            total_cost = sum(record.total_cost for record in usage_records)
            
            # Group by usage type
            usage_by_type = {}
            for record in usage_records:
                usage_type = record.usage_type.value
                if usage_type not in usage_by_type:
                    usage_by_type[usage_type] = {
                        'count': 0,
                        'cost': Decimal('0.00'),
                        'records': []
                    }
                
                usage_by_type[usage_type]['count'] += record.quantity
                usage_by_type[usage_type]['cost'] += record.total_cost
                usage_by_type[usage_type]['records'].append(record.to_dict())
            
            # Daily usage breakdown
            daily_usage = {}
            for record in usage_records:
                date_key = record.timestamp.date().isoformat()
                if date_key not in daily_usage:
                    daily_usage[date_key] = {
                        'count': 0,
                        'cost': Decimal('0.00')
                    }
                
                daily_usage[date_key]['count'] += record.quantity
                daily_usage[date_key]['cost'] += record.total_cost
            
            # Calculate trends
            mid_point = start_date + timedelta(days=period_days // 2)
            first_half_usage = len([r for r in usage_records if r.timestamp < mid_point])
            second_half_usage = len([r for r in usage_records if r.timestamp >= mid_point])
            
            trend = 'increasing' if second_half_usage > first_half_usage else 'decreasing' if second_half_usage < first_half_usage else 'stable'
            
            return {
                'user_id': user.id,
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'days': period_days
                },
                'summary': {
                    'total_usage': total_usage,
                    'total_cost': float(total_cost),
                    'average_daily_usage': total_usage / period_days,
                    'average_cost_per_usage': float(total_cost / total_usage) if total_usage > 0 else 0
                },
                'usage_by_type': {
                    usage_type: {
                        'count': data['count'],
                        'cost': float(data['cost']),
                        'percentage': (data['count'] / total_usage * 100) if total_usage > 0 else 0
                    }
                    for usage_type, data in usage_by_type.items()
                },
                'daily_usage': {
                    date: {
                        'count': data['count'],
                        'cost': float(data['cost'])
                    }
                    for date, data in daily_usage.items()
                },
                'trends': {
                    'trend_direction': trend,
                    'first_half_usage': first_half_usage,
                    'second_half_usage': second_half_usage
                },
                'quota_status': self.get_user_quota_summary(user)
            }
            
        except Exception as e:
            logger.error(f"❌ Error getting usage analytics for user {user.id}: {e}")
            return {'error': str(e)}
    
    def get_system_usage_report(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """
        Generate system-wide usage report.
        
        Args:
            start_date: Report start date
            end_date: Report end date
            
        Returns:
            Dict with system usage analytics
        """
        try:
            logger.info(f"📈 Generating system usage report from {start_date.date()} to {end_date.date()}")
            
            # Get all usage records for period
            usage_records = UsageRecord.query.filter(
                UsageRecord.timestamp >= start_date,
                UsageRecord.timestamp <= end_date
            ).all()
            
            # Calculate totals
            total_usage = len(usage_records)
            total_cost = sum(record.total_cost for record in usage_records)
            unique_users = len(set(record.user_id for record in usage_records))
            
            # Usage by type
            usage_by_type = {}
            for record in usage_records:
                usage_type = record.usage_type.value
                if usage_type not in usage_by_type:
                    usage_by_type[usage_type] = {
                        'count': 0,
                        'cost': Decimal('0.00'),
                        'unique_users': set()
                    }
                
                usage_by_type[usage_type]['count'] += record.quantity
                usage_by_type[usage_type]['cost'] += record.total_cost
                usage_by_type[usage_type]['unique_users'].add(record.user_id)
            
            # Convert sets to counts
            for usage_type in usage_by_type:
                usage_by_type[usage_type]['unique_users'] = len(usage_by_type[usage_type]['unique_users'])
                usage_by_type[usage_type]['cost'] = float(usage_by_type[usage_type]['cost'])
            
            # Usage by subscription tier
            usage_by_tier = {}
            for record in usage_records:
                user = User.query.get(record.user_id)
                if user:
                    tier = user.subscription_tier
                    if tier not in usage_by_tier:
                        usage_by_tier[tier] = {
                            'count': 0,
                            'cost': Decimal('0.00'),
                            'users': set()
                        }
                    
                    usage_by_tier[tier]['count'] += record.quantity
                    usage_by_tier[tier]['cost'] += record.total_cost
                    usage_by_tier[tier]['users'].add(record.user_id)
            
            # Convert sets to counts
            for tier in usage_by_tier:
                usage_by_tier[tier]['users'] = len(usage_by_tier[tier]['users'])
                usage_by_tier[tier]['cost'] = float(usage_by_tier[tier]['cost'])
            
            # Daily breakdown
            daily_usage = {}
            for record in usage_records:
                date_key = record.timestamp.date().isoformat()
                if date_key not in daily_usage:
                    daily_usage[date_key] = {
                        'count': 0,
                        'cost': Decimal('0.00'),
                        'users': set()
                    }
                
                daily_usage[date_key]['count'] += record.quantity
                daily_usage[date_key]['cost'] += record.total_cost
                daily_usage[date_key]['users'].add(record.user_id)
            
            # Convert daily usage
            for date in daily_usage:
                daily_usage[date]['users'] = len(daily_usage[date]['users'])
                daily_usage[date]['cost'] = float(daily_usage[date]['cost'])
            
            return {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'days': (end_date - start_date).days
                },
                'summary': {
                    'total_usage': total_usage,
                    'total_cost': float(total_cost),
                    'unique_users': unique_users,
                    'average_usage_per_user': total_usage / unique_users if unique_users > 0 else 0,
                    'average_cost_per_user': float(total_cost / unique_users) if unique_users > 0 else 0
                },
                'usage_by_type': usage_by_type,
                'usage_by_tier': usage_by_tier,
                'daily_usage': daily_usage
            }
            
        except Exception as e:
            logger.error(f"❌ Error generating system usage report: {e}")
            return {'error': str(e)}
    
    def get_quota_utilization_report(self) -> Dict[str, Any]:
        """
        Generate quota utilization report across all users.
        
        Returns:
            Dict with quota utilization analytics
        """
        try:
            logger.info("📊 Generating quota utilization report")
            
            # Get all active quotas
            quotas = UsageQuota.query.all()
            
            # Calculate utilization statistics
            total_quotas = len(quotas)
            quotas_exceeded = len([q for q in quotas if q.is_quota_exceeded()])
            quotas_near_limit = len([q for q in quotas if q.is_near_limit()])
            
            # Utilization by tier
            utilization_by_tier = {}
            for quota in quotas:
                user = User.query.get(quota.user_id)
                if user:
                    tier = user.subscription_tier
                    if tier not in utilization_by_tier:
                        utilization_by_tier[tier] = {
                            'total_quotas': 0,
                            'exceeded': 0,
                            'near_limit': 0,
                            'average_utilization': 0,
                            'utilizations': []
                        }
                    
                    utilization_by_tier[tier]['total_quotas'] += 1
                    if quota.is_quota_exceeded():
                        utilization_by_tier[tier]['exceeded'] += 1
                    if quota.is_near_limit():
                        utilization_by_tier[tier]['near_limit'] += 1
                    
                    utilization_by_tier[tier]['utilizations'].append(quota.get_usage_percentage())
            
            # Calculate averages
            for tier in utilization_by_tier:
                utilizations = utilization_by_tier[tier]['utilizations']
                utilization_by_tier[tier]['average_utilization'] = sum(utilizations) / len(utilizations) if utilizations else 0
                del utilization_by_tier[tier]['utilizations']  # Remove raw data
            
            # Usage type breakdown
            utilization_by_type = {}
            for quota in quotas:
                usage_type = quota.usage_type.value
                if usage_type not in utilization_by_type:
                    utilization_by_type[usage_type] = {
                        'total_quotas': 0,
                        'exceeded': 0,
                        'near_limit': 0,
                        'average_utilization': 0,
                        'utilizations': []
                    }
                
                utilization_by_type[usage_type]['total_quotas'] += 1
                if quota.is_quota_exceeded():
                    utilization_by_type[usage_type]['exceeded'] += 1
                if quota.is_near_limit():
                    utilization_by_type[usage_type]['near_limit'] += 1
                
                utilization_by_type[usage_type]['utilizations'].append(quota.get_usage_percentage())
            
            # Calculate averages for usage types
            for usage_type in utilization_by_type:
                utilizations = utilization_by_type[usage_type]['utilizations']
                utilization_by_type[usage_type]['average_utilization'] = sum(utilizations) / len(utilizations) if utilizations else 0
                del utilization_by_type[usage_type]['utilizations']
            
            return {
                'summary': {
                    'total_quotas': total_quotas,
                    'quotas_exceeded': quotas_exceeded,
                    'quotas_near_limit': quotas_near_limit,
                    'exceeded_percentage': (quotas_exceeded / total_quotas * 100) if total_quotas > 0 else 0,
                    'near_limit_percentage': (quotas_near_limit / total_quotas * 100) if total_quotas > 0 else 0
                },
                'utilization_by_tier': utilization_by_tier,
                'utilization_by_type': utilization_by_type,
                'generated_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Error generating quota utilization report: {e}")
            return {'error': str(e)}


# Initialize the usage service instance
usage_service = UsageService()
