---
id: base-target-project-info
title: "Thông tin chung của dự án đích"
type: reference
status: draft
updated: '2026-12-02'
---

# Thông tin chung của dự án đích

Điền trang này khi thiết lập Base trong repo đích. Đây là trang tra cứu cho người và Codex. Các tệp cấu hình được liên kết bên dưới là nguồn để kiểm tra giá trị thực tế.

## Config (điền khi áp vào dự án)

- `{{PROJECT}}` — tên dự án.
- `{{CLIENT}}` — khách hàng hoặc stakeholder gửi yêu cầu.
- `{{TEAM_LEAD}}` — trưởng nhóm.
- `{{JIRA_PROJECT}}` — board Jira chính, nếu dùng.
- `{{JIRA_SANDBOX}}` — board Jira sandbox, nếu có.
- `{{DOCS_VAULT}}` — thư mục docs vault, tính từ gốc repo nếu dùng đường dẫn nội bộ.
- `{{LANG_PRIMARY}}` / `{{LANG_SECONDARY}}` — ngôn ngữ tài liệu, mặc định `VI` và `EN` theo thứ tự.

## Nhận diện dự án

- Mô tả ngắn — {{PROJECT_SUMMARY}}
- Repo — `{{REPO_URL}}`
- Nhánh mặc định — `{{DEFAULT_BRANCH}}`

## Cấu hình riêng của repo

| Mục | Giá trị hoặc nguồn cần ghi |
|---|---|
| Công nghệ và phiên bản | {{TECH_STACK}} |
| Thư mục làm việc | {{WORKSPACE_LAYOUT}} |
| Lệnh thiết lập | `{{SETUP_COMMAND}}` |
| Lệnh chạy | `{{RUN_COMMAND}}` |
| Lệnh kiểm thử | `{{TEST_COMMAND}}` |
| Tệp cấu hình môi trường mẫu | `{{ENV_EXAMPLE_PATH}}` |
| Quy ước riêng cho Base | {{BASE_CONVENTIONS}} |
| Ràng buộc phát triển | {{DEVELOPMENT_CONSTRAINTS}} |

Dẫn tới nguồn xác minh phiên bản, lệnh và cấu hình khi có. Giữ giá trị bí mật trong nơi quản lý bí mật của dự án.

## Điểm vào liên quan

- [Bắt đầu làm việc](00-README.md) để tìm bài thiết lập và cách chạy.
- [Yêu cầu và phạm vi](../01-requirements/00-README.md) để tra mục tiêu, người dùng và tiêu chí nghiệm thu.
- [Kiến trúc hệ thống](../03-architecture/00-README.md) và [bản đồ module](../02-modules/00-MODULE-MAP.md) để tìm thành phần hoặc đặc tả chi tiết.

Khi chuyển trang sang repo đích, điền các trường đã xác minh, cập nhật ngày và chỉnh các liên kết. Với trường tùy chọn như Jira, ghi rõ không áp dụng nếu dự án không dùng.
