"""
Session Manager for Enhanced Property Scraping

This module manages multiple scraping sessions with rotation and pooling
to improve reliability and avoid rate limiting.
"""

import time
import random
import logging
import requests
from typing import Dict, Any, Optional, List
import threading
from datetime import datetime, timedelta
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

class SessionManager:
    """Manages multiple scraping sessions with rotation and pooling"""
    
    def __init__(self, max_sessions: int = 5):
        self.logger = logging.getLogger(__name__)
        self.max_sessions = max_sessions
        self.sessions = []
        self.current_session_index = 0
        self.session_lock = threading.Lock()
        self.session_cooldowns = {}
        self.user_agents = [
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0"
        ]
        
    def get_session(self) -> requests.Session:
        """Get an available session from the pool"""
        with self.session_lock:
            if not self.sessions:
                self._initialize_sessions()
            
            available_sessions = [
                (i, session) for i, session in enumerate(self.sessions)
                if i not in self.session_cooldowns or 
                datetime.now() > self.session_cooldowns[i]
            ]
            
            if not available_sessions:
                self.logger.warning("All sessions are in cooldown, waiting...")
                time.sleep(5)
                return self.sessions[0]
            
            session_index, session = random.choice(available_sessions)
            self.current_session_index = session_index
            
            return session
    
    def mark_session_cooldown(self, session_index: int, cooldown_seconds: int = 60):
        """Mark a session for cooldown after rate limiting"""
        cooldown_until = datetime.now() + timedelta(seconds=cooldown_seconds)
        self.session_cooldowns[session_index] = cooldown_until
        self.logger.info(f"Session {session_index} marked for cooldown until {cooldown_until}")
    
    def _initialize_sessions(self):
        """Initialize the session pool"""
        for i in range(self.max_sessions):
            session = requests.Session()
            
            session.headers.update({
                "User-Agent": random.choice(self.user_agents),
                "Accept": "application/json, text/plain, */*",
                "Accept-Language": "en-US,en;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive",
                "Cache-Control": "no-cache",
                "Pragma": "no-cache",
                "DNT": "1",
                "Sec-Fetch-Dest": "empty",
                "Sec-Fetch-Mode": "cors",
                "Sec-Fetch-Site": "same-origin"
            })
            
            self.sessions.append(session)
            self.logger.info(f"Initialized session {i} with User-Agent: {session.headers['User-Agent']}")
    
    def rotate_user_agent(self, session: requests.Session):
        """Rotate user agent for a session"""
        new_user_agent = random.choice(self.user_agents)
        session.headers.update({"User-Agent": new_user_agent})
        self.logger.info(f"Rotated User-Agent to: {new_user_agent}")
    
    def get_session_stats(self) -> Dict[str, Any]:
        """Get statistics about session usage"""
        active_sessions = len([
            i for i in range(len(self.sessions))
            if i not in self.session_cooldowns or 
            datetime.now() > self.session_cooldowns[i]
        ])
        
        return {
            "total_sessions": len(self.sessions),
            "active_sessions": active_sessions,
            "sessions_in_cooldown": len(self.sessions) - active_sessions,
            "current_session_index": self.current_session_index
        }


session_manager = SessionManager()
