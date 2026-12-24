# COSH · Discord và n8n trên Windows

Mẫu ngoại tuyến. Tách thông tin đăng nhập khỏi Git và dữ liệu nghiên cứu. Chỉ dùng token mới, cấp quyền tối thiểu.

[Workflow n8n, sơ đồ, expression, code và prompt](n8n/README.md) · [Kết quả xác minh](verification.md)

## 1. Cấu hình Discord Developer Portal

Tạo Application tại [Developer Portal](https://discord.com/developers/applications). Trong Bot, dùng Reset Token nếu token từng xuất hiện trong tin nhắn. Tạo lại webhook đã chia sẻ nếu muốn nhận cảnh báo. Không đưa các giá trị này vào chat hay JSON. Chọn Guild Install, scopes `bot` và `applications.commands`. Cấp View Channel, Send Messages, Embed Links và Send Messages in Threads nếu cần. Không cần Administrator. Trong Developer Mode của Discord, dùng Copy ID cho server, kênh và người duyệt.

Chế độ slash mặc định chỉ yêu cầu Guilds. Bật Message Content Intent trong Portal và `ENABLE_MENTIONS=true` khi muốn đọc tin nhắn dạng @bot. Bot khi đó yêu cầu thêm Guild Messages và Message Content. Không cần Members hay Presence. Xem [Gateway Intents](https://docs.discord.com/developers/events/gateway) và [API tương tác của discord.py](https://discordpy.readthedocs.io/en/stable/interactions/api.html).

## 2. Cấu hình cục bộ và thư viện

Từ thư mục modern-warehouse-robot-pathfinding, dùng PowerShell 7. [.env.example](.env.example) là mẫu trống. Thư mục dự án đã bỏ qua .env và SQLite khi dùng Git. Chỉ chạy --init trên máy mới. Lệnh không ghi đè cấu hình đã tồn tại.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r automation/requirements.txt
# Chỉ trên máy mới
# .\.venv\Scripts\python.exe -m automation.configure --init GUILD_ID CHANNEL_ID USER_ID
.\.venv\Scripts\python.exe -m automation.configure
```

Lệnh cuối nhập kín bot token mới khi cần kết nối thật. Tệp .env là văn bản cục bộ, giới hạn quyền đọc cho tài khoản vận hành. Khi cần tách kênh duyệt và kênh báo cáo, thêm cả hai ID vào ALLOWED_CHANNEL_IDS, phân tách bằng dấu phẩy. REVIEW_CHANNEL_ID nhận bản nháp. LOG_CHANNEL_ID nhận lỗi và báo cáo đã duyệt mặc định. DISCORD_WEBHOOK_URL nếu được đặt sẽ thay đích báo cáo đã duyệt. Không cần đặt cho thử nghiệm cục bộ.

Dùng n8n 2.50.19 và Node 24 trong môi trường riêng, sau đó nhập hai mẫu theo [hướng dẫn](n8n/README.md). Đặt ID workflow và webhook riêng cho từng môi trường. Để tắt kết nối mạng, giữ workflow ở trạng thái inactive và dùng fixture tại máy.

Trước khi bật webhook thật, gán Header Auth X-COSH-Key tại Webhook theo N8N_KEY và tại Discord_HITL theo BRIDGE_KEY. Các credential LLM, Discord Webhook và quyền đọc execution n8n được liệt kê trong hướng dẫn. Không dùng chung khóa. Nhánh thử nghiệm không yêu cầu các credential này.

## 3. Kết nối Agent và phê duyệt

[bot.py](bot.py) quản lý Discord và HTTP trên loopback. [agent.py](agent.py) cung cấp `call_agent(prompt, session_id)`. [control.py](control.py) kiểm tra quyền, tách Markdown và ghi biên nhận. Chạy mô phỏng bằng môi trường Python COSH hiện có, dùng tên log mới nếu đã tồn tại, đặt JOURNAL_PATH tương ứng trong .env. Chỉ chạy bot khi đã cấu hình.

```powershell
python -B -m src.orchestration --output ca01.jsonl
.\.venv\Scripts\python.exe -B -m automation.bot
```

Lệnh report lấy lần audit hoàn tất gần nhất, chỉ gửi các số đo cho phép tới n8n. Bot không nhận Python hay câu lệnh shell tùy ý. n8n tạo báo cáo nháp, kiểm tra rồi gửi batch đạt về /review. Bot xác minh khóa, điểm, quyết định và dữ liệu trước khi hiển thị nội dung, đích nhận, mã kiểm tra và hai nút. Approve chỉ cho phát hành đúng bản nháp một lần. Reject hoặc hết hạn không gửi. Việc nhận quyền diễn ra nguyên tử trong SQLite theo execution, hash, tin gốc và thời hạn. Nếu giao tin có kết quả không rõ, kiểm tra biên nhận trước khi tạo yêu cầu mới. Không tự phát lại. Khi khởi động lại, view cũ không có hiệu lực. Dữ liệu chat tách theo ID kênh hoặc thread, giữ 10 lượt trong RAM.

## 4. Kiểm tra nhanh

```powershell
.\.venv\Scripts\python.exe -B -m unittest -v automation.test_bot
node automation/n8n/check.mjs
node automation/n8n/check.mjs
```

| Thử trong server đã cho phép | Quan sát mong đợi |
|---|---|
| /cosh prompt:ping | Phản hồi riêng. Chờ ít nhất 3 giây trước lệnh kế tiếp |
| /cosh prompt:status | Báo cáo JSON của ca đã đóng |
| /cosh prompt:chunks | Nhiều đoạn không vượt 2.000 ký tự và giữ khối code |
| /cosh prompt:history | Lịch sử riêng từng kênh. Thread cần thêm chính ID thread vào danh sách |
| /cosh prompt:report | Chỉ khi đã bật workflow và chấp nhận chuyển số liệu tới nhà cung cấp LLM. Kiểm tra Reject, chờ quá hạn rồi thử Approve trên bản mới |
| Sai server, sai người, sai kênh, bot khác hoặc tin nhắn cũ | Không xử lý lệnh hoặc cấp quyền |
| Đổi credential chỉ trong môi trường thử để gây lỗi | Sau khi hết retry, workflow lỗi tự động ghi tên node và các trường đầu vào được phép. Không dùng khóa thật cho phép thử này |

## Kiểm chính sách ngoại tuyến

Chạy `npm ci --prefix automation/sandbox --ignore-scripts --no-audit --no-fund` rồi `node automation/sandbox/policy.cjs` trong môi trường không có khóa. Bộ đọc snyk-policy chỉ kiểm tệp quy tắc, không gọi dịch vụ đám mây. Các tiện ích gắn với đường dẫn máy chủ và thông tin ghép bot được giữ ngoài bản công khai.
