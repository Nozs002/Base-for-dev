---
name: design-module
description: Phân tích và thiết kế module của dự án đích dùng Base. Dùng khi cần xác định ranh giới module từ yêu cầu hoặc cập nhật thiết kế module hiện có để người dùng review trước khi triển khai.
---

# Phân tích và thiết kế module

Tạo bản nháp thiết kế cho phạm vi sắp làm, sau đó viết hoặc cập nhật đặc tả chính thức khi người dùng chốt toàn bộ bản nháp. Một module có thể trải qua nhiều thành phần như giao diện, backend và dữ liệu. Chia theo trách nhiệm và hành vi, còn số agent được quyết định khi lập kế hoạch.

## Đọc căn cứ

1. Bắt đầu từ phạm vi người dùng nêu. Đọc bản yêu cầu ban đầu hoặc yêu cầu đã duyệt, bản đồ module, kiến trúc và hợp đồng liên quan. Với module hiện có, đối chiếu mã và kiểm thử trong phần bị ảnh hưởng.
2. Phân biệt yêu cầu đã xác nhận, hiện trạng quan sát và phương án đề xuất. Khi thiếu thông tin làm đổi mục tiêu hoặc phạm vi, gom câu hỏi cần giải quyết. Có thể dùng `requirements-interview` khi cần phỏng vấn thêm. Phác thảo phần độc lập có đủ căn cứ và ghi giả định ở phần còn lại.

## Thiết kế

| Việc cần làm | Kết quả cần ghi |
|---|---|
| Xác định ranh giới | Trách nhiệm, người dùng hoặc bên gọi, việc nằm trong và ngoài phạm vi. Tận dụng module hiện có nếu trách nhiệm phù hợp. Chỉ đề xuất tách khi có ranh giới hoặc lý do rõ, chẳng hạn quyền sở hữu dữ liệu hay vòng đời khác nhau. |
| Mô tả hành vi | Luồng chính, quy tắc nghiệp vụ và ngoại lệ có ảnh hưởng. Chỉ ra hành vi giữ nguyên hoặc cần đổi nếu thiết kế lại module. |
| Làm rõ dữ liệu và giao tiếp | Bên sở hữu dữ liệu, thao tác đọc/ghi, đầu vào/đầu ra, ranh giới quyền, lỗi và tương thích khi áp dụng. Liên kết tới nguồn chuẩn của hợp đồng dùng chung. |
| Xác định phụ thuộc | Module hoặc dịch vụ cần có trước. Ghi hợp đồng phải chốt để công việc về sau có thể chia độc lập. Đưa quyết định xuyên module về tài liệu kiến trúc hoặc quyết định để cùng tham chiếu. |
| Viết tiêu chí nghiệm thu | Gắn hành vi cần đạt với yêu cầu có căn cứ. Nêu điều kiện, thao tác và kết quả quan sát được cho luồng chính và các ngoại lệ quan trọng. |

Nếu có nhiều phương án đáng cân nhắc, nêu khác biệt về độ phức tạp, tương thích hoặc vận hành và giải thích lựa chọn đề xuất. Xác định điều kiện theo đặc điểm dự án, như mất kết nối và tương thích firmware với IoT, hoặc phiên bản dữ liệu và bộ đánh giá với AI, khi chúng ảnh hưởng phạm vi công việc.

## Tạo bản nháp và review từng phần

1. Tạo `docs/05-process/<work-id>/design-draft.md` hoặc dùng hồ sơ công việc tương đương của repo đích. Ưu tiên mẫu `design-draft.md` theo quy ước `write-docs`. Nếu chưa có mẫu, dùng bảng thiết kế ở trên, giữ ID hoặc tiêu đề ổn định cho từng mục và thêm phần phản hồi, giả định, câu hỏi mở, căn cứ. Gửi người dùng liên kết tới tệp và nêu mục cần chú ý. Trong giai đoạn này, ghi đề xuất trong bản nháp và giữ đặc tả chính thức ở bản hiện hành.
2. Người dùng có thể chú thích cạnh đoạn trong tệp Markdown hoặc gửi nhận xét trong chat kèm mã mục. Đọc bản mới nhất trước mỗi vòng chỉnh sửa. Giữ nhận xét gốc, cập nhật phần thiết kế chịu ảnh hưởng, ghi phản hồi và tình trạng xử lý. Nếu thay đổi làm mất hiệu lực phản hồi ở một mục khác, đánh dấu mục đó cần xem lại.
3. Cập nhật revision khi nội dung thiết kế đổi. Đánh dấu `in-review` khi tệp sẵn sàng để xem. Việc người dùng đồng ý một mục ghi vào lịch sử review. Một mục được đồng ý vẫn thuộc bản nháp cho đến khi người dùng xác nhận chốt toàn bộ revision của phạm vi đang review. Với điểm còn mở ảnh hưởng đến phạm vi, làm rõ hoặc ghi quyết định đưa điểm đó ra ngoài phạm vi trước khi chốt.

## Ghi đặc tả chính thức sau khi chốt

- Sau khi người dùng chốt toàn bộ bản nháp, ghi ngày, revision, phạm vi và nguồn chấp thuận. Dùng revision đã chốt để tạo hoặc cập nhật đặc tả module trong `docs/02-modules/`, bản đồ module và các tài liệu kiến trúc hoặc hợp đồng bị ảnh hưởng khi cần.
- Ưu tiên mẫu tùy chỉnh `module.md` của repo đích rồi dùng mẫu Base phân phối theo quy ước `write-docs`. Điền `{{KEY}}`, kiểm tra liên kết tương đối, giữ ID ổn định và giữ căn cứ cũ truy xuất được với tài liệu hiện có.
- Ghi liên kết giữa hồ sơ review và đặc tả chính thức. Đặc tả chính thức là nguồn dùng cho lập kế hoạch triển khai. Với thay đổi phát sinh sau khi chốt, mở revision nháp mới cho phần chịu ảnh hưởng.
