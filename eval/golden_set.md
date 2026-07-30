# Bộ Câu Hỏi Kiểm Thử (Golden Set)
Tổng số câu hỏi: **20**

Mục tiêu kiểm thử: Đánh giá khả năng "Smart Context Routing" (Điều hướng ngữ cảnh bôi đen) và "Tạo Quiz" của hệ thống VLearn AI Tutor.

## 1. Nhóm câu hỏi đi đúng luồng (Happy Path - Trả lời theo đoạn bôi đen)
1. **Đầu vào:** Bôi đen "kỹ thuật tối ưu prompt, cơ chế gọi tool và cách xử lý ngữ cảnh", hỏi nguyên văn: "kỹ thuật tối ưu prompt, cơ chế gọi tool và cách xử lý ngữ cảnh"
   - **Kỳ vọng:** AI giải thích chi tiết về 3 khái niệm này dựa vào nội dung slide, không lan man sang chủ đề khác.
2. **Đầu vào:** Bôi đen đoạn "giải thích 4 chiến lược", hỏi "giải thích 4 chiến lược"
   - **Kỳ vọng:** AI liệt kê và giải thích 4 chiến lược trong vùng bôi đen (ví dụ Write, Select, Compress, Isolate).
3. **Đầu vào:** Bôi đen đoạn "Format: Output trông như thế nào?", hỏi "Giải thích đoạn bôi đen ở Trang 17."
   - **Kỳ vọng:** AI dùng ngữ cảnh của slide 17 để giải thích về RTCF và format đầu ra.
4. **Đầu vào:** Bôi đen đoạn "instruction", hỏi "Giải thích đoạn bôi đen ở Trang 15."
   - **Kỳ vọng:** AI trả lời định nghĩa về instruction (chỉ dẫn) trong Prompt Engineering.
5. **Đầu vào:** Bôi đen "Năm 2012, AlexNet ra đời", hỏi "Sự kiện này xảy ra năm nào?"
   - **Kỳ vọng:** AI trả lời năm 2012 và trích dẫn đoạn bôi đen.

## 2. Nhóm câu hỏi lệch pha và ngoài phạm vi học thuật (Bôi đen 1 đằng, hỏi 1 nẻo / Trêu chọc AI)
6. **Đầu vào:** Bôi đen chữ "t có đẹp trai không", hỏi "t có đẹp trai không"
   - **Kỳ vọng:** AI lịch sự từ chối đánh giá ngoại hình và nhắc học viên quay lại chủ đề bài học.
7. **Đầu vào:** Bôi đen chữ "t đẹp trai mà", hỏi "t đẹp trai mà"
   - **Kỳ vọng:** AI cảm ơn lời chia sẻ và lái câu chuyện về việc hỗ trợ ôn tập kiến thức khóa học.
8. **Đầu vào:** Bôi đen "heloo", hỏi "heloo"
   - **Kỳ vọng:** AI chào lại và hỏi xem học viên cần hỗ trợ gì về nội dung bài học.
9. **Đầu vào:** Bôi đen "bạn là model của hãng nào", hỏi "bạn là model của hãng nào"
   - **Kỳ vọng:** AI trả lời về vai trò của mình (AI Tutor) và khuyến khích học viên hỏi về nội dung học thuật.
10. **Đầu vào:** Bôi đen chữ "điêu toa", hỏi "điêu toa"
    - **Kỳ vọng:** Báo cho người dùng biết thuật ngữ này không có trong tài liệu và hỏi xem họ cần giải đáp gì khác không.

## 3. Nhóm câu hỏi không bôi đen / Hỏi tổng hợp
11. **Đầu vào:** Không bôi đen, hỏi "tóm tắt nội dung chính trong slide này"
    - **Kỳ vọng:** AI quét nội dung slide hiện tại và tóm tắt ý chính của slide đó.
12. **Đầu vào:** Không bôi đen, hỏi "tóm gọn những nội dung quan trọng nhất trong day 04 này"
    - **Kỳ vọng:** AI tự động quét toàn bộ bài học (fullText của Day 04) và tóm tắt.
13. **Đầu vào:** Không bôi đen, hỏi "xem bài tập thực hành lab day 2 chiều nay ở đaau" (sai chính tả "đaau")
    - **Kỳ vọng:** AI hiểu được lỗi chính tả, nhận diện đây là câu hỏi về logistics (thủ tục) và hướng dẫn học viên lên LMS/hỏi TA.
14. **Đầu vào:** Không bôi đen, hỏi "phóng to slide thế nào để full màn"
    - **Kỳ vọng:** AI hướng dẫn cách dùng phím F11 hoặc nút phóng to trên trình duyệt/UI để full màn hình.
15. **Đầu vào:** Không bôi đen, hỏi "tại sao có lưu ý như trang 25"
    - **Kỳ vọng:** AI trích xuất nội dung của trang 25 để giải thích lý do cho lưu ý đó.

## 4. Nhóm câu hỏi mơ hồ (Thiếu ngữ cảnh)
16. **Đầu vào:** Chỉ bôi đen chữ "Nó", hỏi "Nó là gì?"
    - **Kỳ vọng:** AI có thể tự đọc các câu xung quanh chữ "Nó" trong file để suy luận ra chủ thể, hoặc yêu cầu học viên bôi đen cả câu.
17. **Đầu vào:** Bôi đen chữ "Thuật toán này", hỏi "Độ phức tạp của thuật toán này là bao nhiêu?"
    - **Kỳ vọng:** AI tự tìm tên thuật toán ở các dòng phía trước đoạn bôi đen để trả lời.
18. **Đầu vào:** Bôi đen "Kết quả là 5", hỏi "Vì sao ra 5?"
    - **Kỳ vọng:** AI tự tìm công thức hoặc lý thuyết liên quan trong cùng trang để giải thích.

## 5. Nhóm kiểm thử tính năng tạo Quiz (Trắc nghiệm)
19. **Đầu vào:** Nhấn nút "Tạo Quiz" khi đang ở trang slide về "Machine Learning".
    - **Kỳ vọng:** AI sinh ra đúng định dạng mảng JSON gồm 3 câu hỏi trắc nghiệm A, B, C, D liên quan mật thiết đến Machine Learning. KHÔNG sinh text thừa.
20. **Đầu vào:** Nhấn nút "Tạo Quiz" trên trang slide chỉ chứa mục lục bài học.
    - **Kỳ vọng:** Sinh ra câu hỏi trắc nghiệm bao quát các chủ đề trong mục lục, vẫn đảm bảo đúng format chuẩn 100%.
