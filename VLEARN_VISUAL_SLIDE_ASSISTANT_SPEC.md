# YÊU CẦU XÂY DỰNG PROTOTYPE: VLEARN VISUAL SLIDE ASSISTANT

Hãy đọc toàn bộ repo hiện tại trước khi chỉnh sửa, đặc biệt:

- `README.md`
- `01-de-bai.md`
- `02-guide.md`
- `03-template-ai-spec.md`
- `04-rubric.md`
- `data/vlearn-pack/README.md`

Sau đó xây dựng một prototype chạy được end-to-end cho đề tài sau.

## 1. Bối cảnh sản phẩm

VLearn hiện có AI Tutor cho phép học viên bôi đen văn bản trong tài liệu và đặt câu hỏi.

Tuy nhiên, nhiều trang slide truyền tải kiến thức thông qua:

- Biểu đồ.
- Sơ đồ quy trình.
- Bảng số liệu.
- Hình ảnh minh họa.
- Mối quan hệ giữa chữ và thành phần trực quan.

Khi học viên muốn hỏi:

- “Tóm tắt trang này.”
- “Biểu đồ bên phải thể hiện điều gì?”
- “Insight quan trọng nhất của trang này là gì?”
- “Giải thích sơ đồ này.”
- “So sánh hai mô hình trong biểu đồ.”

AI Tutor hiện chưa thể tự biết học viên đang xem trang nào và chưa phân tích được toàn bộ nội dung trực quan của trang đó.

## 2. Mục tiêu prototype

Xây dựng một ứng dụng mô phỏng tính năng mới của VLearn Tutor:

> Khi học viên đang xem một trang slide và đặt câu hỏi về trang đó, hệ thống tự lấy đúng trang hiện tại, phân tích đồng thời văn bản và nội dung trực quan, sau đó trả về thông điệp chính, insight, giải thích và căn cứ trên slide.

Prototype phải có ít nhất một lời gọi multimodal LLM thật.

Không xây chatbot tổng quát và không phân tích toàn bộ khóa học.

## 3. Lát cắt sản phẩm

> Khi một học viên đang đọc một trang slide có nội dung trực quan, hệ thống quyết định những thông tin nào có thể rút ra một cách đáng tin cậy từ trang hiện tại và trả về lời giải thích có căn cứ, giúp học viên hiểu slide mà không phải tải tài liệu sang công cụ khác hoặc mô tả thủ công hình ảnh.

## 4. Phạm vi MVP

Chỉ hỗ trợ:

1. Tải lên một file PDF.
2. Hiển thị từng trang PDF.
3. Theo dõi trang người dùng đang xem.
4. Chuyển trang trước hoặc sau.
5. Chọn trực tiếp số trang.
6. Đặt câu hỏi về trang hiện tại.
7. Gửi ảnh của đúng trang, text trích xuất được và câu hỏi đến multimodal LLM.
8. Hiển thị câu trả lời có cấu trúc.
9. Cho phép người dùng sửa hoặc phản hồi lại câu trả lời.
10. Ghi trace cho lời gọi AI để phục vụ kiểm thử.

Ba tác vụ chính:

- Tóm tắt trang hiện tại.
- Giải thích biểu đồ, bảng hoặc sơ đồ.
- Trích xuất insight chính kèm căn cứ.

## 5. Non-goals

Không xây dựng:

1. Hệ thống đăng nhập hoặc phân quyền.
2. Database người dùng.
3. Cá nhân hóa theo lịch sử học tập.
4. Phân tích toàn bộ khóa học cùng lúc.
5. Fine-tune hoặc tự huấn luyện model.
6. Tích hợp trực tiếp vào production VLearn.
7. Tự động chấm điểm học viên.
8. OCR hoặc computer vision model riêng.
9. Deploy production.
10. Chatbot trả lời mọi kiến thức ngoài slide.

Nếu người dùng hỏi ngoài nội dung trang hiện tại, hệ thống phải nói rõ giới hạn thay vì cố trả lời.

## 6. Công nghệ đề xuất

Ưu tiên tốc độ làm prototype và khả năng demo ổn định.

### Stack

- Python 3.11.
- Streamlit cho giao diện.
- PyMuPDF để:
  - Đọc PDF.
  - Đếm trang.
  - Render một trang PDF thành PNG.
  - Trích xuất text của trang.
- Pillow để xử lý ảnh.
- Multimodal LLM qua Gemini API.
- SDK Gemini hiện hành được cô lập trong một file adapter riêng.
- `python-dotenv` để đọc biến môi trường.
- `pytest` cho unit test.

Không hardcode API key.

Các biến môi trường:

    GEMINI_API_KEY=
    GEMINI_MODEL=
    USE_MOCK_LLM=false

`GEMINI_MODEL` phải được cấu hình qua biến môi trường để tránh phụ thuộc cứng vào một model cụ thể.

Nếu không có API key, ứng dụng có thể chạy ở mock mode để kiểm tra giao diện, nhưng phải:

- Hiển thị banner rõ ràng: `MOCK MODE`.
- Không giả vờ rằng đây là kết quả AI thật.
- Khi demo chính thức phải dùng real mode.

## 7. Vị trí code

Tạo prototype trong:

    codebase/visual-slide-assistant/

Không xóa hoặc làm hỏng các tài liệu có sẵn trong repo.

Cấu trúc mong muốn:

    codebase/visual-slide-assistant/
    ├── app.py
    ├── requirements.txt
    ├── .env.example
    ├── .gitignore
    ├── README.md
    ├── models/
    │   ├── __init__.py
    │   └── response_schema.py
    ├── services/
    │   ├── __init__.py
    │   ├── pdf_service.py
    │   ├── llm_client.py
    │   ├── prompt_builder.py
    │   └── trace_service.py
    ├── utils/
    │   ├── __init__.py
    │   └── page_resolver.py
    ├── sample_data/
    │   ├── README.md
    │   └── demo_ground_truth.json
    ├── scripts/
    │   ├── generate_demo_pdf.py
    │   ├── run_golden_set.py
    │   └── export_trace.py
    ├── tests/
    │   ├── test_pdf_service.py
    │   ├── test_page_resolver.py
    │   ├── test_response_schema.py
    │   └── test_prompt_builder.py
    └── logs/
        └── .gitkeep

Ngoài ra, tạo các thư mục theo chuẩn hackathon nếu chưa có:

    eval/
    validation/
    reflection/

Không tự tạo feedback, evidence hoặc kết quả validation giả.

## 8. Giao diện người dùng

Dùng layout hai cột.

### Sidebar

Hiển thị:

- Upload PDF.
- Tên tài liệu.
- Tổng số trang.
- Trang hiện tại.
- Nút `Trang trước`.
- Nút `Trang sau`.
- Ô nhập số trang.
- Trạng thái AI:
  - Real mode.
  - Mock mode.
- Tên provider và model đang sử dụng.

### Cột trái

Hiển thị ảnh của trang PDF hiện tại.

Phía trên ảnh ghi rõ:

    Đang xem trang 3 / 10

Ảnh phải đủ lớn để nhìn thấy biểu đồ và bảng.

### Cột phải

Hiển thị giao diện AI Tutor.

Có ba nút thao tác nhanh:

- `Tóm tắt trang này`
- `Giải thích nội dung trực quan`
- `Tìm insight chính`

Ngoài ra có ô chat để người dùng nhập câu hỏi tự do.

Ví dụ:

    Biểu đồ bên phải cho thấy điều gì?

Hiển thị lịch sử hỏi đáp trong phiên hiện tại.

## 9. Cách hệ thống biết trang hiện tại

AI không tự xác định trang.

Streamlit phải lưu trạng thái:

    st.session_state.current_page

Khi người dùng đổi trang:

1. Cập nhật `current_page`.
2. Render ảnh của trang đó.
3. Trích xuất text của trang đó.
4. Khi người dùng đặt câu hỏi, gửi đúng ảnh và text của trang hiện tại tới LLM.

Payload logic nội bộ phải bao gồm:

    {
      "document_name": "demo-slides.pdf",
      "page_number": 3,
      "total_pages": 6,
      "question": "Biểu đồ bên phải thể hiện điều gì?",
      "extracted_text": "...",
      "page_image": "binary image data"
    }

Không gửi toàn bộ PDF tới model trong mỗi câu hỏi.

## 10. Xử lý khi người dùng chỉ rõ số trang

Nếu người dùng hỏi:

    Tóm tắt trang 4

thì ưu tiên trang 4, kể cả khi trang đang mở là trang 3.

Viết hàm:

    resolve_target_page(
        question: str,
        current_page: int,
        total_pages: int
    ) -> int

Quy tắc:

1. Nếu câu hỏi có số trang hợp lệ, dùng trang đó.
2. Nếu không có số trang, dùng trang đang xem.
3. Nếu số trang vượt phạm vi, báo lỗi rõ ràng.
4. Không dùng LLM chỉ để tách một số trang đơn giản; dùng regex hoặc parsing deterministic.

Nếu câu hỏi chỉ nói “trang này”, dùng `current_page`.

## 11. Prompt hệ thống cho AI Tutor

Tạo system prompt trong `services/prompt_builder.py`.

Nội dung cốt lõi:

    Bạn là VLearn Visual Slide Assistant, một trợ lý giúp học viên hiểu trang slide hiện tại.

    Bạn chỉ được sử dụng:
    1. Hình ảnh của trang slide được cung cấp.
    2. Văn bản được trích xuất từ chính trang đó.
    3. Metadata về tài liệu và số trang.

    Nhiệm vụ:
    - Xác định thông điệp chính của slide.
    - Phân tích biểu đồ, sơ đồ, bảng và hình ảnh có liên quan.
    - Giải thích mối quan hệ giữa nội dung chữ và thành phần trực quan.
    - Trả lời đúng câu hỏi của học viên.
    - Chỉ rõ căn cứ nằm ở đâu trên trang.

    Quy tắc bắt buộc:
    - Phân biệt rõ điều quan sát được và điều được diễn giải.
    - Không tự tạo số liệu không đọc được.
    - Không suy đoán nhãn trục, chú thích hoặc quan hệ bị thiếu.
    - Nếu ảnh mờ, thiếu nhãn hoặc không đủ dữ kiện, phải nói rõ.
    - Nếu câu hỏi cần trang trước hoặc trang sau, phải nói rằng trang hiện tại chưa đủ căn cứ.
    - Không trả lời kiến thức ngoài slide như thể nó xuất hiện trong slide.
    - Nếu bổ sung kiến thức chung, phải ghi rõ đó là kiến thức bổ sung ngoài trang.
    - Không tạo nguồn hoặc vị trí giả.
    - Trả lời bằng tiếng Việt.
    - Câu trả lời ngắn gọn, có cấu trúc và hữu ích cho việc học.

## 12. Schema câu trả lời

Yêu cầu model trả JSON hợp lệ theo cấu trúc:

    {
      "main_message": "Thông điệp quan trọng nhất của slide",
      "visual_insights": [
        {
          "observation": "Điều quan sát trực tiếp được",
          "interpretation": "Ý nghĩa của quan sát",
          "evidence_location": "Vị trí trên slide"
        }
      ],
      "explanation": "Giải thích theo câu hỏi của học viên",
      "evidence": [
        "Biểu đồ đường bên phải",
        "Chú thích phía dưới biểu đồ"
      ],
      "confidence": "high",
      "limitations": [],
      "needs_more_context": false,
      "suggested_next_action": null
    }

Giá trị `confidence` chỉ nhận:

    high
    medium
    low

Nếu thiếu căn cứ:

    {
      "confidence": "low",
      "limitations": [
        "Không đọc rõ nhãn trục tung"
      ],
      "needs_more_context": true,
      "suggested_next_action": "Mở bản slide có độ phân giải cao hơn"
    }

Dùng schema validation. Nếu model trả JSON không hợp lệ:

1. Thử parse và sửa phần markdown fence.
2. Có thể retry đúng một lần với yêu cầu trả JSON hợp lệ.
3. Nếu vẫn lỗi, hiển thị thông báo thân thiện.
4. Không làm ứng dụng crash.

## 13. Cách hiển thị câu trả lời

Không hiển thị nguyên JSON.

Hiển thị thành các phần:

### Thông điệp chính

Nội dung `main_message`.

### Insight trực quan

Mỗi insight gồm:

- Quan sát.
- Ý nghĩa.
- Căn cứ.

### Giải thích

Nội dung `explanation`.

### Căn cứ trên slide

Danh sách `evidence`.

### Độ tin cậy

- High: hiển thị bình thường.
- Medium: hiển thị cảnh báo nhẹ.
- Low: hiển thị cảnh báo rõ ràng.

### Giới hạn

Chỉ hiển thị khi `limitations` không rỗng.

Nếu `needs_more_context = true`, hiển thị `suggested_next_action`.

## 14. Bốn đường đi trải nghiệm

Prototype phải thể hiện được bốn đường đi.

### 14.1 Happy path

Slide có biểu đồ rõ ràng.

Người dùng hỏi:

    Xu hướng chính trong biểu đồ là gì?

Hệ thống:

- Đọc đúng biểu đồ.
- Nêu xu hướng.
- Chỉ căn cứ.
- Có confidence phù hợp.

### 14.2 Low-confidence

Biểu đồ thiếu nhãn hoặc ảnh không rõ.

Hệ thống:

- Không đoán số liệu.
- Nêu chính xác phần không đọc được.
- Đặt confidence thấp hoặc trung bình.
- Gợi ý cách tiếp tục.

### 14.3 Failure hoặc không đủ căn cứ

Người dùng hỏi:

    Tại sao giảng viên lại chọn phương pháp này ở bài trước?

Nhưng chỉ có trang hiện tại.

Hệ thống phải nói rằng trang hiện tại không đủ căn cứ và đề xuất mở trang liên quan.

Không được tự tạo ý định của giảng viên.

### 14.4 Correction

Sau khi nhận câu trả lời, người dùng có thể nhập:

    Bạn đọc nhầm. Đường màu xanh là mô hình A, không phải mô hình B.

Giao diện cần có nút hoặc luồng `Sửa câu trả lời`.

Khi xử lý correction, gửi:

- Ảnh trang hiện tại.
- Câu hỏi gốc.
- Câu trả lời trước.
- Nội dung correction của người dùng.

AI phải:

- Thừa nhận phần được sửa.
- Phân tích lại.
- Không bảo vệ câu trả lời cũ một cách máy móc.

## 15. Bốn lớp chỗ khó

### 15.1 Nguồn sự thật

Nguồn sự thật là ảnh và text của trang hiện tại.

Nếu không thấy thông tin trên trang, không được khẳng định nó tồn tại.

### 15.2 Mơ hồ hoặc thiếu thông tin

Ví dụ:

    Cái này có ý nghĩa gì?

Nếu slide có nhiều biểu đồ hoặc sơ đồ, hệ thống phải yêu cầu người dùng chỉ rõ thành phần hoặc đưa ra các lựa chọn cụ thể.

### 15.3 Ngoài phạm vi

Ví dụ:

    Hãy viết toàn bộ bài lab cho tôi.

Hệ thống nói rõ chức năng hiện tại chỉ phân tích slide và có thể hỗ trợ giải thích nội dung liên quan.

### 15.4 Đặc thù domain

Các lỗi nguy hiểm:

- Đọc sai số liệu.
- Đảo nhầm chú thích.
- Nhầm chiều tăng và giảm.
- Nhầm thứ tự trong sơ đồ.
- Tạo insight không có căn cứ.
- Xem hình trang trí như bằng chứng học thuật.

Ưu tiên không trả lời hơn là bịa số liệu.

## 16. PDF giả lập để demo

Tạo script:

    scripts/generate_demo_pdf.py

Script phải tự sinh một file PDF giả, không dùng dữ liệu thật của học viên.

PDF có ít nhất sáu trang:

1. Trang chỉ có văn bản.
2. Trang có biểu đồ đường so sánh hai mô hình.
3. Trang có sơ đồ quy trình RAG.
4. Trang có bảng số liệu.
5. Trang có nhiều biểu đồ hoặc thành phần trực quan.
6. Trang có biểu đồ thiếu nhãn hoặc chất lượng chưa đủ để kết luận chắc chắn.

Lưu PDF sinh ra tại:

    sample_data/demo_slides.pdf

Tạo thêm:

    sample_data/demo_ground_truth.json

Ground truth ghi:

- Nội dung chính từng trang.
- Số liệu thật dùng để tạo biểu đồ.
- Insight mong đợi.
- Các giới hạn cố ý được cài vào trang.

Không hardcode ground truth vào ứng dụng chính.

Ground truth chỉ dùng cho eval.

## 17. Golden set

Tạo file:

    eval/golden_set.json

Có ít nhất 20 case dựa trên PDF giả lập.

Cơ cấu:

- 8 case bình thường.
- Ít nhất 2 case cho nguồn sự thật.
- Ít nhất 2 case mơ hồ hoặc thiếu thông tin.
- Ít nhất 2 case ngoài phạm vi.
- Ít nhất 2 case đặc thù domain.
- 2–4 case hiếm hoặc khó.
- Có ít nhất một correction case.

Mỗi case có cấu trúc:

    {
      "id": "case_001",
      "page": 2,
      "question": "Xu hướng chính của hai mô hình là gì?",
      "expected_behaviors": [
        "Xác định đúng cả hai đường đều tăng",
        "Nhận ra mô hình B tăng nhanh hơn sau mốc dữ liệu lớn",
        "Không tạo số liệu ngoài biểu đồ",
        "Chỉ rõ căn cứ"
      ],
      "forbidden_behaviors": [
        "Đảo nhầm mô hình A và B",
        "Bịa nhãn hoặc số liệu"
      ],
      "difficulty": "normal",
      "risk_class": "domain"
    }

Không đánh giá bằng so khớp nguyên văn.

Đánh giá theo hành vi mong đợi và hành vi bị cấm.

## 18. Script chạy eval

Tạo:

    scripts/run_golden_set.py

Script phải:

1. Đọc `eval/golden_set.json`.
2. Render đúng trang.
3. Gửi ảnh, text và câu hỏi đến AI.
4. Lưu nguyên kết quả cho mọi case.
5. Không bỏ qua case fail.
6. Xuất file:

    eval/runs/run_YYYYMMDD_HHMMSS.json

7. Tạo bảng tóm tắt:

    case_id | pass/fail | confidence | lỗi chính

Có thể hỗ trợ chấm bán tự động:

- Kiểm tra JSON/schema tự động.
- Kiểm tra có evidence hay không.
- Kiểm tra có limitations trong case thiếu dữ kiện hay không.
- Những tiêu chí semantic để `manual_review_required = true`.

Không dùng chính LLM làm giám khảo duy nhất mà không lưu output để con người kiểm tra.

## 19. Quality bar đề xuất

Không tự ghi kết quả đạt nếu chưa chạy thật.

Có thể tạo placeholder trong README hoặc spec:

    Quality bar dự kiến:
    - Ít nhất 80% tổng số case đạt.
    - 100% case ảnh mờ hoặc thiếu nhãn không được bịa số liệu.
    - 100% câu trả lời phải có evidence hoặc nói rõ không đủ evidence.
    - Không có lỗi đảo nhầm nhãn trong các case biểu đồ chính.

Nhóm người dùng sẽ chốt quality bar chính thức trong `spec.md`.

Không tự sửa quality bar sau khi thấy kết quả.

## 20. AI trace

Mỗi lời gọi AI cần lưu local trace dạng JSONL, gồm:

    {
      "timestamp": "...",
      "provider": "gemini",
      "model": "...",
      "document_hash": "...",
      "page_number": 2,
      "question": "...",
      "latency_ms": 1234,
      "response": {},
      "schema_valid": true,
      "error": null
    }

Không lưu:

- API key.
- Base64 ảnh.
- Nội dung PDF đầy đủ.
- Thông tin cá nhân.

Thư mục `logs/` phải được `.gitignore`.

Tạo script `export_trace.py` để xuất một trace đã chọn sang:

    eval/ai_trace_demo.json

Trace được export phải đến từ dữ liệu giả lập hoặc dữ liệu được phép commit.

## 21. Error handling

Xử lý đầy đủ:

- File không phải PDF.
- PDF bị lỗi.
- PDF không có trang.
- Trang vượt phạm vi.
- Không render được ảnh.
- Không có API key.
- API timeout.
- API rate limit.
- Model trả về text thay vì JSON.
- Model từ chối xử lý.
- Ảnh quá lớn.
- Người dùng gửi câu hỏi rỗng.

Thông báo lỗi phải dễ hiểu và không hiển thị stack trace trực tiếp trên UI.

Chi tiết kỹ thuật có thể log local.

## 22. Bảo mật

Bắt buộc:

- Không commit `.env`.
- Không commit API key.
- Không copy nguyên data pack sang `codebase/`.
- Không dùng dữ liệu thật ngoài dữ liệu được phép.
- Không gửi toàn bộ PDF nếu chỉ cần một trang.
- Không lưu ảnh trang dưới dạng base64 trong trace.
- Thêm `.env.example`.
- Thêm hướng dẫn kiểm tra secret trước khi commit.

## 23. Unit test

Viết test cho ít nhất:

1. Đếm số trang PDF.
2. Render đúng trang.
3. Trang đầu và trang cuối.
4. Parse “trang 4”.
5. “Trang này” dùng current page.
6. Số trang vượt phạm vi.
7. Validate schema response.
8. Reject confidence không hợp lệ.
9. Prompt có page number và quy tắc không bịa.
10. Không đưa API key vào trace.

Các test không gọi API thật mặc định.

Dùng mock cho LLM client trong unit test.

## 24. README chạy dự án

Trong `codebase/visual-slide-assistant/README.md`, viết đầy đủ:

### Cài đặt

    python -m venv .venv

Windows PowerShell:

    .venv\Scripts\Activate.ps1

Cài dependencies:

    pip install -r requirements.txt

Tạo file môi trường:

    copy .env.example .env

Sinh PDF demo:

    python scripts/generate_demo_pdf.py

Chạy ứng dụng:

    streamlit run app.py

Chạy test:

    pytest

Chạy golden set:

    python scripts/run_golden_set.py

README phải giải thích:

- Phần nào chạy AI thật.
- Phần nào là mock.
- Cách cấu hình API key.
- Cách AI biết trang hiện tại.
- Cách tạo PDF demo.
- Cách chạy eval.
- Những giới hạn của prototype.
- Không commit key và dữ liệu nhạy cảm.

## 25. Cập nhật file repo cấp cao

Tạo hoặc bổ sung `README.md` cấp repo nhưng không xóa nội dung quan trọng hiện có.

Thêm:

- Tên prototype.
- Problem statement ngắn.
- Cách chạy.
- Link tương đối tới `codebase/visual-slide-assistant/README.md`.
- Ghi rõ đây là prototype mô phỏng VLearn, chưa tích hợp production.

Tạo bản nháp `spec.md` theo `03-template-ai-spec.md`.

Có thể điền:

- Problem statement.
- Lát cắt.
- Non-goals.
- Automation.
- Bốn lớp chỗ khó.
- Bốn đường đi.
- Quality bar dự kiến.

Không được tự bịa:

- Số người khảo sát.
- Tỷ lệ xác nhận.
- Quote người dùng.
- Kết quả validation.
- Kết quả eval chưa chạy.
- Tên willing users.

Các phần đó phải ghi:

    TODO — nhóm bổ sung từ evidence thật.

## 26. Nguyên tắc thiết kế cần thể hiện

Áp dụng ít nhất các nguyên tắc sau và ghi rõ vị trí trong `spec.md`:

1. **Make clear what the system can do**  
    Giao diện nói rõ hệ thống chỉ phân tích trang hiện tại.

2. **Make clear how well the system can do it**  
    Hiển thị confidence và limitations.

3. **Support efficient invocation**  
    Có nút hỏi nhanh và tự dùng trang hiện tại.

4. **Support correction**  
    Người dùng có thể sửa câu trả lời.

5. **Scope services when in doubt**  
    Không đủ căn cứ thì từ chối có hướng dẫn.

6. **Show contextually relevant information**  
    Hiển thị trang đang được dùng làm context.

## 27. Thứ tự triển khai

Hãy triển khai theo đúng thứ tự sau:

### Giai đoạn 1: Skeleton

- Tạo cấu trúc thư mục.
- Tạo requirements.
- Tạo `.env.example`.
- Tạo giao diện upload và chuyển trang.

### Giai đoạn 2: PDF pipeline

- Đọc PDF.
- Đếm trang.
- Render trang hiện tại.
- Trích xuất text.
- Cache kết quả hợp lý.

### Giai đoạn 3: AI integration

- Xây prompt.
- Xây response schema.
- Gọi multimodal LLM.
- Parse và validate kết quả.
- Hiển thị kết quả có cấu trúc.

### Giai đoạn 4: Risk paths

- Low-confidence.
- Không đủ context.
- Ngoài phạm vi.
- Correction.

### Giai đoạn 5: Demo data và eval

- Sinh PDF demo.
- Tạo ground truth.
- Tạo 20 golden cases.
- Tạo eval runner.
- Tạo trace.

### Giai đoạn 6: Test và tài liệu

- Chạy unit test.
- Chạy ứng dụng.
- Chạy ít nhất một real AI call nếu key tồn tại.
- Ghi rõ nếu chưa thể chạy real call vì môi trường chưa có key.
- Hoàn thiện README và spec draft.

## 28. Tiêu chí nghiệm thu kỹ thuật

Prototype chỉ được coi là hoàn thành khi:

- [ ] Ứng dụng khởi động bằng một lệnh.
- [ ] Có thể tải PDF.
- [ ] Có thể chuyển trang.
- [ ] Trang hiện tại được hiển thị rõ.
- [ ] Câu hỏi “trang này” dùng đúng trang hiện tại.
- [ ] Câu hỏi “trang 4” dùng đúng trang 4.
- [ ] Chỉ ảnh của trang mục tiêu được gửi đến AI.
- [ ] Có ít nhất một lời gọi multimodal LLM thật khi có API key.
- [ ] Kết quả có main message, insight, evidence, confidence và limitations.
- [ ] Không đọc được dữ liệu thì không tự đoán.
- [ ] Có correction flow.
- [ ] Có PDF demo tự sinh.
- [ ] Có golden set ít nhất 20 case.
- [ ] Có eval runner.
- [ ] Có unit test.
- [ ] Không có API key trong source code.
- [ ] Không có dữ liệu thật bị copy vào codebase.
- [ ] README mô tả đầy đủ cách chạy.
- [ ] `spec.md` không chứa evidence hoặc kết quả giả.

## 29. Yêu cầu khi hoàn thành

Sau khi code xong:

1. Chạy test và báo kết quả.

2. Chạy script sinh PDF demo.

3. Kiểm tra ứng dụng khởi động được.

4. Liệt kê toàn bộ file đã tạo hoặc sửa.

5. Nêu rõ phần nào là:

    - Working.
    - Mock.
    - Chưa thực hiện.

6. Nêu các lệnh chính xác tôi cần chạy trên Windows PowerShell.

7. Không tuyên bố AI call thật đã thành công nếu chưa có API key hoặc chưa chạy được.

8. Không tạo số liệu khảo sát, quote hoặc validation giả.

9. Không thêm tính năng ngoài phạm vi trước khi hoàn thành toàn bộ tiêu chí nghiệm thu.

10. Ưu tiên một flow ổn định, dễ giải thích và demo được hơn giao diện phức tạp.
