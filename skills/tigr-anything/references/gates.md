# Test và gate chi tiết

Chi tiết của mục 5 trong [SKILL.md](../SKILL.md).

- Chạy gate đúng target: Windows, Linux, Android, Web.
- UI debug: build → inspect → screenshot → replay → stress.
- Port từ HTML/CSS sang DaoMaiUI: dùng [quy trình Web → DaoMaiUI](../framework-to-daomaiui/references/web-to-daomaiui.md) để đo bản web đang chạy, hoàn thiện từng tab và kiểm tra cả widget ẩn, API thật, resize và RAM.
- Trước khi vẽ widget, dùng [bảng thông số và script thu từ DevTools](../framework-to-daomaiui/references/web-widget-contract.md). Lưu tên widget theo tab và vùng cha, giá trị CSS cùng nguồn token, cạnh neo, breakpoint, trạng thái ẩn và mốc animation. Đo một mẫu cho mỗi họ rồi dùng lại style và primitive cho các tab.
- Khi một tab có nhiều widget, dùng [trình tự đo nhanh và phiếu vị trí](../framework-to-daomaiui/references/web-widget-contract.md#quy-trình-nhanh-cho-một-tab). Ưu tiên dựng khung/track và kiểm một mẫu hoàn chỉnh trước, sau đó áp cho các widget cùng biến thể. Dùng bộ lấy mẫu animation theo thời gian cố định để đo các hiệu ứng ngắn.
- Trước khi bàn giao mỗi tab, dùng [bảng rà soát theo tab](../framework-to-daomaiui/references/web-widget-contract.md#bàn-giao-một-tab-để-người-sau-có-thể-port-ngay). Ghi riêng vị trí trong trang và sai số crop, các bước mở widget ẩn, kết nối API, hiệu ứng mở/đóng và các mục còn thiếu bằng chứng. Với chữ chồng nhau hoặc xuống dòng sai, bật `textRects` cho từng nhãn cần đo rồi đối chiếu ảnh.
- Khi widget đủ rect nhưng nút không bấm được, lấy mẫu hit ở tâm và mép, rồi đo `clientHeight`, `min-height` và clip của các pane cha. Replay cuộn và click thật trước khi kết luận nút đã port xong.
- Trong bộ replay chạy nhiều màn hình cùng tiến trình, tái sử dụng font face đã nạp khi tạo `Ui` mới. Registry font là tài nguyên toàn tiến trình có giới hạn. Nếu một ca chạy riêng tải font được còn bộ đầy đủ trả handle 0, đếm số lần đăng ký lại cùng font trước khi sửa layout.
- Khi đo RAM thực của Windows, chạy thêm `--mem-stats` mà không bật `--mem-debug` và lấy working set theo thời gian. `--mem-debug` của runtime native giữ các block đã free trong quarantine để phát hiện use-after-free, nên working set đo ở chế độ đó có thể tăng dù `live` giữ nguyên.
- Nếu dict tạm làm `live` tăng theo khung, so hai ca Tigr độc lập chỉ khác kiểu giá trị với `--mem-stats` và `--emit-mir`. Trên 0.2.36 và một bản làm việc 0.2.37, `dict[str, bool]` thiếu lệnh thu hồi dict ở cuối hàm trong khi `dict[str, int]` có `release`. Với bảng UI cần tra chỉ số theo khóa, dùng ánh xạ chỉ số và chạy lại stress. Kiểm tra lại ca bool bằng đúng executable trước khi kết luận hồi quy compiler đã được vá.
- UI test source lives under the project root `test/<feature>/`; do not scatter UI test `.tg` files under `app/`, `src/`, or feature implementation directories. Keep one feature/action per subdirectory and put dumps, screenshots, logs and temporary binaries under ignored `work/`.
- Run each UI case with `daomai run` from its `.tg` entrypoint. A UI case must launch or attach to the real app, perform the requested click/touch/key action, then collect a bounded UI tree/accessibility dump and screenshot before asserting the result.
- Prefer the DaomaiUI inspector MCP for native tree/screenshot evidence. Use `ui.click`/scenario only when the connected inspector exposes interaction; otherwise drive the native window through the real input harness and record that limitation instead of claiming MCP click coverage.
- Store the exact executable path/hash, compiler/module commit, test command and dump paths in the test result; never treat a static import check as a UI runtime test.
- Production: build không debug → smoke → scan.
- Ghi command, version, artifact, checksum, kết quả.
- Không gọi structural check là runtime test.

