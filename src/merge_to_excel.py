import pandas as pd
import os

excel_path = r"c:/Users/Dharunanand/OneDrive/Documents/Desktop/H2TPR rxn/data/Top15_Cluster_Papers_Per_Class.xlsx"
csv_path = r"c:/Users/Dharunanand/OneDrive/Documents/Desktop/H2TPR rxn/outputs/catalysis_workflow_results.csv"
output_path = r"c:/Users/Dharunanand/OneDrive/Documents/Desktop/H2TPR rxn/outputs/combined_papers_workflow.xlsx"

# Load data
excel_df = pd.read_excel(excel_path, engine='openpyxl')
csv_df = pd.read_csv(csv_path)

# Ensure DOI format matches (remove https://doi.org/ prefix)
excel_df['DOI_clean'] = excel_df['DOI'].str.replace('https://doi.org/', '', regex=False)
# CSV file names are like 10.1016_j.cej.2026.176471.pdf; convert to DOI format
csv_df['DOI_clean'] = csv_df['file_name'].str.replace('_', '/', regex=False).str.replace('.pdf', '', regex=False)

# Merge on cleaned DOI
merged = pd.merge(excel_df, csv_df, left_on='DOI_clean', right_on='DOI_clean', how='inner')
# Drop helper column if not needed
merged.drop(columns=['DOI_clean'], inplace=True)

# Write to Excel
os.makedirs(os.path.dirname(output_path), exist_ok=True)
merged.to_excel(output_path, index=False)
print('Combined file written to', output_path)
