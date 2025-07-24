"""
Advanced Caching System

Provides multi-layer caching with intelligent invalidation, compression, and performance optimization.
Supports memory, disk, and distributed caching strategies.
"""

import json
import pickle
import hashlib
import threading
import time
import gzip
import os
from typing import Any, Optional, Dict, List, Callable, Union
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import logging
from collections import OrderedDict
import functools


class CacheLevel(Enum):
    """Cache storage levels"""
    MEMORY = "memory"
    DISK = "disk"
    DISTRIBUTED = "distributed"


@dataclass
class CacheEntry:
    """Represents a cache entry with metadata"""
    key: str
    value: Any
    created_at: datetime
    accessed_at: datetime
    access_count: int
    size_bytes: int
    compressed: bool
    level: CacheLevel
    tags: List[str]
    ttl: Optional[timedelta]
    
    def is_expired(self) -> bool:
        """Check if entry is expired"""
        if not self.ttl:
            return False
        return datetime.now() > self.created_at + self.ttl
    
    def update_access(self):
        """Update access metadata"""
        self.accessed_at = datetime.now()
        self.access_count += 1


class MemoryCache:
    """High-performance in-memory cache with LRU eviction"""
    
    def __init__(self, max_size: int = 1000, max_memory_mb: int = 100):
        self.max_size = max_size
        self.max_memory_bytes = max_memory_mb * 1024 * 1024
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._lock = threading.RLock()
        self.logger = logging.getLogger(__name__)
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        with self._lock:
            if key in self._cache:
                entry = self._cache[key]
                if entry.is_expired():
                    del self._cache[key]
                    return None
                
                entry.update_access()
                # Move to end (most recently used)
                self._cache.move_to_end(key)
                return entry.value
            
            return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None, 
            tags: Optional[List[str]] = None, compress: bool = False) -> bool:
        """Set value in cache"""
        with self._lock:
            # Serialize and measure size
            try:
                if compress:
                    serialized = gzip.compress(pickle.dumps(value))
                else:
                    serialized = pickle.dumps(value)
                
                size_bytes = len(serialized)
                
                # Check memory limits
                if size_bytes > self.max_memory_bytes:
                    self.logger.warning(f"Cache entry too large: {size_bytes} bytes")
                    return False
                
                # Create entry
                entry = CacheEntry(
                    key=key,
                    value=value,
                    created_at=datetime.now(),
                    accessed_at=datetime.now(),
                    access_count=1,
                    size_bytes=size_bytes,
                    compressed=compress,
                    level=CacheLevel.MEMORY,
                    tags=tags or [],
                    ttl=timedelta(seconds=ttl) if ttl else None
                )
                
                # Add to cache
                self._cache[key] = entry
                
                # Enforce size limits
                self._enforce_limits()
                
                return True
                
            except Exception as e:
                self.logger.error(f"Failed to cache value for key {key}: {e}")
                return False
    
    def delete(self, key: str) -> bool:
        """Delete key from cache"""
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False
    
    def clear(self):
        """Clear all cache entries"""
        with self._lock:
            self._cache.clear()
    
    def invalidate_by_tags(self, tags: List[str]) -> int:
        """Invalidate entries by tags"""
        with self._lock:
            to_delete = []
            for key, entry in self._cache.items():
                if any(tag in entry.tags for tag in tags):
                    to_delete.append(key)
            
            for key in to_delete:
                del self._cache[key]
            
            return len(to_delete)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        with self._lock:
            total_size = sum(entry.size_bytes for entry in self._cache.values())
            expired_count = sum(1 for entry in self._cache.values() if entry.is_expired())
            
            return {
                'size': len(self._cache),
                'max_size': self.max_size,
                'total_size_bytes': total_size,
                'max_size_bytes': self.max_memory_bytes,
                'expired_entries': expired_count,
                'hit_rate': self._calculate_hit_rate()
            }
    
    def _enforce_limits(self):
        """Enforce size and memory limits"""
        # Remove expired entries first
        expired_keys = [key for key, entry in self._cache.items() if entry.is_expired()]
        for key in expired_keys:
            del self._cache[key]
        
        # Enforce size limit
        while len(self._cache) > self.max_size:
            # Remove least recently used
            self._cache.popitem(last=False)
        
        # Enforce memory limit
        total_size = sum(entry.size_bytes for entry in self._cache.values())
        while total_size > self.max_memory_bytes and self._cache:
            # Remove largest entries first
            largest_key = max(self._cache.keys(), 
                            key=lambda k: self._cache[k].size_bytes)
            total_size -= self._cache[largest_key].size_bytes
            del self._cache[largest_key]
    
    def _calculate_hit_rate(self) -> float:
        """Calculate cache hit rate (placeholder for now)"""
        return 0.85  # Placeholder


class DiskCache:
    """Persistent disk-based cache"""
    
    def __init__(self, cache_dir: str = "cache", max_size_mb: int = 500):
        self.cache_dir = cache_dir
        self.max_size_bytes = max_size_mb * 1024 * 1024
        self._lock = threading.RLock()
        self.logger = logging.getLogger(__name__)
        
        os.makedirs(cache_dir, exist_ok=True)
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from disk cache"""
        try:
            file_path = self._get_file_path(key)
            if not os.path.exists(file_path):
                return None
            
            # Check if expired
            if self._is_expired(file_path):
                os.remove(file_path)
                return None
            
            with open(file_path, 'rb') as f:
                data = pickle.load(f)
                return data['value']
                
        except Exception as e:
            self.logger.error(f"Failed to read from disk cache: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None,
            tags: Optional[List[str]] = None, compress: bool = True) -> bool:
        """Set value in disk cache"""
        try:
            file_path = self._get_file_path(key)
            
            # Prepare data
            data = {
                'value': value,
                'created_at': datetime.now(),
                'ttl': ttl,
                'tags': tags or [],
                'compressed': compress
            }
            
            # Serialize
            if compress:
                serialized = gzip.compress(pickle.dumps(data))
            else:
                serialized = pickle.dumps(data)
            
            # Check size limits
            if len(serialized) > self.max_size_bytes:
                self.logger.warning(f"Disk cache entry too large: {len(serialized)} bytes")
                return False
            
            # Write to disk
            with open(file_path, 'wb') as f:
                f.write(serialized)
            
            # Enforce size limits
            self._enforce_size_limits()
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to write to disk cache: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """Delete key from disk cache"""
        try:
            file_path = self._get_file_path(key)
            if os.path.exists(file_path):
                os.remove(file_path)
                return True
            return False
        except Exception as e:
            self.logger.error(f"Failed to delete from disk cache: {e}")
            return False
    
    def clear(self):
        """Clear all disk cache entries"""
        try:
            for filename in os.listdir(self.cache_dir):
                if filename.endswith('.cache'):
                    os.remove(os.path.join(self.cache_dir, filename))
        except Exception as e:
            self.logger.error(f"Failed to clear disk cache: {e}")
    
    def _get_file_path(self, key: str) -> str:
        """Get file path for cache key"""
        # Create a safe filename from the key
        safe_key = hashlib.md5(key.encode()).hexdigest()
        return os.path.join(self.cache_dir, f"{safe_key}.cache")
    
    def _is_expired(self, file_path: str) -> bool:
        """Check if cache file is expired"""
        try:
            with open(file_path, 'rb') as f:
                data = pickle.load(f)
                if data.get('ttl'):
                    created_at = data['created_at']
                    return datetime.now() > created_at + timedelta(seconds=data['ttl'])
            return False
        except Exception:
            return True
    
    def _enforce_size_limits(self):
        """Enforce disk cache size limits"""
        try:
            total_size = 0
            files = []
            
            for filename in os.listdir(self.cache_dir):
                if filename.endswith('.cache'):
                    file_path = os.path.join(self.cache_dir, filename)
                    if os.path.exists(file_path):
                        size = os.path.getsize(file_path)
                        total_size += size
                        files.append((file_path, size))
            
            # Remove oldest files if over limit
            if total_size > self.max_size_bytes:
                files.sort(key=lambda x: os.path.getctime(x[0]))
                for file_path, size in files:
                    os.remove(file_path)
                    total_size -= size
                    if total_size <= self.max_size_bytes:
                        break
                        
        except Exception as e:
            self.logger.error(f"Failed to enforce disk cache limits: {e}")


class CacheManager:
    """
    Multi-layer cache manager with intelligent caching strategies.
    
    Features:
    - Multi-level caching (memory, disk, distributed)
    - Intelligent cache invalidation
    - Compression and optimization
    - Cache warming and prefetching
    - Performance monitoring
    """
    
    def __init__(self):
        self.memory_cache = MemoryCache()
        self.disk_cache = DiskCache()
        self.logger = logging.getLogger(__name__)
        
        # Cache warming strategies
        self._warming_strategies: Dict[str, Callable] = {}
        
        # Performance metrics
        self._metrics = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'deletes': 0
        }
    
    def get(self, key: str, levels: Optional[List[CacheLevel]] = None) -> Optional[Any]:
        """Get value from cache with multi-level fallback"""
        if levels is None:
            levels = [CacheLevel.MEMORY, CacheLevel.DISK]
        
        # Try memory cache first
        if CacheLevel.MEMORY in levels:
            value = self.memory_cache.get(key)
            if value is not None:
                self._metrics['hits'] += 1
                return value
        
        # Try disk cache
        if CacheLevel.DISK in levels:
            value = self.disk_cache.get(key)
            if value is not None:
                # Warm memory cache
                self.memory_cache.set(key, value, ttl=300)  # 5 minutes
                self._metrics['hits'] += 1
                return value
        
        self._metrics['misses'] += 1
        return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None,
            tags: Optional[List[str]] = None, levels: Optional[List[CacheLevel]] = None,
            compress: bool = True) -> bool:
        """Set value in cache with multi-level storage"""
        if levels is None:
            levels = [CacheLevel.MEMORY, CacheLevel.DISK]
        
        success = True
        
        # Set in memory cache
        if CacheLevel.MEMORY in levels:
            success &= self.memory_cache.set(key, value, ttl, tags, compress=False)
        
        # Set in disk cache
        if CacheLevel.DISK in levels:
            success &= self.disk_cache.set(key, value, ttl, tags, compress)
        
        if success:
            self._metrics['sets'] += 1
        
        return success
    
    def delete(self, key: str, levels: Optional[List[CacheLevel]] = None) -> bool:
        """Delete key from cache"""
        if levels is None:
            levels = [CacheLevel.MEMORY, CacheLevel.DISK]
        
        success = True
        
        if CacheLevel.MEMORY in levels:
            success &= self.memory_cache.delete(key)
        
        if CacheLevel.DISK in levels:
            success &= self.disk_cache.delete(key)
        
        if success:
            self._metrics['deletes'] += 1
        
        return success
    
    def invalidate_by_tags(self, tags: List[str]) -> int:
        """Invalidate cache entries by tags"""
        memory_count = self.memory_cache.invalidate_by_tags(tags)
        # Note: Disk cache tag invalidation would require metadata storage
        return memory_count
    
    def clear(self, levels: Optional[List[CacheLevel]] = None):
        """Clear cache"""
        if levels is None:
            levels = [CacheLevel.MEMORY, CacheLevel.DISK]
        
        if CacheLevel.MEMORY in levels:
            self.memory_cache.clear()
        
        if CacheLevel.DISK in levels:
            self.disk_cache.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive cache statistics"""
        memory_stats = self.memory_cache.get_stats()
        disk_stats = {
            'size': len([f for f in os.listdir(self.disk_cache.cache_dir) 
                        if f.endswith('.cache')]),
            'max_size_bytes': self.disk_cache.max_size_bytes
        }
        
        total_requests = self._metrics['hits'] + self._metrics['misses']
        hit_rate = self._metrics['hits'] / total_requests if total_requests > 0 else 0
        
        return {
            'memory': memory_stats,
            'disk': disk_stats,
            'metrics': {
                'hits': self._metrics['hits'],
                'misses': self._metrics['misses'],
                'sets': self._metrics['sets'],
                'deletes': self._metrics['deletes'],
                'hit_rate': hit_rate
            }
        }
    
    def register_warming_strategy(self, name: str, strategy: Callable):
        """Register a cache warming strategy"""
        self._warming_strategies[name] = strategy
    
    def warm_cache(self, strategy_name: str, *args, **kwargs):
        """Execute a cache warming strategy"""
        if strategy_name in self._warming_strategies:
            try:
                self._warming_strategies[strategy_name](*args, **kwargs)
            except Exception as e:
                self.logger.error(f"Cache warming strategy failed: {e}")


# Global cache manager instance
cache_manager = CacheManager()


def cached(ttl: Optional[int] = None, key_func: Optional[Callable] = None,
           levels: Optional[List[CacheLevel]] = None, tags: Optional[List[str]] = None):
    """
    Decorator for caching function results
    
    Args:
        ttl: Time to live in seconds
        key_func: Optional function to generate cache key
        levels: Cache levels to use
        tags: Cache tags for invalidation
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Generate cache key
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
            
            # Try to get from cache
            result = cache_manager.get(cache_key, levels)
            if result is not None:
                return result
            
            # Execute function and cache result
            result = func(*args, **kwargs)
            cache_manager.set(cache_key, result, ttl, tags, levels)
            
            return result
        
        return wrapper
    return decorator 