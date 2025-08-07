# DataSleuth - Enterprise Data Quality & Anomaly AI Agent

🔍 **AI watchdog that constantly evaluates data health**

DataSleuth is an enterprise-grade data quality and anomaly detection system that plugs into your data warehouses and provides real-time monitoring, health scoring, and predictive failure detection.

## 🚀 Features

### Core Data Quality Engine
- **Statistical Profiling**: Comprehensive data distribution analysis
- **Schema Drift Detection**: Automatic schema change monitoring
- **Null/Duplication Analysis**: Data completeness and uniqueness checks
- **Distributional Drift Detection**: Statistical change detection over time
- **Data Lineage Tracking**: End-to-end data flow monitoring

### Health Scoring System
- **Automated Health Scores**: Per-dataset quality assessment (0-100)
- **Multi-dimensional Metrics**: Completeness, accuracy, consistency, timeliness
- **Trend Analysis**: Historical health score tracking
- **Alert Thresholds**: Configurable warning and critical levels

### Predictive Analytics
- **ML-powered Failure Prediction**: Pattern learning for pipeline issues
- **Anomaly Detection**: Statistical and ML-based outlier identification
- **Trend Forecasting**: Predictive modeling for data quality trends
- **Root Cause Analysis**: Automated issue diagnosis

### Data Warehouse Support
- **Snowflake**: Native connector with warehouse-specific optimizations
- **BigQuery**: Google Cloud integration with cost optimization
- **Redshift**: AWS Redshift support with performance tuning
- **PostgreSQL**: Generic SQL database support
- **Extensible**: Plugin architecture for custom connectors

## 🏗️ Architecture

```
DataSleuth/
├── core/                    # Core data quality engine
│   ├── profilers/          # Statistical profiling modules
│   ├── validators/         # Schema and data validation
│   ├── detectors/          # Anomaly detection algorithms
│   └── scorers/           # Health scoring system
├── connectors/             # Data warehouse connectors
│   ├── snowflake/         # Snowflake integration
│   ├── bigquery/          # BigQuery integration
│   ├── redshift/          # Redshift integration
│   └── base.py           # Base connector interface
├── ml/                    # Machine learning components
│   ├── models/           # ML models for prediction
│   ├── features/         # Feature engineering
│   └── training/         # Model training pipeline
├── api/                   # REST API layer
│   ├── routes/           # API endpoints
│   ├── middleware/       # Authentication, logging
│   └── schemas/          # Request/response schemas
├── dashboard/             # Web dashboard
│   ├── frontend/         # React/Next.js UI
│   ├── components/       # Reusable UI components
│   └── pages/           # Dashboard pages
├── config/               # Configuration management
├── tests/                # Test suite
└── docs/                 # Documentation
```

## 🛠️ Quick Start

### Prerequisites
- Python 3.9+
- Node.js 16+ (for dashboard)
- Docker (optional)

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd DataSleuth
```

2. **Set up Python environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

3. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your database credentials
```

4. **Initialize database**
```bash
python -m datasleuth.core.setup
```

5. **Start the services**
```bash
# Start API server
python -m datasleuth.api.main

# Start dashboard (in another terminal)
cd dashboard/frontend
npm install
npm run dev
```

## 📊 Usage Examples

### Basic Data Quality Check
```python
from datasleuth.core import DataQualityEngine
from datasleuth.connectors.snowflake import SnowflakeConnector

# Initialize connector
connector = SnowflakeConnector(
    account="your-account",
    warehouse="your-warehouse",
    database="your-database"
)

# Create quality engine
engine = DataQualityEngine(connector)

# Run comprehensive quality check
results = engine.analyze_dataset("your_table")
print(f"Health Score: {results.health_score}")
print(f"Issues Found: {len(results.issues)}")
```

### Automated Monitoring
```python
from datasleuth.core import MonitoringService

# Set up automated monitoring
monitor = MonitoringService()
monitor.add_dataset("sales_data", schedule="daily")
monitor.add_dataset("user_activity", schedule="hourly")

# Start monitoring
monitor.start()
```

## 🔧 Configuration

### Data Warehouse Connection
```yaml
# config/warehouses.yaml
snowflake:
  account: "your-account"
  warehouse: "your-warehouse"
  database: "your-database"
  schema: "your-schema"
  role: "your-role"

bigquery:
  project_id: "your-project"
  dataset_id: "your-dataset"
  credentials_path: "path/to/service-account.json"
```

### Quality Rules
```yaml
# config/rules.yaml
datasets:
  sales_data:
    completeness:
      - column: "customer_id"
        null_threshold: 0.01
    accuracy:
      - column: "amount"
        min_value: 0
        max_value: 1000000
    consistency:
      - column: "status"
        allowed_values: ["pending", "completed", "cancelled"]
```

## 📈 Dashboard Features

- **Real-time Monitoring**: Live health score updates
- **Historical Trends**: Time-series analysis of data quality
- **Alert Management**: Configure and manage alerts
- **Issue Investigation**: Drill-down into specific problems
- **Predictive Analytics**: ML-powered failure prediction
- **Custom Reports**: Generate custom quality reports

## 🔒 Security

- **Role-based Access Control**: Granular permissions
- **Audit Logging**: Complete activity tracking
- **Data Encryption**: At-rest and in-transit encryption
- **API Authentication**: JWT-based authentication
- **Network Security**: VPN and firewall support

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details

## 🆘 Support

- **Documentation**: [docs.datasleuth.ai](https://docs.datasleuth.ai)
- **Issues**: [GitHub Issues](https://github.com/datasleuth/issues)
- **Discord**: [Community Server](https://discord.gg/datasleuth)
- **Email**: support@datasleuth.ai

---

**DataSleuth** - Because bad data = bad decisions. Let's fix that. 🚀 