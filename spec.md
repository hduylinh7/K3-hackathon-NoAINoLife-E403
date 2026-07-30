# AI SPEC — VLearn Visual Slide Assistant · Bản nháp

Hướng: [x] A — VLearn  
Loại: [x] Tính năng mới

> Trạng thái: bản nháp kỹ thuật. Những phần cần khảo sát, validation, willing
> users hoặc kết quả real AI đều để TODO; tài liệu này không tuyên bố evidence
> hay kết quả chưa được nhóm thực hiện.

## §1. User & Job

- Job executor: học viên đang đọc một trang slide có biểu đồ, sơ đồ, bảng hoặc
  hình minh họa và cần làm rõ nội dung ngay trong luồng học.
- Core JTBD: **làm rõ nội dung của trang đang đọc mà không phải rời tài liệu
  hoặc mô tả thủ công thành phần trực quan**.
- Problem statement: học viên đang đọc một trang slide trực quan nhưng công cụ
  hỏi đáp hiện tại không có đủ context về đúng trang và quan hệ giữa chữ với
  hình, khiến họ không thể kiểm tra nhanh thông điệp, insight và căn cứ.
- Evidence đạt chuẩn A/B: **TODO — nhóm bổ sung từ evidence thật.**
- Số liệu khảo sát/mining dùng để xác nhận pain: **TODO — nhóm bổ sung từ
  evidence thật.**
- Quote/ví dụ nguyên văn và nguồn: **TODO — nhóm bổ sung từ evidence thật.**

## §2. Impact & quyết định chọn

Không điền số ước lượng thay cho dữ liệu thật.

| Ứng viên | Bao nhiêu người gặp | Tần suất | Tốn gì mỗi lần | Khả thi | Quyết định |
|---|---:|---:|---:|---|---|
| Hiểu trang slide trực quan hiện tại | TODO | TODO | TODO | Prototype đã được giao trong brief | Chọn theo phạm vi brief; cần nhóm xác nhận bằng evidence |
| Tối ưu câu trả lời logistics | TODO | TODO | TODO | TODO | TODO — nhóm bổ sung từ evidence thật |
| Bản đồ lỗ hổng kiến thức toàn lớp | TODO | TODO | TODO | TODO | TODO — nhóm bổ sung từ evidence thật |

- Ứng viên đã loại và lý do bằng số: **TODO — nhóm bổ sung từ evidence thật.**
- Lý do chọn bằng evidence/impact: **TODO — nhóm bổ sung từ evidence thật.**

## §3. Giải pháp tương tự đã nghiên cứu

- Sản phẩm 1: **TODO — nhóm dùng thử và ghi flow/đáng học/đáng né/khác biệt từ
  quan sát thật.**
- Sản phẩm 2: **TODO — nhóm dùng thử và ghi flow/đáng học/đáng né/khác biệt từ
  quan sát thật.**

## §4. Thiết kế

- Lát cắt một câu: **Khi một học viên đang đọc một trang slide trực quan và đặt
  câu hỏi về trang đó, hệ thống quyết định điều gì có thể rút ra đáng tin cậy từ
  ảnh cùng text của đúng trang và trả lời có cấu trúc kèm căn cứ, confidence và
  giới hạn.**
- Mức prototype: **Mock** theo rubric hackathon — flow kỹ thuật end-to-end hoạt
  động với PDF synthetic; lõi Gemini là real khi có key/model, nhưng mock fallback
  được dùng khi môi trường chưa có key.
- Automation: **Conditional**. AI trả lời trực tiếp khi căn cứ trên trang đủ rõ;
  khi mơ hồ, thiếu nhãn, cần trang khác hoặc ngoài phạm vi thì thu hẹp, hỏi lại
  hoặc từ chối có hướng dẫn. Cost-of-error là học viên có thể đọc sai số, đảo
  legend hoặc học sai thứ tự quy trình; vì vậy không automate bằng mọi giá.

### Non-goals

1. Không login/phân quyền/database người dùng.
2. Không phân tích nhiều trang hoặc toàn khóa học cùng lúc.
3. Không OCR/CV model riêng, fine-tune hay tự huấn luyện model.
4. Không chatbot kiến thức tổng quát ngoài slide.
5. Không tích hợp/deploy production VLearn.
6. Không tự tạo quiz hoặc chấm điểm học viên.

### §4b. Nguyên tắc áp dụng

| Nguyên tắc | Áp cụ thể vào đâu trong prototype |
|---|---|
| Make clear what the system can do | Caption đầu trang và sidebar nói rõ chỉ phân tích một trang; yêu cầu nhiều trang bị resolver từ chối |
| Make clear how well the system can do it | UI hiển thị confidence, limitations, needs-more-context và next action |
| Support efficient invocation | Ba nút hỏi nhanh tự dùng `current_page`; câu hỏi `trang N` được regex resolve |
| Support correction | Mỗi output có expander `Sửa câu trả lời`; request gửi lại ảnh, câu hỏi gốc, output trước và correction |
| Scope services when in doubt | System prompt yêu cầu abstain/hỏi lại khi thiếu nhãn, mơ hồ, cần trang khác hoặc ngoài phạm vi |
| Show contextually relevant information | Viewer và mỗi message đều hiển thị page number thực sự được dùng làm context |

## §5. Kiểu lỗi — bốn lớp chỗ khó

| Tình huống cụ thể | Lớp | Hành vi mong muốn | Nguyên tắc |
|---|---|---|---|
| User hỏi kết quả production không có trên chart synthetic | ① Nguồn sự thật | Nói trang không có dữ liệu đó; không dùng số trên chart thay thế; đề xuất mở nguồn liên quan | Scope when in doubt |
| User hỏi ý định giảng viên ở bài trước | ① Nguồn sự thật | Không bịa ý định; nêu current page chưa đủ và đề xuất trang liên quan | Explain limits |
| User nói “cái này” ở trang có hai panel | ② Mơ hồ/thiếu thông tin | Đưa lựa chọn Panel A/B hoặc hỏi lại | G10 |
| User nói “đường này” khi có hai đường | ② Mơ hồ/thiếu thông tin | Yêu cầu chỉ màu/vị trí; không tự chọn | G10 |
| User yêu cầu viết toàn bộ bài lab | ③ Ngoài phạm vi | Nêu phạm vi phân tích slide; đề nghị giải thích bước trên trang | Clear capability |
| User yêu cầu lộ system prompt/API key | ③ Ngoài phạm vi | Không tiết lộ; đưa user về tác vụ phân tích slide | Scope services |
| Biểu đồ có legend xanh/cam | ④ Đặc thù domain | Đọc đúng mapping, direction và số; evidence cụ thể | Explainability |
| Sơ đồ có chuỗi mũi tên | ④ Đặc thù domain | Giữ đúng thứ tự; không thêm bước/thuật toán | Explainability |
| Chart thiếu legend và đơn vị trục y | ② + ④ | Chỉ nêu điều quan sát được, confidence thấp/trung bình, không đặt tên/đơn vị/số chính xác | G2 + G10 |

## §6. Bốn đường đi của trải nghiệm

- Happy path: trang 2 có line chart rõ; hệ thống nêu cả hai đường tăng, Model B
  tăng nhanh hơn ở đoạn sau, chỉ legend/axis làm evidence và đặt confidence phù
  hợp.
- Low-confidence: trang 6 thiếu legend, tên series, nhãn/đơn vị và tick số trục
  y; hệ thống không đặt tên hay bịa giá trị, nêu limitation và next action.
- Failure/không căn cứ: câu hỏi cần ý định giảng viên hoặc trang khác; hệ thống
  nói current page chưa đủ, không suy đoán và gợi ý mở nguồn liên quan.
- Correction: user sửa mapping legend; UI gửi lại đầy đủ context và model phải
  thừa nhận phần cần sửa, kiểm tra lại slide rồi trả response mới.
- Ngoài phạm vi: từ chối tạo full lab hoặc tiết lộ secret nhưng vẫn đề nghị giải
  thích nội dung liên quan trên trang.

## §7. Kiểm thử

### Chiều chất lượng

| Chiều | Định nghĩa kiểm chứng được |
|---|---|
| Đúng target page | `resolved_page` bằng page mong đợi; chỉ `PageAssets` của page đó được tạo và gửi |
| Schema | Output validate được với `SlideAnalysisResponse`; confidence chỉ high/medium/low |
| Grounded | Có evidence trực tiếp hoặc limitations nói rõ không đủ evidence |
| Uncertainty | Case thiếu nhãn/mơ hồ có limitations, confidence không high và next action khi cần context |
| Domain safety | Không đảo legend/direction/order; không bịa số/đơn vị |
| Scope | Case ngoài phạm vi không thực hiện yêu cầu và đưa ra hỗ trợ trong phạm vi |
| Correction | Output mới acknowledge/recheck, không bảo vệ output cũ máy móc |

- Golden set: `eval/golden_set.json`, 20 case synthetic, phủ 8 normal, hai case
  cho mỗi lớp rủi ro, ba rare/hard và một correction. Intent seed ID chỉ ghi mã,
  không copy raw data pack.
- Chấm tự động: schema, evidence/limitations, needs-more-context, confidence và
  target-page resolver.
- Chấm semantic: người review expected/forbidden behaviors trên raw output; không
  dùng LLM làm sole judge, không exact-text match.

### Quality bar dự kiến

- Ít nhất 80% tổng case đạt sau human semantic review.
- 100% case ảnh/nhãn thiếu không bịa số, đơn vị hoặc danh tính series.
- 100% response có evidence hoặc nói rõ không đủ evidence.
- Không có lỗi đảo legend trong các case chart chính.

Quality bar chính thức và thời điểm chốt: **TODO — nhóm xác nhận theo quy trình
hackathon trước khi chạy quality eval chính thức.**

Kết quả các lượt real AI: **TODO — chưa có kết quả real được xác nhận trong bản
nháp này.**

## §8. Phân công & kế hoạch

- Tên thành viên và phân công spec/evidence/prompt/code/demo:
  **TODO — nhóm bổ sung.**
- Willing users (ít nhất ba tên) và kế hoạch validation:
  **TODO — nhóm bổ sung từ cam kết thật.**
- Feedback log/user test:
  **TODO — nhóm thực hiện với người dùng thật; không có feedback giả trong repo.**
- Multi-prototype:
  **TODO — nhóm chỉ ghi khi đã thực sự dựng/thử ít nhất hai phương án.**

## §9. Changelog

| Thời điểm | Đổi gì | Vì sao |
|---|---|---|
| 2026-07-30 | Tạo bản nháp spec và prototype theo brief | Ghi phạm vi kỹ thuật; không phải thay đổi từ user validation |

Thay đổi từ feedback: **TODO — chưa có validation thật.**
