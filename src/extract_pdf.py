import fitz  # PyMuPDF

def extract_pdf_to_txt(pdf_path, txt_path):
    print(f"Opening {pdf_path}...")
    doc = fitz.open(pdf_path)
    print(f"Total pages: {len(doc)}")
    
    with open(txt_path, 'w', encoding='utf-8') as f:
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text()
            f.write(f"--- PAGE {page_num + 1} ---\n")
            f.write(text)
            f.write("\n\n")
    print(f"Extraction completed. Saved to {txt_path}")

extract_pdf_to_txt("data/Material for validation and discussion.pdf", "outputs/pdf_text.txt")
