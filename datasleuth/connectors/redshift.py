"""
Redshift connector for DataSleuth.
"""

import time
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime

import pandas as pd
import psycopg2
from psycopg2.extras import RealDictCursor
from pydantic import Field

from .base import BaseConnector


class RedshiftConnector(BaseConnector):
    """AWS Redshift data warehouse connector."""
    
    # Connection parameters
    host: str = Field(..., description="Redshift cluster endpoint")
    port: int = Field(default=5439, description="Redshift port")
    database: str = Field(..., description="Database name")
    user: str = Field(..., description="Username")
    password: str = Field(..., description="Password")
    schema: str = Field(default="public", description="Schema name")
    
    # Connection object
    _connection: Optional[psycopg2.extensions.connection] = None
    _cursor: Optional[psycopg2.extensions.cursor] = None
    
    class Config:
        arbitrary_types_allowed = True
    
    def connect(self) -> bool:
        """Establish connection to Redshift."""
        try:
            self._connection = psycopg2.connect(
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.user,
                password=self.password
            )
            self._cursor = self._connection.cursor(cursor_factory=RealDictCursor)
            return True
        except Exception as e:
            raise ConnectionError(f"Failed to connect to Redshift: {str(e)}")
    
    def disconnect(self) -> None:
        """Close connection to Redshift."""
        if self._cursor:
            self._cursor.close()
        if self._connection:
            self._connection.close()
        self._cursor = None
        self._connection = None
    
    def execute_query(self, query: str) -> pd.DataFrame:
        """Execute a SQL query and return results as DataFrame."""
        if not self._connection:
            raise ConnectionError("Not connected to Redshift")
        
        try:
            start_time = time.time()
            self._cursor.execute(query)
            results = self._cursor.fetchall()
            
            if results:
                df = pd.DataFrame(results)
            else:
                df = pd.DataFrame()
            
            query_time = time.time() - start_time
            self._update_performance_metrics(query_time)
            
            return df
        except Exception as e:
            raise Exception(f"Query execution failed: {str(e)}")
    
    def get_table_info(self, table_name: str) -> Dict[str, Any]:
        """Get metadata information about a table."""
        query = f"""
        SELECT 
            schemaname,
            tablename,
            tableowner,
            tablespace,
            hasindexes,
            hasrules,
            hastriggers
        FROM pg_tables 
        WHERE tablename = '{table_name}'
        AND schemaname = '{self.schema}'
        """
        
        df = self.execute_query(query)
        return df.to_dict('records')[0] if not df.empty else {}
    
    def get_column_stats(self, table_name: str, column_name: str) -> Dict[str, Any]:
        """Get statistical information about a column."""
        query = f"""
        SELECT 
            COUNT(*) as total_count,
            COUNT({column_name}) as non_null_count,
            COUNT(DISTINCT {column_name}) as unique_count,
            MIN({column_name}) as min_value,
            MAX({column_name}) as max_value,
            AVG({column_name}) as avg_value,
            STDDEV({column_name}) as std_dev
        FROM {self.schema}.{table_name}
        """
        
        df = self.execute_query(query)
        
        if df.empty:
            return {}
        
        row = df.iloc[0]
        total_count = row["total_count"]
        non_null_count = row["non_null_count"]
        
        return {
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
    
    def get_table_schema(self, table_name: str) -> List[Dict[str, Any]]:
        """Get schema information for a table."""
        query = f"""
        SELECT 
            column_name,
            data_type,
            is_nullable,
            column_default,
            character_maximum_length,
            numeric_precision,
            numeric_scale
        FROM information_schema.columns 
        WHERE table_name = '{table_name}'
        AND table_schema = '{self.schema}'
        ORDER BY ordinal_position
        """
        
        df = self.execute_query(query)
        return df.to_dict('records')
    
    def get_table_size(self, table_name: str) -> Tuple[int, int]:
        """Get table size (row count, size in bytes)."""
        query = f"""
        SELECT 
            COUNT(*) as row_count,
            SUM(CAST(reltuples AS BIGINT)) as estimated_rows
        FROM {self.schema}.{table_name}
        CROSS JOIN pg_class pc
        WHERE pc.relname = '{table_name}'
        """
        
        df = self.execute_query(query)
        if not df.empty:
            return (df.iloc[0]["row_count"], 0)  # Size in bytes not easily available
        return (0, 0)
    
    def get_table_sample(self, table_name: str, limit: int = 100) -> pd.DataFrame:
        """Get a sample of data from a table."""
        query = f"SELECT * FROM {self.schema}.{table_name} LIMIT {limit}"
        return self.execute_query(query)
    
    def list_tables(self) -> List[str]:
        """List all tables in the database."""
        query = f"""
        SELECT tablename 
        FROM pg_tables 
        WHERE schemaname = '{self.schema}'
        ORDER BY tablename
        """
        
        df = self.execute_query(query)
        return df["tablename"].tolist()
    
    def table_exists(self, table_name: str) -> bool:
        """Check if a table exists."""
        query = f"""
        SELECT COUNT(*) as count
        FROM pg_tables 
        WHERE tablename = '{table_name}'
        AND schemaname = '{self.schema}'
        """
        
        df = self.execute_query(query)
        return df.iloc[0]["count"] > 0
    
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