"""CLI command definitions using Click."""

import click
from pathlib import Path
from typing import Optional, List
import json

from rich.console import Console

from .app import SpreadsheetManagerApp


console = Console()
app: Optional[SpreadsheetManagerApp] = None


def get_app() -> SpreadsheetManagerApp:
    """Get or create app instance."""
    global app
    if app is None:
        app = SpreadsheetManagerApp()
    return app


@click.group()
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose output")
@click.option("--log-file", type=click.Path(), help="Log file path")
@click.pass_context
def cli(ctx, verbose, log_file):
    """
    Spreadsheet Manager - Professional spreadsheet management tool.

    Manage Excel files, Google Sheets, and CSV files with powerful
    data manipulation capabilities.
    """
    import logging
    level = logging.DEBUG if verbose else logging.INFO
    global app
    app = SpreadsheetManagerApp(log_level=level, log_file=log_file)
    ctx.ensure_object(dict)
    ctx.obj["app"] = app


# ========================
# File Commands
# ========================

@cli.command()
@click.argument("file_path", type=click.Path(exists=True))
@click.option("--sheet", "-s", multiple=True, help="Specific sheet(s) to load")
@click.option("--encoding", "-e", help="File encoding (CSV only)")
@click.option("--delimiter", "-d", help="Delimiter (CSV only)")
@click.pass_context
def load(ctx, file_path, sheet, encoding, delimiter):
    """Load a spreadsheet file (Excel or CSV)."""
    app = get_app()

    kwargs = {}
    if sheet:
        kwargs["sheet_names"] = list(sheet)
    if encoding:
        kwargs["encoding"] = encoding
    if delimiter:
        kwargs["delimiter"] = delimiter

    app.load_file(file_path, **kwargs)


@cli.command()
@click.argument("file_path", type=click.Path())
@click.option("--format", "-f", "fmt", help="Export format (csv, excel, json, sql, html)")
@click.option("--sheet", "-s", help="Specific sheet to export")
@click.pass_context
def save(ctx, file_path, fmt, sheet):
    """Save data to file."""
    app = get_app()

    kwargs = {}
    if sheet:
        kwargs["sheet_name"] = sheet

    app.save_file(file_path, format=fmt, **kwargs)


@cli.command()
@click.argument("spreadsheet_id")
@click.argument("credentials_path", type=click.Path(exists=True))
@click.option("--oauth", is_flag=True, help="Use OAuth instead of service account")
@click.pass_context
def load_gsheet(ctx, spreadsheet_id, credentials_path, oauth):
    """Load from Google Sheets."""
    app = get_app()
    app.load_google_sheet(spreadsheet_id, credentials_path, use_oauth=oauth)


# ========================
# Sheet Commands
# ========================

@cli.command()
@click.pass_context
def sheets(ctx):
    """List all sheets."""
    app = get_app()
    app.list_sheets()


@cli.command()
@click.argument("sheet_name")
@click.pass_context
def select(ctx, sheet_name):
    """Select active sheet."""
    app = get_app()
    app.select_sheet(sheet_name)


@cli.command("add-sheet")
@click.argument("sheet_name")
@click.pass_context
def add_sheet(ctx, sheet_name):
    """Add a new sheet."""
    app = get_app()
    app.add_sheet(sheet_name)


@cli.command("remove-sheet")
@click.argument("sheet_name")
@click.pass_context
def remove_sheet(ctx, sheet_name):
    """Remove a sheet."""
    app = get_app()
    app.remove_sheet(sheet_name)


# ========================
# Display Commands
# ========================

@cli.command()
@click.option("--rows", "-n", default=10, help="Number of rows to show")
@click.option("--sheet", "-s", help="Sheet to preview")
@click.pass_context
def preview(ctx, rows, sheet):
    """Preview data."""
    app = get_app()
    app.preview(rows=rows, sheet_name=sheet)


@cli.command()
@click.option("--sheet", "-s", help="Sheet to show info for")
@click.pass_context
def info(ctx, sheet):
    """Show detailed information about data."""
    app = get_app()
    app.show_info(sheet_name=sheet)


# ========================
# Data Manipulation Commands
# ========================

@cli.command()
@click.argument("find")
@click.argument("replace")
@click.option("--column", "-c", multiple=True, help="Columns to search")
@click.option("--regex", "-r", is_flag=True, help="Use regex pattern")
@click.option("--case-insensitive", "-i", is_flag=True, help="Case insensitive search")
@click.pass_context
def replace(ctx, find, replace, column, regex, case_insensitive):
    """Find and replace values."""
    app = get_app()
    columns = list(column) if column else None
    app.find_replace(
        find, replace,
        columns=columns,
        regex=regex,
        case_sensitive=not case_insensitive
    )


@cli.command()
@click.argument("column")
@click.argument("operator", type=click.Choice([
    "eq", "ne", "gt", "lt", "ge", "le",
    "contains", "startswith", "endswith",
    "regex", "isnull", "notnull"
]))
@click.argument("value", required=False)
@click.option("--case-insensitive", "-i", is_flag=True, help="Case insensitive")
@click.pass_context
def filter(ctx, column, operator, value, case_insensitive):
    """Filter rows by condition."""
    app = get_app()

    # Convert value to appropriate type
    if value is not None:
        try:
            value = float(value)
            if value.is_integer():
                value = int(value)
        except ValueError:
            pass

    app.filter_data(column, operator, value, case_sensitive=not case_insensitive)


@cli.command()
@click.argument("columns", nargs=-1, required=True)
@click.option("--desc", "-d", is_flag=True, help="Sort descending")
@click.pass_context
def sort(ctx, columns, desc):
    """Sort by columns."""
    app = get_app()
    app.sort_data(list(columns), ascending=not desc)


@cli.command("dedup")
@click.option("--column", "-c", multiple=True, help="Columns to check for duplicates")
@click.option("--keep", type=click.Choice(["first", "last"]), default="first", help="Which duplicate to keep")
@click.pass_context
def dedup(ctx, column, keep):
    """Remove duplicate rows."""
    app = get_app()
    columns = list(column) if column else None
    app.remove_duplicates(columns=columns, keep=keep)


@cli.command("add-col")
@click.argument("column_name")
@click.option("--value", "-v", help="Default value")
@click.option("--position", "-p", type=int, help="Column position")
@click.pass_context
def add_col(ctx, column_name, value, position):
    """Add a new column."""
    app = get_app()
    app.add_column(column_name, default_value=value, position=position)


@cli.command("remove-cols")
@click.argument("columns", nargs=-1, required=True)
@click.pass_context
def remove_cols(ctx, columns):
    """Remove columns."""
    app = get_app()
    app.remove_columns(list(columns))


@cli.command("rename-cols")
@click.argument("mapping", nargs=-1, required=True)
@click.pass_context
def rename_cols(ctx, mapping):
    """
    Rename columns. Format: old_name=new_name

    Example: rename-cols name=full_name age=years
    """
    app = get_app()

    rename_map = {}
    for m in mapping:
        if "=" not in m:
            console.print(f"[red]Invalid format: {m}. Use old_name=new_name[/red]")
            return
        old, new = m.split("=", 1)
        rename_map[old] = new

    app.rename_columns(rename_map)


# ========================
# Validation Commands
# ========================

@cli.command()
@click.option("--not-null", "-n", multiple=True, help="Columns that must not be null")
@click.option("--unique", "-u", multiple=True, help="Columns that must be unique")
@click.option("--numeric", multiple=True, help="Columns that must be numeric")
@click.option("--email", multiple=True, help="Columns that must be valid emails")
@click.pass_context
def validate(ctx, not_null, unique, numeric, email):
    """Validate data against rules."""
    app = get_app()

    rules = []

    if not_null:
        rules.append({"type": "not_null", "columns": list(not_null)})
    if unique:
        rules.append({"type": "unique", "columns": list(unique)})
    if numeric:
        rules.append({"type": "numeric", "columns": list(numeric)})
    if email:
        rules.append({"type": "email", "columns": list(email)})

    app.validate(rules=rules if rules else None)


# ========================
# Undo/Redo Commands
# ========================

@cli.command()
@click.pass_context
def undo(ctx):
    """Undo last change."""
    app = get_app()
    app.undo()


@cli.command()
@click.pass_context
def redo(ctx):
    """Redo last undone change."""
    app = get_app()
    app.redo()


@cli.command()
@click.pass_context
def history(ctx):
    """Show undo history."""
    app = get_app()
    app.show_history()


# ========================
# Export Commands
# ========================

@cli.command("export")
@click.argument("destination", type=click.Path())
@click.option("--format", "-f", "fmt",
              type=click.Choice(["csv", "excel", "json", "sql", "html", "markdown", "parquet"]),
              required=True, help="Export format")
@click.option("--sheet", "-s", help="Specific sheet to export")
@click.option("--all-sheets", is_flag=True, help="Export all sheets (JSON only)")
@click.pass_context
def export_cmd(ctx, destination, fmt, sheet, all_sheets):
    """Export data to various formats."""
    app = get_app()

    kwargs = {}
    if sheet:
        kwargs["sheet_name"] = sheet
    if all_sheets and fmt == "json":
        kwargs["all_sheets"] = True

    app.save_file(destination, format=fmt, **kwargs)


# ========================
# Batch Commands
# ========================

@cli.command("batch")
@click.argument("script_file", type=click.Path(exists=True))
@click.pass_context
def batch(ctx, script_file):
    """
    Execute batch operations from a JSON script file.

    Script format:
    {
        "operations": [
            {"command": "load", "args": {"file_path": "data.csv"}},
            {"command": "filter", "args": {"column": "age", "operator": "gt", "value": 18}},
            {"command": "save", "args": {"file_path": "filtered.csv"}}
        ]
    }
    """
    app = get_app()

    with open(script_file, "r") as f:
        script = json.load(f)

    operations = script.get("operations", [])

    console.print(f"[blue]Executing {len(operations)} operations...[/blue]")

    command_map = {
        "load": app.load_file,
        "save": app.save_file,
        "preview": app.preview,
        "filter": app.filter_data,
        "sort": app.sort_data,
        "replace": app.find_replace,
        "dedup": app.remove_duplicates,
        "add_column": app.add_column,
        "remove_columns": app.remove_columns,
        "rename_columns": app.rename_columns,
        "select_sheet": app.select_sheet,
        "add_sheet": app.add_sheet,
        "remove_sheet": app.remove_sheet,
    }

    for i, op in enumerate(operations, 1):
        cmd = op.get("command")
        args = op.get("args", {})

        if cmd not in command_map:
            console.print(f"[red]Unknown command: {cmd}[/red]")
            continue

        try:
            console.print(f"[dim]{i}. Executing: {cmd}[/dim]")
            command_map[cmd](**args)
        except Exception as e:
            console.print(f"[red]Error in operation {i} ({cmd}): {e}[/red]")
            if not script.get("continue_on_error", False):
                break

    console.print("[green]Batch execution complete[/green]")


def create_cli():
    """Create and return the CLI."""
    return cli


if __name__ == "__main__":
    cli()
