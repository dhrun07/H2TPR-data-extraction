import pandas as pd
import sys
path = r"C:/Users/Dharunanand/.gemini/antigravity-ide/brain/ca90bea4-0d16-4661-adaf-411d2bed837c/outputs/Final_Analysis_Report.xlsx"
try:
    df = pd.read_excel(path)
    print('Columns:')
    for col in df.columns:
        print(col)
except Exception as e:
    print('Error loading Excel:', e)
    sys.exit(1)
