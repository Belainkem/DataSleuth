"""
Base connector interface for data warehouses.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime

import pandas as pd
from pydantic import BaseModel


class BaseConnector(BaseModel, ABC):
    """Base interface for data warehouse connectors."""
    
    @abstractmethod
    def connect(self) -> bool:
        """Establish connection to the data warehouse."""
        pass
    
    @abstractmethod
    def disconnect(self) -> None:
        """Close connection to the data warehouse."""
        pass
    
    @abstractmethod
    def execute_query(self, query: str) -> pd.DataFrame:
        """Execute a SQL query and return results as DataFrame."""
        pass
    
    @abstractmethod
    def get_table_info(self, table_name: str) -> Dict[str, Any]:
        """Get metadata information about a table."""
        pass
    
    @abstractmethod
    def get_column_stats(self, table_name: str, column_name: str) -> Dict[str, Any]:
        """Get statistical information about a column."""
        pass
    
    @abstractmethod
    def get_table_schema(self, table_name: str) -> List[Dict[str, Any]]:
        """Get schema information for a table."""
        pass
    
    @abstractmethod
    def get_table_size(self, table_name: str) -> Tuple[int, int]:
        """Get table size (row count, size in bytes)."""
        pass
    
    @abstractmethod
    def get_table_sample(self, table_name: str, limit: int = 100) -> pd.DataFrame:
        """Get a sample of data from a table."""
        pass
    
    @abstractmethod
    def list_tables(self) -> List[str]:
        """List all tables in the database."""
        pass
    
    @abstractmethod
    def table_exists(self, table_name: str) -> bool:
        """Check if a table exists."""
        pass
    
    def get_connection_info(self) -> Dict[str, Any]:
        """Get connection information (without sensitive data)."""
        return {
            "type": self.__class__.__name__,
            "connected": hasattr(self, '_connection') and self._connection is not None
        }
    
    def test_connection(self) -> bool:
        """Test if the connection is working."""
        try:
            # Try to execute a simple query
            self.execute_query("SELECT 1")
            return True
        except Exception:
            return False
    
    def get_query_cost_estimate(self, query: str) -> Optional[float]:
        """Get estimated cost for executing a query."""
        # This would be implemented by specific connectors
        # For now, return None
        return None
    
    def optimize_query(self, query: str) -> str:
        """Optimize a query for the specific data warehouse."""
        # This would implement query optimization
        # For now, return the original query
        return query
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for the connection."""
        return {
            "connection_time": None,
            "query_count": 0,
            "total_query_time": 0.0,
            "average_query_time": 0.0
        }
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect() 