# VLearn Visual Slide Assistant

Prototype Streamlit mô phỏng một lát cắt mới của VLearn Tutor: khi học viên
đang xem một trang PDF và hỏi về trang đó, ứng dụng gửi **đúng một ảnh trang**,
text nhúng của chính trang, metadata và câu hỏi tới Gemini multimodal; kết quả
được validate và hiển thị theo cấu trúc có evidence, confidence và limitations.

Đây là prototype hackathon, chưa tích hợp vào VLearn production.

## Phạm vi hiện có

- Upload một file PDF.
- Xem từng trang, đi trang trước/sau hoặc chọn trực tiếp số trang.
- Giữ trang hiện tại trong `st.session_state.current_page`.
- Câu hỏi `trang N` được resolver regex ưu tiên hơn trang đang mở.
- Ba câu hỏi nhanh và ô chat tự do.
- Gemini multimodal thật khi đủ biến môi trường.
- Mock fallback có banner `MOCK MODE` khi chưa đủ cấu hình.
- Câu trả lời có main message, insight trực quan, giải thích, evidence,
  confidence, limitations và next action.
- Correction flow gửi lại ảnh trang, câu hỏi gốc, output trước và nội dung sửa.
- Trace JSONL local đã loại raw image, full PDF, extracted text và API key.
- PDF demo tổng hợp sáu trang, ground truth tách khỏi app và golden set 20 case.

## Cài đặt trên Windows PowerShell

Từ thư mục gốc repo:

```powershell
Set-Location .\codebase\visual-slide-assistant
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Nếu máy có nhiều bản Python, thay `python` ở lệnh tạo môi trường bằng
`py -3.11`.

## Cấu hình AI

Mở `.env` và cấu hình:

```dotenv
GEMINI_API_KEY=
GEMINI_MODEL=
USE_MOCK_LLM=false
```

- `GEMINI_MODEL` không được hardcode trong source. Hãy điền model Gemini
  multimodal đang khả dụng cho API key của bạn.
- Real mode chỉ bật khi `USE_MOCK_LLM=false` và cả key lẫn model đều có giá trị.
- Nếu thiếu key/model hoặc đặt `USE_MOCK_LLM=true`, app tự chuyển sang mock mode
  và hiển thị cảnh báo rõ ràng.
- Mock output chỉ xác minh UI, page context, correction và response schema. Nó
  **không đọc ảnh và không phải kết quả AI thật**.

Không commit `.env` hoặc API key.

## Sinh PDF demo

```powershell
python scripts\generate_demo_pdf.py
```

Kết quả:

```text
sample_data\demo_slides.pdf
```

PDF gồm sáu trang synthetic:

1. Trang chỉ có text.
2. Biểu đồ đường rõ ràng so sánh hai model.
3. Sơ đồ quy trình RAG.
4. Bảng accuracy/latency.
5. Hai panel trực quan để kiểm tra câu hỏi mơ hồ.
6. Biểu đồ cố ý thiếu legend, tên series và đơn vị trục y.

`sample_data/demo_ground_truth.json` là nguồn số liệu để script vẽ PDF và chỉ
dùng cho eval. Ứng dụng chính không đọc ground truth để trả lời.

## Chạy ứng dụng

```powershell
streamlit run app.py
```

Sau khi trình duyệt mở:

1. Upload `sample_data\demo_slides.pdf` hoặc một PDF khác.
2. Dùng sidebar để đổi trang.
3. Bấm một câu hỏi nhanh hoặc nhập câu hỏi.
4. Thử `Tóm tắt trang 4` khi đang mở trang khác để kiểm tra resolver.
5. Mở `Sửa câu trả lời` dưới một output để thử correction flow.

AI không tự phát hiện trang. UI giữ `current_page`; resolver chọn target page;
`pdf_service` chỉ render/extract trang đó; `llm_client` chỉ nhận PNG, text và
metadata của target page. Toàn bộ PDF không được gửi trong mỗi câu hỏi.

## Chạy test

```powershell
pytest
```

Unit tests không gọi API thật. Chúng kiểm tra:

- page count, render đúng trang, trang đầu/cuối và PDF lỗi;
- `trang 4`, `trang này`, out-of-range và yêu cầu nhiều trang;
- response schema, confidence enum và JSON fence;
- prompt có page number cùng quy tắc không bịa;
- trace không chứa API key/raw media;
- mock client, correction flow, coverage golden set và Streamlit smoke start.

## Chạy golden set

Real mode:

```powershell
python scripts\run_golden_set.py
```

Runner đọc `..\..\eval\golden_set.json`, render đúng trang của mọi case và lưu
đủ output, kể cả case lỗi, tại:

```text
..\..\eval\runs\run_YYYYMMDD_HHMMSS.json
```

Automatic checks chỉ kiểm tra schema/evidence/limitations và không so khớp
nguyên văn. `expected_behaviors` và `forbidden_behaviors` luôn cần người review;
runner không dùng LLM làm giám khảo duy nhất và không tự ghi pass rate cuối.

Nếu chưa có key, chỉ smoke-test pipeline bằng:

```powershell
python scripts\run_golden_set.py --allow-mock
```

Mọi case AI trong run này mang trạng thái `NOT_SCORED_MOCK`; đây không phải kết
quả eval chất lượng. Không dùng run mock để tuyên bố đạt quality bar.

Để smoke-test mà không tạo artifact trong `eval\runs`, có thể ghi vào file tạm:

```powershell
python scripts\run_golden_set.py --allow-mock --output "$env:TEMP\vlearn_mock_run.json"
```

## Trace và export

Trace local mặc định:

```text
logs\ai_trace.jsonl
```

`logs/` bị ignore. Mỗi record có provider/model/mode, document hash, page,
latency, schema validity và error; không lưu API key, base64 ảnh, raw page
image, extracted text hay full PDF. Question/response chỉ được giữ cho dữ liệu
`synthetic_demo` hoặc `commit_permitted`; với user upload, toàn bộ nội dung này
và error được thay bằng nhãn redacted để không lưu PII tùy ý.

Sau khi có trace từ PDF synthetic:

```powershell
python scripts\export_trace.py
```

Script chỉ export record có classification `synthetic_demo` hoặc
`commit_permitted` sang `..\..\eval\ai_trace_demo.json`; trace của user upload
không được export mặc định. Mặc định script cũng từ chối trace mock để tránh
dùng nhầm làm evidence. Chỉ khi kiểm tra pipeline local mới dùng:

```powershell
python scripts\export_trace.py --allow-mock --output "$env:TEMP\vlearn_mock_trace.json"
```

## Kiểm tra secret trước khi commit

```powershell
git status --short
git check-ignore .env
git grep -n -I -E "AIza[0-9A-Za-z_-]{20,}" -- .
```

Lệnh cuối không có output là kết quả mong đợi. Vẫn cần review thủ công diff
trước khi commit.

## Phần thật và phần mock

### Có thể chạy thật

- Đọc, đếm trang, render PNG và trích text bằng PyMuPDF.
- Điều hướng, target-page resolver và cache per-page.
- Gemini multimodal qua adapter `google-genai` khi có key/model.
- Structured output, validation, một lần retry, correction và trace.
- Sinh PDF demo, golden runner và automatic structural checks.

### Mock

- Khi thiếu key/model hoặc `USE_MOCK_LLM=true`, `LLMClient` trả một response
  deterministic có nhãn mock để kiểm tra UI/schema. Mock không phân tích slide.
- Dữ liệu trong PDF demo và ground truth đều synthetic.

### Chưa được xác nhận trong repo này

- Chất lượng một real Gemini model cụ thể cho 20 case.
- Pass rate semantic và đối chiếu quality bar.
- User validation, survey, willing users và feedback.
- Tích hợp production VLearn.

## Giới hạn

- Chỉ một trang trong mỗi câu hỏi; yêu cầu nhiều trang bị từ chối có hướng dẫn.
- Không có login, database, lịch sử dài hạn hoặc cá nhân hóa.
- Không có OCR/CV model riêng. Trang scan vẫn gửi ảnh, nhưng extracted text có
  thể rỗng.
- Không phân tích toàn khóa học và không trả lời chatbot tổng quát.
- Regex redaction trong trace chỉ là lớp bảo vệ cơ bản; chỉ nên commit trace từ
  synthetic/permitted data.
- Semantic eval vẫn cần con người đọc raw output.
