import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# Set random seed for reproducibility
np.random.seed(42)

# Generate dates for the past year
start_date = datetime(2024, 1, 1)
dates = [start_date + timedelta(days=x) for x in range(365)]

# Create financial transaction data
transactions = {
    'Date': np.random.choice(dates, 500),
    'Transaction_ID': [f'TXN{str(i).zfill(6)}' for i in range(1, 501)],
    'Customer_Name': np.random.choice([
        'Acme Corp', 'TechStart Inc', 'Global Solutions', 'Prime Ventures',
        'Blue Ocean Ltd', 'NextGen Systems', 'Alpha Industries', 'Omega Trading',
        'Summit Partners', 'Velocity Group', 'Horizon Enterprises', 'Pinnacle Co'
    ], 500),
    'Category': np.random.choice([
        'Software', 'Consulting', 'Hardware', 'Subscription', 'Training', 'Support'
    ], 500),
    'Amount': np.random.uniform(100, 50000, 500).round(2),
    'Payment_Method': np.random.choice(['Credit Card', 'Wire Transfer', 'ACH', 'Check'], 500),
    'Status': np.random.choice(['Paid', 'Pending', 'Overdue'], 500, p=[0.7, 0.2, 0.1]),
    'Invoice_Number': [f'INV-2024-{str(i).zfill(4)}' for i in range(1, 501)],
    'Region': np.random.choice(['North', 'South', 'East', 'West', 'Central'], 500),
    'Sales_Rep': np.random.choice(['Sarah Johnson', 'Mike Chen', 'Emily Rodriguez', 'James Wilson', 'Lisa Anderson'], 500)
}

df = pd.DataFrame(transactions)

# Sort by date
df = df.sort_values('Date')

# Add some intentional issues for testing cleaning features:
# 1. Some duplicate transactions
duplicate_indices = np.random.choice(df.index, 10, replace=False)
df = pd.concat([df, df.loc[duplicate_indices]])

# 2. Some blank cells
df.loc[np.random.choice(df.index, 5), 'Payment_Method'] = ''
df.loc[np.random.choice(df.index, 3), 'Sales_Rep'] = None

# 3. Inconsistent formatting - reset index first to avoid duplicate index issues
df = df.reset_index(drop=True)
random_indices = np.random.choice(df.index, 10, replace=False)
df.loc[random_indices, 'Customer_Name'] = df.loc[random_indices, 'Customer_Name'].str.upper()

# Save to Excel
df.to_excel('financial_transactions_2024.xlsx', index=False, sheet_name='Transactions')

print(f"Created 'financial_transactions_2024.xlsx' with {len(df)} transactions")
print(f"\nFile includes:")
print(f"  - Revenue data across multiple categories")
print(f"  - Customer information")
print(f"  - Payment tracking")
print(f"  - Intentional duplicates for testing dedup feature")
print(f"  - Some blank/inconsistent data for cleaning")
print(f"\nNow try: python main.py load financial_transactions_2024.xlsx")
