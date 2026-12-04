---
id: base-prototype-install
title: "Cài bản thử Base trên Windows"
type: guide
status: draft
updated: '2026-12-04'
---

# Cài bản thử Base trên Windows

## Điều kiện trước khi bắt đầu

Chuẩn bị Python trên Windows và một thư mục repo đích mới đã tồn tại. Ví dụ dưới đây chạy trong PowerShell, từ thư mục chứa `base.cmd`. Bản thử dùng thư viện chuẩn của Python.

## Chuẩn bị nhánh cho dự án đích dùng GitHub

1. Khi tạo repo GitHub, chọn tạo README ban đầu trên nhánh mặc định `main`. Nếu remote đã tạo nhưng còn trống, thêm README đầu tiên bằng giao diện GitHub. Nếu đã có `main` trên remote, dùng nhánh đó.
2. Clone repo đích rồi chạy `git switch -c task/init-base origin/main` trong bản clone. Nếu đã clone repo rỗng từ trước và thư mục làm việc sạch, chạy `git fetch origin` trước lệnh chuyển nhánh. Nếu đã có tệp hoặc commit cục bộ riêng, giữ bản đang làm và dùng một bản clone mới để đưa phần việc cần giữ vào nhánh khởi tạo.
3. Chạy xem trước và áp dụng vào đường dẫn bản clone theo mục dưới. Sau khi kiểm tra các tệp Base tạo, stage chúng, commit với thông điệp `add: initialize Base`, rồi chạy `git push -u origin task/init-base`. Mở PR từ `task/init-base` vào `main`.

CLI cho phép xem trước trên `main`; khi cần tạo tệp, `--apply` yêu cầu chuyển nhánh. Với thư mục chỉ làm việc cục bộ chưa dùng Git, có thể chạy bước xem trước và áp dụng ngay.

## Xem trước và áp dụng

```powershell
.\base.cmd init --repo "D:\Workspace\Projects\Lịch Hẹn Mới" --project "Lịch hẹn"
.\base.cmd init --repo "D:\Workspace\Projects\Lịch Hẹn Mới" --project "Lịch hẹn" --apply
```

- Lệnh đầu in cấu hình và danh sách tệp. Lệnh có `--apply` xem lại hiện trạng, cho xác nhận trong terminal tương tác, rồi ghi tệp.
- Dùng `--set KEY=VALUE` để điền thêm cấu hình, ví dụ `--set "CLIENT=Nhóm vận hành"`. Dùng `--set "JIRA_PROJECT="` để ghi rõ trường tùy chọn không áp dụng.
- Có thể chạy `python .\base.py init` với các tham số tương tự.

## Kiểm tra kết quả

Xác nhận đã có `AGENTS.md`, `docs/00-INDEX.md` và `.agents/skills/nozs002-requirements-interview/`. Mở repo đích trong ứng dụng Codex trên Windows, chọn skill `nozs002-requirements-interview` và thử một ý tưởng ngắn. Bản yêu cầu nháp dùng mẫu đi kèm skill. Chạy lại cùng cấu hình để xem CLI báo không có thay đổi.

## Xử lý khi gặp trở ngại

Nếu CLI báo xung đột, xem đường dẫn được liệt kê. Bản thử giữ nguyên tệp có sẵn khác nội dung dự kiến. Dùng một repo đích mới cho lượt thử này. Nếu tiến trình bị dừng đột ngột và còn hồ sơ tại `.agent-system/local/init-transaction/`, giữ hồ sơ để đối chiếu trước khi xử lý thủ công. Lệnh `recover` thuộc phần triển khai tiếp theo.

Về [trang bắt đầu](00-README.md).
