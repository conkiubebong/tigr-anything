---
name: tigr-module-catalog
description: Tìm module Tigr có sẵn trước khi viết chức năng mới. Dùng mỗi khi cần một chức năng (nén, mã hóa, ảnh, mạng, định dạng dữ liệu, hệ điều hành...) và không chắc đã có module tigr_* làm việc đó chưa, hoặc khi chọn giữa nhiều module gần giống nhau.
---

# Tìm module Tigr bằng danh mục

Hệ sinh thái có hơn 100 module `tigr_*`. Đừng đoán và đừng viết lại: tra danh mục trước.

## Nguồn

- `E:\github\tigr-anything\catalog\CATALOG.md`: đọc được bằng mắt, gom theo lĩnh vực (`domain`), mỗi module có tóm tắt, "Use when", từ khóa, phụ thuộc, nền tảng đã kiểm chứng, API công khai và link docs.
- `E:\github\tigr-anything\catalog\catalog.json`: cùng dữ liệu cho máy đọc, có đủ danh sách API.
- Nếu hai file không có trên máy: https://github.com/conkiubebong/tigr-anything/tree/main/catalog

## Cách dùng

1. Xác định lĩnh vực của chức năng cần (compression, crypto, encoding, text, data-formats, database, networking, http-web, security-auth, system-os, filesystem, ui-desktop, android-device, image, video-audio, math-data, concurrency-utils, observability, testing-dev, vision).
2. Mở mục lĩnh vực đó trong `CATALOG.md`, hoặc tìm từ khóa trong `catalog.json` (`keywords`, `summary`, `use_when`, tên hàm trong `api`).
3. Có module khớp: `daomai install tigr_<tên>` (thêm `-y` trong script), đọc `<import>/docs/README.md` của module, rồi `from <import> import ...`. Đọc cột "Needs" để biết module kéo theo phụ thuộc nào.
4. Có nhiều module gần giống: so sánh phần "Use when" và "Platforms", chọn cái đã kiểm chứng trên nền tảng của project. Module có `tigr_<tên>` và chỉ hỗ trợ một nền tảng thì ghi lại giới hạn đó trong báo cáo.
5. Không có module khớp, hoặc module thiếu hàm: tìm tiếp trên GitHub của người khác dùng hệ sinh thái Tigr, rồi làm theo mục "Khi dự án đang port import một thứ mà hệ sinh thái chưa có" của `tigr-ecosystem-porting` (bổ sung module cũ, hoặc port thư viện Rust/Go thành module mới), rồi chạy lại bước tạo danh mục.

## Cập nhật danh mục

Danh mục tự sinh từ `update.json` và `__init__.tg` của từng repo module, không sửa tay:

```powershell
powershell -NoProfile -File E:\github\tigr-anything\catalog\build_catalog.ps1          # sinh CATALOG.md và catalog.json
powershell -NoProfile -File E:\github\tigr-anything\catalog\build_catalog.ps1 -Check   # liệt kê module thiếu summary/domain/use_when/keywords
```

Chạy lại sau khi release hay thêm module. Mỗi `update.json` phải có `summary`, `domain`, `use_when`, `keywords` (xem `tigr-module-layout`), nếu thiếu thì `-Check` báo lỗi.