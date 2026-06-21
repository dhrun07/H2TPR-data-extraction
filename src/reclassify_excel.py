import os
from openpyxl import load_workbook
import pandas as pd
from scopus_scraper import classify_reaction

EXCEL_FILE = 'data/M-CeO2 data sheet.xlsx'

def reclassify():
    if not os.path.exists(EXCEL_FILE):
        print(f"File {EXCEL_FILE} not found.")
        return
        
    print(f"Loading {EXCEL_FILE}...")
    book = load_workbook(EXCEL_FILE)
    sheet = book.active
    
    header_row = [cell.value for cell in sheet[1]]
    
    title_idx = header_row.index('Title') if 'Title' in header_row else None
    
    if title_idx is None:
        print("Title column not found. Cannot reclassify.")
        return
        
    # Ensure Reaction class and Reaction class code columns exist
    if 'Reaction class code' not in header_row:
        header_row.append('Reaction class code')
        sheet.cell(row=1, column=len(header_row), value='Reaction class code')
    code_idx = header_row.index('Reaction class code')
    
    if 'Reaction class' not in header_row:
        header_row.append('Reaction class')
        sheet.cell(row=1, column=len(header_row), value='Reaction class')
    name_idx = header_row.index('Reaction class')
    
    updated_count = 0
    total_unclassified = 0
    
    for row_idx in range(2, sheet.max_row + 1):
        code_val = sheet.cell(row=row_idx, column=code_idx+1).value
        # Check if code is missing, empty, or "Unclassified"
        if not code_val or str(code_val).strip() == "" or str(code_val).strip() == "nan":
            total_unclassified += 1
            title = sheet.cell(row=row_idx, column=title_idx+1).value or ""
            
            # Reclassify based on Title (and Abstract if it exists, though usually it doesn't in this sheet)
            abstract_idx = header_row.index('Abstract') if 'Abstract' in header_row else None
            abstract = sheet.cell(row=row_idx, column=abstract_idx+1).value if abstract_idx else ""
            
            new_name, new_code = classify_reaction(title, abstract)
            
            if new_code != "":
                sheet.cell(row=row_idx, column=code_idx+1, value=new_code)
                sheet.cell(row=row_idx, column=name_idx+1, value=new_name)
                updated_count += 1
            else:
                # Still unclassified
                sheet.cell(row=row_idx, column=name_idx+1, value="Unclassified")

    print(f"Reclassification complete. Updated {updated_count} out of {total_unclassified} previously unclassified papers.")
    book.save(EXCEL_FILE)
    print(f"Saved changes to {EXCEL_FILE}.")

if __name__ == "__main__":
    reclassify()
