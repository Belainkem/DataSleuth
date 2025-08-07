"""
DataSleuth - Enterprise Data Quality & Anomaly AI Agent

AI watchdog that constantly evaluates data health.
"""

__version__ = "1.0.0"
__author__ = "DataSleuth Team"
__email__ = "support@datasleuth.ai"

from .core import DataQualityEngine, MonitoringService
from .connectors import SnowflakeConnector, BigQueryConnector, RedshiftConnector

__all__ = [
    "DataQualityEngine",
    "MonitoringService", 
    "SnowflakeConnector",
    "BigQueryConnector",
    "RedshiftConnector",
] 