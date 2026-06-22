# Used google colab TPU to use 7B model

import subprocess
import time

# Cell 1: Install zstd, a required dependency for Ollama
!sudo apt-get update && sudo apt-get install -y zstd

# Cell 2: Install Ollama in the cloud environment
!curl -fsSL https://ollama.com/install.sh | sh

# Cell 3: Start the Ollama server in the background
subprocess.Popen(["ollama", "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(5) # Give it a few seconds to initialize

# Cell 4: Pull a much stronger 7B or 8B model
#!ollama pull qwen2.5:7b-instruct -- remove the comments before running the code

import os
import zipfile
import shutil

# Define where you want the PDFs to be extracted
PDF_FOLDER_PATH = "/content/catalysis_papers/"

# Paths to check for your uploaded zip file
possible_zip_paths = ["/papers.zip", "papers.zip", "/content/papers.zip"]
zip_path = None

for path in possible_zip_paths:
    if os.path.exists(path):
        zip_path = path
        break

if zip_path is None:
    raise FileNotFoundError("Could not find 'papers.zip'. Please ensure it is uploaded correctly to your environment.")

# Reset the destination directory for a clean run
if os.path.exists(PDF_FOLDER_PATH):
    shutil.rmtree(PDF_FOLDER_PATH)
os.makedirs(PDF_FOLDER_PATH, exist_ok=True)

print(f"Found zip archive at: {zip_path}")
print("Unzipping papers... please wait.")

# Extract the archive
with zipfile.ZipFile(zip_path, 'r') as zip_ref:
    zip_ref.extractall(PDF_FOLDER_PATH)

# Clean up nested folders if the zip contained a top-level folder
# This ensures all PDFs are sitting directly inside PDF_FOLDER_PATH
for root, dirs, files_list in os.walk(PDF_FOLDER_PATH):
    for file in files_list:
        if file.lower().endswith('.pdf'):
            src = os.path.join(root, file)
            dst = os.path.join(PDF_FOLDER_PATH, file)
            if src != dst:
                shutil.move(src, dst)

# Count total valid PDFs now staged
pdf_files = [f for f in os.listdir(PDF_FOLDER_PATH) if f.lower().endswith('.pdf')]

print("\n--- EXTRACTION COMPLETE ---")
print(f"Successfully staged {len(pdf_files)} PDF files in: '{PDF_FOLDER_PATH}'")

# Install PyMuPDF library to handle PDF processing
!pip install PyMuPDF

import os
import fitz  # PyMuPDF
import re
import json
import pandas as pd
import requests

# Execution Constants
MODEL_NAME = "qwen2.5:7b-instruct"
OLLAMA_URL = "http://localhost:11434/api/generate"

def extract_dense_catalysis_context(pdf_path):
    """
    Opens a PDF, extracts text, and keeps only paragraphs that match core triggers.
    This saves valuable context window space and speeds up execution.
    """
    try:
        doc = fitz.open(pdf_path)
        text_chunks = []
        
        # High-relevance operational keywords
        keywords = ["xps", "tpr", "reducibility", "oxygen vacancy", "oxygen vacancies", 
                    "ce3+", "ce4+", "tof", "turnover frequency", "dispersion", "reaction rate"]
        
        for page in doc:
            paragraphs = page.get_text().split('\n\n')
            for para in paragraphs:
                cleaned_para = re.sub(r'\s+', ' ', para).strip()
                # If paragraph contains any key terms and isn't boilerplate metadata
                if any(kw in cleaned_para.lower() for kw in keywords) and len(cleaned_para) > 60:
                    text_chunks.append(cleaned_para)
                    
        doc.close()
        # Join the text up to an optimized window (~6000 words maximum)
        return "\n---\n".join(text_chunks[:25])
    except Exception as e:
        print(f"Error reading file {os.path.basename(pdf_path)}: {e}")
        return ""

def query_llm_for_metrics(text_context, file_name):
    """
    Passes extracted text context to the local Ollama instance 
    and strictly requests a clean JSON structured output using an enhanced domain-specific prompt.
    """
    if not text_context:
        return None

    prompt = f"""
    You are an expert materials scientist and domain-specific AI assistant specializing in heterogeneous catalysis, specifically metal cluster catalysts supported on ceria (CeO2).
    Your task is to analyze the technical text snippets below extracted from a single research paper and determine the presence of oxygen vacancy data and Turnover Frequency (TOF) metrics.

    --- BOUNDARY CONDITIONS & CRITERIA ---
    1. OXYGEN VACANCIES & REDUCIBILITY:
       - Confirm if there is direct experimental characterization proving the presence, concentrations, or formation of oxygen vacancies or enhanced support reducibility.
       - Scan explicitly for:
         * XPS: Ce 3d core levels detailing Ce3+ atomic concentrations, Ce3+/Ce4+ ratios, or specific peak assignments (v', v0, u', u0).
         * H2-TPR: Reduction profiles showing low-temperature shifting or reduction peak area changes.
         * Raman: Defect-induced modes (D-band) around 550-650 cm-1, or shifting/broadening of the characteristic F2g symmetric stretching mode (~460 cm-1).
         * EPR: Clear signals around g \u2248 2.0 indicative of unpaired electrons trapped in oxygen vacancies.

    2. TURNOVER FREQUENCY (TOF):
       - DIRECT TOF: Check if precise TOF values are explicitly stated (reported in units like s^-1, min^-1, or h^-1 under given temperatures).
       - CALCULABLE TOF: To determine if TOF can be calculated from the data, you must enforce the TWO-COMPONENT RULE. TOF is only calculable if the text explicitly provides BOTH components of this pair:
         * Component A (Kinetic Information): Explicit reaction rates (e.g., mol_product * g_cat^-1 * s^-1), specific catalytic activities, or conversion data tied explicitly to specific flow rates/space velocities.
         * Component B (Active Sites Information): Quantifiable metal dispersion values (%), surface active site densities, average cluster/nanoparticle sizes derived from TEM/HAADF-STEM, or chemisorption data (CO/H2 uptake values) alongside total metal loading weight percentages.

    --- DATA CONTEXT ---
    Paper Filename: {file_name}
    Snippets:
    \"\"\"{text_context}\"\"\"
    
    --- OUTPUT FORMAT ---
    Provide your response STRICTLY as a raw JSON object matching the schema below. Do not output any markdown code blocks (no backticks), no preamble, and no commentary:
    {{
        "oxygen_vacancy_info_present": true/false,
        "characterization_methods_found": [],
        "vacancy_evidence_details": "Specify explicit values, peaks, ratios, or temperatures found. If none, state 'None'.",
        "direct_tof_given": true/false,
        "direct_tof_values": "List extracted TOF values and their operating temperatures if given. If none, state 'None'.",
        "tof_calculable_from_data": true/false,
        "kinetic_parameters_extracted": [],
        "justification_for_calculability": "Provide a definitive, technical sentence explaining why TOF is or is not calculable based strictly on the presence or absence of both Component A and Component B."
    }}
    """
    
    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False,
        "format": "json", # Forces Ollama to strictly enforce JSON validation
        "options": {
            "temperature": 0.0 # Swapped to absolute zero for maximum factual precision and reproducibility
        }
    }
    
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=90)
        return json.loads(response.json()['response'])
    except Exception as e:
        print(f"Error communicating with LLM for {file_name}: {e}")
        return None

# --- Main Processing Loop ---
all_results = []
pdf_files = [f for f in os.listdir(PDF_FOLDER_PATH) if f.endswith('.pdf')]

print(f"🚀 Starting processing on {len(pdf_files)} papers...")

for index, file_name in enumerate(pdf_files, 1):
    print(f" [{index}/{len(pdf_files)}] Processing: {file_name}...")
    full_path = os.path.join(PDF_FOLDER_PATH, file_name)
    
    # 1. Harvest target text
    extracted_text = extract_dense_catalysis_context(full_path)
    
    if not extracted_text:
        print(f" \u26a0\ufe0f Skipping {file_name}: No relevant catalyst keywords discovered.")
        continue
        
    # 2. Analyze using the 7B Model
    analysis = query_llm_for_metrics(extracted_text, file_name)
    
    if analysis:
        # Append metadata to results dictionary
        analysis["file_name"] = file_name
        all_results.append(analysis)
        print(f" \u2705 Successfully parsed data for {file_name}")
    else:
        print(f" \u274c Failed to compile analysis for {file_name}")

# 3. Create DataFrame and Export Data
if all_results:
    df = pd.DataFrame(all_results)
    
    # Organize columns logically to reflect the detailed schema
    columns_order = [
        "file_name", 
        "oxygen_vacancy_info_present", 
        "characterization_methods_found", 
        "vacancy_evidence_details",
        "direct_tof_given", 
        "direct_tof_values",
        "tof_calculable_from_data", 
        "kinetic_parameters_extracted",
        "justification_for_calculability"
    ]
    df = df[columns_order]
    
    # Save the output file to your local staging directory
    output_csv_path = os.path.join(PDF_FOLDER_PATH, "catalysis_workflow_results.csv")
    df.to_csv(output_csv_path, index=False)
    
    print("\n--- PROCESSING COMPLETION SUMMARY ---")
    print(f"\ud83c\udf89 Process completed! Structured analysis saved to: {output_csv_path}")
    display(df.head()) # View results inside the notebook
else:
    print("\n\u274c Pipeline finished, but no valid data could be compiled.")