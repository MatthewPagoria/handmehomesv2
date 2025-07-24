"""
Infrastructure Services

This module provides caching, performance monitoring, and other infrastructure
services to optimize the application performance.
"""

import time
import functools
import logging
from typing import Dict, Any, Optional, Callable
from datetime import datetime, timedelta
import json
import hashlib


class SimpleCache:
    """Simple in-memory cache with TTL support"""
    
    def __init__(self):
        self._cache = {}
        self._expiry = {}
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if key in self._cache:
            if key in self._expiry and datetime.now() > self._expiry[key]:
                del self._cache[key]
                del self._expiry[key]
                return None
            return self._cache[key]
        return None
    
    def set(self, key: str, value: Any, ttl: int = 3600) -> None:
        """Set value in cache with TTL in seconds"""
        self._cache[key] = value
        if ttl > 0:
            self._expiry[key] = datetime.now() + timedelta(seconds=ttl)
    
    def delete(self, key: str) -> bool:
        """Delete key from cache"""
        if key in self._cache:
            del self._cache[key]
            if key in self._expiry:
                del self._expiry[key]
            return True
        return False
    
    def clear(self) -> None:
        """Clear all cache entries"""
        self._cache.clear()
        self._expiry.clear()
    
    def size(self) -> int:
        """Get cache size"""
        return len(self._cache)


cache = SimpleCache()


def cached(expiry: int = 3600, key_func: Optional[Callable] = None):
    """
    Decorator for caching function results
    
    Args:
        expiry: Cache expiry time in seconds
        key_func: Optional function to generate cache key
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if key_func:
                cache_key = key_func(*args, **kwargs)
            else:
                key_data = {
                    'func': func.__name__,
                    'args': args,
                    'kwargs': kwargs
                }
                key_str = json.dumps(key_data, sort_keys=True, default=str)
                cache_key = hashlib.md5(key_str.encode()).hexdigest()
            
            result = cache.get(cache_key)
            if result is not None:
                return result
            
            result = func(*args, **kwargs)
            cache.set(cache_key, result, expiry)
            return result
        
        return wrapper
    return decorator


class PerformanceMonitor:
    """Performance monitoring for function execution"""
    
    def __init__(self):
        self.metrics = {}
        self.logger = logging.getLogger(__name__)
    
    def record_execution(self, name: str, duration: float, success: bool = True):
        """Record function execution metrics"""
        if name not in self.metrics:
            self.metrics[name] = {
                'total_calls': 0,
                'total_duration': 0,
                'success_count': 0,
                'error_count': 0,
                'avg_duration': 0,
                'min_duration': float('inf'),
                'max_duration': 0
            }
        
        metric = self.metrics[name]
        metric['total_calls'] += 1
        metric['total_duration'] += duration
        
        if success:
            metric['success_count'] += 1
        else:
            metric['error_count'] += 1
        
        metric['avg_duration'] = metric['total_duration'] / metric['total_calls']
        metric['min_duration'] = min(metric['min_duration'], duration)
        metric['max_duration'] = max(metric['max_duration'], duration)
    
    def get_metrics(self, name: Optional[str] = None) -> Dict:
        """Get performance metrics"""
        if name:
            return self.metrics.get(name, {})
        return self.metrics
    
    def reset_metrics(self, name: Optional[str] = None):
        """Reset performance metrics"""
        if name:
            if name in self.metrics:
                del self.metrics[name]
        else:
            self.metrics.clear()


performance_monitor = PerformanceMonitor()


def measure_performance(name: Optional[str] = None, log_slow: float = 1.0):
    """
    Decorator for measuring function performance
    
    Args:
        name: Custom name for the metric
        log_slow: Log warning if execution takes longer than this (seconds)
    """
    def decorator(func):
        metric_name = name or func.__name__
        
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            success = True
            
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as e:
                success = False
                raise
            finally:
                duration = time.time() - start_time
                performance_monitor.record_execution(metric_name, duration, success)
                
                if duration > log_slow:
                    performance_monitor.logger.warning(
                        f"Slow execution: {metric_name} took {duration:.2f}s"
                    )
        
        return wrapper
    return decorator


class DatabaseOptimizer:
    """Database query optimization utilities"""
    
    @staticmethod
    def batch_insert(model_class, data_list: list, batch_size: int = 100):
        """Batch insert for better performance"""
        from extensions import db
        
        for i in range(0, len(data_list), batch_size):
            batch = data_list[i:i + batch_size]
            db.session.bulk_insert_mappings(model_class, batch)
        
        db.session.commit()
    
    @staticmethod
    def batch_update(model_class, data_list: list, batch_size: int = 100):
        """Batch update for better performance"""
        from extensions import db
        
        for i in range(0, len(data_list), batch_size):
            batch = data_list[i:i + batch_size]
            db.session.bulk_update_mappings(model_class, batch)
        
        db.session.commit()


def optimize_query(query, use_cache: bool = True, cache_timeout: int = 300):
    """
    Optimize database query with caching
    
    Args:
        query: SQLAlchemy query object
        use_cache: Whether to use caching
        cache_timeout: Cache timeout in seconds
    """
    if not use_cache:
        return query.all()
    
    query_str = str(query.statement.compile(compile_kwargs={"literal_binds": True}))
    cache_key = f"query_{hashlib.md5(query_str.encode()).hexdigest()}"
    
    result = cache.get(cache_key)
    if result is not None:
        return result
    
    result = query.all()
    cache.set(cache_key, result, cache_timeout)
    return result


class RateLimiter:
    """Simple rate limiter for API endpoints"""
    
    def __init__(self):
        self.requests = {}
    
    def is_allowed(self, key: str, limit: int, window: int = 60) -> bool:
        """
        Check if request is allowed under rate limit
        
        Args:
            key: Unique identifier (e.g., IP address, user ID)
            limit: Maximum requests allowed
            window: Time window in seconds
        """
        now = time.time()
        
        if key not in self.requests:
            self.requests[key] = []
        
        self.requests[key] = [
            req_time for req_time in self.requests[key]
            if now - req_time < window
        ]
        
        if len(self.requests[key]) < limit:
            self.requests[key].append(now)
            return True
        
        return False


rate_limiter = RateLimiter()


def rate_limit(limit: int = 100, window: int = 60, key_func: Optional[Callable] = None):
    """
    Decorator for rate limiting
    
    Args:
        limit: Maximum requests allowed
        window: Time window in seconds
        key_func: Function to generate rate limit key
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            from flask import request, abort
            
            if key_func:
                key = key_func(*args, **kwargs)
            else:
                key = request.remote_addr
            
            if not rate_limiter.is_allowed(key, limit, window):
                abort(429)  # Too Many Requests
            
            return func(*args, **kwargs)
        
        return wrapper
    return decorator


def init_infrastructure(app):
    """Initialize infrastructure services for Flask app"""
    
    @app.route('/api/performance/metrics')
    def get_performance_metrics():
        from flask import jsonify
        return jsonify(performance_monitor.get_metrics())
    
    @app.route('/api/cache/stats')
    def get_cache_stats():
        from flask import jsonify
        return jsonify({
            'size': cache.size(),
            'entries': list(cache._cache.keys())[:10]  # Show first 10 keys
        })
    
    @app.route('/api/cache/clear', methods=['POST'])
    def clear_cache():
        from flask import jsonify
        cache.clear()
        return jsonify({'success': True})
    
    return {
        'cache': cache,
        'performance_monitor': performance_monitor,
        'rate_limiter': rate_limiter
    }
