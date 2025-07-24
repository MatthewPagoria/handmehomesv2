"""
This script installs the email_validator package which is required for form validation.
Run this script if you encounter the error: "Exception: Install 'email_validator' for email validation support."
"""

import subprocess
import sys

def install_email_validator():
    """Install email_validator package"""
    print("Installing email_validator package...")
    
    try:
        # Install email_validator using pip
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'email_validator==2.0.0'])
        print("email_validator installed successfully!")
    except subprocess.CalledProcessError as e:
        print(f"Error installing email_validator: {e}")
        sys.exit(1)

if __name__ == "__main__":
    install_email_validator()