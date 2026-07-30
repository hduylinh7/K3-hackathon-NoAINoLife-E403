from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import os
import requests
from dotenv import load_dotenv
from google import genai

load_dotenv()

app = FastAPI()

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

def call_openrouter(openrouter_key: str, prompt: str):
    env_model = os.getenv("OPENROUTER_MODEL", "").strip()
    if not env_model or env_model.startswith("sk-or-v1-") or env_model == "google/gemini-2.0-flash-001" or env_model == "google/gemini-2.0-flash-exp:free":
        env_model = "meta-llama/llama-3.3-70b-instruct:free"

    models_to_try = [
        env_model,
        "meta-llama/llama-3.3-70b-instruct:free",
        "google/gemini-2.0-flash-lite-preview-02-05:free",
        "mistralai/mistral-small-24b-instruct-2501:free",
        "qwen/qwen-2.5-coder-32b-instruct:free",
        "deepseek/deepseek-chat",
        "deepseek/deepseek-r1",
        "openai/gpt-4o-mini"
    ]

    unique_models = []
    for m in models_to_try:
        if m and m not in unique_models:
            unique_models.append(m)

    headers = {
        "Authorization": f"Bearer {openrouter_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:8000",
        "X-Title": "VLearn AI Tutor"
    }

    last_error = ""
    for model in unique_models:
        payload = {
            "model": model,
            "messages": [
                {"role": "user", "content": prompt}
            ]
        }
        try:
            res = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=payload, timeout=60)
            data = res.json()
            if res.status_code == 200 and "choices" in data and len(data["choices"]) > 0:
                return data["choices"][0]["message"]["content"]
            else:
                last_error = data.get("error", {}).get("message", res.text)
        except Exception as e:
            last_error = str(e)

    raise Exception(f"OpenRouter Error: {last_error}")

@app.post("/api/chat")
async def chat(request: ChatRequest):
    load_dotenv(override=True)
    
    openrouter_key = os.getenv("OPENROUTER_API_KEY")
    openrouter_model_env = os.getenv("OPENROUTER_MODEL")
    gemini_key = os.getenv("GEMINI_API_KEY")

    # Neu nguoi dung lo dan key vao OPENROUTER_MODEL
    if not openrouter_key and openrouter_model_env and openrouter_model_env.strip().startswith("sk-or-v1-"):
        openrouter_key = openrouter_model_env.strip()

    if not openrouter_key and (not gemini_key or gemini_key == "your_api_key_here"):
        raise HTTPException(
            status_code=400, 
            detail="Chưa cấu hình GEMINI_API_KEY hoặc OPENROUTER_API_KEY trong file .env của Backend."
        )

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

    # 1. Thử dùng OpenRouter trước nếu có OPENROUTER_API_KEY (hoặc key trong env)
    if openrouter_key and openrouter_key.strip():
        try:
            answer = call_openrouter(openrouter_key.strip(), prompt)
            return {"answer": answer}
        except Exception as e:
            if not gemini_key or gemini_key == "your_api_key_here":
                raise HTTPException(status_code=500, detail=f"Lỗi từ OpenRouter API: {str(e)}")

    # 2. Thử dùng Gemini API nếu có GEMINI_API_KEY
    if gemini_key and gemini_key != "your_api_key_here":
        try:
            client = genai.Client(api_key=gemini_key)
            try:
                response = client.models.generate_content(
                    model='gemini-2.0-flash',
                    contents=prompt,
                )
            except Exception:
                response = client.models.generate_content(
                    model='gemini-1.5-flash',
                    contents=prompt,
                )
            return {"answer": response.text}
        except Exception as e:
            error_msg = str(e)
            if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
                raise HTTPException(
                    status_code=429, 
                    detail="Gemini API Key bị hết Quota. Hãy kiểm tra OPENROUTER_API_KEY trong file .env"
                )
            raise HTTPException(status_code=500, detail=f"Lỗi từ Gemini API: {error_msg}")

    raise HTTPException(status_code=400, detail="Không thể thực thi vì thiếu API Key hợp lệ.")
