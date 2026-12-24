# R10 · Ngắt sự cố và chống đổi lệnh có cải thiện SLA?

**Chưa có bằng chứng để kết luận cả hai cơ chế luôn cải thiện SLA.** Hysteresis giảm số lần thay lựa chọn trước lấy hàng trong 12/12 ô. Đồng thời, hệ đầy đủ có OTIF thấp hơn và chi phí cao hơn ở 11/12 ô với p hiệu chỉnh dưới 0,05. Chỉ số đổi lệnh ở đây đếm việc chọn khác đầu hàng FIFO. Không có xe đang chở bị ra lệnh quay đầu.

## OTIF thay đổi bao nhiêu khi bật từng cơ chế?

Mỗi số là chênh lệch điểm phần trăm, lấy hệ đầy đủ trừ nhánh loại bỏ cơ chế. Dấu dương có lợi cho hệ đầy đủ. Chữ đậm cho biết p Holm dưới 0,05.

| Xe | Cơ chế | Bình thường | 5% và ×1,5 | 10% và ×2 | 20% và ×3 |
|---:|---|---:|---:|---:|---:|
| 10 | Ngắt tức thời | 0 | **+0,100** | +0,035 | +0,170 |
| 30 | Ngắt tức thời | 0 | **−0,301** | **−0,555** | **−0,878** |
| 60 | Ngắt tức thời | 0 | **−1,015** | **−0,694** | **−0,099** |
| 10 | Chống đổi | **−2,447** | **−2,662** | **−2,824** | **−2,798** |
| 30 | Chống đổi | **−0,195** | **−0,174** | **−0,196** | **−0,162** |
| 60 | Chống đổi | **−0,101** | **−0,082** | **−0,063** | −0,023 |

Ở 10 xe và mức nặng nhất, ngưỡng chống đổi tránh trung bình 4.964 lượt chọn khác FIFO nhưng tăng 64.047 điểm chi phí. Ngắt tức thời có lợi ích OTIF rõ nhất về mặt kiểm định ở đội 10 xe, mức 5%, với CI 95% [0,043 đến 0,154] điểm phần trăm và p Holm 0,03685. Tại 20%, CI từng ô dương nhưng p Holm 0,163 sau điều chỉnh.

Nhánh chờ kiểm tra mỗi 120 giây trì hoãn giao việc mới khi xe gặp sự cố. Cách này có thể làm thay đổi hàng chờ tại cửa. Bài thử chưa tách tác động điều tiết tải khỏi tác động độ trễ thông báo. Giữ nguyên phản xạ và xử lý sự cố thực tế.

## Phương pháp

Đây là phân tích bổ sung trên dữ liệu đã khóa, không thêm seed. So trung bình đều của OTIF 12 kho trong mỗi seed. Bảng chính tính tổng chuyến đúng hạn chia tổng số chuyến đến hạn, nên có thể chênh nhẹ. Phân tích 30 hiệu ghép mỗi ô, 5.000 mẫu bootstrap theo seed, kiểm định t hai phía, hiệu chỉnh Holm chung cho 72 phép so sánh gồm chi phí, số lần đổi và OTIF. Khoảng tin cậy là khoảng riêng từng phép so sánh. Cột benefit_full của chi phí và số lần đổi dùng đối chứng trừ hệ đầy đủ.

[72 kết quả](stress.csv) · [Mã](../../../experiments/paired_stress.py) · [Báo cáo chính](../study/index.html)

Chạy lại bằng `python -X utf8 -B -m experiments.paired_stress` tại gốc Git.
