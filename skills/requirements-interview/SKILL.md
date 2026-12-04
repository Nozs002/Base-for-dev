---
name: requirements-interview
description: Phỏng vấn người dùng để làm rõ ý tưởng và yêu cầu ban đầu của một dự án đích mới dùng Base. Dùng khi cần xác định vấn đề, người dùng, phạm vi phiên bản đầu và tiêu chí nghiệm thu trước khi thiết kế.
---

# Phỏng vấn yêu cầu dự án mới

Giúp người dùng diễn đạt điều họ cần bằng ví dụ cụ thể. Đầu ra là bản yêu cầu ban đầu có thể dùng để chuẩn bị bản phân tích và thiết kế, cùng các câu hỏi còn mở. Tham khảo phương pháp hỏi theo tầng và brainstorm trong skill `requirements-interview` do người dùng cung cấp, điều chỉnh cho dự án mới của Base.

## Bắt đầu

Đọc yêu cầu hiện tại và nguồn người dùng đã cung cấp. Nếu có repo đích, xem trang thông tin dự án, mục lục và phần yêu cầu liên quan. Dùng thông tin sẵn có để tránh hỏi lại. Với dự án mới, tìm hiểu quy trình hiện tại hoặc cách người dùng đang giải quyết vấn đề khi thông tin đó giúp chọn phạm vi.

Khi ý tưởng đã rõ, đi thẳng vào điểm còn thiếu. Khi người dùng chưa biết nên giải quyết theo hướng nào, xác định vấn đề và dấu hiệu thành công trước. Sau đó đưa một vài hướng khác nhau, mỗi hướng có đánh đổi cụ thể, rồi làm rõ hướng người dùng quan tâm.

## Hỏi theo phần còn thiếu

| Chủ đề | Nội dung cần xác định |
|---|---|
| Vấn đề và kết quả | Ai gặp vấn đề, tình huống nào xảy ra và điều gì sẽ tốt hơn sau khi dùng sản phẩm. |
| Người dùng và luồng chính | Người dùng thực hiện việc gì, trong điều kiện nào và kết quả nào họ nhìn thấy. Dùng một ví dụ thực tế để kiểm tra cách hiểu. |
| Phạm vi đầu tiên | Điều gì phải có ở lần đầu, điều gì có thể đợi, giới hạn thời gian, dữ liệu, thiết bị hoặc bên tích hợp nếu có ảnh hưởng. |
| Ngoại lệ và ràng buộc | Chỉ hỏi các trường hợp có thể đổi hành vi hoặc phạm vi, như thiếu dữ liệu, khác quyền, mất kết nối hay cần thao tác thủ công. |
| Tiêu chí nghiệm thu | Mỗi luồng ưu tiên có ít nhất một kết quả quan sát được. Có thể ghi theo dạng điều kiện → hành động → kết quả. |

Chọn một nhóm câu hỏi có ảnh hưởng lớn nhất mỗi lượt và gộp các câu liên quan. Hỏi mở khi cần bối cảnh. Khi có phương án rõ, trình bày lựa chọn bằng công cụ hỏi người dùng nếu phiên có hỗ trợ, hoặc nêu lựa chọn trong chat. Nếu một yêu cầu có nhiều cách hiểu, tóm tắt cách hiểu và hệ quả để người dùng sửa. Điều chỉnh độ sâu theo mức độ rõ của yêu cầu.

## Tổng hợp và bàn giao

1. Tách nội dung **người dùng đã xác nhận**, **giả định cần kiểm chứng** và **câu hỏi còn mở**. Dẫn nguồn người dùng cung cấp khi có. Với mỗi câu hỏi, nêu quyết định nào đang phụ thuộc vào câu trả lời. Phân biệt phần ảnh hưởng đến phạm vi sắp thiết kế với phần có thể làm rõ sau.
2. Trả một bản tổng hợp để người dùng xem một lượt. Khi cần lưu trong repo đích, cập nhật trang yêu cầu hiện hành trong `docs/01-requirements/` hoặc thư mục yêu cầu tương ứng. Nếu chưa có, dùng mẫu yêu cầu tùy chỉnh của repo khi phù hợp hoặc [mẫu đi kèm](assets/initial-requirements.md). Điền các khóa `{{KEY}}`, dùng đường dẫn Markdown tương đối và nối trang vào mục lục nhóm. Giữ trạng thái bản yêu cầu là `draft` cho đến khi có căn cứ duyệt tương ứng.
3. Bàn giao phạm vi đã đủ rõ khi có vấn đề, người dùng chính, luồng ưu tiên, ranh giới và tiêu chí nghiệm thu phù hợp. Phần còn vướng câu hỏi quan trọng được ghi rõ. Khi bước sang thiết kế, dùng bản yêu cầu làm đầu vào và giữ các lựa chọn kiến trúc, stack, module ở trạng thái đề xuất cho đến khi được thống nhất.
