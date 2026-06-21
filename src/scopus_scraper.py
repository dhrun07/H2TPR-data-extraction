"""
Scopus Scraper for Ceria (CeO2) Catalysts Papers
------------------------------------------------
This script queries the Scopus Search API for papers regarding metal 
catalysts with a ceria support (M/CeO2) and classifies them into 
specific reaction classes based on keywords.

It appends the results to an existing Excel file without overwriting
existing data.
"""

import os
import requests
import pandas as pd
from openpyxl import load_workbook
import time
import re

# ==========================================
# Configuration
# ==========================================
# IMPORTANT: Provide your Scopus API Key here or as an environment variable
API_KEY = os.environ.get('SCOPUS_API_KEY', 'f7b7be23a23a7bc8d3afaff73d65d596')
INST_TOKEN = os.environ.get('SCOPUS_INST_TOKEN', '') # Optional Institutional Token

EXCEL_FILE = 'data/M-CeO2 data sheet.xlsx'

# Fetch parameters
MAX_RESULTS = 1000  # Limit for testing/demonstration, increase as needed (up to 5000 max typically)
RESULTS_PER_PAGE = 25

# ==========================================
# Reaction Classes and Keywords for Classification (Mapping to Excel Codes)
# ==========================================
REACTION_CODES = {
    0: {
        "name": "CO oxidation",
        "keywords": [
            "co oxidation", "carbon monoxide oxidation", "prox", "preferential oxidation",
            "co preferential oxidation", "co/no conversion", "co and h2 oxidation",
            "co purification", "low-temperature co oxidation", "h2 purification",
            "co in h2", "co removal", "co conversion", "reactivity of co",
            "co with different lattice", "promoting oxidation of high concentration co",
            "total oxidation of propane"
        ]
    },
    1: {
        "name": "WGS/ reverse WGS",
        "keywords": [
            "water-gas shift", "water gas shift", "wgs", "reverse water-gas shift", "rwgs",
            "reverse water gas shift", "water-gas-shift", "waste-to-hydrogen",
            "water–gas shift", "water−gas shift", "reverse water–gas shift",
            "water-shift reaction"
        ]
    },
    2: {
        "name": "CO2 hydrogenation",
        "keywords": [
            "co2 hydrogenation", "carbon dioxide hydrogenation", "methanation",
            "co2 methanation", "carbon dioxide methanation", "co2 upgrading",
            "carbon dioxide upgrading", "fischer-tropsch", "syngas",
            "co2 reduction", "carbon dioxide reduction", "co2-to-methanol",
            "co2 to methanol", "methanol synthesis", "co2 conversion", "co2 utilization",
            "co2 electroreduction", "co2 thermocatalytic reduction", "co2-to-co",
            "co2 to co", "co2 to olefin", "olefin from co2",
            "co2utilization", "co2reduction", "carbon dioxide catalytic conversion",
            "co2 activation", "carbon dioxide activation", "co2 capture",
            "carbon dioxide splitting", "co2 and h2o", "co-electrolysis",
            "co2hydrogenation", "conversion of co2", "co2-to-methanol",
            "co2 hydrogenative", "photothermal co2"
        ]
    },
    3: {
        "name": "CH4 activation, dry/steam reforming, partial oxidation",
        "keywords": [
            "ch4 activation", "methane activation", "dry reforming", "steam reforming",
            "partial oxidation", "reforming", "methane", "ch4", "autothermal reforming",
            "drm", "dry reforming of methane", "srm", "steam reforming of methane",
            "oxidative coupling", "methane combustion", "natural gas",
            "pyrolysis volatiles", "non-oxidative", "msr reaction",
            "ethane and co2", "ethylene production from methane"
        ]
    },
    4: {
        "name": "VOC/ aromatic oxidation, general selective oxidation, NOx and three way catalysis",
        "keywords": [
            "voc", "volatile organic compound", "aromatic oxidation", "selective oxidation",
            "nox", "three-way catalys", "twc", "combustion", "abatement", "styrene oxidation",
            "toluene", "benzene", "chlorobenzene", "ketone", "acetone", "formaldehyde",
            "propane oxidation", "ethanol oxidation", "benzyl alcohol", "alcohol oxidation",
            "glycerol oxidation", "glycerol", "acrylic acid", "scr", "nh3-scr",
            "selective catalytic reduction", "soot", "no oxidation", "no reduction",
            "plasma-catalytic", "plasma catalytic", "decomposition of", "catalytic oxidation",
            "butyl acetate", "xylene", "m-xylene", "o-xylene", "p-xylene", "propylene oxidation",
            "methyl mercaptan", "ch3sh", "trimethylamine", "trichloroethylene", "n2o",
            "n2o decomposition", "nh3-sco", "ammonia oxidation", "air pollutant",
            "exhaust", "emission", "diesel emission", "exhaust purification", "doc",
            "catalytic converter", "three-way", "vanillyl alcohol", "alkene oxidation",
            "cyclohexane oxidation", "furfural oxidation", "benzazole", "nitroarene",
            "nitro compound", "acetonitrile", "waste gas", "air purification", "oxidation catalyst",
            "nitrogen oxide", "no removal", "nsr", "denitration", "denitrification",
            "multi-pollutant", "pollutant control", "waste-gas purification", "waste gas purification",
            "industrial waste-gas", "dimethyl carbonate oxidation", "ketonisation", "acetic acid",
            "lactic acid", "formic acid production", "btex", "pm2.5",
            "oxygen reduction", "oxygen removal", "olefin-rich", "oxygen vacancy-mediated",
            "alkene oxidation", "bhmf oxidation", "fdca", "vanillin", "furan",
            "muconate", "deoxydehydration", "aquathermolysis", "heavy oil"
        ]
    },
    5: {
        "name": "H2 activation and general hydrogenation on M/CeO2",
        "keywords": [
            "h2 activation", "hydrogen activation", "hydrogenation", "hydrogen production",
            "h2 production", "hydrogen evolution", "h2 evolution", "electrocatalytic",
            "electrochemical", "ammonia production", "ammonia synthesis",
            "hydrogenolysis", "hydrodeoxygenation", "hydroconversion", "hydrodebromination",
            "furfural hydro", "lignin hydrogenation", "sugar hydrogenation",
            "furfural to", "furfural conversion", "pentanediol", "propanediol",
            "hydrogen storage", "mgh2", "hydrogen spillover", "nitrate reduction",
            "nitrate-to-ammonia", "electroreduction", "nitrate electroreduction",
            "formic acid oxidation", "formate electrooxidation", "plastic hydrogenolysis",
            "plastic upcycling", "biomass valorization", "lignin oil",
            "cyclohexanol", "glycols", "polyol hydrogenation", "cellulose hydrogenation",
            "nitrophenol", "nitroarene reduction", "nitrate-to-ammonia", "chlorate reduction",
            "p-nitrophenol", "amino acid electrosynthesis", "electrosynthesis",
            "lignin-derived", "glucose hydrogenation", "furfural diethanol",
            "substitute natural gas", "hydrogen enriched"
        ]
    }
}

def build_search_query():
    """Builds the Scopus search query string."""
    # Base query for catalyst and ceria
    catalyst_query = 'TITLE-ABS-KEY(("CeO2" OR "ceria" OR "cerium oxide") AND ("catalyst*" OR "support*"))'
    
    # OR query for all reaction keywords
    reaction_queries = []
    for code, data in REACTION_CODES.items():
        for keyword in data["keywords"]:
            reaction_queries.append(f'"{keyword}"')
            
    reaction_query = 'TITLE-ABS-KEY(' + ' OR '.join(reaction_queries) + ')'
    
    return f"({catalyst_query}) AND ({reaction_query})"

def classify_reaction(title, abstract):
    """Classifies the paper and returns the reaction class name and code based on keywords."""
    text = (str(title) + " " + str(abstract)).lower()
    
    matched_codes = []
    matched_names = []
    for code, data in REACTION_CODES.items():
        for keyword in data["keywords"]:
            # Simple keyword matching. 
            if keyword.lower() in text:
                if str(code) not in matched_codes:
                    matched_codes.append(str(code))
                    matched_names.append(data["name"])
                break # Matched this class, move to next class
                
    if not matched_codes:
        return "Unclassified", ""
    
    return ", ".join(matched_names), ", ".join(matched_codes)

def fetch_scopus_papers(query, api_key, inst_token=""):
    """Fetches papers from the Scopus Search API with pagination."""
    url = "https://api.elsevier.com/content/search/scopus"
    
    headers = {
        "Accept": "application/json",
        "X-ELS-APIKey": api_key
    }
    if inst_token:
        headers["X-ELS-Insttoken"] = inst_token

    all_papers = []
    start = 0

    print(f"Executing Scopus Query: {query}\n")
    
    while start < MAX_RESULTS:
        params = {
            "query": query,
            "start": start,
            "count": RESULTS_PER_PAGE
        }
        
        try:
            response = requests.get(url, headers=headers, params=params)
            
            # Handle rate limits (429 Too Many Requests)
            if response.status_code == 429:
                reset_time = int(response.headers.get("X-RateLimit-Reset", 60))
                print(f"Rate limit exceeded. Waiting for reset ({reset_time} seconds)...")
                time.sleep(reset_time + 1)
                continue
                
            response.raise_for_status()
            data = response.json()
            
            entries = data.get("search-results", {}).get("entry", [])
            if not entries:
                print("No more results found or total results reached.")
                break
                
            for entry in entries:
                title = entry.get("dc:title", "")
                
                # Extract year from coverDate
                cover_date = entry.get("prism:coverDate", "")
                year = cover_date.split("-")[0] if cover_date else ""
                
                # Authors: Sometimes a string, sometimes missing depending on endpoint entitlement
                authors = entry.get("dc:creator", "")
                
                # DOI
                doi = entry.get("prism:doi", "")
                
                # Abstract (usually mapped to description in basic search view)
                abstract = entry.get("dc:description", "")
                
                reaction_class_name, reaction_class_code = classify_reaction(title, abstract)
                
                paper_data = {
                    "Title": title,
                    "Publication Year": year,
                    "Authors": authors,
                    "DOI": doi,
                    "Abstract": abstract,
                    "Reaction class": reaction_class_name,
                    "Reaction class code": reaction_class_code
                }
                all_papers.append(paper_data)
                
            start += len(entries)
            print(f"Fetched {start} papers...")
            
            # Be polite to the API
            time.sleep(1)
            
        except requests.exceptions.HTTPError as e:
            print(f"HTTP Error: {e}")
            print(response.text)
            break
        except requests.exceptions.RequestException as e:
            print(f"Error fetching data from Scopus API: {e}")
            break
            
    return all_papers

def append_to_excel(papers, excel_filename):
    """Appends fetched papers to an existing Excel file without overwriting formatting where possible."""
    if not papers:
        print("No papers to append.")
        return
        
    df = pd.DataFrame(papers)
    # Removing rename since our dictionary keys already match target Excel columns
    
    if not os.path.exists(excel_filename):
        print(f"Excel file '{excel_filename}' not found. Creating a new one.")
        df.to_excel(excel_filename, index=False)
        print(f"Created new file: {excel_filename}")
        return

    try:
        existing_df = pd.read_excel(excel_filename)
        
        # Deduplicate based on DOI
        if 'DOI' in existing_df.columns and 'DOI' in df.columns:
            valid_existing_dois = existing_df['DOI'].dropna().tolist()
            df = df[~df['DOI'].isin(valid_existing_dois)]
            
        # Deduplicate based on Title as a fallback
        if 'Title' in existing_df.columns and 'Title' in df.columns:
            valid_existing_titles = existing_df['Title'].dropna().str.lower().tolist()
            # We compare lowercased titles
            df = df[~df['Title'].str.lower().isin(valid_existing_titles)]
            
        if df.empty:
            print("All fetched papers are already in the Excel file.")
            return

        book = load_workbook(excel_filename)
        sheet = book.active
        
        # Current headers in the sheet
        header_row = [cell.value for cell in sheet[1]]
        
        # Find new columns from our dataframe that are not in the existing header
        new_cols = [col for col in df.columns if col not in header_row and col != 'Sno']
        
        # Add new column headers to the sheet
        for col in new_cols:
            header_row.append(col)
            sheet.cell(row=1, column=len(header_row), value=col)
            
        # Determine starting Sno if it exists
        start_sno = 1
        if 'Sno' in header_row:
            sno_idx = header_row.index('Sno')
            for row_idx in range(2, sheet.max_row + 1):
                val = sheet.cell(row=row_idx, column=sno_idx+1).value
                if isinstance(val, (int, float)) and not pd.isna(val):
                    start_sno = max(start_sno, int(val) + 1)
        
        # Append rows
        for _, row in df.iterrows():
            new_row = []
            for header in header_row:
                if header == 'Sno':
                    new_row.append(start_sno)
                    start_sno += 1
                elif header in row:
                    new_row.append(row[header])
                else:
                    new_row.append(None)
            sheet.append(new_row)

        book.save(excel_filename)
        print(f"Successfully appended {len(df)} new papers to '{excel_filename}'.")
        
    except Exception as e:
        print(f"Error updating Excel file: {e}")
        fallback_filename = "outputs/scraped_papers_backup.xlsx"
        df.to_excel(fallback_filename, index=False)
        print(f"Saved to fallback file '{fallback_filename}' instead.")

if __name__ == "__main__":
    print("Starting Scopus paper scraper...")
    if API_KEY == 'YOUR_SCOPUS_API_KEY':
        print("WARNING: API Key is not set. Please set your Scopus API Key in the script or as an environment variable (SCOPUS_API_KEY).")
        print("The script will likely fail with a 401 Unauthorized error without a valid API key.")
    
    query = build_search_query()
    papers = fetch_scopus_papers(query, API_KEY, INST_TOKEN)
    append_to_excel(papers, EXCEL_FILE)
