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
