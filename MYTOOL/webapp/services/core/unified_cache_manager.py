"""
Enterprise Unified Cache Manager

Replaces all separate caching systems with a single, optimized solution.
Integrates with memory optimizer for intelligent resource management.
"""

import os
import json
import pickle
import gzip
import hashlib
import threading
import time
from typing import Any, Optional, Dict, List, Set
from datetime import datetime, timedelta
from collections import OrderedDict, defaultdict
import logging
from dataclasses import dataclass
from enum import Enum

try:
    from .memory_optimizer import memory_optimizer
except ImportError:
    memory_optimizer = None


class CacheLevel(Enum):
    L1_MEMORY = "l1_memory"
    L2_DISK = "l2_disk" 
    L3_DISTRIBUTED = "l3_distributed"


@dataclass
class CacheEntry:
    key: str
    value: Any
    created_at: datetime
    expires_at: Optional[datetime]
    last_accessed: datetime
    access_count: int = 0
    size_bytes: int = 0
    tags: Set[str] = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = set()
    
    def is_expired(self) -> bool:
        if self.expires_at is None:
            return False
        return datetime.now() > self.expires_at
    
    def update_access(self):
        self.last_accessed = datetime.now()
        self.access_count += 1


class L1MemoryCache:
    """High-performance memory cache with LRU eviction"""
    
    def __init__(self, max_size: int = 10000, max_memory_mb: int = 512):
        self.max_size = max_size
        self.max_memory_bytes = max_memory_mb * 1024 * 1024
        self.cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self.lock = threading.RLock()
        self.logger = logging.getLogger(__name__)
        self.current_size_bytes = 0
    
    def get(self, key: str) -> Optional[Any]:
        with self.lock:
            if key not in self.cache:
                return None
            
            entry = self.cache[key]
            if entry.is_expired():
                self._remove_entry(key)
                return None
            
            entry.update_access()
            self.cache.move_to_end(key)  # LRU update
            return entry.value
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None, 
            tags: Optional[Set[str]] = None) -> bool:
        with self.lock:
            try:
                size_bytes = self._estimate_size(value)
                
                # Check if too large
                if size_bytes > self.max_memory_bytes * 0.5:
                    return False
                
                # Make space if needed
                self._ensure_space(size_bytes)
                
                expires_at = None
                if ttl:
                    expires_at = datetime.now() + timedelta(seconds=ttl)
                
                entry = CacheEntry(
                    key=key,
                    value=value,
                    created_at=datetime.now(),
                    expires_at=expires_at,
                    last_accessed=datetime.now(),
                    access_count=1,
                    size_bytes=size_bytes,
                    tags=tags or set()
                )
                
                # Remove old entry if exists
                if key in self.cache:
                    self._remove_entry(key)
                
                self.cache[key] = entry
                self.current_size_bytes += size_bytes
                
                # Track with memory optimizer if available
                if memory_optimizer:
                    memory_optimizer.track_object(value, f"l1_{key}")
                
                return True
                
            except Exception as e:
                self.logger.error(f"Error setting cache entry: {e}")
                return False
    
    def delete(self, key: str) -> bool:
        with self.lock:
            return self._remove_entry(key)
    
    def _remove_entry(self, key: str) -> bool:
        if key in self.cache:
            entry = self.cache[key]
            self.current_size_bytes -= entry.size_bytes
            del self.cache[key]
            return True
        return False
    
    def _ensure_space(self, needed_bytes: int):
        # Evict by count
        while len(self.cache) >= self.max_size:
            self._evict_lru()
        
        # Evict by memory
        while (self.current_size_bytes + needed_bytes) > self.max_memory_bytes:
            if not self._evict_lru():
                break
    
    def _evict_lru(self) -> bool:
        if not self.cache:
            return False
        
        lru_key = next(iter(self.cache))
        self._remove_entry(lru_key)
        return True
    
    def _estimate_size(self, obj: Any) -> int:
        try:
            import pandas as pd
            if isinstance(obj, pd.DataFrame):
                return obj.memory_usage(deep=True).sum()
        except ImportError:
            pass
        
        try:
            return len(pickle.dumps(obj))
        except:
            return 1024  # Default estimate
    
    def get_stats(self) -> Dict[str, Any]:
        with self.lock:
            return {
                'entries': len(self.cache),
                'size_bytes': self.current_size_bytes,
                'size_mb': self.current_size_bytes / (1024 * 1024),
                'utilization_percent': (len(self.cache) / self.max_size) * 100
            }


class L2DiskCache:
    """Disk cache with compression"""
    
    def __init__(self, cache_dir: str = "cache_l2", max_size_mb: int = 2048):
        self.cache_dir = cache_dir
        self.max_size_bytes = max_size_mb * 1024 * 1024
        self.lock = threading.RLock()
        self.logger = logging.getLogger(__name__)
        self.metadata = {}
        
        os.makedirs(cache_dir, exist_ok=True)
        self._load_metadata()
    
    def get(self, key: str) -> Optional[Any]:
        with self.lock:
            file_path = self._get_file_path(key)
            if not os.path.exists(file_path):
                return None
            
            try:
                # Check expiration
                if key in self.metadata:
                    expires_at = self.metadata[key].get('expires_at')
                    if expires_at and datetime.fromisoformat(expires_at) < datetime.now():
                        self.delete(key)
                        return None
                
                with open(file_path, 'rb') as f:
                    compressed_data = f.read()
                
                data = gzip.decompress(compressed_data)
                value = pickle.loads(data)
                
                # Update access time
                if key in self.metadata:
                    self.metadata[key]['last_accessed'] = datetime.now().isoformat()
                
                return value
                
            except Exception as e:
                self.logger.error(f"Error reading cache entry {key}: {e}")
                self.delete(key)
                return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None, 
            tags: Optional[Set[str]] = None, compress: bool = True) -> bool:
        with self.lock:
            try:
                serialized = pickle.dumps(value)
                
                if compress:
                    data = gzip.compress(serialized, compresslevel=6)
                else:
                    data = serialized
                
                if len(data) > self.max_size_bytes * 0.1:  # Max 10% of cache
                    return False
                
                self._ensure_space(len(data))
                
                file_path = self._get_file_path(key)
                with open(file_path, 'wb') as f:
                    f.write(data)
                
                expires_at = None
                if ttl:
                    expires_at = (datetime.now() + timedelta(seconds=ttl)).isoformat()
                
                self.metadata[key] = {
                    'created_at': datetime.now().isoformat(),
                    'expires_at': expires_at,
                    'last_accessed': datetime.now().isoformat(),
                    'size_bytes': len(data),
                    'tags': list(tags) if tags else []
                }
                
                return True
                
            except Exception as e:
                self.logger.error(f"Error setting cache entry: {e}")
                return False
    
    def delete(self, key: str) -> bool:
        with self.lock:
            file_path = self._get_file_path(key)
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
                self.metadata.pop(key, None)
                return True
            except Exception as e:
                self.logger.error(f"Error deleting cache entry: {e}")
                return False
    
    def _get_file_path(self, key: str) -> str:
        key_hash = hashlib.md5(key.encode()).hexdigest()
        return os.path.join(self.cache_dir, f"{key_hash}.cache")
    
    def _load_metadata(self):
        metadata_file = os.path.join(self.cache_dir, "metadata.json")
        try:
            if os.path.exists(metadata_file):
                with open(metadata_file, 'r') as f:
                    self.metadata = json.load(f)
        except Exception as e:
            self.logger.error(f"Error loading metadata: {e}")
            self.metadata = {}
    
    def _save_metadata(self):
        metadata_file = os.path.join(self.cache_dir, "metadata.json")
        try:
            with open(metadata_file, 'w') as f:
                json.dump(self.metadata, f, indent=2)
        except Exception as e:
            self.logger.error(f"Error saving metadata: {e}")
    
    def _ensure_space(self, needed_bytes: int):
        current_size = sum(meta.get('size_bytes', 0) for meta in self.metadata.values())
        
        while (current_size + needed_bytes) > self.max_size_bytes:
            if not self._evict_lru():
                break
            current_size = sum(meta.get('size_bytes', 0) for meta in self.metadata.values())
    
    def _evict_lru(self) -> bool:
        if not self.metadata:
            return False
        
        lru_key = min(
            self.metadata.keys(),
            key=lambda k: self.metadata[k].get('last_accessed', '1970-01-01')
        )
        
        self.delete(lru_key)
        return True


class UnifiedCacheManager:
    """Unified cache manager with multi-level caching"""
    
    def __init__(self):
        self.l1_cache = L1MemoryCache()
        self.l2_cache = L2DiskCache()
        self.logger = logging.getLogger(__name__)
        self.stats = {
            'total_requests': 0,
            'l1_hits': 0,
            'l2_hits': 0, 
            'misses': 0
        }
    
    def get(self, key: str, default: Any = None) -> Any:
        self.stats['total_requests'] += 1
        
        # Try L1 first
        value = self.l1_cache.get(key)
        if value is not None:
            self.stats['l1_hits'] += 1
            return value
        
        # Try L2
        value = self.l2_cache.get(key)
        if value is not None:
            self.stats['l2_hits'] += 1
            # Warm L1
            self.l1_cache.set(key, value, ttl=3600)
            return value
        
        self.stats['misses'] += 1
        return default
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None,
            levels: Optional[List[CacheLevel]] = None,
            tags: Optional[Set[str]] = None) -> bool:
        
        if levels is None:
            levels = [CacheLevel.L1_MEMORY, CacheLevel.L2_DISK]
        
        success = True
        
        if CacheLevel.L1_MEMORY in levels:
            success &= self.l1_cache.set(key, value, ttl, tags)
        
        if CacheLevel.L2_DISK in levels:
            success &= self.l2_cache.set(key, value, ttl, tags)
        
        return success
    
    def delete(self, key: str) -> bool:
        success = True
        success &= self.l1_cache.delete(key)
        success &= self.l2_cache.delete(key)
        return success
    
    def clear(self):
        """Clear all cache levels"""
        self.l1_cache.cache.clear()
        self.l1_cache.current_size_bytes = 0
        
        # Clear L2 files
        try:
            for filename in os.listdir(self.l2_cache.cache_dir):
                if filename.endswith('.cache'):
                    os.remove(os.path.join(self.l2_cache.cache_dir, filename))
            self.l2_cache.metadata.clear()
        except Exception as e:
            self.logger.error(f"Error clearing L2 cache: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        total_requests = self.stats['total_requests']
        hit_rate = 0
        if total_requests > 0:
            total_hits = self.stats['l1_hits'] + self.stats['l2_hits']
            hit_rate = (total_hits / total_requests) * 100
        
        return {
            'summary': {
                'total_requests': total_requests,
                'hit_rate_percent': hit_rate,
                'l1_hits': self.stats['l1_hits'],
                'l2_hits': self.stats['l2_hits'],
                'misses': self.stats['misses']
            },
            'l1_stats': self.l1_cache.get_stats(),
            'l2_size_mb': sum(meta.get('size_bytes', 0) for meta in self.l2_cache.metadata.values()) / (1024 * 1024)
        }
    
    def optimize(self):
        """Run optimization tasks"""
        # Save L2 metadata
        self.l2_cache._save_metadata()
        
        # Force memory cleanup if available
        if memory_optimizer:
            memory_optimizer.force_cleanup()


# Global unified cache instance
unified_cache = UnifiedCacheManager()


# Caching decorator
def cached(ttl: int = 3600, levels: Optional[List[CacheLevel]] = None):
    """Decorator for caching function results"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Generate cache key
            key_parts = [func.__name__] + [str(arg) for arg in args]
            key_parts += [f"{k}={v}" for k, v in sorted(kwargs.items())]
            cache_key = hashlib.md5('_'.join(key_parts).encode()).hexdigest()
            
            # Try cache first
            result = unified_cache.get(cache_key)
            if result is not None:
                return result
            
            # Execute and cache
            result = func(*args, **kwargs)
            if result is not None:
                unified_cache.set(cache_key, result, ttl, levels)
            return result
        return wrapper
    return decorator


__all__ = ['UnifiedCacheManager', 'unified_cache', 'cached', 'CacheLevel'] 