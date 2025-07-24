import os
import sys
from app import app, db
from models import User

def init_db():
    """Initialize the database and create tables"""
    with app.app_context():
        # Create tables
        db.create_all()
        print("Database tables created.")
        
        # Check if admin user exists
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            # Create admin user
            admin = User(
                username='admin',
                email='admin@example.com',
                first_name='Admin',
                last_name='User',
                search_count=0,
                search_cap=1000
            )
            admin.set_password('admin123')  # Set a default password
            db.session.add(admin)
            db.session.commit()
            print("Admin user created.")
        else:
            print("Admin user already exists.")
        
        # Check if Matt's user exists
        matt_user = User.query.filter_by(email='matt_pagoria1@baylor.edu').first()
        if not matt_user:
            matt_user = User(
                username='matt_pagoria',
                email='matt_pagoria1@baylor.edu',
                first_name='Matt',
                last_name='Pagoria',
                search_count=0,
                search_cap=1000
            )
            matt_user.set_password('Gunner$001')  # Set a default password
            db.session.add(matt_user)
            db.session.commit()
            print("Matt's user created.")
        else:
            print("Matt's user already exists.")
        
        print("Database initialization complete.")
        
        from user_accounts_manager import FileBasedUserManager
        file_manager = FileBasedUserManager()
        all_users = User.query.all()
        file_manager.sync_from_database(all_users)

if __name__ == '__main__':
    init_db()
