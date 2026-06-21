import openpyxl

def dump_papers(filename, out_f):
    out_f.write(f"=== {filename} ===\n")
    wb = openpyxl.load_workbook(filename, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        out_f.write("Empty\n")
        return
    headers = rows[0]
    out_f.write(f"Headers: {headers}\n")
    for idx, r in enumerate(rows[1:], 1):
        out_f.write(f"{idx}. Class: {r[1]} | Title: {r[3]} | DOI: {r[6]}\n")
    out_f.write("\n")

with open("outputs/papers_list.txt", "w", encoding="utf-8") as f:
    dump_papers("data/Reaction papers.xlsx", f)
    dump_papers("outputs/Top5_Cluster_Papers_Per_Class.xlsx", f)

print("Done. Dumped to outputs/papers_list.txt")
