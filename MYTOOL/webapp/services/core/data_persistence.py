"""
Data Persistence Layer

Provides abstraction over different storage backends with data versioning,
integrity checks, and migration support.
"""

import json
import pickle
import os
import threading
import hashlib
from typing import Any, Dict, List, Optional, Union, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import logging
from pathlib import Path
import shutil


class StorageType(Enum):
    """Storage backend types"""
    JSON = "json"
    PICKLE = "pickle"
    SQLITE = "sqlite"
    REDIS = "redis"


@dataclass
class DataVersion:
    """Represents a data version with metadata"""
    version: int
    timestamp: datetime
    checksum: str
    metadata: Dict[str, Any]
    migration_applied: bool = False


@dataclass
class StorageConfig:
    """Configuration for storage backend"""
    storage_type: StorageType
    path: str
    compression: bool = False
    encryption: bool = False
    backup_enabled: bool = True
    max_versions: int = 10


class DataIntegrityError(Exception):
    """Raised when data integrity check fails"""
    pass


class JSONStorage:
    """JSON-based storage backend"""
    
    def __init__(self, config: StorageConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self._lock = threading.RLock()
        
        # Ensure storage directory exists
        os.makedirs(config.path, exist_ok=True)
        
        # Create backup directory if enabled
        if config.backup_enabled:
            backup_path = os.path.join(config.path, "backups")
            os.makedirs(backup_path, exist_ok=True)
    
    def save(self, key: str, data: Any, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Save data to JSON storage"""
        try:
            with self._lock:
                # Create data entry
                entry = {
                    'data': data,
                    'metadata': metadata or {},
                    'timestamp': datetime.now().isoformat(),
                    'checksum': self._calculate_checksum(data)
                }
                
                # Save to file
                file_path = os.path.join(self.config.path, f"{key}.json")
                with open(file_path, 'w') as f:
                    json.dump(entry, f, indent=2, default=str)
                
                # Create backup if enabled
                if self.config.backup_enabled:
                    self._create_backup(key, entry)
                
                self.logger.debug(f"Saved data for key: {key}")
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to save data for key {key}: {e}")
            return False
    
    def load(self, key: str) -> Optional[Any]:
        """Load data from JSON storage"""
        try:
            file_path = os.path.join(self.config.path, f"{key}.json")
            if not os.path.exists(file_path):
                return None
            
            with open(file_path, 'r') as f:
                entry = json.load(f)
            
            # Verify checksum
            if entry.get('checksum') != self._calculate_checksum(entry['data']):
                raise DataIntegrityError(f"Checksum mismatch for key: {key}")
            
            self.logger.debug(f"Loaded data for key: {key}")
            return entry['data']
            
        except Exception as e:
            self.logger.error(f"Failed to load data for key {key}: {e}")
            return None
    
    def delete(self, key: str) -> bool:
        """Delete data from JSON storage"""
        try:
            file_path = os.path.join(self.config.path, f"{key}.json")
            if os.path.exists(file_path):
                os.remove(file_path)
                self.logger.debug(f"Deleted data for key: {key}")
                return True
            return False
        except Exception as e:
            self.logger.error(f"Failed to delete data for key {key}: {e}")
            return False
    
    def list_keys(self) -> List[str]:
        """List all keys in storage"""
        try:
            keys = []
            for filename in os.listdir(self.config.path):
                if filename.endswith('.json'):
                    keys.append(filename[:-5])  # Remove .json extension
            return keys
        except Exception as e:
            self.logger.error(f"Failed to list keys: {e}")
            return []
    
    def _calculate_checksum(self, data: Any) -> str:
        """Calculate checksum for data integrity"""
        data_str = json.dumps(data, sort_keys=True, default=str)
        return hashlib.md5(data_str.encode()).hexdigest()
    
    def _create_backup(self, key: str, entry: Dict[str, Any]):
        """Create backup of data"""
        try:
            backup_dir = os.path.join(self.config.path, "backups")
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = os.path.join(backup_dir, f"{key}_{timestamp}.json")
            
            with open(backup_file, 'w') as f:
                json.dump(entry, f, indent=2, default=str)
                
        except Exception as e:
            self.logger.error(f"Failed to create backup for key {key}: {e}")


class PickleStorage:
    """Pickle-based storage backend"""
    
    def __init__(self, config: StorageConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self._lock = threading.RLock()
        
        os.makedirs(config.path, exist_ok=True)
    
    def save(self, key: str, data: Any, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Save data to pickle storage"""
        try:
            with self._lock:
                entry = {
                    'data': data,
                    'metadata': metadata or {},
                    'timestamp': datetime.now(),
                    'checksum': self._calculate_checksum(data)
                }
                
                file_path = os.path.join(self.config.path, f"{key}.pkl")
                with open(file_path, 'wb') as f:
                    pickle.dump(entry, f)
                
                self.logger.debug(f"Saved data for key: {key}")
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to save data for key {key}: {e}")
            return False
    
    def load(self, key: str) -> Optional[Any]:
        """Load data from pickle storage"""
        try:
            file_path = os.path.join(self.config.path, f"{key}.pkl")
            if not os.path.exists(file_path):
                return None
            
            with open(file_path, 'rb') as f:
                entry = pickle.load(f)
            
            # Verify checksum
            if entry.get('checksum') != self._calculate_checksum(entry['data']):
                raise DataIntegrityError(f"Checksum mismatch for key: {key}")
            
            self.logger.debug(f"Loaded data for key: {key}")
            return entry['data']
            
        except Exception as e:
            self.logger.error(f"Failed to load data for key {key}: {e}")
            return None
    
    def delete(self, key: str) -> bool:
        """Delete data from pickle storage"""
        try:
            file_path = os.path.join(self.config.path, f"{key}.pkl")
            if os.path.exists(file_path):
                os.remove(file_path)
                self.logger.debug(f"Deleted data for key: {key}")
                return True
            return False
        except Exception as e:
            self.logger.error(f"Failed to delete data for key {key}: {e}")
            return False
    
    def list_keys(self) -> List[str]:
        """List all keys in storage"""
        try:
            keys = []
            for filename in os.listdir(self.config.path):
                if filename.endswith('.pkl'):
                    keys.append(filename[:-4])  # Remove .pkl extension
            return keys
        except Exception as e:
            self.logger.error(f"Failed to list keys: {e}")
            return []
    
    def _calculate_checksum(self, data: Any) -> str:
        """Calculate checksum for data integrity"""
        data_bytes = pickle.dumps(data)
        return hashlib.md5(data_bytes).hexdigest()


class DataPersistenceManager:
    """
    Manages data persistence across different storage backends.
    
    Features:
    - Multiple storage backends (JSON, Pickle, SQLite, Redis)
    - Data versioning and migration
    - Integrity checks and validation
    - Automatic backups
    - Performance optimization
    """
    
    def __init__(self, default_config: Optional[StorageConfig] = None):
        self.default_config = default_config or StorageConfig(
            storage_type=StorageType.JSON,
            path="data_storage"
        )
        
        self.storage_backends: Dict[str, Union[JSONStorage, PickleStorage]] = {}
        self.logger = logging.getLogger(__name__)
        
        # Initialize default storage
        self._init_storage_backend("default", self.default_config)
    
    def _init_storage_backend(self, name: str, config: StorageConfig):
        """Initialize a storage backend"""
        if config.storage_type == StorageType.JSON:
            self.storage_backends[name] = JSONStorage(config)
        elif config.storage_type == StorageType.PICKLE:
            self.storage_backends[name] = PickleStorage(config)
        else:
            raise ValueError(f"Unsupported storage type: {config.storage_type}")
    
    def add_storage_backend(self, name: str, config: StorageConfig):
        """Add a new storage backend"""
        self._init_storage_backend(name, config)
        self.logger.info(f"Added storage backend: {name} ({config.storage_type.value})")
    
    def save(self, key: str, data: Any, backend: str = "default",
             metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Save data to specified backend"""
        if backend not in self.storage_backends:
            self.logger.error(f"Storage backend not found: {backend}")
            return False
        
        return self.storage_backends[backend].save(key, data, metadata)
    
    def load(self, key: str, backend: str = "default") -> Optional[Any]:
        """Load data from specified backend"""
        if backend not in self.storage_backends:
            self.logger.error(f"Storage backend not found: {backend}")
            return None
        
        return self.storage_backends[backend].load(key)
    
    def delete(self, key: str, backend: str = "default") -> bool:
        """Delete data from specified backend"""
        if backend not in self.storage_backends:
            self.logger.error(f"Storage backend not found: {backend}")
            return False
        
        return self.storage_backends[backend].delete(key)
    
    def list_keys(self, backend: str = "default") -> List[str]:
        """List all keys in specified backend"""
        if backend not in self.storage_backends:
            self.logger.error(f"Storage backend not found: {backend}")
            return []
        
        return self.storage_backends[backend].list_keys()
    
    def migrate_data(self, source_backend: str, target_backend: str,
                    keys: Optional[List[str]] = None) -> bool:
        """Migrate data between backends"""
        try:
            if source_backend not in self.storage_backends:
                raise ValueError(f"Source backend not found: {source_backend}")
            
            if target_backend not in self.storage_backends:
                raise ValueError(f"Target backend not found: {target_backend}")
            
            source_keys = keys or self.list_keys(source_backend)
            
            for key in source_keys:
                data = self.load(key, source_backend)
                if data is not None:
                    success = self.save(key, data, target_backend)
                    if success:
                        self.logger.info(f"Migrated key: {key}")
                    else:
                        self.logger.error(f"Failed to migrate key: {key}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Migration failed: {e}")
            return False
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """Get storage statistics"""
        stats = {
            'backends': {},
            'total_keys': 0
        }
        
        for name, backend in self.storage_backends.items():
            keys = backend.list_keys()
            stats['backends'][name] = {
                'type': type(backend).__name__,
                'key_count': len(keys)
            }
            stats['total_keys'] += len(keys)
        
        return stats


# Global data persistence manager instance
data_persistence_manager = DataPersistenceManager() 