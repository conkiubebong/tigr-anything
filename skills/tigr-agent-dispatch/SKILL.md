---
name: tigr-agent-dispatch
description: Tối ưu token và model khi dispatch nhiều agent trong dự án Tigr — chọn model đúng loại việc, viết prompt ngắn gọn, batch thay vì fan-out, format báo cáo tối giản.
---

# Dispatch agent tiết kiệm token

## Chọn model đúng việc

| Loại việc | Model |
|---|---|
| README, docs, format file, move file, update JSON | `haiku` |
| Fix layout, GitHub API, metadata | `haiku` |
| Module đơn giản (1 file, ít extern) | `sonnet` |
| Port phức tạp (nhiều file, extern API, test suite) | mặc định |
| Compiler, acceptance suite, benchmark | mặc định |

Truyền `model: "haiku"` hoặc `model: "sonnet"` vào Agent tool khi dispatch.

## Viết prompt tiết kiệm

- **Chỉ nói WHAT + constraint**, không nói HOW từng bước.
  - ❌ "Trước tiên đọc file X, sau đó kiểm tra Y, rồi nếu Z thì..."
  - ✅ "Fix layout tigr_aead: move .tg vào `aead/`, commit, push. Báo ✅/❌."
- Truyền dữ liệu nhỏ qua prompt thay vì để agent tự đọc file (giảm tool calls).
- Chỉ định output format ngay từ đầu: `Báo cáo: 1 dòng/module. Format: ✅/⚠️/❌ tên — lý do`

## Batch > fan-out cho cùng loại việc

- N module cùng cần 1 loại fix → **1 agent batch** thay vì N agent riêng.
- N agent song song chỉ dùng khi các module độc lập nhau **và** cần thời gian chạy song song thực sự (port code phức tạp khác nhau).
- Ví dụ: layout fix 15 module → 1 agent; port 15 module khác nhau → 15 agent.

## Format báo cáo tối giản cho agent

Agent không được:
- Giải thích lại yêu cầu.
- Liệt kê từng bước đã làm.
- Viết "Dưới đây là tóm tắt..." rồi lặp lại mọi thứ.
- In lại code đã viết trong báo cáo.

Agent chỉ được:
- Build pass + commit → 1 dòng: `✅ tigr_xxx committed (N tests pass)`
- Fail → 2 dòng: lý do ngắn + lệnh fix cần chạy.

## UI test ownership

- Agent port UI phải đặt case `.tg` trong `test/<feature>/`, không tạo test rải
  trong thư mục source. Mỗi agent sở hữu một feature folder và một focused case.
- Báo cáo phải kèm `daomai run` command, native build/hash, UI dump/screenshot
  path dưới `work/ui-tests/`, và phân biệt rõ inspector-only với real click/input.
- Agent chính review/import wiring rồi chạy lại case từ project root; không merge
  chỉ vì agent test một helper thuần hoặc dump cây mà chưa có hành động UI.
