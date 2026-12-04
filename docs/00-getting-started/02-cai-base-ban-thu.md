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

## Kết nối GitHub khi khởi tạo

Nhấn Enter ở câu hỏi URL để cài cục bộ. Base giữ nguyên cấu hình Git hook. Để kết nối sau, chạy lại với cùng thư mục và cấu hình, thêm `--github`.

Để dùng GitHub, chuẩn bị repo đã tạo, cấu hình tên và email Git, đăng nhập GitHub CLI bằng `gh auth login` và bảo đảm Git có quyền push qua HTTPS. Git hook chạy bằng lệnh `python` trên PATH, cần các thư viện trong [danh sách phụ thuộc của hook](../../hooks/requirements-docs.txt). Khi chạy từ mã nguồn, cài bằng `python -m pip install -r hooks/requirements-docs.txt`.

```powershell
base init --repo . --github https://github.com/OWNER/REPO
base init --repo . --github https://github.com/OWNER/REPO --apply
```

Thay URL ví dụ bằng repo của dự án đích. Với remote rỗng, kế hoạch tạo commit README đầu tiên trên `main`. Với remote có lịch sử, Base dùng nhánh mặc định hiện có. Bản áp dụng cài tài nguyên và Git hook trên `task/init-base`, push rồi mở PR vào nhánh mặc định. URL PR xuất hiện trong terminal. Thêm `--protect-branch` nếu muốn tạo ruleset yêu cầu PR và một approval; thao tác này cần quyền quản trị. Nếu push thành công nhưng mở PR lỗi, sửa quyền rồi chạy lại cùng lệnh từ nhánh khởi tạo.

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
