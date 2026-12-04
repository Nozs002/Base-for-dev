# Quy tắc làm việc với Git và GitHub

Áp dụng cho người dùng và agent khi làm việc trong dự án đích dùng Base. Bảo vệ `main`, làm việc trên nhánh riêng và đưa thay đổi vào nhánh bảo vệ qua pull request (PR). Cách đặt nhánh, commit, review và phát hành được điều chỉnh từ quy trình của Smart Door System. [Nguồn tham khảo](https://github.com/Nozs002/Smart-Door-System/blob/main/CONTRIBUTING.md) · [CI/CD tham khảo](https://github.com/Nozs002/Smart-Door-System/blob/main/docs/08-process/ci-cd.md)

## Nhánh và phạm vi sửa

Với remote GitHub rỗng, khởi tạo `main` bằng một commit README sau khi duyệt kế hoạch. Nếu repo đã có lịch sử, dùng nhánh mặc định hiện có. Từ commit xuất phát đó, tạo `task/init-base`, cài Base cùng Git hook rồi push nhánh công việc và mở PR. Xem [hướng dẫn kết nối GitHub](../docs/00-getting-started/02-cai-base-ban-thu.md).

- Dùng `main` cho phiên bản ổn định. Trước khi chỉnh tệp, kiểm tra nhánh và thay đổi đang có. Nếu đang ở `main`, chuyển sang nhánh làm việc trước khi sửa. Cấm sửa tệp, commit, push trực tiếp, force push hoặc xóa `main` trong quy trình làm việc thường ngày.
- Với dự án mới, dùng luồng `nhánh công việc → PR → main`. Khi repo đích đã chọn `dev` làm nhánh tích hợp, tạo nhánh từ `dev`, đưa thay đổi vào `dev` qua PR, rồi mở PR phát hành từ `dev` vào `main`. Áp dụng cùng quy tắc bảo vệ cho `dev` khi dùng mô hình này.
- Tạo nhánh từ phiên bản cập nhật của nhánh đích. Commit trên nhánh có tên dạng `feature/doi-lich`, `bug/sai-mui-gio`, `docs/huong-dan-cai-dat` hoặc `task/cap-nhat-ci`. Sau tiền tố dùng chữ thường ASCII, chữ số và dấu gạch ngang giữa các từ. Các tiền tố khác, như `codex/`, cần đổi sang tiền tố tương ứng với loại việc trước khi commit.
- Giữ thay đổi của người dùng và chỉ đưa tệp thuộc phạm vi công việc vào commit. Tạo nhánh, commit, push, mở PR, merge, tag hoặc release theo yêu cầu và quyền đã được người dùng giao.

## Commit

- Mỗi commit mô tả một thay đổi có mục đích rõ. Hook `commit-msg` yêu cầu dòng đầu theo dạng `<loại>: <mô tả ngắn>` với `add`, `fix`, `refactor`, `docs`, `test` hoặc `chore`. Ví dụ `fix: giữ lịch cũ khi khung giờ mới đã kín`. Có thể thêm phần mô tả chi tiết sau dòng tiêu đề.
- Trước khi commit, xem diff phần đã stage, chạy các kiểm tra liên quan và xác nhận tệp nằm trong phạm vi. Ghi rõ kiểm tra chưa chạy và nguyên nhân khi bàn giao.
- Giữ mật khẩu, token, khóa riêng và cấu hình bí mật ngoài Git. Dùng giá trị mẫu an toàn trong `.env.example`. Nếu bí mật đã vào commit, báo người phụ trách và thu hồi hoặc thay giá trị bị lộ.

## Pull request, review và merge

1. **Mở đúng PR.** Kiểm tra nhánh nguồn và nhánh đích. Mô tả mục tiêu, thay đổi chính, cách kiểm chứng và kết quả. Gắn liên kết tới issue, đặc tả hoặc kế hoạch khi có. Nêu giới hạn và bước vận hành nếu có ảnh hưởng.
2. **Review và xử lý phản hồi.** Trước khi merge vào nhánh bảo vệ, cần ít nhất một người khác chấp thuận, xử lý hoặc thống nhất các góp ý còn mở và chạy lại kiểm tra bị ảnh hưởng nếu PR đổi. Review của agent hỗ trợ phát hiện vấn đề. Approval trên GitHub vẫn theo quyền của repo đích.
3. **Kiểm tra trước khi merge.** Xác nhận PR đã hết xung đột và các check bắt buộc đang xanh cho phiên bản sắp merge. Chỉ thực hiện merge khi có quyền và theo phương thức repo chọn. Giữ trạng thái chờ nếu còn thiếu review, kiểm thử hoặc quyết định.

## GitHub Actions và bảo vệ nhánh

- Đặt ruleset cho `main` và `dev` nếu có. Yêu cầu PR, ít nhất một approval, xử lý hết trao đổi review, các check bắt buộc thành công, chặn force push và xóa nhánh. Rà soát quyền bỏ qua ruleset để chính sách áp dụng cho đúng người và bot.
- Khi repo dùng workflow Base, đưa `Base diff check` và `Base docs check` vào danh sách bắt buộc sau khi các job xuất hiện. Sửa metadata, liên kết và thêm đường dẫn từ mục lục tới các tài liệu mới trước khi push. Với kiểm thử, build và các kiểm tra chuyên môn, dùng workflow của dự án đích và môi trường kiểm thử phù hợp. Tách việc kiểm tra PR khỏi việc phát hành hoặc triển khai.
- Hook Git hỗ trợ kiểm tra cục bộ khi commit và push. Hook Codex hỗ trợ chặn `apply_patch` trên `main`. GitHub ruleset thực thi điều kiện nhận thay đổi trên remote. [Quy tắc bảo vệ nhánh GitHub](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets)

## Tag và phát hành

- Khi dự án đích dùng Semantic Versioning, tạo tag `vMAJOR.MINOR.PATCH` trên đúng commit đã được merge vào `main` và đã qua kiểm chứng. Giữ tag đã phát hành ổn định. Nếu cần sửa bản đã phát hành, tạo phiên bản mới.
- GitHub Release ghi tính năng mới, lỗi đã sửa, thay đổi tương thích và bước nâng cấp hoặc quay lui khi áp dụng. Với repo có pipeline phát hành riêng, dùng mốc và quyền phát hành theo pipeline đó.
