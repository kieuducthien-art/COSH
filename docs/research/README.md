# COSH · Điều phối khi hàng đợi quá tải

**Quyết định HOLD.** Ứng viên giảm 40,73% chi phí so với đối chứng thời gian cũ trên 30 seed mới. Có 116 cặp tăng tồn và thời gian chờ dài nhất tăng từ 13,96 lên 25,07 giờ. Chưa cho phép học tiếp từ checkpoint này. Giữ B1 và học tại chỗ. Toàn bộ số liệu là kết quả mô phỏng.

[Trang tương tác](https://kieuducthien-art.github.io/COSH/) · [Chẩn đoán kỳ trước](diagnosis.md) · [Thiết kế khóa](../../experiments/renewal/design.json) · [Báo cáo máy](report.json) · [Bản kê băm](receipt.json)

## Đánh đổi quan trọng

| Chính sách | Điểm / kho trong 5 ngày | OTIF | Tồn pallet | Số lượt đổi | Chờ lâu nhất, giờ |
|---|---:|---:|---:|---:|---:|
| Ứng viên có FL | 369.606 | 84,64% | 38,36 | 5.149 | 25,07 |
| Học tại chỗ cùng luật mới | 369.503 | 84,64% | 38,46 | 5.147 | 25,09 |
| Thời gian, cùng danh sách mở rộng | 443.990 | 82,09% | 35,16 | 5.045 | 23,38 |
| Luật mới, chỉ tám chuyến đầu | 612.005 | 73,43% | 41,08 | 5.087 | 19,08 |
| Chỉ tối ưu thời gian kỳ trước | 623.573 | 72,94% | 41,03 | 3.570 | 13,96 |
| Hệ đầy đủ kỳ trước | 651.855 | 71,50% | 86,20 | 1.300 | 22,75 |

Chi phí, tồn và số lần thay lựa chọn trước khi lấy hàng là trung bình trên 4.320 lượt mỗi chính sách. OTIF tính trên tổng chuyến đến hạn. Chờ lâu nhất tính từ lúc phát hành tới khi bắt đầu phục vụ một pallet đã phân xe. Pallet chưa được phân vẫn tính tồn và chịu phí khi đến hạn.

Kỳ cũ thua cả 30 seed. Phạt trễ tăng 28.050 điểm, lớn hơn nhiều so với 565 điểm tiết kiệm nhờ ít đổi lựa chọn. Tám chuyến đầu có thể đều đã lỡ hạn. Khi đó, thay trọng số cho tám chuyến này vẫn bỏ qua đơn đến sau còn kịp giao. Đội 10 xe chiếm 96,7% phần chi phí tăng ròng. [Bảng phân rã kỳ cũ](diagnosis.csv).

Kỳ mới thắng đủ 30 seed so với cả hai đối chứng thời gian. Khi cả hai bên có cùng danh sách ứng viên, chi phí giảm **16,75%**, CI 95% của tiết kiệm từ 73.747 đến 75.035 điểm. Khi bỏ cửa sổ mới nhưng vẫn giữ cách định giá mới, chi phí tăng 242.399 điểm. Phần lớn lợi ích phụ thuộc vào việc nhìn thấy những chuyến còn kịp cứu. Các phép so sánh có tương tác nên không cộng các tỷ lệ này với nhau.

## Cơ chế và giới hạn

1. **Danh sách chuyến.** Luôn xét tối đa tám chuyến mở lâu nhất. Khi có hàng chờ, xét thêm tối đa tám bản ghi vừa phát hành, bỏ các chuyến đã phân xong và tránh trùng. Nếu chuyến đầu chờ quá hai giờ, cứ cách một cửa sổ 30 giây chỉ xét nhóm cũ. Đây chưa phải bảo đảm thời hạn tối đa.
2. **Kinh tế.** Tính thời gian đi, chờ lối và chờ cửa. Ước lượng chênh xác suất trễ nếu hoãn một lượt, thêm rủi ro mất cơ hội giao kịp trong hàng đợi dài, nhân giá hợp đồng và chia cho số pallet còn lại. Hệ số chờ lối và phơi nhiễm chi phí đều bằng 4. Đây là điểm xếp thứ tự. Sổ quyết toán giữ nguyên phí hợp đồng, giá vận hành, hao pin, phí tồn 12 điểm/pallet và phí học/truyền.
3. **Chống đổi lệnh.** So lợi ích với tỷ lệ hao phí đổi việc dự kiến. Hệ số từ 15% đến 18,75%, mỗi lần tăng tối đa 10%. Chỉ tăng khi thường xuyên đổi và hàng chờ ngắn. Khi tắt cơ chế này, chi phí tăng 4.318 điểm và số lượt đổi trung bình tăng từ 5.149 lên 5.261. So với đối chứng thời gian cũ, ứng viên vẫn đổi nhiều hơn.
4. **FL.** Giữ mức trung tâm tại từng kho. Học phần chênh giữa bốn tổ hợp giờ cao điểm và lối hẹp. Trọng số liên kho tối đa 25%, giảm theo số mẫu địa phương. Mỗi ô duyệt riêng trước khi kiểm tra toàn kho. Chỉ dùng các quan sát đã xác nhận. Bộ kiểm quy tắc vi phạm của mô hình tài nguyên không chứng nhận an toàn vật lý.

[Hàm lựa chọn và FL](../../experiments/renewal/policy.py) · [Lõi sự kiện](../../experiments/renewal/kernel.py) · [Chạy ghép cặp](../../experiments/renewal/run.py)

## Bằng chứng xác nhận

Hai seed phát triển 920501 và 920502 chỉ dùng thăm dò. Đã khóa bộ sinh, hai lõi, chính sách, nhánh đối chứng và khoảng seed trước lần chạy 740001–740030. Mã tổng hợp, bộ điều khiển và kiểm tra dự báo bổ sung được hoàn thiện sau khi bắt đầu chạy. Dấu băm của hai nhóm mã được ghi riêng trong report.json. Đây là giao thức lưu trong repo, chưa đăng ký trước với bên thứ ba.

- 12 kho mô phỏng khác phân phối × 10, 30, 60 xe × 4 mức sự cố × 30 seed × 12 phương án = **51.840 lượt**. Có 4.320 trường hợp ghép, mỗi trường hợp dùng chung sự kiện cho 12 nhánh. 5 ngày, 15 ca, 18.000 pallet đầu vào, 60 vòng đồng bộ. Mọi lượt hoàn tất ít nhất 15.196 pallet. Không có lượt hết 500 ms hoặc vi phạm tài nguyên được ghi nhận.
- Tỷ lệ xe gặp sự cố 0%, 5%, 10%, 20% đi cùng hệ số đơn gấp 1, 1,5, 2, 3 và thay đổi độ cản trở. Nguồn [Chen, Online Retail, UCI, 2015](https://doi.org/10.24432/C5BW33) theo [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) chỉ dùng hiệu chuẩn phân bố đơn theo giờ và thứ, đã làm trơn. [Nguồn và biến đổi](../orchestration/study/calibration.json). Luồng đơn mới là mô phỏng, chưa phải log thiết bị thật.
- Trung bình đều 144 trường hợp trên mỗi seed, kiểm định t ghép hai phía, Holm cho 11 so sánh, bootstrap khối 5.000 lần. Ứng viên 369.606 ± 3.712 điểm so với thời gian cũ 623.573 ± 6.041. Hiệu ghép 253.967 ± 4.379 điểm, CI 95% [252.428 đến 255.523], p Holm = 7,13 × 10⁻⁵². Đơn vị độc lập là seed.
- So với thời gian cũ, tồn tăng ở **116/4.320** cặp, nhiều nhất thêm 75 pallet. Có 148 cặp tăng phạt. So với thời gian cùng danh sách, tồn tăng ở 378 cặp. So với hệ cũ còn một cặp tăng tồn. Không bỏ trường hợp bất lợi.
- So với học tại chỗ bằng cùng luật mới, FL làm tăng 102,40 điểm, CI 95% tiết kiệm [−310,67 đến 109,87], p Holm = 0,348. Nhánh không ngắt tức thời cũng rẻ hơn ứng viên 1.142 điểm. Đây là hành vi của mô hình chờ cập nhật 120 giây.

### Chuyển giao và dự báo

[Đường 60 vòng](convergence.csv) dùng mẫu duyệt của chính vòng đó. Cột screened là tỷ lệ lượt kho có tổn thất giảm sau khi chặn một phần đề xuất. Cột veto đếm lần chặn toàn bộ ở bước cuối. Cột transferred đếm tỷ lệ còn thay đổi so với local. Đây là các khái niệm khác nhau.

Hai phép thử sau dùng dữ liệu tách riêng.

- [Dự báo độc lập](forecast.csv) so mô hình cuối mỗi lượt trên cùng lịch mới với seed 980001–980030. Có 3.600 pallet mỗi lịch, chỉ đo thời gian đi và cản trở. MAE 14,094 giây so với 14,100 khi học tại chỗ. Mức chênh nhỏ chưa chứng minh được giá trị tài chính.
- [Giữ ngoài từng kho](transfer.csv) với 10 seed 870001–870010, 30 xe, sự cố 10%, 20 ca và 80 vòng. Mỗi lượt bỏ kho đích khỏi tổng hợp, luôn khởi tạo lại từ dự báo vật lý. FL thua 8/10 seed, tăng trung bình 415,12 điểm, p = 0,487. Kho ecom-brown-4 thiệt 4.344,38 điểm. 19 cặp tăng tồn. Phủ quyết chuyển giao.

## Khi nào huấn luyện tiếp?

[Orchestrator](../../experiments/renewal/orchestrator.py) dùng ba chu kỳ tối đa theo mặc định. Mỗi chu kỳ gồm 60 vòng học trong mỗi lượt của toàn bộ ma trận và kiểm tra chuyển giao riêng. Bốn đối chứng bắt buộc là time_only, full, local và time_wide. Mức giảm phải **lớn hơn 3%**, cận dưới dương, p Holm dưới 0,05, không tăng tồn hoặc phạt theo cặp, không giảm OTIF từng nhóm, không gây thiệt ở kho yếu nhất hoặc làm xấu kịch bản nặng nhất. Cũng kiểm tra số mẫu, lỗi, timeout và quyền phủ quyết FL. Đây là điều kiện để mở lượt huấn luyện mô phỏng kế tiếp. Không có kết nối điều khiển xe.

Nếu đạt, lấy trung bình trọng số đã học làm mốc, tiếp tục với seed mới tách biệt. Các cập nhật tiếp theo giới hạn 10% mỗi bước, 25% so với mốc đầu. Khi HOLD không lưu checkpoint được chấp nhận và không khởi động chu kỳ tiếp theo. Cổng vận hành của R07 và yêu cầu thử shadow R12 vẫn độc lập.

## Tái lập

Tại gốc repo, dùng môi trường Python có nhóm phụ thuộc study. [Hướng dẫn Docker và nhánh](../../README.md). Bản tham chiếu Windows dùng Python 3.14.6, NumPy 2.4.6, Numba 0.65.1.

```sh
python -B -m experiments.diagnose_v1 --check
python -B -m experiments.renewal.verify
python -B -m experiments.renewal.orchestrator training-runs/v2 --max-cycles 3 --workers 3 --require-pass
```

Lệnh cuối trả mã 2 nếu dừng ở HOLD, 0 nếu vượt hết chu kỳ yêu cầu. Thư mục đã có dữ liệu chỉ dùng lại khi mã, cấu hình, môi trường và lịch khớp. Kết quả ở cycle-000/published. Dữ liệu nén từng tổ hợp lưu tại máy chạy. Dấu băm tệp NPZ có thể khác do thời gian đo. Không lấy thời gian đo ở bước chọn lệnh làm độ trễ toàn hệ thống.

[Dữ liệu ghép nén](panel.csv.gz) · [Bảng từng cấu hình](cells.csv) · [Theo seed](seed_means.csv) · [Lịch và băm đầu vào](runs.csv) · [Kiểm tra thống kê](../../experiments/renewal/verify.py)
