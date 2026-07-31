from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import os
from concurrent.futures import ThreadPoolExecutor
import json
import re
import requests
from dotenv import load_dotenv
from google import genai
from google.genai import errors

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
    num_questions: Optional[int] = 5
    difficulty: Optional[str] = "Trung bình"

def robust_json_parse(raw_text: str):
    cleaned = raw_text.strip()
    # Strip markdown codeblock if present
    cleaned = re.sub(r"^```[a-zA-Z]*\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned).strip()

    # Extract JSON array from first '[' to last ']'
    match = re.search(r"\[.*\]", cleaned, re.DOTALL)
    target = match.group(0) if match else cleaned

    try:
        return json.loads(target)
    except Exception:
        # Attempt recovery for slightly truncated LLM response
        incomplete = target.rstrip()
        if incomplete.endswith(","):
            incomplete = incomplete[:-1]

        for suffix in ["]", "}]", '"}]', '"}]}', '"]}]']:
            try:
                return json.loads(incomplete + suffix)
            except Exception:
                continue

        # Extract all fully formed JSON object blocks
        objects = re.findall(r'\{\s*"id".*?\}', target, re.DOTALL)
        if objects:
            try:
                return json.loads("[" + ",".join(objects) + "]")
            except Exception:
                pass

        raise

def call_gemini(gemini_key: str, prompt: str):
    client = genai.Client(api_key=gemini_key)
    configured_model = os.getenv("GEMINI_MODEL", "gemini-3.6-flash").strip()
    models_to_try = [
        configured_model or "gemini-3.6-flash",
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-2.5-flash",
    ]

    last_error = None
    for model in dict.fromkeys(models_to_try):
        try:
            return client.models.generate_content(
                model=model,
                contents=prompt,
            )
        except errors.APIError as exc:
            last_error = exc
            if exc.code != 404:
                raise

    raise last_error

def call_openrouter(openrouter_key: str, prompt: str, max_tokens: int = 3500):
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
            ],
            "max_tokens": max_tokens,
            "temperature": 0.2
        }
        try:
            res = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=payload, timeout=90)
            data = res.json()
            if res.status_code == 200 and "choices" in data and len(data["choices"]) > 0:
                return data["choices"][0]["message"]["content"]
            else:
                last_error = data.get("error", {}).get("message", res.text)
        except Exception as e:
            last_error = str(e)

    raise Exception(f"OpenRouter Error: {last_error}")

def summarize_chunk(chunk_text: str, gemini_key: str, openrouter_key: str) -> str:
    prompt = f"""
Hãy tóm tắt ngắn gọn các ý chính và thông tin quan trọng nhất của đoạn văn bản slide bài giảng dưới đây.
Chỉ trả về các ý chính dưới dạng gạch đầu dòng, ngắn gọn, không chào hỏi, không tự giới thiệu.

NỘI DUNG ĐOẠN SLIDE:
{chunk_text}
"""
    try:
        if openrouter_key and openrouter_key.strip():
            try:
                return call_openrouter(openrouter_key.strip(), prompt, max_tokens=1000)
            except Exception:
                if not gemini_key or gemini_key == "your_api_key_here":
                    raise
        if gemini_key and gemini_key != "your_api_key_here":
            res = call_gemini(gemini_key, prompt)
            return res.text
    except Exception as e:
        print(f"Error summarizing chunk: {e}")
        return chunk_text[:500] + "..."
    return ""

def get_hierarchical_summary(text: str, gemini_key: str, openrouter_key: str, chunk_size: int = 4000) -> str:
    chunks = []
    start = 0
    total_len = len(text)
    while start < total_len:
        end = min(start + chunk_size, total_len)
        if end < total_len:
            # Try to split at a clean boundary
            idx = text.rfind('\n', start + chunk_size - 500, end)
            if idx != -1 and idx > start:
                end = idx + 1
            else:
                idx = text.rfind(' ', start + chunk_size - 200, end)
                if idx != -1 and idx > start:
                    end = idx + 1
        chunks.append(text[start:end])
        start = end

    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = [
            executor.submit(summarize_chunk, chunk, gemini_key, openrouter_key)
            for chunk in chunks
        ]
        summaries = [f.result() for f in futures]
    
    combined = "\n\n".join(f"--- Phần tóm tắt {i+1} ---\n{s}" for i, s in enumerate(summaries) if s.strip())
    return combined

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

    slide_context = request.slide_text
    if len(request.slide_text) > 6000:
        if "\n\n[Toàn bộ bài giảng]:\n" in request.slide_text:
            parts = request.slide_text.split("\n\n[Toàn bộ bài giảng]:\n", 1)
            current_page_part = parts[0]
            full_text_part = parts[1]
            summary_part = get_hierarchical_summary(full_text_part, gemini_key or "", openrouter_key or "")
            slide_context = f"{current_page_part}\n\n[Bản tóm tắt toàn bộ bài giảng]:\n{summary_part}"
        else:
            slide_context = get_hierarchical_summary(request.slide_text, gemini_key or "", openrouter_key or "")

    prompt = f"""
Bạn là AI Tutor của hệ thống VLearn.
Học viên đang xem một tài liệu bài giảng.

NỘI DUNG TÀI LIỆU BÀI HỌC:
{slide_context}

ĐOẠN VĂN BẢN HỌC VIÊN ĐÃ BÔI ĐEN (NGỮ CẢNH ƯU TIÊN):
"{request.highlighted_text}"

CÂU HỎI CỦA HỌC VIÊN:
"{request.question}"

YÊU CẦU TRẢ LỜI:
1. Phân tích xem câu hỏi có liên quan đến đoạn bôi đen không.
2. Nếu có, ưu tiên sử dụng thông tin trong đoạn bôi đen để trả lời thật chính xác và trích dẫn lại đoạn bôi đen.
3. Nếu người dùng không bôi đen hoặc câu hỏi hỏi chung, hãy sử dụng toàn bộ nội dung bài học để trả lời.
4. Trả lời bằng Markdown rõ ràng, phù hợp với khung chat hẹp:
   - Đi thẳng vào câu trả lời, không chào hỏi, không tự giới thiệu và không lặp lại câu hỏi.
   - Mở đầu bằng 1-2 câu trả lời trực tiếp.
   - Chỉ tạo tiêu đề khi có nhiều ý; dùng tiêu đề cấp 3 (`###`) ngắn gọn.
   - Ưu tiên danh sách đánh số hoặc gạch đầu dòng; mỗi ý tập trung vào một thông tin.
   - Chỉ in đậm từ khóa quan trọng. Không dùng emoji, đường phân cách (`---`) hoặc bảng nếu không thật sự cần.
   - Khi phù hợp, kết thúc bằng một dòng trích dẫn dạng `> **Tóm lại:** ...`.
   - Không thêm câu mời hỏi tiếp hoặc lời kết xã giao.
    """

    if openrouter_key and openrouter_key.strip():
        try:
            answer = call_openrouter(openrouter_key.strip(), prompt, max_tokens=2000)
            return {"answer": answer}
        except Exception as e:
            if not gemini_key or gemini_key == "your_api_key_here":
                raise HTTPException(status_code=500, detail=f"Lỗi từ OpenRouter API: {str(e)}")

    if gemini_key and gemini_key != "your_api_key_here":
        try:
            response = call_gemini(gemini_key, prompt)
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

    num_q = request.num_questions or 5
    difficulty = request.difficulty or "Trung bình"
    
    slide_context = request.slide_text
    if len(request.slide_text) > 6000:
        if "\n\n[Tài liệu bài giảng tổng quan]:\n" in request.slide_text:
            parts = request.slide_text.split("\n\n[Tài liệu bài giảng tổng quan]:\n", 1)
            current_page_part = parts[0]
            full_text_part = parts[1]
            summary_part = get_hierarchical_summary(full_text_part, gemini_key or "", openrouter_key or "")
            slide_context = f"{current_page_part}\n\n[Bản tóm tắt toàn bộ bài giảng]:\n{summary_part}"
        else:
            slide_context = get_hierarchical_summary(request.slide_text, gemini_key or "", openrouter_key or "")

    prompt = f"""
Bạn là chuyên gia giáo dục tạo câu hỏi trắc nghiệm kiểm tra kiến thức cho học viên.
Dựa vào NỘI DUNG BÀI GIẢNG dưới đây:

{slide_context}

Hãy soạn chính xác {num_q} câu hỏi trắc nghiệm khách quan ở MỨC ĐỘ KHÓ: "{difficulty}".
YÊU CẦU BẮT BUỘC:
- Trả về DẠNG MẢNG JSON THUẦN TÚY (JSON Array). KHÔNG chèn bất kỳ văn bản mở đầu/kết luận hay Markdown codeblocks như ```json.
- Mỗi câu hỏi là một JSON object với đúng các trường sau:
[
  {{
    "id": 1,
    "question": "Nội dung câu hỏi ngắn gọn?",
    "options": [
      "Đáp án A",
      "Đáp án B",
      "Đáp án C",
      "Đáp án D"
    ],
    "correct_index": 0,
    "explanation": "Giải thích ngắn gọn lý do vì sao đáp án đúng."
  }}
]
    """

    raw_response = ""
    if openrouter_key and openrouter_key.strip():
        try:
            raw_response = call_openrouter(openrouter_key.strip(), prompt, max_tokens=3500)
        except Exception as e:
            if not gemini_key or gemini_key == "your_api_key_here":
                raise HTTPException(status_code=500, detail=f"Lỗi từ OpenRouter: {str(e)}")

    if not raw_response and gemini_key and gemini_key != "your_api_key_here":
        try:
            res = call_gemini(gemini_key, prompt)
            raw_response = res.text
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Lỗi từ Gemini API: {str(e)}")

    try:
        quiz_data = robust_json_parse(raw_response)
        return {"questions": quiz_data}
    except Exception as parse_err:
        raise HTTPException(
            status_code=500,
            detail=f"Lỗi parse JSON câu hỏi từ AI ({str(parse_err)}). Output: {raw_response[:250]}"
        )
