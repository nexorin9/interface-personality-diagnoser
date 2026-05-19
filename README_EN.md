# Interface Personality Diagnoser

Automatically analyzes timestamps, language markers, and data structure consistency of interface messages between HIS/LIS/RIS/PACS systems, generates an "Interface Personality Diagnosis Report," identifies split-personality phenomena during nighttime peak hours, and outputs responsibility investigation sequences for the IT department's reference.

## Core Features

- **Multi-format Parsing**: Supports HL7 v2.x, JSON, and XML interface message formats
- **Language Switch Detection**: Identifies abnormal patterns such as mixed Chinese/English usage and encoding switches
- **Timestamp Analysis**: Detects clock drift, logical contradictions, and cross-system time alignment issues
- **Structural Consistency Detection**: Discovers abnormal switches in field existence, nested structures, and value formats
- **Time-period Personality Analysis**: Analyzes interface behavior characteristics across different time windows (daytime/nighttime/peak hours)
- **Cross-interface Comprehensive Diagnosis**: Integrates multi-dimensional detection results and outputs responsibility investigation sequences

## Tech Stack

- Python 3.10+
- FastAPI (Web Service)
- Click (CLI)
- Rich (Colorful Terminal Output)
- pytest (Testing)

## Directory Structure

```
interface-personality-diagnoser/
├── src/
│   ├── data_simulator/    # Data Simulation Module
│   ├── parser/            # Parsing Engine
│   ├── diagnostics/       # Diagnostic Rules Engine
│   ├── cli/               # CLI Interface
│   └── web/               # Web Visualization
├── tests/                 # Test Suite
├── data/                  # Sample Data
├── templates/             # Web Templates
├── requirements.txt       # Python Dependencies
└── README.md
```

## Quick Start

### Installation

```bash
pip install -r requirements.txt
```

### CLI Usage

```bash
# Diagnose a single interface file
python -m src.main diagnose single --file data/sample_logs/his_admission.hl7

# Batch diagnosis
python -m src.main diagnose batch --directory data/sample_logs/

# Generate HTML report
python -m src.main report html --output report.html
```

### Web Service

```bash
python web_run.py
```

Visit http://localhost:8000 to view the diagnosis dashboard.

## Sample Data

The `data/sample_logs/` directory contains:
- `his_admission.hl7` - HL7 format admission logs
- `lis_result.json` - JSON format laboratory results
- `ris_report.xml` - XML format imaging reports
- `mixed_batch/` - Mixed format logs

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
