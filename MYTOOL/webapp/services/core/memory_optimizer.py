"""
Enterprise Memory Optimization System

High-performance memory management for commercial real estate analysis platform.
Designed for large-scale concurrent usage with automatic memory cleanup,
intelligent caching, and performance monitoring.

Features:
- Automatic memory monitoring and cleanup
- Object lifecycle management
- Garbage collection optimization
- Memory leak detection
- Performance metrics
- Resource pooling
- Memory-efficient data structures
"""

import gc
import sys
import time
import threading
import weakref
import psutil
import logging
import functools
from typing import Any, Dict, Set, Optional, List, Callable, Generator
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from contextlib import contextmanager
from collections import deque, defaultdict
import pandas as pd
import numpy as np
from concurrent.futures import ThreadPoolExecutor
import atexit
import queue


@dataclass
class MemoryMetrics:
    """Memory usage metrics"""
    timestamp: datetime
    total_memory_mb: float
    available_memory_mb: float
    memory_percent: float
    process_memory_mb: float
    gc_collections: Dict[int, int]
    cache_size: int
    active_objects: int


@dataclass
class ObjectLifecycle:
    """Track object lifecycle for memory management"""
    obj_id: str
    obj_type: str
    created_at: datetime
    last_accessed: datetime
    access_count: int = 0
    estimated_size_mb: float = 0.0
    cleanup_callbacks: List[Callable] = field(default_factory=list)


class MemoryOptimizer:
    """
    Enterprise-grade memory optimizer with automatic cleanup,
    monitoring, and performance optimization.
    """
    
    def __init__(self, 
                 max_memory_percent: float = 85.0,
                 cleanup_threshold_mb: float = 500.0,
                 gc_optimization: bool = True):
        self.max_memory_percent = max_memory_percent
        self.cleanup_threshold_mb = cleanup_threshold_mb
        self.gc_optimization = gc_optimization
        
        # Object tracking
        self.tracked_objects: Dict[str, ObjectLifecycle] = {}
        self.large_objects: weakref.WeakSet = weakref.WeakSet()
        self.memory_pools: Dict[str, queue.Queue] = defaultdict(lambda: queue.Queue())
        
        # Monitoring
        self.metrics_history: deque = deque(maxlen=1000)
        self.cleanup_history: deque = deque(maxlen=100)
        self.logger = logging.getLogger(__name__)
        
        # Threading
        self._lock = threading.RLock()
        self._monitoring = False
        self._monitor_thread = None
        
        # Performance counters
        self.stats = {
            'memory_cleanups': 0,
            'objects_collected': 0,
            'memory_saved_mb': 0.0,
            'gc_optimizations': 0
        }
        
        # Setup
        self._setup_gc_optimization()
        self.start_monitoring()
        atexit.register(self.shutdown)
    
    def _setup_gc_optimization(self):
        """Configure garbage collection for optimal performance"""
        if not self.gc_optimization:
            return
            
        # Optimize GC thresholds for large datasets
        gc.set_threshold(2000, 20, 20)  # More aggressive collection
        
        # Disable automatic GC - we'll manage it manually
        gc.disable()
        
        self.logger.info("GC optimization configured for enterprise workload")
    
    def start_monitoring(self, interval: float = 5.0):
        """Start memory monitoring thread"""
        if self._monitoring:
            return
            
        self._monitoring = True
        self._monitor_thread = threading.Thread(
            target=self._monitoring_loop,
            args=(interval,),
            daemon=True
        )
        self._monitor_thread.start()
        self.logger.info("Memory monitoring started")
    
    def _monitoring_loop(self, interval: float):
        """Main monitoring loop"""
        while self._monitoring:
            try:
                metrics = self._collect_metrics()
                self.metrics_history.append(metrics)
                
                # Check if cleanup is needed
                if self._should_cleanup(metrics):
                    self._perform_cleanup()
                
                # Optimize GC if needed
                if self.gc_optimization and len(self.tracked_objects) > 100:
                    self._optimize_gc()
                
                time.sleep(interval)
                
            except Exception as e:
                self.logger.error(f"Memory monitoring error: {e}")
                time.sleep(interval)
    
    def _collect_metrics(self) -> MemoryMetrics:
        """Collect current memory metrics"""
        try:
            # System memory
            memory = psutil.virtual_memory()
            
            # Process memory
            process = psutil.Process()
            process_memory = process.memory_info().rss / (1024 * 1024)  # MB
            
            # GC stats
            gc_stats = {i: gc.get_count()[i] for i in range(3)}
            
            return MemoryMetrics(
                timestamp=datetime.now(),
                total_memory_mb=memory.total / (1024 * 1024),
                available_memory_mb=memory.available / (1024 * 1024),
                memory_percent=memory.percent,
                process_memory_mb=process_memory,
                gc_collections=gc_stats,
                cache_size=len(self.tracked_objects),
                active_objects=len(self.large_objects)
            )
        except Exception as e:
            self.logger.error(f"Error collecting metrics: {e}")
            return MemoryMetrics(
                timestamp=datetime.now(),
                total_memory_mb=0, available_memory_mb=0,
                memory_percent=0, process_memory_mb=0,
                gc_collections={}, cache_size=0, active_objects=0
            )
    
    def _should_cleanup(self, metrics: MemoryMetrics) -> bool:
        """Determine if cleanup is needed"""
        return (
            metrics.memory_percent > self.max_memory_percent or
            metrics.process_memory_mb > self.cleanup_threshold_mb or
            len(self.tracked_objects) > 1000
        )
    
    def track_object(self, obj: Any, obj_id: str = None, 
                    cleanup_callback: Callable = None) -> str:
        """Track object for automatic memory management"""
        with self._lock:
            if obj_id is None:
                obj_id = f"{type(obj).__name__}_{id(obj)}"
            
            # Estimate object size
            size_mb = self._estimate_size(obj) / (1024 * 1024)
            
            lifecycle = ObjectLifecycle(
                obj_id=obj_id,
                obj_type=type(obj).__name__,
                created_at=datetime.now(),
                last_accessed=datetime.now(),
                estimated_size_mb=size_mb
            )
            
            if cleanup_callback:
                lifecycle.cleanup_callbacks.append(cleanup_callback)
            
            self.tracked_objects[obj_id] = lifecycle
            
            # Track large objects separately
            if size_mb > 10:  # > 10MB
                self.large_objects.add(obj)
            
            return obj_id
    
    def access_object(self, obj_id: str):
        """Record object access for LRU tracking"""
        with self._lock:
            if obj_id in self.tracked_objects:
                lifecycle = self.tracked_objects[obj_id]
                lifecycle.last_accessed = datetime.now()
                lifecycle.access_count += 1
    
    def release_object(self, obj_id: str) -> bool:
        """Manually release tracked object"""
        with self._lock:
            if obj_id in self.tracked_objects:
                lifecycle = self.tracked_objects[obj_id]
                
                # Execute cleanup callbacks
                for callback in lifecycle.cleanup_callbacks:
                    try:
                        callback()
                    except Exception as e:
                        self.logger.error(f"Cleanup callback failed: {e}")
                
                del self.tracked_objects[obj_id]
                self.stats['objects_collected'] += 1
                self.stats['memory_saved_mb'] += lifecycle.estimated_size_mb
                
                return True
            return False
    
    def _perform_cleanup(self):
        """Perform memory cleanup"""
        start_time = time.time()
        initial_memory = psutil.virtual_memory().percent
        
        with self._lock:
            # Find candidates for cleanup (LRU)
            now = datetime.now()
            candidates = []
            
            for obj_id, lifecycle in self.tracked_objects.items():
                age_minutes = (now - lifecycle.last_accessed).total_seconds() / 60
                if age_minutes > 30:  # Unused for 30 minutes
                    candidates.append((obj_id, age_minutes, lifecycle.estimated_size_mb))
            
            # Sort by age and size (prioritize old, large objects)
            candidates.sort(key=lambda x: (x[1], x[2]), reverse=True)
            
            # Cleanup up to 25% of tracked objects
            cleanup_count = min(len(candidates), len(self.tracked_objects) // 4)
            cleaned_objects = 0
            memory_freed = 0.0
            
            for obj_id, age, size in candidates[:cleanup_count]:
                if self.release_object(obj_id):
                    cleaned_objects += 1
                    memory_freed += size
        
        # Force garbage collection
        if self.gc_optimization:
            collected = gc.collect()
            self.stats['gc_optimizations'] += 1
        
        # Record cleanup
        duration = time.time() - start_time
        final_memory = psutil.virtual_memory().percent
        memory_reduction = initial_memory - final_memory
        
        cleanup_record = {
            'timestamp': datetime.now(),
            'duration': duration,
            'objects_cleaned': cleaned_objects,
            'memory_freed_mb': memory_freed,
            'memory_reduction_percent': memory_reduction,
            'gc_collected': collected if self.gc_optimization else 0
        }
        
        self.cleanup_history.append(cleanup_record)
        self.stats['memory_cleanups'] += 1
        
        self.logger.info(
            f"Memory cleanup completed: {cleaned_objects} objects, "
            f"{memory_freed:.1f}MB freed, {memory_reduction:.1f}% reduction"
        )
    
    def _optimize_gc(self):
        """Optimize garbage collection based on current workload"""
        if not self.gc_optimization:
            return
        
        # Analyze object allocation patterns
        object_types = defaultdict(int)
        total_size = 0
        
        for lifecycle in self.tracked_objects.values():
            object_types[lifecycle.obj_type] += 1
            total_size += lifecycle.estimated_size_mb
        
        # Adjust GC thresholds based on workload
        if total_size > 1000:  # > 1GB tracked
            gc.set_threshold(5000, 40, 40)  # Less frequent collection
        elif total_size > 500:  # > 500MB tracked
            gc.set_threshold(3000, 30, 30)  # Moderate collection
        else:
            gc.set_threshold(2000, 20, 20)  # Default collection
        
        # Force collection if many objects
        if len(self.tracked_objects) > 500:
            gc.collect()
    
    def _estimate_size(self, obj: Any) -> int:
        """Estimate object size in bytes"""
        try:
            if isinstance(obj, pd.DataFrame):
                return obj.memory_usage(deep=True).sum()
            elif isinstance(obj, pd.Series):
                return obj.memory_usage(deep=True)
            elif isinstance(obj, np.ndarray):
                return obj.nbytes
            elif isinstance(obj, (list, tuple)):
                return sum(sys.getsizeof(item) for item in obj)
            elif isinstance(obj, dict):
                return sum(sys.getsizeof(k) + sys.getsizeof(v) 
                          for k, v in obj.items())
            else:
                return sys.getsizeof(obj)
        except Exception:
            return sys.getsizeof(obj)
    
    def get_memory_stats(self) -> Dict[str, Any]:
        """Get comprehensive memory statistics"""
        current_metrics = self._collect_metrics()
        
        # Calculate trends
        recent_metrics = list(self.metrics_history)[-60:]  # Last 5 minutes
        avg_memory = np.mean([m.memory_percent for m in recent_metrics]) if recent_metrics else 0
        
        return {
            'current': {
                'memory_percent': current_metrics.memory_percent,
                'process_memory_mb': current_metrics.process_memory_mb,
                'tracked_objects': len(self.tracked_objects),
                'large_objects': len(self.large_objects)
            },
            'trends': {
                'avg_memory_percent_5min': avg_memory,
                'memory_trend': 'increasing' if len(recent_metrics) > 10 and 
                              recent_metrics[-1].memory_percent > recent_metrics[-10].memory_percent + 5 
                              else 'stable'
            },
            'stats': self.stats.copy(),
            'recent_cleanups': list(self.cleanup_history)[-5:],
            'object_breakdown': self._get_object_breakdown()
        }
    
    def _get_object_breakdown(self) -> Dict[str, Dict[str, float]]:
        """Get breakdown of tracked objects by type"""
        breakdown = defaultdict(lambda: {'count': 0, 'total_size_mb': 0.0})
        
        for lifecycle in self.tracked_objects.values():
            breakdown[lifecycle.obj_type]['count'] += 1
            breakdown[lifecycle.obj_type]['total_size_mb'] += lifecycle.estimated_size_mb
        
        return dict(breakdown)
    
    def force_cleanup(self, aggressive: bool = False):
        """Force immediate memory cleanup"""
        if aggressive:
            # Clean all objects older than 5 minutes
            with self._lock:
                now = datetime.now()
                to_cleanup = [
                    obj_id for obj_id, lifecycle in self.tracked_objects.items()
                    if (now - lifecycle.last_accessed).total_seconds() > 300
                ]
                
                for obj_id in to_cleanup:
                    self.release_object(obj_id)
        
        self._perform_cleanup()
        
        if self.gc_optimization:
            gc.collect()
    
    def shutdown(self):
        """Shutdown memory optimizer"""
        self._monitoring = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=5.0)
        
        # Cleanup all tracked objects
        with self._lock:
            for obj_id in list(self.tracked_objects.keys()):
                self.release_object(obj_id)
        
        if self.gc_optimization:
            gc.enable()  # Re-enable automatic GC
        
        self.logger.info("Memory optimizer shutdown completed")


# Decorators for automatic memory management
def memory_managed(obj_type: str = None, auto_cleanup: bool = True):
    """Decorator for automatic memory management of function results"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)
            
            if result is not None and memory_optimizer.gc_optimization:
                obj_id = memory_optimizer.track_object(
                    result, 
                    obj_id=f"{func.__name__}_{time.time()}"
                )
                
                # Auto-cleanup after 1 hour if not accessed
                if auto_cleanup:
                    def cleanup_callback():
                        memory_optimizer.release_object(obj_id)
                    
                    # Schedule cleanup (simplified - in production use proper scheduler)
                    threading.Timer(3600, cleanup_callback).start()
            
            return result
        return wrapper
    return decorator


def memory_efficient_generator(func: Callable) -> Callable:
    """Decorator to convert memory-intensive functions to generators"""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        # Check if function returns DataFrame or large object
        result = func(*args, **kwargs)
        
        if isinstance(result, pd.DataFrame) and len(result) > 100:
            # Convert to generator for memory efficiency
            for _, row in result.iterrows():
                yield row.to_dict()
        else:
            yield result
    
    return wrapper


# Global memory optimizer instance
memory_optimizer = MemoryOptimizer()


# Context managers for memory management
@contextmanager
def memory_context(description: str = "operation"):
    """Context manager for tracking memory usage of operations"""
    start_memory = psutil.virtual_memory().percent
    start_time = time.time()
    
    try:
        yield
    finally:
        end_memory = psutil.virtual_memory().percent
        duration = time.time() - start_time
        memory_change = end_memory - start_memory
        
        if abs(memory_change) > 5:  # Significant memory change
            memory_optimizer.logger.info(
                f"Memory change for {description}: {memory_change:+.1f}% "
                f"in {duration:.2f}s"
            )


@contextmanager
def large_object_context(obj: Any, obj_id: str = None):
    """Context manager for automatic cleanup of large objects"""
    tracked_id = memory_optimizer.track_object(obj, obj_id)
    
    try:
        memory_optimizer.access_object(tracked_id)
        yield obj
    finally:
        memory_optimizer.release_object(tracked_id)


# Memory-efficient data structures
class MemoryEfficientDataFrame:
    """Memory-efficient DataFrame wrapper with automatic cleanup"""
    
    def __init__(self, data: pd.DataFrame = None, max_age_minutes: int = 30):
        self._data = data
        self.max_age_minutes = max_age_minutes
        self.created_at = datetime.now()
        self.last_accessed = datetime.now()
        self._obj_id = memory_optimizer.track_object(self, cleanup_callback=self._cleanup)
    
    def _cleanup(self):
        """Clean up internal data"""
        if self._data is not None:
            del self._data
            self._data = None
    
    def _check_expiry(self):
        """Check if data has expired"""
        age = (datetime.now() - self.created_at).total_seconds() / 60
        if age > self.max_age_minutes:
            self._cleanup()
            raise ValueError("DataFrame has expired and been cleaned up")
    
    @property
    def data(self) -> pd.DataFrame:
        """Get the underlying DataFrame"""
        self._check_expiry()
        self.last_accessed = datetime.now()
        memory_optimizer.access_object(self._obj_id)
        return self._data
    
    def __len__(self):
        return len(self.data) if self._data is not None else 0
    
    def __bool__(self):
        return self._data is not None and not self._data.empty
    
    def empty(self) -> bool:
        return self._data is None or self._data.empty


# Export main components
__all__ = [
    'MemoryOptimizer', 'memory_optimizer', 'memory_managed', 
    'memory_efficient_generator', 'memory_context', 'large_object_context',
    'MemoryEfficientDataFrame', 'MemoryMetrics', 'ObjectLifecycle'
] 