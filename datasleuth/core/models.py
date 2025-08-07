"""
Core data models for DataSleuth.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field


class IssueSeverity(str, Enum):
    """Issue severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IssueType(str, Enum):
    """Types of data quality issues."""
    COMPLETENESS = "completeness"
    ACCURACY = "accuracy"
    CONSISTENCY = "consistency"
    TIMELINESS = "timeliness"
    UNIQUENESS = "uniqueness"
    VALIDITY = "validity"
    SCHEMA_DRIFT = "schema_drift"
    ANOMALY = "anomaly"


class HealthScore(BaseModel):
    """Data health score model."""
    overall_score: float = Field(..., ge=0, le=100, description="Overall health score (0-100)")
    completeness_score: float = Field(..., ge=0, le=100)
    accuracy_score: float = Field(..., ge=0, le=100)
    consistency_score: float = Field(..., ge=0, le=100)
    timeliness_score: float = Field(..., ge=0, le=100)
    uniqueness_score: float = Field(..., ge=0, le=100)
    validity_score: float = Field(..., ge=0, le=100)
    trend: str = Field(..., description="Trend direction: improving, stable, declining")
    last_updated: datetime = Field(default_factory=datetime.utcnow)


class Issue(BaseModel):
    """Data quality issue model."""
    id: str = Field(..., description="Unique issue identifier")
    type: IssueType = Field(..., description="Type of issue")
    severity: IssueSeverity = Field(..., description="Issue severity")
    title: str = Field(..., description="Issue title")
    description: str = Field(..., description="Detailed description")
    column: Optional[str] = Field(None, description="Affected column")
    table: str = Field(..., description="Affected table")
    detected_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    suggested_fix: Optional[str] = Field(None, description="Suggested fix")
    is_resolved: bool = Field(default=False)
    resolved_at: Optional[datetime] = Field(None)


class ColumnProfile(BaseModel):
    """Column-level data profile."""
    name: str = Field(..., description="Column name")
    data_type: str = Field(..., description="Data type")
    null_count: int = Field(..., description="Number of null values")
    null_percentage: float = Field(..., description="Percentage of null values")
    unique_count: int = Field(..., description="Number of unique values")
    unique_percentage: float = Field(..., description="Percentage of unique values")
    min_value: Optional[Any] = Field(None, description="Minimum value")
    max_value: Optional[Any] = Field(None, description="Maximum value")
    mean_value: Optional[float] = Field(None, description="Mean value")
    median_value: Optional[float] = Field(None, description="Median value")
    std_dev: Optional[float] = Field(None, description="Standard deviation")
    top_values: List[Dict[str, Any]] = Field(default_factory=list, description="Top values with counts")
    distribution: Dict[str, Any] = Field(default_factory=dict, description="Value distribution")


class DatasetProfile(BaseModel):
    """Dataset-level profile."""
    table_name: str = Field(..., description="Table name")
    row_count: int = Field(..., description="Total row count")
    column_count: int = Field(..., description="Total column count")
    size_bytes: int = Field(..., description="Dataset size in bytes")
    last_updated: datetime = Field(..., description="Last update timestamp")
    columns: List[ColumnProfile] = Field(..., description="Column profiles")
    schema_version: str = Field(..., description="Schema version")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class QualityResult(BaseModel):
    """Complete data quality analysis result."""
    dataset_name: str = Field(..., description="Dataset name")
    health_score: HealthScore = Field(..., description="Health score")
    issues: List[Issue] = Field(default_factory=list, description="Detected issues")
    profile: DatasetProfile = Field(..., description="Dataset profile")
    analysis_timestamp: datetime = Field(default_factory=datetime.utcnow)
    processing_time_seconds: float = Field(..., description="Analysis processing time")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AnomalyDetectionResult(BaseModel):
    """Anomaly detection result."""
    dataset_name: str = Field(..., description="Dataset name")
    anomalies: List[Dict[str, Any]] = Field(default_factory=list, description="Detected anomalies")
    anomaly_score: float = Field(..., ge=0, le=1, description="Overall anomaly score")
    confidence: float = Field(..., ge=0, le=1, description="Detection confidence")
    detection_method: str = Field(..., description="Method used for detection")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class PredictionResult(BaseModel):
    """ML prediction result."""
    dataset_name: str = Field(..., description="Dataset name")
    predicted_health_score: float = Field(..., ge=0, le=100, description="Predicted health score")
    confidence_interval: List[float] = Field(..., description="Confidence interval [lower, upper]")
    prediction_horizon_days: int = Field(..., description="Prediction horizon in days")
    risk_factors: List[str] = Field(default_factory=list, description="Identified risk factors")
    recommendations: List[str] = Field(default_factory=list, description="Recommended actions")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class MonitoringConfig(BaseModel):
    """Monitoring configuration."""
    dataset_name: str = Field(..., description="Dataset name")
    schedule: str = Field(..., description="Cron schedule for monitoring")
    alert_threshold: float = Field(..., ge=0, le=100, description="Alert threshold")
    enabled: bool = Field(default=True, description="Whether monitoring is enabled")
    rules: Dict[str, Any] = Field(default_factory=dict, description="Custom quality rules")
    notification_channels: List[str] = Field(default_factory=list, description="Notification channels") 