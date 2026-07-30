# AI SPEC — Smart Context Routing (Highlight-Aware AI Tutor) · Nhóm [Điền Tên/Số] · Zone [Điền Zone]

Hướng: [x] A — VLearn  [ ] B — Trợ lý Học viên  [ ] C — Làn mở
Loại: [x] Tối ưu tính năng có sẵn  [ ] Tính năng mới

## §1. User & Job
- **Job executor + workflow**: Học viên đang học trực tiếp trên slide/tài liệu VLearn. Workflow: Đọc slide -> Thắc mắc một đoạn văn bản cụ thể -> Bôi đen đoạn đó -> Đặt câu hỏi cho AI Tutor.
- **Core JTBD**: Hỏi và làm rõ trực tiếp nội dung một đoạn văn bản vừa bôi đen mà không muốn phải tự gõ/mô tả lại nội dung đó cho AI.
- **Problem statement**: AI Tutor hiện tại đôi khi bỏ qua tín hiệu bôi đen của học viên, thực hiện retrieval sai đoạn hoặc trả lời "không tìm thấy", bắt học viên phải tự mô tả lại nội dung đã bôi đen làm gián đoạn quá trình học.
- **Evidence**:
  - Khai thác từ dữ liệu quan sát và phản hồi của học viên trên VLearn.
  - **Ví dụ nguyên văn**: Học viên bôi đen một thuật ngữ chuyên ngành trên slide và hỏi "cái này là gì?", AI trả lời "Chào bạn, hiện tại hệ thống chưa trích xuất được nội dung cụ thể... bạn có thể cho mình biết cụ thể hơn..." (AI bỏ qua tín hiệu bôi đen).

## §2. Impact & quyết định chọn
- **Bảng impact**:
  | Ứng viên | Số người gặp | Tần suất | Tốn gì mỗi lần | Khả thi (1.5 days) | Chọn? |
  |---|---|---|---|---|---|
  | **1. Lỗi bỏ qua/retrieve sai đoạn bôi đen** | Rất nhiều | Liên tục khi đọc | Mất mạch học tập, ức chế | Rất cao | **CÓ** |
  | 2. Hỏi giá khóa học (Logistics) | Ít | Thấp | Phiền TA | Cao | Không |
  | 3. Lỗi câu hỏi tổng hợp | Nhiều | Trung bình | Tự đọc lại | Cao | Không |
- **Ứng viên CHỌN + vì sao**: Chọn 1 vì đây là hành vi học tập tần suất cao nhất của học viên trên VLearn (bôi đen + hỏi), giải quyết được nỗi đau gián đoạn trải nghiệm học tập ngay lập tức.

## §3. Giải pháp tương tự đã nghiên cứu
- **NotebookLM**: Flow: Cho phép highlight và hỏi trực tiếp trên tài liệu. Đáng học: Giữ nguyên ngữ cảnh bôi đen khi trả lời. Đáng né: Không tích hợp sẵn luồng học trực tuyến. Mình khác gì: Tự động inject ngữ cảnh bôi đen trực tiếp vào câu hỏi trên giao diện VLearn.

## §4. Thiết kế
- **Lát cắt MỘT CÂU**: Học viên bôi đen một đoạn văn bản trên slide và đặt câu hỏi -> AI nhận diện đoạn bôi đen là ngữ cảnh ưu tiên số 1 -> Trả lời chính xác có trích dẫn đúng đoạn bôi đen đó.
- **Non-goals**: (1) Không làm tính năng OCR trên hình ảnh slide. (2) Không làm tính năng lưu lịch sử chat dài hạn. (3) Không thay đổi cơ sở dữ liệu khóa học.
- **Mức prototype nhắm tới**: [ ] Sketch [ ] Mock [x] Working — Frontend React kết nối FastAPI Backend thật gọi Gemini API.
- **Automation**: [x] conditional — Lý do theo cost-of-error: Sai số thấp, nếu AI chưa hiểu đúng đoạn bôi đen thì học viên có thể bôi lại hoặc gõ bổ sung câu hỏi.
- **§4b. Nguyên tắc đã áp dụng**:
  | Nguyên tắc | Áp cụ thể vào đâu trong prototype |
  |---|---|
  | G1 - Rõ ràng hệ thống làm được gì | UI hiển thị thẻ `Ngữ cảnh: Bôi đen "..."` ngay trên tin nhắn người dùng. |
  | G10 - Thu hẹp phạm vi | Nếu câu hỏi không liên quan đến đoạn bôi đen, AI sẽ báo và chuyển sang tìm toàn bài. |
  | G11 - Giải thích vì sao | Trả lời trích dẫn chính xác nội dung đoạn bôi đen để chứng minh căn cứ. |

## §5. Kiểu lỗi — 4 lớp chỗ khó + kịch bản
1. **Nguồn sự thật**: AI trả lời đoạn bôi đen bằng kiến thức sai hoặc không có trong bài. -> Solution: Prompt ép chặt "Ưu tiên giải thích từ chính đoạn bôi đen và tài liệu bài học".
2. **Mơ hồ**: Học viên bôi đen quá ngắn (1 từ mơ hồ như "nó") và hỏi "cái này nghĩa là gì?". -> Solution: AI yêu cầu bôi đen cả câu hoặc tự động lấy 1-2 câu xung quanh làm ngữ cảnh.
3. **Ngoài phạm vi**: Bôi đen một đoạn tiếng Anh và yêu cầu dịch thơ. -> Solution: Lịch sự từ chối và khuyên tập trung vào nội dung học thuật.
4. **Đặc thù domain**: Sai thuật ngữ chuyên môn. -> Solution: Bắt buộc giữ nguyên từ khóa chuyên ngành trong câu trả lời.

## §6. Bốn đường đi của trải nghiệm
- **Happy path**: Bôi đen đoạn "Function calling" -> Hỏi "Giải thích đoạn này" -> AI trả lời chính xác dựa trên đoạn bôi đen + trích dẫn.
- **Low-confidence**: Bôi đen không rõ ràng -> AI thông báo và trả lời dựa trên toàn bộ slide.
- **Failure**: Lỗi kết nối API -> Hệ thống hiện thông báo lỗi cụ thể để học viên thử lại.

## §7. Kiểm thử
- **Chiều chất lượng**: Tỉ lệ AI sử dụng đúng đoạn bôi đen để trả lời (Target: >= 90%).
- **Quality bar**: "Đạt khi >= 90% câu hỏi có bôi đen trả lời đúng trọng tâm đoạn bôi đen".

## §8. Phân công & kế hoạch
- Team phân công: Code React/FastAPI & Viết Spec.

## §9. Changelog
| Thời điểm | Đổi gì | Vì sao (trỏ về feedback/case nào) |
|---|---|---|
| Mới cập nhật | Chuyển Spec sang Highlight-Aware | Khớp với tính năng sản phẩm Working thực tế |
