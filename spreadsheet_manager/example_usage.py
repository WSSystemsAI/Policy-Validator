#!/usr/bin/env python3
"""Example usage of the Spreadsheet Manager."""

from src.cli.app import SpreadsheetManagerApp

# Create the app
app = SpreadsheetManagerApp()

# Load the test data
print("=" * 60)
print("LOADING FILE")
print("=" * 60)
app.load_file("financial_transactions_2024.xlsx")

# Preview the data
print("\n" + "=" * 60)
print("DATA PREVIEW")
print("=" * 60)
app.preview(rows=5)

# Show column info
print("\n" + "=" * 60)
print("COLUMN INFORMATION")
print("=" * 60)
app.show_info()

# Find duplicates and remove them
print("\n" + "=" * 60)
print("REMOVING DUPLICATES")
print("=" * 60)
app.remove_duplicates()

# Filter to only "Paid" transactions
print("\n" + "=" * 60)
print("FILTERING TO PAID TRANSACTIONS")
print("=" * 60)
app.filter_data("Status", "eq", "Paid")

# Sort by Amount descending
print("\n" + "=" * 60)
print("SORTING BY AMOUNT (DESCENDING)")
print("=" * 60)
app.sort_data(["Amount"], ascending=False)

# Preview the result
print("\n" + "=" * 60)
print("FINAL PREVIEW (Top 10 paid transactions by amount)")
print("=" * 60)
app.preview(rows=10)

# Undo the last operation
print("\n" + "=" * 60)
print("UNDO OPERATIONS")
print("=" * 60)
app.undo()  # Undo sort
app.undo()  # Undo filter
app.undo()  # Undo dedup

# Show history
print("\n" + "=" * 60)
print("OPERATION HISTORY")
print("=" * 60)
app.show_history()

# Save to a new file
print("\n" + "=" * 60)
print("SAVING TO NEW FILE")
print("=" * 60)
app.save_file("cleaned_transactions.xlsx")

print("\n" + "=" * 60)
print("DONE!")
print("=" * 60)
