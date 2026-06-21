import os, sys
import shutil, tempfile
import pandas as pd

# Define paths
excel_path = os.path.join('outputs', 'Final_Analysis_Report.xlsx')
csv_path = os.path.join('outputs', 'Final_Analysis_Report.csv')

# Verify Excel file exists
if not os.path.exists(excel_path):
    print('File not found:', excel_path)
    sys.exit(1)

# Copy to a temporary file to avoid permission issues
temp_dir = tempfile.gettempdir()
temp_excel = os.path.join(temp_dir, 'temp_report.xlsx')
try:
    shutil.copyfile(excel_path, temp_excel)
except Exception as e:
    print('Error copying file:', e)
    sys.exit(1)

# Verify temporary copy exists
if not os.path.exists(temp_excel):
    print('Copied file not found:', temp_excel)
    sys.exit(1)

# Read Excel from temporary location
df = pd.read_excel(temp_excel)

# Print column names
print('Columns:')
for col in df.columns:
    print(col)

# Print first few rows
print('\nFirst few rows:')
print(df.head().to_string(index=False))

# Export to CSV for easy viewing
df.to_csv(csv_path, index=False)
print('\nCSV export completed:', csv_path)

