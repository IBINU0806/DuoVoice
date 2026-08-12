import sys
from docx import Document

for path in sys.argv[1:]:
    print(f"\n{'='*20} {path} {'='*20}")
    try:
        doc = Document(path)
        for p in doc.paragraphs:
            if p.text.strip():
                print(p.text)
    except Exception as e:
        print(f"Error: {e}")
