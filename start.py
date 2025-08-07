#!/usr/bin/env python3
"""
DataSleuth Startup Script

This script starts the DataSleuth API server with proper configuration.
"""

import os
import sys
import uvicorn
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from datasleuth.api.main import app


def main():
    """Start the DataSleuth API server."""
    print("🚀 Starting DataSleuth - Enterprise Data Quality & Anomaly AI Agent")
    print("=" * 60)
    
    # Configuration
    host = os.getenv("DATASLEUTH_HOST", "0.0.0.0")
    port = int(os.getenv("DATASLEUTH_PORT", "8000"))
    reload = os.getenv("DATASLEUTH_RELOAD", "false").lower() == "true"
    log_level = os.getenv("DATASLEUTH_LOG_LEVEL", "info")
    
    print(f"📍 Server: {host}:{port}")
    print(f"🔄 Reload: {reload}")
    print(f"📝 Log Level: {log_level}")
    print()
    
    # Start server
    uvicorn.run(
        "datasleuth.api.main:app",
        host=host,
        port=port,
        reload=reload,
        log_level=log_level,
        access_log=True
    )


if __name__ == "__main__":
    main() 