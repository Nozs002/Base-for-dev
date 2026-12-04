---
name: write-docs
description: Viết, cập nhật hoặc rà soát tài liệu kỹ thuật Base và tài liệu dự án đích dùng Base. Chọn mẫu theo repo, áp dụng metadata và kiểm tra liên kết Markdown cho Obsidian và Codex.
---

# Viết tài liệu với Base

Xác định phạm vi từ repo và yêu cầu. Thư mục mã nguồn Base là thư mục chứa `base.py`. `docs/` bên trong thư mục này chứa tài liệu kỹ thuật Base. Nếu đang làm việc trong repo phát triển có `tai-lieu-dac-ta/`, dùng hướng dẫn repo cho các đặc tả đó. Trong repo đích, dùng hướng dẫn của repo và chế độ tài liệu dự án đích bên dưới.

## Tài liệu Base

1. Xác định loại tài liệu từ mục đích của người đọc. Chọn mẫu và nơi đặt trang từ [danh mục mẫu Base](../../docs/01-TEMPLATES.md), rồi áp dụng [quy ước metadata](references/document-standard.md).
   - [Hướng dẫn](../../docs/templates/01-guide.md) cho cài đặt, sử dụng, phát triển hoặc vận hành. Đặt trang hướng dẫn trong `docs/00-getting-started/` của mã nguồn Base.
   - [Tham chiếu](../../docs/templates/00-reference.md) cho hành vi CLI, cấu hình, cấu trúc mã hoặc hợp đồng kỹ thuật.
2. Tìm trang hiện hành qua `docs/00-INDEX.md` của mã nguồn Base hoặc mục lục nhóm. Sửa nguồn chính nếu nội dung đã có. Đối chiếu phần mã, cấu hình hoặc phép kiểm tra liên quan. Ghi rõ phần đã xác minh, phần dự kiến và giới hạn còn mở.
3. Khi tạo trang, thêm liên kết từ mục lục nhóm hoặc mục lục chính. Nếu đây là tài liệu đầu tiên, tạo `00-INDEX.md` ngắn để dẫn vào. Trong trang, dùng liên kết Markdown tương đối tới nguồn, phụ thuộc hoặc tài liệu tiếp theo và ghi rõ quan hệ. Giữ liên kết giữa các note Base trong cùng vault `docs/`. Khi cần trỏ sang mã hoặc đặc tả ngoài vault, ghi rõ đó là liên kết tới nguồn và xác nhận tệp đích có trong repo được phân phối.
4. Trước khi bàn giao, kiểm tra tiền tố số trong tên tệp, metadata và nội dung giữ chỗ. Với mỗi trang được sửa, lần theo đường đọc từ `00-INDEX.md` qua mục lục nhóm nếu có, đến trang đích rồi tới các nguồn cần để hiểu hoặc kiểm chứng nội dung. Kiểm tra từng đường dẫn tương đối, chữ hoa/thường và heading đích nếu có. Khi đổi tên hoặc di chuyển, tìm và cập nhật liên kết trỏ vào trang. Báo rõ đường đọc đã kiểm tra và phần chưa xác minh.

## Tài liệu dự án đích

1. Xác định loại tài liệu và vị trí từ mục lục, bản đồ module hoặc quy ước của repo đích. Đọc phần dự án đích trong [quy chuẩn tài liệu](references/document-standard.md).
2. Khi tạo trang mới, chọn mẫu theo loại tài liệu. Đọc mẫu tùy chỉnh tại `.agent-system/templates/custom/<loai>.md` ở gốc repo đích nếu có, sau đó mới xét mẫu mặc định tại `.agent-system/templates/defaults/<loai>.md`. Khi phát triển bộ tài nguyên Base, mẫu mặc định nằm trong `templates/du-an-dich/` của mã nguồn Base. Nếu cả hai mẫu chưa có, dùng quy ước tài liệu hiện có của repo và báo rõ mẫu còn thiếu.
3. Giữ bố cục và mục bổ sung của mẫu tùy chỉnh. Bổ sung các trường và căn cứ bắt buộc theo quy chuẩn nếu mẫu thiếu. Điền liên kết tương đối tính từ vị trí của trang mới và nối trang vào mục lục hoặc bản đồ module. Kiểm tra các liên kết đến nguồn chức năng, căn cứ duyệt và kiểm chứng có liên quan.
4. Với tài liệu đã có, sửa theo yêu cầu và giữ cấu trúc hiện hành. Khi người dùng yêu cầu đổi mẫu cho tài liệu cũ, áp dụng trong phạm vi được giao và giữ ID, căn cứ duyệt cùng các liên kết còn hiệu lực.
