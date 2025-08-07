"""
Snowflake connector for DataSleuth.
"""

import time
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime

import pandas as pd
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas
from pydantic import Field

from .base import BaseConnector


class SnowflakeConnector(BaseConnector):
    """Snowflake data warehouse connector."""
    
    # Connection parameters
    account: str = Field(..., description="Snowflake account identifier")
    user: str = Field(..., description="Snowflake username")
    password: str = Field(..., description="Snowflake password")
    warehouse: str = Field(..., description="Snowflake warehouse name")
    database: str = Field(..., description="Snowflake database name")
    schema: str = Field(default="PUBLIC", description="Snowflake schema name")
    role: Optional[str] = Field(None, description="Snowflake role")
    
    # Connection object
    _connection: Optional[snowflake.connector.SnowflakeConnection] = None
    _cursor: Optional[snowflake.connector.cursor.SnowflakeCursor] = None
    
    class Config:
        arbitrary_types_allowed = True
    
    def connect(self) -> bool:
        """Establish connection to Snowflake."""
        try:
            connection_params = {
                "account": self.account,
                "user": self.user,
                "password": self.password,
                "warehouse": self.warehouse,
                "database": self.database,
                "schema": self.schema
            }
            
            if self.role:
                connection_params["role"] = self.role
            
            self._connection = snowflake.connector.connect(**connection_params)
            self._cursor = self._connection.cursor()
            
            # Set session parameters for optimal performance
            self._cursor.execute("ALTER SESSION SET USE_CACHED_RESULT = TRUE")
            self._cursor.execute("ALTER SESSION SET STATEMENT_TIMEOUT_IN_SECONDS = 3600")
            
            return True
            
        except Exception as e:
            raise ConnectionError(f"Failed to connect to Snowflake: {str(e)}")
    
    def disconnect(self) -> None:
        """Close connection to Snowflake."""
        if self._cursor:
            self._cursor.close()
        if self._connection:
            self._connection.close()
        self._cursor = None
        self._connection = None
    
    def execute_query(self, query: str) -> pd.DataFrame:
        """Execute a SQL query and return results as DataFrame."""
        if not self._connection:
            raise ConnectionError("Not connected to Snowflake")
        
        try:
            start_time = time.time()
            self._cursor.execute(query)
            results = self._cursor.fetchall()
            
            # Get column names
            column_names = [desc[0] for desc in self._cursor.description]
            
            # Create DataFrame
            df = pd.DataFrame(results, columns=column_names)
            
            query_time = time.time() - start_time
            self._update_performance_metrics(query_time)
            
            return df
            
        except Exception as e:
            raise Exception(f"Query execution failed: {str(e)}")
    
    def get_table_info(self, table_name: str) -> Dict[str, Any]:
        """Get metadata information about a table."""
        query = f"""
        SELECT 
            TABLE_NAME,
            TABLE_TYPE,
            ROW_COUNT,
            BYTES,
            LAST_ALTERED,
            CREATED
        FROM INFORMATION_SCHEMA.TABLES 
        WHERE TABLE_NAME = '{table_name}'
        AND TABLE_SCHEMA = '{self.schema}'
        """
        
        df = self.execute_query(query)
        
        if df.empty:
            return {}
        
        row = df.iloc[0]
        return {
            "table_name": row["TABLE_NAME"],
            "table_type": row["TABLE_TYPE"],
            "row_count": row["ROW_COUNT"] or 0,
            "size_bytes": row["BYTES"] or 0,
            "last_altered": row["LAST_ALTERED"],
            "created": row["CREATED"]
        }
    
    def get_column_stats(self, table_name: str, column_name: str) -> Dict[str, Any]:
        """Get statistical information about a column."""
        # Get basic stats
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
            FROM {self.schema}.{table_name}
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
        query = f"""
        SELECT 
            COLUMN_NAME,
            DATA_TYPE,
            IS_NULLABLE,
            COLUMN_DEFAULT,
            CHARACTER_MAXIMUM_LENGTH,
            NUMERIC_PRECISION,
            NUMERIC_SCALE
        FROM INFORMATION_SCHEMA.COLUMNS 
        WHERE TABLE_NAME = '{table_name}'
        AND TABLE_SCHEMA = '{self.schema}'
        ORDER BY ORDINAL_POSITION
        """
        
        df = self.execute_query(query)
        
        schema = []
        for _, row in df.iterrows():
            schema.append({
                "name": row["COLUMN_NAME"],
                "type": row["DATA_TYPE"],
                "nullable": row["IS_NULLABLE"] == "YES",
                "default": row["COLUMN_DEFAULT"],
                "max_length": row["CHARACTER_MAXIMUM_LENGTH"],
                "precision": row["NUMERIC_PRECISION"],
                "scale": row["NUMERIC_SCALE"]
            })
        
        return schema
    
    def get_table_size(self, table_name: str) -> Tuple[int, int]:
        """Get table size (row count, size in bytes)."""
        info = self.get_table_info(table_name)
        return (info.get("row_count", 0), info.get("size_bytes", 0))
    
    def get_table_sample(self, table_name: str, limit: int = 100) -> pd.DataFrame:
        """Get a sample of data from a table."""
        query = f"SELECT * FROM {self.schema}.{table_name} LIMIT {limit}"
        return self.execute_query(query)
    
    def list_tables(self) -> List[str]:
        """List all tables in the database."""
        query = f"""
        SELECT TABLE_NAME 
        FROM INFORMATION_SCHEMA.TABLES 
        WHERE TABLE_SCHEMA = '{self.schema}'
        AND TABLE_TYPE = 'BASE TABLE'
        ORDER BY TABLE_NAME
        """
        
        df = self.execute_query(query)
        return df["TABLE_NAME"].tolist()
    
    def table_exists(self, table_name: str) -> bool:
        """Check if a table exists."""
        query = f"""
        SELECT COUNT(*) as count
        FROM INFORMATION_SCHEMA.TABLES 
        WHERE TABLE_NAME = '{table_name}'
        AND TABLE_SCHEMA = '{self.schema}'
        """
        
        df = self.execute_query(query)
        return df.iloc[0]["count"] > 0
    
    def get_query_cost_estimate(self, query: str) -> Optional[float]:
        """Get estimated cost for executing a query."""
        try:
            # Use EXPLAIN to get query plan
            explain_query = f"EXPLAIN {query}"
            df = self.execute_query(explain_query)
            
            # Parse the explain plan to estimate cost
            # This is a simplified implementation
            return 0.0  # Placeholder
            
        except Exception:
            return None
    
    def optimize_query(self, query: str) -> str:
        """Optimize a query for Snowflake."""
        # Basic Snowflake-specific optimizations
        optimized = query
        
        # Add clustering hints for large tables
        # Add warehouse size recommendations
        # Add result caching hints
        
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
    
    def get_warehouse_info(self) -> Dict[str, Any]:
        """Get information about the current warehouse."""
        query = f"SHOW WAREHOUSES LIKE '{self.warehouse}'"
        df = self.execute_query(query)
        
        if df.empty:
            return {}
        
        row = df.iloc[0]
        return {
            "name": row["name"],
            "state": row["state"],
            "type": row["type"],
            "size": row["size"],
            "running": row["running"],
            "queued": row["queued"],
            "is_default": row["is_default"],
            "is_current": row["is_current"],
            "auto_suspend": row["auto_suspend"],
            "auto_resume": row["auto_resume"]
        }
    
    def get_account_usage(self) -> Dict[str, Any]:
        """Get account usage information."""
        query = """
        SELECT 
            START_TIME,
            END_TIME,
            CREDITS_USED,
            BYTES_SCANNED,
            PERCENTAGE_SCANNED_FROM_CACHE,
            QUERY_COUNT
        FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY
        WHERE START_TIME >= DATEADD(day, -7, CURRENT_DATE())
        ORDER BY START_TIME DESC
        LIMIT 10
        """
        
        try:
            df = self.execute_query(query)
            return {
                "recent_usage": df.to_dict('records'),
                "total_credits": df["CREDITS_USED"].sum() if not df.empty else 0,
                "total_bytes_scanned": df["BYTES_SCANNED"].sum() if not df.empty else 0
            }
        except Exception:
            return {"recent_usage": [], "total_credits": 0, "total_bytes_scanned": 0} 