#!/usr/bin/env python3
"""
Create Stripe Products for HandMeHomes
=====================================

This script creates the Stripe products and prices for HandMeHomes
with the correct pricing tiers.
"""

import stripe
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set up Stripe
stripe.api_key = os.getenv('STRIPE_SECRET_KEY')

def create_products():
    """Create Stripe products and prices"""
    
    print("🏠 Creating HandMeHomes products in Stripe...")
    
    # Product configurations
    products = [
        {
            'id': 'starter',
            'name': 'HandMeHomes Starter',
            'description': 'Great for individual investors analyzing multiple properties',
            'price': 1999,  # $19.99 in cents
            'currency': 'usd',
            'interval': 'month',
            'features': [
                '20 property searches per month',
                'Cash flow analysis',
                'Investment metrics (DSCR, ROI)',
                '5-year projections',
                'Expense breakdown'
            ]
        },
        {
            'id': 'pro',
            'name': 'HandMeHomes Pro',
            'description': 'Perfect for serious investors and small teams',
            'price': 4999,  # $49.99 in cents
            'currency': 'usd',
            'interval': 'month',
            'features': [
                '75 property searches per month',
                '5 ZIP code searches per month',
                'Everything in Starter',
                'AI-powered insights',
                '30-year projections',
                'Sensitivity analysis',
                'Market comparisons',
                'PDF export',
                'Up to 3 team members'
            ]
        },
        {
            'id': 'enterprise',
            'name': 'HandMeHomes Enterprise',
            'description': 'Built for real estate professionals and large teams',
            'price': 14999,  # $149.99 in cents
            'currency': 'usd',
            'interval': 'month',
            'features': [
                '200 property searches per month',
                '12 ZIP code searches per month',
                'Everything in Pro',
                'Team management',
                'API access',
                'White-label reports',
                'Priority support',
                'Custom integrations',
                'Up to 10 team members'
            ]
        }
    ]
    
    created_products = {}
    
    for product_config in products:
        print(f"\n📦 Creating {product_config['name']}...")
        
        try:
            # Create product
            product = stripe.Product.create(
                name=product_config['name'],
                description=product_config['description'],
                metadata={
                    'tier': product_config['id'],
                    'app': 'handmehomes',
                    'features': ', '.join(product_config['features'])
                }
            )
            
            # Create price
            price = stripe.Price.create(
                unit_amount=product_config['price'],
                currency=product_config['currency'],
                recurring={'interval': product_config['interval']},
                product=product.id,
                metadata={
                    'tier': product_config['id'],
                    'app': 'handmehomes'
                }
            )
            
            created_products[product_config['id']] = {
                'product_id': product.id,
                'price_id': price.id,
                'name': product_config['name'],
                'amount': product_config['price'] / 100
            }
            
            print(f"✅ Product created: {product.id}")
            print(f"✅ Price created: {price.id}")
            print(f"   Amount: ${product_config['price'] / 100:.2f}/{product_config['interval']}")
            
        except Exception as e:
            print(f"❌ Error creating {product_config['name']}: {e}")
    
    return created_products

def print_summary(products):
    """Print summary of created products"""
    
    print("\n" + "="*60)
    print("🎉 STRIPE PRODUCTS CREATED SUCCESSFULLY!")
    print("="*60)
    
    for tier, details in products.items():
        print(f"\n{tier.upper()} TIER:")
        print(f"  Product ID: {details['product_id']}")
        print(f"  Price ID: {details['price_id']}")
        print(f"  Amount: ${details['amount']:.2f}/month")
    
    print("\n" + "="*60)
    print("🔗 NEXT STEPS:")
    print("="*60)
    print("1. Your Stripe products are now created!")
    print("2. Set up webhooks (see setup instructions)")
    print("3. Test the checkout flow")
    print("4. Deploy to production")
    print("="*60)

def main():
    """Main function"""
    
    print("🚀 HandMeHomes Stripe Product Setup")
    print("="*40)
    
    # Validate API key
    if not stripe.api_key:
        print("❌ STRIPE_SECRET_KEY not found in environment variables")
        print("   Make sure you have a .env file with your Stripe keys")
        return
    
    if not stripe.api_key.startswith('sk_live_'):
        print("⚠️  WARNING: Using test keys, not live keys")
    
    # Create products
    products = create_products()
    
    if products:
        print_summary(products)
    else:
        print("❌ No products were created")

if __name__ == "__main__":
    main() 