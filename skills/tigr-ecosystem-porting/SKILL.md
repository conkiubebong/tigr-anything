---
name: tigr-ecosystem-porting
description: Quy tắc của chủ hệ sinh thái Tigr khi port một dự án sang Tigr và gặp thư viện còn thiếu. Dùng mỗi khi port ứng dụng hoặc thư viện sang Tigr, khi một crate Rust hay package Go chưa có tương đương, hoặc khi tạo, cập nhật, tách một repo module tigr_*.
---

# Port dự án và xây hệ sinh thái module Tigr

Chủ repo `conkiubebong` muốn mỗi lần port thì hệ sinh thái module Tigr lớn thêm.

## Module vs project đứng độc lập (chuẩn từ 2026-12-15)

- **Module** (`tigr_<tên>`): thư viện dùng lại được, không tự chạy, import vào project khác (`daomai install tigr_<tên>`). Theo layout ở skill `tigr-module-layout`.
- **Project đứng độc lập** (ứng dụng/CLI có `main`, tự chạy một mình): tên **không chứa `tigr_` ở đâu cả** — để nhìn tên là phân biệt được module (`tigr_<tên>`) với project (không có `tigr_`), không bắt buộc hậu tố hay kiểu viết hoa cụ thể. Ví dụ đã dùng trong hệ sinh thái: `DaoMaiVM`, `TigrResourceInspector` — chữ `Tigr` viết liền không dấu `_` vẫn hợp lệ, chỉ riêng `tigr_` (có dấu gạch dưới) mới là dấu hiệu của module. Tên project cũng phải khác tên module nó phụ thuộc, tránh trùng/giống tên module (ví dụ project import `tigr_memprofile` thì không đặt project tên quá giống `memprofile`) để không gây nhầm lẫn project với module. Nếu project cần một chức năng dùng lại được, tách thành module riêng (`tigr_<tên>`) rồi `daomai install` vào project — không nhét logic thư viện thẳng vào project.
- Trước khi tạo repo mới, luôn xác định đây là module hay project rồi mới đặt tên; đổi tên sau khi đã push lên GitHub tốn công hơn nhiều.

## Khi dự án cần một chức năng mà Tigr chưa có

1. **Tìm trong module đã có trước, bắt đầu từ danh mục** (skill `tigr-module-catalog`: `E:\github\tigr-anything\catalog\CATALOG.md`). Rà các repo `tigr_*` (và repo cũ `tigr-*`) trong `E:\github` và trên GitHub và `vendor/` repo Tigr. Có chức năng đó thì import, không viết lại.
2. **Module cùng lĩnh vực nhưng thiếu hàm:** cập nhật module đó. Nếu module đã quá lớn, tách phần mới thành module riêng.
3. **Chưa có module nào:** tìm thư viện Rust hoặc Go sẵn có và port sang Tigr. Chỉ tự viết mới khi không tìm được.
4. **Một module là một lĩnh vực trọn vẹn**, không phải một hàm. Module JSON gồm đọc + ghi + kiểm tra + xử lý lỗi.

## Làm local trước

GitHub giới hạn tốc độ tạo repo. Dùng `create --local` trước, test xong rồi chạy `publish-pending` (tạo repo từng cái, cách nhau vài phút).

## Công cụ

Dùng `scripts/tigr_module.ps1` (cạnh file này, `powershell -NoProfile -ExecutionPolicy Bypass -File`) thay vì gọi API GitHub tay:

- `search TỪ` — tìm module đã có hoặc đã đăng ký.
- `claim` — giữ tên để hai agent không tạo trùng.
- `create` — tạo repo GitHub và thư mục `E:\github\tigr_<tên>` theo chuẩn (tên mới dùng `_`).
- `release` — đóng ZIP, cập nhật `update.json`, gắn tag, push, tạo Release, chạy `daomai install` kiểm tra.
- Token không xóa được repo nhưng đổi tên được.

## Giới hạn

- Chỉ port thư viện giấy phép cho phép (MIT, Apache-2.0, BSD, ISC, Zlib). Giữ thông báo bản quyền, ghi rõ nguồn gốc. Không chép GPL/AGPL vào module MIT/Apache.
- **Logic, khóa, địa chỉ máy chủ hay giao thức riêng từ dự án private không được đưa vào module công khai.**
- Không đưa khóa ký, mật khẩu, token, `.jks`, `.pass`, `.key` vào bất kỳ repo nào.
- Plan, ghi chú làm việc, cache, file build không được commit. Mỗi module và mỗi project đều có thư mục `work/` ở root, nằm trong `.gitignore`, chứa mọi việc tạm và file rác.
- Mỗi module chỉ một agent được sửa.

## Sub-skills

- **Layout và quy trình**: dùng skill `tigr-module-layout` khi tạo/sửa/release repo module tigr_*.
- **Dispatch nhiều agent**: dùng skill `tigr-agent-dispatch` khi giao việc cho nhiều agent song song.

