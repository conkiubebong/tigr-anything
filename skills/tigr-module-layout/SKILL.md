---
name: tigr-module-layout
description: Layout bắt buộc cho repo tigr-*, quy trình tạo/release module, và mức test theo độ phức tạp. Dùng khi tạo mới, cập nhật, hoặc release một repo tigr-*.
---

# Layout và quy trình module tigr-*

## Layout bắt buộc

`daomai install` giải nén ZIP vào `modules/`. Nếu file nằm ở root của ZIP thì nhiều module sẽ **đè nhau**. Vì vậy:

```
tigr-example/
├── update.json          ← bắt buộc ở root; bị bỏ khi đóng ZIP
├── README.md            ← chỉ cho GitHub; bị bỏ khi đóng ZIP
├── .gitignore
└── tigr_example/        ← subfolder duy nhất chứa MỌI thứ sẽ được cài
    ├── __init__.tg      ← re-export public API
    ├── _internal.tg     ← file nội bộ (prefix _)
    ├── LICENSE          ← trong subfolder, không phải root
    ├── LICENSE-UPSTREAM ← (nếu có)
    └── MODULE_MAP.md    ← trong subfolder, không phải root
```

**Quy tắc (bắt buộc từ 2026-12-12):**
- Source `.tg` phải nằm trong subfolder tên trùng import name, **không bao giờ** ở root.
- `LICENSE*` và `MODULE_MAP.md` trong subfolder — tránh đè khi cài nhiều module.
- `README.md`, `update.json`, `.gitignore` ở root.
- `tests/` ở root (bị skip khi pack).
- Nhiều import names → vẫn 1 subfolder chính, dùng `__init__.tg` re-export.
- Tên subfolder dùng `_` không phải `-`: `tigr-process` → `tigr_process/`, `tigr-win32` → `win32/`.
- **Tên repo/module luôn viết thường** (`tigr-<chữ-thường>`), không hoa. Tên hoa (ví dụ cũ `tigr-DaoMaiUI`) gây lệch khi `daomai install`/release vì compiler dựng URL kỳ vọng từ tên và phải trùng từng ký tự. Chỉ **URL link** của ZIP release được phép viết hoa (GitHub redirect không phân biệt hoa-thường). Repo mixed-case cũ đã đổi về thường (`tigr-daomaiui`). Xem [[module-release-mixedcase-trap]].

**Kiểm tra layout trước khi release:**
```powershell
powershell -File e:\github\Tigr\module\ci\pack-module.ps1 -Repo e:\github\tigr-example -CheckOnly
```

`pack-module.ps1` bỏ qua `tests/`, `planning/`, `work/`, `update.json`, `.gitignore`, `.gitattributes`, `.github/`. Mọi file còn lại (kể cả `README.md`, `LICENSE*` root) đều vào ZIP — phải chuyển chúng vào subfolder.

## Quy trình tạo/cập nhật module

1. Tạo local: `scripts/tigr_module.ps1 create tigr-<tên>` → tạo thư mục `E:\github\tigr-<tên>` và repo GitHub theo chuẩn.
2. Áp dụng layout: subfolder `<import>/` chứa source + LICENSE + MODULE_MAP.md.
3. Test, commit, push.
4. Release: `scripts/tigr_module.ps1 release tigr-<tên>` → đóng ZIP, cập nhật `update.json`, gắn tag, tạo GitHub Release, chạy `daomai install` kiểm tra.
5. Trong dự án: `daomai install tigr-<tên>`, import thật, kiểm tra đủ API cần dùng.
6. Thiếu gì → quay lại module sửa, test, push, release, cài lại. Lặp đến khi dùng được bằng bản đã cài (không dùng `--path`).

## Mức test theo độ phức tạp

| Loại module | Test cần thiết |
|---|---|
| Đơn giản (1-2 file, wrap OS API rõ ràng) | 1 smoke test: gọi hàm chính, không crash |
| Trung bình (nhiều file, có logic) | Happy path + 1-2 edge case |
| Phức tạp (crypto, protocol, parser) | Đầy đủ, bao gồm error path và boundary |

Smoke test tối thiểu: build được + chạy không crash + output hợp lệ ở 1 case thực tế.
