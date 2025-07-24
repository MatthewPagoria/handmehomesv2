"""
State Management System

Provides centralized state management for the real estate investment analysis pipeline.
Handles session state, scraped data lifecycle, and analysis results persistence.
"""

import json
import os
import threading
import time
from typing import Dict, Any, Optional, List, Union
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import uuid
import logging
from collections import defaultdict
import pickle
import hashlib


class StateType(Enum):
    """Types of state that can be managed"""
    SESSION = "session"
    SCRAPED_DATA = "scraped_data"
    ANALYSIS_RESULT = "analysis_result"
    USER_PREFERENCE = "user_preference"
    CACHE_ENTRY = "cache_entry"
    BACKGROUND_JOB = "background_job"


@dataclass
class StateEntry:
    """Represents a state entry with metadata"""
    id: str
    type: StateType
    data: Any
    created_at: datetime
    updated_at: datetime
    expires_at: Optional[datetime]
    metadata: Dict[str, Any]
    version: int = 1
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            'id': self.id,
            'type': self.type.value,
            'data': self.data,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
            'metadata': self.metadata,
            'version': self.version
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'StateEntry':
        """Create from dictionary"""
        return cls(
            id=data['id'],
            type=StateType(data['type']),
            data=data['data'],
            created_at=datetime.fromisoformat(data['created_at']),
            updated_at=datetime.fromisoformat(data['updated_at']),
            expires_at=datetime.fromisoformat(data['expires_at']) if data['expires_at'] else None,
            metadata=data['metadata'],
            version=data.get('version', 1)
        )


class StateManager:
    """
    Centralized state management system for the real estate investment analysis pipeline.
    
    Features:
    - Thread-safe state operations
    - Automatic expiration and cleanup
    - State persistence and recovery
    - State versioning and rollback
    - Memory and disk-based storage
    """
    
    def __init__(self, storage_path: str = "state_storage", max_memory_entries: int = 1000):
        self.storage_path = storage_path
        self.max_memory_entries = max_memory_entries
        self._memory_storage: Dict[str, StateEntry] = {}
        self._type_index: Dict[StateType, List[str]] = defaultdict(list)
        self._lock = threading.RLock()
        self.logger = logging.getLogger(__name__)
        
        # Ensure storage directory exists
        os.makedirs(storage_path, exist_ok=True)
        
        # Start cleanup thread
        self._cleanup_thread = threading.Thread(target=self._cleanup_worker, daemon=True)
        self._cleanup_thread.start()
        
        # Load persisted state
        self._load_persisted_state()
    
    def set_state(self, 
                  state_type: StateType, 
                  data: Any, 
                  state_id: Optional[str] = None,
                  ttl_seconds: Optional[int] = None,
                  metadata: Optional[Dict[str, Any]] = None) -> str:
        """
        Set state entry
        
        Args:
            state_type: Type of state
            data: State data
            state_id: Optional custom ID
            ttl_seconds: Time to live in seconds
            metadata: Additional metadata
            
        Returns:
            State ID
        """
        with self._lock:
            state_id = state_id or str(uuid.uuid4())
            now = datetime.now()
            expires_at = now + timedelta(seconds=ttl_seconds) if ttl_seconds else None
            
            entry = StateEntry(
                id=state_id,
                type=state_type,
                data=data,
                created_at=now,
                updated_at=now,
                expires_at=expires_at,
                metadata=metadata or {}
            )
            
            # Update memory storage
            self._memory_storage[state_id] = entry
            self._type_index[state_type].append(state_id)
            
            # Persist to disk for important state types
            if state_type in [StateType.SCRAPED_DATA, StateType.ANALYSIS_RESULT]:
                self._persist_entry(entry)
            
            # Enforce memory limits
            self._enforce_memory_limits()
            
            self.logger.debug(f"Set state: {state_type.value}:{state_id}")
            return state_id
    
    def get_state(self, state_id: str) -> Optional[StateEntry]:
        """Get state entry by ID"""
        with self._lock:
            # Check memory first
            if state_id in self._memory_storage:
                entry = self._memory_storage[state_id]
                if self._is_expired(entry):
                    self._remove_entry(state_id)
                    return None
                return entry
            
            # Try to load from disk
            entry = self._load_entry(state_id)
            if entry and not self._is_expired(entry):
                self._memory_storage[state_id] = entry
                return entry
            
            return None
    
    def get_states_by_type(self, state_type: StateType, limit: Optional[int] = None) -> List[StateEntry]:
        """Get all states of a specific type"""
        with self._lock:
            state_ids = self._type_index[state_type][:limit] if limit else self._type_index[state_type]
            states = []
            
            for state_id in state_ids:
                entry = self.get_state(state_id)
                if entry:
                    states.append(entry)
            
            return states
    
    def update_state(self, state_id: str, data: Any, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Update existing state entry"""
        with self._lock:
            entry = self.get_state(state_id)
            if not entry:
                return False
            
            entry.data = data
            entry.updated_at = datetime.now()
            entry.version += 1
            
            if metadata:
                entry.metadata.update(metadata)
            
            # Persist if needed
            if entry.type in [StateType.SCRAPED_DATA, StateType.ANALYSIS_RESULT]:
                self._persist_entry(entry)
            
            self.logger.debug(f"Updated state: {state_id}")
            return True
    
    def delete_state(self, state_id: str) -> bool:
        """Delete state entry"""
        with self._lock:
            return self._remove_entry(state_id)
    
    def clear_expired(self) -> int:
        """Clear all expired entries"""
        with self._lock:
            expired_count = 0
            expired_ids = []
            
            for state_id, entry in self._memory_storage.items():
                if self._is_expired(entry):
                    expired_ids.append(state_id)
                    expired_count += 1
            
            for state_id in expired_ids:
                self._remove_entry(state_id)
            
            if expired_count > 0:
                self.logger.info(f"Cleared {expired_count} expired state entries")
            
            return expired_count
    
    def get_stats(self) -> Dict[str, Any]:
        """Get state management statistics"""
        with self._lock:
            stats = {
                'total_entries': len(self._memory_storage),
                'entries_by_type': {},
                'expired_entries': 0,
                'storage_size_mb': self._get_storage_size()
            }
            
            for state_type in StateType:
                count = len([e for e in self._memory_storage.values() if e.type == state_type])
                stats['entries_by_type'][state_type.value] = count
            
            stats['expired_entries'] = len([e for e in self._memory_storage.values() if self._is_expired(e)])
            
            return stats
    
    def _is_expired(self, entry: StateEntry) -> bool:
        """Check if entry is expired"""
        return entry.expires_at and datetime.now() > entry.expires_at
    
    def _remove_entry(self, state_id: str) -> bool:
        """Remove entry from memory and disk"""
        if state_id in self._memory_storage:
            entry = self._memory_storage[state_id]
            
            # Remove from memory
            del self._memory_storage[state_id]
            
            # Remove from type index
            if state_id in self._type_index[entry.type]:
                self._type_index[entry.type].remove(state_id)
            
            # Remove from disk
            self._remove_persisted_entry(state_id)
            
            self.logger.debug(f"Removed state: {state_id}")
            return True
        
        return False
    
    def _enforce_memory_limits(self):
        """Enforce memory storage limits"""
        if len(self._memory_storage) <= self.max_memory_entries:
            return
        
        # Remove oldest entries first
        entries = sorted(self._memory_storage.items(), key=lambda x: x[1].created_at)
        to_remove = len(entries) - self.max_memory_entries
        
        for i in range(to_remove):
            state_id, _ = entries[i]
            self._remove_entry(state_id)
    
    def _persist_entry(self, entry: StateEntry):
        """Persist entry to disk"""
        try:
            file_path = os.path.join(self.storage_path, f"{entry.id}.json")
            with open(file_path, 'w') as f:
                json.dump(entry.to_dict(), f, indent=2, default=str)
        except Exception as e:
            self.logger.error(f"Failed to persist state {entry.id}: {e}")
    
    def _load_entry(self, state_id: str) -> Optional[StateEntry]:
        """Load entry from disk"""
        try:
            file_path = os.path.join(self.storage_path, f"{state_id}.json")
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    data = json.load(f)
                    return StateEntry.from_dict(data)
        except Exception as e:
            self.logger.error(f"Failed to load state {state_id}: {e}")
        
        return None
    
    def _remove_persisted_entry(self, state_id: str):
        """Remove persisted entry from disk"""
        try:
            file_path = os.path.join(self.storage_path, f"{state_id}.json")
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception as e:
            self.logger.error(f"Failed to remove persisted state {state_id}: {e}")
    
    def _load_persisted_state(self):
        """Load all persisted state on startup"""
        try:
            for filename in os.listdir(self.storage_path):
                if filename.endswith('.json'):
                    state_id = filename[:-5]  # Remove .json extension
                    entry = self._load_entry(state_id)
                    if entry and not self._is_expired(entry):
                        self._memory_storage[state_id] = entry
                        self._type_index[entry.type].append(state_id)
            
            self.logger.info(f"Loaded {len(self._memory_storage)} persisted state entries")
        except Exception as e:
            self.logger.error(f"Failed to load persisted state: {e}")
    
    def _get_storage_size(self) -> float:
        """Get storage size in MB"""
        try:
            total_size = 0
            for filename in os.listdir(self.storage_path):
                file_path = os.path.join(self.storage_path, filename)
                if os.path.isfile(file_path):
                    total_size += os.path.getsize(file_path)
            return total_size / (1024 * 1024)  # Convert to MB
        except Exception:
            return 0.0
    
    def _cleanup_worker(self):
        """Background worker for cleanup operations"""
        while True:
            try:
                time.sleep(300)  # Run every 5 minutes
                self.clear_expired()
            except Exception as e:
                self.logger.error(f"Cleanup worker error: {e}")


# Global state manager instance
state_manager = StateManager() 