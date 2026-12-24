# R04 · Tập phương án trước khi tính chi phí

**PASS kỹ thuật.** [Danh mục và lý do loại](options.jsonl) lấy từ hàm catalogue trong [bộ kiểm thử](../../../../tests/test_recovery_options.py). Snapshot gồm hai xe có lệnh, một đơn gấp đang chờ và một chuyến có lịch bù. So sánh cùng trạng thái, thay từng điều kiện.

| Đối chứng | Phương án qua bộ lọc |
|---|---:|
| Có kết nối dự phòng | 60 |
| Bỏ kết nối dự phòng | 16 |
| Chặn nút giao chính | 24 |
| Dừng khẩn | 0 |
| Hết ngân sách ngay từ đầu | 1, giữ nguyên |

**Phản biện.** Đếm ứng viên không chứng minh hiệu quả. Chỉ mở tuyến vòng khi sơ đồ khai báo, kiểm tra lại vị trí theo từng bước ở Zone. Loại cả phương án hai xe nếu một xe vi phạm. Cấm nhả tải và cấm dời khi chưa có quyền hoặc mất WAN. Củng cố ca khóa bằng một đơn tranh đúng lối. Snapshot trước và sau liệt kê giống nhau.

Sau rà soát, cấm thay thế ngầm đơn có điều khoản bù. Bốn kiểm thử R04 đạt cùng R03 và R02. R05 dùng cùng tập khả thi cho các thước đo và phải hạch toán đơn tồn.
