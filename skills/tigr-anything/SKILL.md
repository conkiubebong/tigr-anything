---
name: tigr-anything
description: Checklist port project/module Tigr và DaoMaiUI.
---

# Tigr-anything

## 1. Project

- Xác định source, target, base SHA, owner.
- Ghi compiler, lock, target matrix, port gaps.
- Không trộn fix compiler/module vào project.
- Cây project: theo skill `tigr-repository-layout` của repo Tigr ("Application (project)"); không tạo `tigr.toml` hoặc `tigr.lock`.
- Dự án có giao diện: chọn style bằng skill `tigr-ui-styles` trước khi dựng màn hình đầu tiên, rồi ghi style đã chọn vào README.
- Chia việc cho nhiều agent/đoạn chat: phối hợp bằng skill [TigrMCP_AI](../TigrMCP_AI/SKILL.md) (claim file) cùng `tigr-anything port-plan next <root> --claim` (nhận gói port).

### Port chính xác (bắt buộc)

- Trước khi port: đọc [tiêu chuẩn port](references/porting-standard.md) và đối chiếu [giới hạn nền tảng](references/platform-limits.md).
- Lệch bản gốc: ghi `PORT_DEVIATIONS.md`, sửa trước khi làm đơn vị tiếp, thêm test hồi quy.
- Chưa kiểm = chưa đạt; sổ còn mục mở thì không được báo xong.

### Định tuyến skill port theo loại mã

- Bộ skill port nằm ở repo TigrGraph: <https://github.com/conkiubebong/TigrGraph/tree/main/docs/skills>. Có bản checkout TigrGraph thì đọc `docs/skills` của bản đó.
- Đọc `RULES.md` (bắt buộc), rồi `port-workflow`.
- Theo lớp: `port-ui-skeleton` → `port-ui-logic` → `port-backend` (phụ thuộc thắng thứ tự).
- Theo nguồn: `port-html-css`, `port-js-ts`, `port-rust`, `port-go`, `port-python`.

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
- UI debug: build → inspect → screenshot → replay → stress. Test UI để dưới `test/ui/`, chạy từng ca bằng `daomai run` (cả bộ bằng `test/run_tests.ps1`), lấy cây UI và ảnh thật trước khi khẳng định.
- Port từ HTML/CSS sang DaoMaiUI, đo RAM, font registry, dict tạm và các ghi chú gate khác: xem [references/gates.md](references/gates.md) và [quy trình Web → DaoMaiUI](../framework-to-daomaiui/references/web-to-daomaiui.md).
- Production: build không debug → smoke → scan.
- Ghi command, version, artifact, checksum, kết quả.
- Không gọi structural check là runtime test.
## 6. Merge / release

- Chỉ merge sau khi diff, license và gate đạt; nhánh và tag theo mục 4.
- Test lại trên `main` sau owner merge.
- Ưu tiên GitHub Action.
- Rate-limit: đóng ZIP + SHA-256 rồi release thủ công.
- Cài artifact bằng `daomai install` và smoke test.
- Contributor được release repo riêng, không gọi là release chính thức.
## 7. Catalog

- Chỉ cập nhật catalog sau release chính thức.
- Chạy `catalog\build_catalog.ps1`.
- Không sửa catalog bằng tay.

## 8. Cleanup

- Xóa nhánh/worktree cục bộ theo mục 4, sau khi kiểm tra không còn unique work.
- Blocker/review ngoài: giữ nhánh cục bộ và ghi lý do.
## 9. Skill maintenance

- Giữ cấu trúc mục lớn → mục con → bullet ngắn.
- Xóa nội dung cũ, trùng hoặc obsolete.
- Sau mỗi đợt port UI, cập nhật tài liệu Web → DaoMaiUI nếu có bài học tái hiện được và dùng lại ở dự án khác. Ghi triệu chứng, nguyên nhân đã xác minh, cách sửa và phép kiểm trong một mục ngắn.

## 10. Build provenance / toolchain

- `--version` hoặc help phải hiện version, source commit và dirty/clean.
- Artifact ghi commit, target, toolchain và thời điểm build.
- Source mới hơn compiler: rebuild compiler trước.
- Dùng source/test/helper `.tg` và chạy bằng `daomai run`.
- Python chỉ dùng khi gate ngoài bắt buộc làm oracle/host tool.
- Không dùng binary, cache hoặc seed không rõ commit.

## 11. DaoMaiUI: khả năng có sẵn (kiểm ở tigr_daomaiui 0.3.39)

- Đọc `daomaiui/docs/` (`web.md`, `web-boundary.md`, `debug-inspector.md`) trước khi kết luận là thiếu.
- Web `--web` (mặc định): HTML/CSS render ở server, không có JavaScript. Đây không phải giao diện thời gian thực.
- Web `--web=enhanced`: thêm đúng các khả năng được yêu cầu (`page.enhance(...)`), gồm realtime và debug-inspector.
- Web `--wasm`: chạy mã Tigr trong trình duyệt. Lõi `Ui` và `UiFramebuffer` build được (đã thử build, chưa chạy trong trình duyệt). Trình biên dịch chỉ sinh file `.wasm`, không sinh HTML/JS: cần lớp chủ cung cấp import `tigr` (vẽ canvas, sự kiện, WebSocket). Entry có import cửa sổ Win32 không build được, cần entry riêng.
- Chưa thấy giải mã video cho web. Màn hình điện thoại trên web cần nâng module (lớp chủ WASM và canvas/WebCodecs).
- MCP native: app mở `UiDebugServer`, client dùng `daomaiui/debug/mcp/main.tg` (Windows). MCP web: `daomai bridge-mcp-web`, trang phải bật debug-inspector.
- Một app cho native, web, wasm và gateway: API view ở `daomaiui/view_model.tg` (trên `main`, chưa phát hành), MCP chung `daomaiui/docs/mcp.md`, gateway `daomaiui/docs/remote.md`. Video mới có ở web (WebCodecs); native và wasm chưa giải mã.
- Port UI: chụp ảnh bản đang chạy và so với bản gốc trước khi báo là xong hoặc bảo người dùng mở xem.

For an Android original with XML layouts, run `tigr-anything ui spec --android PROJECT OUT` and port the cards in order with `ui spec next` and `done`; read `coverage.md` before claiming a screen is complete (Compose, views built in code and many listeners are not on cards). Run `tigr-anything sql PROJECT` for the schema and the code that queries each table.
