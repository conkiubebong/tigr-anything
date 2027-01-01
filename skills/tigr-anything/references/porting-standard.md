# Tiêu chuẩn port chính xác sang Tigr thuần

Áp dụng cho mọi đơn vị port: hàm, module, màn hình, luồng. Đọc cùng [platform-limits.md](platform-limits.md) (danh sách không port được hoặc khác bản chất).

## 1. "Đúng" nghĩa là gì

- Không hứa giống 100% tuyệt đối. Chỉ khẳng định về **những gì đã so**.
- **Đơn vị**: một thứ so được độc lập (hàm công khai, lệnh CLI, route, màn hình cùng trạng thái của nó).
- **Danh mục quan sát**: các dòng checklist mục 3–5 áp dụng cho đơn vị, lập **trước khi viết code**, kèm đầu vào cụ thể.
- **Đạt** = mọi dòng trong danh mục đã so với bản gốc đang chạy và khớp, hoặc lệch đã ghi sổ và người dùng chấp nhận.
- Chưa kiểm = chưa đạt. "Build được", "test tự viết qua", "nhìn giống" không phải bằng chứng.
- Chuẩn là bản gốc **đang chạy**. Không có bản chạy được thì ghi rõ "so theo mã nguồn, chưa kiểm chứng".
- Lỗi của bản gốc cũng port nguyên. Muốn sửa: ghi sổ và hỏi người dùng.

## 2. Thứ tự làm

1. Đối chiếu [platform-limits.md](platform-limits.md). Mục dính phải được ghi sổ và hỏi người dùng trước khi port.
2. Kiểm kê: `tigr-anything symbols list <root>`, `tigr-anything graph build <root> --state <dir> --tigrgraph <exe>`, `tigr-anything card plan <root> --state <dir>`.
3. Lập danh mục quan sát, ghi lại bản gốc (record, ảnh, số đo).
4. Port một đơn vị, so, sửa theo mục 6, mới sang đơn vị tiếp.

`port plan|dry-run|apply` chỉ dịch một tập con Python thuần. Luật "verified" chỉ đúng với fixture đã so (`tigr-anything registry rules`); code sinh ra vẫn phải qua checklist.

## 3. Logic code

| Id | Phải khớp | Đầu vào tối thiểu | Cách kiểm |
|---|---|---|---|
| L1 | Giá trị trả về, exit status | bình thường, rỗng, 0, âm, biên, rất lớn | CLI: `record` → `replay`. Hàm: `record-library` → `verify-library` (chỉ tham số int có dấu) hoặc `tigr-unit` `record` → `diff` → `gate` (Python/Go/Rust) |
| L2 | Lỗi: loại, thông điệp, thời điểm, trạng thái còn lại sau lỗi | mỗi nhánh `raise`/`return err` | như L1; so stderr và exit. Xem PL-001, PL-002 |
| L3 | Thứ tự: đánh giá, output, phần tử, khóa dict, sort ổn định, set | ≥3 phần tử, có trùng khóa sort | so byte output; set: PL-013 |
| L4 | int: tràn, `//`, `%`, dịch bit, ép kiểu | INT64 min/max, số chia âm, 0 | `replay`; xem PL-001, PL-010 |
| L5 | float: định dạng, làm tròn, NaN, inf, -0.0 | 0.1+0.2, 2.5, -2.5, 1e16 | so chuỗi in ra; xem PL-011 |
| L6 | Chuỗi UTF: len, cắt, index, upper/lower, sort | tiếng Việt dựng sẵn và tổ hợp, emoji, `İ`, `ß` | `replay` |
| L7 | Mutation/alias: tham số bị sửa, dùng chung object, copy nông/sâu | list/dict/object truyền vào rồi đọc lại | so đối số sau lời gọi (`verify-library`, `tigr-unit`) |
| L8 | Đồng thời: thứ tự quan sát được, hủy, timeout, backpressure | 1 và N worker, hủy giữa chừng | test riêng, chạy lặp ≥100 lượt; xem PL-030 |
| L9 | I/O: file, mạng, tiến trình, env, tín hiệu; khi lỗi/thiếu quyền | file thiếu, rỗng, khóa; mạng đứt | `record-http` → `replay-http` (`-app` nếu toolkit tự chạy service); `diff-http`; so cây file sau chạy |
| L10 | Byte format: file, gói tin, JSON, encoding, CRLF, BOM | file do bản gốc tạo đọc được ở port và ngược lại | so SHA-256; roundtrip hai chiều |
| L11 | Leak | lặp ≥1000 lần mỗi đường, cả đường lỗi | `daomai build main.tg --mem-stats -o app.exe`, chạy: `live=0`; chạy lâu: RSS phẳng |
| L12 | Hiệu năng, RAM đỉnh | workload thật | `gate <ref> <case> <gốc> <port> <lượt> <timeout-ms> <permille>` (mặc định đặt 1100 nếu dự án không nói khác) |

`record`, `replay`, `gate`, `*-library`, `*-http` cần CLI native. Tham số: xem README của tigr-anything.

## 4. Logic giao diện

| Id | Phải khớp | Cách kiểm |
|---|---|---|
| U1 | Mọi trạng thái: mặc định, rỗng, đang tải, có dữ liệu, lỗi, mất kết nối, thiếu quyền | fixture dữ liệu cố định; chụp cây UI từng trạng thái (MCP DaoMaiUI `ui.inspect_tree`) |
| U2 | Chuỗi sự kiện: input → handler → model → vẽ lại; API gọi đúng route và payload | replay cùng kịch bản ở hai bên; so log request và cây UI sau mỗi bước |
| U3 | Hover, pressed, selected, checked, disabled, read-only | `ui.click`/`ui.touch`, đọc `state`, `enabled` trong snapshot |
| U4 | Phím tắt, Enter/Escape, Tab/Shift+Tab, focus ban đầu, trả focus khi đóng popup | `ui.key`, đọc `focused` |
| U5 | Cuộn, kéo, chuột phải, double-click, long-press | `ui.scroll`, `ui.drag`, input thật |
| U6 | Resize, breakpoint, kích thước tối thiểu, DPI 100/125/150/200% | đổi cỡ cùng cửa sổ, hai chiều; chụp ở mỗi breakpoint |
| U7 | IME tiếng Việt (Telex, VNI; Unikey và bộ gõ Windows): preedit, xóa lùi, con trỏ, ô mật khẩu | **gõ tay hoặc input thật**; `ui.type` không đi qua IME |
| U8 | Clipboard, chọn chữ, undo/redo | input thật |
| U9 | Trạng thái lưu bền: cài đặt, vị trí cửa sổ, tab, bộ lọc | tắt mở lại |

Server MCP chỉ báo "đã xếp hàng": phải đọc lại frame sau để xác nhận hiệu lực.

## 5. Hình ảnh

Ngưỡng mặc định (CSS px, kênh màu 0–255), lấy từ `anything/ui/diff.tg`:

| Id | Thuộc tính | Ngưỡng |
|---|---|---|
| V1 | x, y, rộng, cao; vị trí chữ | ≤ 2 px |
| V2 | Rộng dòng chữ / cao dòng chữ | ≤ max(3 px, 4%) / ≤ 3 px |
| V3 | Màu nền / viền / chữ | ≤ 8 / ≤ 16 / ≤ 48 |
| V4 | Bo góc | ≤ 2 px |
| V5 | Text, disabled | khớp tuyệt đối |
| V6 | Pixel khác (kênh lệch > 24) theo từng node: chữ / khác | ≤ 40% / ≤ 20% |
| V7 | Font, weight, line-height, icon, ảnh | đúng file/asset gốc (kiểm license); không thay bằng icon "gần giống" |
| V8 | Bóng, gradient, opacity, clip, z-order, animation (thời lượng, easing) | chồng ảnh; mốc thời gian cố định |

- Chụp cùng viewport, DPI, theme, font, dữ liệu, trạng thái. So pixel của `ui diff` cần ảnh cùng cỡ và scale 100%.
- Luôn **nhìn** ảnh sau khi đo: công cụ không thấy hết.
- Nguồn web: `ui capture <url> <web.json> --shot web.png` → `ui show` / `ui gen` → `ui diff <web.json> --port N --web-shot web.png`. **Đang phát triển**: mã ở `cli/commands/ui_commands.tg`, chưa nối vào CLI `tigr-anything` (kiểm 2027-01-01). Chưa dùng được thì đo theo [Web → DaoMaiUI](../../framework-to-daomaiui/references/web-to-daomaiui.md).
- Nguồn không phải web: chụp ảnh hai bên, đo theo bảng trên, ghi phương pháp.
- `graph`, `card match`, test logic **không** chứng minh hình ảnh đúng.

## 6. Phát hiện lệch: sửa ngay

1. **Ghi ngay** vào `PORT_DEVIATIONS.md` ở gốc dự án đích, trước khi sửa.
2. **Sửa trước khi làm đơn vị tiếp.** Lỗi ở module/compiler: báo đúng repo, ghi phiên bản và mã tái hiện.
3. **Thêm test hồi quy** cho đúng đầu vào đã lệch (UI: sửa test sẵn có của màn hình đó).
4. Chạy lại danh mục quan sát của đơn vị, cập nhật trạng thái và bằng chứng.
5. Không sửa được: trạng thái `chờ duyệt`, dẫn mã PL nếu có, hỏi người dùng. **Người port không tự chấp nhận.**
6. **Không đánh dấu đơn vị/dự án xong khi sổ còn `mở` hoặc `chờ duyệt`.**

Mẫu sổ:

```markdown
# Port deviations

| id | nơi | gốc | port | mức | trạng thái | bằng chứng |
|----|-----|-----|------|-----|------------|------------|
| D-001 | pricing.tg `total()` | 2.50 | 2.5 | cao | đã sửa | case `money-1`; test/unit/pricing.tg |
| D-002 | màn Cài đặt, nút Lưu | bo 8 px | bo 4 px | thấp | mở | work/ui/settings.png |
```

- **mức**: `chặn` (mất dữ liệu, sập, sai kết quả) · `cao` (hành vi người dùng thấy) · `thấp` (thẩm mỹ, thông điệp phụ).
- **trạng thái**: `mở` · `đã sửa` (đã so lại + có test) · `chờ duyệt` · `đã chấp nhận` (ghi ai, ngày) · `đóng, không phải lệch` (ghi lý do).
- Không xóa dòng.

Card (`card mark <root> <id> todo|ported|verified --state <dir>`): chỉ `verified` khi đơn vị đạt mục 1; dùng `--reference`/`--candidate` làm bằng chứng. `card status`, `card match <gốc> <port> --state <dir>` để tìm đơn vị bỏ sót.

## 7. Câu báo cáo hoàn tất

Ghi: số đơn vị đạt / tổng; dòng checklist đã kiểm; dòng **chưa kiểm**; số mục sổ theo trạng thái; phiên bản compiler và module; lệnh đã chạy.
