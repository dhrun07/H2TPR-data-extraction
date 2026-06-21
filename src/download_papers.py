import os
import re
import requests
import openpyxl
import time

def clean_doi(doi_str):
    if not doi_str:
        return ""
    doi_str = str(doi_str).strip()
    # Remove http:// or https:// and domain name
    doi_str = re.sub(r'^https?://(dx\.)?doi\.org/', '', doi_str)
    return doi_str

def get_first_author_lastname(authors_str):
    if not authors_str:
        return "Unknown"
    # Scopus authors are often "Surname F." or "Surname, F.N." or "First Last"
    # We take the first word of the author field and strip non-alpha characters
    authors_str = str(authors_str).strip()
    match = re.match(r'^([a-zA-Z\s\-]+)', authors_str)
    if match:
        name = match.group(1).split()[0]
        # Clean any punctuation
        name = re.sub(r'[^a-zA-Z]', '', name)
        return name
    return "Author"

def fetch_openalex_pdf_url(doi):
    if not doi:
        return None
    url = f"https://api.openalex.org/works/https://doi.org/{doi}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) (mailto:dharunanand@gmail.com)"
    }
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            oa_loc = data.get("best_oa_location")
            if oa_loc and isinstance(oa_loc, dict):
                pdf_url = oa_loc.get("pdf_url")
                if pdf_url:
                    return pdf_url
            # Fallback: check other locations
            locations = data.get("locations", [])
            for loc in locations:
                if loc and isinstance(loc, dict) and loc.get("is_oa"):
                    pdf_url = loc.get("pdf_url")
                    if pdf_url:
                        return pdf_url
    except Exception as e:
        print(f"  [OpenAlex Error] {doi}: {e}")
    return None

def fetch_europepmc_pdf_url(doi):
    if not doi:
        return None
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=DOI:{doi}&format=json"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            results = data.get("resultList", {}).get("result", [])
            if results:
                res = results[0]
                pmcid = res.get("pmcid")
                if pmcid:
                    return f"https://europepmc.org/backend/ptpmcrender.fcgi?accid={pmcid}&blobtype=pdf"
    except Exception as e:
        print(f"  [EuropePMC Error] {doi}: {e}")
    return None

def download_pdf(url, dest_path):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    try:
        response = requests.get(url, headers=headers, timeout=20, stream=True)
        if response.status_code == 200:
            with open(dest_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            # Verify file is not empty or HTML
            if os.path.exists(dest_path) and os.path.getsize(dest_path) > 5000:
                # Basic check for PDF magic bytes
                with open(dest_path, 'rb') as f:
                    header = f.read(4)
                    if header == b'%PDF':
                        return True
                # If not PDF, remove it
                os.remove(dest_path)
                print(f"  [Check Failed] Downloaded file was not a valid PDF: {url}")
    except Exception as e:
        print(f"  [Download Error] {url}: {e}")
    if os.path.exists(dest_path):
        os.remove(dest_path)
    return False

def main():
    excel_file = "outputs/Top5_Cluster_Papers_Per_Class.xlsx"
    papers_dir = "outputs/papers"
    os.makedirs(papers_dir, exist_ok=True)
    
    if not os.path.exists(excel_file):
        print(f"Excel file {excel_file} not found!")
        return
        
    wb = openpyxl.load_workbook(excel_file, data_only=True)
    ws = wb.active
    
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        print("Empty sheet")
        return
        
    headers = rows[0]
    
    try:
        class_code_idx = headers.index('Reaction Class Code')
        title_idx = headers.index('Title')
        authors_idx = headers.index('Authors')
        doi_idx = headers.index('DOI')
        rank_idx = headers.index('Rank')
        year_idx = headers.index('Year')
    except ValueError as e:
        print(f"Error finding required columns in headers {headers}: {e}")
        return

    manual_downloads = []
    downloaded_count = 0
    skipped_count = 0
    
    print("=== Starting PDF Acquisition Phase ===")
    for row in rows[1:]:
        rank = row[rank_idx]
        class_code = str(row[class_code_idx]).strip()
        title = row[title_idx]
        authors = row[authors_idx]
        doi_url = row[doi_idx]
        year = str(row[year_idx]).strip()
        
        doi = clean_doi(doi_url)
        author_lastname = get_first_author_lastname(authors)
        
        # Clean title for filename (alphanumeric and underscores, max 30 chars)
        clean_title = re.sub(r'[^a-zA-Z0-9]', '_', title)[:30].strip('_')
        
        filename = f"Class{class_code}_Rank{rank}_{author_lastname}_{year}.pdf"
        dest_path = os.path.join(papers_dir, filename)
        
        print(f"\nProcessing [{class_code}][{rank}]: {title[:50]}...")
        
        if os.path.exists(dest_path):
            print(f"  [Skipped] Already exists: {filename}")
            skipped_count += 1
            continue
            
        if not doi:
            print("  [Error] No DOI available.")
            manual_downloads.append((class_code, rank, title, "N/A", "No DOI in sheet"))
            continue
            
        # Try OpenAlex first
        print(f"  Querying OpenAlex for DOI: {doi}")
        pdf_url = fetch_openalex_pdf_url(doi)
        
        # Try EuropePMC as fallback
        if not pdf_url:
            print(f"  Querying EuropePMC as fallback...")
            pdf_url = fetch_europepmc_pdf_url(doi)
            
        if pdf_url:
            print(f"  Open Access URL found: {pdf_url}")
            print(f"  Downloading PDF...")
            success = download_pdf(pdf_url, dest_path)
            if success:
                print(f"  [Success] Saved to {dest_path}")
                downloaded_count += 1
            else:
                print(f"  [Failed] Download failed or file was invalid.")
                manual_downloads.append((class_code, rank, title, doi_url, filename))
        else:
            print(f"  [Closed Access] No open access PDF URL found.")
            manual_downloads.append((class_code, rank, title, doi_url, filename))
            
        time.sleep(1) # Be polite to APIs
        
    print("\n=== Acquisition Phase Summary ===")
    print(f"Successfully downloaded: {downloaded_count} papers")
    print(f"Skipped (already exists): {skipped_count} papers")
    print(f"Failed / Manual action required: {len(manual_downloads)} papers")
    
    with open("outputs/manual_downloads_needed.txt", "w", encoding="utf-8") as f:
        f.write("=== Manual Downloads Needed ===\n")
        f.write("Download these PDFs manually (e.g. via institutional access) and save them to the 'papers/' folder.\n")
        f.write("Name the files EXACTLY as shown in the 'Target Filename' column.\n\n")
        
        f.write(f"{'Class':<6} | {'Rank':<4} | {'Target Filename':<35} | {'DOI':<50} | {'Title':<60}\n")
        f.write("-" * 170 + "\n")
        
        for c, r, t, doi_val, fname in manual_downloads:
            f.write(f"{c:<6} | {r:<4} | {fname:<35} | {doi_val:<50} | {t[:57]}...\n")
            
    print("Written manual download list to outputs/manual_downloads_needed.txt")

if __name__ == '__main__':
    main()
