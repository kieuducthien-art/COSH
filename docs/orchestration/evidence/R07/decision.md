# R07 · Chi phí của ai giảm khi đổi cách tính?

**OPEN · Giữ B1.** Trên ba xe mô phỏng, bằng chứng chưa ủng hộ thay thước đo theo pallet bằng thước đo theo chuyến. Chưa cho phép qua chặng chứng minh. Không thay policy đã duyệt tại kho.

| Chỉ số trên các ca giữ ngoài | B1 gốc | B3 theo chuyến | B1 ngày mới | B3 có bảo vệ, ngày mới |
|---|---:|---:|---:|---:|
| Chi phí trung bình | 107,464 | 108,223 | 67,897 | 67,897 |
| Phần phạt SLA | 88,5 | 89,0 | 51,5 | 51,5 |
| Tồn cuối, pallet/ca | 0,600 | 0,617 | 0,317 | 0,317 |
| Đúng hạn và đủ hàng A | 50,0% | 63,3% | 76,7% | 76,7% |
| Đúng hạn và đủ hàng B | 91,7% | 76,7% | 91,7% | 91,7% |
| Số lần thu hồi/ca | 0,683 | 0,817 | 0,817 | 0,817 |
| Trung bình 5% ca đắt nhất | 385,098 | 385,098 | 321,311 | 321,311 |
| p99 bộ giải, ms | 182,82 | 183,15 | 177,31 | 185,78 |
| Vi phạm ghi nhận / hết ngân sách | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |

**Thử nghiệm chính.** [Giao thức](protocol.json) · [144 lượt](paired.csv) · [Kết quả](summary.json) · [Thời gian](latency.json). Mỗi ngày có ba ca ngắn 21 giây, bình thường, khóa VNA và hỏng xe. A cần hai pallet, B cần một, chung cửa D. B1 chia đều phí, B3 tính biểu phí theo tập pallet xác nhận. Cả hai thanh toán thực theo hợp đồng, cộng vận hành, đổi việc và 12 đơn vị cho mỗi pallet còn tồn. Cùng ngày, dữ liệu, mô hình thời gian cơ sở và ngân sách 500 ms. Lịch xếp hàng tại cửa phụ thuộc quyết định của từng nhánh. Đảo thứ tự chạy theo ngày. Bốn ngày phát triển không có lối vòng, 20 ngày giữ ngoài có lối vòng. Đây chỉ là một thay đổi đường đi, chưa kiểm ngoài kho.

**Phản biện.** Tiết kiệm B1 − B3 là −0,759 đơn vị mô phỏng/ca, khoảng 95% [−6,237, +3,020] khi lấy mẫu lại 5.000 lần theo ngày. Bình thường 0, khóa VNA −5,214 và hỏng xe +2,938. B3 rẻ hơn 2, bằng 51, đắt hơn 7 trong 60 cặp và tồn tăng ở một cặp. Ngày 71003 ca thường cùng giá 140,736 nhưng B mất OTIF. Chỉ nhìn tổng chi phí sẽ bỏ qua việc chuyển thiệt hại. Các nhóm biến cố là mô tả, chưa có kiểm định riêng.

**Thử lại một lần.** [Giao thức mới](sensitivity/protocol.json) · [144 lượt](sensitivity/paired.csv) · [Kết quả](sensitivity/summary.json) · [Thời gian](sensitivity/latency.json). Cột B3 lần này dùng `guarded`. Tại mỗi quyết định, tính B1 trên cùng các phương án và mẫu thời gian. Loại phương án làm tăng số chuyến lỡ của bất kỳ khách nào hoặc tồn dự báo so với B1 trên từng mẫu. Dùng ngày mới 81001–81020. Cả 60 cặp hòa về chi phí, chênh lệch và hai cận đều bằng 0. Điều này chưa chứng minh tương đương ngoài mẫu. Không gộp hai đợt, không quy chênh giá giữa hai tập ngày cho điều kiện bảo vệ.

**Vòng sau.** Giữ nguyên dữ liệu đã xem. Truy vết ca 71003 và các ca khóa lối để phân biệt sai số ETA, chân trời dự báo và xung đột dịch vụ. Trước khi thử ứng viên khác, chốt phân bố đơn có nhiều chuyến, biểu phí và lịch dock độc lập, ngày mới và cùng trần tính toán. Giữ R07 ở doing. Cần vượt các điều kiện dịch vụ và tồn của thử nghiệm chính trước khi mở R08 hoặc R10. Không suy rộng sang tiền thật, FL, đội xe lớn hay độ trễ phần cứng.
