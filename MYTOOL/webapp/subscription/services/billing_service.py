"""
Billing Service
===============

Comprehensive billing service for automated invoicing, payment processing,
and financial management.
"""

from typing import Dict, List, Optional, Any, Union
from decimal import Decimal
from datetime import datetime, timedelta
import logging
from sqlalchemy import func, and_, or_
from ..models import db
from ..models.user import User
from ..models.subscription import Subscription, SubscriptionStatus
from ..models.billing import Invoice, PaymentMethod, BillingAddress, InvoiceStatus, InvoiceLineItem
from ..models.usage import UsageRecord
from .stripe_service import stripe_service

# Configure logging
logger = logging.getLogger(__name__)


class BillingService:
    """
    Comprehensive billing service for HandMeHomes subscription system.
    
    This service provides:
    - Automated invoice generation
    - Usage-based billing calculations
    - Payment processing coordination
    - Billing cycle management
    - Financial reporting and analytics
    """
    
    def __init__(self):
        """Initialize billing service"""
        self.stripe_service = stripe_service
        logger.info("💳 Billing Service initialized")
    
    # ============================================================================
    # Invoice Generation and Management
    # ============================================================================
    
    def generate_monthly_invoices(self) -> Dict[str, Any]:
        """
        Generate monthly invoices for all active subscriptions.
        
        This method is typically called by a scheduled job at the end of each month.
        
        Returns:
            Dict: Summary of invoice generation results
        """
        logger.info("📄 Starting monthly invoice generation")
        
        results = {
            'total_subscriptions': 0,
            'invoices_generated': 0,
            'total_amount': Decimal('0.00'),
            'errors': [],
            'invoice_ids': []
        }
        
        try:
            # Get all active subscriptions
            active_subscriptions = Subscription.get_active_subscriptions()
            results['total_subscriptions'] = len(active_subscriptions)
            
            for subscription in active_subscriptions:
                try:
                    invoice = self.generate_subscription_invoice(subscription)
                    if invoice:
                        results['invoices_generated'] += 1
                        results['total_amount'] += invoice.total_amount
                        results['invoice_ids'].append(invoice.id)
                        
                        logger.info(f"✅ Generated invoice {invoice.invoice_number} for user {subscription.user_id}")
                    
                except Exception as e:
                    error_msg = f"Error generating invoice for subscription {subscription.id}: {str(e)}"
                    logger.error(f"❌ {error_msg}")
                    results['errors'].append(error_msg)
            
            logger.info(f"📄 Monthly invoice generation complete: {results['invoices_generated']} invoices, ${results['total_amount']:.2f} total")
            return results
            
        except Exception as e:
            logger.error(f"❌ Error in monthly invoice generation: {e}")
            results['errors'].append(str(e))
            return results
    
    def generate_subscription_invoice(self, subscription: Subscription, 
                                    billing_period_start: datetime = None,
                                    billing_period_end: datetime = None) -> Optional[Invoice]:
        """
        Generate an invoice for a specific subscription.
        
        Args:
            subscription: Subscription object
            billing_period_start: Start of billing period (defaults to current period start)
            billing_period_end: End of billing period (defaults to current period end)
            
        Returns:
            Invoice object or None if generation failed
        """
        try:
            user = subscription.user
            if not user:
                logger.error(f"❌ No user found for subscription {subscription.id}")
                return None
            
            # Set billing period
            if not billing_period_start:
                billing_period_start = subscription.current_period_start or datetime.utcnow().replace(day=1)
            if not billing_period_end:
                billing_period_end = subscription.current_period_end or (datetime.utcnow().replace(day=1) + timedelta(days=32)).replace(day=1) - timedelta(days=1)
            
            # Create invoice
            invoice = Invoice.create_invoice(
                user_id=user.id,
                stripe_customer_id=user.stripe_customer_id,
                stripe_subscription_id=subscription.stripe_subscription_id,
                period_start=billing_period_start,
                period_end=billing_period_end,
                due_date=billing_period_end + timedelta(days=7)  # 7 days to pay
            )
            
            # Add subscription base charge
            if subscription.unit_amount > 0:
                invoice.add_line_item(
                    description=f"{subscription.plan_id.title()} Plan - {billing_period_start.strftime('%B %Y')}",
                    amount=subscription.unit_amount,
                    quantity=1
                )
            
            # Add usage charges
            usage_charges = self.calculate_usage_charges(user, billing_period_start, billing_period_end)
            for charge in usage_charges:
                invoice.add_line_item(
                    description=charge['description'],
                    amount=charge['amount'],
                    quantity=charge['quantity'],
                    unit_price=charge['unit_price']
                )
            
            # Apply taxes if applicable
            tax_rate = self.get_tax_rate(user)
            if tax_rate > 0:
                invoice.apply_tax(tax_rate, "Sales Tax")
            
            # Apply any discounts
            discount = self.get_applicable_discount(user)
            if discount:
                invoice.apply_discount(
                    discount_amount=discount.get('amount'),
                    discount_percent=discount.get('percent'),
                    description=discount.get('description', 'Discount')
                )
            
            # Set customer information
            invoice.customer_email = user.email
            invoice.customer_name = user.name
            
            logger.info(f"✅ Generated invoice {invoice.invoice_number} for ${invoice.total_amount:.2f}")
            return invoice
            
        except Exception as e:
            logger.error(f"❌ Error generating invoice for subscription {subscription.id}: {e}")
            return None
    
    def calculate_usage_charges(self, user: User, start_date: datetime, end_date: datetime) -> List[Dict[str, Any]]:
        """
        Calculate usage-based charges for a billing period.
        
        Args:
            user: User object
            start_date: Start of billing period
            end_date: End of billing period
            
        Returns:
            List of charge dictionaries
        """
        charges = []
        
        try:
            # Get usage records for the period
            usage_records = UsageRecord.query.filter(
                UsageRecord.user_id == user.id,
                UsageRecord.timestamp >= start_date,
                UsageRecord.timestamp <= end_date
            ).all()
            
            # Group by usage type
            usage_by_type = {}
            for record in usage_records:
                usage_type = record.search_type or record.usage_type.value
                if usage_type not in usage_by_type:
                    usage_by_type[usage_type] = {
                        'count': 0,
                        'total_cost': Decimal('0.00')
                    }
                
                usage_by_type[usage_type]['count'] += record.quantity
                usage_by_type[usage_type]['total_cost'] += record.total_cost
            
            # Calculate overage charges (if user exceeded their quota)
            subscription = Subscription.get_user_subscription(user.id)
            if subscription:
                quota_exceeded = max(0, user.searches_used_this_month - subscription.searches_quota)
                
                if quota_exceeded > 0:
                    overage_rate = Decimal('1.00')  # $1 per overage search
                    overage_amount = quota_exceeded * overage_rate
                    
                    charges.append({
                        'description': f'Search overage - {quota_exceeded} searches over quota',
                        'quantity': quota_exceeded,
                        'unit_price': overage_rate,
                        'amount': overage_amount
                    })
            
            # Add usage type charges
            for usage_type, data in usage_by_type.items():
                if data['total_cost'] > 0:
                    charges.append({
                        'description': f'{usage_type.replace("_", " ").title()} - {data["count"]} searches',
                        'quantity': data['count'],
                        'unit_price': data['total_cost'] / data['count'] if data['count'] > 0 else Decimal('0.00'),
                        'amount': data['total_cost']
                    })
            
            return charges
            
        except Exception as e:
            logger.error(f"❌ Error calculating usage charges for user {user.id}: {e}")
            return []
    
    def get_tax_rate(self, user: User) -> Decimal:
        """
        Get applicable tax rate for user based on billing address.
        
        Args:
            user: User object
            
        Returns:
            Tax rate as decimal (e.g., 0.0875 for 8.75%)
        """
        try:
            billing_address = user.get_billing_address()
            if not billing_address:
                return Decimal('0.00')
            
            # Simple tax calculation based on state
            # In production, use a proper tax service like TaxJar or Avalara
            state_tax_rates = {
                'CA': Decimal('0.0725'),   # California
                'NY': Decimal('0.08'),     # New York
                'TX': Decimal('0.0625'),   # Texas
                'FL': Decimal('0.06'),     # Florida
                'WA': Decimal('0.065'),    # Washington
            }
            
            return state_tax_rates.get(billing_address.state, Decimal('0.00'))
            
        except Exception as e:
            logger.error(f"❌ Error calculating tax rate for user {user.id}: {e}")
            return Decimal('0.00')
    
    def get_applicable_discount(self, user: User) -> Optional[Dict[str, Any]]:
        """
        Get applicable discount for user.
        
        Args:
            user: User object
            
        Returns:
            Discount dictionary or None
        """
        try:
            # Example discount rules
            
            # New user discount (first 3 months)
            if user.total_searches_all_time <= 10:
                return {
                    'percent': Decimal('20.00'),
                    'description': 'New User Discount (20% off)'
                }
            
            # Annual subscription discount
            subscription = Subscription.get_user_subscription(user.id)
            if subscription and subscription.billing_cycle == 'annual':
                return {
                    'percent': Decimal('16.67'),  # 2 months free
                    'description': 'Annual Subscription Discount'
                }
            
            # Volume discount for high usage
            if user.total_searches_all_time > 100:
                return {
                    'percent': Decimal('10.00'),
                    'description': 'Volume Discount (10% off)'
                }
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Error getting discount for user {user.id}: {e}")
            return None
    
    # ============================================================================
    # Payment Processing
    # ============================================================================
    
    def process_invoice_payment(self, invoice: Invoice, payment_method_id: str = None) -> Dict[str, Any]:
        """
        Process payment for an invoice.
        
        Args:
            invoice: Invoice object
            payment_method_id: Optional specific payment method ID
            
        Returns:
            Dict with payment results
        """
        try:
            logger.info(f"💳 Processing payment for invoice {invoice.invoice_number}")
            
            # Get or create Stripe invoice
            stripe_invoice = None
            if invoice.stripe_invoice_id:
                stripe_invoice = self.stripe_service.get_invoice(invoice.stripe_invoice_id)
            else:
                # Create Stripe invoice
                stripe_invoice = self.stripe_service.create_invoice(
                    customer_id=invoice.stripe_customer_id,
                    auto_advance=True
                )
                invoice.stripe_invoice_id = stripe_invoice.id
                db.session.commit()
            
            # Process payment
            if payment_method_id:
                stripe_invoice = self.stripe_service.pay_invoice(
                    invoice_id=stripe_invoice.id,
                    payment_method_id=payment_method_id
                )
            else:
                stripe_invoice = self.stripe_service.pay_invoice(
                    invoice_id=stripe_invoice.id
                )
            
            # Update invoice status
            if stripe_invoice.status == 'paid':
                invoice.mark_as_paid(
                    payment_date=datetime.fromtimestamp(stripe_invoice.status_transitions.paid_at)
                )
                
                result = {
                    'success': True,
                    'message': 'Payment processed successfully',
                    'invoice_id': invoice.id,
                    'amount_paid': float(invoice.amount_paid),
                    'payment_date': invoice.paid_at.isoformat() if invoice.paid_at else None
                }
                
                logger.info(f"✅ Payment successful for invoice {invoice.invoice_number}")
                return result
            else:
                return {
                    'success': False,
                    'message': f'Payment failed with status: {stripe_invoice.status}',
                    'invoice_id': invoice.id
                }
            
        except Exception as e:
            logger.error(f"❌ Error processing payment for invoice {invoice.id}: {e}")
            return {
                'success': False,
                'message': str(e),
                'invoice_id': invoice.id
            }
    
    def process_failed_payments(self) -> Dict[str, Any]:
        """
        Process failed payments and implement dunning management.
        
        Returns:
            Dict with processing results
        """
        logger.info("🔄 Processing failed payments")
        
        results = {
            'total_failed': 0,
            'retry_attempted': 0,
            'retry_successful': 0,
            'accounts_suspended': 0,
            'errors': []
        }
        
        try:
            # Get overdue invoices
            overdue_invoices = Invoice.get_overdue_invoices()
            results['total_failed'] = len(overdue_invoices)
            
            for invoice in overdue_invoices:
                try:
                    user = invoice.user
                    if not user:
                        continue
                    
                    days_overdue = invoice.days_overdue()
                    
                    if days_overdue <= 7:
                        # First week: retry payment
                        result = self.retry_invoice_payment(invoice)
                        results['retry_attempted'] += 1
                        
                        if result.get('success'):
                            results['retry_successful'] += 1
                    
                    elif days_overdue <= 30:
                        # Second phase: send reminders, possibly suspend features
                        self.send_payment_reminder(invoice)
                        
                        if days_overdue > 14:
                            # Downgrade to free tier but keep account active
                            user.subscription_tier = 'free'
                            user.subscription_status = 'past_due'
                            user.searches_quota = 3
                            db.session.commit()
                    
                    else:
                        # After 30 days: suspend account
                        user.subscription_status = 'suspended'
                        user.is_active = False
                        db.session.commit()
                        results['accounts_suspended'] += 1
                        
                        logger.warning(f"⚠️ Suspended account for user {user.id} after {days_overdue} days overdue")
                
                except Exception as e:
                    error_msg = f"Error processing failed payment for invoice {invoice.id}: {str(e)}"
                    logger.error(f"❌ {error_msg}")
                    results['errors'].append(error_msg)
            
            logger.info(f"🔄 Failed payment processing complete: {results['retry_successful']}/{results['retry_attempted']} retries successful")
            return results
            
        except Exception as e:
            logger.error(f"❌ Error in failed payment processing: {e}")
            results['errors'].append(str(e))
            return results
    
    def retry_invoice_payment(self, invoice: Invoice) -> Dict[str, Any]:
        """
        Retry payment for a failed invoice.
        
        Args:
            invoice: Invoice object
            
        Returns:
            Dict with retry results
        """
        try:
            user = invoice.user
            if not user:
                return {'success': False, 'message': 'User not found'}
            
            # Get user's default payment method
            default_pm = user.get_active_payment_method()
            if not default_pm:
                return {'success': False, 'message': 'No active payment method'}
            
            # Attempt payment with default method
            return self.process_invoice_payment(invoice, default_pm.stripe_payment_method_id)
            
        except Exception as e:
            logger.error(f"❌ Error retrying payment for invoice {invoice.id}: {e}")
            return {'success': False, 'message': str(e)}
    
    def send_payment_reminder(self, invoice: Invoice) -> bool:
        """
        Send payment reminder for overdue invoice.
        
        Args:
            invoice: Invoice object
            
        Returns:
            bool: True if reminder sent successfully
        """
        try:
            # This would integrate with your email service
            # For now, just log the reminder
            
            user = invoice.user
            days_overdue = invoice.days_overdue()
            
            logger.info(f"📧 Sending payment reminder to {user.email} for invoice {invoice.invoice_number} ({days_overdue} days overdue)")
            
            # TODO: Implement actual email sending
            # email_service.send_payment_reminder(
            #     to=user.email,
            #     invoice=invoice,
            #     days_overdue=days_overdue
            # )
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Error sending payment reminder for invoice {invoice.id}: {e}")
            return False
    
    # ============================================================================
    # Subscription Management
    # ============================================================================
    
    def handle_subscription_upgrade(self, user: User, new_plan_id: str, 
                                  proration: bool = True) -> Dict[str, Any]:
        """
        Handle subscription plan upgrade with prorations.
        
        Args:
            user: User object
            new_plan_id: New subscription plan ID
            proration: Whether to apply prorations
            
        Returns:
            Dict with upgrade results
        """
        try:
            logger.info(f"⬆️ Processing subscription upgrade for user {user.id} to {new_plan_id}")
            
            # Get current subscription
            current_subscription = Subscription.get_user_subscription(user.id)
            if not current_subscription:
                return {'success': False, 'message': 'No active subscription found'}
            
            # Get new plan details
            from ..models.plan import SubscriptionPlan
            new_plan = SubscriptionPlan.get_by_plan_id(new_plan_id)
            if not new_plan:
                return {'success': False, 'message': 'Plan not found'}
            
            # Calculate proration if needed
            proration_amount = Decimal('0.00')
            if proration and current_subscription.stripe_subscription_id:
                proration_amount = current_subscription.prorate_upgrade(new_plan.price)
            
            # Update Stripe subscription
            if current_subscription.stripe_subscription_id and new_plan.stripe_price_id:
                stripe_subscription = self.stripe_service.change_subscription_plan(
                    subscription_id=current_subscription.stripe_subscription_id,
                    new_price_id=new_plan.stripe_price_id,
                    proration_behavior='create_prorations' if proration else 'none'
                )
            
            # Update local subscription
            current_subscription.plan_id = new_plan_id
            current_subscription.unit_amount = new_plan.price
            current_subscription.searches_quota = new_plan.searches_per_month
            
            # Update user
            user.subscription_tier = new_plan_id
            user.searches_quota = new_plan.searches_per_month
            
            db.session.commit()
            
            result = {
                'success': True,
                'message': f'Successfully upgraded to {new_plan.name}',
                'old_plan': current_subscription.plan_id,
                'new_plan': new_plan_id,
                'proration_amount': float(proration_amount)
            }
            
            logger.info(f"✅ Subscription upgrade successful for user {user.id}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error upgrading subscription for user {user.id}: {e}")
            return {'success': False, 'message': str(e)}
    
    def handle_subscription_downgrade(self, user: User, new_plan_id: str, 
                                    at_period_end: bool = True) -> Dict[str, Any]:
        """
        Handle subscription plan downgrade.
        
        Args:
            user: User object
            new_plan_id: New subscription plan ID
            at_period_end: Whether to apply downgrade at period end
            
        Returns:
            Dict with downgrade results
        """
        try:
            logger.info(f"⬇️ Processing subscription downgrade for user {user.id} to {new_plan_id}")
            
            # Get current subscription
            current_subscription = Subscription.get_user_subscription(user.id)
            if not current_subscription:
                return {'success': False, 'message': 'No active subscription found'}
            
            # Get new plan details
            from ..models.plan import SubscriptionPlan
            new_plan = SubscriptionPlan.get_by_plan_id(new_plan_id)
            if not new_plan:
                return {'success': False, 'message': 'Plan not found'}
            
            if at_period_end:
                # Schedule downgrade for end of current period
                current_subscription.set_metadata('scheduled_downgrade', {
                    'new_plan_id': new_plan_id,
                    'scheduled_at': datetime.utcnow().isoformat(),
                    'effective_date': current_subscription.current_period_end.isoformat() if current_subscription.current_period_end else None
                })
                
                result = {
                    'success': True,
                    'message': f'Downgrade to {new_plan.name} scheduled for end of current period',
                    'effective_date': current_subscription.current_period_end.isoformat() if current_subscription.current_period_end else None
                }
            else:
                # Immediate downgrade
                if current_subscription.stripe_subscription_id and new_plan.stripe_price_id:
                    stripe_subscription = self.stripe_service.change_subscription_plan(
                        subscription_id=current_subscription.stripe_subscription_id,
                        new_price_id=new_plan.stripe_price_id,
                        proration_behavior='none'
                    )
                
                # Update local subscription
                current_subscription.plan_id = new_plan_id
                current_subscription.unit_amount = new_plan.price
                current_subscription.searches_quota = new_plan.searches_per_month
                
                # Update user (may need to adjust current usage)
                user.subscription_tier = new_plan_id
                user.searches_quota = new_plan.searches_per_month
                
                # If user has exceeded new quota, cap their current usage
                if user.searches_used_this_month > new_plan.searches_per_month:
                    user.searches_used_this_month = new_plan.searches_per_month
                
                db.session.commit()
                
                result = {
                    'success': True,
                    'message': f'Successfully downgraded to {new_plan.name}',
                    'new_plan': new_plan_id,
                    'effective_immediately': True
                }
            
            logger.info(f"✅ Subscription downgrade processed for user {user.id}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error downgrading subscription for user {user.id}: {e}")
            return {'success': False, 'message': str(e)}
    
    def handle_subscription_cancellation(self, user: User, at_period_end: bool = True, 
                                       reason: str = None) -> Dict[str, Any]:
        """
        Handle subscription cancellation.
        
        Args:
            user: User object
            at_period_end: Whether to cancel at period end
            reason: Cancellation reason
            
        Returns:
            Dict with cancellation results
        """
        try:
            logger.info(f"❌ Processing subscription cancellation for user {user.id}")
            
            # Get current subscription
            subscription = Subscription.get_user_subscription(user.id)
            if not subscription:
                return {'success': False, 'message': 'No active subscription found'}
            
            # Cancel Stripe subscription
            if subscription.stripe_subscription_id:
                stripe_subscription = self.stripe_service.cancel_subscription(
                    subscription_id=subscription.stripe_subscription_id,
                    at_period_end=at_period_end
                )
            
            # Update local subscription
            subscription.cancel(at_period_end=at_period_end, reason=reason)
            
            # Update user if immediate cancellation
            if not at_period_end:
                user.subscription_tier = 'free'
                user.subscription_status = 'canceled'
                user.searches_quota = 3
                db.session.commit()
            
            result = {
                'success': True,
                'message': 'Subscription canceled successfully',
                'at_period_end': at_period_end,
                'effective_date': subscription.current_period_end.isoformat() if at_period_end and subscription.current_period_end else 'immediate'
            }
            
            logger.info(f"✅ Subscription cancellation processed for user {user.id}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error canceling subscription for user {user.id}: {e}")
            return {'success': False, 'message': str(e)}
    
    # ============================================================================
    # Financial Reporting and Analytics
    # ============================================================================
    
    def generate_revenue_report(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """
        Generate comprehensive revenue report for date range.
        
        Args:
            start_date: Report start date
            end_date: Report end date
            
        Returns:
            Dict with revenue analytics
        """
        try:
            logger.info(f"📊 Generating revenue report from {start_date.date()} to {end_date.date()}")
            
            # Get invoices for period
            invoices = Invoice.query.filter(
                Invoice.invoice_date >= start_date,
                Invoice.invoice_date <= end_date
            ).all()
            
            # Calculate totals
            total_revenue = sum(invoice.total_amount for invoice in invoices if invoice.is_paid())
            total_outstanding = sum(invoice.amount_due for invoice in invoices if not invoice.is_paid())
            
            # Group by status
            revenue_by_status = {}
            for invoice in invoices:
                status = invoice.status.value
                if status not in revenue_by_status:
                    revenue_by_status[status] = {
                        'count': 0,
                        'amount': Decimal('0.00')
                    }
                
                revenue_by_status[status]['count'] += 1
                revenue_by_status[status]['amount'] += invoice.total_amount
            
            # Get subscription metrics
            active_subscriptions = Subscription.query.filter(
                Subscription.status == SubscriptionStatus.ACTIVE
            ).count()
            
            # Calculate MRR (Monthly Recurring Revenue)
            mrr = db.session.query(func.sum(Subscription.unit_amount)).filter(
                Subscription.status == SubscriptionStatus.ACTIVE
            ).scalar() or Decimal('0.00')
            
            # Calculate average revenue per user
            arpu = total_revenue / len(invoices) if invoices else Decimal('0.00')
            
            report = {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'days': (end_date - start_date).days
                },
                'revenue_summary': {
                    'total_revenue': float(total_revenue),
                    'total_outstanding': float(total_outstanding),
                    'total_invoices': len(invoices),
                    'average_invoice_amount': float(total_revenue / len(invoices)) if invoices else 0
                },
                'revenue_by_status': {
                    status: {
                        'count': data['count'],
                        'amount': float(data['amount'])
                    }
                    for status, data in revenue_by_status.items()
                },
                'subscription_metrics': {
                    'active_subscriptions': active_subscriptions,
                    'monthly_recurring_revenue': float(mrr),
                    'annual_recurring_revenue': float(mrr * 12),
                    'average_revenue_per_user': float(arpu)
                },
                'growth_metrics': self._calculate_growth_metrics(start_date, end_date)
            }
            
            logger.info(f"📊 Revenue report generated: ${total_revenue:.2f} total revenue")
            return report
            
        except Exception as e:
            logger.error(f"❌ Error generating revenue report: {e}")
            return {'error': str(e)}
    
    def _calculate_growth_metrics(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Calculate growth metrics for revenue report"""
        try:
            # Get previous period for comparison
            period_days = (end_date - start_date).days
            prev_start = start_date - timedelta(days=period_days)
            prev_end = start_date
            
            # Current period revenue
            current_revenue = db.session.query(func.sum(Invoice.total_amount)).filter(
                Invoice.invoice_date >= start_date,
                Invoice.invoice_date <= end_date,
                Invoice.status == InvoiceStatus.PAID
            ).scalar() or Decimal('0.00')
            
            # Previous period revenue
            previous_revenue = db.session.query(func.sum(Invoice.total_amount)).filter(
                Invoice.invoice_date >= prev_start,
                Invoice.invoice_date < prev_end,
                Invoice.status == InvoiceStatus.PAID
            ).scalar() or Decimal('0.00')
            
            # Calculate growth
            if previous_revenue > 0:
                revenue_growth = ((current_revenue - previous_revenue) / previous_revenue) * 100
            else:
                revenue_growth = 100 if current_revenue > 0 else 0
            
            return {
                'current_period_revenue': float(current_revenue),
                'previous_period_revenue': float(previous_revenue),
                'revenue_growth_percent': float(revenue_growth)
            }
            
        except Exception as e:
            logger.error(f"❌ Error calculating growth metrics: {e}")
            return {}
    
    def get_customer_lifetime_value(self, user: User) -> Dict[str, Any]:
        """
        Calculate customer lifetime value for a user.
        
        Args:
            user: User object
            
        Returns:
            Dict with LTV calculations
        """
        try:
            # Get all paid invoices for user
            paid_invoices = Invoice.query.filter(
                Invoice.user_id == user.id,
                Invoice.status == InvoiceStatus.PAID
            ).all()
            
            total_revenue = sum(invoice.total_amount for invoice in paid_invoices)
            months_active = len(set(invoice.invoice_date.strftime('%Y-%m') for invoice in paid_invoices))
            
            # Average monthly revenue
            avg_monthly_revenue = total_revenue / months_active if months_active > 0 else Decimal('0.00')
            
            # Estimate lifetime (simple model)
            # In production, use more sophisticated churn prediction
            estimated_lifetime_months = 24  # 2 years default
            
            # Current subscription value
            current_subscription = Subscription.get_user_subscription(user.id)
            current_monthly_value = current_subscription.unit_amount if current_subscription else Decimal('0.00')
            
            # Projected LTV
            projected_ltv = current_monthly_value * estimated_lifetime_months
            
            return {
                'user_id': user.id,
                'total_revenue_to_date': float(total_revenue),
                'months_active': months_active,
                'average_monthly_revenue': float(avg_monthly_revenue),
                'current_monthly_value': float(current_monthly_value),
                'estimated_lifetime_months': estimated_lifetime_months,
                'projected_lifetime_value': float(projected_ltv),
                'ltv_calculation_date': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Error calculating LTV for user {user.id}: {e}")
            return {'error': str(e)}


# Initialize the billing service instance
billing_service = BillingService()
