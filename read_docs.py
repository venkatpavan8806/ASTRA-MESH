import pymupdf
from pptx import Presentation
import sys

with open('docs_output.txt', 'w', encoding='utf-8') as f:
    f.write('--- PDF Content ---\n')
    pdf_path = 'Portrait University Research Poster in Blue Pink Playful and Illustrative Style.pdf'
    pdf_doc = pymupdf.open(pdf_path)
    for page in pdf_doc:
        f.write(page.get_text() + '\n')
    
    f.write('--- PPTX Content ---\n')
    pptx_path = 'HFT141.pptx'
    prs = Presentation(pptx_path)
    for slide in prs.slides:
        for shape in slide.shapes:
            if hasattr(shape, 'text'):
                f.write(shape.text + '\n')
