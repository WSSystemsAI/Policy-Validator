import pandas as pd
file = input("Enter CSV file name: ")
df = pd.read_csv(file)
print(f"\nTotal Sales: ")
print(f"Average Sale: ")
print(f"Total Orders: {len(df)}")
df.to_csv("SALES_REPORT_" + file, index=False)
print("\nReport saved!")
input("Press Enter...")
