#!/usr/bin/env python3
"""
Advanced Threat Detection System
Provides behavioral analysis, pattern recognition, and risk scoring
"""

import re
import json
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import ipaddress
from collections import defaultdict, Counter
import statistics

class ThreatLevel(Enum):
    """Threat levels for detected activities"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class ThreatType(Enum):
    """Types of threats that can be detected"""
    BRUTE_FORCE = "brute_force"
    SUSPICIOUS_PATTERNS = "suspicious_patterns"
    ANOMALOUS_BEHAVIOR = "anomalous_behavior"
    GEOGRAPHICAL_ANOMALY = "geographical_anomaly"
    TIMING_ANOMALY = "timing_anomaly"
    CONTENT_ANOMALY = "content_anomaly"
    RATE_LIMIT_VIOLATION = "rate_limit_violation"
    IP_REPUTATION = "ip_reputation"

@dataclass
class ThreatEvent:
    """Represents a detected threat event"""
    event_id: str
    threat_type: ThreatType
    threat_level: ThreatLevel
    user_id: Optional[str]
    ip_address: str
    timestamp: datetime
    details: Dict[str, Any]
    risk_score: float
    mitigated: bool = False
    false_positive: bool = False
    notes: str = ""

@dataclass
class UserBehaviorProfile:
    """User behavior profile for anomaly detection"""
    user_id: str
    normal_patterns: Dict[str, Any] = field(default_factory=dict)
    risk_score: float = 0.0
    last_activity: Optional[datetime] = None
    suspicious_activities: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

class ThreatDetector:
    """Advanced threat detection system"""
    
    def __init__(self):
        self.threat_events: List[ThreatEvent] = []
        self.user_profiles: Dict[str, UserBehaviorProfile] = {}
        self.ip_blacklist: set = set()
        self.ip_whitelist: set = set()
        self.suspicious_patterns: Dict[str, List[str]] = {
            "sql_injection": [
                r"(\b(union|select|insert|update|delete|drop|create|alter)\b)",
                r"(--|\/\*|\*\/)",
                r"(\b(exec|execute|xp_|sp_)\b)"
            ],
            "xss": [
                r"(<script|javascript:|vbscript:|onload=|onerror=)",
                r"(alert\(|confirm\(|prompt\()",
                r"(<iframe|<object|<embed)"
            ],
            "path_traversal": [
                r"(\.\.\/|\.\.\\)",
                r"(\/etc\/|\/var\/|\/tmp\/|\/home\/)",
                r"(c:\\|d:\\)"
            ],
            "command_injection": [
                r"(\b(cat|ls|dir|rm|del|copy|move)\b)",
                r"(\||&|;|`|\\$)",
                r"(\b(ping|nslookup|traceroute)\b)"
            ]
        }
        
        # Behavioral thresholds
        self.thresholds = {
            "failed_login_attempts": 5,
            "suspicious_ip_changes": 3,
            "unusual_activity_hours": [23, 0, 1, 2, 3, 4, 5],
            "geographic_distance_threshold": 1000,  # km
            "time_between_requests": 0.1,  # seconds
            "content_length_variance": 0.5,  # 50% variance
            "pattern_match_threshold": 0.7  # 70% confidence
        }
    
    def detect_threats(self, request_data: Dict[str, Any]) -> List[ThreatEvent]:
        """Comprehensive threat detection for a request"""
        threats = []
        
        # Extract request information
        user_id = request_data.get("user_id")
        ip_address = request_data.get("ip_address")
        user_agent = request_data.get("user_agent", "")
        content = request_data.get("content", "")
        
        # Handle timestamp - convert string to datetime if needed
        timestamp_input = request_data.get("timestamp")
        if isinstance(timestamp_input, str):
            try:
                timestamp = datetime.fromisoformat(timestamp_input.replace('Z', '+00:00'))
            except ValueError:
                timestamp = datetime.now(timezone.utc)
        else:
            timestamp = timestamp_input or datetime.now(timezone.utc)
        
        # 1. IP reputation check
        if self._check_ip_reputation(ip_address):
            threats.append(self._create_threat_event(
                ThreatType.IP_REPUTATION, ThreatLevel.HIGH, user_id, ip_address, timestamp,
                {"reason": "IP address in blacklist"}, 0.8
            ))
        
        # 2. Content pattern analysis
        content_threats = self._analyze_content_patterns(content, user_id, ip_address, timestamp)
        threats.extend(content_threats)
        
        # 3. Behavioral analysis
        if user_id:
            behavior_threats = self._analyze_user_behavior(user_id, request_data, timestamp)
            threats.extend(behavior_threats)
        
        # 4. Rate limiting violations
        rate_threats = self._check_rate_limit_violations(user_id, ip_address, timestamp)
        threats.extend(rate_threats)
        
        # 5. Geographic anomalies
        geo_threats = self._check_geographic_anomalies(user_id, ip_address, timestamp)
        threats.extend(geo_threats)
        
        # 6. Timing anomalies
        timing_threats = self._check_timing_anomalies(user_id, ip_address, timestamp)
        threats.extend(timing_threats)
        
        # Store all threats
        for threat in threats:
            self.threat_events.append(threat)
        
        # Update user profiles
        if user_id:
            self._update_user_profile(user_id, request_data, threats)
        
        return threats
    
    def _check_ip_reputation(self, ip_address: str) -> bool:
        """Check if IP address has poor reputation"""
        return ip_address in self.ip_blacklist
    
    def _analyze_content_patterns(self, content: str, user_id: Optional[str], 
                                ip_address: str, timestamp: datetime) -> List[ThreatEvent]:
        """Analyze content for suspicious patterns"""
        threats = []
        
        if not content:
            return threats
        
        content_lower = content.lower()
        
        for threat_type, patterns in self.suspicious_patterns.items():
            for pattern in patterns:
                matches = re.findall(pattern, content_lower, re.IGNORECASE)
                if matches:
                    confidence = min(len(matches) / len(patterns), 1.0)
                    if confidence >= self.thresholds["pattern_match_threshold"]:
                        threat_level = self._calculate_threat_level(confidence, threat_type)
                        threats.append(self._create_threat_event(
                            ThreatType.CONTENT_ANOMALY, threat_level, user_id, ip_address, timestamp,
                            {
                                "threat_type": threat_type,
                                "patterns_found": matches,
                                "confidence": confidence,
                                "content_sample": content[:100]
                            },
                            confidence
                        ))
        
        return threats
    
    def _analyze_user_behavior(self, user_id: str, request_data: Dict[str, Any], timestamp: datetime) -> List[ThreatEvent]:
        """Analyze user behavior for anomalies"""
        threats = []
        
        if user_id not in self.user_profiles:
            self.user_profiles[user_id] = UserBehaviorProfile(user_id=user_id)
        
        profile = self.user_profiles[user_id]
        
        # Check for unusual activity patterns
        current_hour = datetime.now().hour
        if current_hour in self.thresholds["unusual_activity_hours"]:
            if profile.normal_patterns.get("usual_hours", []):
                if current_hour not in profile.normal_patterns["usual_hours"]:
                    threats.append(self._create_threat_event(
                        ThreatType.TIMING_ANOMALY, ThreatLevel.MEDIUM, user_id,
                        request_data.get("ip_address"), request_data.get("timestamp"),
                        {"unusual_hour": current_hour, "usual_hours": profile.normal_patterns["usual_hours"]}, 0.6
                    ))
        
        # Check for rapid IP changes
        current_ip = request_data.get("ip_address")
        if current_ip and "last_ip" in profile.normal_patterns:
            if current_ip != profile.normal_patterns["last_ip"]:
                ip_changes = profile.normal_patterns.get("ip_changes", 0) + 1
                profile.normal_patterns["ip_changes"] = ip_changes
                
                if ip_changes > self.thresholds["suspicious_ip_changes"]:
                    threats.append(self._create_threat_event(
                        ThreatType.ANOMALOUS_BEHAVIOR, ThreatLevel.HIGH, user_id,
                        current_ip, request_data.get("timestamp"),
                        {"ip_changes": ip_changes, "threshold": self.thresholds["suspicious_ip_changes"]}, 0.8
                    ))
        
        # Update profile
        profile.last_activity = timestamp  # Use the parsed timestamp
        if current_ip:
            profile.normal_patterns["last_ip"] = current_ip
        
        return threats
    
    def _check_rate_limit_violations(self, user_id: Optional[str], ip_address: str, 
                                   timestamp: datetime) -> List[ThreatEvent]:
        """Check for rate limit violations"""
        threats = []
        
        # Count recent requests
        recent_requests = [
            event for event in self.threat_events
            if event.timestamp > timestamp - timedelta(minutes=1)
            and event.ip_address == ip_address
        ]
        
        if len(recent_requests) > 100:  # More than 100 requests per minute
            threats.append(self._create_threat_event(
                ThreatType.RATE_LIMIT_VIOLATION, ThreatLevel.HIGH, user_id, ip_address, timestamp,
                {"requests_per_minute": len(recent_requests), "threshold": 100}, 0.9
            ))
        
        return threats
    
    def _check_geographic_anomalies(self, user_id: Optional[str], ip_address: str, 
                                  timestamp: datetime) -> List[ThreatEvent]:
        """Check for geographic anomalies"""
        threats = []
        
        # This would integrate with a geo-IP service
        # For now, we'll implement a basic version
        if user_id and user_id in self.user_profiles:
            profile = self.user_profiles[user_id]
            if "usual_locations" in profile.normal_patterns:
                # Check if current IP represents a significant location change
                pass
        
        return threats
    
    def _check_timing_anomalies(self, user_id: Optional[str], ip_address: str, 
                               timestamp: datetime) -> List[ThreatEvent]:
        """Check for timing anomalies"""
        threats = []
        
        # Check for requests that are too close together
        if user_id and user_id in self.user_profiles:
            profile = self.user_profiles[user_id]
            if profile.last_activity:
                time_diff = (timestamp - profile.last_activity).total_seconds()
                if time_diff < self.thresholds["time_between_requests"]:
                    threats.append(self._create_threat_event(
                        ThreatType.TIMING_ANOMALY, ThreatLevel.MEDIUM, user_id, ip_address, timestamp,
                        {"time_between_requests": time_diff, "threshold": self.thresholds["time_between_requests"]}, 0.7
                    ))
        
        return threats
    
    def _calculate_threat_level(self, confidence: float, threat_type: str) -> ThreatLevel:
        """Calculate threat level based on confidence and type"""
        if confidence >= 0.9:
            return ThreatLevel.CRITICAL
        elif confidence >= 0.7:
            return ThreatLevel.HIGH
        elif confidence >= 0.5:
            return ThreatLevel.MEDIUM
        else:
            return ThreatLevel.LOW
    
    def _create_threat_event(self, threat_type: ThreatType, threat_level: ThreatLevel,
                           user_id: Optional[str], ip_address: str, timestamp: datetime,
                           details: Dict[str, Any], risk_score: float) -> ThreatEvent:
        """Create a threat event"""
        event_id = f"threat_{hashlib.md5(f'{ip_address}{timestamp}'.encode()).hexdigest()[:16]}"
        
        return ThreatEvent(
            event_id=event_id,
            threat_type=threat_type,
            threat_level=threat_level,
            user_id=user_id,
            ip_address=ip_address,
            timestamp=timestamp,
            details=details,
            risk_score=risk_score
        )
    
    def _update_user_profile(self, user_id: str, request_data: Dict[str, Any], 
                           threats: List[ThreatEvent]):
        """Update user behavior profile"""
        if user_id not in self.user_profiles:
            self.user_profiles[user_id] = UserBehaviorProfile(user_id=user_id)
        
        profile = self.user_profiles[user_id]
        
        # Update normal patterns
        current_hour = datetime.now().hour
        if "usual_hours" not in profile.normal_patterns:
            profile.normal_patterns["usual_hours"] = []
        
        if current_hour not in profile.normal_patterns["usual_hours"]:
            profile.normal_patterns["usual_hours"].append(current_hour)
        
        # Update risk score
        if threats:
            threat_scores = [threat.risk_score for threat in threats]
            profile.risk_score = min(profile.risk_score + statistics.mean(threat_scores), 1.0)
        
        # Add suspicious activities
        for threat in threats:
            if threat.threat_level in [ThreatLevel.HIGH, ThreatLevel.CRITICAL]:
                profile.suspicious_activities.append(threat.threat_type.value)
    
    def add_ip_to_blacklist(self, ip_address: str, reason: str = "Manual addition"):
        """Add IP address to blacklist"""
        self.ip_blacklist.add(ip_address)
        
        # Create threat event for blacklist addition
        event = self._create_threat_event(
            ThreatType.IP_REPUTATION, ThreatLevel.HIGH, None, ip_address,
            datetime.now(timezone.utc), {"reason": reason, "action": "blacklisted"}, 1.0
        )
        self.threat_events.append(event)
    
    def remove_ip_from_blacklist(self, ip_address: str):
        """Remove IP address from blacklist"""
        self.ip_blacklist.discard(ip_address)
    
    def add_ip_to_whitelist(self, ip_address: str):
        """Add IP address to whitelist"""
        self.ip_whitelist.add(ip_address)
    
    def remove_ip_from_whitelist(self, ip_address: str):
        """Remove IP address from whitelist"""
        self.ip_whitelist.discard(ip_address)
    
    def get_threat_summary(self, start_time: Optional[datetime] = None,
                          end_time: Optional[datetime] = None) -> Dict[str, Any]:
        """Get summary of threats in a time period"""
        if not start_time:
            start_time = datetime.now(timezone.utc) - timedelta(hours=24)
        if not end_time:
            end_time = datetime.now(timezone.utc)
        
        period_threats = [
            threat for threat in self.threat_events
            if start_time <= threat.timestamp <= end_time
        ]
        
        # Count by threat level
        level_counts = Counter(threat.threat_level.value for threat in period_threats)
        
        # Count by threat type
        type_counts = Counter(threat.threat_type.value for threat in period_threats)
        
        # Calculate average risk score
        risk_scores = [threat.risk_score for threat in period_threats]
        avg_risk = statistics.mean(risk_scores) if risk_scores else 0.0
        
        return {
            "period": {
                "start": start_time.isoformat(),
                "end": end_time.isoformat()
            },
            "total_threats": len(period_threats),
            "threats_by_level": dict(level_counts),
            "threats_by_type": dict(type_counts),
            "average_risk_score": avg_risk,
            "mitigated_threats": len([t for t in period_threats if t.mitigated]),
            "false_positives": len([t for t in period_threats if t.false_positive])
        }
    
    def get_user_risk_profile(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get risk profile for a specific user"""
        if user_id not in self.user_profiles:
            return None
        
        profile = self.user_profiles[user_id]
        
        # Get user's recent threats
        user_threats = [
            threat for threat in self.threat_events
            if threat.user_id == user_id
            and threat.timestamp > datetime.now(timezone.utc) - timedelta(days=30)
        ]
        
        return {
            "user_id": user_id,
            "risk_score": profile.risk_score,
            "last_activity": profile.last_activity.isoformat() if profile.last_activity else None,
            "suspicious_activities": profile.suspicious_activities,
            "recent_threats": len(user_threats),
            "threats_by_level": Counter(threat.threat_level.value for threat in user_threats),
            "normal_patterns": profile.normal_patterns
        }
    
    def mark_threat_mitigated(self, event_id: str, notes: str = ""):
        """Mark a threat as mitigated"""
        for threat in self.threat_events:
            if threat.event_id == event_id:
                threat.mitigated = True
                threat.notes = notes
                break
    
    def mark_threat_false_positive(self, event_id: str, notes: str = ""):
        """Mark a threat as a false positive"""
        for threat in self.threat_events:
            if threat.event_id == event_id:
                threat.false_positive = True
                threat.notes = notes
                break
    
    def cleanup_old_events(self, days: int = 90):
        """Clean up old threat events"""
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)
        self.threat_events = [
            event for event in self.threat_events
            if event.timestamp > cutoff_date
        ]

# Global threat detector instance
threat_detector = ThreatDetector()
