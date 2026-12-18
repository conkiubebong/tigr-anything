---
name: tigr-module-catalog
description: Tra và cập nhật catalog module Tigr.
---

# Tigr module catalog

## 1. Tra catalog

- Đọc `E:\github\tigr-anything\catalog\CATALOG.md`.
- Đọc `catalog.json` khi cần tìm bằng máy.
- Tìm theo domain, keyword, API và platform.
- Kiểm tra repo `tigr_*` và vendor.

## 2. Chọn module

- So sánh API, platform, license, test và release.
- Chọn module đã kiểm chứng đúng target.
- Thiếu API: cập nhật module cùng lĩnh vực.
- Tránh tạo module trùng.

## 3. Module bên ngoài

- Contributor được sở hữu repo và release riêng.
- Ghi URL, version, commit và SHA-256.
- Module ngoài chưa phải module chính thức.

## 4. Cập nhật catalog

- Owner duyệt trước khi đưa module vào catalog chính.
- Chỉ cập nhật sau release chính thức.
- Chạy `catalog\build_catalog.ps1`.
- Chạy `catalog\build_catalog.ps1 -Check`.
- Không sửa `CATALOG.md` hoặc `catalog.json` bằng tay.

## 5. Skill maintenance

- Giữ mục lớn và bullet ngắn khi sửa skill.
- Cập nhật mục lục nếu thêm mục mới.
- Xóa nội dung obsolete hoặc trùng lặp.

## 6. Build provenance / toolchain

- Ghi module commit, compiler commit, target và toolchain.
- Test/helper Tigr dùng `.tg` và `daomai run`.
- Không catalog artifact thiếu provenance.
