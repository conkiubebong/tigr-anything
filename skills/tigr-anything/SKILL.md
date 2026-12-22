---
name: tigr-anything
description: Checklist port project/module Tigr và DaoMaiUI.
---

# Tigr-anything

## 1. Project

- Xác định source, target, base SHA, owner.
- Làm trong clone hoặc nhánh cục bộ; không tạo nhánh remote.
- Ghi compiler, lock, target matrix, port gaps.
- Không trộn fix compiler/module vào project.
- Cây project: theo skill `tigr-repository-layout` của repo Tigr ("Application (project)"); không tạo `tigr.toml` hoặc `tigr.lock`.

## 2. Module

- Phân biệt thư viện Tigr và module cài trong ứng dụng trước khi chọn quy trình.
- Thư viện `tigr_*` dùng import, catalog và layout/release của hệ sinh thái Tigr.
- Module DaoMai Router là gói ZIP có `daomai.main`, quyền và vòng đời install/start/stop/upgrade/restore của Router; dùng hợp đồng đóng gói trong repo Router. Thư viện Tigr có thể là phụ thuộc của gói này. Kiểm tra cài gói, khởi động lại và dữ liệu lưu bền trên Router; không đưa gói Router vào catalog thư viện Tigr.
- Tra catalog trước khi viết mới.
- Cập nhật module cùng lĩnh vực trước khi tạo module mới.
- Module mới dùng tên `tigr_<name>` và layout chuẩn.
- Module riêng của contributor là nguồn bên ngoài.
- Thư viện Tigr dùng ZIP theo định dạng installer trong skill `tigr-module-layout` của repo Tigr (`skills/tigr-module-layout`): `ZIP_STORED`, đường dẫn portable và URL release đúng phiên bản. Kiểm tra giải nén trước tag, rồi cài mới và thử import native sau phát hành; module Router giữ hợp đồng ZIP riêng của Router.

## 3. Dependency

- Tìm crate Rust/package Go phù hợp.
- Chỉ dùng MIT, Apache-2.0, BSD, ISC hoặc Zlib.
- Ghi source, commit, license, API và platform.
- Không đưa secret/private code/private endpoint vào repo.

## 4. Nhánh / PR

- Release chỉ từ `main`. Không tạo thêm nhánh remote và không để nhánh remote nào lại.
- Làm trong clone hoặc nhánh cục bộ đặt tên theo `<project-or-module-slug>`.
- Fetch, đọc các commit mới nhất trên `origin/main`, ghi base SHA và rebase lên `origin/main` trước khi push.
- Chỉ push `main`; tag từ `main`.
- Contributor bên ngoài làm trên fork của họ rồi gửi thay đổi để owner duyệt; owner merge vào `main`.
- Trước merge, fetch lại `main` và đối chiếu phần giao nhau. Giữ các bản vá đã có; chỉ ghép phần còn thiếu nếu main đã sửa một phần, rồi chạy lại gate của mã kết hợp. Không khôi phục file cũ đè cấu trúc mới.
- Merge vào `main` khi hạng mục đã qua review/gate và được người dùng ủy quyền; kiểm tra lại trên main rồi xóa nhánh/worktree cục bộ đã xong sau khi xác nhận không còn unique work. Giữ nhánh cục bộ còn blocker.
- Giữ dirty worktree và useful commit của agent khác.
## 5. Test / gate

- Chạy gate đúng target: Windows, Linux, Android, Web.
- Công cụ phân tích và kiểm chứng của toolkit: `tigr-anything analyze-rust|analyze-go|analyze-python`, `record` / `replay` / `gate` cho CLI, `record-library` / `verify-library` cho thư viện, và `tigr-unit` để thay từng hàm. Xem skill `tigr-anything:tigr-anything` của plugin và README của repo.
- UI debug: build → inspect → screenshot → replay → stress. Test UI để dưới `test/<feature>/`, chạy từng ca bằng `daomai run`, lấy cây UI và ảnh thật trước khi khẳng định.
- Port từ HTML/CSS sang DaoMaiUI, đo RAM, font registry, dict tạm và các ghi chú gate khác: xem [references/gates.md](references/gates.md) và [quy trình Web → DaoMaiUI](../framework-to-daomaiui/references/web-to-daomaiui.md).
- Production: build không debug → smoke → scan.
- Ghi command, version, artifact, checksum, kết quả.
- Không gọi structural check là runtime test.
## 6. Merge / release

- Chỉ merge sau khi diff, license và gate đạt.
- Test lại trên `main` sau owner merge.
- Release chính thức chỉ từ `main` đã duyệt; tag từ `main`.
- Ưu tiên GitHub Action.
- Rate-limit: đóng ZIP + SHA-256 rồi release thủ công.
- Cài artifact bằng `daomai install` và smoke test.
- Contributor được release repo riêng, không gọi là release chính thức.

## 7. Catalog

- Chỉ cập nhật catalog sau release chính thức.
- Chạy `catalog\build_catalog.ps1`.
- Không sửa catalog bằng tay.

## 8. Cleanup

- Không để nhánh remote nào ngoài `main`.
- Nhánh cục bộ hữu ích xong: owner merge → test → xóa nhánh/worktree.
- Nhánh cục bộ vô ích: xóa sau khi kiểm tra unique work.
- Blocker/review ngoài: giữ nhánh cục bộ và ghi lý do.
## 9. Skill maintenance

- Giữ cấu trúc mục lớn → mục con → bullet ngắn.
- Cập nhật mục lục khi thêm mục.
- Xóa nội dung cũ, trùng hoặc obsolete.
- Sau mỗi đợt port UI, cập nhật tài liệu Web → DaoMaiUI nếu có bài học tái hiện được và dùng lại ở dự án khác. Ghi triệu chứng, nguyên nhân đã xác minh, cách sửa và phép kiểm trong một mục ngắn.

## 10. Build provenance / toolchain

- `--version` hoặc help phải hiện version, source commit và dirty/clean.
- Artifact ghi commit, target, toolchain và thời điểm build.
- Source mới hơn compiler: rebuild compiler trước.
- Dùng source/test/helper `.tg` và chạy bằng `daomai run`.
- Python chỉ dùng khi gate ngoài bắt buộc làm oracle/host tool.
- Không dùng binary, cache hoặc seed không rõ commit.
