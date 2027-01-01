# Giới hạn khi port sang Tigr thuần

Đọc trước khi port; dùng cùng [porting-standard.md](porting-standard.md).

**Kiểm ngày 2027-01-01**: DaoMai 0.2.71 (`ad167a7`), DaoMaiUI 0.4.16, Windows x64 (PL-040 thêm Linux x64). Phiên bản mới hơn: thử lại rồi mới tin.

| Loại | Nghĩa | Làm gì |
|---|---|---|
| **B** bất khả | Không thể bằng Tigr thuần trên nền đó, viết thêm thư viện cũng không đổi | Hỏi người dùng: bỏ, đổi thiết kế, hay giữ thành phần ngoài |
| **M** thiếu thư viện/tính năng | **Làm được** nhưng chưa có hoặc phải thêm module | Tra catalog; thiếu thì nâng module/compiler |
| **S** khác ngữ nghĩa | Chạy được nhưng kết quả khác | Viết bù trong code port, có test |
| **C** lỗi compiler tạm | Lỗi, chờ sửa | Né tạm, thử lại mỗi bản mới |

"Bằng chứng": `mã thử Tn` = đã chạy (phụ lục); đường dẫn = tài liệu trong repo `Tigr`, `tigr_daomaiui` hoặc `tigr-anything` (đọc, chưa tự chạy). **Chưa kiểm chứng** = suy luận, phải thử trước khi dựa vào.

## Số, chuỗi, lỗi

| Mã | Thứ gì | Loại | Bằng chứng | Thay thế |
|---|---|---|---|---|
| PL-001 | `int` là 64-bit; tràn làm **trap exit 70, `try/except` không bắt được** | S | T1; `Tigr/docs/reference/arithmetic-and-ownership.md:22-31` | Kiểm biên trước phép tính; cần wrap thì dùng kiểu cố định + `.wrapping_*` |
| PL-002 | Index list ngoài biên, `KeyError`, `int("zz")` trong **exe là trap, không bắt được** (`ZeroDivisionError` bắt được) | S | T2; `Tigr/docs/ffi.md:1067-1087` (bản `--lib` trong `try` thì ném exception) | Kiểm `len`, `in`, kiểm chuỗi trước; không port `except` kiểu này nguyên xi |
| PL-003 | Đệ quy quá khoảng 100.000 frame là trap exit 70, không có `RecursionError`; chỉ đệ quy đuôi trực tiếp với `--release` đi xa hơn | S | Đo trên DaoMai 0.2.71, luồng chính và phụ (2027-01-02), chưa có mã trong phụ lục | Dữ liệu sâu dùng stack tường minh |
| PL-010 | Không có số nguyên tùy độ lớn (`2**100` trap); `i128` không `print()` được | M | T3 | Module bigint riêng (**chưa kiểm chứng** có sẵn) |
| PL-011 | Format spec trên float (`f"{x:.3f}"`) chưa hỗ trợ | M | T4 | `round()` rồi tự đệm số 0; so byte với bản gốc |
| PL-012 | Không có `str.removeprefix`, `removesuffix`, `casefold` | M | T5 | `startswith` + cắt; `lower()` (khác `casefold` với `ß`) |
| PL-013 | Thứ tự duyệt `set` theo thứ tự chèn, CPython thì theo hash | S | T6 | Sort trước khi xuất ở **cả hai** bên |
| PL-014 | Cùng seed, `random` cho dãy khác CPython | S | T7 | Cổng lại thuật toán RNG gốc, hoặc bơm dãy số từ fixture |

## Ngôn ngữ và thư viện chuẩn

| Mã | Thứ gì | Loại | Bằng chứng | Thay thế |
|---|---|---|---|---|
| PL-020 | `sys.platform`, `sys.stderr`, `os.environ` không có | M | T8 | `eprint()`; chọn file theo nền bằng `--path`; env qua FFI (`Tigr/docs/ffi.md`, "C strings") |
| PL-021 | `eval`/`exec`, thêm thuộc tính lúc chạy, `list` trộn kiểu | B (AOT, kiểu tĩnh) | T9 | Bảng dispatch, class có field khai báo, union tường minh bằng class |
| PL-022 | `yield`, `async/await`, `*args`, `**kwargs` | M | T10 | List/iterator thủ công, vòng sự kiện, tham số cố định |
| PL-023 | `asyncio`, `ctypes`, `pickle`, `decimal`, `weakref`, `multiprocessing`, `socket`, `concurrent.futures` không có module | M | T11 | `tigr_net`, `@extern("C")`, `tigr_task`/`tigr_pool` (catalog) |
| PL-024 | `re`, `json`, `subprocess`, `datetime` import được nhưng **API Python không có** (`re.findall/search/match`, `json.loads/dumps`, `subprocess.run`, `datetime.datetime`) | M | T12 | `tigr_regex`, `tigr_json`, `tigr_datetime` (catalog); đọc API thật |
| PL-025 | Không có bộ thu chu trình tham chiếu: object trỏ vòng nhau bị leak | S | T13 | Phá vòng thủ công, hoặc dùng chỉ số trong một list chủ |
| PL-026 | Plugin/extension chạy mã Python/JS của bên thứ ba | B nếu không nhúng runtime đó | suy luận, **chưa kiểm chứng** | Định nghĩa lại giao diện plugin; hỏi người dùng |

## Đồng thời, FFI, nền tảng

| Mã | Thứ gì | Loại | Bằng chứng | Thay thế |
|---|---|---|---|---|
| PL-030 | Không có `threading.Thread`; object Tigr dùng đếm tham chiếu không nguyên tử, **không chia sẻ giữa thread** | M | T14; `Tigr/docs/ffi.md:654-660`; `tigr_daomaiui/daomaiui/docs/threading.md` | `tigr_thread`/`tigr_task` (**chưa kiểm chứng** ngữ nghĩa khớp bản gốc); truyền số nguyên/byte qua hàng đợi |
| PL-031 | `@extern`, `mem`, cửa sổ Win32 không chạy trong interpreter | S | `Tigr/docs/ffi.md:10-16` | Test bằng exe native |
| PL-032 | Struct truyền theo giá trị, callback từ thread lạ, float 32-bit trong `@extern` | M | `Tigr/docs/ffi.md`, "Not supported" | Shim C nhỏ (không còn "Tigr thuần": hỏi người dùng) |
| PL-033 | Target không có trong `daomai target list` (ví dụ iOS) | M (cần compiler) | `daomai target list`: windows-x64, linux-x64, android ×3, macos ×2, uefi-x64, wasm32 | Giữ bản gốc trên nền đó |
| PL-040 | `sys.argv` native Linux **thiếu argv[0]** (Windows và `daomai run` có) | S | T15; `Tigr/specs/application-arguments.md:11-15` | Bỏ phần tử đầu theo điều kiện, mẫu: `cli_arguments` trong `cli/commands/portable_commands.tg` |

## Giao diện (DaoMaiUI)

| Mã | Thứ gì | Loại | Bằng chứng | Thay thế |
|---|---|---|---|---|
| PL-100 | Raster chữ không trùng pixel với trình duyệt/hệ điều hành (bộ raster riêng) | B | `anything/ui/diff.tg` (cho chữ lệch tới 40% pixel); `tigr_daomaiui/.../fonts-icons-images.md` | So theo ngưỡng V1–V6, không đòi pixel-perfect |
| PL-101 | Không shaping GPOS/GSUB, không bidi: Ả Rập, Devanagari… vẽ sai; Thái chỉ đúng với font có biến thể | M | `docs/fonts-icons-images.md:105-111`; `text/glyph_cache.tg:37` | Nâng module; tiếng Việt nên dùng chữ dựng sẵn (NFC), dạng tổ hợp **chưa kiểm chứng** |
| PL-102 | Font CFF (`.otf` PostScript) bị từ chối | M | `docs/fonts-icons-images.md:61` | Dùng bản TrueType |
| PL-103 | Emoji màu, blur nền (`backdrop-filter`) | M | không thấy trong mã (grep), **chưa kiểm chứng** chạy | Emoji đơn sắc/ảnh; nền đặc |
| PL-104 | Đọc màn hình (UI Automation/IAccessible) trên native | M | không thấy `WM_GETOBJECT` trong mã, **chưa kiểm chứng** | Ghi sổ nếu bản gốc hỗ trợ trợ năng |
| PL-105 | Linux X11: chưa có IME, clipboard, Wayland, trợ năng | M | `docs/platforms/linux.md` | Nâng module; giữ Windows hoặc web |
| PL-106 | Một `UiWindow` mỗi tiến trình | M | `docs/platforms/windows.md:8` | Lớp/overlay trong một cửa sổ; nhiều tiến trình |
| PL-107 | Web mặc định không có JavaScript; `--wasm` cần lớp chủ tự viết; JS/DOM tùy ý không port được nguyên | S | `docs/web.md`, `docs/web-boundary.md` | `--web=enhanced`; đổi thiết kế |
| PL-108 | Giải mã video ở native và wasm chưa có (web dùng WebCodecs) | M | `skills/tigr-anything/SKILL.md` mục 11, **chưa kiểm chứng** ở 0.4.16 | Nâng module |
| PL-109 | Server MCP stdio của inspector chỉ Windows | M | `docs/debug-inspector.md:114`, `docs/platforms/linux.md` | HTTP `/snapshot` |

## Không tái lập được ở bất kỳ ngôn ngữ nào (B)

| Mã | Thứ gì | Cách so |
|---|---|---|
| PL-200 | Thời gian, PID, địa chỉ, UUID, lịch thread | Cố định bằng fixture hoặc chuẩn hóa trước khi so |

## C: lỗi compiler tạm thời (leak)

Kiểm bằng `daomai build x.tg --mem-stats`, chạy exe, xem `live` (phải là 0).

| Mã | Mẫu gây leak ở 0.2.71 | Bằng chứng | Né tạm |
|---|---|---|---|
| PL-300 | List tạm truyền vào hàm có so sánh chuỗi `a <= xs[0] <= b` | T16: `live=2000`/1000 lần | Viết bằng `and` hoặc gán list vào biến |
| PL-301 | Constructor lồng hai tầng truyền thẳng `f(B(A([1])))` | T17: `live=4000` | Gán object ngoài vào biến trước |
| PL-302 | List tạm mà tham số được đọc trong đối số của lời gọi có thể `raise` | T18: `live=3000` | Dựng chuỗi vào biến local trước |
| PL-303 | Kết quả lời gọi truyền thẳng `fs.write_bytes`; list đọc `args[i]` trong đối số `mem.write_i64` | `MODULE_MAP.md` "Compiler notes", chưa tự thử lại | Gán vào biến; duyệt giá trị |

Đã hết ở 0.2.71: `for x in f()` với `f` trả list object mới (`live=0`, T19).

## Phụ lục: mã đã chạy

| Mã | Mã thử | Kết quả |
|---|---|---|
| T1 | `x: int = 9223372036854775806 + len(sys.argv)` rồi `x += 1` trong `try` / `except OverflowError` / `except Exception` | `trap: integer overflow in '+'`, exit 70 |
| T2 | `try:` `xs[5]` / `d["k"]` / `int("zz")` `except IndexError/KeyError/ValueError` | trap, exit 70; `1//n` với `n=0`: bắt được |
| T3 | `x: int = 2 ** 100`; `print(i128(2))` | trap `**`; `print() of i128 is not supported` |
| T4 | `print(f"{x:.3f}")` | `format spec .3f on a float is not supported yet` |
| T5 | `s.removeprefix("a")`, `removesuffix`, `casefold` | `a str has no method` |
| T6 | `s: set[str] = {"z","a","m"}` rồi duyệt | `z a m` |
| T7 | `random.seed(1); random.random()` | Tigr `0.5665615751722809`; CPython 3.11 `0.13436424411240122` |
| T8 | `sys.platform`, `sys.stderr`, `os.environ` | `module … has no attribute` |
| T9 | `eval("1")`; `a.y = 2` (không khai báo); `xs: list = [1, "a"]` | lỗi biên dịch |
| T10 | `yield`; `async def`; `def f(*a: int)`; `def f(**kw: int)` | `runtime support for … is unavailable` |
| T11 | `import asyncio` (và các module còn lại); `ctypes`… | `module not found` |
| T12 | `re.match/findall/search`, `json.dumps/loads`, `subprocess.run`, `datetime.datetime` | `has no method` / `has no attribute` |
| T13 | hai object có `kids` trỏ nhau, 100 lần, `--mem-stats` | `alloc=600 free=0 live=600` |
| T14 | `import threading`; `threading.Thread(...)` | `importing names from the module threading is not supported yet` |
| T15 | `print(len(sys.argv), sys.argv)`, chạy `a b` | Windows exe: 3 phần tử; Linux x64 exe: `['a', 'b']` |
| T16–T18 | mẫu PL-300..302, lặp 1000 | `live` > 0 |
| T19 | `for x in mk():` với `mk() -> list[P]`, lặp 1000 | `live=0` |

Đã thử và **khớp** CPython trên đầu vào thử (vẫn phải so trong dự án): `round(±2.5)`, `round(0.125, 2)`, `0.1+0.2`, `1e16`, `//` `%` số âm, `upper/lower` tiếng Việt và `İ ß`, thứ tự khóa dict, alias list.

## Thêm mục

Mã mới tiếp theo trong nhóm, không tái dùng mã. Bắt buộc: loại, bằng chứng, thay thế, ngày và phiên bản. Hết giới hạn: ghi "đã hết ở <phiên bản>", không xóa mã.
