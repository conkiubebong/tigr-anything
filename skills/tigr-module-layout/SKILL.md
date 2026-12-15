---
name: tigr-module-layout
description: Layout bắt buộc cho repo module tigr_*, quy trình tạo/release module, và mức test theo độ phức tạp. Dùng khi tạo mới, cập nhật, hoặc release một repo module tigr_*.
---

# Layout và quy trình module tigr_*

Skill này chỉ áp dụng cho **module** (thư viện import được, không tự chạy). Project đứng độc lập (ứng dụng/CLI có `main`) không theo layout này và tên không chứa `tigr_` (có dấu gạch dưới) ở đâu cả — chữ `Tigr` viết liền không gạch dưới vẫn hợp lệ cho project (vd. `TigrResourceInspector`). Xem mục "Module vs project đứng độc lập" ở skill `tigr-ecosystem-porting`.

## Layout bắt buộc

`daomai install` giải nén mỗi module vào thư mục riêng `modules/<tên-module>/`, nên file của các module không đè nhau. Layout chung:

```
tigr_example/
├── update.json          ← bắt buộc ở root; bị bỏ khi đóng ZIP
├── README.md            ← bắt buộc; CÓ trong ZIP
├── .gitignore           ← phải có dòng `work/`
├── work/                ← việc tạm và file rác (không commit, không vào ZIP)
└── tigr_example/        ← subfolder chứa source và tài liệu của module
    ├── __init__.tg      ← re-export public API
    ├── _internal.tg     ← file nội bộ (prefix _)
    ├── LICENSE          ← trong subfolder, không phải root
    ├── LICENSE-UPSTREAM ← (nếu có)
    ├── MODULE_MAP.md    ← trong subfolder, không phải root
    └── docs/            ← bắt buộc; tài liệu người dùng (xem mục "Tài liệu module")
        ├── README.md    ← mục lục
        └── <chức-năng>.md
```

**Quy tắc (chuẩn từ 2026-12-15):**
- **Thư mục chính** = tên module bỏ `tigr_` (nếu có): `tigr_sha256` → `sha256/`, `tigr_single_instance` → `single_instance/`. Tên trùng thư viện chuẩn (`json`, `fs`...) thì dùng `tigr_<tên>/`. Trong đó có `__init__.tg`, `LICENSE*`, `MODULE_MAP.md`, `docs/`. Quy tắc giống nhau dù tên repo có `tigr_` hay không.
- **Trường danh mục trong `update.json`** (bắt buộc, để agent tìm được module; xem skill `tigr-module-catalog`): `summary` (1 câu tiếng Anh, ≤160 ký tự), `domain` (một trong: compression, crypto, encoding, text, data-formats, database, networking, http-web, security-auth, system-os, filesystem, ui-desktop, android-device, image, video-audio, math-data, concurrency-utils, observability, testing-dev, vision), `use_when` (1 câu bắt đầu bằng động từ, ≤140 ký tự), `keywords` (4-8 từ khóa thường). Sau khi release, chạy `catalog\build_catalog.ps1` trong `tigr-anything`.
- Import chính phải khai trong `imports` của `update.json`. Cài `<tên>` thì `from <tên> import ...`.
- Import phụ (chỉ khi cần) nằm ở root: `<import>/__init__.tg` hoặc `<import>.tg`. Mỗi import đúng một cửa vào; kiểu `<chính>/<import>.tg` không cài được. Module mới dùng `from <tên>.<phần> import ...`, không thêm import phụ.
- `__init__.tg`: module nhỏ viết code thẳng; vừa thì re-export API công khai; lớn hoặc đa nền tảng chỉ re-export phần lõi, không kéo phụ thuộc hay file riêng nền tảng.
- **Thư mục `work/`** ở root, bắt buộc có trong `.gitignore`: mọi việc tạm và file rác (log, kết quả chạy thử, bản sao tạm, script dùng một lần, file build, nháp, `modules-replaced/`) để hết trong đó, không để ở root hay trong thư mục chính. Không commit gì từ `work/`.
- `README.md`, `update.json`, `.gitignore` ở root. Test, benchmark, generator ở `tests/` (không vào ZIP).
- `daomai v0.2.4` đòi license và `README.md` ở root ZIP; `pack-module.ps1` tự chép một license từ thư mục con khi root không có.
- **Tên repo** viết thường, dùng `_`, không dùng `-`: `tigr_<tên>` (`tigr_single_instance`); repo không tự phát triển có thể bỏ tiền tố. Từ `daomai` v0.2.11 trở đi chỉ dùng `tigr_<tên>`: mọi module, tài liệu, script, lệnh `daomai install` đều viết `tigr_`. Chỉ `tigr-anything` và `tigr-daomai` giữ dấu `-` vì là **project**, không phải module. Không tạo repo hay thư mục mới dùng `tigr-`. Chỉ URL link ZIP được phép viết hoa. Xem [[module-release-mixedcase-trap]].
- `pack-module.ps1` chỉ **cảnh báo** khi sai thư mục chính; module mới hoặc module vừa sửa phải hết cảnh báo.
**Kiểm tra layout trước khi release:**
```powershell
powershell -File e:\github\Tigr\module\ci\pack-module.ps1 -Repo e:\github\tigr_example -CheckOnly
```

`pack-module.ps1` bỏ qua `tests/`, `planning/`, `work/`, `update.json`, `.gitignore`, `.gitattributes`, `.github/` và `MODULE_MAP.md` ở root. Mọi file đã commit còn lại (kể cả `README.md`, `LICENSE*` ở root) đều vào ZIP.

## Tài liệu module (`<import>/docs/`)

Mỗi module có `docs/` viết theo kiểu repo [scrcpy](https://github.com/Genymobile/scrcpy): học cách tổ chức, không chép nội dung hay nhận diện thương hiệu. Người dùng mới phải dùng được module mà không cần đọc source.

**Vị trí:** `tigr_example/docs/`, cùng chỗ với `LICENSE` và `MODULE_MAP.md`.

**README.md ở root** ngắn gọn: module làm gì, tính năng, cài đặt, quick start, một ví dụ, và link tương đối tới các trang trong `tigr_example/docs/`.

**Các trang trong `docs/`:**
- Chia theo chức năng và tình huống sử dụng, không theo file source. Không chỉ liệt kê class/hàm.
- Có ví dụ thật; thêm nền tảng hỗ trợ, FAQ, troubleshooting khi có nội dung thật để viết.
- GitHub Flavored Markdown, link tương đối. Sơ đồ (Mermaid) và ảnh chỉ thêm khi giúp hiểu; tái dùng asset sẵn có.
- Mặc định tiếng Anh; bản tiếng Việt (nếu có) đặt ở `docs/vi/`.

**Cây mẫu** (chỉ tạo trang và thư mục khi có nội dung thật):

```
tigr_example/
├── README.md                  ← giới thiệu, ảnh tổng quan, quick start, mục lục
└── tigr_example/
    └── docs/
        ├── README.md          ← mục lục đầy đủ
        ├── quick-start.md
        ├── <chức-năng>.md     ← mỗi chức năng một trang, link chéo nhau
        ├── configuration.md
        ├── faq.md
        ├── troubleshooting.md
        ├── platforms/
        │   └── windows.md     ← chỉ nền tảng đã kiểm chứng
        ├── developers/
        │   ├── architecture.md
        │   └── build.md
        ├── images/
        │   ├── overview.svg
        │   └── <chức-năng>-<mô-tả>.png
        └── vi/                ← bản tiếng Việt
```

**Ảnh mô tả** (nên có, nhất là module trung bình và phức tạp):
- Sơ đồ (kiến trúc, luồng dữ liệu): ưu tiên Mermaid viết thẳng trong Markdown, hoặc SVG.
- Screenshot, GIF: chỉ chụp từ lần chạy thật của module; không vẽ giả giao diện hay kết quả.
- Đặt trong `tigr_example/docs/images/`, có alt text, link tương đối.
- Ảnh nằm trong ZIP (không nén) nên giữ nhỏ: mỗi file ≤ 200 KB, cả thư mục ≤ 1 MB. Demo/video lớn thì đính kèm GitHub Release và link tới.

**Độ dày theo độ phức tạp** (cùng phân loại với bảng test bên dưới):

| Loại module | `docs/` tối thiểu |
|---|---|
| Đơn giản | `README.md` (mục lục) + 1 trang cách dùng |
| Trung bình | Thêm trang cho từng nhóm chức năng |
| Phức tạp | Thêm kiến trúc, nền tảng hỗ trợ, troubleshooting |

**Đúng sự thật:**
- Mọi tính năng, API, command, nền tảng phải đối chiếu được với source, config hoặc test.
- Không bịa screenshot, benchmark, tính năng. Không tạo file rỗng hay placeholder.
- Ví dụ phải chạy được với bản module hiện tại.
- Đổi public API thì sửa trang liên quan trong cùng commit; không ghi đè phần người khác viết tay.

**Trước khi release:** mọi link, anchor, asset trỏ đúng; mọi public export có trong docs. `pack-module.ps1` chưa kiểm tra các mục này nên phải tự kiểm.

## Quy trình tạo/cập nhật module

1. Chạy [tigr_module.ps1](../tigr-ecosystem-porting/scripts/tigr_module.ps1) với `create tigr_<tên>` để tạo thư mục `E:\github\tigr_<tên>` và repo GitHub theo chuẩn.
2. Áp dụng layout: subfolder `<import>/` chứa source + LICENSE + MODULE_MAP.md + docs/.
3. Test, commit, push.
4. Chạy cùng script với `release tigr_<tên>` để đóng ZIP, cập nhật `update.json`, gắn tag, tạo GitHub Release và chạy `daomai install` kiểm tra.
5. Trong dự án: `daomai install tigr_<tên>`, import thật, kiểm tra đủ API cần dùng.
6. Thiếu gì → quay lại module sửa, test, push, release, cài lại. Lặp đến khi dùng được bằng bản đã cài (không dùng `--path`).

### Chỉ release trên nhánh `main`

Mọi commit dẫn tới release (chuẩn hóa layout, tối ưu hiệu năng, sửa lỗi...) phải **commit và push thẳng lên `main`** trước khi release, không release từ một nhánh khác (`layout-release`, `perf-opt`, `wip/...`) rồi mới gộp sau. Lý do: nhiều agent/phiên có thể cùng sửa một repo; nếu mỗi bên làm trên nhánh riêng, `main` trên GitHub đổi trong lúc đó, lần push sẽ bị từ chối (non-fast-forward) và phải rebase/giải quyết xung đột thủ công.

- Trước khi sửa: `git fetch`, `git checkout main`, `git merge --ff-only origin/main` (hoặc `pull --ff-only`) để chắc đang đứng trên `main` mới nhất.
- Sửa và commit thẳng trên `main`. Nếu công việc lớn, chia nhiều commit nhỏ, nhưng vẫn trên `main`, không tạo nhánh phụ.
- Trước khi push/release: `git fetch` lại; nếu `origin/main` đã có commit mới (người/agent khác vừa push) thì `git rebase origin/main` trước, giải quyết xung đột nếu có, rồi mới push.
- Chỉ dùng nhánh khác `main` cho việc đang thử nghiệm dở, chưa định release; nhánh đó không bao giờ là nguồn để release — phải gộp (rebase hoặc fast-forward) vào `main` trước.

## Mức test theo độ phức tạp

| Loại module | Test cần thiết |
|---|---|
| Đơn giản (1-2 file, wrap OS API rõ ràng) | 1 smoke test: gọi hàm chính, không crash |
| Trung bình (nhiều file, có logic) | Happy path + 1-2 edge case |
| Phức tạp (crypto, protocol, parser) | Đầy đủ, bao gồm error path và boundary |

Smoke test tối thiểu: build được + chạy không crash + output hợp lệ ở 1 case thực tế.

