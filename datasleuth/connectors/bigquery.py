"""
BigQuery connector for DataSleuth.
"""

import time
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime

import pandas as pd
from google.cloud import bigquery
from google.cloud.bigquery import SchemaField
from pydantic import Field

from .base import BaseConnector


class BigQueryConnector(BaseConnector):
    """Google BigQuery data warehouse connector."""
    
    # Connection parameters
    project_id: str = Field(..., description="Google Cloud project ID")
    dataset_id: str = Field(..., description="BigQuery dataset ID")
    credentials_path: Optional[str] = Field(None, description="Path to service account JSON file")
    location: str = Field(default="US", description="BigQuery dataset location")
    
    # Connection object
    _client: Optional[bigquery.Client] = None
    
    class Config:
        arbitrary_types_allowed = True
    
    def connect(self) -> bool:
        """Establish connection to BigQuery."""
        try:
            if self.credentials_path:
                self._client = bigquery.Client.from_service_account_json(
                    self.credentials_path,
                    project=self.project_id
                )
            else:
                # Use default credentials
                self._client = bigquery.Client(project=self.project_id)
            
            # Test connection
            self._client.get_dataset(f"{self.project_id}.{self.dataset_id}")
            
            return True
            
        except Exception as e:
            raise ConnectionError(f"Failed to connect to BigQuery: {str(e)}")
    
    def disconnect(self) -> None:
        """Close connection to BigQuery."""
        if self._client:
            self._client.close()
        self._client = None
    
    def execute_query(self, query: str) -> pd.DataFrame:
        """Execute a SQL query and return results as DataFrame."""
        if not self._client:
            raise ConnectionError("Not connected to BigQuery")
        
        try:
            start_time = time.time()
            
            # Execute query
            query_job = self._client.query(query)
            results = query_job.result()
            
            # Convert to DataFrame
            df = results.to_dataframe()
            
            query_time = time.time() - start_time
            self._update_performance_metrics(query_time)
            
            return df
            
        except Exception as e:
            raise Exception(f"Query execution failed: {str(e)}")
    
    def get_table_info(self, table_name: str) -> Dict[str, Any]:
        """Get metadata information about a table."""
        try:
            table_ref = self._client.dataset(self.dataset_id).table(table_name)
            table = self._client.get_table(table_ref)
            
            return {
                "table_name": table.table_id,
                "table_type": "BASE TABLE",
                "row_count": table.num_rows or 0,
                "size_bytes": table.num_bytes or 0,
                "last_altered": table.modified,
                "created": table.created,
                "description": table.description,
                "labels": table.labels
            }
            
        except Exception:
            return {}
    
    def get_column_stats(self, table_name: str, column_name: str) -> Dict[str, Any]:
        """Get statistical information about a column."""
        # Get basic stats using BigQuery SQL
        query = f"""
        SELECT 
            COUNT(*) as total_count,
            COUNT({column_name}) as non_null_count,
            COUNT(DISTINCT {column_name}) as unique_count,
            MIN({column_name}) as min_value,
            MAX({column_name}) as max_value,
            AVG({column_name}) as avg_value,
            STDDEV({column_name}) as std_dev
        FROM `{self.project_id}.{self.dataset_id}.{table_name}`
        """
        
        df = self.execute_query(query)
        
        if df.empty:
            return {}
        
        row = df.iloc[0]
        total_count = row["total_count"]
        non_null_count = row["non_null_count"]
        
        stats = {
            "total_count": total_count,
            "null_count": total_count - non_null_count,
            "null_percentage": ((total_count - non_null_count) / total_count * 100) if total_count > 0 else 0,
            "unique_count": row["unique_count"],
            "unique_percentage": (row["unique_count"] / total_count * 100) if total_count > 0 else 0,
            "min_value": row["min_value"],
            "max_value": row["max_value"],
            "mean_value": row["avg_value"],
            "std_dev": row["std_dev"]
        }
        
        # Get top values for categorical data
        if row["unique_count"] < 100:  # Only for columns with reasonable number of unique values
            top_values_query = f"""
            SELECT {column_name}, COUNT(*) as count
            FROM `{self.project_id}.{self.dataset_id}.{table_name}`
            WHERE {column_name} IS NOT NULL
            GROUP BY {column_name}
            ORDER BY count DESC
            LIMIT 10
            """
            
            top_df = self.execute_query(top_values_query)
            stats["top_values"] = [
                {"value": str(row["value"]), "count": row["count"]}
                for _, row in top_df.iterrows()
            ]
        
        return stats
    
    def get_table_schema(self, table_name: str) -> List[Dict[str, Any]]:
        """Get schema information for a table."""
        try:
            table_ref = self._client.dataset(self.dataset_id).table(table_name)
            table = self._client.get_table(table_ref)
            
            schema = []
            for field in table.schema:
                schema.append({
                    "name": field.name,
                    "type": field.field_type,
                    "nullable": field.mode != "REQUIRED",
                    "default": None,  # BigQuery doesn't have column defaults
                    "max_length": field.max_length,
                    "precision": field.precision,
                    "scale": field.scale,
                    "description": field.description
                })
            
            return schema
            
        except Exception:
            return []
    
    def get_table_size(self, table_name: str) -> Tuple[int, int]:
        """Get table size (row count, size in bytes)."""
        info = self.get_table_info(table_name)
        return (info.get("row_count", 0), info.get("size_bytes", 0))
    
    def get_table_sample(self, table_name: str, limit: int = 100) -> pd.DataFrame:
        """Get a sample of data from a table."""
        query = f"SELECT * FROM `{self.project_id}.{self.dataset_id}.{table_name}` LIMIT {limit}"
        return self.execute_query(query)
    
    def list_tables(self) -> List[str]:
        """List all tables in the dataset."""
        try:
            dataset_ref = self._client.dataset(self.dataset_id)
            tables = list(self._client.list_tables(dataset_ref))
            return [table.table_id for table in tables]
        except Exception:
            return []
    
    def table_exists(self, table_name: str) -> bool:
        """Check if a table exists."""
        try:
            table_ref = self._client.dataset(self.dataset_id).table(table_name)
            self._client.get_table(table_ref)
            return True
        except Exception:
            return False
    
    def get_query_cost_estimate(self, query: str) -> Optional[float]:
        """Get estimated cost for executing a query."""
        try:
            # Use dry run to estimate cost
            job_config = bigquery.QueryJobConfig(dry_run=True)
            query_job = self._client.query(query, job_config=job_config)
            
            # Calculate cost based on bytes processed
            bytes_processed = query_job.total_bytes_processed
            cost_per_tb = 5.0  # BigQuery pricing (simplified)
            cost = (bytes_processed / (1024**4)) * cost_per_tb
            
            return cost
            
        except Exception:
            return None
    
    def optimize_query(self, query: str) -> str:
        """Optimize a query for BigQuery."""
        # Basic BigQuery-specific optimizations
        optimized = query
        
        # Add clustering hints
        # Add partitioning hints
        # Add cost optimization hints
        
        return optimized
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for the connection."""
        return {
            "connection_time": getattr(self, '_connection_time', None),
            "query_count": getattr(self, '_query_count', 0),
            "total_query_time": getattr(self, '_total_query_time', 0.0),
            "average_query_time": (
                getattr(self, '_total_query_time', 0.0) / getattr(self, '_query_count', 1)
                if getattr(self, '_query_count', 0) > 0 else 0.0
            )
        }
    
    def _update_performance_metrics(self, query_time: float) -> None:
        """Update performance metrics."""
        if not hasattr(self, '_query_count'):
            self._query_count = 0
        if not hasattr(self, '_total_query_time'):
            self._total_query_time = 0.0
        
        self._query_count += 1
        self._total_query_time += query_time
    
    def get_dataset_info(self) -> Dict[str, Any]:
        """Get information about the dataset."""
        try:
            dataset_ref = self._client.dataset(self.dataset_id)
            dataset = self._client.get_dataset(dataset_ref)
            
            return {
                "dataset_id": dataset.dataset_id,
                "project_id": dataset.project,
                "location": dataset.location,
                "created": dataset.created,
                "modified": dataset.modified,
                "description": dataset.description,
                "labels": dataset.labels,
                "default_table_expiration_ms": dataset.default_table_expiration_ms,
                "default_partition_expiration_ms": dataset.default_partition_expiration_ms
            }
            
        except Exception:
            return {}
    
    def get_project_info(self) -> Dict[str, Any]:
        """Get information about the project."""
        try:
            project = self._client.project
            return {
                "project_id": project,
                "location": self.location
            }
        except Exception:
            return {}
    
    def get_job_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent job history."""
        try:
            jobs = list(self._client.list_jobs(max_results=limit))
            
            job_history = []
            for job in jobs:
                job_history.append({
                    "job_id": job.job_id,
                    "state": job.state,
                    "created": job.created,
                    "started": job.started,
                    "ended": job.ended,
                    "total_bytes_processed": job.total_bytes_processed,
                    "total_slot_ms": job.total_slot_ms,
                    "error_result": job.error_result
                })
            
            return job_history
            
        except Exception:
            return []
    
    def estimate_query_cost(self, query: str) -> Dict[str, Any]:
        """Estimate the cost of running a query."""
        try:
            # Use dry run to get bytes processed
            job_config = bigquery.QueryJobConfig(dry_run=True)
            query_job = self._client.query(query, job_config=job_config)
            
            bytes_processed = query_job.total_bytes_processed
            cost_per_tb = 5.0  # BigQuery pricing (simplified)
            cost = (bytes_processed / (1024**4)) * cost_per_tb
            
            return {
                "bytes_processed": bytes_processed,
                "estimated_cost": cost,
                "cost_per_tb": cost_per_tb,
                "query": query
            }
            
        except Exception as e:
            return {
                "error": str(e),
                "bytes_processed": 0,
                "estimated_cost": 0
            } 