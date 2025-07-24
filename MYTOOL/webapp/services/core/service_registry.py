"""
Service Registry

Provides dependency injection, service discovery, and lifecycle management
for all application services in the real estate investment analysis pipeline.
"""

import threading
from typing import Any, Dict, List, Optional, Type, Callable
from dataclasses import dataclass
from enum import Enum
import logging
import time
from contextlib import contextmanager


class ServiceState(Enum):
    """Service lifecycle states"""
    UNINITIALIZED = "uninitialized"
    INITIALIZING = "initializing"
    RUNNING = "running"
    STOPPING = "stopping"
    STOPPED = "stopped"
    ERROR = "error"


@dataclass
class ServiceInfo:
    """Information about a registered service"""
    name: str
    service_type: Type
    instance: Any
    state: ServiceState
    dependencies: List[str]
    config: Dict[str, Any]
    created_at: float
    last_accessed: float


class ServiceRegistry:
    """
    Central service registry for dependency injection and service management.
    
    Features:
    - Service registration and discovery
    - Dependency injection
    - Service lifecycle management
    - Configuration management
    - Service health monitoring
    """
    
    def __init__(self):
        self.services: Dict[str, ServiceInfo] = {}
        self.service_factories: Dict[str, Callable] = {}
        self.configurations: Dict[str, Dict[str, Any]] = {}
        self.logger = logging.getLogger(__name__)
        self._lock = threading.RLock()
    
    def register_service(self, name: str, service_type: Type, 
                        factory: Optional[Callable] = None,
                        dependencies: Optional[List[str]] = None,
                        config: Optional[Dict[str, Any]] = None):
        """Register a service with the registry"""
        with self._lock:
            if name in self.services:
                self.logger.warning(f"Service {name} already registered, overwriting")
            
            self.service_factories[name] = factory or service_type
            self.configurations[name] = config or {}
            
            if dependencies:
                # Validate dependencies exist
                for dep in dependencies:
                    if dep not in self.service_factories:
                        self.logger.warning(f"Service {name} depends on {dep} which is not registered")
            
            self.logger.info(f"Registered service: {name} ({service_type.__name__})")
    
    def get_service(self, name: str) -> Optional[Any]:
        """Get a service instance, creating it if necessary"""
        with self._lock:
            if name not in self.service_factories:
                self.logger.error(f"Service {name} not registered")
                return None
            
            # Check if service already exists
            if name in self.services:
                service_info = self.services[name]
                service_info.last_accessed = time.time()
                return service_info.instance
            
            # Create new service instance
            try:
                self.logger.info(f"Creating service instance: {name}")
                
                factory = self.service_factories[name]
                config = self.configurations[name]
                dependencies = self._get_service_dependencies(name)
                
                # Create service with dependencies
                if dependencies:
                    dep_instances = {}
                    for dep_name in dependencies:
                        dep_instance = self.get_service(dep_name)
                        if dep_instance is None:
                            raise Exception(f"Failed to resolve dependency {dep_name} for service {name}")
                        dep_instances[dep_name] = dep_instance
                    
                    # Create service with dependencies
                    if hasattr(factory, '__call__'):
                        instance = factory(**dep_instances, **config)
                    else:
                        instance = factory
                else:
                    # Create service without dependencies
                    if hasattr(factory, '__call__'):
                        instance = factory(**config)
                    else:
                        instance = factory
                
                # Register service instance
                service_info = ServiceInfo(
                    name=name,
                    service_type=type(instance),
                    instance=instance,
                    state=ServiceState.RUNNING,
                    dependencies=dependencies or [],
                    config=config,
                    created_at=time.time(),
                    last_accessed=time.time()
                )
                
                self.services[name] = service_info
                self.logger.info(f"Created service instance: {name}")
                
                return instance
                
            except Exception as e:
                self.logger.error(f"Failed to create service {name}: {e}")
                
                # Register failed service
                service_info = ServiceInfo(
                    name=name,
                    service_type=self.service_factories[name],
                    instance=None,
                    state=ServiceState.ERROR,
                    dependencies=dependencies or [],
                    config=config,
                    created_at=time.time(),
                    last_accessed=time.time()
                )
                
                self.services[name] = service_info
                return None
    
    def get_service_info(self, name: str) -> Optional[ServiceInfo]:
        """Get service information"""
        with self._lock:
            return self.services.get(name)
    
    def list_services(self) -> List[str]:
        """List all registered services"""
        with self._lock:
            return list(self.service_factories.keys())
    
    def list_instances(self) -> List[str]:
        """List all service instances"""
        with self._lock:
            return list(self.services.keys())
    
    def remove_service(self, name: str) -> bool:
        """Remove a service from the registry"""
        with self._lock:
            if name in self.services:
                # Check if other services depend on this one
                dependents = self._get_dependent_services(name)
                if dependents:
                    self.logger.warning(f"Cannot remove service {name}, dependencies: {dependents}")
                    return False
                
                del self.services[name]
            
            if name in self.service_factories:
                del self.service_factories[name]
            
            if name in self.configurations:
                del self.configurations[name]
            
            self.logger.info(f"Removed service: {name}")
            return True
    
    def update_config(self, name: str, config: Dict[str, Any]):
        """Update service configuration"""
        with self._lock:
            if name in self.configurations:
                self.configurations[name].update(config)
                self.logger.info(f"Updated config for service: {name}")
            else:
                self.logger.warning(f"Service {name} not found for config update")
    
    def get_config(self, name: str) -> Dict[str, Any]:
        """Get service configuration"""
        with self._lock:
            return self.configurations.get(name, {})
    
    def health_check(self, name: str) -> Dict[str, Any]:
        """Perform health check on a service"""
        service_info = self.get_service_info(name)
        if not service_info:
            return {
                'name': name,
                'status': 'not_found',
                'error': 'Service not registered'
            }
        
        health_info = {
            'name': name,
            'state': service_info.state.value,
            'created_at': service_info.created_at,
            'last_accessed': service_info.last_accessed,
            'dependencies': service_info.dependencies
        }
        
        if service_info.state == ServiceState.ERROR:
            health_info['status'] = 'error'
            health_info['error'] = 'Service in error state'
        elif service_info.state == ServiceState.RUNNING:
            health_info['status'] = 'healthy'
        else:
            health_info['status'] = 'unhealthy'
            health_info['error'] = f'Service in {service_info.state.value} state'
        
        return health_info
    
    def get_registry_stats(self) -> Dict[str, Any]:
        """Get registry statistics"""
        with self._lock:
            total_services = len(self.service_factories)
            total_instances = len(self.services)
            
            state_counts = {}
            for service_info in self.services.values():
                state = service_info.state.value
                state_counts[state] = state_counts.get(state, 0) + 1
            
            return {
                'total_services': total_services,
                'total_instances': total_instances,
                'state_counts': state_counts,
                'services': list(self.service_factories.keys()),
                'instances': list(self.services.keys())
            }
    
    def _get_service_dependencies(self, name: str) -> List[str]:
        """Get dependencies for a service"""
        # This is a simplified implementation
        # In a real system, you might use type hints or metadata
        return []
    
    def _get_dependent_services(self, name: str) -> List[str]:
        """Get services that depend on the given service"""
        dependents = []
        for service_info in self.services.values():
            if name in service_info.dependencies:
                dependents.append(service_info.name)
        return dependents
    
    @contextmanager
    def service_context(self, name: str):
        """Context manager for service lifecycle"""
        service = self.get_service(name)
        try:
            yield service
        finally:
            # Cleanup if needed
            pass


# Global service registry instance
service_registry = ServiceRegistry()


def register_service(name: str, dependencies: Optional[List[str]] = None, config: Optional[Dict[str, Any]] = None):
    """Decorator for registering services"""
    def decorator(cls):
        service_registry.register_service(name, cls, dependencies=dependencies, config=config)
        return cls
    return decorator


def inject_service(name: str):
    """Decorator for injecting service dependencies"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            service = service_registry.get_service(name)
            if service is None:
                raise Exception(f"Failed to inject service: {name}")
            return func(service, *args, **kwargs)
        return wrapper
    return decorator 