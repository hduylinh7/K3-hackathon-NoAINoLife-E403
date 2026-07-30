# AI SPEC — Smart Context Routing (Summary Across Multiple Slides) · Nhóm [Điền Tên/Số] · Zone [Điền Zone]

Hướng: [x] A — VLearn  [ ] B — Trợ lý Học viên  [ ] C — Làn mở
Loại: [x] Tối ưu tính năng có sẵn  [ ] Tính năng mới

## §1. User & Job
- **Job executor + workflow**: Học viên đang trong quá trình ôn tập/cuối buổi học. Workflow: Xem lại video/slide -> Muốn hệ thống hóa kiến thức -> Mở khung chat AI Tutor để hỏi tổng hợp.
- **Core JTBD**: Yêu cầu hệ thống tóm tắt hoặc tổng hợp kiến thức trải dài qua nhiều phần của một bài học để có cái nhìn bao quát.
- **Problem statement**: AI Tutor hiện tại chỉ có khả năng tìm kiếm cục bộ (local search) qua Vector DB, dẫn đến việc khi nhận câu hỏi tổng hợp, AI thường trả lời thiếu ý hoặc từ chối trả lời vì "không tìm thấy nội dung tóm tắt sẵn".
- **Evidence**:
  - Khai thác từ file `chat_history_anonymized_for_hackathon.csv` (Dòng 11375).
  - **Ví dụ nguyên văn**: 
    - *User*: "tóm gọn những nội dung quan trọng nhất trong day 04 này"
    - *AI*: "Hiện tại dữ liệu bài giảng cho ngày 04 chưa có nội dung tóm tắt sẵn. Bạn có thể cho mình biết cụ thể hơn..." (AI từ chối trả lời và bắt ép user phải hỏi chi tiết).

## §2. Impact & quyết định chọn
- **Bảng impact**:
  | Ứng viên                        | Số người gặp       | Tần suất | Tốn gì mỗi lần          | Khả thi (1.5 days) | Chọn?  |
  | ------------------------------- | ------------------ | -------- | ----------------------- | ------------------ | ------ |
  | 1. Lỗi không đọc highlight      | Trung bình         | Vừa      | Mất mạch học tập        | Rất cao            | Không  |
  | 2. Hỏi giá khóa học (Logistics) | Ít                 | Thấp     | Phiền TA                | Cao                | Không  |
  | **3. Lỗi câu hỏi tổng hợp**     | Nhiều (lúc ôn tập) | Cao      | Ức chế, phải tự đọc lại | Rất cao            | **CÓ** |
- **Ứng viên ĐÃ LOẠI + vì sao**: Loại ứng viên 1 (Lỗi highlight) vì khó tìm bằng chứng trong log text hiện tại. Loại ứng viên 2 vì AI Tutor học thuật không nên ôm đồm việc sale.
- **Ứng viên CHỌN + vì sao**: Chọn 3 vì đây là điểm yếu cốt lõi của RAG, bằng chứng cực kỳ rõ ràng trong log, và giải pháp kỹ thuật (Intent Routing) rất thông minh, phù hợp với tiêu chí Hackathon.

## §3. Giải pháp tương tự đã nghiên cứu
- **NotebookLM**: Flow: Bỏ toàn bộ tài liệu vào và chat. Đáng học: Luôn có citation (trích dẫn) bên cạnh mỗi câu. Đáng né: Không có UI phù hợp cho lúc đang học bài (chỉ phù hợp lúc tự nghiên cứu độc lập). Mình khác gì: Tích hợp ngay vào UI học tập hiện tại (VLearn), tự động routing mà không cần người dùng tự phân loại.

## §4. Thiết kế
- **Lát cắt MỘT CÂU**: Nhận diện intent là câu hỏi tổng hợp -> Quyết định đổi chiến lược: Bỏ qua Vector DB, nhét Full Transcript vào Prompt -> Trả lời bao quát có kèm trích dẫn trang.
- **Non-goals**: (1) Không sửa đổi Vector Database hiện tại của khoá học. (2) Không làm tính năng Voice/Audio. (3) Không làm tính năng lưu lịch sử chat dài hạn (chỉ tập trung vào 1 lượt hỏi-đáp).
- **Mức prototype nhắm tới**: [ ] Sketch [x] Mock [x] Working — Giao diện Mock tĩnh (HTML/CSS), Logic phân luồng bằng AI thật (Python API).
- **Automation**: [x] conditional — Lý do theo cost-of-error: Đa số case học viên hỏi là vô thưởng vô phạt, nếu AI phân loại nhầm giữa "Chi tiết" và "Tổng hợp" thì sai số cũng rất rẻ (người dùng tự gõ lại câu hỏi rõ hơn).
- **§4b. Nguyên tắc đã áp dụng**:
  | Nguyên tắc                        | Áp cụ thể vào đâu trong prototype                                                                       |
  | --------------------------------- | ------------------------------------------------------------------------------------------------------- |
  | G1 - Rõ ràng hệ thống làm được gì | UI hiển thị Badge: `[Global Query - Reading Full Document]` để user biết AI đang làm gì.                |
  | G10 - Thu hẹp phạm vi             | Khi User hỏi một câu quá rộng (VD: Tóm tắt khoá học), AI sẽ từ chối và xin thu hẹp lại trong 1 bài học. |
  | G11 - Giải thích vì sao           | Trả lời luôn kèm theo citation `[Trang X]` để học viên hiểu tại sao AI nói vậy.                         |

## §5. Kiểu lỗi — 4 lớp chỗ khó + kịch bản
1. **Nguồn sự thật**: AI tự bịa (Hallucination) ý tóm tắt không có trong bài. -> Giải pháp: System prompt ép buộc "KHÔNG sử dụng kiến thức bên ngoài, chỉ tóm tắt từ tài liệu được cung cấp".
2. **Mơ hồ**: Học viên gõ "Tóm tắt" nhưng không nói tóm tắt bài nào. -> Giải pháp: Tự động ngầm định lấy tài liệu của trang học hiện tại (Day 04).
3. **Ngoài phạm vi**: Học viên yêu cầu AI "tóm tắt toàn bộ khóa học để đi thi luôn cho nhanh". -> Giải pháp: Xin lỗi và từ chối.
4. **Đặc thù domain**: Sai một khái niệm kỹ thuật cốt lõi (VD: giải thích nhầm Function Calling). -> Giải pháp: Bắt buộc gắn thẻ Citation để học viên đối chiếu với nguồn gốc tài liệu.

## §6. Bốn đường đi của trải nghiệm
- **Happy path**: Gõ "Tóm tắt phần Function Calling" -> AI nhận diện Global -> Đọc full text -> Trả lời + 3 trích dẫn nguồn.
- **Low-confidence**: Gõ lủng củng -> Nhận diện Local (default) -> Trả lời ngắn, nếu thiếu thông tin thì báo lỗi lịch sự.
- **Failure**: Học viên đòi tóm tắt bài Day 05 (trong khi đang ở trang Day 04) -> AI báo chưa có dữ liệu.

## §7. Kiểm thử
- **Chiều chất lượng**: Tỉ lệ nhận diện đúng Intent (Tổng hợp vs Chi tiết); Độ bao phủ (Cover được bao nhiêu % ý chính so với đáp án mẫu của TA).
- **Golden set**: (Sẽ điền 20 câu hỏi vào file `eval/golden-set.json` sau).
- **Quality bar**: "Đạt khi ≥ 90% nhận diện đúng Intent, và ≥ 80% câu trả lời có chứa Citation đúng chỗ".

## §8. Phân công & kế hoạch
- (Các bạn tự điền tên vào đây: Ai lo spec, ai làm prompt, ai code logic API, ai đứng nói demo).
- **Willing users**: (Cần tìm 3 bạn lớp bên cạnh để nhờ test).

## §9. Changelog
| Thời điểm | Đổi gì                    | Vì sao (trỏ về feedback/case nào)               |
| --------- | ------------------------- | ----------------------------------------------- |
| Mới tạo   | Cấu trúc lại toàn bộ Spec | Theo hướng dẫn và bằng chứng tìm thấy trong CSV |
