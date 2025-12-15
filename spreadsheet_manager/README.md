# Spreadsheet Manager

A professional-grade spreadsheet management application for handling Excel files, Google Sheets, and CSV files with advanced data manipulation capabilities.

## Features

### Core Functionality
- **Excel Support**: Read/write `.xlsx`, `.xls`, `.xlsm` files with full formatting preservation
- **Google Sheets**: Real-time editing with service account or OAuth authentication
- **CSV Processing**: Intelligent delimiter/encoding detection, streaming for large files (100MB+)

### Data Manipulation
- Find and replace with regex support
- Column operations (add, remove, reorder, split, merge, rename)
- Row filtering with complex conditions
- Multi-column sorting
- Duplicate detection and removal
- Data validation and cleaning
- Type conversion and inference

### Professional Features
- **Undo/Redo**: Full history with configurable depth
- **Data Preview**: View data before saving
- **Export Formats**: CSV, Excel, JSON, SQL, HTML, Markdown, Parquet
- **Batch Operations**: Execute scripts from JSON files
- **Progress Bars**: Visual feedback for long operations
- **Comprehensive Logging**: Detailed operation logs

## Installation

```bash
# Clone or download the project
cd spreadsheet_manager

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt
```

## Quick Start

### Loading Files

```bash
# Load Excel file
python main.py load data.xlsx

# Load CSV with auto-detection
python main.py load data.csv

# Load CSV with specific encoding and delimiter
python main.py load data.csv --encoding utf-8 --delimiter ";"

# Load specific sheets from Excel
python main.py load data.xlsx --sheet Sheet1 --sheet Sheet2
```

### Viewing Data

```bash
# Preview data (first 10 rows)
python main.py preview

# Preview more rows
python main.py preview --rows 50

# Show detailed info
python main.py info
```

### Data Manipulation

```bash
# Find and replace
python main.py replace "old_value" "new_value"
python main.py replace "pattern" "replacement" --regex
python main.py replace "text" "TEXT" --case-insensitive

# Filter data
python main.py filter age gt 25
python main.py filter name contains "John"
python main.py filter status eq "active"

# Available operators: eq, ne, gt, lt, ge, le, contains, startswith, endswith, regex, isnull, notnull

# Sort data
python main.py sort name
python main.py sort age --desc
python main.py sort department salary  # Multiple columns

# Remove duplicates
python main.py dedup
python main.py dedup --column email --column phone
python main.py dedup --keep last
```

### Column Operations

```bash
# Add column
python main.py add-col new_column --value "default"
python main.py add-col priority --position 0

# Remove columns
python main.py remove-cols temp_col unused_col

# Rename columns
python main.py rename-cols old_name=new_name age=years
```

### Validation

```bash
# Validate data
python main.py validate --not-null id name
python main.py validate --unique email
python main.py validate --numeric age salary
python main.py validate --email email_address
```

### Undo/Redo

```bash
# Undo last change
python main.py undo

# Redo undone change
python main.py redo

# View history
python main.py history
```

### Saving and Exporting

```bash
# Save to Excel
python main.py save output.xlsx

# Save to CSV
python main.py save output.csv

# Export to different formats
python main.py export output.json --format json
python main.py export output.sql --format sql
python main.py export output.html --format html
python main.py export output.md --format markdown

# Export all sheets as JSON
python main.py export output.json --format json --all-sheets
```

### Sheet Management

```bash
# List sheets
python main.py sheets

# Select active sheet
python main.py select Sheet2

# Add new sheet
python main.py add-sheet NewSheet

# Remove sheet
python main.py remove-sheet OldSheet
```

### Google Sheets

```bash
# Load from Google Sheets (service account)
python main.py load-gsheet SPREADSHEET_ID credentials.json

# Load with OAuth
python main.py load-gsheet SPREADSHEET_ID client_secrets.json --oauth
```

## Batch Operations

Create a JSON file with operations:

```json
{
  "operations": [
    {"command": "load", "args": {"file_path": "input.csv"}},
    {"command": "filter", "args": {"column": "status", "operator": "eq", "value": "active"}},
    {"command": "sort", "args": {"columns": ["date"], "ascending": false}},
    {"command": "dedup", "args": {"columns": ["email"]}},
    {"command": "save", "args": {"file_path": "output.xlsx"}}
  ],
  "continue_on_error": false
}
```

Run batch:

```bash
python main.py batch operations.json
```

## Python API Usage

```python
from src.cli.app import SpreadsheetManagerApp

# Initialize app
app = SpreadsheetManagerApp()

# Load data
app.load_file("data.xlsx")

# Manipulate data
app.filter_data("age", "gt", 25)
app.sort_data(["name"], ascending=True)
app.remove_duplicates(columns=["email"])

# Find and replace
app.find_replace("old", "new", regex=False)

# Validate
summary = app.validate(rules=[
    {"type": "not_null", "columns": ["id", "name"]},
    {"type": "unique", "columns": ["email"]},
    {"type": "range", "columns": ["age"], "min": 0, "max": 120}
])

# Undo/Redo
app.undo()
app.redo()

# Save
app.save_file("output.xlsx")

# Export to multiple formats
app.save_file("output.json", format="json")
app.save_file("output.sql", format="sql")
```

### Using Individual Components

```python
from src.handlers import ExcelHandler, CSVHandler, GoogleSheetsHandler
from src.operations import DataManipulator, DataValidator, DataTransformer
from src.utils import StateManager, DataExporter

# Excel handler
handler = ExcelHandler("data.xlsx")
data = handler.read()
df = data["Sheet1"].dataframe

# CSV handler with large file support
csv_handler = CSVHandler("large_file.csv")
for chunk in csv_handler.stream_read(chunk_size=10000):
    # Process chunk
    pass

# Data manipulation
manipulator = DataManipulator(df)
manipulator.find_and_replace("old", "new", regex=True)
manipulator.filter_rows([FilterCondition("age", "gt", 25)])
manipulator.remove_duplicates()

# Validation
validator = DataValidator(df)
validator.require_not_null(["id", "name"])
validator.require_unique(["email"])
validator.require_range(["age"], 0, 120)
validator.validate()
print(validator.get_summary())

# Transformations
transformer = DataTransformer(df)
result = transformer.aggregate(
    group_by=["department"],
    aggregations={"salary": "mean", "id": "count"}
)

# Export
exporter = DataExporter({"Sheet1": df})
exporter.to_excel("output.xlsx")
exporter.to_json("output.json", all_sheets=True)
exporter.to_sql("output.sql", dialect="postgresql")
```

## Configuration

Copy `config/config.yaml` to `config/config.local.yaml` and customize:

```yaml
general:
  log_level: DEBUG
  log_file: logs/app.log
  max_undo_history: 100

csv:
  default_encoding: utf-8
  large_file_threshold_mb: 50

google_sheets:
  credentials_path: /path/to/credentials.json
```

## Google Sheets Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a new project or select existing
3. Enable the Google Sheets API and Google Drive API
4. Create credentials:
   - **Service Account**: For server-to-server access
   - **OAuth Client ID**: For user-authenticated access
5. Download the credentials JSON file
6. Share your Google Sheet with the service account email

See `config/google_credentials_template.json` for the expected format.

## Running Tests

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run specific test file
pytest tests/test_data_manipulator.py

# Run with verbose output
pytest tests/ -v
```

## Project Structure

```
spreadsheet_manager/
├── main.py                 # Entry point
├── requirements.txt        # Dependencies
├── README.md              # This file
├── config/
│   ├── config.yaml        # Default configuration
│   └── google_credentials_template.json
├── src/
│   ├── __init__.py
│   ├── handlers/          # File format handlers
│   │   ├── __init__.py
│   │   ├── base_handler.py
│   │   ├── excel_handler.py
│   │   ├── csv_handler.py
│   │   └── google_sheets_handler.py
│   ├── operations/        # Data operations
│   │   ├── __init__.py
│   │   ├── data_manipulator.py
│   │   ├── validators.py
│   │   └── transformers.py
│   ├── utils/             # Utilities
│   │   ├── __init__.py
│   │   ├── state_manager.py
│   │   ├── exporter.py
│   │   └── logger.py
│   └── cli/               # CLI interface
│       ├── __init__.py
│       ├── app.py
│       └── commands.py
└── tests/                 # Unit tests
    ├── __init__.py
    ├── test_data_manipulator.py
    ├── test_handlers.py
    ├── test_validators.py
    ├── test_state_manager.py
    └── test_exporter.py
```

## License

MIT License
