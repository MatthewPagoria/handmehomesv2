"""
HandMeHomes - Quick Stripe Integration Guide
===========================================

Add these lines to your main app.py file to enable Stripe subscriptions:
"""

# 1. ADD THESE IMPORTS TO YOUR app.py:
from app_integration import integrate_stripe_system

# 2. ADD THIS AFTER CREATING YOUR FLASK APP:
# app = Flask(__name__)
# ... your existing config ...

# THEN ADD THIS LINE:
app = integrate_stripe_system(app)

# 3. MAKE SURE YOUR .env FILE IS LOADED:
from dotenv import load_dotenv
load_dotenv()

# That's it! Your Stripe system is now fully integrated.

"""
EXAMPLE COMPLETE app.py INTEGRATION:
"""

example_app_py = '''
from flask import Flask
from dotenv import load_dotenv
from app_integration import integrate_stripe_system

# Load environment variables
load_dotenv()

# Create Flask app
app = Flask(__name__)
app.secret_key = 'your-secret-key'

# Your existing routes
@app.route('/')
def index():
    return render_template('index.html')

# ... your other routes ...

# INTEGRATE STRIPE SYSTEM (ADD THIS LINE)
app = integrate_stripe_system(app)

if __name__ == '__main__':
    app.run(debug=True)
'''

print("✅ Integration Guide Ready!")
print("📁 File: quick_integration_guide.py")
print("🔗 Just add one line to your app.py:")
print("   app = integrate_stripe_system(app)") 