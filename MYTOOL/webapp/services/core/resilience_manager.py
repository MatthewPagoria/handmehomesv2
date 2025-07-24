"""
Resilience Manager

Provides circuit breakers, retry logic, fallback mechanisms, and graceful degradation
for the real estate investment analysis pipeline.
"""

import time
import threading
import random
from typing import Any, Callable, Optional, Dict, List, Union
from dataclasses import dataclass
from enum import Enum
import logging
from functools import wraps
import asyncio


class CircuitState(Enum):
    """Circuit breaker states"""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if service recovered


@dataclass
class CircuitBreakerConfig:
    """Configuration for circuit breaker"""
    failure_threshold: int = 5
    recovery_timeout: float = 60.0  # seconds
    expected_exception: type = Exception
    monitor_interval: float = 10.0  # seconds


@dataclass
class RetryConfig:
    """Configuration for retry logic"""
    max_attempts: int = 3
    base_delay: float = 1.0  # seconds
    max_delay: float = 60.0  # seconds
    exponential_base: float = 2.0
    jitter: bool = True
    retry_on_exceptions: tuple = (Exception,)


class CircuitBreaker:
    """Circuit breaker pattern implementation"""
    
    def __init__(self, name: str, config: CircuitBreakerConfig):
        self.name = name
        self.config = config
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.last_failure_time = None
        self.logger = logging.getLogger(__name__)
        self._lock = threading.RLock()
    
    def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with circuit breaker protection"""
        with self._lock:
            if self.state == CircuitState.OPEN:
                if self._should_attempt_reset():
                    self.state = CircuitState.HALF_OPEN
                    self.logger.info(f"Circuit breaker {self.name} moved to HALF_OPEN")
                else:
                    raise Exception(f"Circuit breaker {self.name} is OPEN")
            
            try:
                result = func(*args, **kwargs)
                self._on_success()
                return result
                
            except self.config.expected_exception as e:
                self._on_failure()
                raise
    
    def _on_success(self):
        """Handle successful execution"""
        with self._lock:
            if self.state == CircuitState.HALF_OPEN:
                self.state = CircuitState.CLOSED
                self.logger.info(f"Circuit breaker {self.name} moved to CLOSED")
            
            self.failure_count = 0
            self.last_failure_time = None
    
    def _on_failure(self):
        """Handle failed execution"""
        with self._lock:
            self.failure_count += 1
            self.last_failure_time = time.time()
            
            if self.failure_count >= self.config.failure_threshold:
                self.state = CircuitState.OPEN
                self.logger.warning(f"Circuit breaker {self.name} moved to OPEN")
    
    def _should_attempt_reset(self) -> bool:
        """Check if circuit breaker should attempt reset"""
        if not self.last_failure_time:
            return True
        
        return time.time() - self.last_failure_time >= self.config.recovery_timeout
    
    def get_state(self) -> Dict[str, Any]:
        """Get circuit breaker state"""
        return {
            'name': self.name,
            'state': self.state.value,
            'failure_count': self.failure_count,
            'last_failure_time': self.last_failure_time,
            'config': {
                'failure_threshold': self.config.failure_threshold,
                'recovery_timeout': self.config.recovery_timeout
            }
        }


class RetryHandler:
    """Retry logic with exponential backoff and jitter"""
    
    def __init__(self, config: RetryConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
    
    def call(self, func: Callable, *args, **kwargs) -> Any:
        """Execute function with retry logic"""
        last_exception = None
        
        for attempt in range(self.config.max_attempts):
            try:
                return func(*args, **kwargs)
                
            except self.config.retry_on_exceptions as e:
                last_exception = e
                
                if attempt == self.config.max_attempts - 1:
                    self.logger.error(f"Max retry attempts reached for {func.__name__}")
                    raise
                
                delay = self._calculate_delay(attempt)
                self.logger.warning(f"Retry attempt {attempt + 1}/{self.config.max_attempts} "
                                  f"for {func.__name__} after {delay:.2f}s")
                
                time.sleep(delay)
        
        raise last_exception
    
    def _calculate_delay(self, attempt: int) -> float:
        """Calculate delay for retry attempt"""
        delay = self.config.base_delay * (self.config.exponential_base ** attempt)
        delay = min(delay, self.config.max_delay)
        
        if self.config.jitter:
            delay *= (0.5 + random.random() * 0.5)  # Add 50% jitter
        
        return delay


class FallbackHandler:
    """Fallback mechanism for graceful degradation"""
    
    def __init__(self):
        self.fallbacks: Dict[str, Callable] = {}
        self.logger = logging.getLogger(__name__)
    
    def register_fallback(self, operation: str, fallback_func: Callable):
        """Register a fallback function for an operation"""
        self.fallbacks[operation] = fallback_func
        self.logger.debug(f"Registered fallback for operation: {operation}")
    
    def execute_with_fallback(self, operation: str, primary_func: Callable,
                            *args, **kwargs) -> Any:
        """Execute primary function with fallback"""
        try:
            return primary_func(*args, **kwargs)
            
        except Exception as e:
            self.logger.warning(f"Primary operation {operation} failed: {e}")
            
            if operation in self.fallbacks:
                try:
                    self.logger.info(f"Using fallback for operation: {operation}")
                    return self.fallbacks[operation](*args, **kwargs)
                except Exception as fallback_error:
                    self.logger.error(f"Fallback for {operation} also failed: {fallback_error}")
                    raise fallback_error
            else:
                self.logger.error(f"No fallback registered for operation: {operation}")
                raise


class ResilienceManager:
    """
    Manages resilience patterns across the application.
    
    Features:
    - Circuit breakers for external service calls
    - Retry logic with exponential backoff
    - Fallback mechanisms for graceful degradation
    - Health checks and monitoring
    - Performance degradation handling
    """
    
    def __init__(self):
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.retry_handlers: Dict[str, RetryHandler] = {}
        self.fallback_handler = FallbackHandler()
        self.logger = logging.getLogger(__name__)
        
        # Health check results
        self.health_status: Dict[str, Dict[str, Any]] = {}
        self._health_lock = threading.RLock()
    
    def add_circuit_breaker(self, name: str, config: CircuitBreakerConfig):
        """Add a circuit breaker"""
        self.circuit_breakers[name] = CircuitBreaker(name, config)
        self.logger.info(f"Added circuit breaker: {name}")
    
    def add_retry_handler(self, name: str, config: RetryConfig):
        """Add a retry handler"""
        self.retry_handlers[name] = RetryHandler(config)
        self.logger.info(f"Added retry handler: {name}")
    
    def register_fallback(self, operation: str, fallback_func: Callable):
        """Register a fallback function"""
        self.fallback_handler.register_fallback(operation, fallback_func)
    
    def execute_with_resilience(self, operation: str, func: Callable,
                               circuit_breaker: Optional[str] = None,
                               retry_handler: Optional[str] = None,
                               *args, **kwargs) -> Any:
        """Execute function with resilience patterns"""
        
        # Apply retry logic if specified
        if retry_handler and retry_handler in self.retry_handlers:
            func = lambda: self.retry_handlers[retry_handler].call(func, *args, **kwargs)
            args = ()
            kwargs = {}
        
        # Apply circuit breaker if specified
        if circuit_breaker and circuit_breaker in self.circuit_breakers:
            return self.circuit_breakers[circuit_breaker].call(func, *args, **kwargs)
        
        # Apply fallback if available
        return self.fallback_handler.execute_with_fallback(operation, func, *args, **kwargs)
    
    def update_health_status(self, service: str, status: Dict[str, Any]):
        """Update health status for a service"""
        with self._health_lock:
            self.health_status[service] = {
                **status,
                'last_updated': time.time()
            }
    
    def get_health_status(self, service: Optional[str] = None) -> Dict[str, Any]:
        """Get health status"""
        with self._health_lock:
            if service:
                return self.health_status.get(service, {})
            return self.health_status.copy()
    
    def get_circuit_breaker_status(self) -> Dict[str, Any]:
        """Get status of all circuit breakers"""
        return {
            name: cb.get_state() for name, cb in self.circuit_breakers.items()
        }
    
    def reset_circuit_breaker(self, name: str) -> bool:
        """Manually reset a circuit breaker"""
        if name in self.circuit_breakers:
            with self.circuit_breakers[name]._lock:
                self.circuit_breakers[name].state = CircuitState.CLOSED
                self.circuit_breakers[name].failure_count = 0
                self.circuit_breakers[name].last_failure_time = None
            
            self.logger.info(f"Manually reset circuit breaker: {name}")
            return True
        
        return False
    
    def get_resilience_stats(self) -> Dict[str, Any]:
        """Get comprehensive resilience statistics"""
        return {
            'circuit_breakers': {
                name: cb.get_state() for name, cb in self.circuit_breakers.items()
            },
            'retry_handlers': {
                name: {
                    'max_attempts': handler.config.max_attempts,
                    'base_delay': handler.config.base_delay
                } for name, handler in self.retry_handlers.items()
            },
            'fallbacks': list(self.fallback_handler.fallbacks.keys()),
            'health_status': self.get_health_status()
        }


# Global resilience manager instance
resilience_manager = ResilienceManager()


def resilient(operation: str, circuit_breaker: Optional[str] = None,
              retry_handler: Optional[str] = None):
    """
    Decorator for applying resilience patterns to functions
    
    Args:
        operation: Operation name for fallback lookup
        circuit_breaker: Circuit breaker name to use
        retry_handler: Retry handler name to use
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            return resilience_manager.execute_with_resilience(
                operation, func, circuit_breaker, retry_handler, *args, **kwargs
            )
        return wrapper
    return decorator


def circuit_breaker(name: str, config: Optional[CircuitBreakerConfig] = None):
    """Decorator for circuit breaker pattern"""
    if config is None:
        config = CircuitBreakerConfig()
    
    def decorator(func):
        resilience_manager.add_circuit_breaker(name, config)
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            return resilience_manager.circuit_breakers[name].call(func, *args, **kwargs)
        
        return wrapper
    return decorator


def retry(config: Optional[RetryConfig] = None):
    """Decorator for retry logic"""
    if config is None:
        config = RetryConfig()
    
    def decorator(func):
        handler = RetryHandler(config)
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            return handler.call(func, *args, **kwargs)
        
        return wrapper
    return decorator 