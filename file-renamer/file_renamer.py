import os
folder = '.'
prefix = input("Enter prefix to add (e.g., Invoice_ or 2025-): ")
for f in os.listdir(folder):
    if f.endswith(('.jpg', '.png', '.pdf', '.jpeg', '.JPG')):
        os.rename(f, prefix + f)
        print(f"Renamed: {f}")
print("\nAll files renamed!")
input("Press Enter to exit...")
