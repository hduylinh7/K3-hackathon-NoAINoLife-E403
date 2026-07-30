from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import os
import json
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

class QuizRequest(BaseModel):
    slide_text: str
    num_questions: Optional[int] = 3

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

    if openrouter_key and openrouter_key.strip():
        try:
            answer = call_openrouter(openrouter_key.strip(), prompt)
            return {"answer": answer}
        except Exception as e:
            if not gemini_key or gemini_key == "your_api_key_here":
                raise HTTPException(status_code=500, detail=f"Lỗi từ OpenRouter API: {str(e)}")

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

@app.post("/api/quiz")
async def generate_quiz(request: QuizRequest):
    load_dotenv(override=True)
    openrouter_key = os.getenv("OPENROUTER_API_KEY")
    openrouter_model_env = os.getenv("OPENROUTER_MODEL")
    gemini_key = os.getenv("GEMINI_API_KEY")

    if not openrouter_key and openrouter_model_env and openrouter_model_env.strip().startswith("sk-or-v1-"):
        openrouter_key = openrouter_model_env.strip()

    if not openrouter_key and (not gemini_key or gemini_key == "your_api_key_here"):
        raise HTTPException(
            status_code=400, 
            detail="Chưa cấu hình API Key hợp lệ trong file .env của Backend."
        )

    num_q = request.num_questions or 3
    prompt = f"""
Bạn là chuyên gia giáo dục tạo câu hỏi trắc nghiệm kiểm tra kiến thức cho học viên.
Dựa vào NỘI DUNG BÀI GIẢNG dưới đây:

{request.slide_text}

Hãy soạn chính xác {num_q} câu hỏi trắc nghiệm khách quan (multiple-choice quiz).
YÊU CẦU BẮT BUỘC:
- Trả về DẠNG MẢNG JSON THUẦN TÚY (JSON Array). KHÔNG chèn văn bản dẫn dắt hay Markdown codeblocks như ```json.
- Mỗi phần tử trong mảng là một câu hỏi dạng JSON có đúng các trường sau:
[
  {{
    "id": 1,
    "question": "Nội dung câu hỏi trắc nghiệm?",
    "options": [
      "Đáp án A",
      "Đáp án B",
      "Đáp án C",
      "Đáp án D"
    ],
    "correct_index": 0,
    "explanation": "Giải thích chi tiết lý do vì sao đáp án đúng."
  }}
]
    """

    raw_response = ""
    if openrouter_key and openrouter_key.strip():
        try:
            raw_response = call_openrouter(openrouter_key.strip(), prompt)
        except Exception as e:
            if not gemini_key or gemini_key == "your_api_key_here":
                raise HTTPException(status_code=500, detail=f"Lỗi từ OpenRouter: {str(e)}")

    if not raw_response and gemini_key and gemini_key != "your_api_key_here":
        try:
            client = genai.Client(api_key=gemini_key)
            try:
                res = client.models.generate_content(model='gemini-2.0-flash', contents=prompt)
            except Exception:
                res = client.models.generate_content(model='gemini-1.5-flash', contents=prompt)
            raw_response = res.text
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Lỗi từ Gemini API: {str(e)}")

    cleaned_json = raw_response.strip()
    if cleaned_json.startswith("```json"):
        cleaned_json = cleaned_json[7:]
    if cleaned_json.startswith("```"):
        cleaned_json = cleaned_json[3:]
    if cleaned_json.endswith("```"):
        cleaned_json = cleaned_json[:-3]
    cleaned_json = cleaned_json.strip()

    try:
        quiz_data = json.loads(cleaned_json)
        return {"questions": quiz_data}
    except Exception:
        raise HTTPException(
            status_code=500,
            detail=f"Không thể parse JSON câu hỏi từ phản hồi AI. Output: {raw_response[:200]}"
        )
