# R09 · Quyết định giữ mô hình cục bộ

Trên 10 seed mới 610001–610010, mỗi lần giữ ngoài một trong 12 kho, kết quả cá nhân hóa chưa vượt học tại chỗ. Mỗi đích chạy 20 ca đầu (160 giờ), 30 xe, sự cố 10% và đơn gấp ×2. Có 480 dòng đích. Mỗi seed gộp 12 đích rồi kiểm định ghép cặp. Không coi 120 phép quay là 120 mẫu độc lập.

| Mốc | Chi phí mốc trung bình | Điểm tiết kiệm của cá nhân hóa | p Holm | Kho thiệt nhất | Cặp tăng tồn |
|---|---:|---:|---:|---|---:|
| Học tại chỗ | 613.514,67 | +180,13 | 0,7335 | cold-sme-2, −3.727,11 | 16 |
| Học trước và tinh chỉnh | 614.059,89 | +725,35 | 0,6308 | cold-sme-1, −1.152,01 | 12 |
| FedAvg | 632.236,61 | +18.902,07 | 1,35 × 10⁻⁷ | cold-sme-2, −4.805,00 | 3 |

Cá nhân hóa đạt 613.334,54 ± 19.032,52 điểm. So với local, CI 95% của tiết kiệm là [−816,72 đến 1.079,48], 5 seed thắng, 5 thua. Có 5 kho chi phí tăng và 15/36 tổ hợp kho–khách giảm OTIF. Kết quả tốt hơn FedAvg trung bình vẫn bị phủ quyết ở kho yếu nhất.

## Thiết kế

Mỗi kho đích nhận 128 byte tham số mỗi hai giờ trong 80 vòng, tổng 10.240 byte tải hữu ích. 11 kho còn lại mỗi kho gửi 160 và nhận 128 byte mỗi vòng. Kho đích chỉ học tại chỗ và nhận mô hình. Các đặc trưng chung gồm bốn tổ hợp giờ cao điểm và lối hẹp. Ước lượng cục bộ điều chỉnh thời gian, phương sai, xác suất và thời gian chờ. FedAvg lấy trung bình theo lượng quan sát có trọng số. Cá nhân hóa phối 75% tại chỗ, 25% liên kho và kiểm tra tổn thất trên phần quan sát tách riêng. Không có máy chủ xuyên kho thật. Chưa đo bảo mật đường truyền hay tính riêng tư.

Nhánh học trước lấy trung bình 11 miền khác từ bộ riêng 330001–330010, rồi tinh chỉnh tại đích. Điểm chi phí gồm 0,00005 mỗi nhãn học và 0,000001 mỗi byte mô hình, cộng phần học nguồn phân bổ ở nhánh tinh chỉnh. Mô hình cá nhân hóa bị veto trung bình 64,95/80 vòng. Trường seconds đo thời gian máy xử lý cả nhóm, có lần được ghi lặp trên nhiều đích. Không cộng dồn thành giờ lao động. Thời gian triển khai tại cơ sở, quản trị, hạ tầng và đơn giá thực chưa đo. Đã có căn cứ giữ local ngay cả trước khi tính các khoản này.

[480 kết quả](transfer.csv) · [Kiểm định](commissioning.json) · [Mã thí nghiệm](../../../experiments/study/transfer.py) · [Báo cáo](index.html)
