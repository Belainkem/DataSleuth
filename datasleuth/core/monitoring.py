"""
Monitoring service for automated data quality checks.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Callable
from uuid import uuid4

import schedule
from pydantic import BaseModel

from .engine import DataQualityEngine
from .models import MonitoringConfig, QualityResult, Issue, IssueSeverity


class MonitoringService(BaseModel):
    """Automated monitoring service for data quality."""
    
    engine: DataQualityEngine = None
    configs: Dict[str, MonitoringConfig] = {}
    callbacks: List[Callable] = []
    is_running: bool = False
    
    class Config:
        arbitrary_types_allowed = True
    
    def __init__(self, engine: DataQualityEngine = None, **kwargs):
        super().__init__(engine=engine, **kwargs)
        self.logger = logging.getLogger(__name__)
    
    def add_dataset(self, dataset_name: str, schedule: str = "daily", **kwargs) -> str:
        """
        Add a dataset to monitoring.
        
        Args:
            dataset_name: Name of the dataset to monitor
            schedule: Cron schedule (e.g., "daily", "hourly", "0 2 * * *")
            **kwargs: Additional configuration options
            
        Returns:
            Monitoring configuration ID
        """
        config_id = str(uuid4())
        
        config = MonitoringConfig(
            dataset_name=dataset_name,
            schedule=schedule,
            alert_threshold=kwargs.get("alert_threshold", 80.0),
            enabled=kwargs.get("enabled", True),
            rules=kwargs.get("rules", {}),
            notification_channels=kwargs.get("notification_channels", [])
        )
        
        self.configs[config_id] = config
        
        # Schedule the monitoring job
        self._schedule_job(config_id, config)
        
        self.logger.info(f"Added dataset {dataset_name} to monitoring with schedule {schedule}")
        
        return config_id
    
    def remove_dataset(self, config_id: str) -> bool:
        """
        Remove a dataset from monitoring.
        
        Args:
            config_id: Monitoring configuration ID
            
        Returns:
            True if removed successfully
        """
        if config_id in self.configs:
            config = self.configs[config_id]
            
            # Clear the scheduled job
            schedule.clear(config_id)
            
            # Remove from configs
            del self.configs[config_id]
            
            self.logger.info(f"Removed dataset {config.dataset_name} from monitoring")
            return True
        
        return False
    
    def update_config(self, config_id: str, **kwargs) -> bool:
        """
        Update monitoring configuration.
        
        Args:
            config_id: Monitoring configuration ID
            **kwargs: Configuration updates
            
        Returns:
            True if updated successfully
        """
        if config_id not in self.configs:
            return False
        
        config = self.configs[config_id]
        
        # Update configuration
        for key, value in kwargs.items():
            if hasattr(config, key):
                setattr(config, key, value)
        
        # Reschedule job if schedule changed
        if "schedule" in kwargs:
            schedule.clear(config_id)
            self._schedule_job(config_id, config)
        
        self.logger.info(f"Updated monitoring configuration for {config.dataset_name}")
        return True
    
    def start(self) -> None:
        """Start the monitoring service."""
        if self.is_running:
            self.logger.warning("Monitoring service is already running")
            return
        
        self.is_running = True
        self.logger.info("Starting monitoring service")
        
        # Start the scheduler in a separate thread
        import threading
        
        def run_scheduler():
            while self.is_running:
                schedule.run_pending()
                asyncio.sleep(1)
        
        scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
        scheduler_thread.start()
    
    def stop(self) -> None:
        """Stop the monitoring service."""
        self.is_running = False
        schedule.clear()
        self.logger.info("Stopped monitoring service")
    
    def run_check(self, config_id: str) -> QualityResult:
        """
        Run a quality check for a specific dataset.
        
        Args:
            config_id: Monitoring configuration ID
            
        Returns:
            Quality check result
        """
        if config_id not in self.configs:
            raise ValueError(f"Configuration {config_id} not found")
        
        config = self.configs[config_id]
        
        if not config.enabled:
            self.logger.info(f"Monitoring disabled for {config.dataset_name}")
            return None
        
        try:
            # Run quality analysis
            result = self.engine.analyze_dataset(config.dataset_name)
            
            # Check if alert threshold is exceeded
            if result.health_score.overall_score < config.alert_threshold:
                self._trigger_alert(config, result)
            
            # Execute callbacks
            self._execute_callbacks(config, result)
            
            self.logger.info(f"Quality check completed for {config.dataset_name}: {result.health_score.overall_score}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error running quality check for {config.dataset_name}: {str(e)}")
            self._trigger_error_alert(config, str(e))
            raise
    
    def add_callback(self, callback: Callable) -> None:
        """
        Add a callback function to be executed after each quality check.
        
        Args:
            callback: Function to call with (config, result) parameters
        """
        self.callbacks.append(callback)
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get monitoring service status.
        
        Returns:
            Status information
        """
        return {
            "is_running": self.is_running,
            "total_configs": len(self.configs),
            "enabled_configs": len([c for c in self.configs.values() if c.enabled]),
            "callbacks": len(self.callbacks),
            "configs": [
                {
                    "id": config_id,
                    "dataset_name": config.dataset_name,
                    "schedule": config.schedule,
                    "enabled": config.enabled,
                    "alert_threshold": config.alert_threshold
                }
                for config_id, config in self.configs.items()
            ]
        }
    
    def get_recent_results(self, config_id: str, limit: int = 10) -> List[QualityResult]:
        """
        Get recent quality check results for a dataset.
        
        Args:
            config_id: Monitoring configuration ID
            limit: Number of recent results to return
            
        Returns:
            List of recent quality results
        """
        # This would retrieve from database
        # For now, return empty list
        return []
    
    def _schedule_job(self, config_id: str, config: MonitoringConfig) -> None:
        """Schedule a monitoring job."""
        if config.schedule == "hourly":
            schedule.every().hour.do(self.run_check, config_id).tag(config_id)
        elif config.schedule == "daily":
            schedule.every().day.at("02:00").do(self.run_check, config_id).tag(config_id)
        elif config.schedule == "weekly":
            schedule.every().monday.at("02:00").do(self.run_check, config_id).tag(config_id)
        else:
            # Assume it's a cron expression
            try:
                schedule.every().cron(config.schedule).do(self.run_check, config_id).tag(config_id)
            except Exception as e:
                self.logger.error(f"Invalid schedule format: {config.schedule}")
                # Default to daily
                schedule.every().day.at("02:00").do(self.run_check, config_id).tag(config_id)
    
    def _trigger_alert(self, config: MonitoringConfig, result: QualityResult) -> None:
        """Trigger an alert when health score is below threshold."""
        alert_message = {
            "type": "health_score_alert",
            "dataset_name": config.dataset_name,
            "current_score": result.health_score.overall_score,
            "threshold": config.alert_threshold,
            "timestamp": datetime.utcnow().isoformat(),
            "issues_count": len(result.issues),
            "critical_issues": len([i for i in result.issues if i.severity == IssueSeverity.CRITICAL])
        }
        
        self.logger.warning(f"Health score alert for {config.dataset_name}: {result.health_score.overall_score} < {config.alert_threshold}")
        
        # Send notifications
        self._send_notifications(config, alert_message)
    
    def _trigger_error_alert(self, config: MonitoringConfig, error_message: str) -> None:
        """Trigger an alert when monitoring fails."""
        alert_message = {
            "type": "monitoring_error",
            "dataset_name": config.dataset_name,
            "error": error_message,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        self.logger.error(f"Monitoring error for {config.dataset_name}: {error_message}")
        
        # Send notifications
        self._send_notifications(config, alert_message)
    
    def _send_notifications(self, config: MonitoringConfig, message: Dict[str, Any]) -> None:
        """Send notifications through configured channels."""
        for channel in config.notification_channels:
            try:
                if channel == "email":
                    self._send_email_notification(config, message)
                elif channel == "slack":
                    self._send_slack_notification(config, message)
                elif channel == "webhook":
                    self._send_webhook_notification(config, message)
                else:
                    self.logger.warning(f"Unknown notification channel: {channel}")
            except Exception as e:
                self.logger.error(f"Failed to send notification via {channel}: {str(e)}")
    
    def _send_email_notification(self, config: MonitoringConfig, message: Dict[str, Any]) -> None:
        """Send email notification."""
        # This would implement email sending
        # For now, just log
        self.logger.info(f"Email notification for {config.dataset_name}: {message}")
    
    def _send_slack_notification(self, config: MonitoringConfig, message: Dict[str, Any]) -> None:
        """Send Slack notification."""
        # This would implement Slack webhook
        # For now, just log
        self.logger.info(f"Slack notification for {config.dataset_name}: {message}")
    
    def _send_webhook_notification(self, config: MonitoringConfig, message: Dict[str, Any]) -> None:
        """Send webhook notification."""
        # This would implement webhook POST
        # For now, just log
        self.logger.info(f"Webhook notification for {config.dataset_name}: {message}")
    
    def _execute_callbacks(self, config: MonitoringConfig, result: QualityResult) -> None:
        """Execute registered callbacks."""
        for callback in self.callbacks:
            try:
                callback(config, result)
            except Exception as e:
                self.logger.error(f"Callback execution failed: {str(e)}")
    
    def get_alert_history(self, config_id: str, days: int = 30) -> List[Dict[str, Any]]:
        """
        Get alert history for a dataset.
        
        Args:
            config_id: Monitoring configuration ID
            days: Number of days to look back
            
        Returns:
            List of alert history
        """
        # This would retrieve from database
        # For now, return empty list
        return []
    
    def get_health_trends(self, config_id: str, days: int = 30) -> Dict[str, Any]:
        """
        Get health score trends for a dataset.
        
        Args:
            config_id: Monitoring configuration ID
            days: Number of days to analyze
            
        Returns:
            Trend analysis
        """
        # This would analyze historical data
        # For now, return mock data
        return {
            "trend": "stable",
            "average_score": 85.0,
            "min_score": 80.0,
            "max_score": 90.0,
            "volatility": "low"
        } 