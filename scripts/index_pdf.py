import fitz  # PyMuPDF
import os
import json
import re

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
OUTPUT_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "codebase", "slides_data.js")

def extract_keywords(text):
    # Trích xuất 10 từ dài nhất/phổ biến nhất làm keyword đơn giản (mockup cho Keyword Extraction)
    words = re.findall(r'\b\w{4,}\b', text.lower())
    # Loại bỏ một số stopwords phổ biến
    stopwords = {"trong", "không", "các", "những", "của", "cho", "được", "với", "có"}
    words = [w for w in words if w not in stopwords]
    freq = {}
    for w in words:
        freq[w] = freq.get(w, 0) + 1
    sorted_words = sorted(freq.items(), key=lambda x: x[1], reverse=True)
    return [w for w, count in sorted_words[:10]]

def process_pdfs():
    if not os.path.exists(DATA_DIR):
        print(f"Error: {DATA_DIR} does not exist.")
        return

    slides_index = {}
    
    # Process each PDF in the data directory
    for filename in os.listdir(DATA_DIR):
        if filename.endswith(".pdf"):
            filepath = os.path.join(DATA_DIR, filename)
            print(f"Processing {filename}...")
            
            doc_key = filename.replace(".pdf", "")
            
            try:
                doc = fitz.open(filepath)
                slides = []
                
                for page_num in range(len(doc)):
                    page = doc.load_page(page_num)
                    text = page.get_text("text").strip()
                    
                    if not text:
                        text = "(Trang này không chứa chữ hoặc là hình ảnh)"
                        
                    # Lấy keyword từ text
                    keywords = extract_keywords(text)
                    
                    slides.append({
                        "id": page_num + 1,
                        "title": f"Trang {page_num + 1}",
                        "keywords": keywords,
                        "text": text,
                        "imageDescription": "Hình ảnh bị bỏ qua trong pipeline này"
                    })
                
                slides_index[doc_key] = {
                    "metadata": {
                        "title": filename,
                        "totalSlides": len(doc)
                    },
                    "slides": slides
                }
                
                print(f" -> Processed {len(doc)} pages.")
                
            except Exception as e:
                print(f"Failed to process {filename}: {e}")

    # Write to codebase/slides_data.js
    js_content = f"const SLIDES_INDEX = {json.dumps(slides_index, ensure_ascii=False, indent=4)};\n"
    js_content += "if (typeof module !== 'undefined' && module.exports) {\n    module.exports = { SLIDES_INDEX };\n}\n"
    
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(js_content)
        
    print(f"\nSuccessfully wrote index to {OUTPUT_FILE}")

if __name__ == "__main__":
    process_pdfs()
