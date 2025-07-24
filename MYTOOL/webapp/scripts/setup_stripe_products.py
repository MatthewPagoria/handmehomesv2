#!/usr/bin/env python3
"""
HandMeHomes Stripe Product Setup Script
=====================================

This script creates Stripe products and price objects for all HandMeHomes
subscription tiers. Run this once to set up your Stripe account with the
correct product catalog.

Usage:
    python setup_stripe_products.py
    
Environment Variables Required:
    STRIPE_SECRET_KEY - Your Stripe secret key (sk_test_... or sk_live_...)
    STRIPE_PUBLISHABLE_KEY - Your Stripe publishable key (pk_test_... or pk_live_...)
"""

import os
import sys
import json
from datetime import datetime
from pathlib import Path

# Add the parent directory to the path to import our services
sys.path.append(str(Path(__file__).parent.parent))

from services.stripe_service import HandMeHomesStripeService, get_stripe_service
from services.subscription_models import get_subscription_manager

def main():
    """Main function to setup Stripe products"""
    
    print("🏠 HandMeHomes Stripe Product Setup")
    print("=" * 50)
    
    # Check environment variables
    stripe_secret_key = os.getenv('STRIPE_SECRET_KEY')
    stripe_publishable_key = os.getenv('STRIPE_PUBLISHABLE_KEY')
    
    if not stripe_secret_key:
        print("❌ ERROR: STRIPE_SECRET_KEY environment variable is required")
        print("   Please set your Stripe secret key in your environment or .env file")
        sys.exit(1)
    
    if not stripe_publishable_key:
        print("❌ ERROR: STRIPE_PUBLISHABLE_KEY environment variable is required")
        print("   Please set your Stripe publishable key in your environment or .env file")
        sys.exit(1)
    
    # Determine if we're in test mode
    test_mode = stripe_secret_key.startswith('sk_test_')
    mode_text = "TEST" if test_mode else "LIVE"
    
    print(f"🔧 Mode: {mode_text}")
    print(f"📧 Setting up products for HandMeHomes...")
    print()
    
    # Warning for live mode
    if not test_mode:
        print("⚠️  WARNING: You are running in LIVE mode!")
        print("   This will create real products in your Stripe account.")
        confirmation = input("   Are you sure you want to continue? (type 'yes' to confirm): ")
        if confirmation.lower() != 'yes':
            print("   Setup cancelled.")
            sys.exit(0)
        print()
    
    try:
        # Initialize Stripe service
        stripe_service = HandMeHomesStripeService(stripe_secret_key)
        
        print("✅ Connected to Stripe successfully")
        print()
        
        # Get subscription tiers
        tiers = stripe_service.get_subscription_tiers()
        
        print(f"📦 Creating products for {len(tiers)} subscription tiers...")
        print()
        
        # Create products and prices
        created_products = stripe_service.create_stripe_products()
        
        print("✅ Products created successfully!")
        print()
        
        # Display created products
        print("📋 Created Products:")
        print("-" * 50)
        
        for tier_id, product_info in created_products.items():
            tier = tiers[tier_id]
            print(f"🏷️  {tier.name}")
            print(f"   Price: ${tier.price}/month")
            print(f"   Searches: {tier.searches_per_month} per month")
            print(f"   Product ID: {product_info['product_id']}")
            print(f"   Price ID: {product_info['price_id']}")
            print(f"   Features: {', '.join(tier.features)}")
            print()
        
        # Save product configuration
        config_file = Path(__file__).parent.parent / "config" / "stripe_products.json"
        config_file.parent.mkdir(exist_ok=True)
        
        config_data = {
            'created_at': datetime.utcnow().isoformat(),
            'mode': mode_text,
            'products': created_products,
            'tiers': {
                tier_id: {
                    'name': tier.name,
                    'price': float(tier.price),
                    'searches_per_month': tier.searches_per_month,
                    'features': tier.features,
                    'description': tier.description,
                    'stripe_product_id': tier.stripe_product_id,
                    'stripe_price_id': tier.stripe_price_id
                }
                for tier_id, tier in tiers.items()
                if tier.stripe_product_id  # Only include paid tiers
            }
        }
        
        with open(config_file, 'w') as f:
            json.dump(config_data, f, indent=2)
        
        print(f"💾 Product configuration saved to: {config_file}")
        print()
        
        # Display next steps
        print("🚀 Next Steps:")
        print("-" * 50)
        print("1. Test the products in your Stripe Dashboard:")
        if test_mode:
            print("   https://dashboard.stripe.com/test/products")
        else:
            print("   https://dashboard.stripe.com/products")
        print()
        print("2. Set up webhooks for your application:")
        print("   - Go to Stripe Dashboard → Developers → Webhooks")
        print("   - Add endpoint: https://handmehomes.com/api/stripe/webhook")
        print("   - Select these events:")
        print("     • customer.subscription.created")
        print("     • customer.subscription.updated")
        print("     • customer.subscription.deleted")
        print("     • invoice.payment_succeeded")
        print("     • invoice.payment_failed")
        print("     • checkout.session.completed")
        print()
        print("3. Update your environment variables:")
        print("   Add the webhook signing secret to your .env file:")
        print("   STRIPE_WEBHOOK_SECRET=whsec_...")
        print()
        print("4. Test the subscription flow:")
        print("   - Use test card: 4242 4242 4242 4242")
        print("   - Test failed payment: 4000 0000 0000 9995")
        print("   - Test 3D Secure: 4000 0025 0000 3155")
        print()
        print("✅ Stripe setup complete! Your HandMeHomes platform is ready for subscriptions.")
        
    except Exception as e:
        print(f"❌ ERROR: {e}")
        print()
        print("Common issues:")
        print("- Check your Stripe API keys are correct")
        print("- Ensure you have the right permissions in Stripe")
        print("- Verify your internet connection")
        print("- Check if products with similar names already exist")
        sys.exit(1)

def cleanup_products():
    """Clean up test products (use with caution)"""
    print("🧹 Cleaning up Stripe products...")
    print("⚠️  This will DELETE all HandMeHomes products from Stripe!")
    
    confirmation = input("Are you sure? This cannot be undone (type 'DELETE' to confirm): ")
    if confirmation != 'DELETE':
        print("Cleanup cancelled.")
        return
    
    try:
        stripe_service = HandMeHomesStripeService()
        
        # Load existing products
        config_file = Path(__file__).parent.parent / "config" / "stripe_products.json"
        if config_file.exists():
            with open(config_file, 'r') as f:
                config_data = json.load(f)
            
            products = config_data.get('products', {})
            
            for tier_id, product_info in products.items():
                product_id = product_info['product_id']
                try:
                    # Archive the product (can't delete products with prices)
                    import stripe
                    stripe.Product.modify(product_id, active=False)
                    print(f"✅ Archived product: {product_id}")
                except Exception as e:
                    print(f"❌ Failed to archive product {product_id}: {e}")
            
            # Remove config file
            config_file.unlink()
            print("✅ Cleanup complete!")
        else:
            print("❌ No products configuration found")
            
    except Exception as e:
        print(f"❌ Cleanup failed: {e}")

if __name__ == "__main__":
    # Check command line arguments
    if len(sys.argv) > 1 and sys.argv[1] == "--cleanup":
        cleanup_products()
    else:
        main() 