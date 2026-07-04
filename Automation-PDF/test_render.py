import sys
sys.path.append(str(Path(__file__).resolve().parent))
from extractor import FIRDataExtractor
import fitz

extractor = FIRDataExtractor()
pdf_path = str(Path(__file__).resolve().parent / "temp_pdfs" / "FIR_20260614_183747_IIF1.pdf")
print("Calling _render_page1_image...")
img = extractor._render_page1_image(pdf_path)
print(f"Returned img: {img}, type: {type(img)}")
