import pandas as pd
import sys
path = r"C:/Users/Dharunanand/OneDrive/Documents/Desktop/H2TPR rxn/outputs/Final_Analysis_Report.xlsx"
try:
    df = pd.read_excel(path)
    for col in df.columns:
        print(col)
except Exception as e:
    print('Error loading Excel:', e)
    sys.exit(1)
