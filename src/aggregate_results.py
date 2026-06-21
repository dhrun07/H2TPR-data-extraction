import os
import json
import openpyxl
from openpyxl.styles import PatternFill

def main():
    excel_file = "outputs/Top5_Cluster_Papers_Per_Class.xlsx"
    output_excel = "outputs/Final_Analysis_Report.xlsx"
    results_dir = "outputs/analysis_results"
    
    if not os.path.exists(excel_file):
        print(f"Error: {excel_file} not found.")
        return
        
    wb = openpyxl.load_workbook(excel_file)
    ws = wb.active
    
    # Define new columns
    headers = [cell.value for cell in ws[1]]
    
    new_cols = [
        "Reducibility_Present",
        "Reducibility_Evidence",
        "TOF_Present",
        "TOF_Evidence",
        "Analysis_Error"
    ]
    
    for i, col_name in enumerate(new_cols, start=len(headers) + 1):
        ws.cell(row=1, column=i).value = col_name
        
    class_idx = headers.index('Reaction Class Code')
    rank_idx = headers.index('Rank')
    
    green_fill = PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid')
    red_fill = PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')
    yellow_fill = PatternFill(start_color='FFEB9C', end_color='FFEB9C', fill_type='solid')

    for row_idx in range(2, ws.max_row + 1):
        c = str(ws.cell(row=row_idx, column=class_idx + 1).value).strip()
        r = ws.cell(row=row_idx, column=rank_idx + 1).value
        
        json_file = f"Class{c}_Rank{r}.json"
        json_path = os.path.join(results_dir, json_file)
        
        red_pres = ""
        red_evid = ""
        tof_pres = ""
        tof_evid = ""
        err_msg = ""
        
        if os.path.exists(json_path):
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            analysis = data.get("analysis", {})
            if "error" in analysis:
                err_msg = analysis["error"]
            else:
                red_data = analysis.get("reducibility_data", {})
                tof_data = analysis.get("tof_data", {})
                
                red_pres = str(red_data.get("present", ""))
                red_evid = str(red_data.get("evidence", ""))
                
                tof_pres = str(tof_data.get("present", ""))
                tof_evid = str(tof_data.get("evidence", ""))
        else:
            err_msg = "JSON file not found"
            
        # Write to sheet
        base_col = len(headers) + 1
        cell_red_pres = ws.cell(row=row_idx, column=base_col)
        cell_red_pres.value = red_pres
        if red_pres.lower() == "true":
            cell_red_pres.fill = green_fill
        elif red_pres.lower() == "false":
            cell_red_pres.fill = red_fill
            
        ws.cell(row=row_idx, column=base_col + 1).value = red_evid
        
        cell_tof_pres = ws.cell(row=row_idx, column=base_col + 2)
        cell_tof_pres.value = tof_pres
        if tof_pres.lower() == "true":
            cell_tof_pres.fill = green_fill
        elif tof_pres.lower() == "false":
            cell_tof_pres.fill = red_fill
            
        ws.cell(row=row_idx, column=base_col + 3).value = tof_evid
        
        cell_err = ws.cell(row=row_idx, column=base_col + 4)
        cell_err.value = err_msg
        if err_msg:
            cell_err.fill = yellow_fill
            
    wb.save(output_excel)
    print(f"Successfully created {output_excel}")

if __name__ == '__main__':
    main()
