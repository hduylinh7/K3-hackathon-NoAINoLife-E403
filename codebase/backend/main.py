from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

app = FastAPI()

# Mount data folder for static file serving
DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data"))
if os.path.exists(DATA_DIR):
    app.mount("/api/data", StaticFiles(directory=DATA_DIR), name="data")

@app.get("/api/documents")
async def get_documents():
    if not os.path.exists(DATA_DIR):
        return JSONResponse(status_code=404, content={"detail": "Data directory not found"})
    
    files = [f for f in os.listdir(DATA_DIR) if f.endswith(".pdf")]
    return {"documents": files}

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    slide_text: str
    highlighted_text: str
    question: str

API_KEY = os.getenv("GEMINI_API_KEY")

@app.post("/api/chat")
async def chat(request: ChatRequest):
    if not API_KEY or API_KEY == "your_api_key_here":
        raise HTTPException(
            status_code=400, 
            detail="Chưa cấu hình GEMINI_API_KEY hợp lệ trong file .env của Backend."
        )

    try:
        client = genai.Client(api_key=API_KEY)
        
        prompt = f"""
Bạn là AI Tutor của hệ thống VLearn.
Học viên đang xem một tài liệu bài giảng.

NỘI DUNG TÀI LIỆU BÀI HỌC:
{request.slide_text}

ĐOẠN VĂN BẢN HỌC VIÊN ĐÃ BÔI ĐEN (NGỮ CẢNH ƯU TIÊN):
"{request.highlighted_text}"

CÂU HỎI CỦA HỌC VIÊN:
"{request.question}"

YÊU CẦU TRẢ LỜI:
1. Phân tích xem câu hỏi có liên quan đến đoạn bôi đen không.
2. Nếu có, ưu tiên sử dụng thông tin trong đoạn bôi đen để trả lời thật chính xác và trích dẫn lại đoạn bôi đen.
3. Nếu người dùng không bôi đen hoặc câu hỏi hỏi chung, hãy sử dụng toàn bộ nội dung bài học để trả lời.
        """
        
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
        )
        
        return {"answer": response.text}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi từ Gemini API: {str(e)}")
