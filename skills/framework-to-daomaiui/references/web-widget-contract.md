# Bảng thông số widget trước khi port

Dùng khi widget web có style, vị trí hoặc chuyển động cần khớp native. [Quy trình chính](web-to-daomaiui.md) quy định các bước theo tab.

## Quy trình nhanh cho một tab

1. **Đo khung trước.** Thu vùng nội dung, vùng cha trực tiếp, toolbar, panel, footer và các viewport quanh điểm xuống hàng. Ghi mép neo, track, quy tắc co và vùng nào cuộn. Dùng ảnh toàn tab để phát hiện lỗi pane chung trước khi chỉnh từng nút.
2. **Lấy số từ nguồn thực.** Chọn một nút hay ô nhập đại diện cho mỗi biến thể. Xem Computed để lấy bốn góc, nền, chữ, viền, bóng, padding và line-height. Mở Styles để tìm token/rule thắng và trạng thái áp dụng. Chọn icon và nhãn riêng để đo font, baseline và gap. So CSS và ảnh crop khi có nền trong suốt hoặc bóng đổ.
3. **Dựng một mẫu chạy đủ hành vi.** Chọn primitive trong `MODULE_MAP.md`, đưa giá trị lặp vào DSS/theme và replay click/phím đến model hoặc API. Áp style và primitive cho các widget cùng biến thể. Dùng lại cấu hình selector khi đo desktop, hẹp, hover, busy và sau resize. Chỉ ghi thông số riêng cho các trường hợp có khác biệt.
4. **Đi một vòng qua các vùng dễ quên.** Mở menu theo hàng, tooltip, dropdown, dialog, hàng cuối và vùng cuộn ngang. Thử nhãn dài, icon, badge, lỗi, loading, mất kết nối và đổi tab khi đang có tác vụ. Ghi đường mở và đóng ngay trong phiếu widget để lần sau có thể replay cùng trạng thái.
5. **Tách ảnh tĩnh khỏi lượt đo animation.** Đo điểm đầu, mốc giữa và đích cho chiều mở và đóng. Kiểm easing, focus, vùng bấm, clipping, đảo chiều và giảm chuyển động. Đối chiếu thao tác thật rồi lặp nhiều vòng trong cùng tiến trình để kiểm RAM.

Phiếu vị trí thực dụng dùng một dòng cho mỗi widget hoặc biến thể. Ghi mô tả đủ để người khác tìm đúng vị trí khi chưa mở source.

| Ô cần lưu | Ví dụ minh họa |
| --- | --- |
| Widget và vị trí | `inventory.import` · Kho clone → panel phải → toolbar → nút Nhập, sau bộ lọc |
| Phần tử và quy tắc neo | `#add-button` trong `.toolbar` · cách mép phải 16 CSS px · khi thiếu chỗ xuống hàng, mép trái thẳng bộ lọc |
| Giá trị và nguồn | Bốn góc 8 px từ `--radius-sm`, nền `--accent`, gap icon–nhãn 8 px. Ghi thêm rule thắng của hover và focus |
| Đường mở và animation | Click hoặc bàn phím mở dialog, lấy mốc 0/60/120 ms, kiểm Escape và focus trở lại nút |
| Điểm đối chiếu | Cùng fixture, ảnh desktop/cửa sổ hẹp, crop kèm cạnh cha, replay API chậm và ảnh widget lúc busy |

Khi lần sau thấy chữ đè nhau, kiểm font/icon và box con trước. Khi nút lệch, đo mép cha, gap và baseline trước. Khi màu/góc khác, kiểm token thắng và nền dưới trước. Nếu nút vẽ đúng mà bấm hụt, đo clip và hit ở mép trước khi sửa handler.

### Bàn giao một tab để người sau có thể port ngay

Lưu một manifest selector cho mỗi tab và dùng lại khi đo mọi viewport, trạng thái và revision. Ghi `tab → pane → nhóm → widget`, ID ổn định, nguồn CSS (file/rule/token và biến thể), ID native, fixture và liên kết đến ảnh/log vào cùng bản ghi. Đặt tên lần thu theo `tab/viewport/state`, ví dụ `inventory/390x800/last-row-menu-open`; ghi riêng DPR, scroll và revision. Chụp cả viewport một lần, sau đó crop cùng ID widget có một phần khung cha để thấy vị trí tương đối. Với chữ hoặc icon chồng nhau, thêm crop của từng phần riêng.

| Thứ tự trên một tab | Vị trí và bằng chứng cần ghi |
| --- | --- |
| Khung và điểm neo | Sidebar, topbar, statusbar, vùng cuộn chính, khoảng lề và thứ tự co. Đo desktop, hẹp và hai phía của breakpoint có đổi hàng. Resize hai chiều trên cùng cửa sổ. |
| Một mẫu mỗi biến thể | Nút chính/phụ/icon, ô nhập, hàng bảng, banner. Ghi cạnh neo, rect, padding, khoảng cách với widget liền trước/sau, font và độ lệch icon–nhãn. Kiểm mẫu trên native rồi áp style chung. |
| Widget khó thấy | Ghi nút kích hoạt và đường thao tác để tới menu cuối bảng, tooltip, hộp xác nhận, panel mở rộng, nút chỉ hiện khi hover và thông báo lỗi. Lưu cả trạng thái đóng và mở cùng vị trí cuộn. |
| Dữ liệu và thao tác | Ghi route/model thật, dữ liệu vắng, số 0, busy, lỗi và thành công. Xác nhận qua cây trợ năng, focus, replay chuột/phím và số lần gọi API nếu có thao tác ghi. |
| Chuyển động | Ghi layer, clip, trigger, mốc đầu/giữa/cuối cho mỗi chiều, hit/focus theo mốc, hành vi khi đảo chiều và khi giảm chuyển động. Chụp đích ổn định riêng. |
| Chốt lượt | Ghi độ lệch x/y và kích thước trong trang trước khi căn crop; ghi sai số pixel của crop riêng. Đánh dấu từng mục đã đo, đã dựng và đã kiểm bằng ảnh/replay. Nếu còn thiếu ảnh, API hoặc test RAM, ghi đích danh mục đó. |

Ưu tiên sửa theo bán kính ảnh hưởng. Một sai lệch ở pane, font, token hoặc widget dùng chung nên sửa tại điểm chung sau khi kiểm các biến thể. Giữ bằng chứng và fixture gốc ở dự án; khi có lỗi lặp lại, thêm một dòng **triệu chứng → phép đo phân biệt → cách sửa → replay xác nhận** vào bảng phù hợp của tài liệu này.

## Lấy thông số trong một lượt

1. Mở đúng tab của web gốc với dữ liệu fixture. Dùng cùng mức zoom, DPI, chiều rộng viewport và trạng thái cuộn khi chụp native. Chạy `await document.fonts.ready`. Với ảnh tĩnh, chờ animation kết thúc.
2. Dùng DevTools chọn widget, container trực tiếp, icon và nhãn. Trong **Computed**, lấy giá trị thực trên màn hình. Trong **Styles**, mở dòng CSS tương ứng để tìm rule thắng, biến `--token`, media query và pseudo selector. Giá trị đã tính cho biết cần vẽ gì, còn nguồn rule cho biết khi nào giá trị đổi. Dò `MODULE_MAP.md` để dùng primitive DaoMaiUI sẵn có cho bố cục đó.
3. Dán nội dung [script thu thông số](../scripts/capture-web-widgets.js) vào console của fixture rồi gọi một lần cho tất cả widget cùng màn hình. Script đọc hình học và style, gồm trường hợp selector tồn tại nhưng widget bị ẩn. Nó không đọc nội dung ô nhập hoặc gửi request.

```js
const contract = captureDaoMaiUIWidgets({
  state: "desktop-default",
  widgets: {
    toolbar: ".toolbar",
    add: { selector: "#add-button", anchor: ".toolbar", hitTest: true },
    addIcon: "#add-button .material-symbols-outlined",
    addLabel: { selector: "#add-button .label", textRects: true },
    tableHeader: "#items thead",
    drawer: "#detail-panel",
  },
  tokens: ["--accent", "--border", "--radius", "--shadow", "--font"],
});
copy(JSON.stringify(contract, null, 2)); // Hàm copy có sẵn trong DevTools Chromium
```

Thay selector và token bằng tên từ dự án. `parentInsets` cho biết khoảng cách đến bốn cạnh khung cha trực tiếp ở mốc chụp, đã gồm ảnh hưởng của scroll và transform. So hai kích thước để tìm cạnh neo. Giá trị âm cho biết widget vượt cạnh đó. Nếu phần tử cha dùng `display: contents` hoặc widget định vị theo khung khác, thêm selector của khung thực vào collector. `count=0` có thể là widget chưa được mount. `visible=false` có thể do CSS ẩn. Widget có rect dương vẫn có thể bị phần tử khác che, nằm ngoài viewport hoặc bị ancestor cắt. Kiểm cây trợ năng, clipping và hit test trước khi đánh dấu dùng được.

`anchor` chọn ancestor gần nhất khớp selector và trả `anchorRect`/`anchorInsets`. Dùng nó cho widget lồng qua wrapper hoặc neo vào một panel phía ngoài. Với popup gắn thẳng vào `body`, thu cả popup và nút mở rồi so `viewportRect` của hai phần tử. `overflowAncestors` cho biết ancestor nào cần kiểm tra cuộn/cắt, theo thứ tự gần đến xa. Nó ghi rect và offset cuộn tại lúc đo. Giá trị `hidden` vẫn có thể có offset do JavaScript cuộn. Dùng chuột hoặc replay bàn phím để xác minh vùng bấm thực tế.

`hitTest: true` lấy mẫu ở tâm và gần bốn mép phần rect nằm trong viewport. Mỗi `hitSamples` ghi tọa độ, tag nhận con trỏ và `inside` khi tag đó là widget hoặc phần tử con. Bật cho nút, tab và menu dễ bị overlay hoặc vùng cuộn cắt. Đây là mẫu điểm tại trạng thái đang chụp. Vẫn cần replay click, kiểm bàn phím, nút disabled và thao tác cảm ứng. Nếu rect của nút có kích thước nhưng cả vùng cha cao 0, kiểm rule thắng của `min-height`, `flex-shrink` và `overflow` trước. Khi cần ảnh chẩn đoán với CSS tạm, lưu riêng ảnh gốc và ghi chính xác rule đã đổi.

`textRects: true` thu rect của từng mảnh chữ trong node văn bản trực tiếp, cùng khoảng cách tới bốn mép phần tử, và chỉ xuất tọa độ. Bật cho chính selector của nhãn, đoạn đậm, dòng báo lỗi hoặc UID cần ngắt dòng. Nếu nhãn nằm trong `span` hoặc `strong` lồng nhau, chọn từng phần tử con. Dùng `viewportRect.y` và `elementInsets` để đối chiếu từng dòng giữa desktop và cửa sổ hẹp. Đây là hộp văn bản của DOM. Đối chiếu baseline và phần glyph thực tế bằng crop; kiểm `::placeholder` và text của form control bằng ảnh vì chúng do trình duyệt vẽ riêng.

## Ví dụ lấy và port một nút

| Cần khớp | Lấy ở đâu | Khi port |
| --- | --- | --- |
| Bốn góc bo | Computed `border-*-radius`, nguồn trong Styles | Giữ riêng từng góc và đơn vị % nếu có. Giải theo kích thước thật rồi vẽ bằng primitive bo góc tương ứng. |
| Màu nền, chữ, viền, bóng | `background-color`, `color`, bốn cạnh `border`, `box-shadow`, `opacity` | Giữ cả alpha, kiểm nền phía dưới khi có màu trong suốt. Đưa giá trị dùng lại vào token DSS/theme. |
| Kích thước và vị trí | Rect của nút và container, padding/gap/align, min/max, offset từ mép | Ghi anchor theo cạnh hoặc track của container. Dùng tọa độ đo vào test, giữ bố cục thay đổi theo resize. |
| Icon và chữ | Đo rect từng phần, font family/weight/size, line-height, khoảng cách icon–nhãn | Dùng font và icon đúng với bản web. Hit box phủ cả nút. Đặt tên trợ năng theo hành động. |
| Hover/pressed/focus/disabled | Force state trong DevTools khi đo CSS. Dùng chuột và bàn phím thật khi kiểm hành vi. | Chụp mỗi trạng thái có khác biệt. So focus ring khi Tab, tương tác khi Enter/Space và chặn click khi disabled. |
| Nút cùng kiểu có trạng thái riêng | Kiểm `aria-pressed`, `aria-expanded`, `data-state`, spinner, lớp CSS khi đang gọi API | Giữ kích thước khi đổi nhãn thành spinner và giữ tên trợ năng. Đo `busy`, lỗi và hoàn tất bằng fixture chậm. |

Với ví dụ một nút bo đều 8 px, nền dùng `--accent` và icon cách nhãn 8 px, chuyển ba giá trị đã xác nhận vào style dùng chung của nhóm nút. Với nút trong footer, ghi thêm “canh phải vùng trong, cách nút trước 10 px, luôn nằm dưới vùng cuộn”. Cùng một hình ảnh ở desktop có thể cho ra bố cục sai ở 320 px nếu lấy `x/y` tuyệt đối làm vị trí vẽ.

Khi đo nút thật, chọn đúng phần tử nhận click trước. Mở bốn thuộc tính `border-*-radius` trong Computed rồi mở rule thắng trong Styles. Tính `%` theo từng trục của border box và giữ hai bán trục của góc elip. Màu lấy từ `background-color`, `background-image`, `border-*-color` và `color`, rồi kiểm `opacity` của widget lẫn ancestor. Nếu màu nhìn khác giá trị Computed, kiểm lớp phủ, gradient, pseudo-element và màu nền cha. Sample pixel giữa vùng phẳng để xác nhận màu tổng hợp. Dùng crop góc để kiểm radius/raster. Với nút có icon, đo icon, nhãn và toàn hit box bằng ba mục riêng. Lặp với hover/focus/disabled trước khi trích style dùng chung.

### Đo một lần, dùng cho cả họ widget

1. Bắt đầu bằng ba nhóm dùng nhiều nhất như nút, ô nhập và hàng bảng. Chọn một mẫu cho mỗi biến thể chung. Gom các selector vào cùng một lần chạy collector rồi lưu JSON theo tab và trạng thái.
2. Mỗi biến thể ghi hai cột riêng cho giá trị hiển thị và nguồn. Ví dụ `border-top-left-radius: 8px` lấy từ Computed, còn `.toolbar .button-primary → var(--radius-sm)` lấy từ Styles. Khi rule thắng nằm trong breakpoint, trạng thái tương tác hoặc theme khác, ghi luôn điều kiện đó. Nếu Computed hiện `background-image`, mở gradient hoặc asset và ghi cả thứ tự các lớp nền. Với icon hiện thành chữ, kiểm font thực tế ở Rendered Fonts và kiểm font đã tải.
3. Mỗi vị trí ghi theo mẫu **tab → vùng cha → nhóm → widget** rồi thêm cạnh neo và cách đổi khi co cửa sổ. Ví dụ “Kho clone → panel bên phải → toolbar → nút Nhập, cùng hàng bộ lọc khi đủ chỗ, xuống hàng sau bộ lọc khi thiếu chỗ, cách mép trong phải 16 px”. Gắn thêm ảnh crop có ID widget để khi sửa không phải dò lại toàn màn hình.
4. Dùng DSS/theme cho token ổn định và primitive DaoMaiUI chung cho hành vi trùng nhau. Khi một nút lệch, đối chiếu theo thứ tự container, rect, padding, baseline, icon, rồi màu và góc bo. Cách này xác định được lỗi do bố cục hay do kiểu vẽ trước khi chỉnh tọa độ.
5. Kiểm một widget mẫu xuyên suốt từ ảnh đến thao tác rồi áp dụng cùng pattern cho các widget còn lại. Chỉ mở mục riêng trong bảng theo dõi khi biến thể có rule, layout, state hoặc handler khác.

### Thứ tự sửa khi widget trông thô

| Triệu chứng | Đo trước khi chỉnh | Kiểm sau khi sửa |
| --- | --- | --- |
| Nút lệch cột hoặc bị dồn khi co cửa sổ | Track của container, cạnh neo, min-width theo nội dung, gap trước và sau breakpoint | Resize theo hai chiều. Thử nhãn dài, chữ đậm và badge lớn. |
| Bo góc hoặc màu lệch | Bốn góc và hai bán trục của radius, border/alpha, lớp nền, token theo theme và trạng thái | Crop cả góc và vùng giữa trên đúng nền. Kiểm hover, focus, pressed và disabled. |
| Icon hiện thành chữ, chữ đè nhau hoặc lệch hàng | Font thực tế, box icon, baseline, line-height, gap, overflow và width khả dụng | Chụp icon/nhãn riêng. Thử tiếng Việt và DPI khác. Kiểm nhãn trợ năng. |
| Thẻ chỉ số lệch sau vài dòng | Pitch phân số của tiêu đề, giá trị, dòng phụ; min-content và các mép track chung | Cộng độ cao phân số rồi mới làm tròn ở mép. So cả chuỗi không xuống dòng và chuỗi dài. Kiểm nội dung màu/đậm của từng đoạn. |
| Nút hoặc trường cuối biến mất | Scroll offset của từng ancestor, vùng sticky, crop, tầng vẽ và min-height của pane | Replay cuộn bằng thao tác thật đến mục cuối, mở popup sát mép, kiểm bounds và cây trợ năng. |
| Widget live vẽ đúng ảnh mẫu nhưng sai khi chạy | Trường nguồn trong model, schema REST/WS, dữ liệu vắng và số 0 | Replay hai bộ dữ liệu. Kiểm máy chủ native và WASM nếu dùng DTO/adapter riêng. |

### Tra nhanh theo họ widget

| Họ widget | Chọn các phần tử để đo cùng nhau | Mô tả vị trí và trạng thái cần giữ |
| --- | --- | --- |
| Thanh bên, topbar, statusbar | Khung trang, pane, mục mặc định/đang chọn, icon, nhãn, badge | Neo vào cạnh cửa sổ hay nội dung cuộn, cạnh chia pane, phần co trước, trạng thái thu gọn và badge dài. |
| Nút, toggle, toolbar | Wrapper, nút, icon, nhãn, spinner, nút liền trước/sau | Cạnh neo, thứ tự hàng, gap, cỡ icon, bốn góc theo biến thể, viền focus. Kiểm nhãn dài và đổi trạng thái giữa lúc gửi API. |
| Ô nhập, select, autocomplete | Label, khung, text/placeholder, clear, popup, option, vùng lỗi | Inset và baseline chữ, neo menu và hướng lật, chiều rộng tối thiểu, lớp vẽ. Replay gõ, IME, phím mũi tên, Enter, Escape và click ngoài. |
| Bảng, log, danh sách | Pane cuộn, header, hàng đầu/cuối, từng track, nút hiện khi hover, footer | Chiều rộng tối thiểu của từng cột, sticky, thứ tự cuộn, hàng đổi chiều cao, vị trí menu theo ID bản ghi. Thử bảng rỗng và overflow cả hai trục. |
| Dialog, menu theo hàng, tooltip | Nút mở, overlay, scrim, panel, dòng đầu/cuối, nút xác nhận | Neo theo nút hay viewport, khoảng lề khi lật, thứ tự lớp vẽ, điểm nhận focus khi mở và khi đóng. Đo khi popup sát cả hai mép. |
| Thẻ chỉ số, badge, biểu đồ | Khung, title, giá trị, chú giải, vùng vẽ, tooltip | Track, baseline, số dài nhất, miền trục, vùng cắt, mốc nhận dữ liệu. Chụp dữ liệu ổn định và mỗi mốc animation riêng. |

Ví dụ dòng bàn giao có thể ghi `Kho → panel chi tiết → footer → Save`, neo phải 16 CSS px, dưới nội dung cuộn, cùng baseline với Cancel, xuống hàng dưới breakpoint đã đo. Gắn selector và ảnh crop chứa ít nhất một cạnh neo. Lưu tọa độ CSS px trong ảnh tham chiếu và giá trị DPR riêng. Đối chiếu theo tọa độ vùng nội dung native và quy đổi DPI một lần trước khi so ảnh.

- Với thanh trạng thái hoặc header có viền một pixel, đối chiếu cả rect của nhãn và vùng pixel thực của chữ. Nếu mọi nhóm chữ lệch cùng một hàng, kiểm phần không gian bên trong viền và quy tắc làm tròn baseline tại DPI đang đo trước khi đổi font hoặc khoảng cách từng nhóm. So crop cùng dữ liệu và cùng trạng thái kết nối ở các độ rộng desktop.

## Checklist những chỗ dễ sót

- Với form tự lưu, đo vị trí vùng phản hồi ở trạng thái rỗng, chờ lưu, thành công và lỗi. So tọa độ các card ở cùng offset trước và sau phản hồi. Nếu footer có rect mà cuối vùng cuộn vẫn cắt nó, đối chiếu chiều cao scroll đã đo với clip thật. Trong DaoMaiUI, `add_space` ở cuối chỉ dịch con trỏ bố cục; cấp phát khoảng lề cuối bằng `allocate` khi lề đó phải nằm trong chiều dài có thể cuộn.
- Khi thông báo dài chiếm phần lớn viewport, đo chiều cao đã wrap ở breakpoint nhỏ nhất. Nếu cần thu gọn, giữ tên trợ năng đầy đủ trên nút, mở nội dung trong vùng có thể đọc và replay chuột, Enter, Escape, resize. Với MCP native giới hạn độ dài payload, tra nút theo tên trong cây trợ năng rồi gửi ID dạng số; đọc lại cây để xác nhận trạng thái sau thao tác.

- Với feed nhận cả REST và WebSocket, thử một sự kiện đến muộn có timestamp cũ hơn dòng đang hiện đầu. Đo riêng thứ tự khi seed lịch sử, khi nhận live và khi REST trả lại cùng sự kiện. Kiểm thời gian hiển thị vẫn lấy từ sự kiện gốc, số chưa đọc đúng và vị trí cuộn được giữ trong lúc dữ liệu đến.

- Với toolbar Web có nút vẽ một phần ngoài cửa sổ, đo bốn mép hit và chụp lúc pane chưa cuộn. Nếu cần giữ toàn nút trong native, đo đủ hai phía breakpoint rồi cho toolbar xuống hàng; ở kích thước chỉ còn chỗ cho icon, giữ tên thao tác trong cây trợ năng và tooltip. Kiểm nút trước và sau khi cuộn danh sách bên trong, đồng thời chụp lại desktop để bắt hồi quy của mẫu dùng chung.

- Đo **khung, nội dung, hit box** riêng. Ghi cấu trúc parent → widget con, cạnh neo, min/max width, breakpoint, thứ tự xuống hàng, vị trí khi cuộn và khi kéo nhỏ rồi kéo rộng trên cùng cửa sổ.
- Đo **font và icon thực tế** sau khi tải. Kiểm in đậm, dấu tiếng Việt, dòng chữ dài, chữ số lớn, trạng thái ellipsis/wrap và screen reader. Đo baseline hoặc line-height khi nhiều dòng bị lệch dần.
- Khi chữ gần khớp nhưng kéo dài sai vài pixel, đo từng đoạn bằng `Range.getBoundingClientRect()`, lấy cỡ chữ phân số và weight trong Computed. Dùng handle cỡ 1/64 px và cộng advance của các đoạn ở độ chính xác đó trước khi làm tròn vị trí vẽ. Với danh sách lấy tên từ một API riêng, kiểm nội dung từng đoạn đã giống nhau trước khi so ảnh. Nếu hai bản có cùng bước hàng nhưng đường kẻ vẫn lệch, lấy tọa độ pixel đường kẻ tại cột trống ở đầu và giữa danh sách để tách lỗi vẽ border khỏi lỗi chiều cao hàng.
- Khi port `select`, đo cả hộp ở trạng thái focus sau khi transition ổn định. So bề rộng với vùng nội dung, lấy màu viền và độ lan của `box-shadow` từ CSS, rồi chụp crop rộng hơn rect để thấy vòng focus. Ghi riêng sai số vị trí trong trang và sai số pixel sau khi căn hai hộp. Cây trợ năng xác nhận tên/trạng thái, còn `inspect_tree` cung cấp tọa độ để replay wheel trong popup.
- Ghi **widget ẩn** kèm thao tác mở. Bao gồm menu theo hàng, tooltip, bộ lọc, vùng mở rộng, dialog, xác nhận, validation, trạng thái rỗng/lỗi, loading và dữ liệu live. Mở rồi đo lại sau khi ổn định. Kiểm focus ban đầu, Tab/Shift+Tab, Escape, click nền, Cancel, mở lại và giữ lựa chọn theo web.
- Với dropdown dài, tách mục đang trỏ khỏi giá trị đã áp dụng. Replay Home/End tới mục ngoài vùng nhìn, Enter áp dụng, Escape giữ giá trị cũ và Tab tiếp tục tới trường sau. Kéo nhỏ cửa sổ khi dropdown mở. Kiểm cây MCP có `combobox`, `listbox`, `option` cùng `expanded`, `value`, `selected` ở các node đã công bố trạng thái.
- Với gợi ý của ô nhập, dùng Tab vào ô trước khi thử mở danh sách bằng phím Lên. Escape khi popup đóng có thể bỏ focus của textbox, còn Escape khi popup mở phải giữ bản nháp và focus. Khi mở với mục cuối đang trỏ, đặt chiều cao nội dung trước offset để khung đầu có thể cuộn đúng. Replay riêng Tab giữ nguyên phần đã gõ, Enter chọn gợi ý và nhập tự do một tên chưa có.
- Kiểm tên trợ năng từ cây đang chạy. Widget tự vẽ có thể hiện chữ đúng trong ảnh nhưng inspector chỉ thu ID kỹ thuật. Đọc tên từ node có vùng bấm thật, kiểm mép nút sau clipping, và đặt tên phân biệt cho các nút lặp như «Xóa giai đoạn 2». Khi nâng DaoMaiUI, kiểm riêng schema snapshot hiện tại và đường replay của fixture cũ.
- Kiểm **hai lớp cuộn và clipping**. Ghi ancestor nào cuộn, sticky header, scrollbar, hàng cuối và vùng hotkey. Chụp ngoài crop mặc định nếu nó bỏ mất nút mép phải, footer hoặc dialog. Giữ các widget con ở trong vùng nhìn khi tương đương bản web.
- Với bảng tự giãn cột, đo cùng lúc chiều rộng tối thiểu của header, chiều rộng khi nhãn chưa xuống dòng và chiều cao dòng sau khi wrap. Thử nhãn ngắn và dài trong cùng bảng. Nếu dòng Web cao theo nội dung, tích lũy chiều cao phân số rồi mới làm tròn ranh giới từng hàng. Kiểm header dính và ô cuối bằng cả cuộn dọc lẫn ngang trong cùng lượt replay.
- UID hoặc chuỗi định danh có dấu gạch nối có thể tự ngắt dòng trong bảng Web dù không có dấu cách. Dùng `Range.getClientRects()` ở ô UID và đo từng hàng trước khi đặt row height. Nếu cache số dòng, tính lại khi đổi bề rộng hoặc font/DPI và xác nhận chiều cao toàn bảng, kể cả hàng cuối không có viền. Tại breakpoint làm bảng Web co về 0, ghi riêng trạng thái nguồn và kiểm đường cuộn dùng được ở native.
- Khi ảnh hai bảng lệch nhiều ở cuối danh sách, đo chiều cao scrollport, khoảng trống dành cho footer và vị trí mép dưới trước khi chỉnh từng hàng. Hai bảng đang ở offset tối đa vẫn có thể hiện các hàng khác nhau nếu chiều cao vùng nhìn lệch. Dùng cùng fixture, kiểm hàng cuối thực sự bấm được rồi mới so pixel ở hai đầu.
- So `clientWidth` với bề rộng vùng nhìn trước và sau khi thanh dọc xuất hiện. Thanh dọc dành gutter có thể tạo cuộn ngang chỉ vì chênh 1 px, trong khi scrollbar phủ của Web vẫn để nội dung rộng đủ. Replay wheel ngang ở desktop để kiểm offset bằng 0 khi bảng vừa khung, và kiểm luồng hai trục ở compact khi nội dung thật sự rộng hơn.
- Đo lại danh sách khi đủ bản ghi để hiện thanh cuộn dọc. Lấy bề rộng hàng từ vùng bố cục bên trong `begin_scroll`, sau khi trừ phần thanh cuộn chiếm chỗ. Dùng bề rộng thẻ ngoài có thể tạo thanh cuộn ngang giả trên desktop. Replay riêng trường hợp màn hẹp với từ dài để kiểm cuộn ngang thật vẫn hoạt động, rồi gửi một bản ghi live khi đang đọc giữa danh sách để đối chiếu offset với Web.
- Kiểm **sự kiện và dữ liệu**. Mỗi handler có đường đi từ input đến model/API rồi cập nhật UI. Dùng fixture chạy thật với tên route và schema đúng. So nút disabled/busy, lỗi, refresh, đổi tab khi đang chạy và dọn trạng thái khi đóng.
- Kiểm **animation và resize**. Quan sát chuyển động ở cả chiều mở và đóng, rồi giảm tốc để so điểm bắt đầu, giữa và kết thúc. Kiểm cả thao tác giữa chừng và chế độ giảm chuyển động.
- Kiểm **production và RAM**. Chạy artifact có debug tắt. Lặp riêng widget có state/animation trong cùng tiến trình và so số khối sống ở cùng pha. Nội dung screenshot lưu trong vùng artifact của dự án.

- Với form trong modal, đo vị trí của nhãn và ô nhập theo gốc panel trước, rồi ghi riêng sai lệch vị trí tuyệt đối của panel. DaoMaiUI ở chế độ legacy có thể lấy chiều cao ô từ font và padding dọc dù đã đặt control_h_pt. Đọc rect thật từ inspector, kiểm tên trợ năng trên chính ô nhập và replay Tab giữa hai ô trước khi chốt.

- Với danh sách hoạt động chứa câu dài, lấy mẫu từ cùng dữ liệu ở các mức xuống dòng khác nhau. So chiều rộng, hàng pixel của separator và tên trợ năng đầy đủ. Nếu các màn dùng cùng CSS cho hàng log, dùng chung bộ dàn dòng và giữ riêng thứ tự, nhãn phiên và thao tác của từng màn.

- Với hàng có nhãn co giãn và cụm số liệu/nút neo phải, lấy rect của từng cột và gap thật. Trừ bề rộng cụm bên phải khỏi hàng trước khi quyết định xuống dòng cho nhãn. Đo cả hàng ngắn lẫn hàng xuống dòng và xác nhận nút giữ vùng bấm đúng khi chiều cao hàng đổi.

- Khi biểu tượng cờ hiện khác giữa Web và native, đo grapheme bằng DOM Range và lấy font thực qua CSS.getPlatformFontsForNode. Đo riêng crop ký hiệu và peak RAM của lượt nạp font. Kiểm tên trợ năng bằng mã quốc gia kể cả khi dùng glyph khu vực hoặc ký hiệu ISO.

- Khi lượt port ưu tiên chức năng popup, replay đường mở, chọn, đóng, focus, resize và cập nhật dữ liệu trong lúc popup mở. Chạy từng fixture bằng cổng debug loopback và thư mục tạm riêng để chạy nhiều lượt song song. Với picker dùng danh sách động, thử mục đang trỏ biến mất ngay trước Enter, giữ lựa chọn đã áp dụng và tra chỉ số bằng vòng lặp có giá trị khi vắng mục.

- Giữ ID điều hướng và ID bấm theo khóa bản ghi trong danh sách động. Giữ tên trợ năng cho MCP và kiểm riêng chỉ số bố cục của hàng. Replay cập nhật thứ tự sau khi ghi nhận click và giữa lúc nhấn rồi nhả chuột. Kiểm mục đã chọn vẫn đúng bản ghi, hoặc thao tác bị hủy khi nhả ở hàng khác.
- Với popup neo vào ô nhập trong pane cuộn, thử resize hoặc cuộn cho điểm neo ra ngoài clip. Đóng popup, giữ bản nháp, đưa ô nhập trở lại vùng nhìn và chọn bằng bàn phím. Nếu danh sách còn neo nhưng cửa sổ quá thấp, giới hạn chiều cao vùng kết quả và kiểm Page Up/Down đưa mục đang chọn vào vùng nhìn mà không lấy focus khỏi ô nhập.
- Với xác nhận thao tác hàng loạt, chốt danh sách ID lúc mở, đặt focus vào Hủy và trả focus về nút mở khi đóng. Trong replay, đổi lựa chọn phía sau khi hộp thoại đang mở để xác nhận danh sách mục tiêu không đổi. Dùng fixture loopback để xác minh payload ghi và lặp đường Hủy/Escape trong cùng tiến trình để đo số khối còn sống.

## Animation và transition

- Với modal DaoMaiUI, gọi `open_modal` ngay tại sự kiện kích hoạt, rồi chỉ submit body bằng `begin_modal`/`end_modal` trong vòng vẽ. Nếu core đóng vì Escape hoặc click scrim, đồng bộ state và dọn bản nháp theo hành vi Web. Replay thêm một frame sau khi đóng để bắt lỗi modal tự mở lại. Thử nút X bằng chuột và Tab/Enter, nút Huỷ, click nền và resize trong lúc mở.
- Khi trả focus sau khi đóng modal bằng Enter hoặc Space, kiểm phím kích hoạt còn hiệu lực trong chính frame đóng hay không. Nếu còn, trả focus ở frame sau và replay để phát hiện nút mở bị kích hoạt lại. Nếu resize làm nút mở biến mất, chọn một nút còn hiển thị và xác nhận focus bằng MCP.
- Khi modal Web có `max-height` và tự cuộn, đo thêm cửa sổ thấp dù bề rộng vẫn là desktop. Trong native, giới hạn vùng cuộn theo viewport và lề, dùng chiều cao nội dung đã đo để khung tự co khi đủ chỗ. Kiểm toàn bộ chiều cao vùng bấm của nút cuối sau wheel hoặc Page Down, số cuộn được kẹp khi kéo cửa sổ cao lên, và mở lại từ đầu. Nếu bắt đầu animation sau một lần resize, để layout khung ổn định trước khi bắt đầu tính mốc chuyển động.

- Đưa animation vào cùng phiếu của widget trước khi coi trạng thái tĩnh đã đủ. Lấy mẫu nhanh ở đầu, giữa và khi đã ổn định. Thêm mốc tại keyframe đổi hướng, clip hết, hit/focus đổi hoặc đoạn nghỉ của hiệu ứng lặp. Kèm hai so sánh cho mỗi mốc quan trọng, vị trí tuyệt đối trong tab và crop đã căn tại widget. Nếu gốc có nhiều lớp chạy đồng thời, dùng replay với đồng hồ chung để chụp cả tổ hợp. Hàm lấy mẫu bên dưới chọn từng hiệu ứng để đọc thông số riêng.
- Animation CSS có thể báo `getTiming().easing = "linear"` trên effect trong khi `getKeyframes()` báo `ease` cho đoạn keyframe. Ghi cả hai và kiểm opacity/vị trí đo ở mốc giữa trước khi chọn đường easing native. Với popup fade, crop giữa chuyển động chứa cả nền phía sau, nên so cùng nội dung nền hoặc ghi riêng sai số theo crop.
- Với pulse dạng `box-shadow`, đo riêng bán kính lan, alpha và chấm gốc ở đầu chu kỳ, giữa đoạn nở, lúc alpha về 0 và khi lặp lại. Phần bóng trong suốt dù vẫn đổi bán kính không cần vẽ từng khung. Kiểm lịch repaint ở đoạn nghỉ và khi badge nằm ngoài clip; stress phải dùng đồng hồ tiến đều và thực sự dựng ảnh để đi qua các pha.

`sampleDaoMaiUIMotion` trong cùng script có thể thu từng mốc mà không cần canh bằng tay. Gọi ngay sau khi mở hoặc đóng widget trong fixture, trước khi hiệu ứng kết thúc. Nếu có nhiều hiệu ứng trên một phần tử, xem thứ tự `getAnimations()` và truyền `animationIndex`.

```js
const capture = {
  state: "dialog-enter",
  widgets: {
    dialog: { selector: "#detail-panel", hitTest: true },
    scrim: "#detail-scrim",
  },
};
const frames = await sampleDaoMaiUIMotion({
  selector: "#detail-panel",
  sampleMs: [0, 60, 120],
  capture,
});
copy(JSON.stringify(frames, null, 2));
```

Mốc là thời gian trên timeline của hiệu ứng tính từ sau delay dương. Khi delay âm, mốc 0 là lúc hiệu ứng bắt đầu hiển thị. Kết quả ghi `progress`, rect, style và hit test ở từng thời điểm. Nếu effect hết hiệu lực đúng mốc cuối, `progress` có thể là `null`; lấy thêm ảnh trạng thái cuối sau replay. Hàm tạm dừng một hiệu ứng CSS/WAAPI rồi khôi phục thời gian và trạng thái chạy của nó. Với dialog và scrim chuyển động bằng hai hiệu ứng độc lập, lấy mẫu riêng từng hiệu ứng, sau đó replay bình thường để kiểm thứ tự xuất hiện, focus và bấm. Với canvas hoặc animation do ứng dụng điều khiển, dùng đồng hồ fixture và ảnh tại cùng mốc.

- Ghi phần tử chuyển động, trigger, thuộc tính đổi, giá trị đầu/cuối, keyframe, duration, delay, easing, transform-origin, fill-mode và hướng chạy. So cả `::before/::after` khi hover hoặc ripple do pseudo-element vẽ. `getAnimations()` trả các animation đang liên quan tại thời điểm đo. Với transition ngắn, gọi collector ngay sau trigger. Nếu animation nằm trên widget con thì thêm selector riêng.
- Ví dụ menu đi từ `opacity: 0; translateY(-6px)` đến `opacity: 1; translateY(0)` trong 120 ms. Ghi đường easing thật trong CSS và lấy mốc 0, 60, 120 ms kể từ sau delay. Đọc vị trí ở 60 ms từ browser vì nửa thời gian có thể đi hơn nửa quãng đường. Đo thêm chiều đóng, điểm bắt đầu nhận click và trường hợp người dùng đóng rồi mở ngay khi hiệu ứng chưa kết thúc. Với widget dùng transform, đối chiếu vị trí vẽ và điểm hit tại cùng mốc.
- Khi đo bằng replay tự động, chạy trigger thật trong fixture. Sau khi browser dựng animation, tìm đúng hiệu ứng trên widget và ghi `timing`, `frames` và `progress`. Với mốc chính xác, dùng DevTools Animations hoặc tạm pause từng hiệu ứng trong fixture và đặt `currentTime` theo delay cộng thời lượng ở mốc cần đo. Đọc lại rect/style và chụp cùng mốc. Các hiệu ứng chạy cùng lúc cần dùng một đồng hồ chung. Dùng fixture mới cho lượt đảo chiều, chuyển tab hoặc nhận dữ liệu giữa chừng để kiểm hành vi theo thời gian thật. CSS collector không tự đo điểm vẽ trên `canvas`, vì vậy dùng snapshot hình học của chart hoặc ảnh theo mốc đó.
- Tách chuyển động làm đổi layout như mở rộng chiều cao khỏi chuyển động chỉ vẽ như opacity/translate. Với overlay, ghi lớp vẽ, scrim, clipping và thời điểm widget nhận hit/focus. Trong DaoMaiUI dùng transition/timeline hoặc hiệu ứng sẵn có theo primitive đã tra.
- Replay theo cùng mốc thời gian, ví dụ 0%, 50% và 100% theo thời gian đã trôi. So hình học/opacity ở từng mốc với easing thực. Thử mở rồi đóng giữa chừng, kích hoạt hai lần liên tiếp và giảm chuyển động theo hành vi bản web. Chụp ảnh trạng thái cuối riêng với ảnh đang chuyển động.

- App có đồng hồ nhập được trong replay nên dùng các mốc cố định thay cho sleep. Chạy khung bố cục ổn định trước khi đo mốc 0. Với màu có alpha, so màu đã hòa lên đúng nền widget. Khi chuyển đích giữa chừng, kiểm riêng tính liên tục của màu và thời gian kết thúc vì CSS có quy tắc rút ngắn khi đảo chiều.

- Với opacity của cả pane, ghép nền, chữ và các lớp con thành một nhóm trước khi hòa với nền ngoài. Kiểm hai hình chồng nhau ở giữa transition và đối chiếu vẽ lại vùng nhỏ với vẽ toàn khung. Giữ chrome cố định và cho vùng bấm di chuyển cùng nội dung. Đo riêng raster và RAM của bộ đệm khi hiệu ứng đang chạy.
- Với popup neo nút, ghi tọa độ cuối theo mép nút, giới hạn lề viewport, chiều mở và khoảng cách từ nút. Đo mũi tên riêng nếu Web đặt nó ở một layer độc lập. Khi port, dùng cơ chế popup sẵn có cho focus, Escape và click ngoài. Chụp cùng mốc easing và replay hàng cuối sát đáy để kiểm popup lật lên, nút Hủy còn bấm được và vùng hit đi cùng panel đang chuyển động.

- Khi vùng fade chỉ nằm trên một màu nền đục cố định, dùng fast path nền đồng nhất nếu renderer hỗ trợ. Đối chiếu từng pixel với đường lưu nền ở tất cả tab và viewport cần dùng, kể cả giữa animation. Đo thời gian raster và bộ nhớ theo cùng khung hình và vùng vẽ.

- Với ô nhập nhiều dòng, đo cả inset và khoảng cách từ baseline dòng này đến dòng kế. Kiểm vị trí con trỏ khi bấm vào dòng sau, số dòng nhìn thấy và vị trí IME ở nhiều DPI. Dùng pitch chung cho vẽ chữ, hit test, cuộn và IME.

- Với chart trong hàng flex hoặc grid, đo cả canvas, chú giải và kích thước tối thiểu của track. Canvas có thể co ngang theo chú giải dù chiều cao cố định. Lấy bán kính, viền phân cảnh và trạng thái dữ liệu rỗng từ option và ảnh của chart đang chạy. Kiểm riêng số liệu chú giải để xác nhận hình vẽ vẫn phản ánh đúng dữ liệu.

- Với biểu đồ canvas có dữ liệu live, đo các góc hoặc điểm thực ở mốc thời gian cố định trong fixture. Đo riêng lúc khởi tạo và lúc cập nhật. Thử dữ liệu mới đến giữa chuyển động, kể cả khi đích của một ranh giới giữ nguyên. Kiểm hai cung kề nhau dùng cùng ranh giới và chú giải báo cùng số liệu với bản nguồn.

- Với vòng tiến độ, đo thời điểm đổi số và đổi màu riêng với góc cung. Tiêu đề có thể báo 100% ngay khi nhận dữ liệu trong lúc cung vẫn đang tiến tới đích. Ghi cách làm tròn và giới hạn phần trăm. Replay vượt mục tiêu, tụt lại giữa chuyển động và rời rồi mở lại tab. So cả cung giá trị và cung còn thiếu trong frame bắt đầu.

- Với đồ thị thời gian, đo miền trục, tick, tọa độ điểm và đáy vùng tô từ chart đang chạy. Thử dãy chỉ có một mẫu, toàn số 0, và một mẫu thiếu ở giữa. Giữ rõ mẫu thiếu khi nội suy. Trục theo thứ tự mẫu và trục theo thời gian tuyệt đối có thể cho hình dạng rất khác nhau dù dữ liệu giống nhau.

- Với tooltip biểu đồ, lấy mẫu hiển thị ở hai mép, giữa hai điểm, ở mẫu thiếu và khi rời vùng vẽ. Đo hộp sau khi throttle và transition đã ổn định để không ghi nhầm tọa độ cũ. Đo màu marker riêng vì thư viện có thể lấy từ palette khác với màu nét. Replay cùng tọa độ qua cây trợ năng và ảnh để kiểm cả nội dung, vị trí và cách đổi phía khi sát mép.

- Khi đồ thị đường xuất hiện dần, ghi riêng hình học đường, đáy vùng tô và clip của nhóm series ở mỗi mốc. Nếu điểm giữ nguyên nhưng clip mở rộng, dùng chung clip cho đường và vùng tô. Khi thêm mẫu, đo điểm mới có bắt đầu ngoài vùng vẽ hay không, cách ghép điểm cũ/mới và nguồn tọa độ khi đổi đích giữa chừng. Dùng số đo đó để chọn nội suy và test.

- Với các thẻ đặt cạnh nhau, đo track ngoài, padding trong, chiều cao stretch và min-content từng cột. Dùng ảnh cùng viewport và neo theo một heading hoặc thẻ. Để đối chiếu bố cục tĩnh, dừng chuyển động của chart sau khi feed mẫu rồi mới chụp. Đối chiếu trạng thái động bằng lượt capture riêng.

- Nếu stress của một lần đổi layout làm số khối sống tăng theo số khung, dựng riêng từng lớp layout 30 và 300 vòng rồi so `class_def`/`class_refs` trong MIR. Lớp lớn chứa các danh sách token có thể bị compiler bỏ mask thu hồi. Kiểm lại sau khi tách bộ đo khỏi phần bố cục, gồm phép đổi font/DPI và stress nhiều khung của màn hình thật. Nếu chuỗi động nằm trong list truyền vào constructor, đối chiếu literal inline với cùng list gán biến. Hai đường hạ MIR có thể có số khối sống khác nhau.

- Trên viewport hẹp có pane cuộn lồng nhau, đo clip ở viewport cha, padding di chuyển theo nội dung và mốc cuộn tối đa. Để kiểm khả năng tiếp cận, phát wheel hoặc thao tác kéo thật và đọc offset từng pane. `scrollIntoView` có thể cuộn cả ancestor đặt `overflow: hidden`, nên ảnh chụp theo cách đó có thể khác đường cuộn của người dùng.

- Với cử chỉ trên pane cuộn lồng, đo riêng ngưỡng nhận kéo, trục được giữ, offset sau khi nhả và hành vi chạm ngắn. Replay bắt đầu trên nhãn thụ động, nút bấm và ô có kéo riêng. Thử cả down/move/up chia nhiều frame và gộp một frame qua MCP. Dùng `begin_scroll(..., pan_axis=...)` cho pane DaoMaiUI cần nhận drag xuyên widget, rồi kiểm ảnh đứng yên và RAM khi lặp.

- Khi kiểm cả tab, chụp ở vị trí cuộn mặc định rồi chụp từng vùng ẩn ở trạng thái riêng. Nếu inspector giới hạn kích thước crop, chụp các dải cùng viewport và lưu manifest vị trí để xác nhận ảnh phủ kín. So sai số tổng và sai số từng pane để một phần rộng đồng màu không che lỗi ở toolbar hoặc form.

- Với hàng radio hay toolbar, lấy chiều rộng tối thiểu của chữ, khoảng cách giữa các mục và độ cao từng hàng sau khi xuống dòng. Ngưỡng chiều cao mặc định của layout native có thể chèn thêm chỗ trống dù nhãn vẽ đúng. Khi đo text bằng hàm trả list dòng, giữ kết quả vào biến rồi mới tính số dòng và lặp stress để kiểm thu hồi.
- Với banner có nút nằm trong đoạn văn, đo hộp nút và từng dòng chữ bằng `Range.getClientRects()`. Coi nút là một khối không tách từ trong dòng cuối. Nếu thiếu chỗ, đưa cả nút xuống dòng và lấy chiều cao dòng theo nút. So trường hợp nút đứng cùng phần cuối câu, xuống dòng riêng và bị cắt bởi viewport cha. Replay lỗi HTTP, thử lại và kiểm thao tác đã xác nhận trong lúc feed cũ còn hiện.
- Khi nút đổi thành nhãn đang gửi, đo lại chiều cao và vùng bấm vì icon có thể biến mất. Dùng fixture giữ phản hồi đủ lâu để kiểm `disabled`, focus và điều hướng trong lúc request còn mở. Đếm request tại máy chủ để bắt click trùng. Nếu stress tăng RAM, đo riêng dựng request, mở socket và đọc phản hồi trước khi sửa vòng vẽ.

### Mẫu replay cho chuyển động

| Lượt | Đo và kiểm | Ví dụ với hộp thoại |
| --- | --- | --- |
| Mở và đóng bình thường | Bắt đầu, giữa và kết thúc mỗi chiều | Tọa độ panel, alpha nền phủ, clip, focus |
| Đảo chiều và nhấn nhanh | Lấy khung ngay trước và sau khi đổi đích | Panel tiếp tục từ vị trí đang vẽ, focus về đúng nút mở |
| Đổi kích thước và giảm chuyển động | Dùng cùng fixture và thao tác tại hai cấu hình | Panel nằm trong viewport, nội dung cuối vẫn đọc được |
| Kết nối thật | Kiểm cả trong khi chờ và khi nhận kết quả | Nút busy ngăn thao tác lặp, lỗi hiện đúng vùng, dữ liệu mới làm UI cập nhật |

### Mẫu ghi cho từng widget

| ID hoặc selector | Parent và cạnh neo | Kích thước, spacing, màu, bo góc, font | Trạng thái và đường mở | Trigger, mốc animation | Event → API/model | Bằng chứng |
| --- | --- | --- | --- | --- | --- | --- |
| Tên ổn định trong dự án | Container, mép neo, breakpoint | Đính kèm JSON đo | Ban đầu, widget ẩn, lỗi | Duration/easing/keyframes | Tên handler, dữ liệu về UI | Ảnh web/native, cây trợ năng, replay |

Ví dụ bản ghi vị trí dùng trong dự án, với số minh họa cần thay bằng số đo của web đang chạy.

```yaml
id: inventory.import
location: Kho clone > nội dung > toolbar > Nhập
web: { selector: '#add-button', anchor: '.toolbar' }
native: { widget_id: inventory.import, primitive: button }
geometry:
  desktop: 'neo vào mép phải toolbar, cùng hàng bộ lọc'
  narrow: 'xuống hàng dưới bộ lọc, neo trái theo vùng nội dung'
  evidence: [desktop-ready.json, narrow-ready.json]
style: { radius_source: '--radius-sm', background_source: '--accent' }
states: [idle, hover, focus, pressed, disabled, busy]
opens: inventory.import-dialog
motion:
  trigger: 'bấm Nhập hoặc kích hoạt bằng bàn phím'
  evidence: [dialog-enter.json, dialog-exit.json]
  sample_ms: [0, 90, 180]
replay: [open, escape, reopen, submit-error, submit-success]
```

Khi đã có contract, port theo họ widget như nút, form, bảng, modal và toast. Dùng một primitive cho các biến thể cùng họ, sau đó chạy replay theo từng tab. Cách này giảm việc đo lại màu, font và khoảng cách ở mỗi màn hình.
