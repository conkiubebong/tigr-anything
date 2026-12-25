---
name: tigr-ui-styles
description: Chọn style giao diện (palette, bo góc, sáng/tối, mật độ) cho DaoMaiUI trước khi dựng dự án Tigr mới có UI; mặc định daomai (trắng, nhấn đỏ, chế độ sáng, bố cục gọn) nếu không chọn. Có 9 preset đã render thử, mẫu style.tg để copy, quy tắc để UI gọn và đẹp như web.
---

# Tigr UI styles

Dùng khi bắt đầu dự án Tigr có giao diện. Chọn style **trước** khi viết màn hình đầu tiên, không để mỗi màn tự chọn màu.

## 1. Chọn style (bắt buộc trước khi code UI)

- Chạy `assets/style_preview.tg` (mục 3) rồi mở `montage.png`, hoặc xem `references/presets-montage.png`.
- Hỏi người dùng: preset, sáng/tối/theo hệ thống, mật độ (mặc định gọn, xem mục 4).
- Gợi ý theo loại app:
  - Công cụ kỹ thuật, dày thông tin: `github`, `zinc`, `geist`.
  - Dashboard, quản lý dự án: `linear`, `emerald`.
  - App Windows kiểu Office: `fluent`.
  - Thân thiện, nhiều thao tác bấm: `material`.
  - Đỏ nền tối, nổi bật: `ruby`.
- **Không chọn thì dùng mặc định `daomai` (nền trắng, nhấn đỏ), chế độ sáng.** `style_apply(ui)` không đối số cũng ra mặc định, và tên sai cũng quay về `daomai` (`STYLE_DEFAULT`, `STYLE_DEFAULT_DARK` trong `style.tg`). `daomai` là diện mạo của preset ViewPhone có sẵn trong DaoMaiUI (tên cũ `coral` vẫn được nhận).
- Ghi lựa chọn vào README dự án (`Style: daomai, sáng`) và `work/port-gaps.md`.
- Khi port từ app có sẵn, preset chỉ là điểm xuất phát: màu và kích thước thật lấy từ bản gốc theo `tigr-ui-porting`.

## 2. Dùng trong dự án

- Cài `daomai install tigr_daomaiui` rồi copy `assets/style.tg` vào `src/ui/style.tg`.
- Mỗi lần đổi theme:
  ```tigr
  from ui.style import style_apply
  ui.style = dui_viewphone_dark()          # hoặc _light(); chọn theo chế độ
  ui.style.set_fonts_px(font_id, bold_id, 14)
  errors = style_apply(ui, "linear", True)  # 0 = sheet sạch
  errors = style_apply(ui)                  # mặc định: daomai, sáng
  ```
- Mỗi preset gồm 12 màu cho `:root` (page, surface, surface-2, sunken, border, border-strong, ink, muted, accent, accent-strong, accent-soft, on-accent) và rule hình dạng (`style_shape`). Màu trạng thái (danger, ok, warn, hover, press, shadow) suy ra theo chế độ sáng/tối.
- Không hard-code màu trong widget. Dùng `dss_var("--accent")`, class của sheet (`primary`, `danger`, `plain`, `ghost`) và widget `dk_*`.
- Build native khi có cửa sổ Win32: `daomai build app.tg --target=windows`.

## 3. Xem trước tất cả preset

```powershell
daomai install tigr_fs; daomai install tigr_win32; daomai install tigr_posix; daomai install tigr_image
daomai build test\style_preview.tg --path src --path modules --path modules\tigr_win32 --target=windows -o work\style_preview.exe
.\work\style_preview.exe                  # ghi work\prev_<style>_{light,dark}.rgb
powershell -NoProfile -File <skill>\scripts\montage.ps1 -Dir work
```

Copy `assets/style_preview.tg` vào `test/`. Chữ dùng Segoe UI của Windows, có đủ dấu tiếng Việt.

## 4. Quy tắc để UI đẹp như web

- **Một accent**: màu nhấn chỉ cho hành động chính, trạng thái chọn và focus. Còn lại là trung tính.
- **Lớp nền**: `page` < `surface` (card, panel) < `surface-2` (header bảng, hover nền) với `sunken` cho ô nhập và track. Phân tách bằng viền 1px `--border`, không đổ bóng nặng.
- **Spacing theo bậc 4/8**: 4, 8, 12, 16, 24, 32. Khoảng cách trong nhóm nhỏ hơn giữa các nhóm.
- **Chữ**: 3 cỡ là đủ (12 chú thích, 14 thân, 16-20 tiêu đề). Đậm cho tiêu đề, `--muted` cho mô tả. Tương phản chữ thường tối thiểu 4.5:1.
- **Bo góc nhất quán**: lấy từ preset (4 đến 20 px), card lớn hơn nút 2 px.
- **Bóng**: nhẹ ở trạng thái nghỉ, mạnh hơn khi hover hoặc modal.
- **Trạng thái**: mọi control phải có hover, pressed, focus (vòng `--focus`), disabled. Chuyển 120 đến 180 ms.
- **Icon**: dùng Lucide (`dui_icon_name`), không dùng emoji hay ký tự thay thế.
- **Gọn là mặc định**: nút và ô nhập cao 28 đến 30 px, hàng danh sách 44 đến 46 px, thanh trên 48 px, thanh trạng thái 24 px, lề 12 đến 14 px. Nút chính một cái mỗi vùng, các nút phụ dạng viền nhạt. Dùng một hằng số mật độ duy nhất (xem 4b) thay vì sửa từng con số.
- **Một màn hình cho công cụ nhiều thiết bị**: danh sách bên trái (co giãn, cuộn), bảng thao tác bên phải (rộng cố định 330 đến 380, các bước đánh số từ trên xuống), nhật ký thu gọn được ở dưới. Nút chính nằm ở chân bảng phải, luôn thấy khi bảng cuộn. Ẩn mục không liên quan tới lựa chọn đang có. Không tách thành nhiều trang khi người dùng phải qua lại giữa chúng.
- **Bố cục tự xếp**: số cột của lưới card tính từ chiều rộng còn lại (`cols = max(1, (w + gap) // (min_card + gap))`), card giãn đều để không chừa lề trống; vùng rỗng dùng một ô "thêm mới" nét đứt thay vì khoảng trắng. Thông số trong card dùng hai cột nhãn/giá trị, nhãn `--muted`, giá trị `--ink`; giá trị chưa có hiện "—" màu muted. Nút bị khóa dùng nền `surface-2`, chữ muted, có viền, không chỉ làm mờ.
- **Cố định kích thước**: thanh trên và trạng thái cố định; vùng nội dung co giãn và cuộn. Không dùng tọa độ cố định theo một cỡ cửa sổ.
- **Dark mode** không phải đảo màu: nền gần đen, chữ không trắng thuần ngoài `geist`, accent sáng hơn bản sáng.
- Kiểm tra bằng ảnh chụp thật của cả hai chế độ ở hai cỡ cửa sổ.

## 4b. Lưu ý khi tự vẽ widget (rút từ dự án TigrCRB)

- Hàm vẽ hình (`paint_rrect`, `paint_stroke`, `paint_shadow1`, `paint_line`) nhận đơn vị 24.8, tức là nhân 256; `paint_text` và `dui_icon_name` nhận pixel. Vẽ hình bằng pixel thô sẽ không ra gì và không báo lỗi. Bọc thành helper `rect`, `frame`, `shadow`, `line` một lần (xem `src/ui/draw.tg` của TigrCRB).
- Control tự vẽ: `wid = ui.make_id(key)`, `ui.interact(wid, x, y, w, h, SENSE)` rồi đọc `ui.last` (`hovered`, `pressed`, `clicked`, `focused`), sau đó vẽ.
- Trong `ui.begin_scroll`, đặt chỗ bằng `ui.allocate(w, h)` rồi dùng `ui.ax, ui.ay, ui.aw`. Đặt `ui.style.spacing_pt = 0` để tự điều khiển khoảng cách.
- Nhãn của widget `dk_*` được vẽ ra; dùng `"##id"` để ẩn.
- Font Lucide đi kèm DaoMaiUI chỉ có 83 icon (xem `kit/icons_lucide.tg`). Chọn icon gần nghĩa trong danh sách đó hoặc nạp font icon khác.
- Màu lấy từ `dss_var("--accent")` sau `style_apply`, không viết cứng.
- Mật độ gọn: khai báo `DENSITY_PERMILLE` (ví dụ 880) trong `draw.tg` và để `P(ui, pt)` trả `ui.px(pt) * DENSITY_PERMILLE // 1000`. Chỉ hình học đi qua `P`; cỡ chữ vẫn qua `ui.px`. Widget `dk_*` (ô tìm kiếm, ô nhập) đặt chiều rộng theo điểm thiết kế, nên khi canh cạnh widget tự vẽ phải tính chiều rộng bằng `ui.px`, không bằng `P`, kẻo chồng lên nhau.
- Danh sách xổ xuống: bộ công cụ chưa có. Vẽ ô chọn tại chỗ, lưu `dd_key`, vị trí và danh sách vào state, rồi vẽ danh sách ở cuối khung hình để nằm trên cùng. Khi đang mở, bọc phần còn lại trong `ui.begin_disabled(True)` và thêm một vùng `hit` toàn cửa sổ để bấm ra ngoài thì đóng.
- Danh sách dài: cấp một khối `ui.allocate(w, hàng * n)` và chỉ vẽ hàng nằm trong vùng nhìn thấy; không cấp từng hàng.
- Sửa file `.tg` có tiếng Việt bằng công cụ Edit/Write. Trong Windows PowerShell 5.1, `Get-Content` không có `-Encoding utf8` đọc sai UTF-8 và `Set-Content` ghi hỏng chữ có dấu; nếu buộc dùng, đọc bằng `[IO.File]::ReadAllText` và ghi bằng `UTF8Encoding($false)`.
- Chụp ảnh headless: render vào `UiFramebuffer`, ghi RGB thô, đổi sang PNG bằng `scripts/rgb2png.ps1`. Dữ liệu mẫu chỉ nằm trong test, không đưa vào app.

## 5. Thêm preset mới

- Thêm nhánh vào `style_vars`, `style_names`, `style_title` và `style_shape` trong `style.tg`.
- Chọn accent trước, rồi suy ra `accent-strong` (đậm hơn 10 đến 15% ở bản sáng, sáng hơn ở bản tối) và `accent-soft` (accent nhạt 8 đến 12% trên nền).
- Kiểm tra `on-accent` trên `accent` đạt 4.5:1, chữ `ink` trên `surface` đạt 7:1. (Với accent đỏ, `#d03d3d` trở xuống đậm đạt 4.5:1 với chữ trắng; `#e05a5a` chỉ khoảng 3.7:1.)
- Chạy mục 3 và xem ảnh cả sáng lẫn tối. `style_apply` phải trả 0 lỗi sheet.

## 6. Nguồn và giới hạn

- Giá trị lấy theo diện mạo công khai của shadcn/ui (zinc), Linear, GitHub Primer, Material 3, Fluent 2, Vercel Geist và preset ViewPhone của DaoMaiUI. Đây là điểm xuất phát đã làm tròn, không phải bản xuất token chính thức. Chi tiết trong `references/presets.md`.
- Không dùng logo, tên thương hiệu hay font có bản quyền của các hệ thống trên trong sản phẩm.
- `style_shape` hiện chỉnh bo góc và padding nút. Muốn đổi mật độ hay font toàn app, sửa ở sheet của app, không sửa DaoMaiUI theo từng màn hình.
