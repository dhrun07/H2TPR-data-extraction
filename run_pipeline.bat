@echo off
echo ==========================================
echo Starting Catalyst Data Extraction Pipeline
echo ==========================================
echo.

echo [1/4] Running Paper Download Module...
python src/download_papers.py
echo.

echo [2/4] Running Text Extraction & Chunking...
python src/extract_text.py
echo.

echo [3/4] Running Local RAG Pipeline (Qwen 1.5B)...
python src/rag_pipeline.py
echo.

echo [4/4] Aggregating Results into Excel...
python src/aggregate_results.py
echo.

echo ==========================================
echo Pipeline Complete! Check Final_Analysis_Report.xlsx
echo ==========================================
pause
