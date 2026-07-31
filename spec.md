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

Prototype chỉ được xem là đạt yêu cầu khi vượt qua toàn bộ các tiêu chí sau trên bộ kiểm thử tối thiểu **30 tình huống**, bao gồm:

* Câu hỏi có bôi đen;
* Câu hỏi không bôi đen;
* Bôi đen nội dung trên nhiều trang;
* Tạo Quiz;
* Lỗi mạng;
* Lỗi API.

### Quality Bar 1 — Context Capture

* Hệ thống phải lấy đúng nội dung văn bản mà học viên đã bôi đen trên PDF.
* Tỷ lệ lấy đúng toàn bộ hoặc đúng phần nội dung có ý nghĩa phải đạt ít nhất **95%** trên bộ kiểm thử.
* Ngữ cảnh bôi đen phải được gửi kèm số trang nguồn tương ứng.
* Không được lấy nhầm nội dung từ trang khác khi người dùng chỉ bôi đen trên một trang.

**Cách kiểm thử:** So sánh `selectedText` và số trang được gửi trong request với đoạn văn bản mà người kiểm thử đã chọn thủ công.

---

### Quality Bar 2 — Grounded Answer

* Với câu hỏi có bôi đen, câu trả lời phải tập trung vào đoạn được chọn, không được thay thế bằng nội dung không liên quan từ toàn bộ tài liệu.
* Ít nhất **90%** câu trả lời phải đúng trọng tâm theo đánh giá thủ công.
* Ít nhất **90%** câu trả lời phải hiển thị đúng đoạn trích dẫn hoặc số trang chứa ngữ cảnh được sử dụng.
* Khi tài liệu không chứa đủ thông tin, AI phải nói rõ giới hạn thay vì tự tạo thông tin.

**Cách kiểm thử:** Chấm từng câu trả lời theo ba tiêu chí:

1. Đúng ngữ cảnh;
2. Đúng nội dung;
3. Đúng nguồn trích dẫn.

---

### Quality Bar 3 — Context Routing

* Khi có nội dung bôi đen, hệ thống phải ưu tiên nội dung đó làm ngữ cảnh chính.
* Khi không có nội dung bôi đen, hệ thống phải sử dụng nội dung của trang học viên đang xem.
* Chỉ sử dụng tìm kiếm trên toàn bộ tài liệu khi ngữ cảnh của trang hiện tại không đủ để trả lời.
* Tỷ lệ định tuyến đúng luồng phải đạt ít nhất **95%** trên các tình huống kiểm thử.

**Cách kiểm thử:** Kiểm tra request gửi đến backend và log loại ngữ cảnh được chọn:

* `highlight`;
* `current_page`;
* `whole_document`.

---

### Quality Bar 4 — Quiz Validity

* Ít nhất **95%** request tạo Quiz phải trả về đúng cấu trúc dữ liệu mà frontend có thể hiển thị.
* Mỗi bộ Quiz phải có đúng **3 câu hỏi**.
* Mỗi câu hỏi phải có:

  * Nội dung câu hỏi;
  * Đúng 4 lựa chọn A, B, C, D;
  * Một và chỉ một đáp án đúng;
  * Lời giải phù hợp với đáp án;
  * Thông tin trang hoặc đoạn kiến thức được sử dụng.
* Ít nhất **90%** câu hỏi phải có thể trả lời trực tiếp từ nội dung tài liệu và không chứa kiến thức bịa đặt.

**Cách kiểm thử:** Kiểm tra bằng JSON Schema trước khi trả dữ liệu về frontend, kết hợp đánh giá thủ công nội dung câu hỏi.

---

### Quality Bar 5 — API Reliability & Fallback

* Ít nhất **95%** request hợp lệ phải nhận được phản hồi thành công trong điều kiện mạng và API hoạt động bình thường.
* Khi OpenRouter lỗi, timeout hoặc hết quota, hệ thống phải tự động chuyển sang Gemini.
* Cơ chế fallback phải hoạt động thành công trong ít nhất **90%** tình huống lỗi được mô phỏng.
* Không được hiển thị API key, stack trace hoặc thông tin kỹ thuật nhạy cảm cho người dùng.
* Khi cả hai nhà cung cấp đều thất bại, giao diện phải hiển thị thông báo dễ hiểu và cho phép người dùng thử lại.

**Cách kiểm thử:** Mô phỏng các lỗi:

* `401 Unauthorized`;
* `429 Too Many Requests`;
* `500 Internal Server Error`;
* Timeout;
* Mất kết nối mạng.

---

### Quality Bar 6 — Response Time

* Thao tác bôi đen phải cập nhật thanh trạng thái trong vòng **300 ms**.
* Trang PDF đang xem phải được cập nhật trong vòng **500 ms** sau khi người dùng cuộn ổn định.
* Câu trả lời AI đầu tiên phải bắt đầu hiển thị trong vòng **10 giây** với ít nhất **90%** request hợp lệ.
* Quiz phải được hiển thị trong vòng **15 giây** với ít nhất **90%** request hợp lệ.

**Cách kiểm thử:** Đo thời gian từ lúc người dùng thực hiện hành động đến lúc giao diện hoặc API bắt đầu phản hồi.

---

### Quality Bar 7 — UI State & Cleanup

* Sau khi gửi câu hỏi thành công, nội dung bôi đen và nét vẽ tạm thời phải được dọn dẹp đúng theo thiết kế.
* Nút `Xóa bôi đen` và `Xóa nét vẽ` phải hoạt động trên tất cả các trang.
* Việc dọn dẹp không được xóa nội dung PDF hoặc làm thay đổi tài liệu gốc.
* Khi request gửi thất bại, nội dung bôi đen không nên bị mất trước khi người dùng có thể thử lại.
* Tất cả các ca kiểm thử dọn dẹp giao diện bắt buộc phải vượt qua.

---

### Quality Bar 8 — Error Handling

Hệ thống phải xử lý được các trường hợp:

* Không có văn bản được chọn;
* Trang PDF không có TextLayer;
* File PDF lỗi hoặc không đọc được;
* Phản hồi AI không đúng JSON;
* Hết quota;
* Timeout;
* Mất kết nối mạng.

Mỗi lỗi phải đáp ứng các yêu cầu sau:

* Có thông báo cụ thể, dễ hiểu;
* Có hướng dẫn hành động tiếp theo;
* Không làm ứng dụng bị treo;
* Không gây màn hình trắng;
* Không làm mất toàn bộ trạng thái học tập.

---

### Tiêu chí nghiệm thu cuối cùng

Prototype được coi là đạt Quality Bar khi:

1. Không còn lỗi nghiêm trọng làm ứng dụng bị treo hoặc không thể tiếp tục sử dụng.
2. Toàn bộ luồng chính gồm hỏi theo đoạn bôi đen, hỏi theo trang, tạo Quiz và fallback API đều hoạt động.
3. Tất cả tiêu chí bắt buộc đạt ngưỡng đã quy định.
4. Các trường hợp không đạt phải được ghi lại trong test report, kèm nguyên nhân và mức độ ảnh hưởng.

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
