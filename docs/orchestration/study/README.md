# COSH202 · B3 có giảm chi phí mà vẫn giữ dịch vụ?

**Có, với mức giảm nhỏ trong thử nghiệm ba xe khi gặp sự cố. Giữ B1 và học tại từng kho.** Chưa chứng minh được lợi ích đủ lớn để thăng cấp. Thử nghiệm nhiều kho còn ghi nhận các trường hợp tồn tăng hoặc OTIF giảm. OTIF là tỷ lệ chuyến giao đủ và đúng hạn, tính trên những chuyến đến hạn trong kỳ.

[Báo cáo trực quan](index.html) · [Giao thức R07](r07-v3.json) · [Thiết kế nhiều kho](design.json) · [Kiểm tra chuyển giao](commissioning.md) · [Điều kiện thử thực địa](pilot_review.md)

## R07 · Nguyên nhân và quyết định

[Bản đầu](../evidence/R07/decision.md) ưu tiên cứu chuyến A nhưng làm OTIF B giảm từ 91,7% xuống 76,7%, tăng tồn và tăng 0,759 điểm chi phí. Bản bảo vệ khách hòa toàn bộ trên bộ ngày khác. Qua kiểm tra mã và phát lại, hai rủi ro là bỏ qua thời gian đã phục vụ tại cửa FIFO khi tính lại và đánh giá phương án bằng lợi ích trung bình dù có kịch bản làm khách khác trễ. Ca [71003](../analysis/R07-71003.md) cho thấy chi phí bằng nhau cũng có thể che mất đánh đổi giữa khách.

Bản v3 dùng B1 làm phương án dự phòng. Chỉ xét đổi lúc đã quan sát thấy sự cố. Ước lượng FIFO giữ phần đã phục vụ, tính đến xác nhận cuối cùng và hạn từng chuyến. Ứng viên phải dự kiến giao đủ các chuyến đang mở trong từng tổ hợp giải tỏa và phục vụ 1 / 1,5 / 2 giây, không tốn hơn B1 ở bất kỳ mẫu nào và giảm chi phí kỳ vọng. Bỏ kết quả quá hạn. Cả dự báo lẫn luật chọn cùng thay đổi nên chưa quy được hiệu ứng riêng cho định giá theo chuyến.

| Điểm kiểm định | B1 | B3 v3 |
|---|---:|---:|
| Điểm chi phí mỗi ca, trung bình ± SD theo ngày | 89,91744 ± 83,33847 | 89,87546 ± 83,36532 |
| OTIF A / B | 65,28% / 89,44% | 65,28% / 89,44% |
| Tồn trung bình | 0,4611 | 0,4611 |
| Số lần thu hồi | 0,7222 | 0,8167 |
| Trung bình 5% ca đắt nhất | 340,01 | 340,01 |
| p99 thời gian giải, ms | 58,83 | 59,41 |
| Vi phạm / hết 500 ms | 0 / 0 | 0 / 0 |

Khóa [mã và giao thức](confirmation/protocol.json) trước khi chạy trên Linux Docker. 10 ngày phát triển 301–310 tách khỏi 120 seed ngày mới 92001–92120, với lối vòng ở phần kiểm tra. Mỗi ca thử dài 21 giây mô phỏng, không tương đương một ngày làm việc thật. Ba cú sốc và hai chính sách tạo 720 lượt giữ ngoài, tức 360 cặp. Phát lại khớp khi bỏ đo thời gian máy. Tiết kiệm **0,04199 ± 0,06135 điểm** mỗi ca, CI 95% [0,03127 đến 0,05319] theo 5.000 mẫu lại nguyên ngày của giao thức. Kiểm định t ghép theo 120 ngày có p = 1,28 × 10⁻¹¹. 41 ngày thắng, 79 hòa, 0 thua. Bình thường và VNA hòa, khi xe hỏng giảm 0,12597 điểm. Không tăng tồn ở bất kỳ cặp nào.

Cận dưới dương và các ràng buộc giữ nguyên cho phép tiếp tục nghiên cứu. Mức giảm **0,0467%** chưa vượt 3% ở cổng vận hành. [Dữ liệu](confirmation/paired.csv) · [Kết luận máy](confirmation/summary.json) · [Mã định giá](../../../src/orchestration/economics.py).

## R08 · Hiệu chuẩn tách khỏi điều phối

Mỗi kho dùng 1.200 quan sát tổng hợp mỗi ca, tập học, duyệt và kiểm tra có seed riêng. Mỗi mức lịch sử dùng cùng bộ kiểm tra của kho. Đánh giá dự báo thời gian và quyết định trả phí đi lối ưu tiên giả định. Các mốc lịch sử lấy mẫu ngẫu nhiên nên chưa kiểm chứng trôi phân phối theo lịch. Mô hình học phần dư log thời gian di chuyển và chờ theo bốn tổ hợp lối hẹp và cao điểm. Chỉ cho phép shadow khi mỗi ô có ít nhất 24 mẫu, Brier tốt hơn, chi phí giảm trên 3% và không giảm OTIF ở nhóm nào trên tập duyệt.

| Ca lịch sử | MAE, giây | Độ phủ p90 | Brier | Điểm / 1.200 quan sát |
|---:|---:|---:|---:|---:|
| 0 · vật lý | 19,122 | 67,69% | 0,14402 | 29.361 |
| 1 | 14,224 | 89,39% | 0,09709 | 22.864,5 |
| 5 | 14,227 | 89,66% | 0,09701 | 22.885 |
| 20 | 14,229 | 89,74% | 0,09694 | 22.896 |

Trung bình đều giữa 12 kho sau cổng. 7 kho qua kiểm tra, gồm kho lạnh 2–4 và bốn kho thương mại điện tử. Năm kho còn lại tiếp tục dự báo vật lý. Kết quả ổn định từ ca đầu, chưa thấy lợi ích rõ khi tăng lên 20 ca. [144 dòng](calibration.csv) · [Mô hình và quyết định](local_model.json).

## R10 · Phạm vi và độ lớn của mẫu

[Chen, D. (2015), Online Retail, UCI](https://doi.org/10.24432/C5BW33), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Từ 541.909 dòng bán lẻ, lấy thời điểm đầu tiên của 19.960 hóa đơn có số lượng và đơn giá dương, loại hóa đơn hủy. Chỉ dùng phân bố theo giờ và thứ trong tuần, làm trơn và dịch pha để giả lập kho 24 giờ. [Dấu băm nguồn và phân bố](calibration.json). Số pallet, hình học, tốc độ, pin, sự cố, chi phí và hợp đồng đều giả định. Một nguồn công khai không thay được nhật ký xe nâng.

- 4 kho lạnh SME dùng hệ số tiêu thụ 1,3, 4 kho thương mại điện tử Brownfield có VNA, 4 kho Mega-DC Greenfield. Khác biệt về tốc độ, chờ, cao điểm, lối và chi phí. Mỗi dạng kho đều thử 10, 30 và 60 xe.
- Mỗi lượt 5 ngày liên tục, 15 ca, 18.000 pallet đầu vào, 1–3 pallet/chuyến. Sự cố 0/5/10/20% xe mỗi ca, làm tròn ngẫu nhiên, đi kèm xác suất đơn gấp 9% nhân 1/1,5/2/3 và tăng thời gian cản trở. Đây là cú sốc kết hợp.
- 30 seed 410001–410030 × 3 đội xe × 4 mức × 12 kho = 4.320 trường hợp ghép. Mỗi trường hợp cho 12 nhánh dùng chung lịch, **51.840 lượt**, 15.118–18.000 pallet hoàn tất/lượt, 0 lần hết giờ và 0 vi phạm được mô hình ghi nhận. 928.732.896 lượt hoàn tất tính lặp qua các chính sách. Không coi những pallet hay 12 kho trong một cụm FL là quan sát độc lập.
- [Thử bố trí phát triển](layout_pilot.csv) dùng seed 320001. Bố trí đầu có một cửa và điểm nghẽn. Trước khi khóa, thêm cửa, phân luồng hàng chạy nhanh vào hai lối và rút 24% chiều dài cho hàng đó ở kho hẹp. Sửa xử lý sự cố qua ca, xác nhận qua cửa sổ đồng bộ và phí chuyến chưa đến hạn. Các lượt phát triển dùng nhiều phiên bản, loại khỏi toàn bộ suy luận.
- Mô phỏng tài nguyên rời rạc trên Windows dùng hàng đợi và đặt chỗ cho xe, VNA, bộ sạc và cửa. Xét tối đa tám chuyến mở. Thang điểm gồm vận hành, phạt một lần mỗi chuyến, 12 điểm/pallet tồn, huấn luyện và truyền mô hình. Sự cố với xe bận chờ hết đoạn đã cam kết. Không mô phỏng quỹ đạo hay chứng nhận an toàn vật lý. Không ngoại suy tác động R07 ba xe sang bộ chọn này.

### Kết quả và phản ví dụ

Trung bình chi phí trên toàn bộ tổ hợp trong từng seed rồi lấy hiệu ghép. CI 95% bootstrap 5.000 lần theo seed và kiểm định t hai phía, hiệu chỉnh Holm cho 11 so sánh. [Bảng theo seed](seed_means.csv) và [thống kê suy luận](inference.json) dùng SD của trung bình seed. [Bảng mô tả](summary.csv) dùng SD của lượt kho, nên phân tán lớn hơn. Giá trị dương là hệ đầy đủ tiết kiệm.

Hệ đầy đủ đạt **653.014 ± 7.533** điểm, OTIF 71,46%. Giảm 5,43% so FIFO, 5,22% so hạn sớm nhất và 1,45% so FedAvg, nhưng tăng tồn lần lượt ở 168, 69 và 251 cặp. So với học tại chỗ, tiết kiệm 167,84 ± 804,84 điểm, CI 95% [−116,48 đến 445,85], p Holm = 0,263. Có 5 kho thiệt, 285 cặp tăng tồn và 14/36 nhóm kho–khách giảm OTIF.

Tắt Critic giảm 1.190 điểm, tắt hysteresis giảm 20.228 điểm nhưng số lần thay lựa chọn FIFO trước lấy hàng tăng từ 1.317 lên 3.124. Chuyển sang kiểm tra mỗi 120 giây thay ngắt tức thời cũng giảm 5.344 điểm. Các con số này phản ánh mô hình chờ và đặt chỗ. Chưa có căn cứ thay quy trình sự cố tại kho.

Nhánh distance dùng dự báo cố định nên thay nhiều yếu tố. **Đối chứng khám phá bổ sung** [time_only](ablation.json) giữ nguyên FL, Critic, hysteresis và chi phí quyết toán, chỉ thay điểm chọn bằng thời gian đi và chờ. Phát lại đủ 360 tổ hợp của hệ đầy đủ khớp thống kê, đường học và trọng số khi bỏ số đo thời gian máy. Nhánh mới rẻ hơn 28.028 điểm ở trung bình, thắng đủ 30 seed, OTIF 72,89%, tăng số lần chọn khác FIFO lên 3.575. Đây là 4.320 lượt bổ sung sau khi xem dữ liệu, nằm ngoài họ kiểm định đã khóa. [Dữ liệu](time_only.csv). Phí trễ trung bình giảm khoảng 28.050 điểm, giải thích phần lớn chênh lệch. Cần kiểm tra trên seed mới liệu ưu tiên giảm chờ khi quá tải có giúp tránh trễ dây chuyền.

### FL, công suất và giới hạn

60 vòng hai giờ, học trên xác nhận đã đến, tách khoảng 1/5 mẫu để kiểm tra. Cá nhân hóa 75% tại chỗ. Critic chặn 205.190/259.200 đề xuất gồm cả 205.188 trường hợp tổn thất dự báo của đề xuất cao hơn local. [Đường học](index.html#fl) và [CSV](convergence.csv) đo trên phần duyệt cùng vòng, chưa chứng minh hội tụ ngoài mẫu hay lợi ích kinh tế. [R09](commissioning.md) dùng 10 seed khác và 80 vòng, giữ hẳn kho đích khỏi tổng hợp. Phủ quyết triển khai FL.

[640 lượt kiểm tra](scale.csv) với 10 seed riêng, hai nhánh vật lý và local. Ở bố trí neo, đội 5 xe thiếu công suất trong 40/40 lượt, thấp nhất 12.251 pallet. Đội 10/15/30/50/60/100/200 đạt ngưỡng mẫu. [16 cấu hình ngành](case_coverage.json) đạt tiêu chí tài nguyên gồm kiểm tra FEFO, giới hạn lạnh hoặc JIT tùy ngành. p99 tính từ bộ đếm thời gian Windows ở bước chọn trước khi thực thi, độ phân giải nhóm 0,1 µs. Không so trực tiếp với p99 bộ giải R07, độ trễ mạng hay phản xạ biên. Khi sự cố 20%, OTIF hệ đầy đủ là 37,70%, 76,11%, 84,39% tương ứng 10, 30, 60 xe. [Tác động từng cơ chế qua 72 so sánh](../analysis/R10-stress.md) · [Từng ô](cells.csv) · [Từng kho](sites.csv).

## Xác minh từ gốc Git

```powershell
python -X utf8 -B -m src.orchestration.loop --require-done R10
python -X utf8 -B -m experiments.study.check
python -X utf8 -B -m experiments.study.stats
python -X utf8 -B -m experiments.verify_paired docs/orchestration/study/confirmation --replay
python -X utf8 -B -m experiments.study.report
```

CI của R07 dùng trường verified.ci95 theo giao thức. Trường paired_t.ci95 chỉ đối chiếu bằng chuỗi bootstrap khác. [Manifest](manifest.json) bảo vệ nội dung khi đối chiếu và [runs.csv](runs.csv) lưu băm 360 tệp gốc. Để tái chạy bộ sinh ở môi trường đã có nhóm phụ thuộc study, dùng thư mục trống. Không ghi đè bằng chứng đã công bố.

```powershell
$run = Join-Path $env:TEMP ("cosh-panel-"+[guid]::NewGuid())
python -X utf8 -B -m experiments.study.runner $run --workers 3
```

Các tiện ích tạo CSV dùng chế độ tạo mới. Muốn tính lại sang thư mục khác từ kết quả mới, chạy trong tiến trình riêng, đặt biến DOCS của mô-đun analyze sang thư mục trống sau khi import, rồi gọi analyze.analyze với đường dẫn chứa tệp NPZ. Độ trễ đo trên máy làm thay đổi băm tệp. Đối chiếu các trường phi thời gian và lịch đầu vào. Môi trường thực nghiệm được lưu trong inference.json. [R12](pilot_review.md) là bước tiếp theo, chưa có thử nghiệm ngoài kho mô phỏng.
