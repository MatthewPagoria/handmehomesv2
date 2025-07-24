"""
HandMeHomes Stripe Integration Service
===================================

Complete Stripe integration for subscription management, payment processing,
and customer portal functionality.
"""

import os
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from decimal import Decimal
from flask import current_app, url_for
from dataclasses import dataclass
from enum import Enum

import stripe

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

@dataclass
class SubscriptionTier:
    """Subscription tier configuration"""
    id: str
    name: str
    price: Decimal
    currency: str
    interval: str  # 'month' or 'year'
    searches_per_month: int
    features: List[str]
    description: str
    stripe_price_id: Optional[str] = None
    stripe_product_id: Optional[str] = None
    popular: bool = False

class HandMeHomesStripeService:
    """
    Comprehensive Stripe service for HandMeHomes platform
    
    Handles:
    - Subscription management
    - Payment processing
    - Customer portal
    - Webhooks
    - Billing cycles
    """
    
    def __init__(self, api_key: str = None, webhook_secret: str = None):
        """Initialize Stripe service with API credentials"""
        self.api_key = api_key or os.getenv('STRIPE_SECRET_KEY')
        self.webhook_secret = webhook_secret or os.getenv('STRIPE_WEBHOOK_SECRET')
        self.publishable_key = os.getenv('STRIPE_PUBLISHABLE_KEY')
        
        if not self.api_key:
            raise ValueError("Stripe API key is required")
        
        stripe.api_key = self.api_key
        
        # Define HandMeHomes subscription tiers with LIVE STRIPE PRICE IDs
        self.subscription_tiers = {
            'free': SubscriptionTier(
                id='free',
                name='Free',
                price=Decimal('0.00'),
                currency='usd',
                interval='month',
                searches_per_month=3,
                features=['basic_property_info', 'basic_rent_estimate', 'property_photos'],
                description='Perfect for getting started with property analysis',
                popular=False,
                stripe_price_id=None  # No Stripe price for free tier
            ),
            'starter': SubscriptionTier(
                id='starter',
                name='Starter',
                price=Decimal('19.99'),
                currency='usd',
                interval='month',
                searches_per_month=20,
                features=[
                    'basic_property_info',
                    'basic_rent_estimate',
                    'property_photos',
                    'cash_flow_analysis',
                    'basic_projections_5yr',
                    'expense_breakdown',
                    'investment_metrics'
                ],
                description='Great for individual investors analyzing multiple properties',
                popular=False,
                stripe_price_id='price_1Rk91mE6JxaUBI3epwt28Cmc'  # LIVE STRIPE PRICE ID
            ),
            'pro': SubscriptionTier(
                id='pro',
                name='Pro',
                price=Decimal('49.99'),
                currency='usd',
                interval='month',
                searches_per_month=75,
                features=[
                    'basic_property_info',
                    'basic_rent_estimate',
                    'property_photos',
                    'cash_flow_analysis',
                    'basic_projections_5yr',
                    'expense_breakdown',
                    'investment_metrics',
                    'ai_insights',
                    'advanced_projections_30yr',
                    'sensitivity_analysis',
                    'market_comparisons',
                    'detailed_reports',
                    'export_pdf'
                ],
                description='Perfect for serious investors and small teams',
                popular=True,
                stripe_price_id='price_1Rk91nE6JxaUBI3eHNbEJGkm'  # LIVE STRIPE PRICE ID
            ),
            'enterprise': SubscriptionTier(
                id='enterprise',
                name='Enterprise',
                price=Decimal('149.99'),
                currency='usd',
                interval='month',
                searches_per_month=200,
                features=[
                    'basic_property_info',
                    'basic_rent_estimate',
                    'property_photos',
                    'cash_flow_analysis',
                    'basic_projections_5yr',
                    'expense_breakdown',
                    'investment_metrics',
                    'ai_insights',
                    'advanced_projections_30yr',
                    'sensitivity_analysis',
                    'market_comparisons',
                    'detailed_reports',
                    'export_pdf',
                    'team_management',
                    'api_access',
                    'white_label_reports',
                    'priority_support',
                    'custom_integrations'
                ],
                description='Built for real estate professionals and large teams',
                popular=False,
                stripe_price_id='price_1Rk91oE6JxaUBI3e5n8mgtWv'  # LIVE STRIPE PRICE ID
            )
        }
        
        logger.info("HandMeHomes Stripe service initialized successfully")
    
    # ============================================================================
    # Product and Price Management
    # ============================================================================
    
    def create_stripe_products(self) -> Dict[str, Dict[str, str]]:
        """Create Stripe products and prices for all subscription tiers"""
        created_products = {}
        
        for tier_id, tier in self.subscription_tiers.items():
            if tier.price == Decimal('0.00'):  # Skip free tier
                continue
                
            try:
                # Create product
                product = stripe.Product.create(
                    name=f"HandMeHomes {tier.name}",
                    description=tier.description,
                    images=["https://handmehomes.com/static/img/logo.png"],  # Update with your logo
                    metadata={
                        'tier_id': tier_id,
                        'searches_per_month': tier.searches_per_month,
                        'features': ','.join(tier.features)
                    }
                )
                
                # Create price
                price = stripe.Price.create(
                    unit_amount=int(tier.price * 100),  # Convert to cents
                    currency=tier.currency,
                    recurring={'interval': tier.interval},
                    product=product.id,
                    metadata={
                        'tier_id': tier_id,
                        'tier_name': tier.name
                    }
                )
                
                # Update tier with Stripe IDs
                tier.stripe_product_id = product.id
                tier.stripe_price_id = price.id
                
                created_products[tier_id] = {
                    'product_id': product.id,
                    'price_id': price.id,
                    'price_amount': float(tier.price),
                    'tier_name': tier.name
                }
                
                logger.info(f"Created Stripe product for {tier.name}: {product.id}")
                
            except stripe.error.StripeError as e:
                logger.error(f"Failed to create Stripe product for {tier.name}: {e}")
                raise
        
        return created_products
    
    def get_subscription_tiers(self) -> Dict[str, SubscriptionTier]:
        """Get all subscription tiers"""
        return self.subscription_tiers
    
    def get_tier_by_id(self, tier_id: str) -> Optional[SubscriptionTier]:
        """Get subscription tier by ID"""
        return self.subscription_tiers.get(tier_id)
    
    # ============================================================================
    # Customer Management
    # ============================================================================
    
    def create_customer(self, email: str, name: str = None, metadata: Dict[str, Any] = None) -> stripe.Customer:
        """Create a new Stripe customer"""
        try:
            customer_data = {
                'email': email,
                'metadata': metadata or {}
            }
            
            if name:
                customer_data['name'] = name
            
            customer = stripe.Customer.create(**customer_data)
            logger.info(f"Created Stripe customer: {customer.id} for {email}")
            return customer
            
        except stripe.error.StripeError as e:
            logger.error(f"Failed to create Stripe customer for {email}: {e}")
            raise
    
    def get_customer(self, customer_id: str) -> Optional[stripe.Customer]:
        """Get customer by ID"""
        try:
            return stripe.Customer.retrieve(customer_id)
        except stripe.error.StripeError as e:
            logger.error(f"Failed to retrieve customer {customer_id}: {e}")
            return None
    
    def find_customer_by_email(self, email: str) -> Optional[stripe.Customer]:
        """Find customer by email address"""
        try:
            customers = stripe.Customer.list(email=email, limit=1)
            return customers.data[0] if customers.data else None
        except stripe.error.StripeError as e:
            logger.error(f"Failed to find customer by email {email}: {e}")
            return None
    
    # ============================================================================
    # Checkout Session Management
    # ============================================================================
    
    def create_checkout_session(
        self,
        tier_id: str,
        customer_email: str,
        success_url: str,
        cancel_url: str,
        customer_id: str = None,
        trial_period_days: int = None
    ) -> stripe.checkout.Session:
        """Create a Stripe Checkout Session for subscription"""
        
        tier = self.get_tier_by_id(tier_id)
        if not tier or not tier.stripe_price_id:
            raise ValueError(f"Invalid tier ID or missing Stripe price ID: {tier_id}")
        
        try:
            session_data = {
                'mode': 'subscription',
                'payment_method_types': ['card'],
                'line_items': [{
                    'price': tier.stripe_price_id,
                    'quantity': 1,
                }],
                'success_url': success_url,
                'cancel_url': cancel_url,
                'metadata': {
                    'tier_id': tier_id,
                    'tier_name': tier.name,
                    'platform': 'handmehomes'
                }
            }
            
            # Set customer information (but don't use customer_creation in subscription mode)
            if customer_id:
                session_data['customer'] = customer_id
            else:
                session_data['customer_email'] = customer_email
            
            if trial_period_days:
                session_data['subscription_data'] = {
                    'trial_period_days': trial_period_days
                }
            
            session = stripe.checkout.Session.create(**session_data)
            logger.info(f"Created checkout session: {session.id} for tier {tier_id}")
            return session
            
        except stripe.error.StripeError as e:
            logger.error(f"Failed to create checkout session for tier {tier_id}: {e}")
            raise
    
    # ============================================================================
    # Subscription Management
    # ============================================================================
    
    def get_subscription(self, subscription_id: str) -> Optional[stripe.Subscription]:
        """Get subscription by ID"""
        try:
            return stripe.Subscription.retrieve(subscription_id)
        except stripe.error.StripeError as e:
            logger.error(f"Failed to retrieve subscription {subscription_id}: {e}")
            return None
    
    def get_customer_subscriptions(self, customer_id: str) -> List[stripe.Subscription]:
        """Get all subscriptions for a customer"""
        try:
            subscriptions = stripe.Subscription.list(
                customer=customer_id,
                status='all',
                limit=100
            )
            return subscriptions.data
        except stripe.error.StripeError as e:
            logger.error(f"Failed to get subscriptions for customer {customer_id}: {e}")
            return []
    
    def cancel_subscription(self, subscription_id: str, at_period_end: bool = True) -> stripe.Subscription:
        """Cancel a subscription"""
        try:
            if at_period_end:
                subscription = stripe.Subscription.modify(
                    subscription_id,
                    cancel_at_period_end=True,
                    metadata={'cancelled_by': 'customer'}
                )
            else:
                subscription = stripe.Subscription.delete(
                    subscription_id,
                    metadata={'cancelled_by': 'customer'}
                )
            
            logger.info(f"Cancelled subscription: {subscription_id}")
            return subscription
            
        except stripe.error.StripeError as e:
            logger.error(f"Failed to cancel subscription {subscription_id}: {e}")
            raise
    
    def reactivate_subscription(self, subscription_id: str) -> stripe.Subscription:
        """Reactivate a cancelled subscription"""
        try:
            subscription = stripe.Subscription.modify(
                subscription_id,
                cancel_at_period_end=False,
                metadata={'reactivated_by': 'customer'}
            )
            
            logger.info(f"Reactivated subscription: {subscription_id}")
            return subscription
            
        except stripe.error.StripeError as e:
            logger.error(f"Failed to reactivate subscription {subscription_id}: {e}")
            raise
    
    def update_subscription_tier(self, subscription_id: str, new_tier_id: str) -> stripe.Subscription:
        """Update subscription to a different tier"""
        new_tier = self.get_tier_by_id(new_tier_id)
        if not new_tier or not new_tier.stripe_price_id:
            raise ValueError(f"Invalid tier ID: {new_tier_id}")
        
        try:
            subscription = stripe.Subscription.retrieve(subscription_id)
            
            # Update the subscription
            updated_subscription = stripe.Subscription.modify(
                subscription_id,
                items=[{
                    'id': subscription['items']['data'][0]['id'],
                    'price': new_tier.stripe_price_id,
                }],
                proration_behavior='create_prorations',
                metadata={
                    'tier_id': new_tier_id,
                    'tier_name': new_tier.name,
                    'upgraded_at': datetime.utcnow().isoformat()
                }
            )
            
            logger.info(f"Updated subscription {subscription_id} to tier {new_tier_id}")
            return updated_subscription
            
        except stripe.error.StripeError as e:
            logger.error(f"Failed to update subscription {subscription_id} to tier {new_tier_id}: {e}")
            raise
    
    # ============================================================================
    # Customer Portal
    # ============================================================================
    
    def create_customer_portal_session(self, customer_id: str, return_url: str) -> stripe.billing_portal.Session:
        """Create a customer portal session for subscription management"""
        try:
            session = stripe.billing_portal.Session.create(
                customer=customer_id,
                return_url=return_url,
            )
            
            logger.info(f"Created customer portal session for customer: {customer_id}")
            return session
            
        except stripe.error.StripeError as e:
            logger.error(f"Failed to create customer portal session for {customer_id}: {e}")
            raise
    
    # ============================================================================
    # Webhook Handling
    # ============================================================================
    
    def construct_webhook_event(self, payload: str, signature: str) -> stripe.Event:
        """Construct and verify webhook event"""
        try:
            event = stripe.Webhook.construct_event(
                payload, signature, self.webhook_secret
            )
            logger.info(f"Webhook event constructed: {event['type']}")
            return event
        except ValueError as e:
            logger.error(f"Invalid webhook payload: {e}")
            raise
        except stripe.error.SignatureVerificationError as e:
            logger.error(f"Invalid webhook signature: {e}")
            raise
    
    def handle_webhook_event(self, event: stripe.Event) -> Dict[str, Any]:
        """Handle different types of webhook events"""
        event_type = event['type']
        event_data = event['data']['object']
        
        logger.info(f"Handling webhook event: {event_type}")
        
        handlers = {
            'customer.subscription.created': self._handle_subscription_created,
            'customer.subscription.updated': self._handle_subscription_updated,
            'customer.subscription.deleted': self._handle_subscription_deleted,
            'invoice.payment_succeeded': self._handle_payment_succeeded,
            'invoice.payment_failed': self._handle_payment_failed,
            'checkout.session.completed': self._handle_checkout_completed,
        }
        
        handler = handlers.get(event_type)
        if handler:
            return handler(event_data)
        else:
            logger.warning(f"Unhandled webhook event type: {event_type}")
            return {'status': 'ignored', 'event_type': event_type}
    
    def _handle_subscription_created(self, subscription_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle subscription created event"""
        subscription_id = subscription_data['id']
        customer_id = subscription_data['customer']
        
        logger.info(f"Subscription created: {subscription_id} for customer: {customer_id}")
        
        # You'll integrate this with your user management system
        return {
            'status': 'processed',
            'action': 'subscription_created',
            'subscription_id': subscription_id,
            'customer_id': customer_id
        }
    
    def _handle_subscription_updated(self, subscription_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle subscription updated event"""
        subscription_id = subscription_data['id']
        status = subscription_data['status']
        
        logger.info(f"Subscription updated: {subscription_id}, status: {status}")
        
        return {
            'status': 'processed',
            'action': 'subscription_updated',
            'subscription_id': subscription_id,
            'subscription_status': status
        }
    
    def _handle_subscription_deleted(self, subscription_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle subscription deleted event"""
        subscription_id = subscription_data['id']
        
        logger.info(f"Subscription deleted: {subscription_id}")
        
        return {
            'status': 'processed',
            'action': 'subscription_deleted',
            'subscription_id': subscription_id
        }
    
    def _handle_payment_succeeded(self, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle successful payment event"""
        invoice_id = invoice_data['id']
        subscription_id = invoice_data.get('subscription')
        
        logger.info(f"Payment succeeded: {invoice_id} for subscription: {subscription_id}")
        
        return {
            'status': 'processed',
            'action': 'payment_succeeded',
            'invoice_id': invoice_id,
            'subscription_id': subscription_id
        }
    
    def _handle_payment_failed(self, invoice_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle failed payment event"""
        invoice_id = invoice_data['id']
        subscription_id = invoice_data.get('subscription')
        
        logger.warning(f"Payment failed: {invoice_id} for subscription: {subscription_id}")
        
        return {
            'status': 'processed',
            'action': 'payment_failed',
            'invoice_id': invoice_id,
            'subscription_id': subscription_id
        }
    
    def _handle_checkout_completed(self, session_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle checkout session completed event"""
        session_id = session_data['id']
        customer_id = session_data['customer']
        subscription_id = session_data.get('subscription')
        
        logger.info(f"Checkout completed: {session_id} for customer: {customer_id}")
        
        return {
            'status': 'processed',
            'action': 'checkout_completed',
            'session_id': session_id,
            'customer_id': customer_id,
            'subscription_id': subscription_id
        }
    
    def retrieve_checkout_session(self, session_id: str) -> Optional[stripe.checkout.Session]:
        """Retrieve a checkout session by ID"""
        try:
            session = stripe.checkout.Session.retrieve(session_id)
            logger.info(f"Retrieved checkout session: {session_id}")
            return session
        except stripe.error.StripeError as e:
            logger.error(f"Failed to retrieve checkout session {session_id}: {e}")
            return None
    
    # ============================================================================
    # Utility Methods
    # ============================================================================
    
    def get_subscription_tier_from_price_id(self, price_id: str) -> Optional[SubscriptionTier]:
        """Get subscription tier from Stripe price ID"""
        for tier in self.subscription_tiers.values():
            if tier.stripe_price_id == price_id:
                return tier
        return None
    
    def format_price(self, amount: Decimal, currency: str = 'usd') -> str:
        """Format price for display"""
        if currency.lower() == 'usd':
            return f"${amount:.2f}"
        else:
            return f"{amount:.2f} {currency.upper()}"
    
    def calculate_proration_amount(self, current_tier_id: str, new_tier_id: str, days_remaining: int) -> Decimal:
        """Calculate proration amount for tier changes"""
        current_tier = self.get_tier_by_id(current_tier_id)
        new_tier = self.get_tier_by_id(new_tier_id)
        
        if not current_tier or not new_tier:
            return Decimal('0.00')
        
        # Calculate daily rates
        current_daily_rate = current_tier.price / 30  # Assuming 30 days per month
        new_daily_rate = new_tier.price / 30
        
        # Calculate proration
        current_unused = current_daily_rate * days_remaining
        new_prorated = new_daily_rate * days_remaining
        
        return new_prorated - current_unused


# Global instance
stripe_service = None

def get_stripe_service() -> HandMeHomesStripeService:
    """Get global Stripe service instance"""
    global stripe_service
    if stripe_service is None:
        stripe_service = HandMeHomesStripeService()
    return stripe_service

def init_stripe_service(api_key: str = None, webhook_secret: str = None) -> HandMeHomesStripeService:
    """Initialize global Stripe service instance"""
    global stripe_service
    stripe_service = HandMeHomesStripeService(api_key, webhook_secret)
    return stripe_service 