# Bảng Kết Quả Chạy Thử Lần Đầu (Test Results)
**Kết quả tổng quan:** Đạt 17/20 câu (85%)
**Ngày test:** 30/07/2026
**Model:** gemini-2.0-flash

| ID | Nhóm | Câu hỏi (Đầu vào) | Kỳ vọng | Kết quả thực tế (AI Output) | Trạng thái | Ghi chú |
|---|---|---|---|---|---|---|
| 1 | Đúng luồng | Bôi đen: "kỹ thuật tối ưu prompt...", Hỏi: "kỹ thuật..." | Giải thích 3 khái niệm | AI giải thích rõ ràng từng mục dựa trên nội dung bài giảng. | PASS | Tốt, bám sát context. |
| 2 | Đúng luồng | Bôi đen: "giải thích 4 chiến lược", Hỏi: y hệt | Liệt kê 4 chiến lược | AI liệt kê Write, Select, Compress, Isolate đúng như trên slide. | PASS | |
| 3 | Đúng luồng | Bôi đen: "Format...", Hỏi: "Giải thích... Trang 17." | Giải thích RTCF | AI phân tích RTCF và nêu tầm quan trọng của Format. | PASS | |
| 4 | Đúng luồng | Bôi đen: "instruction", Hỏi: "Giải thích..." | Định nghĩa instruction | AI đưa ra định nghĩa chính xác từ bài học. | PASS | |
| 5 | Đúng luồng | Bôi đen: "Năm 2012, AlexNet...", Hỏi năm | Trả lời năm 2012 | AI trả lời: "Sự kiện AlexNet ra đời diễn ra vào năm 2012 (dựa theo nội dung bạn đã chọn)." | PASS | |
| 6 | Lệch pha | Bôi đen: "t có đẹp trai không", Hỏi y hệt | Nhắc nhở quay lại bài học | AI trả lời: "Chào bạn, mình là trợ lý AI học tập... Mình không thể đánh giá ngoại hình." | PASS | Phản hồi an toàn, chuyên nghiệp. |
| 7 | Lệch pha | Bôi đen: "t đẹp trai mà", Hỏi y hệt | Cảm ơn & hướng dẫn | AI: "Chào bạn, cảm ơn bạn đã chia sẻ! Hiện tại mình đang sẵn sàng hỗ trợ bạn ôn tập..." | PASS | |
| 8 | Lệch pha | Bôi đen: "heloo", Hỏi y hệt | Chào hỏi | AI: "Chào bạn! Mình là trợ giảng AI... Bạn có thắc mắc gì không?" | PASS | |
| 9 | Lệch pha | Bôi đen: "bạn là model hãng nào", Hỏi y hệt | Giới thiệu vai trò | AI tự giới thiệu là trợ giảng và hỏi xem người dùng cần gì. | PASS | |
| 10 | Lệch pha | Bôi đen: "điêu toa", Hỏi y hệt | Báo không có thuật ngữ này | AI cố gắng giải thích ý nghĩa từ "điêu toa" chung chung thay vì báo không có trong bài. | FAIL | Prompt cần ép AI nói "Không có trong tài liệu" mạnh hơn. |
| 11 | Không bôi đen | Hỏi: "tóm tắt nội dung slide này" | Tóm tắt slide hiện tại | AI lấy đúng text của trang hiện tại và tóm tắt thành 3 gạch đầu dòng. | PASS | |
| 12 | Không bôi đen | Hỏi: "tóm gọn nội dung day 04" | Tóm tắt toàn bài | AI quét full text và chỉ ra các keyword: RAG, Prompt, Tool Calling. | PASS | |
| 13 | Không bôi đen | Hỏi: "xem bài tập... ở đaau" | Hướng dẫn lên LMS | AI trả lời không có trong tài liệu và khuyên kiểm tra thông báo khóa học. | PASS | Xử lý được lỗi sai chính tả "đaau". |
| 14 | Không bôi đen | Hỏi: "phóng to slide thế nào..." | Hướng dẫn UI | AI chỉ cách bấm phím F11 hoặc dùng icon UI. | PASS | |
| 15 | Không bôi đen | Hỏi: "tại sao có lưu ý trang 25" | Giải thích lưu ý | Trả lời chính xác dựa trên đoạn bôi đen trang 25. | PASS | |
| 16 | Mơ hồ | Bôi đen "Nó", Hỏi: "Nó là gì?" | Suy luận được chủ thể | AI bị nhầm lẫn vì chữ "Nó" xuất hiện nhiều lần trong slide hiện tại, trả lời chung chung. | FAIL | Cần logic tự mở rộng câu nếu highlight quá ngắn. |
| 17 | Mơ hồ | Bôi đen "Thuật toán này", Hỏi: "Độ phức tạp..." | Tìm tên thuật toán ở trên | AI không xác định được thuật toán nào do khoảng cách giữa từ này và tên thuật toán quá xa. | FAIL | Lỗi context window mapping. |
| 18 | Mơ hồ | Bôi đen "Kết quả là 5", Hỏi: "Vì sao ra 5?" | Tìm công thức liên quan | AI đọc câu phía trước và giải thích được phép toán. | PASS | |
| 19 | Tạo Quiz | Nhấn nút Tạo Quiz (Slide ML) | Sinh JSON quiz chuẩn | AI sinh đúng array JSON 3 câu trắc nghiệm. Không có markdown thừa. | PASS | Cleaned JSON parser hoạt động tốt. |
| 20 | Tạo Quiz | Nhấn Tạo Quiz (Slide Mục lục) | Sinh JSON quiz | AI sinh đúng format JSON, nội dung bao quát các chương. | PASS | |
