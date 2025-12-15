"""Tests for file handlers."""

import pytest
import pandas as pd
import tempfile
import os
from pathlib import Path

from src.handlers.csv_handler import CSVHandler
from src.handlers.excel_handler import ExcelHandler
from src.handlers.base_handler import SheetMetadata, SpreadsheetData


@pytest.fixture
def sample_df():
    """Create sample DataFrame for testing."""
    return pd.DataFrame({
        "id": [1, 2, 3, 4, 5],
        "name": ["Alice", "Bob", "Charlie", "David", "Eve"],
        "value": [10.5, 20.3, 30.1, 40.7, 50.2],
    })


@pytest.fixture
def temp_dir():
    """Create temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


class TestCSVHandler:
    """Tests for CSV handler."""

    def test_write_and_read_csv(self, sample_df, temp_dir):
        """Test writing and reading CSV."""
        csv_path = temp_dir / "test.csv"

        # Create spreadsheet data
        metadata = SheetMetadata(name="test", row_count=5, column_count=3)
        data = {"test": SpreadsheetData(dataframe=sample_df, metadata=metadata)}

        # Write
        handler = CSVHandler()
        result = handler.write(data, csv_path)
        assert result is True
        assert csv_path.exists()

        # Read
        read_handler = CSVHandler(csv_path)
        read_data = read_handler.read()
        assert len(read_data) == 1
        df = list(read_data.values())[0].dataframe
        assert len(df) == 5
        assert list(df.columns) == ["id", "name", "value"]

    def test_delimiter_detection(self, temp_dir):
        """Test delimiter detection."""
        # Create file with semicolon delimiter
        csv_path = temp_dir / "semicolon.csv"
        with open(csv_path, "w") as f:
            f.write("a;b;c\n1;2;3\n4;5;6\n")

        handler = CSVHandler(csv_path)
        detected = handler.detect_delimiter()
        assert detected == ";"

    def test_encoding_detection(self, temp_dir):
        """Test encoding detection."""
        csv_path = temp_dir / "utf8.csv"
        with open(csv_path, "w", encoding="utf-8") as f:
            f.write("name,city\nAlice,München\n")

        handler = CSVHandler(csv_path)
        encoding = handler.detect_encoding()
        assert encoding.lower() in ["utf-8", "utf-8-sig", "ascii"]

    def test_csv_validation(self, sample_df, temp_dir):
        """Test CSV structure validation."""
        csv_path = temp_dir / "test.csv"
        sample_df.to_csv(csv_path, index=False)

        handler = CSVHandler(csv_path)
        validation = handler.validate_csv_structure()

        assert validation["valid"] is True
        assert validation["encoding"] is not None
        assert validation["delimiter"] == ","
        assert validation["field_counts"]["consistent"] is True

    def test_dtype_inference(self, temp_dir):
        """Test data type inference."""
        csv_path = temp_dir / "types.csv"
        with open(csv_path, "w") as f:
            f.write("int_col,float_col,bool_col,date_col\n")
            f.write("1,1.5,true,2023-01-01\n")
            f.write("2,2.5,false,2023-01-02\n")

        handler = CSVHandler(csv_path)
        data = handler.read(dtype_inference=True)
        df = list(data.values())[0].dataframe

        # Check that numeric columns were inferred
        assert pd.api.types.is_numeric_dtype(df["int_col"])
        assert pd.api.types.is_numeric_dtype(df["float_col"])


class TestExcelHandler:
    """Tests for Excel handler."""

    def test_write_and_read_excel(self, sample_df, temp_dir):
        """Test writing and reading Excel file."""
        excel_path = temp_dir / "test.xlsx"

        # Create spreadsheet data
        metadata = SheetMetadata(name="Sheet1", row_count=5, column_count=3)
        data = {"Sheet1": SpreadsheetData(dataframe=sample_df, metadata=metadata)}

        # Write
        handler = ExcelHandler()
        result = handler.write(data, excel_path)
        assert result is True
        assert excel_path.exists()

        # Read
        read_handler = ExcelHandler(excel_path)
        read_data = read_handler.read()
        assert "Sheet1" in read_data
        df = read_data["Sheet1"].dataframe
        assert len(df) == 5

    def test_multiple_sheets(self, sample_df, temp_dir):
        """Test multiple sheets in Excel."""
        excel_path = temp_dir / "multi_sheet.xlsx"

        metadata1 = SheetMetadata(name="Data1", row_count=5, column_count=3)
        metadata2 = SheetMetadata(name="Data2", row_count=5, column_count=3)

        data = {
            "Data1": SpreadsheetData(dataframe=sample_df, metadata=metadata1),
            "Data2": SpreadsheetData(dataframe=sample_df * 2, metadata=metadata2),
        }

        handler = ExcelHandler()
        handler.write(data, excel_path)

        read_handler = ExcelHandler(excel_path)
        sheets = read_handler.get_sheet_names()
        assert "Data1" in sheets
        assert "Data2" in sheets

        read_data = read_handler.read()
        assert len(read_data) == 2

    def test_read_specific_sheets(self, sample_df, temp_dir):
        """Test reading specific sheets."""
        excel_path = temp_dir / "multi.xlsx"

        metadata1 = SheetMetadata(name="Keep", row_count=5, column_count=3)
        metadata2 = SheetMetadata(name="Skip", row_count=5, column_count=3)

        data = {
            "Keep": SpreadsheetData(dataframe=sample_df, metadata=metadata1),
            "Skip": SpreadsheetData(dataframe=sample_df, metadata=metadata2),
        }

        handler = ExcelHandler()
        handler.write(data, excel_path)

        read_handler = ExcelHandler(excel_path)
        read_data = read_handler.read(sheet_names=["Keep"])
        assert "Keep" in read_data
        assert "Skip" not in read_data

    def test_preview(self, sample_df, temp_dir):
        """Test preview functionality."""
        excel_path = temp_dir / "preview.xlsx"

        metadata = SheetMetadata(name="Sheet1", row_count=5, column_count=3)
        data = {"Sheet1": SpreadsheetData(dataframe=sample_df, metadata=metadata)}

        handler = ExcelHandler()
        handler.write(data, excel_path)

        read_handler = ExcelHandler(excel_path)
        preview = read_handler.preview(rows=3)
        assert len(preview) == 3

    def test_get_supported_extensions(self):
        """Test supported extensions."""
        handler = ExcelHandler()
        extensions = handler.get_supported_extensions()
        assert ".xlsx" in extensions
        assert ".xls" in extensions


class TestSpreadsheetData:
    """Tests for SpreadsheetData class."""

    def test_spreadsheet_data_creation(self, sample_df):
        """Test SpreadsheetData creation."""
        metadata = SheetMetadata(
            name="test",
            row_count=0,  # Will be auto-calculated
            column_count=0,
        )
        data = SpreadsheetData(
            dataframe=sample_df,
            metadata=metadata,
            source_path="/test/path.xlsx",
            sheet_name="Sheet1"
        )

        assert data.metadata.row_count == 5
        assert data.metadata.column_count == 3
        assert data.source_path == "/test/path.xlsx"


class TestSheetMetadata:
    """Tests for SheetMetadata class."""

    def test_metadata_defaults(self):
        """Test metadata default values."""
        metadata = SheetMetadata(name="test", row_count=10, column_count=5)
        assert metadata.has_headers is True
        assert metadata.merged_cells == []
        assert metadata.formatting == {}
