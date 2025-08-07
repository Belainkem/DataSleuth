"""
Core data quality engine.
"""

import time
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4

import pandas as pd
from pydantic import BaseModel

from .models import (
    QualityResult,
    HealthScore,
    Issue,
    DatasetProfile,
    ColumnProfile,
    IssueType,
    IssueSeverity,
)
from .profilers import StatisticalProfiler
from .validators import DataValidator
from .detectors import AnomalyDetector
from .scorers import HealthScorer


class DataQualityEngine(BaseModel):
    """Main data quality analysis engine."""
    
    connector: Any = None  # Data warehouse connector
    profiler: StatisticalProfiler = None
    validator: DataValidator = None
    detector: AnomalyDetector = None
    scorer: HealthScorer = None
    
    class Config:
        arbitrary_types_allowed = True
    
    def __init__(self, connector: Any, **kwargs):
        super().__init__(connector=connector, **kwargs)
        self.profiler = StatisticalProfiler(connector)
        self.validator = DataValidator(connector)
        self.detector = AnomalyDetector(connector)
        self.scorer = HealthScorer()
    
    def analyze_dataset(self, dataset_name: str, **kwargs) -> QualityResult:
        """
        Perform comprehensive data quality analysis on a dataset.
        
        Args:
            dataset_name: Name of the dataset to analyze
            **kwargs: Additional analysis parameters
            
        Returns:
            QualityResult with complete analysis
        """
        start_time = time.time()
        
        # Step 1: Statistical profiling
        profile = self.profiler.profile_dataset(dataset_name)
        
        # Step 2: Data validation
        validation_issues = self.validator.validate_dataset(dataset_name, profile)
        
        # Step 3: Anomaly detection
        anomalies = self.detector.detect_anomalies(dataset_name, profile)
        
        # Step 4: Health scoring
        health_score = self.scorer.calculate_health_score(
            profile, validation_issues, anomalies
        )
        
        # Step 5: Combine all issues
        all_issues = validation_issues + anomalies
        
        processing_time = time.time() - start_time
        
        return QualityResult(
            dataset_name=dataset_name,
            health_score=health_score,
            issues=all_issues,
            profile=profile,
            processing_time_seconds=processing_time,
            metadata=kwargs
        )
    
    def analyze_column(self, dataset_name: str, column_name: str) -> ColumnProfile:
        """
        Analyze a specific column in detail.
        
        Args:
            dataset_name: Name of the dataset
            column_name: Name of the column to analyze
            
        Returns:
            Detailed column profile
        """
        return self.profiler.profile_column(dataset_name, column_name)
    
    def validate_schema(self, dataset_name: str) -> List[Issue]:
        """
        Validate dataset schema for drift and issues.
        
        Args:
            dataset_name: Name of the dataset
            
        Returns:
            List of schema-related issues
        """
        return self.validator.validate_schema(dataset_name)
    
    def detect_anomalies(self, dataset_name: str) -> List[Issue]:
        """
        Detect anomalies in the dataset.
        
        Args:
            dataset_name: Name of the dataset
            
        Returns:
            List of detected anomalies
        """
        profile = self.profiler.profile_dataset(dataset_name)
        return self.detector.detect_anomalies(dataset_name, profile)
    
    def get_health_score(self, dataset_name: str) -> HealthScore:
        """
        Get current health score for a dataset.
        
        Args:
            dataset_name: Name of the dataset
            
        Returns:
            Current health score
        """
        result = self.analyze_dataset(dataset_name)
        return result.health_score
    
    def run_quick_check(self, dataset_name: str) -> Dict[str, Any]:
        """
        Run a quick data quality check with basic metrics.
        
        Args:
            dataset_name: Name of the dataset
            
        Returns:
            Quick check results
        """
        start_time = time.time()
        
        # Basic profiling
        profile = self.profiler.profile_dataset(dataset_name, quick=True)
        
        # Basic validation
        issues = self.validator.validate_dataset(dataset_name, profile, quick=True)
        
        # Basic health score
        health_score = self.scorer.calculate_health_score(profile, issues, [])
        
        processing_time = time.time() - start_time
        
        return {
            "dataset_name": dataset_name,
            "health_score": health_score.overall_score,
            "issue_count": len(issues),
            "row_count": profile.row_count,
            "column_count": profile.column_count,
            "processing_time_seconds": processing_time,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def compare_versions(self, dataset_name: str, version1: str, version2: str) -> Dict[str, Any]:
        """
        Compare two versions of a dataset.
        
        Args:
            dataset_name: Name of the dataset
            version1: First version identifier
            version2: Second version identifier
            
        Returns:
            Comparison results
        """
        # Get profiles for both versions
        profile1 = self.profiler.profile_dataset(f"{dataset_name}_{version1}")
        profile2 = self.profiler.profile_dataset(f"{dataset_name}_{version2}")
        
        # Compare schemas
        schema_changes = self._compare_schemas(profile1, profile2)
        
        # Compare statistics
        stat_changes = self._compare_statistics(profile1, profile2)
        
        return {
            "dataset_name": dataset_name,
            "version1": version1,
            "version2": version2,
            "schema_changes": schema_changes,
            "statistical_changes": stat_changes,
            "comparison_timestamp": datetime.utcnow().isoformat()
        }
    
    def _compare_schemas(self, profile1: DatasetProfile, profile2: DatasetProfile) -> Dict[str, Any]:
        """Compare schemas between two dataset profiles."""
        columns1 = {col.name: col for col in profile1.columns}
        columns2 = {col.name: col for col in profile2.columns}
        
        added_columns = set(columns2.keys()) - set(columns1.keys())
        removed_columns = set(columns1.keys()) - set(columns2.keys())
        common_columns = set(columns1.keys()) & set(columns2.keys())
        
        type_changes = []
        for col_name in common_columns:
            if columns1[col_name].data_type != columns2[col_name].data_type:
                type_changes.append({
                    "column": col_name,
                    "old_type": columns1[col_name].data_type,
                    "new_type": columns2[col_name].data_type
                })
        
        return {
            "added_columns": list(added_columns),
            "removed_columns": list(removed_columns),
            "type_changes": type_changes,
            "total_columns_v1": len(columns1),
            "total_columns_v2": len(columns2)
        }
    
    def _compare_statistics(self, profile1: DatasetProfile, profile2: DatasetProfile) -> Dict[str, Any]:
        """Compare statistics between two dataset profiles."""
        return {
            "row_count_change": profile2.row_count - profile1.row_count,
            "row_count_change_percentage": (
                (profile2.row_count - profile1.row_count) / profile1.row_count * 100
                if profile1.row_count > 0 else 0
            ),
            "size_change_bytes": profile2.size_bytes - profile1.size_bytes,
            "size_change_percentage": (
                (profile2.size_bytes - profile1.size_bytes) / profile1.size_bytes * 100
                if profile1.size_bytes > 0 else 0
            )
        } 