import logging
from datetime import datetime, timedelta
from database_user_service import DatabaseUserManager

class UserService:
    def __init__(self, user_manager: DatabaseUserManager):
        self.user_manager = user_manager
        self.logger = logging.getLogger(__name__)

    def get_users_paginated(self, page=1, per_page=10):
        """
        Retrieves a paginated list of users.
        """
        try:
            all_users = self.user_manager.get_all_users()
            total = len(all_users)
            start = (page - 1) * per_page
            end = start + per_page
            paginated_users = all_users[start:end]

            users_data = []
            for user in paginated_users:
                # Check if this is a hardcoded admin email
                is_hardcoded_admin = user.email in ['matt_pagoria1@baylor.edu']
                
                users_data.append({
                    'id': user.email,
                    'username': user.username,
                    'email': user.email,
                    'first_name': getattr(user, 'first_name', ''),
                    'last_name': getattr(user, 'last_name', ''),
                    'last_seen': getattr(user, 'last_login', None),
                    'is_verified': getattr(user, 'email_verified', False),
                    'is_admin': user.is_admin or is_hardcoded_admin,
                    'is_hardcoded_admin': is_hardcoded_admin,  # Add flag for frontend
                    'search_count': getattr(user, 'search_count', 0),
                    'search_cap': getattr(user, 'search_cap', 0),
                    'zip_search_count': getattr(user, 'zip_search_count', 0),
                    'zip_search_cap': getattr(user, 'zip_search_cap', None),
                    'subscription_tier': getattr(user, 'subscription_tier', None),
                    'created_at': getattr(user, 'created_at', None)
                })

            pages = (total + per_page - 1) // per_page
            
            return {
                'users': users_data,
                'total': total,
                'pages': pages,
                'current_page': page,
                'has_next': page < pages,
                'has_prev': page > 1
            }
        except Exception as e:
            self.logger.error(f"Error getting paginated users: {e}")
            return None

    def update_user(self, user_email, update_data):
        """
        Updates a user's data.
        """
        try:
            self.user_manager.update_user(user_email, **update_data)
            return True, "User updated successfully"
        except Exception as e:
            self.logger.error(f"Error updating user {user_email}: {e}")
            return False, str(e)

    def get_analytics(self, days=30):
        """
        Retrieves user analytics, including timeseries data for charts.
        """
        try:
            all_users = self.user_manager.get_all_users()
            total_users = len(all_users)
            verified_users = sum(1 for user in all_users if getattr(user, 'email_verified', False))
            admin_users = sum(1 for user in all_users if user.is_admin or user.is_specific_admin())

            # Generate signup trends
            today = datetime.utcnow().date()
            date_range = [today - timedelta(days=i) for i in range(days)]
            
            signups_by_day = {day: 0 for day in date_range}
            for user in all_users:
                created_at_str = getattr(user, 'created_at', None)
                if created_at_str:
                    try:
                        created_date = datetime.fromisoformat(created_at_str).date()
                        if created_date in signups_by_day:
                            signups_by_day[created_date] += 1
                    except (ValueError, TypeError):
                        pass
            
            signup_trends = sorted([{"date": day.isoformat(), "count": count} for day, count in signups_by_day.items()], key=lambda x: x['date'])

            # Placeholder for daily active users and visits
            daily_users = [{"date": day.isoformat(), "count": 0} for day in date_range]
            daily_visits = [{"date": day.isoformat(), "count": 0} for day in date_range]


            return {
                'totals': {
                    'total_users': total_users,
                    'verified_users': verified_users,
                    'admin_users': admin_users,
                },
                'signup_trends': signup_trends,
                'daily_users': daily_users,
                'daily_visits': daily_visits
            }
        except Exception as e:
            self.logger.error(f"Error getting analytics: {e}")
            return None

    def reset_search_count(self, user_email):
        """
        Resets the search count for a user (both regular and ZIP searches).
        """
        try:
            self.user_manager.reset_search_count(user_email)
            self.user_manager.reset_zip_search_count(user_email)
            return True, "Search counts reset successfully (including ZIP searches)"
        except Exception as e:
            self.logger.error(f"Error resetting search counts for {user_email}: {e}")
            return False, str(e)

    def get_user(self, user_email):
        """
        Retrieves a single user by email.
        """
        try:
            return self.user_manager.get_user(user_email)
        except Exception as e:
            self.logger.error(f"Error getting user {user_email}: {e}")
            return None 

    def get_all_users(self):
        """
        Retrieves all users.
        """
        try:
            return self.user_manager.get_all_users()
        except Exception as e:
            self.logger.error(f"Error getting all users: {e}")
            return [] 