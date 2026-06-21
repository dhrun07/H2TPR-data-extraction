import pandas as pd

df = pd.read_excel('data/M-CeO2 data sheet.xlsx')
unclassified = df[df['Reaction class code'].isna() | (df['Reaction class code'] == '')]

with open('outputs/unclassified_titles.txt', 'w', encoding='utf-8') as f:
    f.write(f"Total Unclassified: {len(unclassified)} / {len(df)}\n\n")
    for t in unclassified['Title'].dropna().tolist():
        f.write(f" - {t}\n")

print(f"Total Unclassified: {len(unclassified)} / {len(df)}")
print("Written to outputs/unclassified_titles.txt")
