# R12 · Phiếu chuẩn bị đối chiếu chỉ đọc

**Chưa chạy pilot.** Có đủ dữ liệu để kiểm thử phần mềm bằng mô phỏng và chuẩn bị thu thập bằng chứng thực địa. Chưa có sổ giá được xác nhận, log vận hành ghép cặp hoặc biên bản chủ kho. B1 và mô hình tại chỗ là đối chứng. Giữ nguyên cổng vận hành.

| Điều kiện trước thử nghiệm | Tình trạng |
|---|---|
| Mã và bằng chứng có thể đối chiếu lại | [R07–R10](README.md), gồm cả kết quả bất lợi |
| Kết nối chỉ đọc | Chưa có nguồn WMS hoặc thiết bị được xác nhận |
| Đối chiếu nghiệp vụ | Cần tần suất đặt đơn, bố trí lối, thời gian bốc dỡ, pin, sạc và sự cố theo ca thực |
| Quy đổi tiền | Cần chủ kho xác nhận đơn giá, phí SLA theo chuyến, chi phí đổi lệnh, nhân công và quản trị |
| Quyết định áp dụng | Đóng. Đánh giá bảo vệ và kiểm chứng tại cơ sở là quy trình riêng |

## Biểu mẫu tối thiểu cho lần đối chiếu

Mỗi bản ghi cần mã kho và ca giả danh, múi giờ, thời điểm quan sát, mã lệnh, mã chuyến, nhóm SLA, hạn, ACK, trạng thái tồn, tài nguyên bị giữ, nguồn tín hiệu, mã chính sách và chi phí. Tách thời điểm phát sinh khỏi thời điểm nhận. Chỉ dùng thông tin đã đến trước quyết định. Không ghi tên cá nhân, token hoặc định danh khách thật.

Ghép gợi ý với hành động hiện hữu tại cùng ảnh chụp kho. Khóa trước khoảng đánh giá và ca dự phòng. Tính theo ca, so tồn từng cặp, OTIF từng nhóm, chi phí sau phí vận hành, thời gian người xử lý, p99, timeout và ba kịch bản hai xe hỏng. Không hạch toán lợi ích giả định thành tiết kiệm thật.

Khi thiếu tín hiệu, có vi phạm, tăng tồn, xấu SLA hoặc lợi ích không vượt 3%, dừng đề xuất và giữ bản cũ. Không mở quyền ghi hay nối cơ cấu chấp hành. Nếu sau này đủ điều kiện theo quy trình cơ sở, cổng canary vẫn giới hạn ±10% mỗi bước, ±25% tích lũy và hoàn tác khi xấu đi. R11 tùy chọn chờ chuỗi ETA, nhu cầu và chiếm lối đồng bộ.
