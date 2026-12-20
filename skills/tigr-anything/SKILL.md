---
name: tigr-anything
description: Checklist port project/module Tigr và DaoMaiUI.
---

# Tigr-anything

## 1. Project

- Xác định source, target, base SHA, owner.
- Tạo `codex/<project-slug>` hoặc fork.
- Ghi compiler, lock, target matrix, port gaps.
- Không trộn fix compiler/module vào project.

## 2. Module

- Tra catalog trước khi viết mới.
- Cập nhật module cùng lĩnh vực trước khi tạo module mới.
- Module mới dùng tên `tigr_<name>` và layout chuẩn.
- Module riêng của contributor là nguồn bên ngoài.

## 3. Dependency

- Tìm crate Rust/package Go phù hợp.
- Chỉ dùng MIT, Apache-2.0, BSD, ISC hoặc Zlib.
- Ghi source, commit, license, API và platform.
- Không đưa secret/private code/private endpoint vào repo.

## 4. Branch / fork / PR

- Dùng `codex/<project-or-module-slug>`.
- Fetch và kiểm tra `main` trước khi tạo branch.
- Contributor làm branch/fork rồi mở PR.
- Owner duyệt và merge repo chính.
- Giữ dirty worktree và useful commit của agent khác.

## 5. Test / gate

- Chạy gate đúng target: Windows, Linux, Android, Web.
- UI debug: build → inspect → screenshot → replay → stress.
- Port từ HTML/CSS sang DaoMaiUI: dùng [quy trình Web → DaoMaiUI](../framework-to-daomaiui/references/web-to-daomaiui.md) để đo bản web đang chạy, hoàn thiện từng tab và kiểm tra cả widget ẩn, API thật, resize và RAM.
- Trước khi vẽ widget, dùng [bảng thông số và script thu từ DevTools](../framework-to-daomaiui/references/web-widget-contract.md). Lưu tên widget theo tab và vùng cha, giá trị CSS cùng nguồn token, cạnh neo, breakpoint, trạng thái ẩn và mốc animation. Đo một mẫu cho mỗi họ rồi dùng lại style và primitive cho các tab.
- Khi một tab có nhiều widget, dùng [trình tự đo nhanh và phiếu vị trí](../framework-to-daomaiui/references/web-widget-contract.md#quy-trình-nhanh-cho-một-tab). Ưu tiên dựng khung/track và kiểm một mẫu hoàn chỉnh trước, sau đó áp cho các widget cùng biến thể. Dùng bộ lấy mẫu animation theo thời gian cố định để đo các hiệu ứng ngắn.
- Trước khi bàn giao mỗi tab, dùng [bảng rà soát theo tab](../framework-to-daomaiui/references/web-widget-contract.md#bàn-giao-một-tab-để-người-sau-có-thể-port-ngay). Ghi riêng vị trí trong trang và sai số crop, các bước mở widget ẩn, kết nối API, hiệu ứng mở/đóng và các mục còn thiếu bằng chứng. Với chữ chồng nhau hoặc xuống dòng sai, bật `textRects` cho từng nhãn cần đo rồi đối chiếu ảnh.
- Khi widget đủ rect nhưng nút không bấm được, lấy mẫu hit ở tâm và mép, rồi đo `clientHeight`, `min-height` và clip của các pane cha. Replay cuộn và click thật trước khi kết luận nút đã port xong.
- Trong bộ replay chạy nhiều màn hình cùng tiến trình, tái sử dụng font face đã nạp khi tạo `Ui` mới. Registry font là tài nguyên toàn tiến trình có giới hạn. Nếu một ca chạy riêng tải font được còn bộ đầy đủ trả handle 0, đếm số lần đăng ký lại cùng font trước khi sửa layout.
- Khi đo RAM thực của Windows, chạy thêm `--mem-stats` mà không bật `--mem-debug` và lấy working set theo thời gian. `--mem-debug` của runtime native giữ các block đã free trong quarantine để phát hiện use-after-free, nên working set đo ở chế độ đó có thể tăng dù `live` giữ nguyên.
- Nếu dict tạm làm `live` tăng theo khung, so hai ca Tigr độc lập chỉ khác kiểu giá trị với `--mem-stats` và `--emit-mir`. Trên 0.2.36 và một bản làm việc 0.2.37, `dict[str, bool]` thiếu lệnh thu hồi dict ở cuối hàm trong khi `dict[str, int]` có `release`. Với bảng UI cần tra chỉ số theo khóa, dùng ánh xạ chỉ số và chạy lại stress. Kiểm tra lại ca bool bằng đúng executable trước khi kết luận hồi quy compiler đã được vá.
- UI test source lives under the project root `test/<feature>/`; do not scatter UI test `.tg` files under `app/`, `src/`, or feature implementation directories. Keep one feature/action per subdirectory and put dumps, screenshots, logs and temporary binaries under ignored `work/`.
- Run each UI case with `daomai run` from its `.tg` entrypoint. A UI case must launch or attach to the real app, perform the requested click/touch/key action, then collect a bounded UI tree/accessibility dump and screenshot before asserting the result.
- Prefer the DaomaiUI inspector MCP for native tree/screenshot evidence. Use `ui.click`/scenario only when the connected inspector exposes interaction; otherwise drive the native window through the real input harness and record that limitation instead of claiming MCP click coverage.
- Store the exact executable path/hash, compiler/module commit, test command and dump paths in the test result; never treat a static import check as a UI runtime test.
- Production: build không debug → smoke → scan.
- Ghi command, version, artifact, checksum, kết quả.
- Không gọi structural check là runtime test.

## 6. Merge / release

- Chỉ merge sau khi diff, license và gate đạt.
- Test lại trên `main` sau owner merge.
- Release chính thức chỉ từ `main` đã duyệt.
- Ưu tiên GitHub Action.
- Rate-limit: đóng ZIP + SHA-256 rồi release thủ công.
- Cài artifact bằng `daomai install` và smoke test.
- Contributor được release repo riêng, không gọi là release chính thức.

## 7. Catalog

- Chỉ cập nhật catalog sau release chính thức.
- Chạy `catalog\build_catalog.ps1`.
- Không sửa catalog bằng tay.

## 8. Cleanup

- Branch đang làm: giữ.
- Branch hữu ích xong: owner merge → test → xóa branch/worktree.
- Branch vô ích: xóa sau khi kiểm tra unique work.
- Blocker/review ngoài: giữ branch và ghi lý do.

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
