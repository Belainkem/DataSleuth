"""
Data validation components for quality analysis.
"""

import re
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Set
from uuid import uuid4

from pydantic import BaseModel

from .models import Issue, IssueType, IssueSeverity, DatasetProfile


class DataValidator(BaseModel):
    """Data validation engine for quality checks."""
    
    connector: Any = None  # Data warehouse connector
    
    class Config:
        arbitrary_types_allowed = True
    
    def __init__(self, connector: Any, **kwargs):
        super().__init__(connector=connector, **kwargs)
    
    def validate_dataset(self, dataset_name: str, profile: DatasetProfile, quick: bool = False) -> List[Issue]:
        """
        Validate a dataset for quality issues.
        
        Args:
            dataset_name: Name of the dataset
            profile: Dataset profile
            quick: Whether to run quick validation only
            
        Returns:
            List of validation issues
        """
        issues = []
        
        # Schema validation
        schema_issues = self._validate_schema(dataset_name, profile)
        issues.extend(schema_issues)
        
        # Completeness validation
        completeness_issues = self._validate_completeness(dataset_name, profile)
        issues.extend(completeness_issues)
        
        # Uniqueness validation
        uniqueness_issues = self._validate_uniqueness(dataset_name, profile)
        issues.extend(uniqueness_issues)
        
        # Data type validation
        type_issues = self._validate_data_types(dataset_name, profile)
        issues.extend(type_issues)
        
        # Range validation
        range_issues = self._validate_ranges(dataset_name, profile)
        issues.extend(range_issues)
        
        # Format validation
        format_issues = self._validate_formats(dataset_name, profile)
        issues.extend(format_issues)
        
        if not quick:
            # Additional validations for full check
            consistency_issues = self._validate_consistency(dataset_name, profile)
            issues.extend(consistency_issues)
            
            business_rule_issues = self._validate_business_rules(dataset_name, profile)
            issues.extend(business_rule_issues)
        
        return issues
    
    def validate_schema(self, dataset_name: str) -> List[Issue]:
        """
        Validate dataset schema for drift and issues.
        
        Args:
            dataset_name: Name of the dataset
            
        Returns:
            List of schema-related issues
        """
        # Get current schema
        current_schema = self._get_current_schema(dataset_name)
        
        # Get expected schema (from metadata or configuration)
        expected_schema = self._get_expected_schema(dataset_name)
        
        issues = []
        
        # Compare schemas
        if expected_schema:
            schema_issues = self._compare_schemas(current_schema, expected_schema)
            issues.extend(schema_issues)
        
        return issues
    
    def _validate_schema(self, dataset_name: str, profile: DatasetProfile) -> List[Issue]:
        """Validate schema structure and consistency."""
        issues = []
        
        # Check for required columns
        required_columns = self._get_required_columns(dataset_name)
        missing_columns = set(required_columns) - {col.name for col in profile.columns}
        
        for missing_col in missing_columns:
            issues.append(Issue(
                id=str(uuid4()),
                type=IssueType.SCHEMA_DRIFT,
                severity=IssueSeverity.HIGH,
                title=f"Missing required column: {missing_col}",
                description=f"Required column '{missing_col}' is missing from the dataset",
                table=dataset_name,
                column=missing_col,
                suggested_fix=f"Add column '{missing_col}' to the dataset"
            ))
        
        # Check for unexpected columns
        unexpected_columns = {col.name for col in profile.columns} - set(required_columns)
        for unexpected_col in unexpected_columns:
            issues.append(Issue(
                id=str(uuid4()),
                type=IssueType.SCHEMA_DRIFT,
                severity=IssueSeverity.MEDIUM,
                title=f"Unexpected column: {unexpected_col}",
                description=f"Column '{unexpected_col}' is not in the expected schema",
                table=dataset_name,
                column=unexpected_col,
                suggested_fix=f"Review if column '{unexpected_col}' should be removed or added to schema"
            ))
        
        return issues
    
    def _validate_completeness(self, dataset_name: str, profile: DatasetProfile) -> List[Issue]:
        """Validate data completeness."""
        issues = []
        
        for column in profile.columns:
            # Check for high null percentage
            if column.null_percentage > 10.0:  # Configurable threshold
                issues.append(Issue(
                    id=str(uuid4()),
                    type=IssueType.COMPLETENESS,
                    severity=IssueSeverity.MEDIUM,
                    title=f"High null percentage in column: {column.name}",
                    description=f"Column '{column.name}' has {column.null_percentage:.1f}% null values",
                    table=dataset_name,
                    column=column.name,
                    metadata={"null_percentage": column.null_percentage},
                    suggested_fix="Investigate and fix null values in this column"
                ))
            
            # Check for completely empty columns
            if column.null_percentage == 100.0:
                issues.append(Issue(
                    id=str(uuid4()),
                    type=IssueType.COMPLETENESS,
                    severity=IssueSeverity.CRITICAL,
                    title=f"Completely empty column: {column.name}",
                    description=f"Column '{column.name}' is completely empty (100% null values)",
                    table=dataset_name,
                    column=column.name,
                    suggested_fix="Remove empty column or populate with data"
                ))
        
        return issues
    
    def _validate_uniqueness(self, dataset_name: str, profile: DatasetProfile) -> List[Issue]:
        """Validate data uniqueness."""
        issues = []
        
        # Check for primary key columns
        primary_key_columns = self._get_primary_key_columns(dataset_name)
        
        for column in profile.columns:
            if column.name in primary_key_columns:
                # Primary key should be 100% unique
                if column.unique_percentage < 100.0:
                    issues.append(Issue(
                        id=str(uuid4()),
                        type=IssueType.UNIQUENESS,
                        severity=IssueSeverity.CRITICAL,
                        title=f"Primary key not unique: {column.name}",
                        description=f"Primary key column '{column.name}' has {100 - column.unique_percentage:.1f}% duplicate values",
                        table=dataset_name,
                        column=column.name,
                        metadata={"unique_percentage": column.unique_percentage},
                        suggested_fix="Fix duplicate values in primary key column"
                    ))
            
            # Check for expected unique columns
            expected_unique_columns = self._get_expected_unique_columns(dataset_name)
            if column.name in expected_unique_columns and column.unique_percentage < 95.0:
                issues.append(Issue(
                    id=str(uuid4()),
                    type=IssueType.UNIQUENESS,
                    severity=IssueSeverity.HIGH,
                    title=f"Expected unique column has duplicates: {column.name}",
                    description=f"Column '{column.name}' should be unique but has {100 - column.unique_percentage:.1f}% duplicate values",
                    table=dataset_name,
                    column=column.name,
                    metadata={"unique_percentage": column.unique_percentage},
                    suggested_fix="Investigate and fix duplicate values"
                ))
        
        return issues
    
    def _validate_data_types(self, dataset_name: str, profile: DatasetProfile) -> List[Issue]:
        """Validate data types."""
        issues = []
        
        expected_types = self._get_expected_data_types(dataset_name)
        
        for column in profile.columns:
            if column.name in expected_types:
                expected_type = expected_types[column.name]
                if column.data_type != expected_type:
                    issues.append(Issue(
                        id=str(uuid4()),
                        type=IssueType.VALIDITY,
                        severity=IssueSeverity.HIGH,
                        title=f"Data type mismatch: {column.name}",
                        description=f"Column '{column.name}' has type '{column.data_type}' but expected '{expected_type}'",
                        table=dataset_name,
                        column=column.name,
                        metadata={"actual_type": column.data_type, "expected_type": expected_type},
                        suggested_fix=f"Convert column to {expected_type} type"
                    ))
        
        return issues
    
    def _validate_ranges(self, dataset_name: str, profile: DatasetProfile) -> List[Issue]:
        """Validate value ranges."""
        issues = []
        
        range_rules = self._get_range_rules(dataset_name)
        
        for column in profile.columns:
            if column.name in range_rules:
                rule = range_rules[column.name]
                min_val = rule.get("min")
                max_val = rule.get("max")
                
                if min_val is not None and column.min_value is not None:
                    if column.min_value < min_val:
                        issues.append(Issue(
                            id=str(uuid4()),
                            type=IssueType.VALIDITY,
                            severity=IssueSeverity.MEDIUM,
                            title=f"Value below minimum: {column.name}",
                            description=f"Column '{column.name}' has minimum value {column.min_value} below expected {min_val}",
                            table=dataset_name,
                            column=column.name,
                            metadata={"actual_min": column.min_value, "expected_min": min_val},
                            suggested_fix="Investigate and fix values below minimum"
                        ))
                
                if max_val is not None and column.max_value is not None:
                    if column.max_value > max_val:
                        issues.append(Issue(
                            id=str(uuid4()),
                            type=IssueType.VALIDITY,
                            severity=IssueSeverity.MEDIUM,
                            title=f"Value above maximum: {column.name}",
                            description=f"Column '{column.name}' has maximum value {column.max_value} above expected {max_val}",
                            table=dataset_name,
                            column=column.name,
                            metadata={"actual_max": column.max_value, "expected_max": max_val},
                            suggested_fix="Investigate and fix values above maximum"
                        ))
        
        return issues
    
    def _validate_formats(self, dataset_name: str, profile: DatasetProfile) -> List[Issue]:
        """Validate data formats."""
        issues = []
        
        format_rules = self._get_format_rules(dataset_name)
        
        for column in profile.columns:
            if column.name in format_rules:
                rule = format_rules[column.name]
                pattern = rule.get("pattern")
                
                if pattern:
                    # This would check format compliance
                    # For now, create a mock issue if needed
                    pass
        
        return issues
    
    def _validate_consistency(self, dataset_name: str, profile: DatasetProfile) -> List[Issue]:
        """Validate data consistency."""
        issues = []
        
        # Check for consistency across related columns
        consistency_rules = self._get_consistency_rules(dataset_name)
        
        for rule in consistency_rules:
            # This would implement consistency checks
            # For now, return empty list
            pass
        
        return issues
    
    def _validate_business_rules(self, dataset_name: str, profile: DatasetProfile) -> List[Issue]:
        """Validate business-specific rules."""
        issues = []
        
        business_rules = self._get_business_rules(dataset_name)
        
        for rule in business_rules:
            # This would implement business rule validation
            # For now, return empty list
            pass
        
        return issues
    
    def _get_required_columns(self, dataset_name: str) -> List[str]:
        """Get list of required columns for a dataset."""
        # This would come from configuration or metadata
        # For now, return common required columns
        return ["id", "created_at"]
    
    def _get_primary_key_columns(self, dataset_name: str) -> List[str]:
        """Get primary key columns for a dataset."""
        # This would come from database metadata
        # For now, return common primary key
        return ["id"]
    
    def _get_expected_unique_columns(self, dataset_name: str) -> List[str]:
        """Get columns that should be unique."""
        # This would come from configuration
        # For now, return common unique columns
        return ["email", "username"]
    
    def _get_expected_data_types(self, dataset_name: str) -> Dict[str, str]:
        """Get expected data types for columns."""
        # This would come from configuration or schema
        # For now, return common types
        return {
            "id": "INTEGER",
            "name": "VARCHAR",
            "email": "VARCHAR",
            "age": "INTEGER",
            "salary": "DECIMAL",
            "created_at": "TIMESTAMP"
        }
    
    def _get_range_rules(self, dataset_name: str) -> Dict[str, Dict[str, Any]]:
        """Get range validation rules."""
        # This would come from configuration
        # For now, return common ranges
        return {
            "age": {"min": 0, "max": 150},
            "salary": {"min": 0, "max": 1000000},
            "email": {"pattern": r"^[^@]+@[^@]+\.[^@]+$"}
        }
    
    def _get_format_rules(self, dataset_name: str) -> Dict[str, Dict[str, Any]]:
        """Get format validation rules."""
        # This would come from configuration
        # For now, return common formats
        return {
            "email": {"pattern": r"^[^@]+@[^@]+\.[^@]+$"},
            "phone": {"pattern": r"^\+?[\d\s\-\(\)]+$"}
        }
    
    def _get_consistency_rules(self, dataset_name: str) -> List[Dict[str, Any]]:
        """Get consistency validation rules."""
        # This would come from configuration
        # For now, return empty list
        return []
    
    def _get_business_rules(self, dataset_name: str) -> List[Dict[str, Any]]:
        """Get business-specific validation rules."""
        # This would come from configuration
        # For now, return empty list
        return []
    
    def _get_current_schema(self, dataset_name: str) -> Dict[str, Any]:
        """Get current schema for a dataset."""
        # This would query the database for current schema
        # For now, return mock schema
        return {
            "columns": [
                {"name": "id", "type": "INTEGER", "nullable": False},
                {"name": "name", "type": "VARCHAR", "nullable": True},
                {"name": "email", "type": "VARCHAR", "nullable": True}
            ]
        }
    
    def _get_expected_schema(self, dataset_name: str) -> Optional[Dict[str, Any]]:
        """Get expected schema for a dataset."""
        # This would come from configuration or version control
        # For now, return None (no expected schema)
        return None
    
    def _compare_schemas(self, current: Dict[str, Any], expected: Dict[str, Any]) -> List[Issue]:
        """Compare current and expected schemas."""
        issues = []
        
        current_cols = {col["name"]: col for col in current["columns"]}
        expected_cols = {col["name"]: col for col in expected["columns"]}
        
        # Check for missing columns
        for col_name in expected_cols:
            if col_name not in current_cols:
                issues.append(Issue(
                    id=str(uuid4()),
                    type=IssueType.SCHEMA_DRIFT,
                    severity=IssueSeverity.HIGH,
                    title=f"Missing expected column: {col_name}",
                    description=f"Expected column '{col_name}' is missing from current schema",
                    column=col_name,
                    table="unknown",
                    suggested_fix=f"Add column '{col_name}' to the schema"
                ))
        
        # Check for type changes
        for col_name in current_cols:
            if col_name in expected_cols:
                current_type = current_cols[col_name]["type"]
                expected_type = expected_cols[col_name]["type"]
                
                if current_type != expected_type:
                    issues.append(Issue(
                        id=str(uuid4()),
                        type=IssueType.SCHEMA_DRIFT,
                        severity=IssueSeverity.MEDIUM,
                        title=f"Column type changed: {col_name}",
                        description=f"Column '{col_name}' type changed from '{expected_type}' to '{current_type}'",
                        column=col_name,
                        table="unknown",
                        metadata={"old_type": expected_type, "new_type": current_type},
                        suggested_fix="Review type change and update documentation"
                    ))
        
        return issues 