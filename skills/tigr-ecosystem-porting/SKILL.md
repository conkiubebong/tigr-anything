---
name: tigr-ecosystem-porting
description: Checklist port project và xây module Tigr.
---

# Tigr ecosystem porting

## 1. Phân loại

- Project độc lập: không dùng tiền tố `tigr_`.
- Module import được: dùng `tigr_<name>`.
- Xác định loại trước khi tạo repo.

## 2. Tìm module

- Đọc `E:\github\tigr-anything\catalog\CATALOG.md`.
- Tìm repo `tigr_*` và `vendor/`.
- Có module phù hợp: cài và dùng bản đã cài.
- Thiếu API: cập nhật module cũ trước.

## 3. Tìm nguồn

- Tìm Rust/Go có benchmark và test.
- Chỉ dùng MIT, Apache-2.0, BSD, ISC hoặc Zlib.
- Ghi source, commit, license và giới hạn.
- Không chép private logic hoặc secret.

## 4. Tạo / port module

- Claim tên trước khi tạo.
- Dùng layout `tigr-module-layout`.
- Điền đủ trường catalog trong `update.json`.
- Ghi `MODULE_MAP.md` và `LICENSE-UPSTREAM`.
- Test từng phần, edge case và dữ liệu hỏng.
- Benchmark release và tối ưu điểm nóng.

## 5. Branch / PR

- Dùng `codex/<project-or-module-slug>` hoặc fork.
- Contributor có thể release repo riêng.
- Repo chính chỉ merge/release sau owner review.
- Sau owner merge mới cập nhật catalog chính thức.

## 6. Release / cleanup

- Chạy `pack-module.ps1 -CheckOnly`.
- Release từ `main` đã được owner merge.
- Rate-limit: đóng ZIP + checksum thủ công.
- Chạy `daomai install` và smoke test.
- Sau merge/test: xóa branch/worktree cũ.
- Giữ dirty worktree của agent khác.

## 7. Skill maintenance

- Giữ mục lớn → mục con → bullet ngắn.
- Xóa hướng dẫn cũ hoặc trùng khi cập nhật.
- Không thêm lịch sử, version baseline hoặc ví dụ dài.

## 8. Build provenance / toolchain

- Ghi source commit, compiler commit, target và toolchain cho mỗi build.
- Dùng `.tg` và `daomai run` cho code/test/helper của Tigr.
- Python chỉ là oracle/host tool khi gate bắt buộc.
- Compiler cũ hoặc commit không rõ: rebuild trước.
