import os
import json
import torch
import glob
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline
from sentence_transformers import SentenceTransformer, util

# Configuration
EXTRACTED_DIR = "outputs/extracted_text"
OUTPUT_DIR = "outputs/analysis_results"
MODEL_ID = "Qwen/Qwen2.5-1.5B-Instruct"
EMBED_MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"

# Prompts
QUERIES = [
    "XPS TPR X-ray photoelectron spectroscopy temperature programmed reduction oxygen vacancy formation metal support interaction ceria",
    "turnover frequency TOF catalytic activity normalization conversion catalyst mass active sites calculation"
]

def load_models():
    print("Loading embedding model...")
    embedder = SentenceTransformer(EMBED_MODEL_ID)
    
    print("Loading LLM...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
    try:
        print("Attempting to load model in 4-bit mode...")
        model = AutoModelForCausalLM.from_pretrained(
            MODEL_ID,
            device_map="auto",
            torch_dtype=torch.float16,
            load_in_4bit=True
        )
    except Exception as e:
        print(f"Failed to load in 4-bit ({e}). Falling back to standard fp16...")
        model = AutoModelForCausalLM.from_pretrained(
            MODEL_ID,
            device_map="auto",
            torch_dtype=torch.float16
        )
    
    pipe = pipeline("text-generation", model=model, tokenizer=tokenizer)
    return embedder, pipe

def get_relevant_chunks(embedder, chunks, top_k=5):
    if not chunks:
        return []
    
    # Embed chunks
    chunk_embeddings = embedder.encode(chunks, convert_to_tensor=True)
    query_embeddings = embedder.encode(QUERIES, convert_to_tensor=True)
    
    # Compute cosine similarities for all queries
    cos_scores = util.cos_sim(query_embeddings, chunk_embeddings)
    
    # We want top_k unique chunks across all queries
    best_indices = set()
    for i in range(len(QUERIES)):
        scores = cos_scores[i]
        top_results = torch.topk(scores, k=min(top_k, len(chunks)))
        for idx in top_results.indices:
            best_indices.add(idx.item())
            
    return [chunks[i] for i in best_indices]

def run_extraction(pipe, title, relevant_chunks):
    system_message = (
        "You are an expert materials science researcher. "
        "Your task is to analyze excerpts from a research paper and extract specific information about "
        "ceria-supported metal cluster catalysts. Output ONLY valid JSON."
    )
    
    context = "\n\n---\n\n".join(relevant_chunks)
    
    prompt = f"""Paper Title: {title}

Excerpts:
{context}

Analyze the excerpts and answer the following questions:
1. Is there data or evidence for oxygen vacancy formation or reducibility (such as XPS or H2-TPR data) for the catalyst containing metal clusters on a ceria support?
2. Is the TOF (Turnover Frequency) explicitly given, or is there sufficient data (e.g., conversion rates, catalyst mass, number of active sites) available to calculate it?

Provide the output strictly in the following JSON format without any markdown wrappers or additional text:
{{
  "reducibility_data": {{
    "present": true or false,
    "evidence": "brief string explaining what data is present or why it's missing"
  }},
  "tof_data": {{
    "present": true or false,
    "evidence": "brief string explaining what data is present or why it's missing"
  }}
}}"""

    messages = [
        {"role": "system", "content": system_message},
        {"role": "user", "content": prompt}
    ]
    
    out = pipe(messages, max_new_tokens=512, do_sample=False, temperature=0.0)
    # Get only the newly generated text by looking at the last message in the output
    response_text = out[0]['generated_text'][-1]['content'].strip()
    
    # Clean up json output
    response_text = response_text.replace("```json", "").replace("```", "").strip()
    
    try:
        result_json = json.loads(response_text)
        return result_json
    except json.JSONDecodeError:
        print(f"  [Warning] Failed to parse JSON. Raw output: {response_text}")
        return {
            "error": "Failed to parse JSON",
            "raw_output": response_text
        }

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print("=== Starting Local RAG Pipeline ===")
    
    json_files = glob.glob(os.path.join(EXTRACTED_DIR, "*.json"))
    if not json_files:
        print("No extracted text files found in", EXTRACTED_DIR)
        return
        
    embedder, pipe = load_models()
    
    for jf in json_files:
        filename = os.path.basename(jf)
        out_path = os.path.join(OUTPUT_DIR, filename)
        
        if os.path.exists(out_path):
            print(f"  [Skipped] Already analyzed: {filename}")
            continue
            
        print(f"\nAnalyzing {filename}...")
        with open(jf, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        chunks = data.get("chunks", [])
        title = data.get("title", "Unknown Title")
        
        if not chunks:
            print("  No text chunks available.")
            analysis_result = {
                "error": "No text chunks available to analyze."
            }
        else:
            relevant_chunks = get_relevant_chunks(embedder, chunks, top_k=4)
            print(f"  Found {len(relevant_chunks)} relevant chunks. Running LLM extraction...")
            analysis_result = run_extraction(pipe, title, relevant_chunks)
            
        # Merge with original metadata
        final_result = {**data, "analysis": analysis_result}
        # Remove raw chunks from output to save space
        final_result.pop("chunks", None)
        
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(final_result, f, indent=2)
            
    print("\n=== Analysis Complete ===")

if __name__ == '__main__':
    main()
