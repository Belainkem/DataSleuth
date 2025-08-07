#!/usr/bin/env python3
"""
DataSleuth Installation Test

This script tests that DataSleuth is properly installed and can be imported.
"""

import sys
from pathlib import Path

def test_imports():
    """Test that all DataSleuth modules can be imported."""
    print("🧪 Testing DataSleuth imports...")
    
    try:
        # Test core imports
        from datasleuth import DataQualityEngine, MonitoringService
        print("✅ Core modules imported successfully")
        
        # Test connector imports
        from datasleuth.connectors import SnowflakeConnector, BigQueryConnector, RedshiftConnector
        print("✅ Connector modules imported successfully")
        
        # Test API imports
        from datasleuth.api import app
        print("✅ API modules imported successfully")
        
        # Test model imports
        from datasleuth.core.models import QualityResult, HealthScore, Issue
        print("✅ Model modules imported successfully")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False


def test_basic_functionality():
    """Test basic DataSleuth functionality."""
    print("\n🧪 Testing basic functionality...")
    
    try:
        from datasleuth.core.models import HealthScore, Issue, IssueType, IssueSeverity
        
        # Test model creation
        health_score = HealthScore(
            overall_score=85.0,
            completeness_score=90.0,
            accuracy_score=85.0,
            consistency_score=80.0,
            timeliness_score=95.0,
            uniqueness_score=88.0,
            validity_score=87.0,
            trend="stable"
        )
        print("✅ HealthScore model created successfully")
        
        # Test issue creation
        issue = Issue(
            id="test-issue-1",
            type=IssueType.COMPLETENESS,
            severity=IssueSeverity.MEDIUM,
            title="Test Issue",
            description="This is a test issue",
            table="test_table",
            column="test_column"
        )
        print("✅ Issue model created successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ Functionality test failed: {e}")
        return False


def test_api_app():
    """Test that the FastAPI app can be created."""
    print("\n🧪 Testing API app creation...")
    
    try:
        from datasleuth.api.main import app
        
        # Test that app has expected attributes
        assert hasattr(app, 'routes'), "App should have routes"
        print("✅ FastAPI app created successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ API app test failed: {e}")
        return False


def main():
    """Run all tests."""
    print("🚀 DataSleuth Installation Test")
    print("=" * 40)
    
    tests = [
        ("Import Test", test_imports),
        ("Basic Functionality Test", test_basic_functionality),
        ("API App Test", test_api_app)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n📋 Running {test_name}...")
        if test_func():
            passed += 1
            print(f"✅ {test_name} passed")
        else:
            print(f"❌ {test_name} failed")
    
    print(f"\n📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! DataSleuth is properly installed.")
        print("\n📚 Next steps:")
        print("   1. Configure your data warehouse connections")
        print("   2. Run the example script: python example.py")
        print("   3. Start the API server: python start.py")
        print("   4. Visit the API docs: http://localhost:8000/docs")
    else:
        print("❌ Some tests failed. Please check the installation.")
        sys.exit(1)


if __name__ == "__main__":
    main() 