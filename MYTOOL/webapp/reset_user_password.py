#!/usr/bin/env python3
"""
Password Reset Utility for HandMeHomes
=====================================

This script allows you to reset user passwords in the JSON file
"""

import json
import os
import sys
from werkzeug.security import generate_password_hash, check_password_hash
import getpass

def load_users():
    """Load users from JSON file"""
    json_file = os.path.join(os.path.dirname(__file__), 'user_accounts.json')
    if not os.path.exists(json_file):
        print(f"❌ JSON file not found: {json_file}")
        return None
        
    with open(json_file, 'r') as f:
        return json.load(f)

def save_users(users_data):
    """Save users back to JSON file"""
    json_file = os.path.join(os.path.dirname(__file__), 'user_accounts.json')
    with open(json_file, 'w') as f:
        json.dump(users_data, f, indent=2)

def reset_password(email, new_password):
    """Reset a user's password"""
    try:
        users_data = load_users()
        if users_data is None:
            return False
            
        if email not in users_data:
            print(f"❌ User {email} not found")
            return False
        
        # Generate new password hash
        new_hash = generate_password_hash(new_password)
        
        # Update user data
        users_data[email]['password_hash'] = new_hash
        
        # Save back to file
        save_users(users_data)
        
        print(f"✅ Password reset successfully for {email}")
        return True
        
    except Exception as e:
        print(f"❌ Error resetting password: {e}")
        return False

def verify_password(email, password):
    """Verify a user's password"""
    try:
        users_data = load_users()
        if users_data is None:
            return False
            
        if email not in users_data:
            print(f"❌ User {email} not found")
            return False
        
        password_hash = users_data[email]['password_hash']
        result = check_password_hash(password_hash, password)
        
        if result:
            print(f"✅ Password is correct for {email}")
        else:
            print(f"❌ Password is incorrect for {email}")
        
        return result
        
    except Exception as e:
        print(f"❌ Error verifying password: {e}")
        return False

def list_users():
    """List all users in the system"""
    try:
        users_data = load_users()
        if users_data is None:
            return
            
        print("📋 Users in system:")
        for email, user_data in users_data.items():
            name = f"{user_data.get('first_name', '')} {user_data.get('last_name', '')}".strip()
            is_admin = user_data.get('is_admin', False)
            admin_text = " (Admin)" if is_admin else ""
            print(f"  - {email} - {name}{admin_text}")
            
    except Exception as e:
        print(f"❌ Error listing users: {e}")

def main():
    """Main function"""
    print("🔧 HandMeHomes Password Reset Utility")
    print("=" * 40)
    
    while True:
        print("\nOptions:")
        print("1. List all users")
        print("2. Verify password")
        print("3. Reset password")
        print("4. Exit")
        
        choice = input("\nEnter your choice (1-4): ").strip()
        
        if choice == '1':
            list_users()
        elif choice == '2':
            email = input("Enter email: ").strip()
            password = getpass.getpass("Enter password to verify: ")
            verify_password(email, password)
        elif choice == '3':
            email = input("Enter email: ").strip()
            new_password = getpass.getpass("Enter new password: ")
            confirm_password = getpass.getpass("Confirm new password: ")
            
            if new_password != confirm_password:
                print("❌ Passwords don't match!")
                continue
            
            if len(new_password) < 6:
                print("❌ Password must be at least 6 characters long!")
                continue
            
            reset_password(email, new_password)
        elif choice == '4':
            print("👋 Goodbye!")
            break
        else:
            print("❌ Invalid choice. Please try again.")

if __name__ == "__main__":
    main() 