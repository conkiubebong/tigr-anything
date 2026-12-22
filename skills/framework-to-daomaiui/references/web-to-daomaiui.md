# Port Web sang DaoMaiUI native

Xem [bảng thông số widget và checklist](web-widget-contract.md) để lấy nhanh hình học, màu sắc, bo góc, font, trạng thái, vị trí và animation từ DOM/CSS.
Mở [bảng rà soát theo tab](web-widget-contract.md#bàn-giao-một-tab-để-người-sau-có-thể-port-ngay) khi ghi vị trí, bàn giao hoặc kiểm những trạng thái dễ sót.

## Dựng mốc đối chiếu một lần

1. Chốt revision nguồn, DaoMai, DaoMaiUI và runtime. Chạy web gốc với fixture loopback có schema thật và dữ liệu cố định. Ổn định thời gian, trạng thái kết nối, font đã tải, animation và vị trí cuộn trước khi chụp.
2. Đo từ DOM bằng `getBoundingClientRect()` và `getComputedStyle()`. Ghi viewport nội dung, DPI/DPR, font family/weight/size/line-height, kích thước, khoảng cách, màu và clipping. Chụp cửa sổ desktop, gần breakpoint và kích thước nhỏ nhất app hỗ trợ. Dùng cùng vùng nội dung và fixture trên native.
3. Tạo danh sách tab theo thứ tự điều hướng. Với mỗi tab, liệt kê widget hiện sẵn và widget chỉ xuất hiện khi mở menu, modal, chọn hàng, nhập chữ, cuộn hoặc đổi kích thước. Ghi sự kiện và nguồn dữ liệu của từng widget.

## Hoàn thiện từng tab

- Để giảm thời gian, dùng một manifest selector cho mỗi tab kèm các trạng thái cần mở. Thu thông số cả toolbar, nút, icon, nhãn, hàng bảng và popup theo từng trạng thái trong một lượt. Port trước một mẫu hoàn chỉnh cho mỗi họ widget và tái sử dụng style, primitive và replay chung. Ghi biến thể riêng ở nơi khác CSS, vị trí hoặc hành vi.
- Dùng token web đã đo trong DSS hoặc theme dùng chung. Tra `MODULE_MAP.md` và source DaoMaiUI trước khi viết primitive. Chuyển flex/grid sang các track, khoảng cách, min-size và wrap tương đương. Đo kích thước theo vùng khả dụng mỗi frame khi resize.
- Với topbar có title, breadcrumb và nhiều nút, chụp thêm một bề rộng trung gian và kiểm từng nút thực sự nằm trong viewport. Đo tổng chiều rộng nhóm thao tác, từ rộng nhất của title và chỗ tối thiểu cho breadcrumb để chọn lúc thu gọn ô tìm kiếm. Nếu Web để nút tràn ra ngoài khung, ghi vị trí tràn và kiểm quyết định bố trí native bằng ảnh cùng replay. Giữ số đo lệch pixel của toàn topbar trong biên bản.
- Dùng cùng nội dung, font và icon có quyền phân phối. Material Symbols dùng tên icon hoặc mã ký tự đúng với font đã nạp. Nếu sidebar hiện chữ như `settings` đè lên nhãn, kiểm tra font/ligature hoặc codepoint và vùng riêng của icon trước khi thay cỡ chữ.
- Nối từ input thật qua handler đến API và model. Replay trạng thái rỗng, có dữ liệu, tải, lỗi, quyền hạn và kết nối lại nếu áp dụng. Khi fixture kiểm API, xác nhận route, payload, phản hồi, cập nhật model và widget. API production phải lấy dữ liệu từ cùng backend mà giao diện dùng.
- Với list, bảng và log, phân biệt vùng cuộn của trang và vùng cuộn bên trong. Đo header/hàng, điểm cắt, cột bị khuất và hàng cuối. Kiểm tra popup vượt mép, thao tác bàn phím/Escape, resize hai chiều trên cùng cửa sổ và giữ đúng filter hoặc bản nháp.
- Với danh sách có line-height phân số, giữ phần lẻ khi tính vị trí hàng kế tiếp. Làm tròn từng hàng riêng có thể làm đường kẻ lệch dần. So toạ độ đường kẻ từ đầu đến cuối vùng có dữ liệu, đồng thời chụp riêng phần nút ngoài mép phải và chân bảng nếu ảnh mặc định chỉ lấy vùng bên trái.
- Với widget đo qua nhiều frame, chờ bố cục ổn định trước khi chụp. Chụp toàn cửa sổ để thấy lệch chrome chung, rồi so crop từng widget ở cùng tọa độ. Ghi mean/p95 và xem diff bằng mắt để phát hiện khoảng cách, chữ cắt hoặc nút mất. Bảng điểm theo từng viewport giữ được cả trường hợp desktop kém đi khi giao diện hẹp tốt hơn.

## Kiểm chứng tab và bản phát hành

- Probe công cụ MCP của đúng bản debug. Đọc cây inspect và accessibility, kiểm tên/role/bounds của widget. Nếu MCP có input, replay click, phím và cuộn. Với widget ẩn, mở bằng chính thao tác người dùng rồi kiểm cây mới. Nếu adapter thiếu thao tác, dùng harness input native và ghi rõ bằng chứng tương ứng.
- Chạy stress nhiều vòng trong cùng tiến trình với bộ nhớ đệm đã đầy và fixture cố định. Lấy mẫu theo cùng pha, ví dụ 100/1.000/10.000 lượt. So RSS/working set với `--mem-stats`/số khối sống khi thu hồi. Nếu tăng theo vòng, tách UI frame, API/model, parser và bridge; thử lại bằng ca Tigr tối thiểu trước khi quy lỗi cho compiler.
- Chạy production smoke từ artifact thật. Kiểm tra launch, các API chính, đóng cửa sổ và thu hồi tác vụ nền. Xác nhận MCP/inspector debug vắng mặt trong bản production. Chỉ đánh dấu parity khi ảnh, hành vi, dữ liệu và giới hạn RAM đều qua mức chấp nhận của dự án.

## Ghi bằng chứng và cập nhật bài học

Một mục trong `work/port-gaps.md` có thể dùng các cột **Tab/widget**, **Nguồn → native**, **Viewport và trạng thái**, **Ảnh/diff**, **Replay và API**, **RAM**, **Chênh lệch còn lại**. Giữ fixture và test với feature, giữ ảnh/log chạy thử trong vùng artifact của dự án.

Sau mỗi đợt port, hợp nhất bài học dùng lại vào đúng phần trên. Ghi triệu chứng nhìn thấy, phép đo phân biệt nguyên nhân, cách sửa và ca replay đã xác nhận. Giữ số liệu và chi tiết riêng của từng dự án trong dự án đó.
