"""
HandMeHomes Subscription Models
==============================

Database models for the subscription system.
Uses configuration-based approach for initial deployment.
"""

# For now, use a simple configuration-based approach
# This allows the subscription system to work without requiring
# full database migrations initially

class SimpleDB:
    """Simple database placeholder that doesn't require SQLAlchemy setup"""
    def __init__(self):
        pass
    
    def create_all(self):
        pass

# Simple database instance 
db = SimpleDB()

# Configuration-based models will be used instead of full ORM
# This allows immediate functionality while the full database
# models can be added later

__all__ = ['db'] 