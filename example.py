#!/usr/bin/env python3
"""
DataSleuth Example Usage

This script demonstrates how to use DataSleuth for data quality analysis.
"""

import asyncio
import json
from datetime import datetime

from datasleuth import DataQualityEngine, MonitoringService
from datasleuth.connectors import SnowflakeConnector, BigQueryConnector


def example_snowflake_analysis():
    """Example of analyzing a Snowflake dataset."""
    print("🔍 DataSleuth - Snowflake Analysis Example")
    print("=" * 50)
    
    # Configure Snowflake connector
    snowflake_config = {
        "account": "your-account",
        "user": "your-username", 
        "password": "your-password",
        "warehouse": "your-warehouse",
        "database": "your-database",
        "schema": "your-schema"
    }
    
    try:
        # Create connector
        connector = SnowflakeConnector(**snowflake_config)
        
        # Create quality engine
        engine = DataQualityEngine(connector)
        
        # Analyze a dataset
        print("Analyzing dataset: sales_data")
        result = engine.analyze_dataset("sales_data")
        
        # Display results
        print(f"\n📊 Analysis Results:")
        print(f"Health Score: {result.health_score.overall_score}/100")
        print(f"Issues Found: {len(result.issues)}")
        print(f"Processing Time: {result.processing_time_seconds:.2f}s")
        
        # Show health breakdown
        print(f"\n🏥 Health Breakdown:")
        print(f"  Completeness: {result.health_score.completeness_score}/100")
        print(f"  Accuracy: {result.health_score.accuracy_score}/100")
        print(f"  Consistency: {result.health_score.consistency_score}/100")
        print(f"  Timeliness: {result.health_score.timeliness_score}/100")
        print(f"  Uniqueness: {result.health_score.uniqueness_score}/100")
        print(f"  Validity: {result.health_score.validity_score}/100")
        
        # Show critical issues
        critical_issues = [i for i in result.issues if i.severity.value == "critical"]
        if critical_issues:
            print(f"\n🚨 Critical Issues:")
            for issue in critical_issues:
                print(f"  - {issue.title}")
                print(f"    {issue.description}")
        
        # Show dataset profile
        print(f"\n📋 Dataset Profile:")
        print(f"  Rows: {result.profile.row_count:,}")
        print(f"  Columns: {result.profile.column_count}")
        print(f"  Size: {result.profile.size_bytes / (1024*1024):.2f} MB")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")


def example_bigquery_analysis():
    """Example of analyzing a BigQuery dataset."""
    print("\n🔍 DataSleuth - BigQuery Analysis Example")
    print("=" * 50)
    
    # Configure BigQuery connector
    bigquery_config = {
        "project_id": "your-project-id",
        "dataset_id": "your-dataset-id",
        "credentials_path": "path/to/service-account.json"
    }
    
    try:
        # Create connector
        connector = BigQueryConnector(**bigquery_config)
        
        # Create quality engine
        engine = DataQualityEngine(connector)
        
        # Run quick check
        print("Running quick check on: user_activity")
        quick_result = engine.run_quick_check("user_activity")
        
        print(f"\n⚡ Quick Check Results:")
        print(f"Health Score: {quick_result['health_score']}/100")
        print(f"Issue Count: {quick_result['issue_count']}")
        print(f"Row Count: {quick_result['row_count']:,}")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")


def example_monitoring():
    """Example of setting up automated monitoring."""
    print("\n🔍 DataSleuth - Monitoring Example")
    print("=" * 50)
    
    try:
        # Create monitoring service
        monitoring = MonitoringService()
        
        # Add datasets to monitoring
        config_id1 = monitoring.add_dataset(
            "sales_data",
            schedule="daily",
            alert_threshold=85.0,
            notification_channels=["email", "slack"]
        )
        
        config_id2 = monitoring.add_dataset(
            "user_activity", 
            schedule="hourly",
            alert_threshold=90.0,
            notification_channels=["webhook"]
        )
        
        print(f"✅ Added monitoring configurations:")
        print(f"  - sales_data (daily, threshold: 85)")
        print(f"  - user_activity (hourly, threshold: 90)")
        
        # Get monitoring status
        status = monitoring.get_status()
        print(f"\n📊 Monitoring Status:")
        print(f"  Running: {status['is_running']}")
        print(f"  Total Configs: {status['total_configs']}")
        print(f"  Enabled Configs: {status['enabled_configs']}")
        
        # Start monitoring
        print("\n🚀 Starting monitoring service...")
        monitoring.start()
        
        print("✅ Monitoring service started")
        print("   (Press Ctrl+C to stop)")
        
        # Keep running
        try:
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 Stopping monitoring service...")
            monitoring.stop()
            print("✅ Monitoring service stopped")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")


def example_api_usage():
    """Example of using the DataSleuth API."""
    print("\n🔍 DataSleuth - API Usage Example")
    print("=" * 50)
    
    import requests
    
    # API base URL
    base_url = "http://localhost:8000/api/v1"
    
    # Example connector config
    connector_config = {
        "account": "your-account",
        "user": "your-username",
        "password": "your-password", 
        "warehouse": "your-warehouse",
        "database": "your-database"
    }
    
    try:
        # Analyze dataset via API
        analysis_request = {
            "dataset_name": "sales_data",
            "connector_type": "snowflake",
            "connector_config": connector_config
        }
        
        print("📡 Making API request to analyze dataset...")
        response = requests.post(f"{base_url}/analyze", json=analysis_request)
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Analysis completed in {result['processing_time']:.2f}s")
            print(f"Health Score: {result['result']['health_score']['overall_score']}/100")
        else:
            print(f"❌ API request failed: {response.status_code}")
            print(response.text)
        
        # Get health score
        print("\n📡 Getting health score...")
        params = {
            "connector_type": "snowflake",
            "connector_config": json.dumps(connector_config)
        }
        
        response = requests.get(f"{base_url}/health-score/sales_data", params=params)
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Health Score: {result['health_score']['overall_score']}/100")
            print(f"Issues: {result['issues_count']}")
            print(f"Critical Issues: {result['critical_issues']}")
        else:
            print(f"❌ API request failed: {response.status_code}")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")


def main():
    """Run all examples."""
    print("🚀 DataSleuth - Enterprise Data Quality & Anomaly AI Agent")
    print("=" * 60)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Run examples
    example_snowflake_analysis()
    example_bigquery_analysis()
    example_monitoring()
    example_api_usage()
    
    print("\n✅ All examples completed!")
    print("\n📚 For more information, visit:")
    print("   - API Documentation: http://localhost:8000/docs")
    print("   - Project README: README.md")
    print("   - GitHub: https://github.com/datasleuth/datasleuth")


if __name__ == "__main__":
    main() 