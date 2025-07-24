"""
Controllers package for HomeHarvest application

This package contains modular route handlers organized by functionality:
- main: Main application routes (index, property analysis)
- api: API endpoints for property data and updates
- system: System health and monitoring endpoints
"""

from .main import main_bp
from .api import api_bp
from .system import system_bp

__all__ = [
    'main_bp',
    'api_bp', 
    'system_bp'
] 