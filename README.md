# Base for Dev

Base cài hướng dẫn, tài liệu khởi đầu và skill vào repo đích để người dùng làm việc với ứng dụng Codex. Bản thử đầu tiên chạy trên Windows bằng Python đã cài trên máy và tập trung vào repo đích mới.

## Chạy bản thử

Tên gói Python là `nozs002-base`, lệnh sau khi cài là `base`. Khi phiên bản đầu tiên được phát hành lên PyPI, có thể chạy từ thư mục dự án đích bằng PowerShell:

```powershell
uvx --from nozs002-base base init --repo . --project "Lịch hẹn"
uvx --from nozs002-base base init --repo . --project "Lịch hẹn" --apply
```

Để dùng thường xuyên, chạy `uv tool install nozs002-base` một lần rồi gọi trực tiếp `base init` với cùng tham số. Để thử trước khi phát hành, chạy `uv tool install .` từ thư mục mã nguồn Base.

### Chạy từ mã nguồn

Chuẩn bị Python 3.10 trở lên trên `PATH` và một thư mục đích mới đã tồn tại. Chạy PowerShell từ thư mục chứa `base.cmd`:

```powershell
.\base.cmd init --repo "D:\Workspace\Projects\Lich Hen Moi" --project "Lịch hẹn"
.\base.cmd init --repo "D:\Workspace\Projects\Lich Hen Moi" --project "Lịch hẹn" --apply
```

Lệnh đầu xem trước cấu hình và những tệp sẽ tạo. Lệnh thứ hai áp dụng phương án. Có thể chạy `python .\base.py init` với cùng tham số. Xem [hướng dẫn cài bản thử](docs/00-getting-started/02-cai-base-ban-thu.md) để biết cách điền thêm cấu hình và xử lý xung đột.

Sau khi cài, mở repo đích trong ứng dụng Codex và thử skill `nozs002-requirements-interview`. Điểm vào là `AGENTS.md`. Tài liệu của repo đích được tìm từ mục lục đã cài.

## Thành phần

| Vị trí | Nội dung |
|---|---|
| [base.py](base.py) | CLI xem trước và cài vào repo đích mới. |
| [docs](docs/00-INDEX.md) | Tài liệu sử dụng Base và khung tài liệu. |
| [skills](skills/) | Skill viết tài liệu, chuyển đổi skill, phỏng vấn yêu cầu và thiết kế module. |
| [templates](templates/du-an-dich/) | Mẫu tài liệu dành cho repo đích. |
| [hooks](hooks/) | Tài nguyên hook Codex, kiểm tra Git cục bộ và kiểm tra pull request trên GitHub. |
| [rules](rules/git-github.md) | Quy tắc làm việc với Git và GitHub. |

Bản thử `init` cài skill phỏng vấn yêu cầu cùng tài liệu khởi đầu. Với `--github`, Base cài thêm Git hook, push nhánh công việc và mở PR theo [hướng dẫn kết nối GitHub](docs/00-getting-started/02-cai-base-ban-thu.md). Hook Codex và workflow GitHub Actions vẫn là tài nguyên để tích hợp ở lượt sau.
