"""
Infrastructure Integration Layer

Coordinates and initializes all core infrastructure components, providing a unified
interface for the real estate investment analysis application.
"""

import os
import sys
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
import threading
import time

# Import core infrastructure components
from .core.state_manager import state_manager, StateType
from .core.cache_manager import cache_manager, CacheLevel
from .core.logger_factory import logger_factory, get_logger, get_performance_logger, get_error_tracker
from .core.data_persistence import data_persistence_manager, StorageConfig, StorageType
from .core.resilience_manager import resilience_manager, CircuitBreakerConfig, RetryConfig
from .core.performance_monitor import performance_monitor
from .core.service_registry import service_registry

# Import enhanced services
from .enhanced_scraper_service import EnhancedScraperService
from .enhanced_financial_service import EnhancedFinancialService


class InfrastructureManager:
    """
    Manages and coordinates all infrastructure components.
    
    Features:
    - Centralized initialization and configuration
    - Service lifecycle management
    - Health monitoring and reporting
    - Performance optimization
    - Error handling and recovery
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.logger = get_logger("infrastructure_manager")
        self.perf_logger = get_performance_logger("infrastructure_manager")
        self.error_tracker = get_error_tracker("infrastructure_manager")
        
        # Infrastructure components
        self.components = {}
        self.services = {}
        
        # Health monitoring
        self.health_status = {}
        self._health_monitor_thread = None
        self._monitoring = False
        
        self.logger.info("Infrastructure manager initialized")
    
    def initialize(self) -> bool:
        """Initialize all infrastructure components"""
        try:
            self.logger.info("Initializing infrastructure components...")
            
            # Initialize storage backends
            self._initialize_storage()
            
            # Initialize resilience patterns
            self._initialize_resilience()
            
            # Initialize enhanced services
            self._initialize_services()
            
            # Start health monitoring
            self._start_health_monitoring()
            
            self.logger.info("Infrastructure initialization completed successfully")
            return True
            
        except Exception as e:
            self.error_tracker.track_error(e)
            self.logger.error(f"Infrastructure initialization failed: {e}")
            return False
    
    def _initialize_storage(self):
        """Initialize storage backends"""
        try:
            # Add JSON storage for general data
            json_config = StorageConfig(
                storage_type=StorageType.JSON,
                path="data_storage/json",
                backup_enabled=True,
                max_versions=10
            )
            data_persistence_manager.add_storage_backend("json", json_config)
            
            # Add pickle storage for complex objects
            pickle_config = StorageConfig(
                storage_type=StorageType.PICKLE,
                path="data_storage/pickle",
                backup_enabled=True,
                max_versions=5
            )
            data_persistence_manager.add_storage_backend("pickle", pickle_config)
            
            self.logger.info("Storage backends initialized")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize storage: {e}")
            raise
    
    def _initialize_resilience(self):
        """Initialize resilience patterns"""
        try:
            # Circuit breakers for external services
            api_circuit_config = CircuitBreakerConfig(
                failure_threshold=5,
                recovery_timeout=120.0
            )
            resilience_manager.add_circuit_breaker("external_api", api_circuit_config)
            
            # Retry handlers for different operations
            scraping_retry_config = RetryConfig(
                max_attempts=3,
                base_delay=2.0,
                max_delay=30.0,
                exponential_base=2.0,
                jitter=True
            )
            resilience_manager.add_retry_handler("scraping", scraping_retry_config)
            
            calculation_retry_config = RetryConfig(
                max_attempts=2,
                base_delay=1.0,
                max_delay=10.0,
                exponential_base=1.5,
                jitter=True
            )
            resilience_manager.add_retry_handler("calculations", calculation_retry_config)
            
            # Register fallback mechanisms
            self._register_fallbacks()
            
            self.logger.info("Resilience patterns initialized")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize resilience: {e}")
            raise
    
    def _register_fallbacks(self):
        """Register fallback mechanisms"""
        try:
            # Fallback for property scraping
            resilience_manager.register_fallback(
                "property_scraping",
                self._fallback_property_scraping
            )
            
            # Fallback for financial calculations
            resilience_manager.register_fallback(
                "financial_calculations",
                self._fallback_financial_calculations
            )
            
            self.logger.info("Fallback mechanisms registered")
            
        except Exception as e:
            self.logger.error(f"Failed to register fallbacks: {e}")
            raise
    
    def _initialize_services(self):
        """Initialize enhanced services"""
        try:
            # Get enhanced scraper service
            self.services['scraper'] = service_registry.get_service("enhanced_scraper")
            if not self.services['scraper']:
                self.logger.warning("Enhanced scraper service not available")
            
            # Get enhanced financial service
            self.services['financial'] = service_registry.get_service("enhanced_financial")
            if not self.services['financial']:
                self.logger.warning("Enhanced financial service not available")
            
            self.logger.info("Enhanced services initialized")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize services: {e}")
            raise
    
    def _start_health_monitoring(self):
        """Start health monitoring thread"""
        if self._monitoring:
            return
        
        self._monitoring = True
        self._health_monitor_thread = threading.Thread(
            target=self._health_monitor_loop,
            daemon=True
        )
        self._health_monitor_thread.start()
        self.logger.info("Health monitoring started")
    
    def _health_monitor_loop(self):
        """Health monitoring loop"""
        while self._monitoring:
            try:
                self._update_health_status()
                time.sleep(30)  # Check every 30 seconds
            except Exception as e:
                self.logger.error(f"Health monitoring error: {e}")
                time.sleep(30)
    
    def _update_health_status(self):
        """Update health status of all components"""
        try:
            # Check infrastructure components
            self.health_status['state_manager'] = {
                'status': 'healthy',
                'stats': state_manager.get_stats()
            }
            
            self.health_status['cache_manager'] = {
                'status': 'healthy',
                'stats': cache_manager.get_stats()
            }
            
            self.health_status['data_persistence'] = {
                'status': 'healthy',
                'stats': data_persistence_manager.get_storage_stats()
            }
            
            self.health_status['resilience_manager'] = {
                'status': 'healthy',
                'stats': resilience_manager.get_resilience_stats()
            }
            
            self.health_status['performance_monitor'] = {
                'status': 'healthy',
                'stats': performance_monitor.get_performance_summary()
            }
            
            self.health_status['service_registry'] = {
                'status': 'healthy',
                'stats': service_registry.get_registry_stats()
            }
            
            # Check enhanced services
            for service_name, service in self.services.items():
                if hasattr(service, 'health_check'):
                    self.health_status[f'service_{service_name}'] = service.health_check()
                else:
                    self.health_status[f'service_{service_name}'] = {
                        'status': 'unknown',
                        'service': service_name
                    }
            
        except Exception as e:
            self.logger.error(f"Health status update failed: {e}")
    
    def get_health_status(self, component: Optional[str] = None) -> Dict[str, Any]:
        """Get health status of components"""
        if component:
            return self.health_status.get(component, {})
        return self.health_status.copy()
    
    def get_service(self, service_name: str):
        """Get a service instance"""
        return self.services.get(service_name)
    
    def get_infrastructure_stats(self) -> Dict[str, Any]:
        """Get comprehensive infrastructure statistics"""
        return {
            'health_status': self.get_health_status(),
            'performance_summary': performance_monitor.get_performance_summary(),
            'cache_stats': cache_manager.get_stats(),
            'state_stats': state_manager.get_stats(),
            'storage_stats': data_persistence_manager.get_storage_stats(),
            'resilience_stats': resilience_manager.get_resilience_stats(),
            'service_stats': service_registry.get_registry_stats()
        }
    
    def cleanup(self):
        """Cleanup infrastructure resources"""
        try:
            self.logger.info("Cleaning up infrastructure...")
            
            # Stop health monitoring
            self._monitoring = False
            if self._health_monitor_thread:
                self._health_monitor_thread.join(timeout=5.0)
            
            # Clear caches
            cache_manager.clear()
            
            # Clear expired state
            state_manager.clear_expired()
            
            self.logger.info("Infrastructure cleanup completed")
            
        except Exception as e:
            self.logger.error(f"Infrastructure cleanup failed: {e}")
    
    def _fallback_property_scraping(self, address: str, **kwargs) -> Any:
        """Fallback for property scraping"""
        self.logger.warning(f"Using fallback property scraping for {address}")
        
        try:
            # Try basic homeharvest scraper
            # DEPRECATED: Scraping removed for legal compliance
            # from homeharvest import scrape_property
            return pd.DataFrame()  # Empty result - scraping disabled
            # Original call was: scrape_property(location=address, listing_type=kwargs.get('listing_type', 'for_sale'), 
            #                     past_days=kwargs.get('past_days', 365), extra_property_data=kwargs.get('extra_property_data', True))
        except Exception as e:
            self.logger.error(f"Fallback property scraping failed: {e}")
            return None
    
    def _fallback_financial_calculations(self, calculation_type: str, **kwargs) -> Any:
        """Fallback for financial calculations"""
        self.logger.warning(f"Using fallback financial calculation for {calculation_type}")
        
        try:
            # Basic fallback calculations
            if calculation_type == "mortgage":
                principal = kwargs.get('principal', 0)
                rate = kwargs.get('annual_rate', 0) / 100 / 12
                years = kwargs.get('years', 30)
                payments = years * 12
                
                if rate == 0:
                    monthly_payment = principal / payments
                else:
                    monthly_payment = principal * (rate * (1 + rate) ** payments) / ((1 + rate) ** payments - 1)
                
                return {
                    'monthly_payment': round(monthly_payment, 2),
                    'total_payment': round(monthly_payment * payments, 2),
                    'total_interest': round(monthly_payment * payments - principal, 2)
                }
            
            return {}
            
        except Exception as e:
            self.logger.error(f"Fallback financial calculation failed: {e}")
            return {}


# Global infrastructure manager instance
infrastructure_manager = InfrastructureManager()


def initialize_infrastructure(config: Optional[Dict[str, Any]] = None) -> bool:
    """Initialize the infrastructure layer"""
    global infrastructure_manager
    
    if config:
        infrastructure_manager = InfrastructureManager(config)
    
    return infrastructure_manager.initialize()


def get_infrastructure_manager() -> InfrastructureManager:
    """Get the global infrastructure manager instance"""
    return infrastructure_manager


def get_service(service_name: str):
    """Get a service from the infrastructure manager"""
    return infrastructure_manager.get_service(service_name)


def get_health_status(component: Optional[str] = None) -> Dict[str, Any]:
    """Get health status from the infrastructure manager"""
    return infrastructure_manager.get_health_status(component)


def get_infrastructure_stats() -> Dict[str, Any]:
    """Get infrastructure statistics"""
    return infrastructure_manager.get_infrastructure_stats()


# Initialize infrastructure on module import
try:
    initialize_infrastructure()
except Exception as e:
    print(f"Warning: Failed to initialize infrastructure: {e}") 