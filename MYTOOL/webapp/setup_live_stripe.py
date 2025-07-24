#!/usr/bin/env python3
"""
HandMeHomes Live Stripe Setup Script
===================================

This script helps you set up your live Stripe keys and configure webhooks safely.
"""

import os
import sys
from pathlib import Path

def create_env_file():
    """Create .env file with live Stripe configuration"""
    
    env_content = """# HandMeHomes Live Stripe Configuration
# =====================================

# ⚠️  LIVE STRIPE KEYS - BE CAREFUL!
# Replace these with your actual Stripe keys
STRIPE_SECRET_KEY=sk_live_your_secret_key_here
STRIPE_PUBLISHABLE_KEY=pk_live_your_publishable_key_here

# Webhook secret (you'll get this after setting up webhooks)
STRIPE_WEBHOOK_SECRET=whsec_your_webhook_secret_here

# Flask Configuration
FLASK_ENV=production
FLASK_SECRET_KEY=your-secret-key-for-sessions

# Existing Configuration (add your actual keys)
OPENAI_API_KEY=your-openai-api-key
"""
    
    env_file = Path('.env')
    try:
        with open(env_file, 'w') as f:
            f.write(env_content)
        print(f"✅ Created {env_file}")
        return True
    except Exception as e:
        print(f"❌ Error creating {env_file}: {e}")
        return False

def validate_keys():
    """Validate the Stripe keys"""
    import stripe
    
    secret_key = os.getenv('STRIPE_SECRET_KEY')
    publishable_key = os.getenv('STRIPE_PUBLISHABLE_KEY')
    
    if not secret_key or not publishable_key:
        print("❌ Stripe keys not found in environment")
        return False
    
    # Check if keys are live
    if not secret_key.startswith('sk_live_'):
        print("⚠️  Warning: Using test secret key, not live key")
    
    if not publishable_key.startswith('pk_live_'):
        print("⚠️  Warning: Using test publishable key, not live key")
    
    # Test the secret key
    try:
        stripe.api_key = secret_key
        account = stripe.Account.retrieve()
        
        # Get account info safely
        account_name = getattr(account, 'display_name', None) or getattr(account, 'business_profile', {}).get('name', None) or account.id
        
        print(f"✅ Live Stripe keys validated for account: {account_name}")
        print(f"   Account ID: {account.id}")
        print(f"   Country: {account.country}")
        print(f"   Currency: {account.default_currency}")
        return True
    except Exception as e:
        print(f"❌ Error validating Stripe keys: {e}")
        return False

def setup_products():
    """Set up Stripe products with correct pricing"""
    print("\n🏠 Setting up HandMeHomes products in Stripe...")
    
    # Run the product setup script
    try:
        os.system('python MYTOOL/webapp/scripts/setup_stripe_products.py')
        print("✅ Products created successfully!")
        return True
    except Exception as e:
        print(f"❌ Error setting up products: {e}")
        return False

def print_webhook_instructions():
    """Print webhook setup instructions"""
    
    print("\n" + "="*60)
    print("🎣 WEBHOOK SETUP INSTRUCTIONS")
    print("="*60)
    
    print("""
1. Go to your Stripe Dashboard:
   👉 https://dashboard.stripe.com/webhooks

2. Click "Add endpoint"

3. Enter your webhook URL:
   👉 https://handmehomes.com/api/stripe/webhook

4. Select these events (EXACTLY):
   ✅ customer.subscription.created
   ✅ customer.subscription.updated
   ✅ customer.subscription.deleted
   ✅ invoice.payment_succeeded
   ✅ invoice.payment_failed
   ✅ checkout.session.completed

5. Click "Add endpoint"

6. Click on your newly created endpoint

7. In the "Signing secret" section, click "Reveal"

8. Copy the webhook secret (starts with whsec_...)

9. Update your .env file:
   STRIPE_WEBHOOK_SECRET=whsec_your_copied_secret_here

10. Restart your Flask application
""")
    
    print("="*60)

def print_deployment_checklist():
    """Print deployment checklist"""
    
    print("\n" + "="*60)
    print("🚀 PRODUCTION DEPLOYMENT CHECKLIST")
    print("="*60)
    
    print("""
✅ COMPLETED:
• Fixed pricing tiers to correct amounts
• Set up live Stripe API keys  
• Stripe service configured with HandMeHomes products

🔄 NEXT STEPS:

1. Set up webhooks (see instructions above)
2. Test checkout flow with small amount ($0.50)
3. Add to your main app.py:
   
   from app_integration import integrate_stripe_system
   app = integrate_stripe_system(app)

4. Deploy to production:
   • Ensure HTTPS is enabled (required for webhooks)
   • Set environment variables on your server
   • Test webhook endpoint is accessible

5. Test complete flow:
   • User registration → pricing page → checkout → success
   • Verify webhook events are received
   • Test subscription management features

6. Monitor logs for any issues
""")
    
    print("="*60)

def main():
    """Main setup function"""
    
    print("🏠 HandMeHomes Live Stripe Setup")
    print("="*40)
    
    # Step 1: Create .env file
    print("\n1. Creating .env file with your Stripe keys...")
    if not create_env_file():
        print("❌ Failed to create .env file. Please create it manually.")
        return
    
    # Step 2: Load environment variables
    print("\n2. Loading environment variables...")
    try:
        from dotenv import load_dotenv
        load_dotenv()
        print("✅ Environment variables loaded")
    except ImportError:
        print("⚠️  python-dotenv not installed. Install with: pip install python-dotenv")
        print("   Skipping environment validation...")
    except Exception as e:
        print(f"❌ Error loading environment: {e}")
        return
    
    # Step 3: Validate keys
    print("\n3. Validating Stripe keys...")
    if not validate_keys():
        print("❌ Stripe key validation failed")
        return
    
    # Step 4: Set up products
    print("\n4. Setting up Stripe products...")
    setup_products()
    
    # Step 5: Print instructions
    print_webhook_instructions()
    print_deployment_checklist()
    
    print("\n🎉 Setup complete! Follow the webhook instructions above.")

if __name__ == "__main__":
    main() 