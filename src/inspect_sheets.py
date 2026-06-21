import openpyxl

def inspect_xlsx(filename):
    print(f"\n--- Inspecting {filename} ---")
    try:
        wb = openpyxl.load_workbook(filename, read_only=True)
        print("Sheets:", wb.sheetnames)
        ws = wb.active
        print(f"Active Sheet Name: {ws.title}")
        rows = list(ws.iter_rows(max_row=5, values_only=True))
        if not rows:
            print("Empty sheet")
            return
        print(f"Header: {rows[0]}")
        print(f"Total rows: {ws.max_row if hasattr(ws, 'max_row') else 'unknown'}")
        for idx, r in enumerate(rows[1:4], 1):
            print(f"Row {idx}: {r[:8]}")
    except Exception as e:
        print(f"Error reading {filename}: {e}")

inspect_xlsx('data/Reaction papers.xlsx')
inspect_xlsx('outputs/Top5_Cluster_Papers_Per_Class.xlsx')
inspect_xlsx('data/M-CeO2 data sheet.xlsx')
