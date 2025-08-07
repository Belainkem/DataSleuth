"""
Anomaly detection components for data quality analysis.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4

from pydantic import BaseModel
from scipy import stats
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from .models import Issue, IssueType, IssueSeverity, DatasetProfile


class AnomalyDetector(BaseModel):
    """Anomaly detection engine for data quality analysis."""
    
    connector: Any = None  # Data warehouse connector
    
    class Config:
        arbitrary_types_allowed = True
    
    def __init__(self, connector: Any, **kwargs):
        super().__init__(connector=connector, **kwargs)
    
    def detect_anomalies(self, dataset_name: str, profile: DatasetProfile) -> List[Issue]:
        """
        Detect anomalies in a dataset.
        
        Args:
            dataset_name: Name of the dataset
            profile: Dataset profile
            
        Returns:
            List of detected anomalies
        """
        issues = []
        
        # Statistical anomaly detection
        stat_anomalies = self._detect_statistical_anomalies(dataset_name, profile)
        issues.extend(stat_anomalies)
        
        # Distribution drift detection
        drift_anomalies = self._detect_distribution_drift(dataset_name, profile)
        issues.extend(drift_anomalies)
        
        # Outlier detection
        outlier_anomalies = self._detect_outliers(dataset_name, profile)
        issues.extend(outlier_anomalies)
        
        # Pattern anomalies
        pattern_anomalies = self._detect_pattern_anomalies(dataset_name, profile)
        issues.extend(pattern_anomalies)
        
        return issues
    
    def _detect_statistical_anomalies(self, dataset_name: str, profile: DatasetProfile) -> List[Issue]:
        """Detect statistical anomalies using z-score and IQR methods."""
        issues = []
        
        for column in profile.columns:
            if column.data_type in ["INTEGER", "DECIMAL", "FLOAT"]:
                # Z-score anomaly detection
                z_score_anomalies = self._detect_z_score_anomalies(dataset_name, column)
                issues.extend(z_score_anomalies)
                
                # IQR anomaly detection
                iqr_anomalies = self._detect_iqr_anomalies(dataset_name, column)
                issues.extend(iqr_anomalies)
        
        return issues
    
    def _detect_z_score_anomalies(self, dataset_name: str, column: Any) -> List[Issue]:
        """Detect anomalies using z-score method."""
        issues = []
        
        # Get column statistics
        mean_val = column.mean_value
        std_val = column.std_dev
        
        if mean_val is not None and std_val is not None and std_val > 0:
            # Calculate z-scores for min and max values
            if column.min_value is not None:
                z_score_min = abs((column.min_value - mean_val) / std_val)
                if z_score_min > 3.0:  # More than 3 standard deviations
                    issues.append(Issue(
                        id=str(uuid4()),
                        type=IssueType.ANOMALY,
                        severity=IssueSeverity.MEDIUM,
                        title=f"Statistical anomaly detected: {column.name}",
                        description=f"Minimum value {column.min_value} is {z_score_min:.2f} standard deviations from mean",
                        table=dataset_name,
                        column=column.name,
                        metadata={
                            "anomaly_type": "z_score",
                            "z_score": z_score_min,
                            "value": column.min_value,
                            "mean": mean_val,
                            "std_dev": std_val
                        },
                        suggested_fix="Investigate extreme minimum value"
                    ))
            
            if column.max_value is not None:
                z_score_max = abs((column.max_value - mean_val) / std_val)
                if z_score_max > 3.0:
                    issues.append(Issue(
                        id=str(uuid4()),
                        type=IssueType.ANOMALY,
                        severity=IssueSeverity.MEDIUM,
                        title=f"Statistical anomaly detected: {column.name}",
                        description=f"Maximum value {column.max_value} is {z_score_max:.2f} standard deviations from mean",
                        table=dataset_name,
                        column=column.name,
                        metadata={
                            "anomaly_type": "z_score",
                            "z_score": z_score_max,
                            "value": column.max_value,
                            "mean": mean_val,
                            "std_dev": std_val
                        },
                        suggested_fix="Investigate extreme maximum value"
                    ))
        
        return issues
    
    def _detect_iqr_anomalies(self, dataset_name: str, column: Any) -> List[Issue]:
        """Detect anomalies using IQR method."""
        issues = []
        
        # Get percentiles for IQR calculation
        percentiles = column.distribution.get("percentiles", {})
        q1 = percentiles.get("25")
        q3 = percentiles.get("75")
        
        if q1 is not None and q3 is not None:
            iqr = q3 - q1
            lower_bound = q1 - 1.5 * iqr
            upper_bound = q3 + 1.5 * iqr
            
            # Check for outliers
            if column.min_value is not None and column.min_value < lower_bound:
                issues.append(Issue(
                    id=str(uuid4()),
                    type=IssueType.ANOMALY,
                    severity=IssueSeverity.MEDIUM,
                    title=f"IQR outlier detected: {column.name}",
                    description=f"Minimum value {column.min_value} is below IQR lower bound {lower_bound:.2f}",
                    table=dataset_name,
                    column=column.name,
                    metadata={
                        "anomaly_type": "iqr_outlier",
                        "value": column.min_value,
                        "lower_bound": lower_bound,
                        "q1": q1,
                        "q3": q3,
                        "iqr": iqr
                    },
                    suggested_fix="Investigate outlier below IQR lower bound"
                ))
            
            if column.max_value is not None and column.max_value > upper_bound:
                issues.append(Issue(
                    id=str(uuid4()),
                    type=IssueType.ANOMALY,
                    severity=IssueSeverity.MEDIUM,
                    title=f"IQR outlier detected: {column.name}",
                    description=f"Maximum value {column.max_value} is above IQR upper bound {upper_bound:.2f}",
                    table=dataset_name,
                    column=column.name,
                    metadata={
                        "anomaly_type": "iqr_outlier",
                        "value": column.max_value,
                        "upper_bound": upper_bound,
                        "q1": q1,
                        "q3": q3,
                        "iqr": iqr
                    },
                    suggested_fix="Investigate outlier above IQR upper bound"
                ))
        
        return issues
    
    def _detect_distribution_drift(self, dataset_name: str, profile: DatasetProfile) -> List[Issue]:
        """Detect distribution drift compared to historical data."""
        issues = []
        
        # Get historical distribution for comparison
        historical_distributions = self._get_historical_distributions(dataset_name)
        
        for column in profile.columns:
            if column.name in historical_distributions:
                hist_dist = historical_distributions[column.name]
                current_dist = column.distribution
                
                # Compare distributions using statistical tests
                drift_score = self._calculate_distribution_drift(current_dist, hist_dist)
                
                if drift_score > 0.1:  # Configurable threshold
                    issues.append(Issue(
                        id=str(uuid4()),
                        type=IssueType.ANOMALY,
                        severity=IssueSeverity.HIGH,
                        title=f"Distribution drift detected: {column.name}",
                        description=f"Distribution has changed significantly (drift score: {drift_score:.3f})",
                        table=dataset_name,
                        column=column.name,
                        metadata={
                            "anomaly_type": "distribution_drift",
                            "drift_score": drift_score,
                            "current_distribution": current_dist,
                            "historical_distribution": hist_dist
                        },
                        suggested_fix="Investigate recent changes that may have caused distribution drift"
                    ))
        
        return issues
    
    def _detect_outliers(self, dataset_name: str, profile: DatasetProfile) -> List[Issue]:
        """Detect outliers using machine learning methods."""
        issues = []
        
        # Get sample data for ML-based outlier detection
        sample_data = self._get_column_samples(dataset_name, profile)
        
        for column_name, data in sample_data.items():
            if len(data) > 10:  # Need sufficient data for ML
                outliers = self._detect_ml_outliers(data)
                
                if len(outliers) > 0:
                    outlier_percentage = (len(outliers) / len(data)) * 100
                    
                    if outlier_percentage > 5.0:  # More than 5% outliers
                        issues.append(Issue(
                            id=str(uuid4()),
                            type=IssueType.ANOMALY,
                            severity=IssueSeverity.MEDIUM,
                            title=f"ML outlier detection: {column_name}",
                            description=f"Detected {len(outliers)} outliers ({outlier_percentage:.1f}% of data)",
                            table=dataset_name,
                            column=column_name,
                            metadata={
                                "anomaly_type": "ml_outlier",
                                "outlier_count": len(outliers),
                                "outlier_percentage": outlier_percentage,
                                "total_samples": len(data)
                            },
                            suggested_fix="Review and validate outlier values"
                        ))
        
        return issues
    
    def _detect_pattern_anomalies(self, dataset_name: str, profile: DatasetProfile) -> List[Issue]:
        """Detect pattern-based anomalies."""
        issues = []
        
        # Check for unusual patterns in categorical data
        for column in profile.columns:
            if column.data_type == "VARCHAR" and column.top_values:
                pattern_anomalies = self._detect_categorical_patterns(dataset_name, column)
                issues.extend(pattern_anomalies)
        
        return issues
    
    def _detect_categorical_patterns(self, dataset_name: str, column: Any) -> List[Issue]:
        """Detect anomalies in categorical data patterns."""
        issues = []
        
        # Check for unusual value distributions
        if column.top_values:
            total_count = sum(item["count"] for item in column.top_values)
            
            for value_info in column.top_values:
                percentage = (value_info["count"] / total_count) * 100
                
                # Check for unusually dominant values
                if percentage > 80.0:  # More than 80% of data is one value
                    issues.append(Issue(
                        id=str(uuid4()),
                        type=IssueType.ANOMALY,
                        severity=IssueSeverity.MEDIUM,
                        title=f"Unusual value dominance: {column.name}",
                        description=f"Value '{value_info['value']}' represents {percentage:.1f}% of data",
                        table=dataset_name,
                        column=column.name,
                        metadata={
                            "anomaly_type": "value_dominance",
                            "dominant_value": value_info["value"],
                            "percentage": percentage,
                            "count": value_info["count"]
                        },
                        suggested_fix="Investigate why one value dominates the column"
                    ))
                
                # Check for suspicious patterns (e.g., test data)
                if self._is_suspicious_value(value_info["value"]):
                    issues.append(Issue(
                        id=str(uuid4()),
                        type=IssueType.ANOMALY,
                        severity=IssueSeverity.HIGH,
                        title=f"Suspicious value detected: {column.name}",
                        description=f"Suspicious value '{value_info['value']}' found in data",
                        table=dataset_name,
                        column=column.name,
                        metadata={
                            "anomaly_type": "suspicious_value",
                            "suspicious_value": value_info["value"],
                            "count": value_info["count"]
                        },
                        suggested_fix="Remove or replace suspicious test data"
                    ))
        
        return issues
    
    def _detect_ml_outliers(self, data: List[float]) -> List[int]:
        """Detect outliers using Isolation Forest."""
        try:
            # Prepare data
            data_array = np.array(data).reshape(-1, 1)
            
            # Standardize data
            scaler = StandardScaler()
            data_scaled = scaler.fit_transform(data_array)
            
            # Apply Isolation Forest
            iso_forest = IsolationForest(contamination=0.1, random_state=42)
            predictions = iso_forest.fit_predict(data_scaled)
            
            # Return indices of outliers (predictions == -1)
            outlier_indices = [i for i, pred in enumerate(predictions) if pred == -1]
            
            return outlier_indices
        except Exception:
            # Return empty list if ML detection fails
            return []
    
    def _get_historical_distributions(self, dataset_name: str) -> Dict[str, Dict[str, Any]]:
        """Get historical distribution data for comparison."""
        # This would retrieve historical distribution data
        # For now, return empty dict
        return {}
    
    def _calculate_distribution_drift(self, current: Dict[str, Any], historical: Dict[str, Any]) -> float:
        """Calculate distribution drift score."""
        # This would implement statistical tests like KS test or chi-square
        # For now, return mock drift score
        return 0.05
    
    def _get_column_samples(self, dataset_name: str, profile: DatasetProfile) -> Dict[str, List[float]]:
        """Get sample data for ML-based outlier detection."""
        # This would sample data from each column
        # For now, return mock data
        samples = {}
        for column in profile.columns:
            if column.data_type in ["INTEGER", "DECIMAL", "FLOAT"]:
                # Generate mock sample data
                samples[column.name] = np.random.normal(
                    loc=column.mean_value or 0,
                    scale=column.std_dev or 1,
                    size=100
                ).tolist()
        
        return samples
    
    def _is_suspicious_value(self, value: Any) -> bool:
        """Check if a value is suspicious (e.g., test data)."""
        if isinstance(value, str):
            suspicious_patterns = [
                "test", "demo", "example", "sample", "dummy", "fake",
                "admin", "root", "user", "password", "123", "abc"
            ]
            
            value_lower = value.lower()
            return any(pattern in value_lower for pattern in suspicious_patterns)
        
        return False
    
    def get_anomaly_summary(self, dataset_name: str, profile: DatasetProfile) -> Dict[str, Any]:
        """
        Get summary of anomaly detection results.
        
        Args:
            dataset_name: Name of the dataset
            profile: Dataset profile
            
        Returns:
            Anomaly detection summary
        """
        anomalies = self.detect_anomalies(dataset_name, profile)
        
        summary = {
            "total_anomalies": len(anomalies),
            "by_type": {},
            "by_severity": {},
            "by_column": {}
        }
        
        for anomaly in anomalies:
            # Count by type
            anomaly_type = anomaly.type.value
            summary["by_type"][anomaly_type] = summary["by_type"].get(anomaly_type, 0) + 1
            
            # Count by severity
            severity = anomaly.severity.value
            summary["by_severity"][severity] = summary["by_severity"].get(severity, 0) + 1
            
            # Count by column
            if anomaly.column:
                summary["by_column"][anomaly.column] = summary["by_column"].get(anomaly.column, 0) + 1
        
        return summary 