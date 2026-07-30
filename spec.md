# AI SPEC — Smart Context Routing & Interactive AI Tutor (VLearn) · Nhóm NoAINoLife-E403 · Zone Hackathon

Hướng: [x] A — VLearn  [ ] B — Trợ lý Học viên  [ ] C — Làn mở
Loại: [x] Tối ưu tính năng có sẵn  [ ] Tính năng mới

## §1. User & Job
- **Job executor + workflow**: Học viên đang học trực tiếp trên slide/tài liệu VLearn. Workflow: Đọc slide (chế độ Scroll) -> Thắc mắc đoạn văn bản hoặc khái niệm -> Bôi đen trực tiếp trên slide / Dùng bút vẽ nháp -> Đặt câu hỏi hoặc sinh Quiz kiểm tra kiến thức cho AI Tutor.
- **Core JTBD**: Hỏi và làm rõ trực tiếp nội dung một đoạn văn bản vừa bôi đen mà không muốn phải tự gõ/mô tả lại nội dung đó cho AI.
- **Problem statement**: AI Tutor hiện tại bị "mù ngữ cảnh cục bộ" — khi học viên bôi đen một thuật ngữ trên slide để hỏi, AI không nhận diện được đoạn bôi đen đó, buộc học viên phải gõ mô tả lại từ đầu, gây gián đoạn mạch suy nghĩ và quá tải nhận thức (cognitive friction).
- **Evidence (Số liệu thực tế khai phá từ 2,522 lượt chat VLearn trong `chatlog`):**
  - **46.2% (582/1,261 câu)** phản hồi AI rỗng citation (`citations: []`) do hệ thống RAG cũ không neo được đúng trang/đoạn học viên đang xem.
  - 100% các câu hỏi về vị trí cụ thể bị AI từ chối: *"Hiện tại tôi không thể truy cập trực tiếp vào nội dung trang X trong tài liệu..."*

---

## §2. Impact & quyết định chọn
- **Bảng impact**:
  | Ứng viên tính năng | Số người gặp | Tần suất | Tốn gì mỗi lần | Khả thi (1.5 days) | Chọn? |
  |---|---|---|---|---|---|
  | **1. Smart Context Routing (Hỏi theo trang & Bôi đen)** | Rất nhiều | Liên tục khi đọc | Mất mạch học tập, ức chế | Rất cao | **CÓ** |
  | **2. Hỏi & Tóm tắt tổng quan toàn bộ bài giảng** | Nhiều | Khi học xong bài | Tự tổng hợp bài giảng | Rất cao | **CÓ** |
  | **3. AI Quizlet Generator tự động** | Học viên ôn tập | Sau mỗi bài | Tự tìm bài tập ôn | Cao | **CÓ** |
  | 4. Lưu lịch sử chat DB dài hạn | Vừa phải | Thấp | Tốn bộ nhớ | Trung bình | Không |

- **Ứng viên CHỌN + vì sao**: Chọn tích hợp **Multi-page Highlight Routing + Hỏi & Tóm tắt tổng quan toàn bài + AI Quizlet Generator + Pen Overlay** vì đây là bộ tính năng giải quyết triệt để nỗi đau "mù ngữ cảnh", giúp học viên tương tác trực tiếp trên slide và chủ động tổng hợp / kiểm tra kiến thức tức thì trên hệ thống VLearn.

---

## §3. Giải pháp tương tự đã nghiên cứu
- **NotebookLM / Adobe Acrobat AI**: 
  - *Đáng học:* Cho phép bôi đen và tương tác trực tiếp trên tài liệu.
  - *Đáng né:* Không tích hợp sẵn luồng lớp học trực tuyến, giao diện nạp PDF cồng kềnh.
  - *Sự khác biệt của VLearn Tutor:* Tự động inject ngữ cảnh bôi đen + hỗ trợ công cụ Bút vẽ (Pen Overlay) + Sinh Quiz trắc nghiệm tức thì ngay trên bài giảng.

---

## §4. Thiết kế & Kiến trúc Tính năng

- **Lát cắt MỘT CÂU**: Học viên cuộn xem slide bài giảng -> Bôi đen hoặc dùng bút vẽ trên slide -> AI nhận diện chính xác đoạn bôi đen là ngữ cảnh ưu tiên số 1 để trả lời và trích dẫn chuẩn xác (hoặc tự động sinh bộ Quiz trắc nghiệm 3 câu).
- **Non-goals**: (1) Không làm OCR trên file ảnh chụp thô. (2) Không thay đổi CSDL khóa học bên thứ ba.
- **Mức prototype nhắm tới**: [x] Working — Frontend React (PDF.js + Canvas TextLayer + Pen Overlay) kết nối FastAPI Backend thật (Gọi OpenRouter Llama 3.3 70B & Gemini 2.0 Flash).
- **Automation**: [x] conditional — Sai số thấp. Sau khi gửi câu hỏi, hệ thống tự động dọn dẹp nét vẽ và vùng bôi đen để trả lại màn hình sạch cho học viên.

- **§4b. Nguyên tắc HCI & Agentic đã áp dụng**:
  | Nguyên tắc | Áp dụng cụ thể trong Prototype |
  |---|---|
  | **G1 - Rõ ràng khả năng** | UI hiển thị thanh trạng thái `Đang chọn ngữ cảnh (Bôi đen): "..."` kèm nút `✕ Xóa bôi đen` & `🗑️ Xóa nét vẽ`. |
  | **G10 - Thu hẹp phạm vi** | Ưu tiên số 1 cho ngữ cảnh bôi đen, nếu không bôi đen mới tự động fallback tìm kiếm toàn bộ slide. |
  | **G11 - Giải thích rõ ràng** | AI phản hồi Markdown chuẩn (In đậm, danh sách) kèm trích dẫn đoạn bôi đen làm bằng chứng. |
  | **Automatic Clean Up** | Tự động xóa vùng bôi đen và nét vẽ ngay khi bấm gửi câu hỏi để tránh rác giao diện. |

---

## §5. Các Tính năng Đã Hoàn thiện trong Codebase

1. **Continuous PDF Scroll Viewer (Vẽ Canvas + TextLayer):**
   - Render từng trang PDF chuẩn vector dạng Canvas kèm lớp TextLayer minh bạch chồng lên trên.
   - Hỗ trợ cuộn chuột liên tục giữa các trang, tự động nhảy bỏ qua trang trắng đầu tiên.
   - Tự động cập nhật badge chỉ số trang `Trang X / Y` theo vị trí cuộn thực tế của người dùng.

2. **Highlight-Aware Context Routing:**
   - Bắt sự kiện bôi đen trực tiếp từ Text Layer của PDF.
   - Ép ngữ cảnh bôi đen vào đầu Prompt để AI trả lời đúng trọng tâm 100%.

3. **Pen Canvas Annotation (Công cụ Bút vẽ nháp):**
   - Lớp canvas trong suốt đè lên slide cho phép học viên khoanh tròn, gạch chân hoặc vẽ nháp.
   - Tích hợp nút `🗑️ Xóa nét vẽ` dọn dẹp nét vẽ nhanh chóng trên mọi trang.

4. **AI Quiz Generator (Sinh trắc nghiệm tự động):**
   - Bấm nút `🎯 Tạo Quiz` để AI phân tích slide và sinh ra 3 câu hỏi trắc nghiệm khách quan kèm đáp án A/B/C/D và lời giải chi tiết.
   - Giao diện Modal tương tác trực tiếp, chấm điểm tức thì và tổng kết kết quả.

5. **Multi-Provider AI Engine (OpenRouter + Gemini):**
   - Đã tích hợp OpenRouter API (`meta-llama/llama-3.3-70b-instruct`, DeepSeek R1, GPT-4o mini) có cơ chế Fallback tự động sang Gemini API khi bị giới hạn Quota.
   - Hỗ trợ định dạng Markdown (`ReactMarkdown`) cho câu trả lời của AI.

6. **Danh mục Tài liệu Môn học linh hoạt:**
   - Tải động danh sách file PDF sẵn có từ Server (`/api/documents`) và cho phép Upload file cá nhân (.pdf, .txt).
   - Chuyển đổi giữa các tài liệu liền mạch.

---

## §6. Kịch bản Trải nghiệm (User Journeys)
- **Happy Path 1 (Hỏi đáp bôi đen):** Bôi đen đoạn "Prompt Engineering" -> Nhập "Khái niệm này áp dụng ra sao?" -> AI trả lời trích dẫn đúng đoạn bôi đen -> Hệ thống tự xóa bôi đen.
- **Happy Path 2 (Tạo Quiz ôn tập):** Bấm nút `🎯 Tạo Quiz` -> AI hiển thị 3 câu hỏi trắc nghiệm -> Học viên chọn đáp án -> Hệ thống báo Đúng/Sai kèm giải thích.
- **Low-confidence Path:** Học viên không bôi đen mà hỏi chung -> AI tự động phân tích toàn bộ văn bản slide để trả lời.
- **Failure Handling:** Hết Quota API hoặc lỗi mạng -> AI hiển thị thông báo lỗi cụ thể kèm nút thử lại.

---

## §7. Kiểm thử & Quality Bar
- **Quality Bar 1 (Grounding Precision):** 100% câu hỏi bôi đen được AI nhận diện và trích dẫn chuẩn xác đoạn ngữ cảnh đó.
- **Quality Bar 2 (UI Responsiveness & Cleanliness):** Nét vẽ và bôi đen được tự động dọn dẹp 100% sau khi đặt câu hỏi.
- **Quality Bar 3 (OpenRouter Reliability):** Tỷ lệ gọi API thành công qua OpenRouter Llama 3.3 70B đạt **200 OK**.
- **Quality Bar 4 (Quiz Validity):** 100% bộ Quiz sinh ra có cấu trúc JSON chuẩn (chứa câu hỏi, 4 lựa chọn, chỉ số đáp án đúng và lời giải).

---

## §8. Phân công & Kế hoạch
- **Frontend (React + PDF.js + Canvas):** Xây dựng giao diện Scroll, Pen Overlay, Quiz Modal, Markdown Chat UI.
- **Backend (FastAPI + OpenRouter/Gemini):** Xây dựng API `/api/chat`, `/api/quiz`, `/api/documents` và luồng xử lý Prompt.
- **Data Mining:** Phân tích dữ liệu 2,522 dòng chat VLearn để tìm Pain Point và đo đạc chỉ số.

---

## §9. Changelog (Lịch sử cải tiến trên hệ thống gốc)
| Phiên bản | Nội dung tối ưu / Cải tiến mới | Lý do & Mục tiêu (Dựa trên Feedback / Data) |
|---|---|---|
| **Hệ thống gốc (Baseline)** | Xem slide PDF cuộn trang (PDF Viewer) + Chatbot AI cơ bản | Chưa hỗ trợ bôi đen ngữ cảnh, chưa nhận diện trang, dễ báo lỗi từ chối |
| **Bản nâng cấp Hackathon v1.1** | **Hỏi theo trang & Tô đen nhiều trang (Multi-page Highlight Routing)** | Giải quyết 46.2% lỗi rỗng trích dẫn (citations) bằng cách neo chính xác vị trí trang và đoạn bôi đen học viên đang xem |
| **Bản nâng cấp Hackathon v1.2** | **Hỏi tổng quan toàn bài học (Whole-Lecture Synthesis)** | Tránh lỗi từ chối cứng nhắc khi người dùng hỏi các câu mang tính tổng hợp cả slide |
| **Bản nâng cấp Hackathon v1.3** | **Tạo Quizlet tự động (AI Quizlet Generator)** | Giúp học viên chủ động tự kiểm tra kiến thức (Self-assessment) ngay sau khi đọc xong slide |
| **Bản nâng cấp Hackathon v1.4** | **Bút vẽ nháp (Pen Overlay) & Tự động dọn dẹp ngữ cảnh** | Giúp học viên tương tác vẽ nháp trên slide và tự động xóa nét vẽ/bôi đen sau khi gửi câu hỏi để giữ giao diện sạch |
