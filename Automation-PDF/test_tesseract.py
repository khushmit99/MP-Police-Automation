import sys
sys.path.append(r"c:\Users\Dell\Documents\GitHub\Automation-PDF")
import pytesseract
from PIL import Image
import fitz
import io

pdf_path = r"c:\Users\Dell\Documents\GitHub\Automation-PDF\temp_pdfs\FIR_20260614_183747_IIF1.pdf"
doc = fitz.open(pdf_path)
page = doc[0]
rect = page.rect
clip = fitz.Rect(rect.x0, rect.y0, rect.x1, rect.y0 + rect.height * 0.55)
mat = fitz.Matrix(300 / 72, 300 / 72)
pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB, clip=clip)
img = Image.open(io.BytesIO(pix.tobytes("png")))

ocr_text = pytesseract.image_to_string(img, lang='hin+eng', config='--psm 6 --oem 3')
print("OCR TEXT:", repr(ocr_text[:100]))
