#!/usr/bin/env python3
"""
Cryptographic utilities for data security
Implements PII field encryption using Fernet (symmetric encryption)
"""

import os
import base64
import logging
from typing import Optional, Union, Dict, Any
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
import secrets

# Configure logging
logger = logging.getLogger(__name__)

class CryptoManager:
    """Manages cryptographic operations for sensitive data"""
    
    def __init__(self, encryption_key: Optional[str] = None):
        """
        Initialize crypto manager
        
        Args:
            encryption_key: 32-byte urlsafe base64 encoded key
                           If None, will try to load from APP_ENC_KEY env var
        """
        self.fernet = None
        self.encryption_key = None
        self._initialize_encryption(encryption_key)
    
    def _initialize_encryption(self, encryption_key: Optional[str]):
        """Initialize Fernet encryption"""
        try:
            if encryption_key:
                key = encryption_key.encode()
            else:
                key = os.environ["APP_ENC_KEY"].encode()
            
            # Validate key format
            if len(base64.urlsafe_b64decode(key)) != 32:
                raise ValueError("Encryption key must be 32 bytes when decoded")
            
            self.encryption_key = key
            self.fernet = Fernet(key)
            logger.info("✅ Encryption initialized successfully")
            
        except KeyError:
            logger.error("❌ APP_ENC_KEY environment variable not set")
            raise
        except Exception as e:
            logger.error(f"❌ Failed to initialize encryption: {e}")
            raise
    
    def encrypt(self, data: str) -> str:
        """
        Encrypt sensitive data
        
        Args:
            data: Plain text data to encrypt
            
        Returns:
            Encrypted data as base64 string
        """
        if not self.fernet:
            raise RuntimeError("Encryption not initialized")
        
        try:
            encrypted = self.fernet.encrypt(data.encode())
            return base64.urlsafe_b64encode(encrypted).decode()
        except Exception as e:
            logger.error(f"❌ Encryption failed: {e}")
            raise
    
    def decrypt(self, encrypted_data: str) -> str:
        """
        Decrypt sensitive data
        
        Args:
            encrypted_data: Base64 encoded encrypted data
            
        Returns:
            Decrypted plain text data
        """
        if not self.fernet:
            raise RuntimeError("Encryption not initialized")
        
        try:
            # Decode base64
            encrypted = base64.urlsafe_b64decode(encrypted_data.encode())
            decrypted = self.fernet.decrypt(encrypted)
            return decrypted.decode()
        except Exception as e:
            logger.error(f"❌ Decryption failed: {e}")
            raise
    
    def encrypt_dict(self, data: Dict[str, Any], pii_fields: list) -> Dict[str, Any]:
        """
        Encrypt PII fields in a dictionary
        
        Args:
            data: Dictionary containing data
            pii_fields: List of field names to encrypt
            
        Returns:
            Dictionary with PII fields encrypted
        """
        encrypted_data = data.copy()
        
        for field in pii_fields:
            if field in encrypted_data and encrypted_data[field]:
                try:
                    encrypted_data[field] = self.encrypt(str(encrypted_data[field]))
                    logger.debug(f"🔒 Encrypted field: {field}")
                except Exception as e:
                    logger.warning(f"⚠️  Failed to encrypt field {field}: {e}")
                    # Keep original value if encryption fails
        
        return encrypted_data
    
    def decrypt_dict(self, data: Dict[str, Any], pii_fields: list) -> Dict[str, Any]:
        """
        Decrypt PII fields in a dictionary
        
        Args:
            data: Dictionary containing encrypted data
            pii_fields: List of field names to decrypt
            
        Returns:
            Dictionary with PII fields decrypted
        """
        decrypted_data = data.copy()
        
        for field in pii_fields:
            if field in decrypted_data and decrypted_data[field]:
                try:
                    decrypted_data[field] = self.decrypt(str(decrypted_data[field]))
                    logger.debug(f"🔓 Decrypted field: {field}")
                except Exception as e:
                    logger.warning(f"⚠️  Failed to decrypt field {field}: {e}")
                    # Keep encrypted value if decryption fails
        
        return decrypted_data
    
    def is_encrypted(self, data: str) -> bool:
        """
        Check if data appears to be encrypted
        
        Args:
            data: Data to check
            
        Returns:
            True if data appears encrypted, False otherwise
        """
        try:
            # Try to decode as base64
            decoded = base64.urlsafe_b64decode(data.encode())
            # Check if it looks like Fernet encrypted data (has timestamp + ciphertext)
            return len(decoded) > 16  # Fernet minimum size
        except Exception:
            return False
    
    def rotate_key(self, new_key: str):
        """
        Rotate to a new encryption key
        
        Args:
            new_key: New 32-byte urlsafe base64 encoded key
        """
        try:
            # Validate new key
            if len(base64.urlsafe_b64decode(new_key.encode())) != 32:
                raise ValueError("New key must be 32 bytes when decoded")
            
            # Store old key for re-encryption if needed
            old_key = self.encryption_key
            old_fernet = self.fernet
            
            # Initialize with new key
            self._initialize_encryption(new_key)
            
            logger.info("✅ Encryption key rotated successfully")
            
        except Exception as e:
            logger.error(f"❌ Key rotation failed: {e}")
            raise

class SecureStorage:
    """Secure storage utilities for sensitive data"""
    
    def __init__(self, crypto_manager: CryptoManager):
        self.crypto = crypto_manager
    
    def mask_email(self, email: str) -> str:
        """
        Mask email address for display (e.g., j***@example.com)
        
        Args:
            email: Email address to mask
            
        Returns:
            Masked email address
        """
        if not email or '@' not in email:
            return email
        
        username, domain = email.split('@', 1)
        if len(username) <= 2:
            masked_username = username
        else:
            masked_username = username[0] + '*' * (len(username) - 2) + username[-1]
        
        return f"{masked_username}@{domain}"
    
    def mask_ip(self, ip: str) -> str:
        """
        Mask IP address for display (e.g., 192.168.***.***)
        
        Args:
            ip: IP address to mask
            
        Returns:
            Masked IP address
        """
        if not ip:
            return ip
        
        parts = ip.split('.')
        if len(parts) == 4:  # IPv4
            return f"{parts[0]}.{parts[1]}.***.***"
        elif len(parts) > 4:  # IPv6 or other
            return f"{parts[0]}:***:***"
        else:
            return ip
    
    def mask_phone(self, phone: str) -> str:
        """
        Mask phone number for display (e.g., +1-***-***-1234)
        
        Args:
            phone: Phone number to mask
            
        Returns:
            Masked phone number
        """
        if not phone:
            return phone
        
        # Remove non-digits
        digits = ''.join(filter(str.isdigit, phone))
        
        if len(digits) >= 4:
            # Show last 4 digits
            masked = '*' * (len(digits) - 4) + digits[-4:]
            # Format based on length
            if len(digits) == 10:  # US format
                return f"***-***-{masked}"
            elif len(digits) == 11 and digits[0] == '1':  # US with country code
                return f"+1-***-***-{masked}"
            else:
                return f"***-{masked}"
        else:
            return phone

def generate_encryption_key() -> str:
    """
    Generate a new 32-byte encryption key
    
    Returns:
        Base64 encoded encryption key
    """
    key = Fernet.generate_key()
    return key.decode()

def derive_key_from_password(password: str, salt: Optional[bytes] = None) -> tuple[str, bytes]:
    """
    Derive encryption key from password using PBKDF2
    
    Args:
        password: Password to derive key from
        salt: Salt for key derivation (generated if None)
        
    Returns:
        Tuple of (base64_encoded_key, salt)
    """
    if salt is None:
        salt = secrets.token_bytes(16)
    
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
        backend=default_backend()
    )
    
    key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
    return key.decode(), salt

def hash_sensitive_data(data: str, salt: Optional[bytes] = None) -> tuple[str, bytes]:
    """
    Hash sensitive data for comparison (one-way, non-reversible)
    
    Args:
        data: Data to hash
        salt: Salt for hashing (generated if None)
        
    Returns:
        Tuple of (base64_encoded_hash, salt)
    """
    if salt is None:
        salt = secrets.token_bytes(16)
    
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
        backend=default_backend()
    )
    
    hash_value = kdf.derive(data.encode())
    return base64.urlsafe_b64encode(hash_value).decode(), salt

# Convenience functions for backward compatibility
def enc(s: str) -> str:
    """Encrypt string (legacy function)"""
    crypto = CryptoManager()
    return crypto.encrypt(s)

def dec(s: str) -> str:
    """Decrypt string (legacy function)"""
    crypto = CryptoManager()
    return crypto.decrypt(s)

# PII field definitions
PII_FIELDS = [
    'email',
    'phone',
    'ip_address',
    'ssn',
    'credit_card',
    'api_key',
    'password_hash',
    'address',
    'date_of_birth',
    'driver_license',
    'passport_number',
    'bank_account',
    'routing_number'
]

# Initialize global crypto manager
try:
    crypto_manager = CryptoManager()
except Exception as e:
    logger.warning(f"⚠️  Global crypto manager not initialized: {e}")
    crypto_manager = None

if __name__ == "__main__":
    # Test the crypto utilities
    print("🔐 Testing Crypto Utilities...")
    
    # Generate test key
    test_key = generate_encryption_key()
    print(f"Generated key: {test_key}")
    
    # Initialize crypto manager
    crypto = CryptoManager(test_key)
    
    # Test encryption/decryption
    test_data = "sensitive@email.com"
    encrypted = crypto.encrypt(test_data)
    decrypted = crypto.decrypt(encrypted)
    
    print(f"Original: {test_data}")
    print(f"Encrypted: {encrypted}")
    print(f"Decrypted: {decrypted}")
    print(f"Match: {test_data == decrypted}")
    
    # Test PII masking
    storage = SecureStorage(crypto)
    print(f"Masked email: {storage.mask_email('john.doe@example.com')}")
    print(f"Masked IP: {storage.mask_ip('192.168.1.100')}")
    print(f"Masked phone: {storage.mask_phone('+1-555-123-4567')}")
    
    print("✅ Crypto utilities test completed!")
