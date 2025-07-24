#!/usr/bin/env python3
"""
Test script to verify Stripe import and basic functionality
"""

import sys
import os

print("🔍 Testing Stripe Import...")
print("=" * 50)

# Test basic import
try:
    import stripe
    print("✅ Stripe import successful")
    print(f"📦 Stripe version: {stripe.__version__}")
    print(f"📦 Stripe module path: {stripe.__file__}")
except ImportError as e:
    print(f"❌ Stripe import failed: {e}")
    sys.exit(1)

# Test if stripe object is not None
if stripe is None:
    print("❌ Stripe module is None")
    sys.exit(1)
else:
    print("✅ Stripe module is not None")

# Test basic stripe functionality
try:
    # Test if we can access stripe.checkout
    checkout_module = stripe.checkout
    print("✅ stripe.checkout accessible")
    
    # Test if we can access stripe.checkout.Session
    session_class = stripe.checkout.Session
    print("✅ stripe.checkout.Session accessible")
    
    # Test if we can access stripe.Customer
    customer_class = stripe.Customer
    print("✅ stripe.Customer accessible")
    
    # Test if we can access stripe.Subscription
    subscription_class = stripe.Subscription
    print("✅ stripe.Subscription accessible")
    
except AttributeError as e:
    print(f"❌ Stripe attribute access failed: {e}")
    sys.exit(1)

# Test environment variables
print("\n🔧 Environment Variables:")
stripe_key = os.getenv('STRIPE_SECRET_KEY')
if stripe_key:
    print(f"✅ STRIPE_SECRET_KEY: {stripe_key[:8]}...")
else:
    print("⚠️ STRIPE_SECRET_KEY not set")

stripe_publishable = os.getenv('STRIPE_PUBLISHABLE_KEY')
if stripe_publishable:
    print(f"✅ STRIPE_PUBLISHABLE_KEY: {stripe_publishable[:8]}...")
else:
    print("⚠️ STRIPE_PUBLISHABLE_KEY not set")

stripe_webhook = os.getenv('STRIPE_WEBHOOK_SECRET')
if stripe_webhook:
    print(f"✅ STRIPE_WEBHOOK_SECRET: {stripe_webhook[:8]}...")
else:
    print("⚠️ STRIPE_WEBHOOK_SECRET not set")

print("\n✅ Stripe import test completed successfully!") 