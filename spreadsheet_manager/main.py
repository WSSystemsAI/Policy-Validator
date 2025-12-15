#!/usr/bin/env python3
"""
Spreadsheet Manager - Professional-grade spreadsheet management application.

A comprehensive CLI tool for managing Excel files, Google Sheets, and CSV files
with advanced data manipulation capabilities.

Usage:
    python main.py [COMMAND] [OPTIONS]

Examples:
    python main.py load data.xlsx
    python main.py load data.csv --encoding utf-8
    python main.py preview --rows 20
    python main.py filter age gt 18
    python main.py save output.xlsx
"""

from src.cli.commands import create_cli


def main():
    """Main entry point."""
    cli = create_cli()
    cli()


if __name__ == "__main__":
    main()
