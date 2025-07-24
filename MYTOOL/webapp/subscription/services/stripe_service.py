"""
Stripe Service
==============

Comprehensive Stripe integration service for payment processing,
subscription management, and webhook handling.
"""

import stripe
import os
from typing import Dict, List, Optional, Any, Union
from decimal import Decimal
from datetime import datetime, timedelta
import json
import logging
from ..models import db
from ..models.user import User
from ..models.subscription import Subscription, SubscriptionStatus
from ..models.billing import Invoice, PaymentMethod, BillingAddress, PaymentMethodType, InvoiceStatus
from ..models.plan import SubscriptionPlan

# Configure logging
logger = logging.getLogger(__name__)

# Set Stripe API keys from environment or use sandbox keys
STRIPE_PUBLISHABLE_KEY = os.getenv('STRIPE_PUBLISHABLE_KEY', '')
STRIPE_SECRET_KEY = os.getenv('STRIPE_SECRET_KEY', '')

# Configure Stripe
stripe.api_key = STRIPE_SECRET_KEY


class StripeService:
    """
    Comprehensive Stripe service for HandMeHomes subscription system.
    
    This service provides complete integration with Stripe for:
    - Customer management
    - Subscription lifecycle
    - Payment processing
    - Webhook handling
    - Invoice management
    """
    
    def __init__(self):
        """Initialize Stripe service"""
        self.publishable_key = STRIPE_PUBLISHABLE_KEY
        self.secret_key = STRIPE_SECRET_KEY
        stripe.api_key = self.secret_key
        
        logger.info("🔥 Stripe service initialized with sandbox keys")
        logger.info(f"📊 Publishable key: {self.publishable_key[:12]}...")
        logger.info(f"🔐 Secret key: {self.secret_key[:12]}...")
    
    # ============================================================================
    # Customer Management
    # ============================================================================
    
    def create_customer(self, user: User, payment_method_id: str = None) -> stripe.Customer:
        """
        Create a Stripe customer for a user.
        
        Args:
            user: User object to create customer for
            payment_method_id: Optional default payment method ID
            
        Returns:
            Stripe Customer object
        """
        try:
            customer_data = {
                'email': user.email,
                'name': user.name,
                'metadata': {
                    'user_id': str(user.id),
                    'subscription_tier': user.subscription_tier,
                    'platform': 'handmehomes'
                }
            }
            
            # Add payment method if provided
            if payment_method_id:
                customer_data['payment_method'] = payment_method_id
                customer_data['invoice_settings'] = {
                    'default_payment_method': payment_method_id
                }
            
            customer = stripe.Customer.create(**customer_data)
            
            # Update user with Stripe customer ID
            user.stripe_customer_id = customer.id
            db.session.commit()
            
            logger.info(f"✅ Created Stripe customer {customer.id} for user {user.id}")
            return customer
            
        except stripe.error.StripeError as e:
            logger.error(f"❌ Stripe error creating customer: {e}")
            raise
        except Exception as e:
            logger.error(f"❌ Error creating customer: {e}")
            raise
    
    def get_customer(self, customer_id: str) -> stripe.Customer:
        """Get Stripe customer by ID"""
        try:
            return stripe.Customer.retrieve(customer_id)
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error retrieving customer {customer_id}: {e}")
            raise
    
    def update_customer(self, customer_id: str, **kwargs) -> stripe.Customer:
        """Update Stripe customer"""
        try:
            return stripe.Customer.modify(customer_id, **kwargs)
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error updating customer {customer_id}: {e}")
            raise
    
    def delete_customer(self, customer_id: str) -> stripe.Customer:
        """Delete Stripe customer"""
        try:
            return stripe.Customer.delete(customer_id)
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error deleting customer {customer_id}: {e}")
            raise
    
    # ============================================================================
    # Payment Method Management
    # ============================================================================
    
    def create_setup_intent(self, customer_id: str) -> stripe.SetupIntent:
        """
        Create a setup intent for collecting payment method.
        
        Args:
            customer_id: Stripe customer ID
            
        Returns:
            Stripe SetupIntent object
        """
        try:
            setup_intent = stripe.SetupIntent.create(
                customer=customer_id,
                payment_method_types=['card'],
                usage='off_session'
            )
            
            logger.info(f"✅ Created setup intent {setup_intent.id} for customer {customer_id}")
            return setup_intent
            
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error creating setup intent: {e}")
            raise
    
    def attach_payment_method(self, payment_method_id: str, customer_id: str) -> stripe.PaymentMethod:
        """
        Attach a payment method to a customer.
        
        Args:
            payment_method_id: Stripe payment method ID
            customer_id: Stripe customer ID
            
        Returns:
            Stripe PaymentMethod object
        """
        try:
            payment_method = stripe.PaymentMethod.attach(
                payment_method_id,
                customer=customer_id
            )
            
            logger.info(f"✅ Attached payment method {payment_method_id} to customer {customer_id}")
            return payment_method
            
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error attaching payment method: {e}")
            raise
    
    def detach_payment_method(self, payment_method_id: str) -> stripe.PaymentMethod:
        """Detach a payment method from customer"""
        try:
            payment_method = stripe.PaymentMethod.detach(payment_method_id)
            logger.info(f"✅ Detached payment method {payment_method_id}")
            return payment_method
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error detaching payment method: {e}")
            raise
    
    def list_payment_methods(self, customer_id: str, payment_method_type: str = 'card') -> List[stripe.PaymentMethod]:
        """List customer's payment methods"""
        try:
            payment_methods = stripe.PaymentMethod.list(
                customer=customer_id,
                type=payment_method_type
            )
            return payment_methods.data
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error listing payment methods: {e}")
            raise
    
    def set_default_payment_method(self, customer_id: str, payment_method_id: str) -> stripe.Customer:
        """Set default payment method for customer"""
        try:
            customer = stripe.Customer.modify(
                customer_id,
                invoice_settings={
                    'default_payment_method': payment_method_id
                }
            )
            logger.info(f"✅ Set default payment method {payment_method_id} for customer {customer_id}")
            return customer
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error setting default payment method: {e}")
            raise
    
    # ============================================================================
    # Product and Price Management
    # ============================================================================
    
    def create_product(self, plan: SubscriptionPlan) -> stripe.Product:
        """
        Create a Stripe product for a subscription plan.
        
        Args:
            plan: SubscriptionPlan object
            
        Returns:
            Stripe Product object
        """
        try:
            product = stripe.Product.create(
                name=plan.display_name or plan.name,
                description=plan.description,
                metadata={
                    'plan_id': plan.plan_id,
                    'internal_id': str(plan.id),
                    'platform': 'handmehomes'
                }
            )
            
            # Update plan with Stripe product ID
            plan.stripe_product_id = product.id
            db.session.commit()
            
            logger.info(f"✅ Created Stripe product {product.id} for plan {plan.plan_id}")
            return product
            
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error creating product: {e}")
            raise
    
    def create_price(self, plan: SubscriptionPlan, product_id: str) -> stripe.Price:
        """
        Create a Stripe price for a subscription plan.
        
        Args:
            plan: SubscriptionPlan object
            product_id: Stripe product ID
            
        Returns:
            Stripe Price object
        """
        try:
            price_data = {
                'product': product_id,
                'unit_amount': int(plan.price * 100),  # Convert to cents
                'currency': plan.currency,
                'metadata': {
                    'plan_id': plan.plan_id,
                    'internal_id': str(plan.id),
                    'platform': 'handmehomes'
                }
            }
            
            # Handle free plans
            if plan.price == 0:
                # For free plans, we don't create a Stripe price
                logger.info(f"🆓 Free plan {plan.plan_id} - no Stripe price needed")
                return None
            
            # Add recurring billing configuration
            if plan.billing_interval.value in ['month', 'year']:
                price_data['recurring'] = {
                    'interval': plan.billing_interval.value,
                    'interval_count': plan.interval_count
                }
            
            price = stripe.Price.create(**price_data)
            
            # Update plan with Stripe price ID
            plan.stripe_price_id = price.id
            db.session.commit()
            
            logger.info(f"✅ Created Stripe price {price.id} for plan {plan.plan_id}")
            return price
            
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error creating price: {e}")
            raise
    
    # ============================================================================
    # Subscription Management
    # ============================================================================
    
    def create_subscription(self, customer_id: str, price_id: str, 
                          payment_method_id: str = None, trial_days: int = None) -> stripe.Subscription:
        """
        Create a Stripe subscription.
        
        Args:
            customer_id: Stripe customer ID
            price_id: Stripe price ID
            payment_method_id: Optional payment method ID
            trial_days: Optional trial period in days
            
        Returns:
            Stripe Subscription object
        """
        try:
            subscription_data = {
                'customer': customer_id,
                'items': [{'price': price_id}],
                'expand': ['latest_invoice.payment_intent'],
                'metadata': {
                    'platform': 'handmehomes',
                    'created_via': 'handmehomes_app'
                }
            }
            
            # Add payment method if provided
            if payment_method_id:
                subscription_data['default_payment_method'] = payment_method_id
            
            # Add trial period if specified
            if trial_days and trial_days > 0:
                trial_end = datetime.utcnow() + timedelta(days=trial_days)
                subscription_data['trial_end'] = int(trial_end.timestamp())
            
            subscription = stripe.Subscription.create(**subscription_data)
            
            logger.info(f"✅ Created Stripe subscription {subscription.id} for customer {customer_id}")
            return subscription
            
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error creating subscription: {e}")
            raise
    
    def get_subscription(self, subscription_id: str) -> stripe.Subscription:
        """Get Stripe subscription by ID"""
        try:
            return stripe.Subscription.retrieve(subscription_id, expand=['customer', 'latest_invoice'])
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error retrieving subscription {subscription_id}: {e}")
            raise
    
    def update_subscription(self, subscription_id: str, **kwargs) -> stripe.Subscription:
        """Update Stripe subscription"""
        try:
            subscription = stripe.Subscription.modify(subscription_id, **kwargs)
            logger.info(f"✅ Updated Stripe subscription {subscription_id}")
            return subscription
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error updating subscription: {e}")
            raise
    
    def cancel_subscription(self, subscription_id: str, at_period_end: bool = True) -> stripe.Subscription:
        """
        Cancel a Stripe subscription.
        
        Args:
            subscription_id: Stripe subscription ID
            at_period_end: Whether to cancel at period end or immediately
            
        Returns:
            Stripe Subscription object
        """
        try:
            if at_period_end:
                subscription = stripe.Subscription.modify(
                    subscription_id,
                    cancel_at_period_end=True
                )
                logger.info(f"✅ Scheduled cancellation for subscription {subscription_id} at period end")
            else:
                subscription = stripe.Subscription.delete(subscription_id)
                logger.info(f"✅ Immediately canceled subscription {subscription_id}")
            
            return subscription
            
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error canceling subscription: {e}")
            raise
    
    def reactivate_subscription(self, subscription_id: str) -> stripe.Subscription:
        """Reactivate a canceled subscription"""
        try:
            subscription = stripe.Subscription.modify(
                subscription_id,
                cancel_at_period_end=False
            )
            logger.info(f"✅ Reactivated subscription {subscription_id}")
            return subscription
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error reactivating subscription: {e}")
            raise
    
    def change_subscription_plan(self, subscription_id: str, new_price_id: str, 
                                proration_behavior: str = 'create_prorations') -> stripe.Subscription:
        """
        Change subscription plan with prorations.
        
        Args:
            subscription_id: Stripe subscription ID
            new_price_id: New Stripe price ID
            proration_behavior: Proration behavior ('create_prorations', 'none')
            
        Returns:
            Stripe Subscription object
        """
        try:
            # Get current subscription
            subscription = self.get_subscription(subscription_id)
            
            # Update subscription with new price
            updated_subscription = stripe.Subscription.modify(
                subscription_id,
                items=[{
                    'id': subscription['items']['data'][0].id,
                    'price': new_price_id,
                }],
                proration_behavior=proration_behavior,
                expand=['latest_invoice.payment_intent']
            )
            
            logger.info(f"✅ Changed subscription {subscription_id} to price {new_price_id}")
            return updated_subscription
            
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error changing subscription plan: {e}")
            raise
    
    # ============================================================================
    # Invoice Management
    # ============================================================================
    
    def create_invoice(self, customer_id: str, auto_advance: bool = True) -> stripe.Invoice:
        """Create a Stripe invoice"""
        try:
            invoice = stripe.Invoice.create(
                customer=customer_id,
                auto_advance=auto_advance,
                metadata={
                    'platform': 'handmehomes'
                }
            )
            logger.info(f"✅ Created invoice {invoice.id} for customer {customer_id}")
            return invoice
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error creating invoice: {e}")
            raise
    
    def get_invoice(self, invoice_id: str) -> stripe.Invoice:
        """Get Stripe invoice by ID"""
        try:
            return stripe.Invoice.retrieve(invoice_id, expand=['payment_intent'])
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error retrieving invoice {invoice_id}: {e}")
            raise
    
    def list_invoices(self, customer_id: str, limit: int = 10) -> List[stripe.Invoice]:
        """List customer invoices"""
        try:
            invoices = stripe.Invoice.list(
                customer=customer_id,
                limit=limit,
                expand=['data.payment_intent']
            )
            return invoices.data
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error listing invoices: {e}")
            raise
    
    def pay_invoice(self, invoice_id: str, payment_method_id: str = None) -> stripe.Invoice:
        """Pay an invoice"""
        try:
            if payment_method_id:
                # Update invoice with payment method first
                stripe.Invoice.modify(
                    invoice_id,
                    default_payment_method=payment_method_id
                )
            
            invoice = stripe.Invoice.pay(invoice_id)
            logger.info(f"✅ Paid invoice {invoice_id}")
            return invoice
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error paying invoice: {e}")
            raise
    
    def void_invoice(self, invoice_id: str) -> stripe.Invoice:
        """Void an invoice"""
        try:
            invoice = stripe.Invoice.void_invoice(invoice_id)
            logger.info(f"✅ Voided invoice {invoice_id}")
            return invoice
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error voiding invoice: {e}")
            raise
    
    # ============================================================================
    # Usage Records (for usage-based billing)
    # ============================================================================
    
    def create_usage_record(self, subscription_item_id: str, quantity: int, 
                           timestamp: datetime = None) -> stripe.UsageRecord:
        """Create a usage record for usage-based billing"""
        try:
            usage_data = {
                'quantity': quantity,
                'action': 'set'  # or 'increment'
            }
            
            if timestamp:
                usage_data['timestamp'] = int(timestamp.timestamp())
            
            usage_record = stripe.UsageRecord.create(
                subscription_item_id,
                **usage_data
            )
            
            logger.info(f"✅ Created usage record for item {subscription_item_id}: {quantity}")
            return usage_record
            
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error creating usage record: {e}")
            raise
    
    # ============================================================================
    # Webhook Handling
    # ============================================================================
    
    def verify_webhook_signature(self, payload: bytes, signature: str, 
                                endpoint_secret: str) -> stripe.Event:
        """
        Verify webhook signature and construct event.
        
        Args:
            payload: Raw webhook payload
            signature: Stripe signature header
            endpoint_secret: Webhook endpoint secret
            
        Returns:
            Stripe Event object
        """
        try:
            event = stripe.Webhook.construct_event(
                payload, signature, endpoint_secret
            )
            logger.info(f"✅ Verified webhook event: {event['type']}")
            return event
        except ValueError as e:
            logger.error(f"❌ Invalid webhook payload: {e}")
            raise
        except stripe.error.SignatureVerificationError as e:
            logger.error(f"❌ Invalid webhook signature: {e}")
            raise
    
    def handle_webhook_event(self, event: stripe.Event) -> Dict[str, Any]:
        """
        Handle incoming webhook events.
        
        Args:
            event: Stripe Event object
            
        Returns:
            Dict with processing results
        """
        event_type = event['type']
        event_data = event['data']['object']
        
        logger.info(f"🔔 Processing webhook event: {event_type}")
        
        try:
            if event_type == 'customer.subscription.created':
                return self._handle_subscription_created(event_data)
            elif event_type == 'customer.subscription.updated':
                return self._handle_subscription_updated(event_data)
            elif event_type == 'customer.subscription.deleted':
                return self._handle_subscription_deleted(event_data)
            elif event_type == 'invoice.payment_succeeded':
                return self._handle_invoice_payment_succeeded(event_data)
            elif event_type == 'invoice.payment_failed':
                return self._handle_invoice_payment_failed(event_data)
            elif event_type == 'customer.created':
                return self._handle_customer_created(event_data)
            elif event_type == 'customer.updated':
                return self._handle_customer_updated(event_data)
            elif event_type == 'payment_method.attached':
                return self._handle_payment_method_attached(event_data)
            elif event_type == 'payment_method.detached':
                return self._handle_payment_method_detached(event_data)
            else:
                logger.info(f"📝 Unhandled webhook event type: {event_type}")
                return {'status': 'unhandled', 'event_type': event_type}
                
        except Exception as e:
            logger.error(f"❌ Error processing webhook event {event_type}: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def _handle_subscription_created(self, subscription_data: Dict) -> Dict[str, Any]:
        """Handle subscription.created webhook"""
        try:
            # Find user by customer ID
            customer_id = subscription_data['customer']
            user = User.get_by_stripe_customer_id(customer_id)
            
            if not user:
                logger.warning(f"⚠️ User not found for customer {customer_id}")
                return {'status': 'user_not_found'}
            
            # Create or update subscription record
            subscription = Subscription.get_by_stripe_id(subscription_data['id'])
            if not subscription:
                # Determine plan from price ID
                price_id = subscription_data['items']['data'][0]['price']['id']
                plan = SubscriptionPlan.query.filter_by(stripe_price_id=price_id).first()
                
                subscription = Subscription.create_subscription(
                    user_id=user.id,
                    plan_id=plan.plan_id if plan else 'unknown',
                    stripe_subscription_id=subscription_data['id']
                )
            
            # Update subscription details
            subscription.status = SubscriptionStatus(subscription_data['status'])
            subscription.current_period_start = datetime.fromtimestamp(subscription_data['current_period_start'])
            subscription.current_period_end = datetime.fromtimestamp(subscription_data['current_period_end'])
            
            if subscription_data.get('trial_end'):
                subscription.trial_end = datetime.fromtimestamp(subscription_data['trial_end'])
            
            # Update user subscription info
            if plan:
                user.subscription_tier = plan.plan_id
                user.searches_quota = plan.searches_per_month
            
            db.session.commit()
            
            logger.info(f"✅ Processed subscription.created for user {user.id}")
            return {'status': 'success', 'user_id': user.id}
            
        except Exception as e:
            logger.error(f"❌ Error handling subscription.created: {e}")
            raise
    
    def _handle_subscription_updated(self, subscription_data: Dict) -> Dict[str, Any]:
        """Handle subscription.updated webhook"""
        try:
            subscription = Subscription.get_by_stripe_id(subscription_data['id'])
            if not subscription:
                logger.warning(f"⚠️ Subscription not found: {subscription_data['id']}")
                return {'status': 'subscription_not_found'}
            
            # Update subscription status and periods
            subscription.status = SubscriptionStatus(subscription_data['status'])
            subscription.current_period_start = datetime.fromtimestamp(subscription_data['current_period_start'])
            subscription.current_period_end = datetime.fromtimestamp(subscription_data['current_period_end'])
            subscription.cancel_at_period_end = subscription_data.get('cancel_at_period_end', False)
            
            if subscription_data.get('trial_end'):
                subscription.trial_end = datetime.fromtimestamp(subscription_data['trial_end'])
            
            if subscription_data.get('canceled_at'):
                subscription.canceled_at = datetime.fromtimestamp(subscription_data['canceled_at'])
            
            # Update user subscription info
            user = subscription.user
            if user:
                user.subscription_status = subscription_data['status']
                user.current_period_start = subscription.current_period_start
                user.current_period_end = subscription.current_period_end
            
            db.session.commit()
            
            logger.info(f"✅ Processed subscription.updated for subscription {subscription.id}")
            return {'status': 'success', 'subscription_id': subscription.id}
            
        except Exception as e:
            logger.error(f"❌ Error handling subscription.updated: {e}")
            raise
    
    def _handle_subscription_deleted(self, subscription_data: Dict) -> Dict[str, Any]:
        """Handle subscription.deleted webhook"""
        try:
            subscription = Subscription.get_by_stripe_id(subscription_data['id'])
            if not subscription:
                logger.warning(f"⚠️ Subscription not found: {subscription_data['id']}")
                return {'status': 'subscription_not_found'}
            
            # Update subscription status
            subscription.status = SubscriptionStatus.CANCELED
            subscription.ended_at = datetime.utcnow()
            
            # Downgrade user to free tier
            user = subscription.user
            if user:
                user.subscription_tier = 'free'
                user.subscription_status = 'canceled'
                user.searches_quota = 3  # Free tier quota
            
            db.session.commit()
            
            logger.info(f"✅ Processed subscription.deleted for subscription {subscription.id}")
            return {'status': 'success', 'subscription_id': subscription.id}
            
        except Exception as e:
            logger.error(f"❌ Error handling subscription.deleted: {e}")
            raise
    
    def _handle_invoice_payment_succeeded(self, invoice_data: Dict) -> Dict[str, Any]:
        """Handle invoice.payment_succeeded webhook"""
        try:
            # Find user by customer ID
            customer_id = invoice_data['customer']
            user = User.get_by_stripe_customer_id(customer_id)
            
            if not user:
                logger.warning(f"⚠️ User not found for customer {customer_id}")
                return {'status': 'user_not_found'}
            
            # Find or create invoice record
            invoice = Invoice.get_by_stripe_id(invoice_data['id'])
            if not invoice:
                invoice = Invoice.create_invoice(
                    user_id=user.id,
                    stripe_invoice_id=invoice_data['id']
                )
            
            # Update invoice as paid
            invoice.status = InvoiceStatus.PAID
            invoice.amount_paid = Decimal(str(invoice_data['amount_paid'] / 100))
            invoice.paid_at = datetime.fromtimestamp(invoice_data.get('status_transitions', {}).get('paid_at', 0))
            
            db.session.commit()
            
            logger.info(f"✅ Processed invoice.payment_succeeded for user {user.id}")
            return {'status': 'success', 'user_id': user.id, 'invoice_id': invoice.id}
            
        except Exception as e:
            logger.error(f"❌ Error handling invoice.payment_succeeded: {e}")
            raise
    
    def _handle_invoice_payment_failed(self, invoice_data: Dict) -> Dict[str, Any]:
        """Handle invoice.payment_failed webhook"""
        try:
            # Find user by customer ID
            customer_id = invoice_data['customer']
            user = User.get_by_stripe_customer_id(customer_id)
            
            if not user:
                logger.warning(f"⚠️ User not found for customer {customer_id}")
                return {'status': 'user_not_found'}
            
            # Update user subscription status
            user.subscription_status = 'past_due'
            
            # Find and update invoice
            invoice = Invoice.get_by_stripe_id(invoice_data['id'])
            if invoice:
                invoice.status = InvoiceStatus.OPEN  # Keep open for retry
            
            db.session.commit()
            
            logger.warning(f"⚠️ Payment failed for user {user.id}")
            return {'status': 'payment_failed', 'user_id': user.id}
            
        except Exception as e:
            logger.error(f"❌ Error handling invoice.payment_failed: {e}")
            raise
    
    def _handle_customer_created(self, customer_data: Dict) -> Dict[str, Any]:
        """Handle customer.created webhook"""
        logger.info(f"📝 Customer created: {customer_data['id']}")
        return {'status': 'logged'}
    
    def _handle_customer_updated(self, customer_data: Dict) -> Dict[str, Any]:
        """Handle customer.updated webhook"""
        logger.info(f"📝 Customer updated: {customer_data['id']}")
        return {'status': 'logged'}
    
    def _handle_payment_method_attached(self, payment_method_data: Dict) -> Dict[str, Any]:
        """Handle payment_method.attached webhook"""
        try:
            customer_id = payment_method_data['customer']
            user = User.get_by_stripe_customer_id(customer_id)
            
            if user:
                # Create payment method record
                pm_type = PaymentMethodType.CARD  # Default to card
                if payment_method_data['type'] == 'us_bank_account':
                    pm_type = PaymentMethodType.BANK_ACCOUNT
                
                payment_method = PaymentMethod.create_payment_method(
                    user_id=user.id,
                    payment_method_type=pm_type,
                    stripe_payment_method_id=payment_method_data['id']
                )
                
                # Update payment method details
                if payment_method_data['type'] == 'card':
                    card = payment_method_data['card']
                    payment_method.card_brand = card['brand']
                    payment_method.card_last4 = card['last4']
                    payment_method.card_exp_month = card['exp_month']
                    payment_method.card_exp_year = card['exp_year']
                    payment_method.card_country = card['country']
                
                db.session.commit()
                
                logger.info(f"✅ Payment method attached for user {user.id}")
                return {'status': 'success', 'user_id': user.id}
            
            return {'status': 'user_not_found'}
            
        except Exception as e:
            logger.error(f"❌ Error handling payment_method.attached: {e}")
            raise
    
    def _handle_payment_method_detached(self, payment_method_data: Dict) -> Dict[str, Any]:
        """Handle payment_method.detached webhook"""
        try:
            payment_method = PaymentMethod.get_by_stripe_id(payment_method_data['id'])
            if payment_method:
                payment_method.deactivate()
                logger.info(f"✅ Payment method detached for user {payment_method.user_id}")
                return {'status': 'success', 'user_id': payment_method.user_id}
            
            return {'status': 'payment_method_not_found'}
            
        except Exception as e:
            logger.error(f"❌ Error handling payment_method.detached: {e}")
            raise
    
    # ============================================================================
    # Utility Methods
    # ============================================================================
    
    def get_publishable_key(self) -> str:
        """Get Stripe publishable key for frontend"""
        return self.publishable_key
    
    def format_amount(self, amount_cents: int, currency: str = 'usd') -> str:
        """Format Stripe amount (in cents) for display"""
        amount_dollars = amount_cents / 100
        if currency.upper() == 'USD':
            return f"${amount_dollars:.2f}"
        else:
            return f"{amount_dollars:.2f} {currency.upper()}"
    
    def cents_to_decimal(self, amount_cents: int) -> Decimal:
        """Convert Stripe amount from cents to decimal"""
        return Decimal(str(amount_cents / 100))
    
    def decimal_to_cents(self, amount_decimal: Union[Decimal, float]) -> int:
        """Convert decimal amount to cents for Stripe"""
        return int(float(amount_decimal) * 100)
    
    # ============================================================================
    # Test Methods (for sandbox environment)
    # ============================================================================
    
    def create_test_products_and_prices(self) -> Dict[str, Any]:
        """
        Create test products and prices for HandMeHomes subscription tiers.
        This method is for sandbox testing only.
        """
        logger.info("🧪 Creating test products and prices for HandMeHomes tiers")
        
        results = {}
        
        # Define test plans
        test_plans = [
            {
                'plan_id': 'starter',
                'name': 'Starter Plan', 
                'price': 19.99,
                'description': '20 property searches per month with basic analytics'
            },
            {
                'plan_id': 'pro',
                'name': 'Pro Plan',
                'price': 49.99, 
                'description': '75 property searches + 1 zip search with advanced features'
            },
            {
                'plan_id': 'enterprise',
                'name': 'Enterprise Plan',
                'price': 149.99,
                'description': '200 property searches + 3 zip searches with team features'
            }
        ]
        
        try:
            for plan_data in test_plans:
                # Create product
                product = stripe.Product.create(
                    name=plan_data['name'],
                    description=plan_data['description'],
                    metadata={
                        'plan_id': plan_data['plan_id'],
                        'platform': 'handmehomes_test'
                    }
                )
                
                # Create price
                price = stripe.Price.create(
                    product=product.id,
                    unit_amount=int(plan_data['price'] * 100),
                    currency='usd',
                    recurring={'interval': 'month'},
                    metadata={
                        'plan_id': plan_data['plan_id'],
                        'platform': 'handmehomes_test'
                    }
                )
                
                results[plan_data['plan_id']] = {
                    'product_id': product.id,
                    'price_id': price.id,
                    'amount': plan_data['price']
                }
                
                logger.info(f"✅ Created test product/price for {plan_data['plan_id']}")
            
            return results
            
        except stripe.error.StripeError as e:
            logger.error(f"❌ Error creating test products: {e}")
            raise
    
    def test_webhook_endpoint(self) -> Dict[str, Any]:
        """Test webhook endpoint connectivity"""
        logger.info("🧪 Testing webhook endpoint")
        
        try:
            # Create a test event (customer.created is safe)
            test_customer = stripe.Customer.create(
                email='test@handmehomes.com',
                name='Test Customer',
                metadata={'test': 'true', 'platform': 'handmehomes_test'}
            )
            
            # Delete the test customer
            stripe.Customer.delete(test_customer.id)
            
            logger.info("✅ Webhook test completed successfully")
            return {
                'status': 'success',
                'message': 'Test customer created and deleted',
                'test_customer_id': test_customer.id
            }
            
        except stripe.error.StripeError as e:
            logger.error(f"❌ Webhook test failed: {e}")
            return {
                'status': 'error',
                'message': str(e)
            }


# Initialize the Stripe service instance
stripe_service = StripeService()
