# pro_file_renamer.py — DOUBLE-CLICK BULK RENAMER (Perfect for Fiverr!)

import os
from tkinter import Tk
from tkinter.filedialog import askdirectory

print("=" * 60)
print("     BULK FILE RENAMER TOOL")
print("     Rename thousands of photos, PDFs, invoices in seconds")
print("=" * 60)

Tk().withdraw()  # Hide empty window

print("\nPlease select the FOLDER with files to rename...")
folder = askdirectory(title="Select Folder with Files")

if not folder:
    print("\nNo folder selected. Goodbye!")
    input("Press Enter to exit...")
    exit()

print(f"\nSelected folder:\n{folder}")

# Ask what to do
print("\nWhat do you want to do?")
print("1. Add prefix (e.g., Invoice_2025_)")
print("2. Add numbering (001, 002, etc.)")
print("3. Both prefix + numbering")
choice = input("\nEnter 1, 2, or 3: ").strip()

prefix = ""
add_number = False

if choice in ['1', '3']:
    prefix = input("Enter prefix (e.g., Wedding_, Report_): ").strip()

if choice in ['2', '3']:
    add_number = True

# Count files
files = [f for f in os.listdir(folder) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.pdf', '.mp4', '.mov', '.docx'))]
files.sort()  # Consistent order
total = len(files)

if total == 0:
    print("\nNo supported files found.")
else:
    print(f"\nFound {total} files. Renaming...")
    for i, old_name in enumerate(files):
        name, ext = os.path.splitext(old_name)
        if add_number:
            new_name = f"{prefix}{i+1:04d}{ext}"  # 0001, 0002, etc.
        else:
            new_name = prefix + old_name
        os.rename(os.path.join(folder, old_name), os.path.join(folder, new_name))
        print(f"   {old_name} → {new_name}")

print(f"\nSUCCESS! Renamed {total} files.")
input("\nPress Enter to close...")
