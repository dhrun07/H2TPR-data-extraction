import os
import json
import re
import openpyxl
import requests
import time
import fitz # PyMuPDF

def reconstruct_abstract(abstract_inverted_index):
    if not abstract_inverted_index:
        return ""
    words = []
    for word, positions in abstract_inverted_index.items():
        for pos in positions:
            words.append((pos, word))
    words.sort()
    return " ".join([w[1] for w in words])

def clean_doi(doi_str):
    if not doi_str:
        return ""
    return re.sub(r'^https?://(dx\.)?doi\.org/', '', str(doi_str).strip())

def fetch_abstract_from_openalex(doi):
    if not doi:
        return ""
    url = f"https://api.openalex.org/works/https://doi.org/{doi}"
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            idx = data.get("abstract_inverted_index")
            return reconstruct_abstract(idx)
    except Exception as e:
        print(f"  [OpenAlex Abstract Error] {e}")
    return ""

def extract_pdf_text(pdf_path):
    try:
        doc = fitz.open(pdf_path)
        text = ""
        for page in doc:
            text += page.get_text() + "\n"
        return text
    except Exception as e:
        print(f"  [PDF Extract Error] {e}")
        return ""

def chunk_text(text, chunk_size=800, overlap=200):
    text = re.sub(r'\s+', ' ', text).strip()
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += (chunk_size - overlap)
    return chunks

def main():
    excel_file = "outputs/Top5_Cluster_Papers_Per_Class.xlsx"
    papers_dir = "outputs/papers"
    output_dir = "outputs/extracted_text"
    os.makedirs(output_dir, exist_ok=True)
    
    wb = openpyxl.load_workbook(excel_file, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    headers = rows[0]
    
    class_idx = headers.index('Reaction Class Code')
    rank_idx = headers.index('Rank')
    title_idx = headers.index('Title')
    doi_idx = headers.index('DOI')
    authors_idx = headers.index('Authors')
    year_idx = headers.index('Year')
    
    print("=== Starting Text Extraction & Chunking Phase ===")
    
    for row in rows[1:]:
        c = str(row[class_idx]).strip()
        r = row[rank_idx]
        title = row[title_idx]
        doi_url = row[doi_idx]
        doi = clean_doi(doi_url)
        
        authors_str = str(row[authors_idx]).strip()
        match = re.match(r'^([a-zA-Z\s\-]+)', authors_str)
        author_lastname = "Author"
        if match:
            author_lastname = re.sub(r'[^a-zA-Z]', '', match.group(1).split()[0])
            
        year = str(row[year_idx]).strip()
        pdf_filename = f"Class{c}_Rank{r}_{author_lastname}_{year}.pdf"
        pdf_path = os.path.join(papers_dir, pdf_filename)
        
        out_filename = f"Class{c}_Rank{r}.json"
        out_path = os.path.join(output_dir, out_filename)
        
        if os.path.exists(out_path):
            print(f"  [Skipped] Already extracted: {out_filename}")
            continue
            
        print(f"\nProcessing [{c}][{r}]: {title[:50]}...")
        
        text = ""
        source = ""
        if os.path.exists(pdf_path):
            print(f"  Found PDF locally. Extracting text...")
            text = extract_pdf_text(pdf_path)
            source = "PDF"
        
        if not text and doi:
            print(f"  No PDF found. Fetching abstract from OpenAlex...")
            text = fetch_abstract_from_openalex(doi)
            source = "Abstract"
            time.sleep(1)
            
        if not text:
            print("  [Warning] Could not extract any text (No PDF and No Abstract).")
            chunks = []
        else:
            chunks = chunk_text(text)
            print(f"  Extracted {len(chunks)} chunks from {source}.")
            
        data = {
            "class": c,
            "rank": r,
            "title": title,
            "doi": doi_url,
            "source": source,
            "chunks": chunks
        }
        
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
            
    print("\n=== Text Extraction Complete ===")

if __name__ == '__main__':
    main()
