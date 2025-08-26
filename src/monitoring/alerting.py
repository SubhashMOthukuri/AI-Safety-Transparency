#!/usr/bin/env python3
"""
Alerting and Notifications System
Monitors metrics and sends alerts when thresholds are exceeded
"""

import json
import smtplib
import asyncio
import aiohttp
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional, Callable, Union
from dataclasses import dataclass, field
from enum import Enum
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from .metrics_collector import MetricsCollector, metrics_collector

logger = logging.getLogger(__name__)

class AlertSeverity(Enum):
    """Alert severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class AlertStatus(Enum):
    """Alert status"""
    ACTIVE = "active"
    RESOLVED = "resolved"
    ACKNOWLEDGED = "acknowledged"
    SUPPRESSED = "suppressed"

class NotificationChannel(Enum):
    """Notification channels"""
    EMAIL = "email"
    SLACK = "slack"
    WEBHOOK = "webhook"
    SMS = "sms"
    PAGERDUTY = "pagerduty"

@dataclass
class AlertRule:
    """Alert rule definition"""
    id: str
    name: str
    description: str
    metric_name: str
    condition: str  # e.g., "> 80", "< 0.95", "== 0"
    threshold: float
    severity: AlertSeverity
    channels: List[NotificationChannel]
    evaluation_window_minutes: int = 5
    evaluation_frequency_seconds: int = 60
    consecutive_breaches: int = 2
    enabled: bool = True
    tags: Dict[str, str] = field(default_factory=dict)
    
    def evaluate(self, current_value: float, historical_values: List[float]) -> bool:
        """Evaluate if the rule should trigger an alert"""
        if not self.enabled:
            return False
        
        if self.condition.startswith(">="):
            return current_value >= self.threshold
        elif self.condition.startswith("<="):
            return current_value <= self.threshold
        elif self.condition.startswith(">"):
            return current_value > self.threshold
        elif self.condition.startswith("<"):
            return current_value < self.threshold
        elif self.condition.startswith("=="):
            return current_value == self.threshold
        elif self.condition.startswith("!="):
            return current_value != self.threshold
        elif self.condition == "increasing":
            return len(historical_values) >= 2 and all(
                historical_values[i] <= historical_values[i+1] 
                for i in range(len(historical_values)-1)
            )
        elif self.condition == "decreasing":
            return len(historical_values) >= 2 and all(
                historical_values[i] >= historical_values[i+1] 
                for i in range(len(historical_values)-1)
            )
        else:
            return False

@dataclass
class Alert:
    """Active alert instance"""
    id: str
    rule_id: str
    rule_name: str
    metric_name: str
    current_value: float
    threshold: float
    severity: AlertSeverity
    status: AlertStatus
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None
    message: str = ""
    context: Dict[str, Any] = field(default_factory=dict)

@dataclass
class NotificationConfig:
    """Notification channel configuration"""
    channel: NotificationChannel
    config: Dict[str, Any]

class AlertManager:
    """Manages alerts and notifications"""
    
    def __init__(self, metrics_collector: MetricsCollector):
        self.metrics_collector = metrics_collector
        self.rules: Dict[str, AlertRule] = {}
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_history: List[Alert] = []
        self.notification_configs: Dict[NotificationChannel, NotificationConfig] = {}
        
        # State tracking for consecutive breaches
        self.rule_breach_counts: Dict[str, int] = {}
        
        # Evaluation state
        self.running = False
        self.evaluation_task = None
        
        # Default rules
        self._create_default_rules()
    
    def _create_default_rules(self):
        """Create default alerting rules"""
        default_rules = [
            AlertRule(
                id="high_cpu_usage",
                name="High CPU Usage",
                description="CPU usage is above 80%",
                metric_name="system.cpu.usage",
                condition="> 80",
                threshold=80.0,
                severity=AlertSeverity.HIGH,
                channels=[NotificationChannel.EMAIL, NotificationChannel.SLACK],
                consecutive_breaches=3
            ),
            AlertRule(
                id="high_memory_usage",
                name="High Memory Usage", 
                description="Memory usage is above 85%",
                metric_name="system.memory.usage",
                condition="> 85",
                threshold=85.0,
                severity=AlertSeverity.HIGH,
                channels=[NotificationChannel.EMAIL],
                consecutive_breaches=2
            ),
            AlertRule(
                id="high_disk_usage",
                name="High Disk Usage",
                description="Disk usage is above 90%",
                metric_name="system.disk.usage", 
                condition="> 90",
                threshold=90.0,
                severity=AlertSeverity.CRITICAL,
                channels=[NotificationChannel.EMAIL, NotificationChannel.SLACK],
                consecutive_breaches=1
            ),
            AlertRule(
                id="high_error_rate",
                name="High Error Rate",
                description="Application error rate is elevated",
                metric_name="app.errors.total",
                condition="increasing",
                threshold=10.0,
                severity=AlertSeverity.HIGH,
                channels=[NotificationChannel.EMAIL, NotificationChannel.SLACK],
                evaluation_window_minutes=10
            ),
            AlertRule(
                id="security_threats_detected",
                name="Security Threats Detected", 
                description="Security threats are being detected",
                metric_name="app.security.threats",
                condition="increasing",
                threshold=5.0,
                severity=AlertSeverity.CRITICAL,
                channels=[NotificationChannel.EMAIL, NotificationChannel.SLACK],
                evaluation_window_minutes=5,
                consecutive_breaches=1
            ),
            AlertRule(
                id="slow_response_time",
                name="Slow Response Time",
                description="Average response time is above 2 seconds",
                metric_name="app.response.time",
                condition="> 2.0",
                threshold=2.0,
                severity=AlertSeverity.MEDIUM,
                channels=[NotificationChannel.EMAIL],
                evaluation_window_minutes=10,
                consecutive_breaches=3
            )
        ]
        
        for rule in default_rules:
            self.rules[rule.id] = rule
    
    def add_rule(self, rule: AlertRule):
        """Add an alert rule"""
        self.rules[rule.id] = rule
        logger.info(f"Added alert rule: {rule.name}")
    
    def remove_rule(self, rule_id: str):
        """Remove an alert rule"""
        if rule_id in self.rules:
            del self.rules[rule_id]
            logger.info(f"Removed alert rule: {rule_id}")
    
    def configure_notification(self, channel: NotificationChannel, config: Dict[str, Any]):
        """Configure a notification channel"""
        self.notification_configs[channel] = NotificationConfig(channel, config)
        logger.info(f"Configured notification channel: {channel.value}")
    
    async def start_monitoring(self):
        """Start alert monitoring"""
        if self.running:
            return
        
        self.running = True
        self.evaluation_task = asyncio.create_task(self._evaluation_loop())
        logger.info("Alert monitoring started")
    
    async def stop_monitoring(self):
        """Stop alert monitoring"""
        self.running = False
        if self.evaluation_task:
            self.evaluation_task.cancel()
            try:
                await self.evaluation_task
            except asyncio.CancelledError:
                pass
        logger.info("Alert monitoring stopped")
    
    async def _evaluation_loop(self):
        """Main evaluation loop"""
        while self.running:
            try:
                await self._evaluate_rules()
                await asyncio.sleep(60)  # Evaluate every minute
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Alert evaluation error: {e}")
                await asyncio.sleep(60)
    
    async def _evaluate_rules(self):
        """Evaluate all alert rules"""
        current_time = datetime.now(timezone.utc)
        
        for rule_id, rule in self.rules.items():
            if not rule.enabled:
                continue
            
            try:
                # Get current metric value
                metric_series = self.metrics_collector.get_metric(rule.metric_name)
                if not metric_series:
                    continue
                
                latest_point = metric_series.get_latest()
                if not latest_point:
                    continue
                
                current_value = latest_point.value
                
                # Get historical values for the evaluation window
                start_time = current_time - timedelta(minutes=rule.evaluation_window_minutes)
                historical_points = metric_series.get_range(start_time, current_time)
                historical_values = [p.value for p in historical_points]
                
                # Evaluate the rule
                should_alert = rule.evaluate(current_value, historical_values)
                
                if should_alert:
                    # Track consecutive breaches
                    self.rule_breach_counts[rule_id] = self.rule_breach_counts.get(rule_id, 0) + 1
                    
                    # Only trigger alert if we've had enough consecutive breaches
                    if self.rule_breach_counts[rule_id] >= rule.consecutive_breaches:
                        await self._trigger_alert(rule, current_value, current_time)
                else:
                    # Reset breach count and resolve any active alerts
                    self.rule_breach_counts[rule_id] = 0
                    await self._resolve_alerts_for_rule(rule_id, current_time)
                    
            except Exception as e:
                logger.error(f"Error evaluating rule {rule_id}: {e}")
    
    async def _trigger_alert(self, rule: AlertRule, current_value: float, timestamp: datetime):
        """Trigger an alert"""
        # Check if we already have an active alert for this rule
        existing_alert = None
        for alert in self.active_alerts.values():
            if alert.rule_id == rule.id and alert.status == AlertStatus.ACTIVE:
                existing_alert = alert
                break
        
        if existing_alert:
            # Update existing alert
            existing_alert.current_value = current_value
            existing_alert.updated_at = timestamp
        else:
            # Create new alert
            alert_id = f"{rule.id}_{int(timestamp.timestamp())}"
            
            alert = Alert(
                id=alert_id,
                rule_id=rule.id,
                rule_name=rule.name,
                metric_name=rule.metric_name,
                current_value=current_value,
                threshold=rule.threshold,
                severity=rule.severity,
                status=AlertStatus.ACTIVE,
                created_at=timestamp,
                updated_at=timestamp,
                message=f"{rule.description}. Current value: {current_value}, Threshold: {rule.threshold}",
                context={
                    "condition": rule.condition,
                    "evaluation_window_minutes": rule.evaluation_window_minutes,
                    "tags": rule.tags
                }
            )
            
            self.active_alerts[alert_id] = alert
            self.alert_history.append(alert)
            
            # Send notifications
            await self._send_notifications(alert, rule)
            
            logger.warning(f"Alert triggered: {rule.name} - {alert.message}")
    
    async def _resolve_alerts_for_rule(self, rule_id: str, timestamp: datetime):
        """Resolve active alerts for a specific rule"""
        resolved_alerts = []
        
        for alert_id, alert in self.active_alerts.items():
            if alert.rule_id == rule_id and alert.status == AlertStatus.ACTIVE:
                alert.status = AlertStatus.RESOLVED
                alert.resolved_at = timestamp
                alert.updated_at = timestamp
                resolved_alerts.append(alert)
        
        # Remove resolved alerts from active alerts
        for alert in resolved_alerts:
            if alert.id in self.active_alerts:
                del self.active_alerts[alert.id]
            
            rule = self.rules.get(alert.rule_id)
            if rule:
                await self._send_resolution_notifications(alert, rule)
                logger.info(f"Alert resolved: {alert.rule_name}")
    
    async def _send_notifications(self, alert: Alert, rule: AlertRule):
        """Send notifications for an alert"""
        for channel in rule.channels:
            if channel in self.notification_configs:
                try:
                    await self._send_notification(channel, alert, "triggered")
                except Exception as e:
                    logger.error(f"Failed to send {channel.value} notification: {e}")
    
    async def _send_resolution_notifications(self, alert: Alert, rule: AlertRule):
        """Send resolution notifications for an alert"""
        for channel in rule.channels:
            if channel in self.notification_configs:
                try:
                    await self._send_notification(channel, alert, "resolved")
                except Exception as e:
                    logger.error(f"Failed to send {channel.value} resolution notification: {e}")
    
    async def _send_notification(self, channel: NotificationChannel, alert: Alert, action: str):
        """Send a notification to a specific channel"""
        config = self.notification_configs[channel].config
        
        if channel == NotificationChannel.EMAIL:
            await self._send_email_notification(config, alert, action)
        elif channel == NotificationChannel.SLACK:
            await self._send_slack_notification(config, alert, action)
        elif channel == NotificationChannel.WEBHOOK:
            await self._send_webhook_notification(config, alert, action)
    
    async def _send_email_notification(self, config: Dict[str, Any], alert: Alert, action: str):
        """Send email notification"""
        smtp_server = config.get("smtp_server", "localhost")
        smtp_port = config.get("smtp_port", 587)
        username = config.get("username")
        password = config.get("password")
        from_email = config.get("from_email", "alerts@transparency-system.com")
        to_emails = config.get("to_emails", [])
        
        if not to_emails:
            return
        
        subject = f"[{alert.severity.value.upper()}] Alert {action}: {alert.rule_name}"
        
        body = f"""
Alert {action.title()}: {alert.rule_name}

Severity: {alert.severity.value.upper()}
Metric: {alert.metric_name}
Current Value: {alert.current_value}
Threshold: {alert.threshold}
Time: {alert.updated_at.strftime('%Y-%m-%d %H:%M:%S UTC')}

Description: {alert.message}

Alert ID: {alert.id}
"""
        
        msg = MIMEMultipart()
        msg['From'] = from_email
        msg['To'] = ", ".join(to_emails)
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))
        
        try:
            server = smtplib.SMTP(smtp_server, smtp_port)
            if username and password:
                server.starttls()
                server.login(username, password)
            
            server.send_message(msg)
            server.quit()
            
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
    
    async def _send_slack_notification(self, config: Dict[str, Any], alert: Alert, action: str):
        """Send Slack notification"""
        webhook_url = config.get("webhook_url")
        if not webhook_url:
            return
        
        color = {
            AlertSeverity.LOW: "#36a64f",
            AlertSeverity.MEDIUM: "#ff9500", 
            AlertSeverity.HIGH: "#ff0000",
            AlertSeverity.CRITICAL: "#800000"
        }.get(alert.severity, "#808080")
        
        emoji = {
            AlertSeverity.LOW: ":warning:",
            AlertSeverity.MEDIUM: ":exclamation:",
            AlertSeverity.HIGH: ":rotating_light:",
            AlertSeverity.CRITICAL: ":fire:"
        }.get(alert.severity, ":question:")
        
        if action == "resolved":
            emoji = ":white_check_mark:"
            color = "#36a64f"
        
        payload = {
            "text": f"Alert {action}: {alert.rule_name}",
            "attachments": [
                {
                    "color": color,
                    "fields": [
                        {"title": "Severity", "value": alert.severity.value.upper(), "short": True},
                        {"title": "Metric", "value": alert.metric_name, "short": True},
                        {"title": "Current Value", "value": str(alert.current_value), "short": True},
                        {"title": "Threshold", "value": str(alert.threshold), "short": True},
                        {"title": "Time", "value": alert.updated_at.strftime('%Y-%m-%d %H:%M:%S UTC'), "short": False},
                        {"title": "Description", "value": alert.message, "short": False}
                    ],
                    "footer": f"Alert ID: {alert.id}"
                }
            ]
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(webhook_url, json=payload) as response:
                if response.status != 200:
                    logger.error(f"Slack notification failed: {response.status}")
    
    async def _send_webhook_notification(self, config: Dict[str, Any], alert: Alert, action: str):
        """Send webhook notification"""
        url = config.get("url")
        if not url:
            return
        
        payload = {
            "action": action,
            "alert": {
                "id": alert.id,
                "rule_id": alert.rule_id,
                "rule_name": alert.rule_name,
                "metric_name": alert.metric_name,
                "current_value": alert.current_value,
                "threshold": alert.threshold,
                "severity": alert.severity.value,
                "status": alert.status.value,
                "created_at": alert.created_at.isoformat(),
                "updated_at": alert.updated_at.isoformat(),
                "message": alert.message,
                "context": alert.context
            }
        }
        
        headers = config.get("headers", {})
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, headers=headers) as response:
                if response.status not in [200, 201, 202]:
                    logger.error(f"Webhook notification failed: {response.status}")
    
    def acknowledge_alert(self, alert_id: str, acknowledged_by: str):
        """Acknowledge an alert"""
        if alert_id in self.active_alerts:
            alert = self.active_alerts[alert_id]
            alert.status = AlertStatus.ACKNOWLEDGED
            alert.acknowledged_at = datetime.now(timezone.utc)
            alert.acknowledged_by = acknowledged_by
            alert.updated_at = datetime.now(timezone.utc)
            
            logger.info(f"Alert acknowledged: {alert.rule_name} by {acknowledged_by}")
    
    def get_active_alerts(self) -> List[Alert]:
        """Get all active alerts"""
        return list(self.active_alerts.values())
    
    def get_alert_history(self, hours: int = 24) -> List[Alert]:
        """Get alert history for the specified time period"""
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours)
        return [alert for alert in self.alert_history if alert.created_at >= cutoff_time]
    
    def get_alert_summary(self) -> Dict[str, Any]:
        """Get summary of alert status"""
        active_alerts = self.get_active_alerts()
        recent_history = self.get_alert_history(24)
        
        severity_counts = {}
        for severity in AlertSeverity:
            severity_counts[severity.value] = len([a for a in active_alerts if a.severity == severity])
        
        return {
            "active_alerts": len(active_alerts),
            "alerts_last_24h": len(recent_history),
            "by_severity": severity_counts,
            "rules_configured": len(self.rules),
            "rules_enabled": len([r for r in self.rules.values() if r.enabled]),
            "notification_channels": len(self.notification_configs)
        }

# Global alert manager instance
alert_manager = AlertManager(metrics_collector)

# Convenience functions
def add_alert_rule(rule: AlertRule):
    """Add an alert rule"""
    alert_manager.add_rule(rule)

def configure_email_notifications(smtp_server: str, username: str, password: str, 
                                from_email: str, to_emails: List[str]):
    """Configure email notifications"""
    config = {
        "smtp_server": smtp_server,
        "username": username,
        "password": password,
        "from_email": from_email,
        "to_emails": to_emails
    }
    alert_manager.configure_notification(NotificationChannel.EMAIL, config)

def configure_slack_notifications(webhook_url: str):
    """Configure Slack notifications"""
    config = {"webhook_url": webhook_url}
    alert_manager.configure_notification(NotificationChannel.SLACK, config)
