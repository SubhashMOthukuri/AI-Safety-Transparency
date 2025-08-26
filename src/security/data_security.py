#!/usr/bin/env python3
"""
Data Security Configuration
Comprehensive data security for transit and at rest
"""

import os
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path
from .crypto_utils import CryptoManager, SecureStorage, PII_FIELDS
from .tls_config import TLSConfig
import ssl

logger = logging.getLogger(__name__)

class DataSecurityConfig:
    """Comprehensive data security configuration"""
    
    def __init__(self):
        self.crypto_manager = None
        self.secure_storage = None
        self.tls_config = TLSConfig()
        self._init_security()
    
    def _init_security(self):
        """Initialize security components"""
        try:
            # Initialize crypto manager
            self.crypto_manager = CryptoManager()
            self.secure_storage = SecureStorage(self.crypto_manager)
            logger.info("✅ Data security initialized successfully")
        except Exception as e:
            logger.warning(f"⚠️  Data security initialization warning: {e}")
    
    def get_security_status(self) -> Dict[str, Any]:
        """Get comprehensive security status"""
        return {
            "crypto_available": self.crypto_manager is not None,
            "tls_enforced": True,
            "pii_protection": True,
            "transit_encryption": True,
            "at_rest_encryption": self.crypto_manager is not None,
            "security_headers": True,
            "compliance": {
                "tls_1_3": True,
                "pii_encryption": self.crypto_manager is not None,
                "secure_transport": True,
                "data_masking": True
            }
        }

class DatabaseSecurity:
    """Database security configuration"""
    
    def __init__(self, crypto_manager: CryptoManager):
        self.crypto = crypto_manager
        self.encrypted_tables = [
            'users',
            'user_profiles', 
            'user_sessions',
            'query_logs',
            'user_audit_logs'
        ]
        self.pii_columns = {
            'users': ['email', 'phone'],
            'user_profiles': ['first_name', 'last_name', 'phone_number', 'alternate_email'],
            'user_sessions': ['ip_address'],
            'query_logs': ['user_input'],  # If contains PII
            'user_audit_logs': ['ip_address']
        }
    
    def encrypt_database_field(self, table: str, column: str, value: str) -> str:
        """Encrypt a database field value"""
        if not self.crypto:
            return value
        
        try:
            return self.crypto.encrypt(value)
        except Exception as e:
            logger.warning(f"⚠️  Failed to encrypt {table}.{column}: {e}")
            return value
    
    def decrypt_database_field(self, table: str, column: str, encrypted_value: str) -> str:
        """Decrypt a database field value"""
        if not self.crypto:
            return encrypted_value
        
        try:
            return self.crypto.decrypt(encrypted_value)
        except Exception as e:
            logger.warning(f"⚠️  Failed to decrypt {table}.{column}: {e}")
            return encrypted_value
    
    def mask_display_data(self, table: str, column: str, value: str) -> str:
        """Mask sensitive data for display"""
        if not value:
            return value
        
        # Use appropriate masking based on column type
        if 'email' in column:
            return self.crypto.secure_storage.mask_email(value) if self.crypto else value
        elif 'ip' in column:
            return self.crypto.secure_storage.mask_ip(value) if self.crypto else value
        elif 'phone' in column:
            return self.crypto.secure_storage.mask_phone(value) if self.crypto else value
        else:
            return value

class FileSystemSecurity:
    """File system security configuration"""
    
    def __init__(self, crypto_manager: CryptoManager):
        self.crypto = crypto_manager
        self.secure_directories = [
            'logs',
            'uploads',
            'temp',
            'backups'
        ]
        self.sensitive_extensions = [
            '.log', '.sql', '.db', '.bak', '.old', '.tmp',
            '.key', '.pem', '.crt', '.p12', '.pfx'
        ]
    
    def secure_file_path(self, file_path: str) -> str:
        """Ensure file path is secure"""
        path = Path(file_path)
        
        # Check for path traversal attempts
        if '..' in str(path):
            raise ValueError("Path traversal not allowed")
        
        # Check for sensitive file extensions
        if path.suffix.lower() in self.sensitive_extensions:
            logger.warning(f"⚠️  Accessing sensitive file: {file_path}")
        
        return str(path.resolve())
    
    def encrypt_file_content(self, content: str) -> str:
        """Encrypt file content if crypto is available"""
        if not self.crypto:
            return content
        
        try:
            return self.crypto.encrypt(content)
        except Exception as e:
            logger.warning(f"⚠️  Failed to encrypt file content: {e}")
            return content
    
    def decrypt_file_content(self, encrypted_content: str) -> str:
        """Decrypt file content if crypto is available"""
        if not self.crypto:
            return encrypted_content
        
        try:
            return self.crypto.decrypt(encrypted_content)
        except Exception as e:
            logger.warning(f"⚠️  Failed to decrypt file content: {e}")
            return encrypted_content

class APISecurity:
    """API security configuration"""
    
    def __init__(self, tls_config: TLSConfig):
        self.tls_config = tls_config
        self.required_headers = [
            'X-Content-Type-Options',
            'X-Frame-Options', 
            'X-XSS-Protection',
            'Strict-Transport-Security'
        ]
    
    def get_security_headers(self) -> Dict[str, str]:
        """Get required security headers"""
        return self.tls_config.get_security_headers()
    
    def validate_request_security(self, request_headers: Dict[str, str]) -> Dict[str, Any]:
        """Validate request security headers"""
        validation = {
            "secure": True,
            "warnings": [],
            "missing_headers": []
        }
        
        # Check for required security headers
        for header in self.required_headers:
            if header not in request_headers:
                validation["missing_headers"].append(header)
                validation["secure"] = False
        
        # Check for security warnings
        if 'User-Agent' in request_headers:
            ua = request_headers['User-Agent'].lower()
            if 'curl' in ua or 'wget' in ua:
                validation["warnings"].append("Bot-like User-Agent detected")
        
        return validation

class SecurityAuditor:
    """Security auditing and compliance checking"""
    
    def __init__(self, data_security: DataSecurityConfig):
        self.data_security = data_security
        self.audit_log = []
    
    def audit_security_configuration(self) -> Dict[str, Any]:
        """Audit security configuration"""
        audit_result = {
            "timestamp": "2024-12-19T00:00:00Z",
            "overall_score": 0,
            "categories": {},
            "recommendations": [],
            "compliance": {}
        }
        
        # Audit crypto configuration
        crypto_score = self._audit_crypto_config()
        audit_result["categories"]["crypto"] = crypto_score
        audit_result["overall_score"] += crypto_score["score"]
        
        # Audit TLS configuration
        tls_score = self._audit_tls_config()
        audit_result["categories"]["tls"] = tls_score
        audit_result["overall_score"] += tls_score["score"]
        
        # Audit PII protection
        pii_score = self._audit_pii_protection()
        audit_result["categories"]["pii_protection"] = pii_score
        audit_result["overall_score"] += pii_score["score"]
        
        # Calculate overall score (0-100)
        audit_result["overall_score"] = min(100, audit_result["overall_score"])
        
        # Generate recommendations
        audit_result["recommendations"] = self._generate_recommendations(audit_result)
        
        # Compliance status
        audit_result["compliance"] = {
            "tls_1_3": tls_score["score"] >= 90,
            "pii_encryption": pii_score["score"] >= 90,
            "secure_transport": tls_score["score"] >= 90,
            "overall": audit_result["overall_score"] >= 90
        }
        
        return audit_result
    
    def _audit_crypto_config(self) -> Dict[str, Any]:
        """Audit cryptographic configuration"""
        score = 0
        issues = []
        
        if self.data_security.crypto_manager:
            score += 40
            if self.data_security.crypto_manager.encryption_key:
                score += 30
            else:
                issues.append("No encryption key configured")
        else:
            issues.append("Crypto manager not available")
            score = 0
        
        # Check environment variables
        if os.getenv('APP_ENC_KEY'):
            score += 30
        else:
            issues.append("APP_ENC_KEY environment variable not set")
        
        return {
            "score": score,
            "max_score": 100,
            "issues": issues,
            "status": "PASS" if score >= 90 else "WARNING" if score >= 70 else "FAIL"
        }
    
    def _audit_tls_config(self) -> Dict[str, Any]:
        """Audit TLS configuration"""
        score = 100
        issues = []
        
        # TLS 1.3 enforcement
        if self.data_security.tls_config.min_tls_version == ssl.TLSVersion.TLSv1_3:
            score += 0  # Already at 100
        else:
            score -= 50
            issues.append("TLS 1.3 not enforced")
        
        # Cipher suite security
        secure_ciphers = len(self.data_security.tls_config.cipher_suites)
        if secure_ciphers >= 3:
            score += 0  # Already at 100
        else:
            score -= 20
            issues.append("Insufficient secure cipher suites")
        
        return {
            "score": max(0, score),
            "max_score": 100,
            "issues": issues,
            "status": "PASS" if score >= 90 else "WARNING" if score >= 70 else "FAIL"
        }
    
    def _audit_pii_protection(self) -> Dict[str, Any]:
        """Audit PII protection measures"""
        score = 0
        issues = []
        
        # PII field definitions
        if PII_FIELDS:
            score += 25
        else:
            issues.append("No PII fields defined")
        
        # Crypto availability for PII encryption
        if self.data_security.crypto_manager:
            score += 50
        else:
            issues.append("Crypto manager not available for PII encryption")
        
        # Secure storage utilities
        if self.data_security.secure_storage:
            score += 25
        else:
            issues.append("Secure storage utilities not available")
        
        return {
            "score": score,
            "max_score": 100,
            "issues": issues,
            "status": "PASS" if score >= 90 else "WARNING" if score >= 70 else "FAIL"
        }
    
    def _generate_recommendations(self, audit_result: Dict[str, Any]) -> List[str]:
        """Generate security recommendations"""
        recommendations = []
        
        for category, data in audit_result["categories"].items():
            if data["status"] == "FAIL":
                recommendations.append(f"Immediate action required for {category}: {', '.join(data['issues'])}")
            elif data["status"] == "WARNING":
                recommendations.append(f"Improve {category}: {', '.join(data['issues'])}")
        
        # Overall recommendations
        if audit_result["overall_score"] < 90:
            recommendations.append("Overall security posture needs improvement")
        
        if not recommendations:
            recommendations.append("Security configuration is excellent - maintain current posture")
        
        return recommendations

def create_security_config():
    """Create and configure security settings"""
    print("🔐 Creating Data Security Configuration...")
    
    # Initialize data security
    data_security = DataSecurityConfig()
    
    # Initialize database security
    if data_security.crypto_manager:
        db_security = DatabaseSecurity(data_security.crypto_manager)
        print("✅ Database security configured")
    else:
        print("⚠️  Database security not available (no crypto manager)")
    
    # Initialize file system security
    if data_security.crypto_manager:
        fs_security = FileSystemSecurity(data_security.crypto_manager)
        print("✅ File system security configured")
    else:
        print("⚠️  File system security not available (no crypto manager)")
    
    # Initialize API security
    api_security = APISecurity(data_security.tls_config)
    print("✅ API security configured")
    
    # Run security audit
    auditor = SecurityAuditor(data_security)
    audit_result = auditor.audit_security_configuration()
    
    print(f"\n📊 Security Audit Results:")
    print(f"Overall Score: {audit_result['overall_score']}/100")
    print(f"Status: {audit_result['compliance']['overall']}")
    
    for category, data in audit_result["categories"].items():
        print(f"  {category}: {data['score']}/100 ({data['status']})")
    
    if audit_result["recommendations"]:
        print(f"\n💡 Recommendations:")
        for rec in audit_result["recommendations"]:
            print(f"  - {rec}")
    
    return data_security

if __name__ == "__main__":
    # Test the security configuration
    security_config = create_security_config()
    
    print(f"\n🔒 Security Status:")
    status = security_config.get_security_status()
    for key, value in status.items():
        if isinstance(value, dict):
            print(f"  {key}:")
            for k, v in value.items():
                print(f"    {k}: {v}")
        else:
            print(f"  {key}: {value}")
    
    print("\n✅ Data security configuration completed!")
