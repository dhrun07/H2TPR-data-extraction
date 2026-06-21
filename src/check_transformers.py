import sys

for pkg in ['accelerate', 'bitsandbytes', 'sentence_transformers', 'optimum']:
    try:
        __import__(pkg)
        print(f"  {pkg}: Available")
    except ImportError:
        print(f"  {pkg}: Not available")
