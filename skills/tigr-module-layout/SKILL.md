---
name: tigr-module-layout
description: Layout và release checklist cho module tigr_*.
---

# Tigr module layout

Áp dụng cho thư viện `tigr_*` được import và cài qua hệ sinh thái Tigr. Với module cài trong DaoMai Router, dùng hợp đồng ZIP/`daomai.main` và vòng đời của repo Router; các thư viện Tigr phụ thuộc vẫn theo layout này.

## 1. Cấu trúc

```text
tigr_example/
├── update.json
├── README.md
├── .gitignore       # có work/
├── work/            # không commit
└── tigr_example/
    ├── __init__.tg
    ├── LICENSE
    ├── LICENSE-UPSTREAM
    ├── MODULE_MAP.md
    └── docs/README.md
```

- Source public nằm trong subfolder module.
- Test/benchmark nằm trong `tests/`.
- Log/build/cache nằm trong `work/`.
- Tên repo dùng `tigr_<name>`, không dùng `tigr-<name>`.

## 2. Metadata

- `update.json`: `summary`, `domain`, `use_when`, `keywords`.
- Khai báo import chính trong `imports`.
- Domain phải thuộc danh sách catalog.

## 3. Docs / license

- Root README có install, quick start và ví dụ.
- `docs/README.md` có mục lục và ví dụ chạy được.
- Ghi nguồn/license trong `MODULE_MAP.md` và `LICENSE-UPSTREAM`.
- Không commit secret hoặc file tạm.

## 4. Branch / PR

- Dùng `codex/<project-or-module-slug>` hoặc fork.
- Fetch và đọc commit mới nhất của main trước khi tạo nhánh; trước merge đối chiếu lại phần đã được sửa trên main, ghép phần còn thiếu và test mã kết hợp theo skill `tigr-anything`.
- Contributor có thể release repo riêng.
- Repo chính chỉ merge sau owner review.
- Giữ dirty worktree và useful commit của agent khác.

## 5. Test / release

- Đơn giản: build + smoke.
- Vừa: happy path + edge case.
- Phức tạp: lỗi + boundary + vector + differential.
- Chạy `pack-module.ps1 -CheckOnly`.
- Owner merge vào `main` trước release chính thức.
- Ưu tiên GitHub Action; rate-limit thì ZIP + checksum.
- ZIP thư viện phải dùng `ZIP_STORED`, tên file portable và nội dung khớp source; khi dùng `git archive --format=zip`, thêm `-0` và tắt `core.autocrlf`. Kiểm tra bằng đúng bộ giải nén của installer trước khi gắn tag.
- URL trong manifest tại tag phải trỏ asset GitHub Release đúng tên/version, có SHA-256 và digest API khớp. ZIP raw hoặc ZIP nén tải được chưa chứng minh cài được.
- Chạy `daomai install -y tigr_<name>` và smoke test.
- Sau release: chạy `catalog\build_catalog.ps1`.

## 6. Cleanup

- Sau merge/test trên `main`, xóa branch/worktree.
- Xóa branch vô ích sau khi kiểm tra unique work.
- Giữ branch có blocker/review ngoài và ghi lý do.

## 7. Skill maintenance

- Giữ cấu trúc mục → mục con → bullet ngắn.
- Xóa hướng dẫn cũ, trùng hoặc obsolete.
- Không thêm lịch sử dài hoặc version baseline.

## 8. Build provenance / toolchain

- Artifact ghi module/project commit, compiler commit, target và toolchain.
- Dùng `.tg` và `daomai run` thay cho Python trong workflow Tigr.
- Python chỉ dùng khi gate ngoài cần oracle/host tool.
- Source mới hơn compiler: rebuild trước khi test/release.
