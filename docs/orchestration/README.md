# Điều phối hai tầng cho đội xe nâng COSH

[R07 v3 và R08–R10](study/README.md) đã kiểm chứng trong mô phỏng. Giữ B1 và học tại chỗ. [Báo cáo 51.840 lượt](study/index.html) · [R12 chờ dữ liệu thực địa](study/pilot_review.md).

Với hợp đồng, `--pricing pallet` là mốc mặc định. Dùng `frontier` cho B3 v3, `shipment` cho B3 ban đầu, `guarded` để khảo sát bảo vệ từng khách, `legacy` để đối chiếu đấu giá cũ. Cờ `--bypass` thêm một đường vòng. Mọi nhánh dùng sổ thanh toán theo hợp đồng. Khi chưa có hợp đồng, bộ đấu giá cũ vẫn phục vụ các ca hồi quy. Thử nghiệm ghép cặp có bộ sinh dịch vụ cửa riêng trong `experiments/paired_shipments.py`. CLI đọc xác nhận `loaded` từ trace.

[Khởi động theo case, học qua từng cửa sổ và roadmap cho loop](CASE_ROADMAP.md) · [Hàng đợi công việc JSON](case_backlog.json)

[Xem ca mẫu ngoại tuyến](demo.html) · [Kết quả kiểm tra](PROGRESS.md) · [Mã nguồn](../../src/orchestration)

Đây là mô phỏng nghiên cứu ba xe, ba lối và một cửa xuất. Dùng lại `src.simulation.fleet.reserve_moves` để tránh trùng ô và đổi chỗ đối đầu. Đồ thị rút gọn có bãi riêng, điểm chờ, nút giao, lối lấy hàng, lối ra và cửa xuất. Không thay đổi mô hình 5AC, không dùng mana làm kWh, không suy ra chi phí tiền thật. Thông số đều là giả định mô phỏng.

## Chạy từ thư mục modern-warehouse-robot-pathfinding

Dùng Python 3.10 trở lên với numpy, scipy, cryptography và pytest. Môi trường mới có thể cài bằng `python -m pip install -e ".[orchestration]" pytest`.

```powershell
python -B -m src.orchestration --output ca01.jsonl
python -B -m src.orchestration.report ca01.jsonl ca01.html
python -B -m pytest -q tests/test_orchestration.py tests/test_orchestration_stream.py
```

Lệnh đầu chạy nhanh 15 phút giả lập, coi cuối ví dụ là cuối ca và ghép với một kho mô phỏng thứ hai. Trình tạo HTML dùng cho nhật ký ví dụ có đủ stress và FL. Đặt tên nhật ký mới mỗi lần chạy vì dịch vụ từ chối ghi đè. Có thể phát lại đầu vào của một ca bằng `python -B -m src.orchestration --trace ca01.jsonl --seconds 900 --output replay01.jsonl`. Lệnh này dùng lại các sự kiện ngoại sinh. Kho thứ hai chỉ tự sinh trong ví dụ mặc định. Với dữ liệu riêng, mỗi `--peer site.jsonl` đưa thêm nhật ký mô phỏng một kho khác vào bài thử FL cục bộ.

### Đồng hồ thực

```powershell
python -B -m src.orchestration --live --trace ca01.jsonl --seconds 60 --output phut01.jsonl
python -B -m src.orchestration --live --output ca02.jsonl
```

Dòng thứ hai chạy đến Ctrl+C. Có thể đưa một sự kiện JSON trên mỗi dòng stdin. Không có đầu vào thì xe chờ. Dùng trường `t` là số mili giây tuyệt đối, bội số 50 với tệp `--trace`. Với stdin, sự kiện áp dụng ở nhịp kế tiếp. Ví dụ sau có thể lưu thành tệp trace.

```jsonl
{"t":0,"topic":"supply","payload":{"docks":{"D1":930000},"tariff":1.1,"stock":{"COLD":4}}}
{"t":0,"topic":"order","payload":{"key":"P1","aisle":"COLD","due":35000,"penalty":45,"kg":700,"fork":"standard","dock":"D1","urgent":true}}
{"t":1200,"topic":"block","payload":{"cell":"cross","active":true}}
{"t":2000,"topic":"block","payload":{"cell":"cross","active":false}}
{"t":3500,"topic":"sensor","payload":{"truck":"A","unstable":true}}
{"t":4000,"topic":"sensor","payload":{"truck":"A","unstable":false}}
{"t":4200,"topic":"network","payload":{"online":false}}
{"t":8000,"topic":"network","payload":{"online":true}}
{"t":9000,"topic":"emergency","payload":{"active":true}}
{"t":9500,"topic":"emergency","payload":{"active":false}}
```

Các lối là `COLD`, `VNA`, `DRY`. Xe B có thêm càng `long`. Hạn giao là mốc sớm hơn giữa giờ đóng dock và `due`. Phạt mỗi phút trễ theo `penalty`. Tín hiệu cảm biến hỗ trợ `obstacle`, `unstable`, `fault`, `reverse_clear`. `network` có thể mang `lease_ms` khi online. Nếu không nhận gia hạn, xe chuyển cục bộ khi hết hạn. Mặc định giả lập kết nối ổn định tới khi có tín hiệu mất mạng.

## Ranh giới quyết định

| Thành phần | Nhịp | Hành vi |
|---|---|---|
| Edge từng xe | 50 ms, heartbeat 500 ms | Kiểm tra vật cản, ổn định, lỗi, tải và pin. Một bước đồ thị mỗi giây. Ghi nhận vượt dự toán năng lượng 20% hoặc trễ kế hoạch trên 1 giây. |
| Zone và Dispatcher | Sự kiện hoặc 2 giây | Giữ độc quyền từng lối đến khi về bãi, phân xử nút giao với bộ giải COSH. Đấu giá đồng thời trên các tổ hợp xe và lối khả thi. |
| Bridge | Sự kiện hoặc 10 phút | Đọc giờ dock, tồn khả dụng và biểu giá. Tăng trọng số khi khẩn, gần hạn hoặc có dự phòng. Sạc tuần tự khi pin dưới 22% hoặc giá dưới 0,7 và còn dưới 65% ngoài cao điểm. |
| FL | 8 giờ hoặc hết ví dụ | Học hệ số tiêu hao kho lạnh bằng bình phương tối thiểu, FedAvg theo số mẫu, cá nhân hóa 75% cục bộ. |
| Watchdog | 500 ms | Xét xe cùng chờ vào nút giao ít nhất 5 giây. Chọn xe giá trị trì hoãn thấp nhất. Zone kiểm tra lại quyền lùi và bãi trước khi nhường. |
| Critic và Policy Gate | 15 phút | Đánh giá nhật ký, replay, kiểm tra ba cặp xe hỏng, thử khu lạnh và quyết định hoàn tác. |

Hàm mục tiêu tức thời tối đa hóa tổng chi phí trì hoãn một phút tránh được trừ năng lượng, hao pin và tắc nghẽn. Mỗi xe giữ giá tốt nhất cho từng lối. Loại trước việc sai càng, quá tải, thiếu hàng hoặc có nguy cơ chạm mức dự phòng 15%. Chỉ thu hồi trước nút giao nếu lợi ích sau trừ chi phí lãng phí vượt 15% phần lãng phí, rồi giữ lệnh ít nhất một chu kỳ. Không tối ưu toàn bộ lịch nhiều ca.

Mất mạng sẽ dừng cấp việc, trả việc chưa lấy về hàng đợi, giữ khóa cho xe đang chở và cho phép về bãi nếu đường thông. Khi mất an toàn, xe giữ vị trí. Xe hỏng đang mang hàng cần sự kiện phục hồi. Watchdog không cưỡng bức lùi qua vật cản. Lối bị chặn có thể đổi thứ tự phục vụ, đồ thị không mô tả mọi đường vòng vật lý.

## Kiểm toán và học liên kết

Bus trong tiến trình dùng callback và bản sao sự kiện. Tệp JSONL ghi theo số thứ tự trên luồng riêng. Bộ đệm giữ 50.000 sự kiện gần nhất và tối đa 50.000 bản ghi hoàn tất cho FL. Cửa sổ thiếu log bị bỏ qua. Watchdog có luồng riêng ở chế độ live. Hai tiến trình nền nhận bản sao dữ liệu cho Critic và FL. Khi chạy nhanh, trình mô phỏng đợi kết quả tại biên cửa sổ để tái lập quyết định.

Bốn nhóm phiếu gồm suy hao pin hoặc tăng chi phí, lệch miền FL, tổn thất khi hỏng hai xe và bất ổn điều phối. Giá trị thiệt hại là ước lượng theo thước đo của từng phiếu. Sai số FL dùng đơn vị năng lượng. Hệ số liên kho đi qua gói Fernet chỉ gồm số mẫu và hệ số. Đây là mô phỏng nhiều kho trong cùng máy với khóa tạm, chưa cung cấp bảo mật liên kho, quyền riêng tư vi sai hoặc máy chủ tổng hợp độc lập.

Critic nhận bản sao, không được gửi lệnh hủy hoặc điều khiển phanh. Gate chỉ nhận `theta`, `wear`, `sla`, `cold`, `congestion`. Cấu hình được giới hạn ±10% trước replay. Điểm cuối cửa sổ cộng 12 đơn vị mỗi đơn tồn và phạt ước tính nếu phải chờ thêm một phút. So sánh trên cùng dòng đầu vào, kể cả sự cố giả lập 15 phút trước dock. Nếu không có mốc dock thích hợp, thử lỗi từ đầu cửa sổ.

Yêu cầu tái lập chính xác số đo gốc, tối thiểu ba lần giao, tiết kiệm trên 3%, không thêm đơn tồn hoặc phạt SLA trong từng kịch bản, không có vi phạm mô phỏng và không bị veto. Canary chỉ dùng cho lần đấu giá mới ở khu lạnh. Sau 15 phút so sánh với chính sách cũ trên cùng đầu vào. Thiếu ba chuyến canary, chi phí tăng, vi phạm hoặc SLA xấu đi đều dẫn đến hoàn tác. Hết 30 phút chưa có kết luận thì tự hoàn tác. Mỗi lần khởi động bắt đầu từ cấu hình mặc định.

## Phạm vi sử dụng

Dịch vụ chỉ kiểm tra logic trong mô phỏng Python. Nhịp thời gian là mục tiêu lập lịch, chưa có bảo đảm thời gian thực cứng. Các tín hiệu đã được rút gọn thành trạng thái logic. Chưa tích hợp LiDAR, PLC, WMS/ERP/YMS, bộ truyền động, broker liên máy, xác thực nguồn sự kiện, lưu trạng thái qua sự cố máy hoặc xoay vòng nhật ký dài hạn. Không kết nối chương trình này với xe thật.
