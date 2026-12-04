# Quy chuẩn tài liệu

## Trường điền tự động

- Dùng `{{KEY}}` cho mọi giá trị cần điền trong mẫu và trang cấu hình khởi đầu. Tên khóa dùng chữ cái in hoa, chữ số và dấu gạch dưới, bắt đầu bằng chữ cái. Giữ tên khóa ổn định và dùng cùng khóa cho cùng một giá trị trong một lần tạo tài liệu, ví dụ `{{PROJECT}}` hoặc `{{TEAM_LEAD}}`.
- Có thể đặt trường trong backtick Markdown khi giá trị là lệnh hoặc đường dẫn. Trong YAML, đặt trường chuỗi trong dấu nháy. Khi điền tự động, mã hóa giá trị theo nơi xuất hiện để giữ YAML, bảng và liên kết hợp lệ.
- Tách gợi ý viết khỏi trường điền. Gợi ý dài có thể đặt trong chú thích HTML cạnh trường và bỏ khi tạo tài liệu hoàn chỉnh.
- Quét các tệp mẫu được chọn và trang cấu hình khởi đầu. Tài liệu quy ước có thể chứa ví dụ cú pháp. Trường không có giá trị cần được báo để bổ sung. Chỉ dùng giá trị mặc định hoặc đánh dấu không áp dụng khi đã có quy ước cho trường đó.
- Với thông tin dự án đích, hai giá trị ngôn ngữ mặc định là `VI` và `EN`. Tên board Jira và đường dẫn vault là thông tin cấu hình. Thông tin xác thực, khóa và token được quản lý riêng.

## Tài liệu Base

Mỗi tệp Markdown trong `docs/` của mã nguồn Base, kể cả mẫu, dùng tên `NN-ten-tai-lieu.md`. Trong từng thư mục, số bắt đầu từ `00` và tăng theo thứ tự đọc. Chẳng hạn `00-README.md` là trang mở đầu, `01-cai-dat.md` là bài đọc tiếp theo. Khi đổi số hoặc di chuyển tệp, cập nhật mục lục và liên kết trỏ vào tệp.

Đặt tài liệu hướng dẫn thao tác dưới `docs/00-getting-started/` của mã nguồn Base, bao gồm hướng dẫn cài đặt, sử dụng, phát triển, triển khai và xử lý sự cố. Các mẫu dùng lại nằm trong `docs/templates/`. Xem [danh mục mẫu Base](../../../docs/01-TEMPLATES.md) để chọn nhóm cho trang mới. Các nhóm kiến trúc, vận hành và quy trình liên kết tới bài hướng dẫn tương ứng khi cần chỉ đường.

Dùng frontmatter YAML ở đầu trang Markdown. Với trang mới, dùng các trường sau. Giữ ID hiện có khi sửa hoặc di chuyển trang. Trong ví dụ, ngày được đặt trong dấu nháy để lưu dạng chuỗi `YYYY-MM-DD`.

```yaml
---
id: base-cli-install
title: "Cài đặt Base"
type: guide
status: draft
updated: '2026-12-02'
---
```

| Trường | Quy ước |
|---|---|
| `id` | Duy nhất trong `docs/` của mã nguồn Base, dùng `base-` và tên kebab-case. Giữ ổn định khi đổi đường dẫn. |
| `title` | Tên ngắn, khớp tiêu đề cấp một. |
| `type` | `index` cho mục lục, `guide` cho hướng dẫn, `reference` cho tài liệu tra cứu kỹ thuật. |
| `status` | `draft` khi còn soạn hoặc thiếu xác minh, `current` khi đã đối chiếu với phiên bản hoặc nguồn áp dụng, `superseded` khi có trang thay thế. Trang bị thay thế cần liên kết đến trang hiện hành. |
| `updated` | Ngày trang được cập nhật thực tế. |

Dùng mục **Căn cứ** trong nội dung để liên kết tới mã, cấu hình, hợp đồng hoặc kết quả kiểm tra có liên quan. Ghi mốc phiên bản khi hành vi phụ thuộc phiên bản. Các trạng thái này mô tả tài liệu kỹ thuật Base. Với phạm vi thiết kế cần người dùng duyệt, tham chiếu hồ sơ duyệt trong tài liệu dự án.

Mục lục dùng cùng metadata với `type: index`, mở đầu bằng một đoạn ngắn về phạm vi, sau đó liệt kê các nhóm hoặc trang hiện có bằng liên kết tương đối có nhãn mô tả. Với trang tra cứu dài, đặt phần tóm tắt trước chi tiết để Codex có thể chọn đúng mục.

## Tài liệu dự án đích

- Đặc tả làm căn cứ triển khai cần frontmatter gồm `id`, `revision`, `status` và `updated`. Giữ ID ổn định và dùng các trạng thái `draft`, `in-review`, `approved`, `superseded`. Gắn `approved` khi có căn cứ chấp thuận cho đúng revision và phạm vi.
- Kế hoạch triển khai ghi phạm vi được duyệt và tham chiếu đến ID, revision, phần được duyệt, mốc nội dung và nguồn chấp thuận. Khi áp dụng, trình bày căn cứ ở phần nội dung để người đọc có thể lần theo liên kết.
- Đặc tả module cần mục tiêu và phạm vi, hành vi và quy tắc, phụ thuộc liên quan, tiêu chí nghiệm thu và các câu hỏi còn ảnh hưởng đến triển khai. Có thể đổi tên mục, gom nội dung hoặc thêm mục theo dự án. Căn cứ, hợp đồng và bằng chứng liên quan dùng liên kết Markdown tương đối.
- Áp dụng metadata và căn cứ duyệt theo loại tài liệu. Mục lục, hướng dẫn và ghi chú thông thường dùng các trường phù hợp với mục đích của trang.
