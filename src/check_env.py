import sys
import os
import platform

print("=== Python and System Info ===")
print("Python version:", sys.version)
print("OS:", platform.platform())
print("Processor:", platform.processor())
print("CPU count:", os.cpu_count())

print("\n=== Installed Packages ===")
for pkg in ['pandas', 'numpy', 'openpyxl', 'pypdf', 'pymupdf', 'pdfplumber', 'pdfminer', 'fitz', 'torch', 'transformers', 'llama_cpp', 'ollama', 'requests', 'spacy', 'nltk', 'scikit-learn']:
    try:
        __import__(pkg)
        print(f"  {pkg}: Available")
    except ImportError:
        print(f"  {pkg}: Not available")

# Check if there is any PDF file text we can read
pdf_path = "data/Material for validation and discussion.pdf"
if os.path.exists(pdf_path):
    print(f"\n=== Found PDF: {pdf_path} ===")
    try:
        # Check if fitz (PyMuPDF) is available to read it, or pypdf
        import pypdf
        reader = pypdf.PdfReader(pdf_path)
        print("Number of pages in PDF:", len(reader.pages))
        first_page_text = reader.pages[0].extract_text()
        print("First 500 chars of Page 1:")
        print(first_page_text[:500])
    except Exception as e:
        print("Could not read PDF using pypdf:", e)
        try:
            import fitz
            doc = fitz.open(pdf_path)
            print("Number of pages (fitz):", len(doc))
            print("First 500 chars (fitz):")
            print(doc[0].get_text()[:500])
        except Exception as e2:
            print("Could not read PDF using fitz:", e2)
else:
    print(f"\nPDF {pdf_path} not found.")
