import os
import time
import requests

# 1. Your complete list of 87 DOIs
doi_list = [
    "10.1039/d5ta08438e", "10.1016/j.apsusc.2025.164228", "10.1016/j.cej.2026.176635",
    "10.1016/j.apenergy.2026.127837", "10.1016/j.cej.2026.173426", "10.1016/j.energy.2026.140544",
    "10.1016/j.apcatb.2025.125672", "10.1016/j.apcatb.2026.126623", "10.1002/smll.73440",
    "10.1016/j.ijhydene.2026.154301", "10.1007/s11244-025-02102-2", "10.1021/acs.inorgchem.5c01381",
    "10.1038/s41467-025-64243-y", "10.1039/d5cy00025d", "10.1016/j.apcatb.2025.125715",
    "10.1021/acsanm.5c01769", "10.1016/j.jes.2024.05.002", "10.1016/j.jechem.2026.05.011",
    "10.1016/j.colsurfa.2026.139610", "10.1021/acscatal.5c08537", "10.1002/cctc.202500204",
    "10.1002/cctc.202500339", "10.1021/acscatal.5c08747", "10.1002/cctc.202500616",
    "10.1016/j.cep.2026.110753", "10.1016/j.apcatb.2025.126345", "10.1016/j.progsolidstchem.2025.100520",
    "10.1038/s41467-025-64140-4", "10.1002/smm2.70073", "10.3390/membranes16010034",
    "10.1016/j.scenv.2025.100243", "10.1016/j.jobab.2026.100253", "10.20517/cs.2025.70",
    "10.1021/acssuschemeng.5c07511", "10.1016/j.apcatb.2025.125548", "10.1016/j.ijhydene.2026.153729",
    "10.1016/j.jece.2025.119293", "10.1016/j.cej.2025.165187", "10.1016/j.jes.2024.07.021",
    "10.1016/j.cej.2026.176671", "10.1007/s40843-025-3890-6", "10.1021/acscatal.5c07002",
    "10.1016/j.joei.2026.102512", "10.1002/cssc.202502450", "10.1021/acscatal.5c08109",
    "10.1016/j.jcis.2026.139935", "10.1016/S1003-6326(25)67029-4", "10.1016/j.colsurfa.2025.137072",
    "10.26599/NR.2025.94907518", "10.1039/d5cy01612f", "10.1038/s41467-025-62726-6",
    "10.1002/cctc.202501107", "10.1016/j.colsurfa.2025.139188", "10.1016/j.cej.2026.174636",
    "10.1016/j.cej.2025.163859", "10.1016/j.cej.2026.176471", "10.1016/j.fuel.2025.136994",
    "10.1016/j.cattod.2025.115443", "10.1002/anie.202511913", "10.1002/adma.202510593",
    "10.1016/j.apcata.2025.120486", "10.1016/j.fuel.2025.138038", "10.1021/acsami.5c23689",
    "10.1016/j.cej.2026.177351", "10.1016/j.jallcom.2025.182756", "10.1016/j.apsusc.2025.163032",
    "10.1021/acscatal.6c00809", "10.1016/j.apcatb.2024.124877", "10.3390/catal15111028",
    "10.1002/chem.71123", "10.1002/adfm.202420161", "10.1021/acscatal.6c00375",
    "10.1016/j.apcata.2026.120957", "10.30919/es1735", "10.1016/j.mcat.2025.115615",
    "10.1039/d6gc00981f", "10.1016/j.seppur.2026.137865", "10.1021/jacsau.6c00158",
    "10.1016/j.apcatb.2025.126283", "10.1016/j.apsusc.2026.166818", "10.1016/j.psep.2026.108744",
    "10.1039/d5cy00216h", "10.1016/j.apcatb.2025.125029", "10.1016/j.cej.2025.169014",
    "10.1021/acscatal.6c00400", "10.1016/j.cej.2025.170999", "10.1016/j.cej.2025.170231"
]

# 2. Setup Configuration
EMAIL = "dharunanand2006@gmail.com"        # Required by Unpaywall
ELSEVIER_API_KEY = "f7b7be23a23a7bc8d3afaff73d65d596" # Put your Scopus/Elsevier API key here if you have one
OUTPUT_DIR = "data/papers"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def download_via_unpaywall(doi):
    """Attempts to find an open access version of the PDF."""
    url = f"https://api.unpaywall.org/v2/{doi}?email={EMAIL}"
    try:
        res = requests.get(url, timeout=10)
        if res.status_code == 200:
            data = res.json()
            best_location = data.get("best_oa_location")
            if best_location and best_location.get("url_for_pdf"):
                return best_location["url_for_pdf"]
    except Exception:
        pass
    return None

def download_via_elsevier(doi):
    """Fallback mechanism for paywalled Elsevier papers (requires campus network/VPN)."""
    if not ELSEVIER_API_KEY or ELSEVIER_API_KEY == "YOUR_API_KEY_HERE":
        return None
    
    url = f"https://api.elsevier.com/content/article/doi/{doi}"
    headers = {
        "X-ELS-APIKey": ELSEVIER_API_KEY,
        "Accept": "application/pdf"
    }
    try:
        res = requests.get(url, headers=headers, timeout=15)
        if res.status_code == 200 and b"%PDF" in res.content[:4]:
            return res.content
    except Exception:
        pass
    return None

# 3. Main Loop Execution
print(f"Beginning batch download of {len(doi_list)} items...")

failed_dois = []

for idx, doi in enumerate(doi_list, 1):
    doi = doi.strip()
    safe_name = doi.replace("/", "_") + ".pdf"
    file_path = os.path.join(OUTPUT_DIR, safe_name)
    
    if os.path.exists(file_path):
        print(f"[{idx}/{len(doi_list)}] Skipped (Already downloaded): {doi}")
        continue
        
    print(f"[{idx}/{len(doi_list)}] Processing: {doi}")
    downloaded = False
    
    # Strategy 1: Check Unpaywall Open Access
    pdf_url = download_via_unpaywall(doi)
    if pdf_url:
        try:
            pdf_res = requests.get(pdf_url, timeout=15)
            if pdf_res.status_code == 200:
                with open(file_path, "wb") as f:
                    f.write(pdf_res.content)
                print(" -> Success via Unpaywall (Open Access)")
                downloaded = True
        except Exception as e:
            print(f" -> Unpaywall stream failed: {e}")
            
    # Strategy 2: If Elsevier, attempt direct institutional fallback download
    if not downloaded and "10.1016" in doi:
        print(" -> Paywalled on Unpaywall. Attempting ScienceDirect Institutional API fallback...")
        pdf_content = download_via_elsevier(doi)
        if pdf_content:
            with open(file_path, "wb") as f:
                f.write(pdf_content)
            print(" -> Success via ScienceDirect Institutional API")
            downloaded = True

    if not downloaded:
        print(" -> [!] Failed: Paper is paywalled or restricted.")
        failed_dois.append(doi)
        
    # Politeness delay to prevent getting IP blocked
    time.sleep(1.5)

# 4. Summary Report
print("\n" + "="*40)
print(f"Process Complete. Total Saved: {len(doi_list) - len(failed_dois)}/{len(doi_list)}")
if failed_dois:
    print(f"\nThe following {len(failed_dois)} DOIs require manual proxy downloading or university browser access:")
    for f_doi in failed_dois:
        print(f" - https://doi.org/{f_doi}")