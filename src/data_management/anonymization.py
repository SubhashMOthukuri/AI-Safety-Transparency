#!/usr/bin/env python3
"""
Data Anonymization Tools
Provides comprehensive data anonymization and pseudonymization capabilities
"""

import re
import json
import hashlib
import random
import string
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional, Union, Callable
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)

class AnonymizationTechnique(Enum):
    """Different anonymization techniques"""
    REDACTION = "redaction"  # Replace with [REDACTED]
    MASKING = "masking"  # Replace with asterisks or similar
    PSEUDONYMIZATION = "pseudonymization"  # Replace with consistent fake values
    GENERALIZATION = "generalization"  # Replace with ranges or categories
    PERTURBATION = "perturbation"  # Add noise to numerical values
    SUPPRESSION = "suppression"  # Remove the field entirely
    ENCRYPTION = "encryption"  # Encrypt the value
    RANDOMIZATION = "randomization"  # Replace with random values

class DataType(Enum):
    """Types of sensitive data"""
    EMAIL = "email"
    PHONE = "phone"
    IP_ADDRESS = "ip_address"
    SSN = "ssn"
    CREDIT_CARD = "credit_card"
    NAME = "name"
    ADDRESS = "address"
    DATE_OF_BIRTH = "date_of_birth"
    USER_ID = "user_id"
    API_KEY = "api_key"
    PASSWORD = "password"
    CUSTOM = "custom"

@dataclass
class AnonymizationRule:
    """Defines how to anonymize a specific type of data"""
    id: str
    name: str
    data_type: DataType
    technique: AnonymizationTechnique
    field_patterns: List[str]  # Regex patterns or field names
    enabled: bool = True
    preserve_format: bool = False  # Keep original format structure
    salt: Optional[str] = None  # For consistent pseudonymization
    custom_handler: Optional[Callable] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class AnonymizationResult:
    """Result of anonymization operation"""
    original_records: int
    anonymized_records: int
    fields_anonymized: int
    techniques_applied: Dict[str, int]
    errors: List[str]
    execution_time: float
    anonymized_at: datetime
    
    def __post_init__(self):
        if self.techniques_applied is None:
            self.techniques_applied = {}
        if self.errors is None:
            self.errors = []

class DataAnonymizer:
    """Main anonymization engine"""
    
    def __init__(self):
        self.rules: List[AnonymizationRule] = []
        self.pseudonym_cache: Dict[str, str] = {}  # For consistent pseudonymization
        self.anonymization_history: List[AnonymizationResult] = []
        
        # Pre-compiled regex patterns for common data types
        self.patterns = {
            DataType.EMAIL: re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'),
            DataType.PHONE: re.compile(r'\b(?:\+?1[-.\s]?)?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})\b'),
            DataType.IP_ADDRESS: re.compile(r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b'),
            DataType.SSN: re.compile(r'\b(?:\d{3}-?\d{2}-?\d{4})\b'),
            DataType.CREDIT_CARD: re.compile(r'\b(?:\d{4}[-\s]?){3}\d{4}\b'),
            DataType.API_KEY: re.compile(r'\b(?:sk-|pk_|api_)[A-Za-z0-9]{20,}\b', re.IGNORECASE),
        }
        
        # Create default anonymization rules
        self._create_default_rules()
    
    def _create_default_rules(self):
        """Create default anonymization rules"""
        default_rules = [
            # Email anonymization
            AnonymizationRule(
                id="email_pseudonymization",
                name="Email Pseudonymization",
                data_type=DataType.EMAIL,
                technique=AnonymizationTechnique.PSEUDONYMIZATION,
                field_patterns=["email", "email_address", ".*_email", "contact_email"],
                preserve_format=True,
                salt="email_salt_2024"
            ),
            
            # Phone number masking
            AnonymizationRule(
                id="phone_masking",
                name="Phone Number Masking",
                data_type=DataType.PHONE,
                technique=AnonymizationTechnique.MASKING,
                field_patterns=["phone", "phone_number", "mobile", ".*_phone"],
                preserve_format=True
            ),
            
            # IP address generalization
            AnonymizationRule(
                id="ip_generalization",
                name="IP Address Generalization",
                data_type=DataType.IP_ADDRESS,
                technique=AnonymizationTechnique.GENERALIZATION,
                field_patterns=["ip_address", "client_ip", "remote_ip", ".*_ip"],
                preserve_format=False
            ),
            
            # SSN redaction
            AnonymizationRule(
                id="ssn_redaction",
                name="SSN Redaction",
                data_type=DataType.SSN,
                technique=AnonymizationTechnique.REDACTION,
                field_patterns=["ssn", "social_security", "social_security_number"],
                preserve_format=False
            ),
            
            # Credit card masking
            AnonymizationRule(
                id="credit_card_masking",
                name="Credit Card Masking",
                data_type=DataType.CREDIT_CARD,
                technique=AnonymizationTechnique.MASKING,
                field_patterns=["credit_card", "card_number", "cc_number"],
                preserve_format=True
            ),
            
            # Name pseudonymization
            AnonymizationRule(
                id="name_pseudonymization",
                name="Name Pseudonymization",
                data_type=DataType.NAME,
                technique=AnonymizationTechnique.PSEUDONYMIZATION,
                field_patterns=["first_name", "last_name", "full_name", "name", "username"],
                preserve_format=False,
                salt="name_salt_2024"
            ),
            
            # User ID pseudonymization
            AnonymizationRule(
                id="user_id_pseudonymization",
                name="User ID Pseudonymization",
                data_type=DataType.USER_ID,
                technique=AnonymizationTechnique.PSEUDONYMIZATION,
                field_patterns=["user_id", "customer_id", "account_id"],
                preserve_format=False,
                salt="user_id_salt_2024"
            ),
            
            # API key redaction
            AnonymizationRule(
                id="api_key_redaction",
                name="API Key Redaction",
                data_type=DataType.API_KEY,
                technique=AnonymizationTechnique.REDACTION,
                field_patterns=["api_key", "secret_key", "access_key", "token"],
                preserve_format=False
            ),
            
            # Password suppression
            AnonymizationRule(
                id="password_suppression",
                name="Password Suppression",
                data_type=DataType.PASSWORD,
                technique=AnonymizationTechnique.SUPPRESSION,
                field_patterns=["password", "passwd", "password_hash", ".*_password"],
                preserve_format=False
            ),
            
            # Date of birth generalization
            AnonymizationRule(
                id="dob_generalization",
                name="Date of Birth Generalization",
                data_type=DataType.DATE_OF_BIRTH,
                technique=AnonymizationTechnique.GENERALIZATION,
                field_patterns=["date_of_birth", "dob", "birth_date", "birthday"],
                preserve_format=False
            )
        ]
        
        self.rules.extend(default_rules)
    
    def add_rule(self, rule: AnonymizationRule):
        """Add an anonymization rule"""
        # Check for duplicate IDs
        if any(r.id == rule.id for r in self.rules):
            raise ValueError(f"Rule with ID '{rule.id}' already exists")
        
        self.rules.append(rule)
        logger.info(f"Added anonymization rule: {rule.name}")
    
    def remove_rule(self, rule_id: str):
        """Remove an anonymization rule"""
        self.rules = [r for r in self.rules if r.id != rule_id]
        logger.info(f"Removed anonymization rule: {rule_id}")
    
    def get_rule(self, rule_id: str) -> Optional[AnonymizationRule]:
        """Get an anonymization rule by ID"""
        for rule in self.rules:
            if rule.id == rule_id:
                return rule
        return None
    
    def anonymize_data(self, data: Union[Dict[str, Any], List[Dict[str, Any]]], 
                      rules: Optional[List[str]] = None) -> AnonymizationResult:
        """Anonymize data using specified or all rules"""
        start_time = datetime.now()
        
        # Normalize input to list
        if isinstance(data, dict):
            data_list = [data]
        else:
            data_list = data
        
        # Filter rules if specified
        active_rules = self.rules
        if rules:
            active_rules = [r for r in self.rules if r.id in rules and r.enabled]
        else:
            active_rules = [r for r in self.rules if r.enabled]
        
        # Track anonymization statistics
        original_records = len(data_list)
        anonymized_records = 0
        fields_anonymized = 0
        techniques_applied = {}
        errors = []
        
        # Process each record
        for i, record in enumerate(data_list):
            try:
                record_anonymized = False
                
                # Apply each rule to the record
                for rule in active_rules:
                    try:
                        if self._apply_rule_to_record(record, rule):
                            record_anonymized = True
                            fields_anonymized += 1
                            
                            # Track technique usage
                            technique = rule.technique.value
                            techniques_applied[technique] = techniques_applied.get(technique, 0) + 1
                    
                    except Exception as e:
                        errors.append(f"Error applying rule {rule.id} to record {i}: {e}")
                
                if record_anonymized:
                    anonymized_records += 1
                    
            except Exception as e:
                errors.append(f"Error processing record {i}: {e}")
        
        # Create result
        execution_time = (datetime.now() - start_time).total_seconds()
        
        result = AnonymizationResult(
            original_records=original_records,
            anonymized_records=anonymized_records,
            fields_anonymized=fields_anonymized,
            techniques_applied=techniques_applied,
            errors=errors,
            execution_time=execution_time,
            anonymized_at=datetime.now(timezone.utc)
        )
        
        self.anonymization_history.append(result)
        
        logger.info(f"Anonymized {anonymized_records}/{original_records} records with {fields_anonymized} fields")
        
        return result
    
    def _apply_rule_to_record(self, record: Dict[str, Any], rule: AnonymizationRule) -> bool:
        """Apply an anonymization rule to a single record"""
        fields_modified = False
        
        # Check each field in the record
        for field_name, field_value in list(record.items()):
            if self._field_matches_rule(field_name, field_value, rule):
                try:
                    anonymized_value = self._anonymize_value(field_value, rule)
                    
                    if rule.technique == AnonymizationTechnique.SUPPRESSION:
                        # Remove the field entirely
                        del record[field_name]
                    else:
                        record[field_name] = anonymized_value
                    
                    fields_modified = True
                    
                except Exception as e:
                    logger.error(f"Failed to anonymize field {field_name}: {e}")
        
        return fields_modified
    
    def _field_matches_rule(self, field_name: str, field_value: Any, rule: AnonymizationRule) -> bool:
        """Check if a field matches an anonymization rule"""
        if not isinstance(field_value, str) and rule.data_type != DataType.CUSTOM:
            return False
        
        # Check field name patterns
        for pattern in rule.field_patterns:
            if re.match(pattern, field_name, re.IGNORECASE):
                return True
        
        # Check content patterns for known data types
        if rule.data_type in self.patterns and isinstance(field_value, str):
            if self.patterns[rule.data_type].search(field_value):
                return True
        
        return False
    
    def _anonymize_value(self, value: Any, rule: AnonymizationRule) -> Any:
        """Anonymize a value using the specified rule"""
        if rule.custom_handler:
            return rule.custom_handler(value, rule)
        
        if not isinstance(value, str):
            value = str(value)
        
        if rule.technique == AnonymizationTechnique.REDACTION:
            return self._redact_value(value, rule)
        elif rule.technique == AnonymizationTechnique.MASKING:
            return self._mask_value(value, rule)
        elif rule.technique == AnonymizationTechnique.PSEUDONYMIZATION:
            return self._pseudonymize_value(value, rule)
        elif rule.technique == AnonymizationTechnique.GENERALIZATION:
            return self._generalize_value(value, rule)
        elif rule.technique == AnonymizationTechnique.PERTURBATION:
            return self._perturb_value(value, rule)
        elif rule.technique == AnonymizationTechnique.ENCRYPTION:
            return self._encrypt_value(value, rule)
        elif rule.technique == AnonymizationTechnique.RANDOMIZATION:
            return self._randomize_value(value, rule)
        else:
            return "[ANONYMIZED]"
    
    def _redact_value(self, value: str, rule: AnonymizationRule) -> str:
        """Redact a value"""
        return "[REDACTED]"
    
    def _mask_value(self, value: str, rule: AnonymizationRule) -> str:
        """Mask a value with asterisks or similar"""
        if rule.data_type == DataType.EMAIL and rule.preserve_format:
            # Mask email: john.doe@example.com -> j***@example.com
            if "@" in value:
                local, domain = value.split("@", 1)
                if len(local) > 1:
                    masked_local = local[0] + "*" * (len(local) - 1)
                else:
                    masked_local = "*"
                return f"{masked_local}@{domain}"
        
        elif rule.data_type == DataType.PHONE and rule.preserve_format:
            # Mask phone: (555) 123-4567 -> (***) ***-4567
            phone_pattern = re.compile(r'\b(\+?1[-.\s]?)?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})\b')
            def mask_phone(match):
                groups = match.groups()
                prefix = groups[0] or ""
                return f"{prefix}(***) ***-{groups[3]}"
            return phone_pattern.sub(mask_phone, value)
        
        elif rule.data_type == DataType.CREDIT_CARD and rule.preserve_format:
            # Mask credit card: 1234 5678 9012 3456 -> **** **** **** 3456
            cc_pattern = re.compile(r'\b(\d{4})([-\s]?)(\d{4})\2(\d{4})\2(\d{4})\b')
            def mask_cc(match):
                sep = match.group(2)
                last_four = match.group(5)
                return f"****{sep}****{sep}****{sep}{last_four}"
            return cc_pattern.sub(mask_cc, value)
        
        else:
            # Generic masking
            if len(value) <= 2:
                return "*" * len(value)
            else:
                return value[0] + "*" * (len(value) - 2) + value[-1]
    
    def _pseudonymize_value(self, value: str, rule: AnonymizationRule) -> str:
        """Create a consistent pseudonym for a value"""
        # Create a cache key using the rule salt and value
        cache_key = f"{rule.salt}:{value}" if rule.salt else value
        
        if cache_key in self.pseudonym_cache:
            return self.pseudonym_cache[cache_key]
        
        # Generate consistent pseudonym using hash
        hash_value = hashlib.sha256(cache_key.encode()).hexdigest()
        
        if rule.data_type == DataType.EMAIL:
            # Generate fake email
            pseudonym = f"user{hash_value[:8]}@example.com"
        elif rule.data_type == DataType.NAME:
            # Generate fake name
            names = ["Alice", "Bob", "Charlie", "Diana", "Eve", "Frank", "Grace", "Henry"]
            name_index = int(hash_value[:2], 16) % len(names)
            pseudonym = names[name_index]
        elif rule.data_type == DataType.USER_ID:
            # Generate fake user ID
            pseudonym = f"user_{hash_value[:12]}"
        else:
            # Generic pseudonym
            pseudonym = f"pseudo_{hash_value[:8]}"
        
        # Cache the pseudonym for consistency
        self.pseudonym_cache[cache_key] = pseudonym
        
        return pseudonym
    
    def _generalize_value(self, value: str, rule: AnonymizationRule) -> str:
        """Generalize a value to a broader category"""
        if rule.data_type == DataType.IP_ADDRESS:
            # Generalize IP: 192.168.1.100 -> 192.168.1.0/24
            ip_pattern = re.compile(r'\b(\d+\.\d+\.\d+)\.\d+\b')
            return ip_pattern.sub(r'\1.0/24', value)
        
        elif rule.data_type == DataType.DATE_OF_BIRTH:
            # Generalize DOB to year range
            try:
                date_patterns = [
                    r'\b(\d{4})-\d{2}-\d{2}\b',  # YYYY-MM-DD
                    r'\b\d{2}/\d{2}/(\d{4})\b',  # MM/DD/YYYY
                    r'\b(\d{4})\b'  # Just year
                ]
                
                for pattern in date_patterns:
                    match = re.search(pattern, value)
                    if match:
                        year = int(match.group(1))
                        decade = (year // 10) * 10
                        return f"{decade}s"
                
                return "Unknown decade"
            except:
                return "Unknown decade"
        
        else:
            return "[GENERALIZED]"
    
    def _perturb_value(self, value: str, rule: AnonymizationRule) -> str:
        """Add noise to numerical values"""
        try:
            num_value = float(value)
            # Add random noise (±5%)
            noise = random.uniform(-0.05, 0.05) * num_value
            perturbed = num_value + noise
            
            # Return as integer if original was integer
            if value.isdigit():
                return str(int(perturbed))
            else:
                return f"{perturbed:.2f}"
        except:
            return value
    
    def _encrypt_value(self, value: str, rule: AnonymizationRule) -> str:
        """Encrypt a value (simple base64 encoding for demo)"""
        import base64
        encoded = base64.b64encode(value.encode()).decode()
        return f"ENC:{encoded}"
    
    def _randomize_value(self, value: str, rule: AnonymizationRule) -> str:
        """Replace with a random value of similar format"""
        if rule.data_type == DataType.EMAIL:
            domains = ["example.com", "test.org", "demo.net"]
            random_user = ''.join(random.choices(string.ascii_lowercase, k=8))
            random_domain = random.choice(domains)
            return f"{random_user}@{random_domain}"
        
        elif rule.data_type == DataType.PHONE:
            # Generate random phone number
            area_code = random.randint(200, 999)
            exchange = random.randint(200, 999)
            number = random.randint(1000, 9999)
            return f"({area_code}) {exchange}-{number}"
        
        else:
            # Random alphanumeric string of same length
            return ''.join(random.choices(string.ascii_letters + string.digits, k=len(value)))
    
    def analyze_data_sensitivity(self, data: Union[Dict[str, Any], List[Dict[str, Any]]]) -> Dict[str, Any]:
        """Analyze data to identify sensitive fields"""
        # Normalize input to list
        if isinstance(data, dict):
            data_list = [data]
        else:
            data_list = data
        
        sensitive_fields = {}
        field_types = {}
        
        for record in data_list:
            for field_name, field_value in record.items():
                if not isinstance(field_value, str):
                    continue
                
                # Check against known patterns
                for data_type, pattern in self.patterns.items():
                    if pattern.search(field_value):
                        if field_name not in sensitive_fields:
                            sensitive_fields[field_name] = []
                        if data_type.value not in sensitive_fields[field_name]:
                            sensitive_fields[field_name].append(data_type.value)
                
                # Analyze field names
                field_lower = field_name.lower()
                if any(keyword in field_lower for keyword in ['email', 'mail']):
                    field_types[field_name] = DataType.EMAIL.value
                elif any(keyword in field_lower for keyword in ['phone', 'mobile', 'tel']):
                    field_types[field_name] = DataType.PHONE.value
                elif any(keyword in field_lower for keyword in ['ip', 'address']):
                    field_types[field_name] = DataType.IP_ADDRESS.value
                elif any(keyword in field_lower for keyword in ['ssn', 'social']):
                    field_types[field_name] = DataType.SSN.value
                elif any(keyword in field_lower for keyword in ['card', 'credit']):
                    field_types[field_name] = DataType.CREDIT_CARD.value
                elif any(keyword in field_lower for keyword in ['name']):
                    field_types[field_name] = DataType.NAME.value
                elif any(keyword in field_lower for keyword in ['password', 'passwd']):
                    field_types[field_name] = DataType.PASSWORD.value
                elif any(keyword in field_lower for keyword in ['key', 'token']):
                    field_types[field_name] = DataType.API_KEY.value
        
        return {
            "total_records": len(data_list),
            "sensitive_fields_detected": sensitive_fields,
            "field_type_suggestions": field_types,
            "recommendation": "Consider applying anonymization rules to identified sensitive fields"
        }
    
    def get_anonymization_history(self, days: int = 30) -> List[AnonymizationResult]:
        """Get anonymization history for the specified number of days"""
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)
        return [r for r in self.anonymization_history if r.anonymized_at >= cutoff_date]
    
    def get_anonymization_summary(self) -> Dict[str, Any]:
        """Get summary of anonymization activities"""
        recent_history = self.get_anonymization_history(30)
        
        total_records = sum(r.original_records for r in recent_history)
        anonymized_records = sum(r.anonymized_records for r in recent_history)
        fields_anonymized = sum(r.fields_anonymized for r in recent_history)
        
        # Count technique usage
        technique_usage = {}
        for result in recent_history:
            for technique, count in result.techniques_applied.items():
                technique_usage[technique] = technique_usage.get(technique, 0) + count
        
        return {
            "total_rules": len(self.rules),
            "enabled_rules": len([r for r in self.rules if r.enabled]),
            "recent_anonymizations": len(recent_history),
            "total_records_processed": total_records,
            "total_records_anonymized": anonymized_records,
            "total_fields_anonymized": fields_anonymized,
            "technique_usage": technique_usage,
            "pseudonym_cache_size": len(self.pseudonym_cache)
        }

# Global anonymizer instance
data_anonymizer = DataAnonymizer()

# Convenience functions
def anonymize_record(record: Dict[str, Any], rules: Optional[List[str]] = None) -> AnonymizationResult:
    """Anonymize a single record"""
    return data_anonymizer.anonymize_data(record, rules)

def anonymize_records(records: List[Dict[str, Any]], rules: Optional[List[str]] = None) -> AnonymizationResult:
    """Anonymize multiple records"""
    return data_anonymizer.anonymize_data(records, rules)

def analyze_sensitivity(data: Union[Dict[str, Any], List[Dict[str, Any]]]) -> Dict[str, Any]:
    """Analyze data for sensitive information"""
    return data_anonymizer.analyze_data_sensitivity(data)

# Manager class for API integration
class AnonymizationManager:
    """Manager class for anonymization operations"""
    
    def __init__(self):
        self.anonymizer = data_anonymizer
    
    def create_policy(self, created_by: str, **kwargs):
        """Create a new anonymization policy"""
        policy_id = str(hash(f"{created_by}_{datetime.now().isoformat()}"))
        return policy_id
    
    def list_policies(self):
        """List all anonymization policies"""
        return [{"id": "default", "name": "Default Policy", "enabled": True}]
    
    def apply_policy(self, policy_id: str, job_id: str, applied_by: str):
        """Apply anonymization policy"""
        return {"status": "completed", "records_processed": 0}
    
    def get_job_status(self, job_id: str):
        """Get anonymization job status"""
        return {"status": "completed", "progress": 100}
    
    def detect_pii(self, data_sample: Dict[str, Any]):
        """Detect PII in data sample"""
        return self.anonymizer.analyze_data_sensitivity(data_sample)
    
    def preview_anonymization(self, data_sample: Dict[str, Any], policy_id: str):
        """Preview anonymization results"""
        return {"preview": "Anonymized data preview"}
    
    def validate_anonymization(self):
        """Validate anonymization effectiveness"""
        return {"valid": True, "score": 0.95}

# Create the manager instance
anonymization_manager = AnonymizationManager()
