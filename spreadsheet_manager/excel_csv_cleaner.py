# excel_csv_cleaner.py
# Easy Excel/CSV Cleaner - Made for selling on Fiverr!

import pandas as pd
import os

print("=" * 60)
print("     WELCOME TO EXCEL/CSV CLEANER TOOL")
print("     Removes duplicates, empty rows, extra spaces")
print("=" * 60)

# Ask user for file
file_name = input("\nEnter the name of your file (e.g., data.csv or sales.xlsx):\n> ").strip().strip('"')

# Check if file exists
if not os.path.exists(file_name):
    print("\n❌ File not found! Make sure the file is in this folder.")
    input("\nPress Enter to close...")
    exit()

# Load the file
print("\nLoading your file...")
try:
    if file_name.lower().endswith('.csv'):
        df = pd.read_csv(file_name)
    elif file_name.lower().endswith(('.xlsx', '.xls')):
        df = pd.read_excel(file_name)
    else:
        print("❌ Only .csv and .xlsx files are supported.")
        input("Press Enter to close...")
        exit()
except:
    print("❌ Error reading the file. Is it open in Excel?")
    input("Press Enter to close...")
    exit()

print(f"Loaded {len(df)} rows and {len(df.columns)} columns.")

# Cleaning steps
original = len(df)
df.dropna(how='all', inplace=True)           # Remove empty rows
df.drop_duplicates(inplace=True)             # Remove duplicate rows
df = df.applymap(lambda x: x.strip() if isinstance(x, str) else x)  # Remove extra spaces

print(f"\nCleaned! Removed {original - len(df)} bad rows.")

# Optional: Sort by first column
sort = input("\nDo you want to sort the data? (y/n): ").lower()
if sort == 'y':
    sort_col = input("Enter column name to sort by: ")
    if sort_col in df.columns:
        df.sort_values(by=sort_col, inplace=True)
        print(f"Sorted by {sort_col}")
    else:
        print("Column not found. Skipping sort.")

# Save cleaned file
base_name = file_name.rsplit('.', 1)[0]
new_file = f"{base_name}_cleaned.{file_name.rsplit('.', 1)[1]}"

if file_name.lower().endswith('.csv'):
    df.to_csv(new_file, index=False)
else:
    df.to_excel(new_file, index=False)

print(f"\nSUCCESS! Cleaned file saved as:")
print(f"   {new_file}")
print("\nYou can now open it in Excel!")
input("\nPress Enter to close...")
