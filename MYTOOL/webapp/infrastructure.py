"""
Infrastructure module for Real Estate Investment Analyzer

This module provides core infrastructure services including caching,
performance monitoring, and optimization utilities.
"""

import time
import logging
from functools import wraps
from typing import Dict, Any, Optional, Callable
from datetime import datetime, timedelta


class SimpleCache:
    """Simple in-memory cache implementation"""
    
    def __init__(self):
        self._cache = {}
        self._timestamps = {}
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if key in self._cache:
            timestamp, ttl = self._timestamps.get(key, (0, 0))
            if ttl == 0 or time.time() - timestamp < ttl:
                return self._cache[key]
            else:
                del self._cache[key]
                del self._timestamps[key]
        return None
    
    def set(self, key: str, value: Any, ttl: int = 0) -> None:
        """Set value in cache with optional TTL"""
        self._cache[key] = value
        self._timestamps[key] = (time.time(), ttl)
    
    def delete(self, key: str) -> None:
        """Delete key from cache"""
        if key in self._cache:
            del self._cache[key]
        if key in self._timestamps:
            del self._timestamps[key]
    
    def clear(self) -> None:
        """Clear all cache entries"""
        self._cache.clear()
        self._timestamps.clear()
    
    def size(self) -> int:
        """Get cache size"""
        return len(self._cache)


class PerformanceMonitor:
    """Performance monitoring utilities"""
    
    def __init__(self):
        self.metrics = {}
        self.logger = logging.getLogger(__name__)
    
    def record_metric(self, name: str, value: float, tags: Dict[str, str] = None):
        """Record a performance metric"""
        if name not in self.metrics:
            self.metrics[name] = []
        
        metric_entry = {
            'value': value,
            'timestamp': time.time(),
            'tags': tags or {}
        }
        self.metrics[name].append(metric_entry)
        
        if len(self.metrics[name]) > 1000:
            self.metrics[name] = self.metrics[name][-1000:]
    
    def get_metrics(self, name: str) -> list:
        """Get metrics for a given name"""
        return self.metrics.get(name, [])
    
    def get_average(self, name: str, window_seconds: int = 300) -> Optional[float]:
        """Get average metric value over time window"""
        metrics = self.get_metrics(name)
        if not metrics:
            return None
        
        cutoff_time = time.time() - window_seconds
        recent_metrics = [m for m in metrics if m['timestamp'] > cutoff_time]
        
        if not recent_metrics:
            return None
        
        return sum(m['value'] for m in recent_metrics) / len(recent_metrics)


class RateLimiter:
    """Simple rate limiting implementation"""
    
    def __init__(self):
        self._requests = {}
    
    def is_allowed(self, key: str, limit: int, window: int) -> bool:
        """Check if request is allowed under rate limit"""
        now = time.time()
        
        if key not in self._requests:
            self._requests[key] = []
        
        cutoff = now - window
        self._requests[key] = [req_time for req_time in self._requests[key] if req_time > cutoff]
        
        if len(self._requests[key]) < limit:
            self._requests[key].append(now)
            return True
        
        return False


cache = SimpleCache()
performance_monitor = PerformanceMonitor()
rate_limiter = RateLimiter()


def cached(ttl: int = 300):
    """Decorator for caching function results"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            cache_key = f"{func.__name__}:{hash(str(args) + str(sorted(kwargs.items())))}"
            
            result = cache.get(cache_key)
            if result is not None:
                return result
            
            result = func(*args, **kwargs)
            cache.set(cache_key, result, ttl)
            return result
        
        return wrapper
    return decorator


def measure_performance(name: str = None):
    """Decorator for measuring function performance"""
    def decorator(func: Callable) -> Callable:
        metric_name = name or f"{func.__module__}.{func.__name__}"
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                execution_time = time.time() - start_time
                performance_monitor.record_metric(metric_name, execution_time)
                
                if execution_time > 5.0:
                    logging.warning(f"Slow execution: {metric_name} took {execution_time:.2f}s")
        
        return wrapper
    return decorator


def init_infrastructure(app=None):
    """Initialize infrastructure services"""
    if app:
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        @app.route('/api/infrastructure/health')
        def infrastructure_health():
            return {
                'status': 'healthy',
                'cache_size': cache.size(),
                'metrics_count': len(performance_monitor.metrics),
                'timestamp': datetime.now().isoformat()
            }
        
        @app.route('/api/infrastructure/metrics')
        def infrastructure_metrics():
            return {
                'metrics': {
                    name: performance_monitor.get_average(name)
                    for name in performance_monitor.metrics.keys()
                }
            }
    
    return {
        'cache': cache,
        'performance_monitor': performance_monitor,
        'rate_limiter': rate_limiter
    }
