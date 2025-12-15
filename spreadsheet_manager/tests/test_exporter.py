"""Tests for DataExporter class."""

import pytest
import pandas as pd
import json
import tempfile
from pathlib import Path

from src.utils.exporter import DataExporter


@pytest.fixture
def sample_data():
    """Create sample data for testing."""
    return {
        "Sheet1": pd.DataFrame({
            "id": [1, 2, 3],
            "name": ["Alice", "Bob", "Charlie"],
            "value": [10.5, 20.3, 30.1],
        }),
        "Sheet2": pd.DataFrame({
            "x": ["a", "b", "c"],
            "y": [100, 200, 300],
        }),
    }


@pytest.fixture
def exporter(sample_data):
    """Create DataExporter instance."""
    return DataExporter(sample_data)


@pytest.fixture
def temp_dir():
    """Create temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


class TestCSVExport:
    """Tests for CSV export."""

    def test_export_csv(self, exporter, temp_dir):
        """Test basic CSV export."""
        output_path = temp_dir / "output.csv"
        result = exporter.to_csv(output_path)

        assert result == str(output_path)
        assert output_path.exists()

        # Verify content
        df = pd.read_csv(output_path)
        assert len(df) == 3
        assert "name" in df.columns

    def test_export_csv_specific_sheet(self, exporter, temp_dir):
        """Test CSV export of specific sheet."""
        output_path = temp_dir / "sheet2.csv"
        result = exporter.to_csv(output_path, sheet_name="Sheet2")

        df = pd.read_csv(output_path)
        assert "x" in df.columns
        assert "y" in df.columns

    def test_export_csv_custom_delimiter(self, exporter, temp_dir):
        """Test CSV export with custom delimiter."""
        output_path = temp_dir / "output.csv"
        exporter.to_csv(output_path, delimiter=";")

        with open(output_path, "r") as f:
            content = f.read()
        assert ";" in content

    def test_export_csv_multiple(self, exporter, temp_dir):
        """Test exporting multiple CSVs."""
        results = exporter.to_csv_multiple(temp_dir)

        assert len(results) == 2
        assert (temp_dir / "Sheet1.csv").exists()
        assert (temp_dir / "Sheet2.csv").exists()


class TestExcelExport:
    """Tests for Excel export."""

    def test_export_excel(self, exporter, temp_dir):
        """Test Excel export."""
        output_path = temp_dir / "output.xlsx"
        result = exporter.to_excel(output_path)

        assert result == str(output_path)
        assert output_path.exists()

        # Verify content
        excel = pd.ExcelFile(output_path)
        assert "Sheet1" in excel.sheet_names
        assert "Sheet2" in excel.sheet_names

    def test_export_excel_preserves_data(self, exporter, temp_dir):
        """Test that Excel export preserves data."""
        output_path = temp_dir / "output.xlsx"
        exporter.to_excel(output_path)

        df = pd.read_excel(output_path, sheet_name="Sheet1")
        assert list(df.columns) == ["id", "name", "value"]
        assert len(df) == 3


class TestJSONExport:
    """Tests for JSON export."""

    def test_export_json_records(self, exporter, temp_dir):
        """Test JSON export with records orientation."""
        output_path = temp_dir / "output.json"
        exporter.to_json(output_path, orient="records")

        with open(output_path, "r") as f:
            data = json.load(f)

        assert isinstance(data, list)
        assert len(data) == 3
        assert data[0]["name"] == "Alice"

    def test_export_json_all_sheets(self, exporter, temp_dir):
        """Test JSON export of all sheets."""
        output_path = temp_dir / "output.json"
        exporter.to_json(output_path, all_sheets=True)

        with open(output_path, "r") as f:
            data = json.load(f)

        assert "Sheet1" in data
        assert "Sheet2" in data
        assert len(data["Sheet1"]) == 3

    def test_export_json_specific_sheet(self, exporter, temp_dir):
        """Test JSON export of specific sheet."""
        output_path = temp_dir / "output.json"
        exporter.to_json(output_path, sheet_name="Sheet2")

        with open(output_path, "r") as f:
            data = json.load(f)

        assert isinstance(data, list)
        assert data[0]["x"] == "a"


class TestSQLExport:
    """Tests for SQL export."""

    def test_export_sql(self, exporter, temp_dir):
        """Test SQL export."""
        output_path = temp_dir / "output.sql"
        exporter.to_sql(output_path)

        assert output_path.exists()

        with open(output_path, "r") as f:
            content = f.read()

        assert "CREATE TABLE" in content
        assert "INSERT INTO" in content

    def test_export_sql_with_prefix(self, exporter, temp_dir):
        """Test SQL export with table prefix."""
        output_path = temp_dir / "output.sql"
        exporter.to_sql(output_path, table_prefix="app_")

        with open(output_path, "r") as f:
            content = f.read()

        assert "app_sheet1" in content

    def test_export_sql_dialects(self, exporter, temp_dir):
        """Test SQL export with different dialects."""
        for dialect in ["sqlite", "mysql", "postgresql"]:
            output_path = temp_dir / f"output_{dialect}.sql"
            exporter.to_sql(output_path, dialect=dialect)
            assert output_path.exists()


class TestHTMLExport:
    """Tests for HTML export."""

    def test_export_html(self, exporter, temp_dir):
        """Test HTML export."""
        output_path = temp_dir / "output.html"
        exporter.to_html(output_path)

        assert output_path.exists()

        with open(output_path, "r") as f:
            content = f.read()

        assert "<table" in content
        assert "Alice" in content

    def test_export_html_with_styles(self, exporter, temp_dir):
        """Test HTML export with styles."""
        output_path = temp_dir / "output.html"
        exporter.to_html(output_path, include_styles=True)

        with open(output_path, "r") as f:
            content = f.read()

        assert "<style>" in content


class TestMarkdownExport:
    """Tests for Markdown export."""

    def test_export_markdown(self, exporter, temp_dir):
        """Test Markdown export."""
        output_path = temp_dir / "output.md"
        exporter.to_markdown(output_path)

        assert output_path.exists()

        with open(output_path, "r") as f:
            content = f.read()

        assert "|" in content  # Markdown tables use pipes
        assert "Alice" in content


class TestGenericExport:
    """Tests for generic export method."""

    def test_export_by_format(self, exporter, temp_dir):
        """Test export using generic method."""
        output_path = temp_dir / "output.csv"
        result = exporter.export(output_path, "csv")
        assert output_path.exists()

    def test_export_invalid_format(self, exporter, temp_dir):
        """Test export with invalid format."""
        output_path = temp_dir / "output.invalid"
        with pytest.raises(ValueError):
            exporter.export(output_path, "invalid_format")

    def test_get_supported_formats(self, exporter):
        """Test getting supported formats."""
        formats = exporter.get_supported_formats()

        assert "csv" in formats
        assert "excel" in formats
        assert "json" in formats
        assert "sql" in formats


class TestDataProperty:
    """Tests for data property."""

    def test_set_data(self, sample_data):
        """Test setting data."""
        exporter = DataExporter()
        exporter.data = sample_data

        assert "Sheet1" in exporter.data
        assert len(exporter.data["Sheet1"]) == 3

    def test_get_data(self, exporter):
        """Test getting data."""
        data = exporter.data
        assert "Sheet1" in data
        assert "Sheet2" in data
