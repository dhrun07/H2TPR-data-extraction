import openpyxl

wb = openpyxl.load_workbook('data/M-CeO2 data sheet.xlsx', read_only=True)
print("Sheet Names:", wb.sheetnames)
if 'Sheet1' in wb.sheetnames:
    ws = wb['Sheet1']
    print("Sheet1 Header:", [cell.value for cell in list(ws.iter_rows(max_row=1))[0]])
    print("Sheet1 Total Rows:", ws.max_row if hasattr(ws, 'max_row') else 'unknown')
else:
    print("No Sheet1 found")
