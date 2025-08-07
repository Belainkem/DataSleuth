"""
Health scoring components for data quality analysis.
"""

import numpy as np
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel

from .models import HealthScore, Issue, IssueType, IssueSeverity, DatasetProfile


class HealthScorer(BaseModel):
    """Health scoring engine for data quality assessment."""
    
    def calculate_health_score(
        self, 
        profile: DatasetProfile, 
        validation_issues: List[Issue], 
        anomaly_issues: List[Issue]
    ) -> HealthScore:
        """
        Calculate comprehensive health score for a dataset.
        
        Args:
            profile: Dataset profile
            validation_issues: Validation issues
            anomaly_issues: Anomaly issues
            
        Returns:
            Health score with all dimensions
        """
        # Calculate individual dimension scores
        completeness_score = self._calculate_completeness_score(profile)
        accuracy_score = self._calculate_accuracy_score(profile, validation_issues)
        consistency_score = self._calculate_consistency_score(profile, validation_issues)
        timeliness_score = self._calculate_timeliness_score(profile)
        uniqueness_score = self._calculate_uniqueness_score(profile)
        validity_score = self._calculate_validity_score(profile, validation_issues)
        
        # Calculate overall score (weighted average)
        overall_score = self._calculate_overall_score(
            completeness_score,
            accuracy_score,
            consistency_score,
            timeliness_score,
            uniqueness_score,
            validity_score
        )
        
        # Determine trend
        trend = self._determine_trend(profile)
        
        return HealthScore(
            overall_score=overall_score,
            completeness_score=completeness_score,
            accuracy_score=accuracy_score,
            consistency_score=consistency_score,
            timeliness_score=timeliness_score,
            uniqueness_score=uniqueness_score,
            validity_score=validity_score,
            trend=trend,
            last_updated=datetime.utcnow()
        )
    
    def _calculate_completeness_score(self, profile: DatasetProfile) -> float:
        """Calculate completeness score based on null values."""
        if profile.row_count == 0:
            return 0.0
        
        total_cells = profile.row_count * profile.column_count
        null_cells = sum(col.null_count for col in profile.columns)
        
        if total_cells == 0:
            return 100.0
        
        completeness_percentage = ((total_cells - null_cells) / total_cells) * 100
        
        # Apply scoring curve (higher penalty for lower completeness)
        if completeness_percentage >= 95:
            return 100.0
        elif completeness_percentage >= 90:
            return 90.0
        elif completeness_percentage >= 80:
            return 75.0
        elif completeness_percentage >= 70:
            return 60.0
        else:
            return max(0.0, completeness_percentage)
    
    def _calculate_accuracy_score(self, profile: DatasetProfile, issues: List[Issue]) -> float:
        """Calculate accuracy score based on validation issues."""
        # Start with base accuracy score
        base_score = 95.0  # Assume good accuracy by default
        
        # Deduct points for accuracy-related issues
        accuracy_issues = [issue for issue in issues if issue.type == IssueType.ACCURACY]
        
        # Calculate penalty based on issue severity and count
        penalty = 0.0
        for issue in accuracy_issues:
            if issue.severity == IssueSeverity.CRITICAL:
                penalty += 20.0
            elif issue.severity == IssueSeverity.HIGH:
                penalty += 10.0
            elif issue.severity == IssueSeverity.MEDIUM:
                penalty += 5.0
            elif issue.severity == IssueSeverity.LOW:
                penalty += 2.0
        
        # Apply penalty with diminishing returns
        penalty = min(penalty, 50.0)  # Cap penalty at 50 points
        
        return max(0.0, base_score - penalty)
    
    def _calculate_consistency_score(self, profile: DatasetProfile, issues: List[Issue]) -> float:
        """Calculate consistency score based on data consistency."""
        # Start with base consistency score
        base_score = 90.0
        
        # Deduct points for consistency issues
        consistency_issues = [issue for issue in issues if issue.type == IssueType.CONSISTENCY]
        
        penalty = 0.0
        for issue in consistency_issues:
            if issue.severity == IssueSeverity.CRITICAL:
                penalty += 15.0
            elif issue.severity == IssueSeverity.HIGH:
                penalty += 8.0
            elif issue.severity == IssueSeverity.MEDIUM:
                penalty += 4.0
            elif issue.severity == IssueSeverity.LOW:
                penalty += 2.0
        
        penalty = min(penalty, 40.0)
        
        return max(0.0, base_score - penalty)
    
    def _calculate_timeliness_score(self, profile: DatasetProfile) -> float:
        """Calculate timeliness score based on data freshness."""
        # Check if there's a timestamp column
        timestamp_columns = [col for col in profile.columns if "time" in col.name.lower() or "date" in col.name.lower()]
        
        if not timestamp_columns:
            # No timestamp column, assume good timeliness
            return 85.0
        
        # Get the most recent timestamp
        latest_timestamp = profile.last_updated
        
        if latest_timestamp is None:
            return 70.0
        
        # Calculate age of data
        now = datetime.utcnow()
        age_hours = (now - latest_timestamp).total_seconds() / 3600
        
        # Score based on data age
        if age_hours <= 1:  # Less than 1 hour old
            return 100.0
        elif age_hours <= 6:  # Less than 6 hours old
            return 95.0
        elif age_hours <= 24:  # Less than 1 day old
            return 85.0
        elif age_hours <= 72:  # Less than 3 days old
            return 70.0
        elif age_hours <= 168:  # Less than 1 week old
            return 50.0
        else:  # Older than 1 week
            return max(0.0, 100.0 - (age_hours / 24) * 5)  # 5 points per day
    
    def _calculate_uniqueness_score(self, profile: DatasetProfile) -> float:
        """Calculate uniqueness score based on duplicate values."""
        if not profile.columns:
            return 100.0
        
        # Calculate average uniqueness across columns
        uniqueness_scores = []
        
        for column in profile.columns:
            if column.unique_percentage is not None:
                uniqueness_scores.append(column.unique_percentage)
        
        if not uniqueness_scores:
            return 85.0
        
        avg_uniqueness = sum(uniqueness_scores) / len(uniqueness_scores)
        
        # Apply scoring curve
        if avg_uniqueness >= 95:
            return 100.0
        elif avg_uniqueness >= 90:
            return 90.0
        elif avg_uniqueness >= 80:
            return 75.0
        elif avg_uniqueness >= 70:
            return 60.0
        else:
            return max(0.0, avg_uniqueness)
    
    def _calculate_validity_score(self, profile: DatasetProfile, issues: List[Issue]) -> float:
        """Calculate validity score based on data format and range issues."""
        # Start with base validity score
        base_score = 90.0
        
        # Deduct points for validity issues
        validity_issues = [issue for issue in issues if issue.type == IssueType.VALIDITY]
        
        penalty = 0.0
        for issue in validity_issues:
            if issue.severity == IssueSeverity.CRITICAL:
                penalty += 15.0
            elif issue.severity == IssueSeverity.HIGH:
                penalty += 8.0
            elif issue.severity == IssueSeverity.MEDIUM:
                penalty += 4.0
            elif issue.severity == IssueSeverity.LOW:
                penalty += 2.0
        
        penalty = min(penalty, 40.0)
        
        return max(0.0, base_score - penalty)
    
    def _calculate_overall_score(
        self,
        completeness: float,
        accuracy: float,
        consistency: float,
        timeliness: float,
        uniqueness: float,
        validity: float
    ) -> float:
        """Calculate overall health score using weighted average."""
        # Define weights for each dimension
        weights = {
            "completeness": 0.25,
            "accuracy": 0.25,
            "consistency": 0.15,
            "timeliness": 0.15,
            "uniqueness": 0.10,
            "validity": 0.10
        }
        
        # Calculate weighted average
        weighted_sum = (
            completeness * weights["completeness"] +
            accuracy * weights["accuracy"] +
            consistency * weights["consistency"] +
            timeliness * weights["timeliness"] +
            uniqueness * weights["uniqueness"] +
            validity * weights["validity"]
        )
        
        return round(weighted_sum, 2)
    
    def _determine_trend(self, profile: DatasetProfile) -> str:
        """Determine trend direction based on historical data."""
        # This would compare current score with historical scores
        # For now, return a default trend
        return "stable"
    
    def get_health_level(self, score: float) -> str:
        """Get health level based on score."""
        if score >= 90:
            return "excellent"
        elif score >= 80:
            return "good"
        elif score >= 70:
            return "fair"
        elif score >= 60:
            return "poor"
        else:
            return "critical"
    
    def get_health_color(self, score: float) -> str:
        """Get color for health score visualization."""
        if score >= 90:
            return "#10B981"  # Green
        elif score >= 80:
            return "#59C9A5"  # Light green
        elif score >= 70:
            return "#F59E0B"  # Yellow
        elif score >= 60:
            return "#F97316"  # Orange
        else:
            return "#EF4444"  # Red
    
    def get_improvement_suggestions(self, health_score: HealthScore) -> List[str]:
        """Get suggestions for improving health score."""
        suggestions = []
        
        if health_score.completeness_score < 80:
            suggestions.append("Improve data completeness by reducing null values")
        
        if health_score.accuracy_score < 80:
            suggestions.append("Address data accuracy issues in validation rules")
        
        if health_score.consistency_score < 80:
            suggestions.append("Ensure data consistency across related fields")
        
        if health_score.timeliness_score < 80:
            suggestions.append("Update data more frequently to improve timeliness")
        
        if health_score.uniqueness_score < 80:
            suggestions.append("Reduce duplicate values in key columns")
        
        if health_score.validity_score < 80:
            suggestions.append("Fix data format and range validation issues")
        
        return suggestions
    
    def calculate_confidence_interval(self, health_score: HealthScore) -> tuple[float, float]:
        """Calculate confidence interval for health score."""
        # This would use statistical methods to calculate confidence interval
        # For now, return a simple range
        margin = 2.0  # 2-point margin
        return (max(0.0, health_score.overall_score - margin), 
                min(100.0, health_score.overall_score + margin))
    
    def get_benchmark_comparison(self, health_score: HealthScore, dataset_type: str) -> Dict[str, Any]:
        """Compare health score with industry benchmarks."""
        # Define benchmarks for different dataset types
        benchmarks = {
            "user_data": {"excellent": 95, "good": 85, "fair": 75},
            "transaction_data": {"excellent": 98, "good": 90, "fair": 80},
            "analytics_data": {"excellent": 90, "good": 80, "fair": 70},
            "master_data": {"excellent": 99, "good": 95, "fair": 85}
        }
        
        benchmark = benchmarks.get(dataset_type, benchmarks["analytics_data"])
        score = health_score.overall_score
        
        comparison = {
            "score": score,
            "benchmark": benchmark,
            "performance": "unknown"
        }
        
        if score >= benchmark["excellent"]:
            comparison["performance"] = "excellent"
        elif score >= benchmark["good"]:
            comparison["performance"] = "good"
        elif score >= benchmark["fair"]:
            comparison["performance"] = "fair"
        else:
            comparison["performance"] = "below_benchmark"
        
        return comparison 