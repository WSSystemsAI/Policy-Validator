"""Data export functionality for multiple formats."""

from typing import Any, Dict, List, Optional, Union
from pathlib import Path
import pandas as pd
import json
import logging

logger = logging.getLogger(__name__)


class DataExporter:
    """
    Export data to multiple formats.

    Supports CSV, Excel, JSON, SQL, and more.
    """

    def __init__(self, data: Optional[Dict[str, pd.DataFrame]] = None):
        """
        Initialize exporter.

        Args:
            data: Dictionary of sheet name -> DataFrame.
        """
        self._data = data or {}

    @property
    def data(self) -> Dict[str, pd.DataFrame]:
        """Get data to export."""
        return self._data

    @data.setter
    def data(self, data: Dict[str, pd.DataFrame]) -> None:
        """Set data to export."""
        self._data = data

    def to_csv(
        self,
        destination: Union[str, Path],
        sheet_name: Optional[str] = None,
        encoding: str = "utf-8",
        delimiter: str = ",",
        include_index: bool = False,
        **kwargs
    ) -> str:
        """
        Export to CSV format.

        Args:
            destination: Output file path or directory.
            sheet_name: Specific sheet to export (first if None).
            encoding: Output encoding.
            delimiter: Field delimiter.
            include_index: Include index column.
            **kwargs: Additional to_csv arguments.

        Returns:
            Path to exported file.
        """
        destination = Path(destination)

        if sheet_name is None and self._data:
            sheet_name = list(self._data.keys())[0]

        if sheet_name not in self._data:
            raise ValueError(f"Sheet '{sheet_name}' not found")

        df = self._data[sheet_name]

        # If destination is a directory, create filename
        if destination.is_dir():
            destination = destination / f"{sheet_name}.csv"

        df.to_csv(
            destination,
            encoding=encoding,
            sep=delimiter,
            index=include_index,
            **kwargs
        )

        logger.info(f"Exported to CSV: {destination}")
        return str(destination)

    def to_csv_multiple(
        self,
        destination_dir: Union[str, Path],
        encoding: str = "utf-8",
        delimiter: str = ",",
        **kwargs
    ) -> List[str]:
        """
        Export all sheets to separate CSV files.

        Args:
            destination_dir: Output directory.
            encoding: Output encoding.
            delimiter: Field delimiter.
            **kwargs: Additional to_csv arguments.

        Returns:
            List of exported file paths.
        """
        destination_dir = Path(destination_dir)
        destination_dir.mkdir(parents=True, exist_ok=True)

        exported = []

        for sheet_name, df in self._data.items():
            file_path = destination_dir / f"{sheet_name}.csv"
            df.to_csv(
                file_path,
                encoding=encoding,
                sep=delimiter,
                index=False,
                **kwargs
            )
            exported.append(str(file_path))

        logger.info(f"Exported {len(exported)} CSV files to {destination_dir}")
        return exported

    def to_excel(
        self,
        destination: Union[str, Path],
        include_index: bool = False,
        **kwargs
    ) -> str:
        """
        Export to Excel format.

        Args:
            destination: Output file path.
            include_index: Include index column.
            **kwargs: Additional ExcelWriter arguments.

        Returns:
            Path to exported file.
        """
        destination = Path(destination)

        with pd.ExcelWriter(destination, engine="openpyxl") as writer:
            for sheet_name, df in self._data.items():
                # Excel sheet names have max 31 chars
                safe_name = sheet_name[:31]
                df.to_excel(writer, sheet_name=safe_name, index=include_index)

        logger.info(f"Exported to Excel: {destination}")
        return str(destination)

    def to_json(
        self,
        destination: Union[str, Path],
        orient: str = "records",
        indent: int = 2,
        sheet_name: Optional[str] = None,
        all_sheets: bool = False,
        **kwargs
    ) -> str:
        """
        Export to JSON format.

        Args:
            destination: Output file path.
            orient: JSON orientation ('records', 'columns', 'index', 'split', 'table').
            indent: JSON indentation.
            sheet_name: Specific sheet to export.
            all_sheets: Export all sheets as nested JSON.
            **kwargs: Additional to_json arguments.

        Returns:
            Path to exported file.
        """
        destination = Path(destination)

        if all_sheets:
            # Export all sheets as nested structure
            output = {}
            for name, df in self._data.items():
                output[name] = json.loads(df.to_json(orient=orient, **kwargs))

            with open(destination, "w", encoding="utf-8") as f:
                json.dump(output, f, indent=indent, ensure_ascii=False)
        else:
            if sheet_name is None and self._data:
                sheet_name = list(self._data.keys())[0]

            if sheet_name not in self._data:
                raise ValueError(f"Sheet '{sheet_name}' not found")

            df = self._data[sheet_name]
            df.to_json(destination, orient=orient, indent=indent, **kwargs)

        logger.info(f"Exported to JSON: {destination}")
        return str(destination)

    def to_sql(
        self,
        destination: Union[str, Path],
        dialect: str = "sqlite",
        table_prefix: str = "",
        if_exists: str = "replace",
        include_create: bool = True,
        include_insert: bool = True,
    ) -> str:
        """
        Export to SQL statements.

        Args:
            destination: Output file path.
            dialect: SQL dialect ('sqlite', 'mysql', 'postgresql').
            table_prefix: Prefix for table names.
            if_exists: Action if table exists ('replace', 'append', 'fail').
            include_create: Include CREATE TABLE statements.
            include_insert: Include INSERT statements.

        Returns:
            Path to exported file.
        """
        destination = Path(destination)

        sql_statements = []

        for sheet_name, df in self._data.items():
            table_name = f"{table_prefix}{self._sanitize_table_name(sheet_name)}"

            if include_create:
                if if_exists == "replace":
                    sql_statements.append(f"DROP TABLE IF EXISTS {table_name};")

                create_stmt = self._generate_create_table(df, table_name, dialect)
                sql_statements.append(create_stmt)

            if include_insert:
                insert_stmts = self._generate_insert_statements(df, table_name, dialect)
                sql_statements.extend(insert_stmts)

            sql_statements.append("")  # Add blank line between tables

        with open(destination, "w", encoding="utf-8") as f:
            f.write("\n".join(sql_statements))

        logger.info(f"Exported to SQL: {destination}")
        return str(destination)

    def _sanitize_table_name(self, name: str) -> str:
        """Sanitize string for use as SQL table name."""
        import re
        # Replace non-alphanumeric chars with underscore
        sanitized = re.sub(r"[^a-zA-Z0-9]", "_", name)
        # Ensure starts with letter
        if sanitized and sanitized[0].isdigit():
            sanitized = "t_" + sanitized
        return sanitized.lower()

    def _get_sql_type(self, dtype, dialect: str) -> str:
        """Map pandas dtype to SQL type."""
        dtype_str = str(dtype)

        type_mapping = {
            "sqlite": {
                "int": "INTEGER",
                "float": "REAL",
                "datetime": "TEXT",
                "bool": "INTEGER",
                "object": "TEXT",
            },
            "mysql": {
                "int": "INT",
                "float": "DOUBLE",
                "datetime": "DATETIME",
                "bool": "TINYINT(1)",
                "object": "TEXT",
            },
            "postgresql": {
                "int": "INTEGER",
                "float": "DOUBLE PRECISION",
                "datetime": "TIMESTAMP",
                "bool": "BOOLEAN",
                "object": "TEXT",
            },
        }

        dialect_types = type_mapping.get(dialect, type_mapping["sqlite"])

        if "int" in dtype_str:
            return dialect_types["int"]
        elif "float" in dtype_str:
            return dialect_types["float"]
        elif "datetime" in dtype_str:
            return dialect_types["datetime"]
        elif "bool" in dtype_str:
            return dialect_types["bool"]
        else:
            return dialect_types["object"]

    def _generate_create_table(
        self,
        df: pd.DataFrame,
        table_name: str,
        dialect: str
    ) -> str:
        """Generate CREATE TABLE statement."""
        columns = []

        for col_name in df.columns:
            safe_col = self._sanitize_table_name(col_name)
            sql_type = self._get_sql_type(df[col_name].dtype, dialect)
            columns.append(f"    {safe_col} {sql_type}")

        columns_str = ",\n".join(columns)
        return f"CREATE TABLE {table_name} (\n{columns_str}\n);"

    def _generate_insert_statements(
        self,
        df: pd.DataFrame,
        table_name: str,
        dialect: str,
        batch_size: int = 100,
    ) -> List[str]:
        """Generate INSERT statements."""
        statements = []
        columns = [self._sanitize_table_name(c) for c in df.columns]
        columns_str = ", ".join(columns)

        for i in range(0, len(df), batch_size):
            batch = df.iloc[i:i + batch_size]
            values_list = []

            for _, row in batch.iterrows():
                values = []
                for val in row:
                    if pd.isna(val):
                        values.append("NULL")
                    elif isinstance(val, str):
                        escaped = val.replace("'", "''")
                        values.append(f"'{escaped}'")
                    elif isinstance(val, bool):
                        values.append("1" if val else "0")
                    else:
                        values.append(str(val))

                values_list.append(f"({', '.join(values)})")

            values_str = ",\n    ".join(values_list)
            statements.append(f"INSERT INTO {table_name} ({columns_str}) VALUES\n    {values_str};")

        return statements

    def to_html(
        self,
        destination: Union[str, Path],
        sheet_name: Optional[str] = None,
        include_styles: bool = True,
        **kwargs
    ) -> str:
        """
        Export to HTML format.

        Args:
            destination: Output file path.
            sheet_name: Specific sheet to export.
            include_styles: Include CSS styles.
            **kwargs: Additional to_html arguments.

        Returns:
            Path to exported file.
        """
        destination = Path(destination)

        if sheet_name is None and self._data:
            sheet_name = list(self._data.keys())[0]

        if sheet_name not in self._data:
            raise ValueError(f"Sheet '{sheet_name}' not found")

        df = self._data[sheet_name]

        html_content = df.to_html(index=False, **kwargs)

        if include_styles:
            styles = """
            <style>
                table {
                    border-collapse: collapse;
                    width: 100%;
                    font-family: Arial, sans-serif;
                }
                th, td {
                    border: 1px solid #ddd;
                    padding: 8px;
                    text-align: left;
                }
                th {
                    background-color: #4CAF50;
                    color: white;
                }
                tr:nth-child(even) {
                    background-color: #f2f2f2;
                }
                tr:hover {
                    background-color: #ddd;
                }
            </style>
            """
            html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{sheet_name}</title>
    {styles}
</head>
<body>
    <h1>{sheet_name}</h1>
    {html_content}
</body>
</html>"""

        with open(destination, "w", encoding="utf-8") as f:
            f.write(html_content)

        logger.info(f"Exported to HTML: {destination}")
        return str(destination)

    def to_markdown(
        self,
        destination: Union[str, Path],
        sheet_name: Optional[str] = None,
        **kwargs
    ) -> str:
        """
        Export to Markdown table format.

        Args:
            destination: Output file path.
            sheet_name: Specific sheet to export.
            **kwargs: Additional to_markdown arguments.

        Returns:
            Path to exported file.
        """
        destination = Path(destination)

        if sheet_name is None and self._data:
            sheet_name = list(self._data.keys())[0]

        if sheet_name not in self._data:
            raise ValueError(f"Sheet '{sheet_name}' not found")

        df = self._data[sheet_name]
        markdown = df.to_markdown(index=False, **kwargs)

        with open(destination, "w", encoding="utf-8") as f:
            f.write(f"# {sheet_name}\n\n{markdown}")

        logger.info(f"Exported to Markdown: {destination}")
        return str(destination)

    def to_parquet(
        self,
        destination: Union[str, Path],
        sheet_name: Optional[str] = None,
        compression: str = "snappy",
        **kwargs
    ) -> str:
        """
        Export to Parquet format.

        Args:
            destination: Output file path.
            sheet_name: Specific sheet to export.
            compression: Compression algorithm.
            **kwargs: Additional to_parquet arguments.

        Returns:
            Path to exported file.
        """
        destination = Path(destination)

        if sheet_name is None and self._data:
            sheet_name = list(self._data.keys())[0]

        if sheet_name not in self._data:
            raise ValueError(f"Sheet '{sheet_name}' not found")

        df = self._data[sheet_name]
        df.to_parquet(destination, compression=compression, index=False, **kwargs)

        logger.info(f"Exported to Parquet: {destination}")
        return str(destination)

    def get_supported_formats(self) -> Dict[str, str]:
        """Get dictionary of supported export formats."""
        return {
            "csv": "Comma-separated values",
            "excel": "Microsoft Excel (.xlsx)",
            "json": "JavaScript Object Notation",
            "sql": "SQL statements",
            "html": "HTML table",
            "markdown": "Markdown table",
            "parquet": "Apache Parquet",
        }

    def export(
        self,
        destination: Union[str, Path],
        format: str,
        **kwargs
    ) -> str:
        """
        Export to specified format.

        Args:
            destination: Output file path.
            format: Export format.
            **kwargs: Format-specific arguments.

        Returns:
            Path to exported file.
        """
        format = format.lower()

        exporters = {
            "csv": self.to_csv,
            "excel": self.to_excel,
            "xlsx": self.to_excel,
            "json": self.to_json,
            "sql": self.to_sql,
            "html": self.to_html,
            "markdown": self.to_markdown,
            "md": self.to_markdown,
            "parquet": self.to_parquet,
        }

        if format not in exporters:
            raise ValueError(f"Unsupported format: {format}. Supported: {list(exporters.keys())}")

        return exporters[format](destination, **kwargs)
