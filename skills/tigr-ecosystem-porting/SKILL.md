---
name: tigr-ecosystem-porting
description: Quy trình bắt buộc khi port dự án sang Tigr và gặp dependency chưa có: tìm module trong hệ sinh thái/GitHub, chọn hoặc tổng hợp nguồn Rust/Go hiệu năng cao, cập nhật hoặc tạo module tigr_* rồi quay lại hoàn tất dự án.
---

# Port dự án và xây hệ sinh thái module Tigr

Chủ repo `conkiubebong` muốn mỗi lần port thì hệ sinh thái module Tigr lớn thêm.

## Module vs project đứng độc lập (chuẩn từ 2026-12-15)

- **Module** (`tigr_<tên>`): thư viện dùng lại được, không tự chạy, import vào project khác (`daomai install tigr_<tên>`). Theo layout ở skill `tigr-module-layout`.
- **Project đứng độc lập** (ứng dụng/CLI có `main`, tự chạy một mình): tên **không chứa `tigr_` ở đâu cả** — để nhìn tên là phân biệt được module (`tigr_<tên>`) với project (không có `tigr_`), không bắt buộc hậu tố hay kiểu viết hoa cụ thể. Ví dụ đã dùng trong hệ sinh thái: `DaoMaiVM`, `TigrResourceInspector` — chữ `Tigr` viết liền không dấu `_` vẫn hợp lệ, chỉ riêng `tigr_` (có dấu gạch dưới) mới là dấu hiệu của module. Tên project cũng phải khác tên module nó phụ thuộc, tránh trùng/giống tên module (ví dụ project import `tigr_memprofile` thì không đặt project tên quá giống `memprofile`) để không gây nhầm lẫn project với module. Nếu project cần một chức năng dùng lại được, tách thành module riêng (`tigr_<tên>`) rồi `daomai install` vào project — không nhét logic thư viện thẳng vào project.
- Trước khi tạo repo mới, luôn xác định đây là module hay project rồi mới đặt tên; đổi tên sau khi đã push lên GitHub tốn công hơn nhiều.

## Khi dự án đang port import một thứ mà hệ sinh thái chưa có

Đây là một vòng lặp tiếp tục, không phải lý do để dừng dự án chính. Mỗi
dependency thiếu phải được biến thành một module dùng lại được (hoặc một phần
được cập nhật trong module hiện có), kiểm thử và cài thử trước khi quay lại
đúng wave của dự án đang port. Chỉ kết thúc khi cả dependency và dự án tiêu
dùng đều qua acceptance của chúng.

Áp dụng mỗi khi port một dự án và gặp một import (crate Rust, package Go, thư viện Python...) chưa có module tương ứng. Làm đúng thứ tự, không bỏ bước, rồi **quay lại port tiếp dự án cho đến khi xong**; module thiếu chỉ là một việc chặn đường, không phải điểm dừng.

### 1. Xác định cái đang thiếu là gì
- Đọc import đó thật sự dùng những hàm nào trong dự án (liệt kê API cần, không phải cả thư viện). Một module là một lĩnh vực trọn vẹn (JSON = đọc + ghi + kiểm tra + lỗi), nên xác định lĩnh vực rồi mới tìm.
- Ghi lại: tên thư viện gốc, lĩnh vực, API cần, nền tảng cần (Windows/Linux/Android), yêu cầu hiệu năng và độ chính xác (bit-exact? an toàn mật mã?).

Không port cả thư viện theo tên import nếu dự án chỉ dùng một lát cắt nhỏ. Ghi
ranh giới public tối thiểu, callers, error/edge cases, và workload đại diện để
benchmark sau này.

### 2. Tìm trong hệ sinh thái Tigr (đủ ba nơi)
1. Danh mục: skill `tigr-module-catalog` (`E:\github\tigr-anything\catalog\CATALOG.md` và `catalog.json`), tìm theo lĩnh vực, từ khóa, tên hàm.
2. `scripts/tigr_module.ps1 search TỪ` và các repo `tigr_*` trong `E:\github`, `vendor/` của repo Tigr.
3. **GitHub của người khác dùng hệ sinh thái Tigr**: tìm repo có `update.json` kiểu daomai, `.tg`, topic hay từ khóa `tigr`/`daomai` (`gh search repos`, `gh search code --extension tg` hoặc `filename:update.json tigr`). Đọc license trước khi dùng. Module của người khác dùng được thì `daomai install` qua tên/URL của họ, ghi rõ nguồn; không chép vào repo mình nếu không cần.
- Đủ thì import và dừng ở đây. Chỉ có **một phần** (thiếu hàm, thiếu nền tảng, thiếu thuật toán) thì sang bước 4 theo hướng "cập nhật module cũ".

Phải ghi lại các ứng viên đã kiểm tra và lý do loại/chọn. Không tự viết lại
trước khi catalog, các repo Tigr khác và GitHub đã được rà soát.

### 3. Tìm thư viện nguồn để port (Rust hoặc Go, ưu tiên hiệu năng cao)
- Tìm mọi ứng viên Rust và Go trên GitHub/crates.io/pkg.go.dev cho lĩnh vực đó: `gh search repos`, README, benchmark, số sao, lần commit cuối, mức sẵn sàng production.
- Chọn theo thứ tự: (a) hiệu năng và độ đúng đã được chứng minh (benchmark công khai, fuzz, test vector), (b) giấy phép cho phép (MIT, Apache-2.0, BSD, ISC, Zlib; không GPL/AGPL), (c) ít phụ thuộc, không `unsafe`/SIMD/FFI bắt buộc (backend Tigr chưa có SIMD), (d) code nhỏ đọc hiểu được.
- **Được phép tổng hợp từ nhiều repo**: lấy thuật toán nhanh nhất ở mỗi phần (ví dụ bảng tra từ repo A, vòng lặp nóng từ repo B, test vector từ repo C). Mỗi phần ghi nguồn, giấy phép, commit đã đọc trong `LICENSE-UPSTREAM` và `MODULE_MAP.md`; giữ thông báo bản quyền. Không chép logic từ dự án private.
- Với workload nặng, phải so sánh ít nhất một ứng viên Rust và một ứng viên Go
  nếu cả hai tồn tại. Đo cùng workload, cùng build mode và cùng host; không gọi
  là "siêu cao" dựa trên README hoặc số sao. Ghi throughput, latency/p95,
  allocations/RSS nếu đo được, và phạm vi đo.
- Có thể tổng hợp nhiều repo, nhưng chỉ sau khi tách rõ API/thuật toán/test
  vector và license của từng phần. Không trộn license không tương thích; giữ
  NOTICE/copyright theo từng nguồn.
- Không có ứng viên đủ tốt mới tự viết, và ghi lý do vào `MODULE_MAP.md`.

### 4. Quyết định: cập nhật module cũ hay tạo module mới
- **Đã có module cùng lĩnh vực mà thiếu một phần**: cập nhật module đó (thêm hàm, nền tảng, thuật toán nhanh hơn từ bước 3), thêm test, tăng version, release. Nếu module đã quá lớn hoặc phần mới là chức năng độc lập, tách thành module riêng và để module cũ import nó.
- **Chưa có gì (hoặc nên tách riêng)**: tạo module mới. Tên `tigr_<tên>`, đúng layout ở skill `tigr-module-layout`.
- Mỗi module chỉ một agent sửa: chạy `claim` trước; nếu tên đang bị agent khác giữ thì hỏi người dùng, không ghi đè.

Ưu tiên cập nhật module đã có khi API mới cùng một lĩnh vực và không làm module
thành một gói không thể quản lý. Ưu tiên module mới khi phần đó có vòng đời,
license, nền tảng, hoặc hiệu năng độc lập. Quyết định và các module bị ảnh
hưởng phải được ghi trong báo cáo port.

### 5. Port module
1. `tigr_module.ps1 create tigr_<tên> --local ...` (làm local trước, xem mục dưới), điền `summary`, `domain`, `use_when`, `keywords` trong `update.json`.
2. Port theo từng phần nhỏ, mỗi phần có test: test vector chính thức của thư viện gốc, so sánh kết quả với bản Rust/Go (differential), trường hợp biên và dữ liệu hỏng (phải báo lỗi, không crash). Mức test theo bảng ở `tigr-module-layout`.
3. Đo hiệu năng bằng bản `--release` so với bản gốc Rust/Go (có Rust tại `F:\Android_Build\cargo-home\bin`, ffmpeg tại `F:\Android_Build\ffmpeg\bin`); tối ưu các điểm chậm nhất trước khi release (tránh `list.resize` trong vòng lặp, ghi vào list/buffer dùng lại, bỏ cấp phát trong vòng nóng). Backend ARM64 không hỗ trợ `str * n` và hàm lồng nhau; backend Linux có thể từ chối hàm có `try` ở nơi gọi, nên build thử đủ nền tảng cần.
4. Viết `docs/` thật (ví dụ chạy được), `MODULE_MAP.md` ghi nguồn gốc và giấy phép, bỏ file rác vào `work/`.
5. `release` (hoặc `publish-pending` nếu GitHub giới hạn tạo repo), rồi chạy `catalog\build_catalog.ps1` để danh mục có module mới.

### 6. Quay lại dự án
- Trong dự án: `daomai install -y tigr_<tên>` và import **bản đã cài** (không dùng `--path`), kiểm tra đủ API dự án cần. Thiếu gì thì quay lại module sửa, test, release, cài lại, lặp đến khi dùng được.
- Tiếp tục port dự án. Gặp import thiếu khác thì lặp lại từ bước 1. Chỉ báo hoàn thành khi dự án chạy và test đạt với các module đã cài; báo cáo kèm danh sách module mới hoặc đã cập nhật, nguồn Rust/Go đã dùng và số đo hiệu năng.

Không để dependency worktree, `--path` tạm, bản sao source hay module chưa
release làm điều kiện chạy cuối. Acceptance phải dùng module đã cài bằng tên
public. Nếu một module mới chặn nhiều wave, hoàn thiện/release nó trước rồi
chạy lại các wave bị ảnh hưởng; không bỏ qua phần còn thiếu để đánh dấu dự án
đã xong.

### Quy tắc chung
- Không đưa khóa, mật khẩu, logic hay địa chỉ máy chủ từ dự án private vào module công khai.
- Module mật mã: port đúng thuật toán, dùng test vector chuẩn, ghi rõ giới hạn (constant-time hay không).
- Không dừng giữa chừng để hỏi những việc đã có quy tắc ở đây; chỉ hỏi khi quyết định thuộc về người dùng (tên đang bị agent khác giữ, giấy phép không rõ, nhiều hướng thiết kế khác nhau về API công khai).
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

