#!/usr/bin/env python3
"""
Two-Factor Authentication (2FA) Implementation
Supports TOTP (Time-based One-Time Password) for enhanced security
"""

import pyotp
import qrcode
import base64
import io
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass
import secrets
import hashlib

@dataclass
class TwoFactorConfig:
    """2FA configuration for a user"""
    user_id: str
    secret_key: str
    backup_codes: list[str]
    enabled: bool = False
    last_used: Optional[datetime] = None
    created_at: datetime = None
    recovery_email: Optional[str] = None

class TwoFactorAuth:
    """Two-Factor Authentication manager"""
    
    def __init__(self):
        self.totp_issuer = "Transparency System"
        self.totp_algorithm = "sha1"
        self.totp_digits = 6
        self.totp_interval = 30  # seconds
        
    def generate_secret_key(self, user_id: str, email: str) -> str:
        """Generate a unique secret key for TOTP"""
        # Create a unique secret based on user ID and email
        unique_string = f"{user_id}:{email}:{secrets.token_urlsafe(16)}"
        secret = base64.b32encode(hashlib.sha256(unique_string.encode()).digest()).decode()
        return secret[:32]  # Ensure 32 characters for TOTP compatibility
    
    def generate_backup_codes(self, count: int = 10) -> list[str]:
        """Generate backup codes for account recovery"""
        codes = []
        for _ in range(count):
            # Generate 8-character alphanumeric codes
            code = secrets.token_urlsafe(6).upper()[:8]
            codes.append(code)
        return codes
    
    def create_qr_code(self, secret_key: str, user_email: str) -> str:
        """Generate QR code for 2FA setup"""
        # Create TOTP URI
        totp_uri = pyotp.totp.TOTP(secret_key).provisioning_uri(
            name=user_email,
            issuer_name=self.totp_issuer
        )
        
        # Generate QR code
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(totp_uri)
        qr.make(fit=True)
        
        # Create image
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to base64 for web display
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        return f"data:image/png;base64,{img_str}"
    
    def verify_totp(self, secret_key: str, token: str, window: int = 1) -> bool:
        """Verify TOTP token"""
        try:
            totp = pyotp.TOTP(secret_key)
            return totp.verify(token, valid_window=window)
        except Exception:
            return False
    
    def verify_backup_code(self, backup_codes: list[str], code: str) -> Tuple[bool, list[str]]:
        """Verify backup code and remove it if valid"""
        if code.upper() in backup_codes:
            # Remove used backup code
            remaining_codes = [c for c in backup_codes if c.upper() != code.upper()]
            return True, remaining_codes
        return False, backup_codes
    
    def generate_totp(self, secret_key: str) -> str:
        """Generate current TOTP token (for testing)"""
        totp = pyotp.TOTP(secret_key)
        return totp.now()
    
    def get_remaining_time(self) -> int:
        """Get remaining time until next TOTP cycle"""
        return self.totp_interval - (datetime.now().timestamp() % self.totp_interval)

class TwoFactorManager:
    """High-level 2FA management"""
    
    def __init__(self):
        self.auth = TwoFactorAuth()
        self.user_configs: Dict[str, TwoFactorConfig] = {}
    
    def setup_2fa(self, user_id: str, email: str) -> Dict[str, Any]:
        """Setup 2FA for a new user"""
        # Generate secret key and backup codes
        secret_key = self.auth.generate_secret_key(user_id, email)
        backup_codes = self.auth.generate_backup_codes()
        
        # Create 2FA config
        config = TwoFactorConfig(
            user_id=user_id,
            secret_key=secret_key,
            backup_codes=backup_codes,
            enabled=False,
            created_at=datetime.now(timezone.utc),
            recovery_email=email
        )
        
        # Store config
        self.user_configs[user_id] = config
        
        # Generate QR code
        qr_code = self.auth.create_qr_code(secret_key, email)
        
        return {
            "secret_key": secret_key,
            "qr_code": qr_code,
            "backup_codes": backup_codes,
            "setup_instructions": self._get_setup_instructions()
        }
    
    def enable_2fa(self, user_id: str, token: str) -> bool:
        """Enable 2FA after user verifies first token"""
        if user_id not in self.user_configs:
            return False
        
        config = self.user_configs[user_id]
        
        # Verify the token
        if self.auth.verify_totp(config.secret_key, token):
            config.enabled = True
            config.last_used = datetime.now(timezone.utc)
            return True
        
        return False
    
    def verify_2fa(self, user_id: str, token: str) -> bool:
        """Verify 2FA token for authentication"""
        if user_id not in self.user_configs:
            return False
        
        config = self.user_configs[user_id]
        
        if not config.enabled:
            return False
        
        # Verify TOTP token
        if self.auth.verify_totp(config.secret_key, token):
            config.last_used = datetime.now(timezone.utc)
            return True
        
        return False
    
    def verify_backup_code(self, user_id: str, backup_code: str) -> bool:
        """Verify backup code for account recovery"""
        if user_id not in self.user_configs:
            return False
        
        config = self.user_configs[user_id]
        
        # Verify and consume backup code
        is_valid, remaining_codes = self.auth.verify_backup_code(
            config.backup_codes, backup_code
        )
        
        if is_valid:
            config.backup_codes = remaining_codes
            config.last_used = datetime.now(timezone.utc)
            return True
        
        return False
    
    def disable_2fa(self, user_id: str) -> bool:
        """Disable 2FA for a user"""
        if user_id in self.user_configs:
            self.user_configs[user_id].enabled = False
            return True
        return False
    
    def regenerate_backup_codes(self, user_id: str) -> list[str]:
        """Regenerate backup codes for a user"""
        if user_id not in self.user_configs:
            return []
        
        new_codes = self.auth.generate_backup_codes()
        self.user_configs[user_id].backup_codes = new_codes
        return new_codes
    
    def get_2fa_status(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get 2FA status for a user"""
        if user_id not in self.user_configs:
            return None
        
        config = self.user_configs[user_id]
        
        return {
            "enabled": config.enabled,
            "created_at": config.created_at.isoformat() if config.created_at else None,
            "last_used": config.last_used.isoformat() if config.last_used else None,
            "backup_codes_remaining": len(config.backup_codes),
            "recovery_email": config.recovery_email
        }
    
    def _get_setup_instructions(self) -> str:
        """Get setup instructions for users"""
        return """
        Two-Factor Authentication Setup Instructions:
        
        1. Install a TOTP app (Google Authenticator, Authy, etc.)
        2. Scan the QR code with your app
        3. Enter the 6-digit code from your app to verify
        4. Save your backup codes in a secure location
        
        Note: Backup codes can only be used once for account recovery.
        """
    
    def cleanup_expired_sessions(self):
        """Clean up expired 2FA sessions"""
        current_time = datetime.now(timezone.utc)
        expired_threshold = current_time - timedelta(hours=24)
        
        for user_id, config in list(self.user_configs.items()):
            if config.last_used and config.last_used < expired_threshold:
                # Keep config but reset last_used for security
                config.last_used = None

# Global 2FA manager instance
two_factor_manager = TwoFactorManager()
