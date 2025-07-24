"""
Advanced Logging System

Provides structured logging, log aggregation, performance tracking, and error correlation
across the entire real estate investment analysis pipeline.
"""

import logging
import logging.handlers
import json
import time
import threading
import os
import sys
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import traceback
import uuid
from contextlib import contextmanager


class LogLevel(Enum):
    """Log levels with numeric values"""
    DEBUG = logging.DEBUG
    INFO = logging.INFO
    WARNING = logging.WARNING
    ERROR = logging.ERROR
    CRITICAL = logging.CRITICAL


@dataclass
class LogContext:
    """Context information for structured logging"""
    request_id: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    operation: Optional[str] = None
    component: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class StructuredFormatter(logging.Formatter):
    """Structured JSON formatter for logs"""
    
    def format(self, record):
        # Create structured log entry
        log_entry = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # Add context if available
        if hasattr(record, 'context'):
            log_entry['context'] = asdict(record.context)
        
        # Add exception info
        if record.exc_info:
            log_entry['exception'] = {
                'type': record.exc_info[0].__name__,
                'message': str(record.exc_info[1]),
                'traceback': traceback.format_exception(*record.exc_info)
            }
        
        # Add extra fields
        for key, value in record.__dict__.items():
            if key not in ['name', 'msg', 'args', 'levelname', 'levelno', 'pathname',
                          'filename', 'module', 'lineno', 'funcName', 'created',
                          'msecs', 'relativeCreated', 'thread', 'threadName',
                          'processName', 'process', 'getMessage', 'exc_info',
                          'exc_text', 'stack_info', 'context']:
                log_entry[key] = value
        
        return json.dumps(log_entry, default=str)


class PerformanceLogger:
    """Performance logging and monitoring"""
    
    def __init__(self, logger: logging.Logger):
        self.logger = logger
        self._metrics: Dict[str, List[float]] = {}
        self._lock = threading.Lock()
    
    def log_operation(self, operation: str, duration: float, success: bool = True,
                     metadata: Optional[Dict[str, Any]] = None):
        """Log operation performance"""
        with self._lock:
            if operation not in self._metrics:
                self._metrics[operation] = []
            self._metrics[operation].append(duration)
        
        log_data = {
            'operation': operation,
            'duration_ms': duration * 1000,
            'success': success,
            'metadata': metadata or {}
        }
        
        if success:
            self.logger.info(f"Operation completed", extra={'performance': log_data})
        else:
            self.logger.warning(f"Operation failed", extra={'performance': log_data})
    
    def get_metrics(self, operation: Optional[str] = None) -> Dict[str, Any]:
        """Get performance metrics"""
        with self._lock:
            if operation:
                if operation not in self._metrics:
                    return {}
                
                durations = self._metrics[operation]
                return {
                    'operation': operation,
                    'count': len(durations),
                    'avg_duration_ms': sum(durations) / len(durations) * 1000,
                    'min_duration_ms': min(durations) * 1000,
                    'max_duration_ms': max(durations) * 1000,
                    'total_duration_ms': sum(durations) * 1000
                }
            else:
                return {
                    op: self.get_metrics(op) for op in self._metrics.keys()
                }
    
    @contextmanager
    def time_operation(self, operation: str, metadata: Optional[Dict[str, Any]] = None):
        """Context manager for timing operations"""
        start_time = time.time()
        success = True
        
        try:
            yield
        except Exception:
            success = False
            raise
        finally:
            duration = time.time() - start_time
            self.log_operation(operation, duration, success, metadata)


class ErrorTracker:
    """Error tracking and correlation"""
    
    def __init__(self, logger: logging.Logger):
        self.logger = logger
        self._error_counts: Dict[str, int] = {}
        self._error_contexts: Dict[str, List[Dict[str, Any]]] = {}
        self._lock = threading.Lock()
    
    def track_error(self, error: Exception, context: Optional[LogContext] = None,
                   metadata: Optional[Dict[str, Any]] = None):
        """Track an error with context"""
        error_key = f"{type(error).__name__}:{str(error)}"
        
        with self._lock:
            if error_key not in self._error_counts:
                self._error_counts[error_key] = 0
                self._error_contexts[error_key] = []
            
            self._error_counts[error_key] += 1
            
            error_info = {
                'timestamp': datetime.now().isoformat(),
                'count': self._error_counts[error_key],
                'context': asdict(context) if context else None,
                'metadata': metadata or {},
                'traceback': traceback.format_exc()
            }
            
            self._error_contexts[error_key].append(error_info)
            
            # Keep only last 10 contexts per error
            if len(self._error_contexts[error_key]) > 10:
                self._error_contexts[error_key] = self._error_contexts[error_key][-10:]
        
        # Log the error
        self.logger.error(
            f"Error tracked: {error_key} (count: {self._error_counts[error_key]})",
            extra={
                'error_key': error_key,
                'error_count': self._error_counts[error_key],
                'context': asdict(context) if context else None,
                'metadata': metadata or {}
            },
            exc_info=True
        )
    
    def get_error_summary(self) -> Dict[str, Any]:
        """Get error tracking summary"""
        with self._lock:
            return {
                'total_errors': sum(self._error_counts.values()),
                'unique_errors': len(self._error_counts),
                'error_counts': self._error_counts.copy(),
                'recent_contexts': {
                    error: contexts[-3:] if contexts else []
                    for error, contexts in self._error_contexts.items()
                }
            }


class LoggerFactory:
    """
    Factory for creating and managing loggers with advanced features.
    
    Features:
    - Structured JSON logging
    - Performance monitoring
    - Error tracking and correlation
    - Log rotation and archival
    - Context-aware logging
    - Log aggregation
    """
    
    def __init__(self, log_dir: str = "logs", max_log_size_mb: int = 100):
        self.log_dir = log_dir
        self.max_log_size_bytes = max_log_size_mb * 1024 * 1024
        self.loggers: Dict[str, logging.Logger] = {}
        self.performance_loggers: Dict[str, PerformanceLogger] = {}
        self.error_trackers: Dict[str, ErrorTracker] = {}
        
        # Ensure log directory exists
        os.makedirs(log_dir, exist_ok=True)
        
        # Create root logger
        self._setup_root_logger()
    
    def get_logger(self, name: str, level: LogLevel = LogLevel.INFO) -> logging.Logger:
        """Get or create a logger with the specified name"""
        if name in self.loggers:
            return self.loggers[name]
        
        logger = logging.getLogger(name)
        logger.setLevel(level.value)
        
        # Avoid duplicate handlers
        if not logger.handlers:
            self._setup_logger_handlers(logger, name)
        
        self.loggers[name] = logger
        return logger
    
    def get_performance_logger(self, name: str) -> PerformanceLogger:
        """Get performance logger for a component"""
        if name not in self.performance_loggers:
            logger = self.get_logger(f"{name}.performance")
            self.performance_loggers[name] = PerformanceLogger(logger)
        
        return self.performance_loggers[name]
    
    def get_error_tracker(self, name: str) -> ErrorTracker:
        """Get error tracker for a component"""
        if name not in self.error_trackers:
            logger = self.get_logger(f"{name}.errors")
            self.error_trackers[name] = ErrorTracker(logger)
        
        return self.error_trackers[name]
    
    def log_with_context(self, logger_name: str, level: LogLevel, message: str,
                        context: Optional[LogContext] = None, **kwargs):
        """Log message with context"""
        logger = self.get_logger(logger_name, level)
        
        extra = kwargs.copy()
        if context:
            extra['context'] = asdict(context)
        
        if level == LogLevel.DEBUG:
            logger.debug(message, extra=extra)
        elif level == LogLevel.INFO:
            logger.info(message, extra=extra)
        elif level == LogLevel.WARNING:
            logger.warning(message, extra=extra)
        elif level == LogLevel.ERROR:
            logger.error(message, extra=extra)
        elif level == LogLevel.CRITICAL:
            logger.critical(message, extra=extra)
    
    def _setup_root_logger(self):
        """Setup root logger configuration"""
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.INFO)
        
        # Clear existing handlers
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)
        
        # Add console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(console_formatter)
        root_logger.addHandler(console_handler)
    
    def _setup_logger_handlers(self, logger: logging.Logger, name: str):
        """Setup handlers for a specific logger"""
        # File handler with rotation
        log_file = os.path.join(self.log_dir, f"{name}.log")
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=self.max_log_size_bytes,
            backupCount=5
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(StructuredFormatter())
        logger.addHandler(file_handler)
        
        # Error file handler
        error_file = os.path.join(self.log_dir, f"{name}.error.log")
        error_handler = logging.handlers.RotatingFileHandler(
            error_file,
            maxBytes=self.max_log_size_bytes,
            backupCount=5
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(StructuredFormatter())
        logger.addHandler(error_handler)
    
    def get_log_stats(self) -> Dict[str, Any]:
        """Get logging statistics"""
        stats = {
            'loggers': len(self.loggers),
            'performance_loggers': len(self.performance_loggers),
            'error_trackers': len(self.error_trackers),
            'log_files': []
        }
        
        # Count log files
        if os.path.exists(self.log_dir):
            for filename in os.listdir(self.log_dir):
                if filename.endswith('.log'):
                    file_path = os.path.join(self.log_dir, filename)
                    stats['log_files'].append({
                        'name': filename,
                        'size_mb': os.path.getsize(file_path) / (1024 * 1024)
                    })
        
        return stats


# Global logger factory instance
logger_factory = LoggerFactory()


def get_logger(name: str, level: LogLevel = LogLevel.INFO) -> logging.Logger:
    """Get a logger instance"""
    return logger_factory.get_logger(name, level)


def get_performance_logger(name: str) -> PerformanceLogger:
    """Get a performance logger instance"""
    return logger_factory.get_performance_logger(name)


def get_error_tracker(name: str) -> ErrorTracker:
    """Get an error tracker instance"""
    return logger_factory.get_error_tracker(name)


@contextmanager
def log_operation(operation: str, component: str, context: Optional[LogContext] = None):
    """Context manager for logging operations with performance tracking"""
    perf_logger = get_performance_logger(component)
    logger = get_logger(f"{component}.operations")
    
    start_time = time.time()
    success = True
    
    try:
        logger.info(f"Starting operation: {operation}", 
                   extra={'context': asdict(context) if context else None})
        yield
    except Exception as e:
        success = False
        error_tracker = get_error_tracker(component)
        error_tracker.track_error(e, context)
        logger.error(f"Operation failed: {operation}", 
                    extra={'context': asdict(context) if context else None},
                    exc_info=True)
        raise
    finally:
        duration = time.time() - start_time
        perf_logger.log_operation(operation, duration, success)
        
        if success:
            logger.info(f"Completed operation: {operation} in {duration:.2f}s",
                       extra={'context': asdict(context) if context else None}) 