import os

print("=== Searching for PDF files in workspace ===")
for root, dirs, files in os.walk('.'):
    for f in files:
        if f.lower().endswith('.pdf'):
            print(os.path.join(root, f))
print("=== Search complete ===")
