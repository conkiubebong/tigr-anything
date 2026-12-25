# Preset tokens

Ảnh tổng hợp: [presets-montage.png](presets-montage.png) (mỗi preset một ô sáng, một ô tối).
Giá trị là điểm xuất phát làm tròn theo diện mạo công khai của từng hệ thống, không phải bản xuất token chính thức. Cột "Bo góc" là bán kính nút (px); card và modal lớn hơn 2 px.

| Preset | Hợp với | Bo góc | Accent sáng | Accent tối | Nền sáng | Nền tối |
|---|---|---|---|---|---|---|
| `daomai` (mặc định) | tool gọn, trắng nhấn đỏ (ViewPhone) | 8 | `#d03d3d` | `#ec6b68` | `#faf3f2` | `#0f151b` |
| `ruby` | tool mạnh, nổi bật, đỏ, nền tối | 8 | `#dc2626` | `#ef4444` | `#fafafa` | `#0c0a0a` |
| `zinc` | tool tối giản, form nhiều | 6 | `#18181b` | `#fafafa` | `#fafafa` | `#09090b` |
| `linear` | dashboard, quản lý việc | 6 | `#5e6ad2` | `#5e6ad2` | `#f7f8f8` | `#08090a` |
| `github` | tool cho lập trình viên | 6 | `#0969da` | `#2f81f6` | `#f6f8fa` | `#0d1117` |
| `material` | app thân thiện, nút to | 20 | `#6750a4` | `#d0bcff` | `#fef7ff` | `#141218` |
| `fluent` | app Windows kiểu Office | 4 | `#0f6cbd` | `#479ef5` | `#f5f5f5` | `#1f1f1f` |
| `geist` | đen trắng, nhiều dữ liệu | 6 | `#171717` | `#ededed` | `#fafafa` | `#000000` |
| `emerald` | tiện ích, tài chính | 10 | `#059669` | `#34d399` | `#f4f8f6` | `#0b1210` |

## 12 màu của một preset

| Biến | Dùng cho |
|---|---|
| `--page` | nền cửa sổ |
| `--surface` | card, panel, modal |
| `--surface-2` | header bảng, nền nhóm, ô chọn |
| `--sunken` | track, nền segmented, vùng lõm |
| `--border` / `--border-strong` | viền mặc định / viền khi nhấn mạnh |
| `--ink` / `--muted` | chữ chính / chữ phụ |
| `--accent` / `--accent-strong` / `--accent-soft` | nhấn, nhấn khi hover, nền nhạt của trạng thái chọn |
| `--on-accent` | chữ trên nền accent |

Suy ra theo chế độ (không đặt riêng trong preset): `danger`, `danger-soft`, `ok`, `ok-soft`, `warn`, `hover`, `press`, `focus`, `shadow`, `shadow-2`, `disabled-bg`, `disabled-ink`, `track`.

## Hình dạng

`style_shape(name)` ghi đè sau khi nạp mọi sheet: `button`, `icon-button`, `stepper`, `card`, `modal`, `segmented` và `segmented::segment`. `material` dùng padding nút 8x20, `github` 5x12, `linear` 6x12, còn lại 6x12 (gọn).

## Ghi chú nguồn

- `ruby`: thang red của Tailwind cho accent, nền trung tính hơi ấm; nút Xóa (`danger`) cũng đỏ nên cần thêm biểu tượng hoặc chữ để phân biệt với nút chính.
- `zinc`: dựa theo bảng màu neutral/zinc mặc định của shadcn/ui.
- `linear`: nền tối `#08090a`, chữ `#f7f8f8`, accent `#5e6ad2`, viền `#23252a` theo mô tả công khai của Linear.
- `github`: dựa theo màu Primer của GitHub (nền `#0d1117`, viền `#30363d`, accent `#2f81f6` / `#0969da`).
- `material`: dựa theo bảng baseline của Material 3 (primary `#6750a4`, nền `#fef7ff`, container `#f3edf7`).
- `fluent`: dựa theo brand blue của Fluent 2 (`#0f6cbd`, tối `#479ef5`).
- `geist`: đen trắng kiểu Vercel Geist.
- `emerald`: dùng thang emerald của Tailwind cho accent.
- `daomai` (tên cũ `coral`, vẫn được nhận): lấy từ preset ViewPhone có sẵn trong DaoMaiUI (`daomaiui.theme.viewphone`); accent sáng đậm lại từ `#e05a5a` xuống `#d03d3d` để chữ trắng đạt 4.5:1, nền sáng nhạt đi thành `#faf3f2`.
- Tài liệu tham khảo cho cách chọn style: danh mục design system (Material 3, Radix/shadcn, Primer, Fluent 2, Carbon, Polaris...) và các skill ui-ux-pro-max, frontend-design, theme-factory.
