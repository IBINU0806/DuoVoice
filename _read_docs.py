from docx import Document
import sys

files = [
    r'D:/IBINU/OneVoice/Technical Direction.docx',
    r'D:/IBINU/OneVoice/Thiết kế hệ thống.docx',
]

for f in files:
    print(f"\n{'='*60}")
    print(f"FILE: {f}")
    print('='*60)
    doc = Document(f)
    for p in doc.paragraphs:
        if p.text.strip():
            print(p.text)
