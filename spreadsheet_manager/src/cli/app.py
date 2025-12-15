"""Main application class for the spreadsheet manager."""

from typing import Any, Dict, List, Optional, Union
from pathlib import Path
import pandas as pd
import logging

from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from ..handlers import ExcelHandler, CSVHandler, GoogleSheetsHandler
from ..handlers.base_handler import SpreadsheetData
from ..operations import DataManipulator, DataValidator, DataTransformer
from ..operations.data_manipulator import FilterCondition, SortOrder
from ..utils import StateManager, DataExporter, setup_logging, get_logger

logger = get_logger("app")


class SpreadsheetManagerApp:
    """
    Main application class providing a unified interface for spreadsheet operations.

    Combines file handling, data manipulation, validation, and export functionality
    with a rich CLI interface.
    """

    def __init__(self, log_level: int = logging.INFO, log_file: Optional[str] = None):
        """
        Initialize the application.

        Args:
            log_level: Logging level.
            log_file: Optional log file path.
        """
        setup_logging(level=log_level, log_file=log_file)

        self.console = Console(force_terminal=True)
        self.state = StateManager()
        self.exporter = DataExporter()

        self._current_sheet: Optional[str] = None
        self._manipulator: Optional[DataManipulator] = None
        self._validator: Optional[DataValidator] = None
        self._transformer: Optional[DataTransformer] = None

    # ========================
    # File Operations
    # ========================

    def load_file(
        self,
        file_path: Union[str, Path],
        **kwargs
    ) -> bool:
        """
        Load a file (Excel or CSV).

        Args:
            file_path: Path to file.
            **kwargs: Additional handler arguments.

        Returns:
            True if successful.
        """
        file_path = Path(file_path)

        if not file_path.exists():
            self.console.print(f"[red]Error: File not found: {file_path}[/red]")
            return False

        self.console.print(f"Loading {file_path.name}...")

        try:
            suffix = file_path.suffix.lower()

            if suffix in [".xlsx", ".xls", ".xlsm"]:
                handler = ExcelHandler(file_path)
            elif suffix in [".csv", ".tsv", ".txt"]:
                handler = CSVHandler(file_path)
            else:
                self.console.print(f"[red]Error: Unsupported file format: {suffix}[/red]")
                return False

            data = handler.read(**kwargs)

            # Convert to plain DataFrames
            df_data = {name: sd.dataframe for name, sd in data.items()}
            self.state.load_data(df_data, source_path=str(file_path))

            # Set current sheet
            if df_data:
                self._current_sheet = list(df_data.keys())[0]
                self._update_manipulator()

            self.console.print(f"[green]Successfully loaded {len(df_data)} sheet(s) from {file_path.name}[/green]")
            self._print_summary()
            return True

        except Exception as e:
            logger.error(f"Error loading file: {e}")
            self.console.print(f"[red]Error loading file: {e}[/red]")
            return False

    def load_google_sheet(
        self,
        spreadsheet_id: str,
        credentials_path: str,
        use_oauth: bool = False,
        **kwargs
    ) -> bool:
        """
        Load from Google Sheets.

        Args:
            spreadsheet_id: Google Sheets ID.
            credentials_path: Path to credentials file.
            use_oauth: Use OAuth instead of service account.
            **kwargs: Additional arguments.

        Returns:
            True if successful.
        """
        self.console.print("Connecting to Google Sheets...")

        try:
            handler = GoogleSheetsHandler(
                spreadsheet_id=spreadsheet_id,
                credentials_path=credentials_path,
            )

            if use_oauth:
                handler.authenticate_oauth()
            else:
                handler.authenticate_service_account()

            handler.open_spreadsheet()
            data = handler.read(**kwargs)

            df_data = {name: sd.dataframe for name, sd in data.items()}
            self.state.load_data(df_data, source_path=f"google_sheets://{spreadsheet_id}")

            if df_data:
                self._current_sheet = list(df_data.keys())[0]
                self._update_manipulator()

            self.console.print(f"[green]Successfully loaded {len(df_data)} sheet(s) from Google Sheets[/green]")
            self._print_summary()
            return True

        except Exception as e:
            logger.error(f"Error loading Google Sheet: {e}")
            self.console.print(f"[red]Error: {e}[/red]")
            return False

    def save_file(
        self,
        file_path: Union[str, Path],
        format: Optional[str] = None,
        **kwargs
    ) -> bool:
        """
        Save data to file.

        Args:
            file_path: Output file path.
            format: Export format (auto-detected if None).
            **kwargs: Additional export arguments.

        Returns:
            True if successful.
        """
        file_path = Path(file_path)

        if format is None:
            format = file_path.suffix.lstrip(".").lower()
            if format in ["xlsx", "xls"]:
                format = "excel"

        self.console.print(f"Saving to {file_path.name}...")

        try:
            self.exporter.data = self.state.data
            self.exporter.export(file_path, format, **kwargs)

            self.state.mark_saved()

            self.console.print(f"[green]Successfully saved to {file_path}[/green]")
            return True

        except Exception as e:
            logger.error(f"Error saving file: {e}")
            self.console.print(f"[red]Error saving file: {e}[/red]")
            return False

    # ========================
    # Sheet Operations
    # ========================

    def list_sheets(self) -> List[str]:
        """List all sheet names."""
        sheets = self.state.get_sheet_names()

        table = Table(title="Sheets")
        table.add_column("Name", style="cyan")
        table.add_column("Rows", justify="right")
        table.add_column("Columns", justify="right")
        table.add_column("Current", justify="center")

        for name in sheets:
            df = self.state.get_sheet(name)
            is_current = "*" if name == self._current_sheet else ""
            table.add_row(name, str(len(df)), str(len(df.columns)), is_current)

        self.console.print(table)
        return sheets

    def select_sheet(self, sheet_name: str) -> bool:
        """Select active sheet."""
        if sheet_name not in self.state.get_sheet_names():
            self.console.print(f"[red]Sheet '{sheet_name}' not found[/red]")
            return False

        self._current_sheet = sheet_name
        self._update_manipulator()
        self.console.print(f"[green]Selected sheet: {sheet_name}[/green]")
        return True

    def add_sheet(self, sheet_name: str) -> bool:
        """Add a new empty sheet."""
        try:
            self.state.add_sheet(sheet_name)
            self._current_sheet = sheet_name
            self._update_manipulator()
            self.console.print(f"[green]Added sheet: {sheet_name}[/green]")
            return True
        except ValueError as e:
            self.console.print(f"[red]Error: {e}[/red]")
            return False

    def remove_sheet(self, sheet_name: str) -> bool:
        """Remove a sheet."""
        try:
            self.state.remove_sheet(sheet_name)
            if self._current_sheet == sheet_name:
                sheets = self.state.get_sheet_names()
                self._current_sheet = sheets[0] if sheets else None
                self._update_manipulator()
            self.console.print(f"[green]Removed sheet: {sheet_name}[/green]")
            return True
        except ValueError as e:
            self.console.print(f"[red]Error: {e}[/red]")
            return False

    # ========================
    # Data Display
    # ========================

    def preview(self, rows: int = 10, sheet_name: Optional[str] = None) -> None:
        """Preview data."""
        sheet = sheet_name or self._current_sheet
        if not sheet:
            self.console.print("[yellow]No sheet selected[/yellow]")
            return

        df = self.state.get_sheet(sheet)
        if df is None or df.empty:
            self.console.print("[yellow]Sheet is empty[/yellow]")
            return

        preview_df = df.head(rows)

        table = Table(title=f"Preview: {sheet} (showing {len(preview_df)} of {len(df)} rows)")

        for col in preview_df.columns:
            table.add_column(str(col), overflow="fold")

        for _, row in preview_df.iterrows():
            table.add_row(*[str(v)[:50] for v in row.values])

        self.console.print(table)

    def show_info(self, sheet_name: Optional[str] = None) -> None:
        """Show detailed information about a sheet."""
        sheet = sheet_name or self._current_sheet
        if not sheet:
            self.console.print("[yellow]No sheet selected[/yellow]")
            return

        df = self.state.get_sheet(sheet)
        if df is None:
            return

        # Column info
        col_table = Table(title=f"Column Info: {sheet}")
        col_table.add_column("Column", style="cyan")
        col_table.add_column("Type")
        col_table.add_column("Non-Null", justify="right")
        col_table.add_column("Null", justify="right")
        col_table.add_column("Unique", justify="right")

        for col in df.columns:
            non_null = df[col].notna().sum()
            null_count = df[col].isna().sum()
            unique = df[col].nunique()
            col_table.add_row(
                str(col),
                str(df[col].dtype),
                str(non_null),
                str(null_count),
                str(unique)
            )

        self.console.print(col_table)

        # Statistics for numeric columns
        numeric_df = df.select_dtypes(include=['number'])
        if not numeric_df.empty:
            self.console.print("\n[bold]Numeric Statistics:[/bold]")
            stats = numeric_df.describe()
            stats_table = Table()
            stats_table.add_column("Stat")
            for col in stats.columns:
                stats_table.add_column(str(col), justify="right")

            for idx in stats.index:
                row_values = [f"{stats.loc[idx, col]:.2f}" for col in stats.columns]
                stats_table.add_row(idx, *row_values)

            self.console.print(stats_table)

    # ========================
    # Data Manipulation
    # ========================

    def find_replace(
        self,
        find: str,
        replace: str,
        columns: Optional[List[str]] = None,
        regex: bool = False,
        case_sensitive: bool = True,
    ) -> int:
        """
        Find and replace values.

        Returns:
            Number of replacements made.
        """
        if not self._manipulator:
            self.console.print("[yellow]No data loaded[/yellow]")
            return 0

        df, count = self._manipulator.find_and_replace(
            find, replace, columns, regex, case_sensitive
        )

        self.state.set_sheet(
            self._current_sheet,
            df,
            f"Find/Replace: '{find}' -> '{replace}'"
        )
        self._update_manipulator()

        self.console.print(f"[green]Made {count} replacement(s)[/green]")
        return count

    def filter_data(
        self,
        column: str,
        operator: str,
        value: Any,
        case_sensitive: bool = True,
    ) -> int:
        """
        Filter rows.

        Returns:
            Number of rows after filtering.
        """
        if not self._manipulator:
            self.console.print("[yellow]No data loaded[/yellow]")
            return 0

        condition = FilterCondition(
            column=column,
            operator=operator,
            value=value,
            case_sensitive=case_sensitive
        )

        df = self._manipulator.filter_rows([condition])

        self.state.set_sheet(
            self._current_sheet,
            df,
            f"Filter: {column} {operator} {value}"
        )
        self._update_manipulator()

        self.console.print(f"[green]Filtered to {len(df)} rows[/green]")
        return len(df)

    def sort_data(
        self,
        columns: List[str],
        ascending: bool = True,
    ) -> None:
        """Sort data by columns."""
        if not self._manipulator:
            self.console.print("[yellow]No data loaded[/yellow]")
            return

        orders = [SortOrder.ASCENDING if ascending else SortOrder.DESCENDING] * len(columns)
        df = self._manipulator.sort(columns, orders)

        self.state.set_sheet(
            self._current_sheet,
            df,
            f"Sort by: {', '.join(columns)}"
        )
        self._update_manipulator()

        self.console.print(f"[green]Sorted by {', '.join(columns)}[/green]")

    def remove_duplicates(
        self,
        columns: Optional[List[str]] = None,
        keep: str = "first",
    ) -> int:
        """
        Remove duplicate rows.

        Returns:
            Number of duplicates removed.
        """
        if not self._manipulator:
            self.console.print("[yellow]No data loaded[/yellow]")
            return 0

        df, removed = self._manipulator.remove_duplicates(columns, keep)

        self.state.set_sheet(
            self._current_sheet,
            df,
            f"Remove duplicates"
        )
        self._update_manipulator()

        self.console.print(f"[green]Removed {removed} duplicate(s)[/green]")
        return removed

    def add_column(
        self,
        column_name: str,
        default_value: Any = None,
        position: Optional[int] = None,
    ) -> None:
        """Add a new column."""
        if not self._manipulator:
            self.console.print("[yellow]No data loaded[/yellow]")
            return

        df = self._manipulator.add_column(column_name, default_value, position)

        self.state.set_sheet(
            self._current_sheet,
            df,
            f"Add column: {column_name}"
        )
        self._update_manipulator()

        self.console.print(f"[green]Added column: {column_name}[/green]")

    def remove_columns(self, columns: List[str]) -> None:
        """Remove columns."""
        if not self._manipulator:
            self.console.print("[yellow]No data loaded[/yellow]")
            return

        df = self._manipulator.remove_columns(columns)

        self.state.set_sheet(
            self._current_sheet,
            df,
            f"Remove columns: {', '.join(columns)}"
        )
        self._update_manipulator()

        self.console.print(f"[green]Removed {len(columns)} column(s)[/green]")

    def rename_columns(self, mapping: Dict[str, str]) -> None:
        """Rename columns."""
        if not self._manipulator:
            self.console.print("[yellow]No data loaded[/yellow]")
            return

        df = self._manipulator.rename_columns(mapping)

        self.state.set_sheet(
            self._current_sheet,
            df,
            f"Rename columns"
        )
        self._update_manipulator()

        self.console.print(f"[green]Renamed {len(mapping)} column(s)[/green]")

    # ========================
    # Validation
    # ========================

    def validate(
        self,
        rules: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Validate current data.

        Args:
            rules: List of validation rule configs.

        Returns:
            Validation summary.
        """
        if not self._current_sheet:
            self.console.print("[yellow]No sheet selected[/yellow]")
            return {}

        df = self.state.get_sheet(self._current_sheet)
        validator = DataValidator(df)

        if rules:
            for rule in rules:
                rule_type = rule.get("type")
                columns = rule.get("columns", [])

                if rule_type == "not_null":
                    validator.require_not_null(columns)
                elif rule_type == "unique":
                    validator.require_unique(columns)
                elif rule_type == "numeric":
                    validator.require_numeric(columns)
                elif rule_type == "email":
                    validator.require_email(columns)
                elif rule_type == "date":
                    validator.require_date(columns)
                elif rule_type == "range":
                    validator.require_range(
                        columns,
                        rule.get("min", float("-inf")),
                        rule.get("max", float("inf"))
                    )

        validator.validate()
        summary = validator.get_summary()

        # Display results
        if summary["errors"] > 0:
            self.console.print(f"[red]Validation failed: {summary['errors']} error(s)[/red]")
            for error in summary["error_details"]:
                self.console.print(f"  - {error['column']}: {error['message']} ({error['rows']} rows)")
        elif summary["warnings"] > 0:
            self.console.print(f"[yellow]Validation passed with {summary['warnings']} warning(s)[/yellow]")
        else:
            self.console.print("[green]Validation passed[/green]")

        return summary

    # ========================
    # Undo/Redo
    # ========================

    def undo(self) -> bool:
        """Undo last change."""
        if self.state.undo():
            self._update_manipulator()
            self.console.print("[green]Undone[/green]")
            return True
        else:
            self.console.print("[yellow]Nothing to undo[/yellow]")
            return False

    def redo(self) -> bool:
        """Redo last undone change."""
        if self.state.redo():
            self._update_manipulator()
            self.console.print("[green]Redone[/green]")
            return True
        else:
            self.console.print("[yellow]Nothing to redo[/yellow]")
            return False

    def show_history(self) -> None:
        """Show undo history."""
        history = self.state.get_history()

        if not history:
            self.console.print("[yellow]No history[/yellow]")
            return

        table = Table(title="Undo History")
        table.add_column("#", justify="right")
        table.add_column("Description")
        table.add_column("Time")

        for entry in history:
            table.add_row(
                str(entry["index"]),
                entry["description"],
                entry["timestamp"]
            )

        self.console.print(table)

    # ========================
    # Helper Methods
    # ========================

    def _update_manipulator(self) -> None:
        """Update manipulator with current sheet data."""
        if self._current_sheet:
            df = self.state.get_sheet(self._current_sheet)
            if df is not None:
                self._manipulator = DataManipulator(df)
            else:
                self._manipulator = None
        else:
            self._manipulator = None

    def _print_summary(self) -> None:
        """Print data summary."""
        stats = self.state.get_statistics()

        panel_content = f"""Sheets: {stats['sheet_count']}
Total Rows: {stats['total_rows']}
Total Columns: {stats['total_columns']}
Modified: {'Yes' if stats['is_modified'] else 'No'}"""

        self.console.print(Panel(panel_content, title="Data Summary", border_style="blue"))

    def get_current_dataframe(self) -> Optional[pd.DataFrame]:
        """Get current sheet's DataFrame."""
        if self._current_sheet:
            return self.state.get_sheet(self._current_sheet)
        return None

    @property
    def current_sheet(self) -> Optional[str]:
        """Get current sheet name."""
        return self._current_sheet
