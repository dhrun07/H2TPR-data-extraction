"""
Find top 5 papers per reaction class that discuss metal catalyst clusters on CeO2/Ceria support.
Scoring is based on keyword presence in the paper title.
Papers describing DOPED or BIMETALLIC/MULTIMETALLIC/MIXED-SUPPORT systems are excluded.
"""

import os, sys, shutil, tempfile, openpyxl
sys.stdout.reconfigure(encoding='utf-8')
import re
from collections import defaultdict

# ── Keyword groups and weights ──────────────────────────────────────────────
# Group 1 – Cluster / nano-cluster / sub-nano descriptors (highest weight)
CLUSTER_KEYWORDS = [
    r'\bcluster\b', r'\bclusters\b', r'\bnanocluster\b', r'\bnanoclusters\b',
    r'\bnano-cluster\b', r'\bsub-nano\b', r'\bsubnano\b',
    r'\bfew-atom\b', r'\batomic ensemble\b', r'\bensemble\b',
    r'\bsingle-atom\b', r'\bsingle atom\b', r'\bSAC\b',
    r'\bnanoparticle\b', r'\bnanoparticles\b', r'\bNP\b',
    r'\bultrasmall\b', r'\bsmall cluster\b', r'\bsize-selected\b',
    r'\bsupported cluster\b', r'\bsupported metal cluster\b',
    r'\bnuclearity\b', r'\bdinuclear\b', r'\btrinuclear\b',
    r'\bquantum cluster\b', r'\batom cluster\b',
]

# Group 2 – CeO2 / Ceria support terms
CERIA_KEYWORDS = [
    r'\bceria\b', r'\bcerian\b', r'\bCeO2\b', r'\bcerium oxide\b',
    r'\bcerium dioxide\b', r'\bCe oxide\b', r'\bceria support\b',
    r'\bceria-supported\b', r'\bCeO2-supported\b', r'\bM/CeO2\b',
    r'\bPt/CeO2\b', r'\bPd/CeO2\b', r'\bCu/CeO2\b', r'\bAu/CeO2\b',
    r'\bNi/CeO2\b', r'\bFe/CeO2\b', r'\bCo/CeO2\b', r'\bRu/CeO2\b',
    r'\bRh/CeO2\b', r'\bIr/CeO2\b', r'\bAg/CeO2\b',
]

# Group 3 – Metal / active phase terms (confirm it is about a metal catalyst)
METAL_KEYWORDS = [
    r'\bplatinum\b', r'\bpalladium\b', r'\bgold\b', r'\bsilver\b',
    r'\bcopper\b', r'\bnickel\b', r'\bcobalt\b', r'\biridium\b',
    r'\brhodium\b', r'\bruthenium\b', r'\biron\b', r'\bmanganese\b',
    r'\bcerium\b',
    r'\bPt\b', r'\bPd\b', r'\bAu\b', r'\bAg\b', r'\bCu\b',
    r'\bNi\b', r'\bFe\b', r'\bCo\b', r'\bRu\b', r'\bRh\b',
    r'\bIr\b', r'\bMn\b',
    r'\btransition metal\b', r'\bnoble metal\b', r'\bactive metal\b',
    r'\bmetal catalyst\b', r'\bsupported metal\b',
]

# Group 4 – Support / interface / interaction context
SUPPORT_KEYWORDS = [
    r'\bsupport\b', r'\bsupported\b', r'\binterface\b', r'\binteraction\b',
    r'\banchoring\b', r'\banchored\b', r'\bdispersion\b', r'\bdispersed\b',
    r'\bconfined\b', r'\bconfinement\b', r'\boxide support\b',
    r'\bmetal-support\b', r'\bMSI\b', r'\bSTRONG metal-support\b',
    r'\bepitaxial\b', r'\binterfacial\b',
]

# Group 5 – H2-TPR / reducibility / oxygen vacancy (bonus, highly relevant)
H2TPR_KEYWORDS = [
    r'\bH2-TPR\b', r'\bTPR\b', r'\btemperature.programmed reduction\b',
    r'\bOxygen vacancy\b', r'\bOxygen vacancies\b', r'\bOv\b',
    r'\bCe3\+\b', r'\bCe\(III\)\b', r'\bceria reducib\b',
    r'\bLOSCHMIDT\b', r'\bCeO2-x\b', r'\bredox\b', r'\bLangmuir\b',
    r'\bdefect\b', r'\bvacancy\b', r'\bosf\b',
]

# ── Exclusion keywords – doped / bimetallic / mixed systems ─────────────────
# A paper whose title matches ANY of these patterns will be DROPPED entirely.
EXCLUDE_KEYWORDS = [
    # Doping / dopant language
    r'\bdoped\b', r'\bdoping\b', r'\bdopant\b', r'\bco-doped\b', r'\bcodoped\b',
    r'\bdoped ceria\b', r'\bdoped CeO2\b',
    r'\byttrium\b', r'\bzirconium\b', r'\bgadolinium\b', r'\blanthanum\b',
    r'\bsamarium\b', r'\bpraseodymium\b', r'\beuropium\b', r'\bterbium\b',
    r'\bpromoter\b',   # promoter ≈ a dopant in most catalysis contexts
    r'\bcomodification\b', r'\bco-modification\b',
    r'\bsilicon\b', r'\bgermanium\b',   # non-metal dopants
    # Bimetallic / multimetallic explicit terms
    r'\bbimetallic\b', r'\btrimetallic\b', r'\bmultimetallic\b',
    r'\bbi-metallic\b', r'\btri-metallic\b', r'\bmulti-metallic\b',
    r'\balloy\b', r'\balloyed\b', r'\bintermetallic\b',
    # Bimetallic notation: two metal symbols joined by hyphen or en-dash (e.g. Ni-Pd, Ru–Ni)
    r'\b(?:Pt|Pd|Au|Ag|Cu|Ni|Fe|Co|Ru|Rh|Ir|Mn|Zn|Mo|W|Re|Os)'
    r'[-–/](?:Pt|Pd|Au|Ag|Cu|Ni|Fe|Co|Ru|Rh|Ir|Mn|Zn|Mo|W|Re|Os)\b',
    # Pattern like "Pt1Co1", "Ni1Fe1" (atomically mixed notation)
    r'\b(?:Pt|Pd|Au|Ag|Cu|Ni|Fe|Co|Ru|Rh|Ir|Mn)\d+(?:Pt|Pd|Au|Ag|Cu|Ni|Fe|Co|Ru|Rh|Ir|Mn)\d+\b',
    # "Pt supported on Co/CeO2" – metal-on-metal-on-ceria
    r'\b(?:Pt|Pd|Au|Ag|Cu|Ni|Fe|Ru|Rh|Ir)\s+supported on\s+(?:Pt|Pd|Au|Ag|Cu|Ni|Fe|Co|Ru|Rh|Ir|Mn)\b',
    # "Palladium-boosted", "Pd-boosted", "Ni-promoted" etc.
    r'\b(?:Pt|Pd|Au|Ag|Cu|Ni|Fe|Co|Ru|Rh|Ir|Mn|palladium|platinum|gold|silver|copper|nickel|cobalt|iridium|rhodium|ruthenium|iron|manganese)'
    r'[-\s](?:boosted|promoted|assisted|enhanced|modified)\b',
    # Mixed / composite support (e.g. ceria-zirconia, titania-ceria, CeO2-ZrO2)
    r'\bceria.zirconia\b', r'\bceria.titania\b', r'\bceria.alumina\b',
    r'\btitania.ceria\b', r'\bzirconia.ceria\b',
    r'\bCeO2.ZrO2\b', r'\bCe.Zr.O\b', r'\bCeZrO\b',
    # Secondary metal oxide modifiers: WOx, MoOx, SnOx atomically co-loaded
    r'\bWO[x3]\b', r'\bMoO[x3]\b', r'\bSnO[x2]\b',
    # "M (M = X, Y, Z)" notation – multiple metals listed
    r'M\s*[=:]\s*[A-Z][a-z]?,\s*[A-Z][a-z]?',
    # Concurrent / dual / ternary active phases
    r'\bconcurrent incorporation\b', r'\bdual.metal\b', r'\bternary\b',
    r'\bdual.function\b',   # "dual-function Ni promotion at Pt/CeO2" = bimetallic
    # Parenthetical multi-metal list inside the title: (M: Pt, Ru, Rh)
    r'\(M\s*:\s*[A-Z][a-z]?,',
]

WEIGHTS = {
    'cluster': 4,
    'ceria':   3,
    'metal':   2,
    'support': 1,
    'h2tpr':   2,
}


def is_excluded(title: str) -> tuple:
    """Return (True, matched_pattern) if the title matches any exclusion rule."""
    for pattern in EXCLUDE_KEYWORDS:
        if re.search(pattern, title, re.IGNORECASE):
            return True, pattern
    return False, None


def score_title(title: str) -> dict:
    t = title.lower()
    scores = {
        'cluster': sum(1 for p in CLUSTER_KEYWORDS if re.search(p, t, re.IGNORECASE)),
        'ceria':   sum(1 for p in CERIA_KEYWORDS   if re.search(p, t, re.IGNORECASE)),
        'metal':   sum(1 for p in METAL_KEYWORDS   if re.search(p, t, re.IGNORECASE)),
        'support': sum(1 for p in SUPPORT_KEYWORDS if re.search(p, t, re.IGNORECASE)),
        'h2tpr':   sum(1 for p in H2TPR_KEYWORDS   if re.search(p, t, re.IGNORECASE)),
    }
    total = sum(scores[k] * WEIGHTS[k] for k in scores)
    return total, scores


def main():
    # Copy data file to a temporary location to avoid lock issues
    import tempfile, shutil
    temp_dir = tempfile.gettempdir()
    temp_data_path = os.path.join(temp_dir, 'M-CeO2_data_sheet_temp.xlsx')
    try:
        shutil.copyfile('data/M-CeO2 data sheet.xlsx', temp_data_path)
    except Exception as e:
        print('Error copying data sheet:', e)
        sys.exit(1)
    wb = openpyxl.load_workbook(temp_data_path)

    ws = wb.active

    # Primary reaction codes (single digit 0-5)
    PRIMARY_CODES = {
        '0': 'CO oxidation',
        '1': 'WGS / reverse WGS',
        '2': 'CO2 hydrogenation',
        '3': 'CH4 activation / dry-steam reforming / partial oxidation',
        '4': 'VOC & aromatic oxidation / NOx / three-way catalysis',
        '5': 'H2 activation & general hydrogenation on M/CeO2',
    }

    # Bucket papers by each primary reaction code they belong to
    # A paper with code "1, 2" goes into both bucket '1' and '2'
    buckets = defaultdict(list)

    excluded_count = 0
    for row in ws.iter_rows(min_row=2, values_only=True):
        sno, code_raw, title, year, authors, doi, rxn_class = row
        if not title or not code_raw:
            continue
        code_str = str(code_raw).strip()
        # Extract all digit codes
        codes_found = re.findall(r'\d', code_str)
        if not codes_found:
            continue

        # ── EXCLUSION GATE: drop doped / bimetallic / mixed-support papers ──
        excluded, exc_pattern = is_excluded(title)
        if excluded:
            excluded_count += 1
            continue  # skip this paper entirely

        total_score, breakdown = score_title(title)

        for c in codes_found:
            if c in PRIMARY_CODES:
                buckets[c].append({
                    'sno': sno,
                    'title': title,
                    'year': year,
                    'authors': authors,
                    'doi': doi,
                    'rxn_class': rxn_class or code_str,
                    'score': total_score,
                    'breakdown': breakdown,
                })

    print(f"  [INFO] {excluded_count} papers excluded (doped / bimetallic / mixed-support).")

    # Sort each bucket by score desc, deduplicate by title, take top 5
    results = {}
    for code, papers in buckets.items():
        seen_titles = set()
        unique = []
        for p in sorted(papers, key=lambda x: x['score'], reverse=True):
            if p['title'] not in seen_titles:
                seen_titles.add(p['title'])
                unique.append(p)
        results[code] = unique[:15]

    # ── Print results ────────────────────────────────────────────────────────
    print("=" * 100)
    print("TOP 15 PAPERS PER REACTION CLASS  –  Metal Catalyst Cluster on CeO2 Support")
    print("=" * 100)

    for code in sorted(results.keys()):
        class_name = PRIMARY_CODES[code]
        papers = results[code]
        print(f"\n{'-'*100}")
        print(f"  REACTION CLASS {code}: {class_name}")
        print(f"{'-'*100}")
        if not papers:
            print("  No papers found.")
            continue
        for rank, p in enumerate(papers, 1):
            safe_title = p['title'].encode('utf-8', errors='ignore').decode('utf-8')
            print(f"\n  [{rank}] {safe_title}")
            print(f"      Year    : {p['year']}")
            print(f"      Authors : {p['authors']}")
            print(f"      DOI     : https://doi.org/{p['doi']}" if p['doi'] else f"      DOI     : N/A")
            print(f"      Score   : {p['score']}  (cluster={p['breakdown']['cluster']}, "
                  f"ceria={p['breakdown']['ceria']}, metal={p['breakdown']['metal']}, "
                  f"support={p['breakdown']['support']}, h2tpr={p['breakdown']['h2tpr']})")
    print(f"\n{'='*100}")

    # ── Write to Excel output ─────────────────────────────────────────────────
    out_wb = openpyxl.Workbook()
    out_ws = out_wb.active
    out_ws.title = "Top15 Cluster Papers"

    headers = ['Rank', 'Reaction Class Code', 'Reaction Class Name',
               'Title', 'Year', 'Authors', 'DOI', 'Relevance Score',
               'Cluster Score', 'Ceria Score', 'Metal Score', 'Support Score', 'H2TPR Score']
    out_ws.append(headers)

    # Style header
    from openpyxl.styles import Font, PatternFill, Alignment
    header_fill = PatternFill(start_color="1F3864", end_color="1F3864", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    for cell in out_ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', wrap_text=True)

    # Row colors per class
    class_colors = {
        '0': 'FFF2CC', '1': 'E2EFDA', '2': 'DDEBF7',
        '3': 'FCE4D6', '4': 'EAD1DC', '5': 'D9E1F2',
    }

    for code in sorted(results.keys()):
        for rank, p in enumerate(results[code], 1):
            row_data = [
                rank,
                code,
                PRIMARY_CODES[code],
                p['title'],
                p['year'],
                p['authors'],
                f"https://doi.org/{p['doi']}" if p['doi'] else 'N/A',
                p['score'],
                p['breakdown']['cluster'],
                p['breakdown']['ceria'],
                p['breakdown']['metal'],
                p['breakdown']['support'],
                p['breakdown']['h2tpr'],
            ]
            out_ws.append(row_data)
            fill = PatternFill(start_color=class_colors.get(code, 'FFFFFF'),
                               end_color=class_colors.get(code, 'FFFFFF'),
                               fill_type="solid")
            for cell in out_ws[out_ws.max_row]:
                cell.fill = fill
                cell.alignment = Alignment(wrap_text=True)

    # Auto-width
    col_widths = [6, 8, 45, 80, 6, 30, 50, 8, 8, 8, 8, 8, 8]
    for i, width in enumerate(col_widths, 1):
        out_ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = width

    out_ws.row_dimensions[1].height = 30
    out_wb.save('outputs/Top15_Cluster_Papers_Per_Class.xlsx')
    print("\n✅  Output saved to: outputs/Top15_Cluster_Papers_Per_Class.xlsx")


if __name__ == '__main__':
    main()
