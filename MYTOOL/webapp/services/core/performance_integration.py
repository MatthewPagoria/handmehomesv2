"""
Performance Integration Layer

Integrates memory optimization and performance enhancements into existing code.
"""

import functools
import logging
import time
import sys
import os
from typing import Any, Dict, Optional
import pandas as pd

# Add parent directories to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

try:
    from .memory_optimizer import memory_optimizer
    from .unified_cache_manager import unified_cache
    from .optimized_scraper_service import optimized_scraper
    OPTIMIZATIONS_AVAILABLE = True
except ImportError:
    OPTIMIZATIONS_AVAILABLE = False
    memory_optimizer = None
    unified_cache = None
    optimized_scraper = None


class PerformanceIntegration:
    """Performance integration manager"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.enabled = OPTIMIZATIONS_AVAILABLE
        self.stats = {
            'enhanced_calls': 0,
            'legacy_fallbacks': 0,
            'performance_gains': []
        }
        
        if self.enabled:
            self.logger.info("Performance optimizations available")
        else:
            self.logger.warning("Performance optimizations not available")
    
    def optimize_analyze_property(self, original_function):
        """Create optimized wrapper for analyze_property_from_flask"""
        @functools.wraps(original_function)
        def optimized_wrapper(address, **kwargs):
            start_time = time.time()
            
            try:
                if optimized_scraper:
                    # Use optimized analysis
                    result = optimized_scraper.analyze_property_fast(address, **kwargs)
                    
                    if result and 'error' not in result:
                        self.stats['enhanced_calls'] += 1
                        self.stats['performance_gains'].append(time.time() - start_time)
                        
                        # Track with memory optimizer
                        if memory_optimizer:
                            memory_optimizer.track_object(result, f"analysis_{address}_{time.time()}")
                        
                        return result
                
                # Fallback to original
                self.stats['legacy_fallbacks'] += 1
                return original_function(address, **kwargs)
                
            except Exception as e:
                self.logger.warning(f"Optimized analysis failed: {e}")
                self.stats['legacy_fallbacks'] += 1
                return original_function(address, **kwargs)
        
        return optimized_wrapper
    
    def optimize_scrape_property(self, original_function):
        """Create optimized wrapper for scraping functions"""
        @functools.wraps(original_function)
        def optimized_wrapper(location: str, **kwargs) -> pd.DataFrame:
            try:
                if optimized_scraper:
                    result = optimized_scraper.scrape_property_legacy(location, **kwargs)
                    
                    if not result.empty:
                        self.stats['enhanced_calls'] += 1
                        return result
                
                # Fallback to original
                self.stats['legacy_fallbacks'] += 1
                return original_function(location, **kwargs)
                
            except Exception as e:
                self.logger.warning(f"Optimized scraping failed: {e}")
                self.stats['legacy_fallbacks'] += 1
                return original_function(location, **kwargs)
        
        return optimized_wrapper
    
    def get_stats(self) -> Dict[str, Any]:
        """Get integration statistics"""
        total_calls = self.stats['enhanced_calls'] + self.stats['legacy_fallbacks']
        enhancement_rate = (self.stats['enhanced_calls'] / max(total_calls, 1)) * 100
        
        avg_time = 0
        if self.stats['performance_gains']:
            avg_time = sum(self.stats['performance_gains']) / len(self.stats['performance_gains'])
        
        return {
            'enabled': self.enabled,
            'enhanced_calls': self.stats['enhanced_calls'],
            'legacy_fallbacks': self.stats['legacy_fallbacks'],
            'enhancement_rate_percent': enhancement_rate,
            'avg_response_time_s': avg_time,
            'memory_stats': memory_optimizer.get_memory_stats() if memory_optimizer else {},
            'cache_stats': unified_cache.get_stats() if unified_cache else {}
        }
    
    def cleanup(self):
        """Force cleanup of all optimization systems"""
        if memory_optimizer:
            memory_optimizer.force_cleanup()
        
        if unified_cache:
            unified_cache.optimize()
        
        if optimized_scraper:
            optimized_scraper.cleanup()


# Global integration manager
performance_integration = PerformanceIntegration()


def patch_dataframe_operations():
    """Optimize pandas operations globally"""
    try:
        import pandas as pd
        
        original_concat = pd.concat
        
        @functools.wraps(original_concat)
        def memory_efficient_concat(objs, **kwargs):
            if isinstance(objs, list) and len(objs) > 50:
                # Process in chunks to avoid memory issues
                result = pd.DataFrame()
                for i in range(0, len(objs), 25):
                    chunk = objs[i:i+25]
                    chunk_result = original_concat(chunk, **kwargs)
                    result = original_concat([result, chunk_result], **kwargs)
                return result
            else:
                return original_concat(objs, **kwargs)
        
        pd.concat = memory_efficient_concat
        logging.getLogger(__name__).info("Applied DataFrame optimizations")
        
    except Exception as e:
        logging.getLogger(__name__).error(f"Failed to optimize DataFrames: {e}")


def apply_optimizations():
    """Apply global optimizations"""
    if OPTIMIZATIONS_AVAILABLE:
        patch_dataframe_operations()
        
        # Start background cleanup
        import threading
        
        def background_cleanup():
            while True:
                try:
                    time.sleep(300)  # Every 5 minutes
                    performance_integration.cleanup()
                except Exception as e:
                    logging.getLogger(__name__).error(f"Background cleanup error: {e}")
        
        cleanup_thread = threading.Thread(target=background_cleanup, daemon=True)
        cleanup_thread.start()
        
        logging.getLogger(__name__).info("Global optimizations applied")


# Apply on import
apply_optimizations()


__all__ = ['PerformanceIntegration', 'performance_integration', 'apply_optimizations'] 