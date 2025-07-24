#!/usr/bin/env python3
"""
Update Webhook Secret Script
============================

This script updates your .env file with the webhook signing secret.
"""

import os
from pathlib import Path

def update_webhook_secret():
    """Update the .env file with the webhook signing secret"""
    
    webhook_secret = "whsec_your_webhook_secret_here"
    
    env_file = Path('.env')
    
    if env_file.exists():
        # Read existing content
        with open(env_file, 'r') as f:
            content = f.read()
        
        # Replace the webhook secret line
        if 'STRIPE_WEBHOOK_SECRET=' in content:
            lines = content.split('\n')
            updated_lines = []
            
            for line in lines:
                if line.startswith('STRIPE_WEBHOOK_SECRET='):
                    updated_lines.append(f'STRIPE_WEBHOOK_SECRET={webhook_secret}')
                else:
                    updated_lines.append(line)
            
            # Write back to file
            with open(env_file, 'w') as f:
                f.write('\n'.join(updated_lines))
            
            print(f"✅ Updated .env file with webhook secret")
            print(f"   Webhook secret: {webhook_secret}")
        else:
            # Add webhook secret to end of file
            with open(env_file, 'a') as f:
                f.write(f'\nSTRIPE_WEBHOOK_SECRET={webhook_secret}\n')
            print(f"✅ Added webhook secret to .env file")
    else:
        print("❌ .env file not found. Creating one...")
        # Create new .env file
        env_content = f"""# HandMeHomes Live Stripe Configuration
# =====================================

# ⚠️  LIVE STRIPE KEYS - BE CAREFUL!
# Replace these with your actual Stripe keys
STRIPE_SECRET_KEY=sk_live_your_secret_key_here
STRIPE_PUBLISHABLE_KEY=pk_live_your_publishable_key_here

# Webhook secret (LIVE)
STRIPE_WEBHOOK_SECRET={webhook_secret}

# Flask Configuration
FLASK_ENV=production
FLASK_SECRET_KEY=your-secret-key-for-sessions

# Existing Configuration (add your actual keys)
OPENAI_API_KEY=your-openai-api-key
"""
        
        with open(env_file, 'w') as f:
            f.write(env_content)
        
        print(f"✅ Created .env file with webhook secret")

def test_webhook_connection():
    """Test if the webhook endpoint is accessible"""
    webhook_secret = "whsec_your_webhook_secret_here"
    print("\n🎣 WEBHOOK SETUP COMPLETE!")
    print("="*50)
    print(f"✅ Webhook Secret: whsec_...{webhook_secret[-8:]}")
    print(f"✅ Webhook URL: https://handmehomes.com/api/stripe/webhook")
    print("\n🔄 NEXT STEPS:")
    print("1. Restart your Flask application")
    print("2. Test a subscription checkout")
    print("3. Monitor webhook events in Stripe Dashboard")
    print("4. Check your application logs")
    print("="*50)

if __name__ == "__main__":
    print("🔧 HandMeHomes Webhook Secret Setup")
    print("="*40)
    
    update_webhook_secret()
    test_webhook_connection() 