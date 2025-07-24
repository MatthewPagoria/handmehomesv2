"""
Enhanced Performance Monitor

Provides comprehensive performance monitoring, metrics collection, and real-time
monitoring capabilities for the real estate investment analysis pipeline.
"""

import time
import threading
import psutil
import os
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from collections import defaultdict, deque
import logging
from functools import wraps
import json


@dataclass
class PerformanceMetric:
    """Represents a performance metric"""
    name: str
    value: float
    timestamp: datetime
    metadata: Dict[str, Any]
    unit: str = ""


@dataclass
class OperationMetrics:
    """Metrics for a specific operation"""
    operation: str
    total_calls: int = 0
    total_duration: float = 0.0
    success_count: int = 0
    error_count: int = 0
    min_duration: float = float('inf')
    max_duration: float = 0.0
    avg_duration: float = 0.0
    last_call: Optional[datetime] = None
    recent_durations: deque = None
    
    def __post_init__(self):
        if self.recent_durations is None:
            self.recent_durations = deque(maxlen=100)
    
    def record_call(self, duration: float, success: bool = True):
        """Record a function call"""
        self.total_calls += 1
        self.total_duration += duration
        self.last_call = datetime.now()
        
        if success:
            self.success_count += 1
        else:
            self.error_count += 1
        
        self.min_duration = min(self.min_duration, duration)
        self.max_duration = max(self.max_duration, duration)
        self.avg_duration = self.total_duration / self.total_calls
        
        self.recent_durations.append(duration)
    
    def get_success_rate(self) -> float:
        """Get success rate as percentage"""
        if self.total_calls == 0:
            return 0.0
        return (self.success_count / self.total_calls) * 100
    
    def get_recent_avg_duration(self, count: int = 10) -> float:
        """Get average duration of recent calls"""
        recent = list(self.recent_durations)[-count:]
        if not recent:
            return 0.0
        return sum(recent) / len(recent)


class SystemMonitor:
    """System resource monitoring"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._monitoring = False
        self._monitor_thread = None
        self._metrics_history: deque = deque(maxlen=1000)
    
    def start_monitoring(self, interval: float = 5.0):
        """Start system monitoring"""
        if self._monitoring:
            return
        
        self._monitoring = True
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop, args=(interval,), daemon=True
        )
        self._monitor_thread.start()
        self.logger.info("System monitoring started")
    
    def stop_monitoring(self):
        """Stop system monitoring"""
        self._monitoring = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=1.0)
        self.logger.info("System monitoring stopped")
    
    def _monitor_loop(self, interval: float):
        """Main monitoring loop"""
        while self._monitoring:
            try:
                metrics = self._collect_system_metrics()
                self._metrics_history.append(metrics)
                time.sleep(interval)
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")
                time.sleep(interval)
    
    def _collect_system_metrics(self) -> Dict[str, Any]:
        """Collect current system metrics"""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            return {
                'timestamp': datetime.now().isoformat(),
                'cpu_percent': cpu_percent,
                'memory_percent': memory.percent,
                'memory_available_gb': memory.available / (1024**3),
                'disk_percent': disk.percent,
                'disk_free_gb': disk.free / (1024**3),
                'process_count': len(psutil.pids())
            }
        except Exception as e:
            self.logger.error(f"Error collecting system metrics: {e}")
            return {'timestamp': datetime.now().isoformat(), 'error': str(e)}
    
    def get_current_metrics(self) -> Dict[str, Any]:
        """Get current system metrics"""
        return self._collect_system_metrics()
    
    def get_metrics_history(self, minutes: int = 60) -> List[Dict[str, Any]]:
        """Get metrics history for the last N minutes"""
        cutoff = datetime.now() - timedelta(minutes=minutes)
        return [
            m for m in self._metrics_history
            if datetime.fromisoformat(m['timestamp']) > cutoff
        ]


class PerformanceMonitor:
    """
    Enhanced performance monitoring system.
    
    Features:
    - Operation-level performance tracking
    - System resource monitoring
    - Real-time metrics collection
    - Performance alerts and thresholds
    - Historical data analysis
    """
    
    def __init__(self):
        self.operation_metrics: Dict[str, OperationMetrics] = {}
        self.system_monitor = SystemMonitor()
        self.logger = logging.getLogger(__name__)
        self._lock = threading.RLock()
        
        # Performance thresholds
        self.thresholds: Dict[str, Dict[str, float]] = {
            'duration': {'warning': 5.0, 'critical': 10.0},
            'error_rate': {'warning': 5.0, 'critical': 10.0},
            'cpu_percent': {'warning': 80.0, 'critical': 95.0},
            'memory_percent': {'warning': 80.0, 'critical': 95.0}
        }
        
        # Alert callbacks
        self.alert_callbacks: List[Callable] = []
        
        # Start system monitoring
        self.system_monitor.start_monitoring()
    
    def record_operation(self, operation: str, duration: float, success: bool = True):
        """Record operation performance"""
        with self._lock:
            if operation not in self.operation_metrics:
                self.operation_metrics[operation] = OperationMetrics(operation)
            
            self.operation_metrics[operation].record_call(duration, success)
            
            # Check thresholds
            self._check_thresholds(operation, duration, success)
    
    def get_operation_metrics(self, operation: Optional[str] = None) -> Dict[str, Any]:
        """Get operation metrics"""
        with self._lock:
            if operation:
                if operation not in self.operation_metrics:
                    return {}
                
                metrics = self.operation_metrics[operation]
                return {
                    'operation': metrics.operation,
                    'total_calls': metrics.total_calls,
                    'total_duration': metrics.total_duration,
                    'success_count': metrics.success_count,
                    'error_count': metrics.error_count,
                    'min_duration': metrics.min_duration,
                    'max_duration': metrics.max_duration,
                    'avg_duration': metrics.avg_duration,
                    'success_rate': metrics.get_success_rate(),
                    'recent_avg_duration': metrics.get_recent_avg_duration(),
                    'last_call': metrics.last_call.isoformat() if metrics.last_call else None
                }
            else:
                return {
                    op: self.get_operation_metrics(op)
                    for op in self.operation_metrics.keys()
                }
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """Get current system metrics"""
        return self.system_monitor.get_current_metrics()
    
    def get_system_history(self, minutes: int = 60) -> List[Dict[str, Any]]:
        """Get system metrics history"""
        return self.system_monitor.get_metrics_history(minutes)
    
    def set_threshold(self, metric_type: str, level: str, value: float):
        """Set performance threshold"""
        if metric_type not in self.thresholds:
            self.thresholds[metric_type] = {}
        
        self.thresholds[metric_type][level] = value
        self.logger.info(f"Set {metric_type} {level} threshold to {value}")
    
    def add_alert_callback(self, callback: Callable):
        """Add alert callback function"""
        self.alert_callbacks.append(callback)
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get comprehensive performance summary"""
        with self._lock:
            total_operations = len(self.operation_metrics)
            total_calls = sum(m.total_calls for m in self.operation_metrics.values())
            total_errors = sum(m.error_count for m in self.operation_metrics.values())
            
            overall_success_rate = 0.0
            if total_calls > 0:
                overall_success_rate = ((total_calls - total_errors) / total_calls) * 100
            
            return {
                'operations': {
                    'total': total_operations,
                    'total_calls': total_calls,
                    'total_errors': total_errors,
                    'overall_success_rate': overall_success_rate
                },
                'system': self.get_system_metrics(),
                'top_operations': self._get_top_operations(),
                'slowest_operations': self._get_slowest_operations(),
                'error_prone_operations': self._get_error_prone_operations()
            }
    
    def _check_thresholds(self, operation: str, duration: float, success: bool):
        """Check performance thresholds and trigger alerts"""
        alerts = []
        
        # Check duration threshold
        if duration > self.thresholds['duration']['critical']:
            alerts.append({
                'level': 'critical',
                'type': 'duration',
                'operation': operation,
                'value': duration,
                'threshold': self.thresholds['duration']['critical']
            })
        elif duration > self.thresholds['duration']['warning']:
            alerts.append({
                'level': 'warning',
                'type': 'duration',
                'operation': operation,
                'value': duration,
                'threshold': self.thresholds['duration']['warning']
            })
        
        # Check error rate threshold
        if operation in self.operation_metrics:
            metrics = self.operation_metrics[operation]
            error_rate = 100 - metrics.get_success_rate()
            
            if error_rate > self.thresholds['error_rate']['critical']:
                alerts.append({
                    'level': 'critical',
                    'type': 'error_rate',
                    'operation': operation,
                    'value': error_rate,
                    'threshold': self.thresholds['error_rate']['critical']
                })
            elif error_rate > self.thresholds['error_rate']['warning']:
                alerts.append({
                    'level': 'warning',
                    'type': 'error_rate',
                    'operation': operation,
                    'value': error_rate,
                    'threshold': self.thresholds['error_rate']['warning']
                })
        
        # Trigger alerts
        for alert in alerts:
            self._trigger_alert(alert)
    
    def _trigger_alert(self, alert: Dict[str, Any]):
        """Trigger performance alert"""
        self.logger.warning(f"Performance alert: {alert}")
        
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                self.logger.error(f"Error in alert callback: {e}")
    
    def _get_top_operations(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Get top operations by call count"""
        sorted_ops = sorted(
            self.operation_metrics.values(),
            key=lambda x: x.total_calls,
            reverse=True
        )
        
        return [
            {
                'operation': op.operation,
                'total_calls': op.total_calls,
                'avg_duration': op.avg_duration,
                'success_rate': op.get_success_rate()
            }
            for op in sorted_ops[:limit]
        ]
    
    def _get_slowest_operations(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Get slowest operations by average duration"""
        sorted_ops = sorted(
            self.operation_metrics.values(),
            key=lambda x: x.avg_duration,
            reverse=True
        )
        
        return [
            {
                'operation': op.operation,
                'avg_duration': op.avg_duration,
                'total_calls': op.total_calls,
                'success_rate': op.get_success_rate()
            }
            for op in sorted_ops[:limit]
        ]
    
    def _get_error_prone_operations(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Get operations with highest error rates"""
        error_rates = []
        for op in self.operation_metrics.values():
            if op.total_calls > 0:
                error_rate = 100 - op.get_success_rate()
                error_rates.append((op, error_rate))
        
        sorted_ops = sorted(error_rates, key=lambda x: x[1], reverse=True)
        
        return [
            {
                'operation': op.operation,
                'error_rate': error_rate,
                'total_calls': op.total_calls,
                'error_count': op.error_count
            }
            for op, error_rate in sorted_ops[:limit]
        ]
    
    def reset_metrics(self, operation: Optional[str] = None):
        """Reset performance metrics"""
        with self._lock:
            if operation:
                if operation in self.operation_metrics:
                    del self.operation_metrics[operation]
            else:
                self.operation_metrics.clear()
        
        self.logger.info(f"Reset metrics for {operation or 'all operations'}")


# Global performance monitor instance
performance_monitor = PerformanceMonitor()


def monitor_performance(operation: Optional[str] = None):
    """
    Decorator for monitoring function performance
    
    Args:
        operation: Custom operation name (defaults to function name)
    """
    def decorator(func):
        op_name = operation or func.__name__
        
        @wraps(func)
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
                performance_monitor.record_operation(op_name, duration, success)
        
        return wrapper
    return decorator 