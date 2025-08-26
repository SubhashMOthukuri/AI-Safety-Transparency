#!/usr/bin/env python3
"""
API Key Management System
Provides secure API key generation, validation, and management
"""

import secrets
import hashlib
import base64
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, List, Set
from dataclasses import dataclass, field
from enum import Enum
import json

class APIKeyScope(Enum):
    """API key scopes for different access levels"""
    READ_ONLY = "read_only"
    READ_WRITE = "read_write"
    ADMIN = "admin"
    SYSTEM = "system"
    CUSTOM = "custom"

class APIKeyStatus(Enum):
    """API key status"""
    ACTIVE = "active"
    SUSPENDED = "suspended"
    EXPIRED = "expired"
    REVOKED = "revoked"

@dataclass
class APIKeyConfig:
    """Configuration for an API key"""
    key_id: str
    name: str
    description: str
    scopes: Set[APIKeyScope]
    rate_limit: str  # e.g., "1000/hour", "10000/day"
    expires_at: Optional[datetime] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_used: Optional[datetime] = None
    status: APIKeyStatus = APIKeyStatus.ACTIVE
    ip_whitelist: Set[str] = field(default_factory=set)
    ip_blacklist: Set[str] = field(default_factory=set)
    metadata: Dict[str, Any] = field(default_factory=dict)

class APIKeyManager:
    """Manages API keys with security features"""
    
    def __init__(self):
        self.api_keys: Dict[str, APIKeyConfig] = {}
        self.key_hashes: Dict[str, str] = {}  # hash -> key_id mapping
        self.usage_logs: List[Dict[str, Any]] = []
        
    def generate_api_key(self, name: str, description: str, scopes: List[APIKeyScope],
                        rate_limit: str = "1000/hour", expires_in_days: Optional[int] = None,
                        ip_whitelist: Optional[List[str]] = None,
                        ip_blacklist: Optional[List[str]] = None) -> Dict[str, Any]:
        """Generate a new API key"""
        
        # Generate unique key ID
        key_id = f"key_{secrets.token_urlsafe(16)}"
        
        # Generate API key (64 characters)
        api_key = secrets.token_urlsafe(48)
        
        # Hash the API key for storage
        key_hash = self._hash_api_key(api_key)
        
        # Calculate expiration
        expires_at = None
        if expires_in_days:
            expires_at = datetime.now(timezone.utc) + timedelta(days=expires_in_days)
        
        # Create key configuration
        config = APIKeyConfig(
            key_id=key_id,
            name=name,
            description=description,
            scopes=set(scopes),
            rate_limit=rate_limit,
            expires_at=expires_at,
            ip_whitelist=set(ip_whitelist or []),
            ip_blacklist=set(ip_blacklist or [])
        )
        
        # Store configuration and hash
        self.api_keys[key_id] = config
        self.key_hashes[key_hash] = key_id
        
        # Log key creation
        self._log_key_event(key_id, "created", {
            "scopes": [scope.value for scope in scopes],
            "rate_limit": rate_limit,
            "expires_in_days": expires_in_days
        })
        
        return {
            "key_id": key_id,
            "api_key": api_key,  # Only returned once!
            "name": name,
            "description": description,
            "scopes": [scope.value for scope in scopes],
            "rate_limit": rate_limit,
            "expires_at": expires_at.isoformat() if expires_at else None,
            "created_at": config.created_at.isoformat(),
            "warning": "Store this API key securely. It will not be shown again."
        }
    
    def validate_api_key(self, api_key: str, required_scopes: Optional[List[APIKeyScope]] = None,
                        client_ip: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Validate an API key and return key info if valid"""
        
        # Hash the provided API key
        key_hash = self._hash_api_key(api_key)
        
        # Find key by hash
        if key_hash not in self.key_hashes:
            return None
        
        key_id = self.key_hashes[key_hash]
        config = self.api_keys.get(key_id)
        
        if not config:
            return None
        
        # Check key status
        if config.status != APIKeyStatus.ACTIVE:
            return None
        
        # Check expiration
        if config.expires_at and datetime.now(timezone.utc) > config.expires_at:
            config.status = APIKeyStatus.EXPIRED
            return None
        
        # Check IP restrictions
        if client_ip:
            if not self._check_ip_restrictions(config, client_ip):
                return None
        
        # Check required scopes
        if required_scopes:
            if not self._check_scopes(config.scopes, required_scopes):
                return None
        
        # Update last used timestamp
        config.last_used = datetime.now(timezone.utc)
        
        # Log usage
        self._log_key_usage(key_id, client_ip)
        
        return {
            "key_id": key_id,
            "name": config.name,
            "scopes": [scope.value for scope in config.scopes],
            "rate_limit": config.rate_limit,
            "metadata": config.metadata
        }
    
    def revoke_api_key(self, key_id: str, reason: str = "Manual revocation") -> bool:
        """Revoke an API key"""
        if key_id not in self.api_keys:
            return False
        
        config = self.api_keys[key_id]
        config.status = APIKeyStatus.REVOKED
        
        # Remove from hash mapping
        for hash_val, k_id in list(self.key_hashes.items()):
            if k_id == key_id:
                del self.key_hashes[hash_val]
                break
        
        # Log revocation
        self._log_key_event(key_id, "revoked", {"reason": reason})
        
        return True
    
    def suspend_api_key(self, key_id: str, reason: str = "Suspension") -> bool:
        """Suspend an API key temporarily"""
        if key_id not in self.api_keys:
            return False
        
        config = self.api_keys[key_id]
        config.status = APIKeyStatus.SUSPENDED
        
        # Log suspension
        self._log_key_event(key_id, "suspended", {"reason": reason})
        
        return True
    
    def reactivate_api_key(self, key_id: str) -> bool:
        """Reactivate a suspended API key"""
        if key_id not in self.api_keys:
            return False
        
        config = self.api_keys[key_id]
        if config.status == APIKeyStatus.SUSPENDED:
            config.status = APIKeyStatus.ACTIVE
            
            # Log reactivation
            self._log_key_event(key_id, "reactivated", {})
            return True
        
        return False
    
    def update_api_key_scopes(self, key_id: str, new_scopes: List[APIKeyScope]) -> bool:
        """Update API key scopes"""
        if key_id not in self.api_keys:
            return False
        
        config = self.api_keys[key_id]
        old_scopes = config.scopes.copy()
        config.scopes = set(new_scopes)
        
        # Log scope update
        self._log_key_event(key_id, "scopes_updated", {
            "old_scopes": [scope.value for scope in old_scopes],
            "new_scopes": [scope.value for scope in new_scopes]
        })
        
        return True
    
    def update_rate_limit(self, key_id: str, new_rate_limit: str) -> bool:
        """Update API key rate limit"""
        if key_id not in self.api_keys:
            return False
        
        config = self.api_keys[key_id]
        old_rate_limit = config.rate_limit
        config.rate_limit = new_rate_limit
        
        # Log rate limit update
        self._log_key_event(key_id, "rate_limit_updated", {
            "old_rate_limit": old_rate_limit,
            "new_rate_limit": new_rate_limit
        })
        
        return True
    
    def add_ip_whitelist(self, key_id: str, ip_address: str) -> bool:
        """Add IP address to whitelist"""
        if key_id not in self.api_keys:
            return False
        
        config = self.api_keys[key_id]
        config.ip_whitelist.add(ip_address)
        
        # Log IP whitelist addition
        self._log_key_event(key_id, "ip_whitelist_added", {"ip_address": ip_address})
        
        return True
    
    def add_ip_blacklist(self, key_id: str, ip_address: str) -> bool:
        """Add IP address to blacklist"""
        if key_id not in self.api_keys:
            return False
        
        config = self.api_keys[key_id]
        config.ip_blacklist.add(ip_address)
        
        # Log IP blacklist addition
        self._log_key_event(key_id, "ip_blacklist_added", {"ip_address": ip_address})
        
        return True
    
    def get_api_key_info(self, key_id: str) -> Optional[Dict[str, Any]]:
        """Get information about an API key (without exposing the key)"""
        if key_id not in self.api_keys:
            return None
        
        config = self.api_keys[key_id]
        
        return {
            "key_id": key_id,
            "name": config.name,
            "description": config.description,
            "scopes": [scope.value for scope in config.scopes],
            "rate_limit": config.rate_limit,
            "status": config.status.value,
            "created_at": config.created_at.isoformat(),
            "last_used": config.last_used.isoformat() if config.last_used else None,
            "expires_at": config.expires_at.isoformat() if config.expires_at else None,
            "ip_whitelist": list(config.ip_whitelist),
            "ip_blacklist": list(config.ip_blacklist),
            "metadata": config.metadata
        }
    
    def list_api_keys(self, status_filter: Optional[APIKeyStatus] = None) -> List[Dict[str, Any]]:
        """List all API keys with optional status filtering"""
        keys = []
        
        for key_id, config in self.api_keys.items():
            if status_filter and config.status != status_filter:
                continue
            
            keys.append(self.get_api_key_info(key_id))
        
        return keys
    
    def cleanup_expired_keys(self) -> int:
        """Clean up expired API keys and return count of cleaned keys"""
        cleaned_count = 0
        current_time = datetime.now(timezone.utc)
        
        for key_id, config in list(self.api_keys.items()):
            if config.expires_at and config.expires_at < current_time:
                config.status = APIKeyStatus.EXPIRED
                cleaned_count += 1
        
        return cleaned_count
    
    def _hash_api_key(self, api_key: str) -> str:
        """Hash API key for secure storage"""
        return hashlib.sha256(api_key.encode()).hexdigest()
    
    def _check_ip_restrictions(self, config: APIKeyConfig, client_ip: str) -> bool:
        """Check if client IP is allowed"""
        # Check blacklist first
        if client_ip in config.ip_blacklist:
            return False
        
        # If whitelist is empty, allow all IPs
        if not config.ip_whitelist:
            return True
        
        # Check whitelist
        return client_ip in config.ip_whitelist
    
    def _check_scopes(self, key_scopes: Set[APIKeyScope], required_scopes: List[APIKeyScope]) -> bool:
        """Check if key has required scopes"""
        return all(scope in key_scopes for scope in required_scopes)
    
    def _log_key_event(self, key_id: str, event: str, details: Dict[str, Any]):
        """Log API key events"""
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "key_id": key_id,
            "event": event,
            "details": details
        }
        self.usage_logs.append(log_entry)
    
    def _log_key_usage(self, key_id: str, client_ip: Optional[str]):
        """Log API key usage"""
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "key_id": key_id,
            "event": "used",
            "client_ip": client_ip
        }
        self.usage_logs.append(log_entry)
    
    def get_usage_logs(self, key_id: Optional[str] = None, 
                      start_time: Optional[datetime] = None,
                      end_time: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """Get usage logs with optional filtering"""
        logs = self.usage_logs
        
        if key_id:
            logs = [log for log in logs if log["key_id"] == key_id]
        
        if start_time:
            logs = [log for log in logs if datetime.fromisoformat(log["timestamp"]) >= start_time]
        
        if end_time:
            logs = [log for log in logs if datetime.fromisoformat(log["timestamp"]) <= end_time]
        
        return logs

# Global API key manager instance
api_key_manager = APIKeyManager()
