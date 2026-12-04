# Base for Dev

Base thiết lập hướng dẫn, tài liệu khởi đầu và skill cho dự án đích dùng ứng dụng Codex trên Windows.

## Cài CLI trên Windows

Chuẩn bị `uv` và PowerShell. Lệnh sau cài đúng Base `1.0.0` từ tag GitHub. Git cần có trên PATH.

```powershell
uv tool install "git+https://github.com/Nozs002/Base-for-dev.git@v1.0.0"
base init --help
```

Để cài bản mới nhất đang có trên [PyPI](https://pypi.org/project/nozs002-base/), dùng `uv tool install nozs002-base`. Khi `1.0.0` xuất hiện trên PyPI, người đã cài gói từ PyPI và dùng phiên bản không ghim có thể chạy `uv tool upgrade nozs002-base`. Nếu đã cài từ tag GitHub và muốn chuyển sang PyPI, chạy `uv tool install --force nozs002-base` sau khi bản cần dùng xuất hiện trên PyPI.

## Khởi tạo dự án đích

Mở PowerShell tại gốc thư mục dự án đích. Lệnh đầu hiển thị kế hoạch. Thêm `--apply` để áp dụng, rồi xác nhận khi được hỏi.

```powershell
base init --repo . --project "Lịch hẹn"
base init --repo . --project "Lịch hẹn" --apply
```

Nhấn Enter khi được hỏi URL GitHub để cài cục bộ. Nếu đang ở nhánh `main` và kế hoạch cần ghi tệp, hãy chuyển sang nhánh làm việc trước khi áp dụng cục bộ.

### Kết nối GitHub

Chuẩn bị repo GitHub đã tạo, Git có quyền push qua HTTPS, GitHub CLI đã đăng nhập bằng `gh auth login` và Python trên PATH có `markdown-it-py` cùng `PyYAML` để chạy hook kiểm tra tài liệu. Thay URL ví dụ bằng URL của dự án đích. Xem [hướng dẫn cài và xử lý xung đột](docs/00-getting-started/02-cai-base-ban-thu.md).

```powershell
base init --repo . --project "Lịch hẹn" --github https://github.com/OWNER/REPO
base init --repo . --project "Lịch hẹn" --github https://github.com/OWNER/REPO --apply
```

Với repo GitHub trống, Base tạo một commit README trên `main` để làm điểm xuất phát. Với repo đã có lịch sử, Base dùng nhánh mặc định hiện có. Base cài tài nguyên và Git hook trên `task/init-base`, push nhánh rồi in URL của PR để review.

### Bắt đầu trong Codex

Mở dự án đích trong Codex. Đọc `AGENTS.md`, mở mục lục `docs/00-INDEX.md` và gọi skill `nozs002-requirements-interview` để làm rõ yêu cầu ban đầu.

### Chạy từ mã nguồn

Nếu đã có mã nguồn Base, chạy `uv tool install .` từ thư mục chứa `pyproject.toml`. Với Python 3.10 trở lên trên PATH, cũng có thể dùng `.\base.cmd init --repo <đường-dẫn-dự-án-đích>` với các tùy chọn ở trên.

## Thành phần

| Vị trí | Nội dung |
|---|---|
| [base.py](base.py) | CLI xem trước và cài vào repo đích mới. |
| [docs](docs/00-INDEX.md) | Tài liệu sử dụng Base và khung tài liệu. |
| [skills](skills/) | Skill viết tài liệu, chuyển đổi skill, phỏng vấn yêu cầu và thiết kế module. |
| [templates](templates/du-an-dich/) | Mẫu tài liệu dành cho repo đích. |
| [hooks](hooks/) | Tài nguyên hook Codex, kiểm tra Git cục bộ và kiểm tra pull request trên GitHub. |
| [rules](rules/git-github.md) | Quy tắc làm việc với Git và GitHub. |
