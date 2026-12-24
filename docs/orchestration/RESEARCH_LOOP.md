# Điều phối kinh tế khi nhiều khách dùng chung cửa xuất

**Câu hỏi chính** · Khi một xe hỏng hoặc VNA bị chặn, tính thiệt hại trên toàn bộ chuyến bị ảnh hưởng có giảm chi phí cả ca mà vẫn giữ dịch vụ cho từng khách?

[R07 v3 và R08–R10](study/README.md) đã kiểm chứng trong mô phỏng. Giữ B1 và học tại chỗ. [Báo cáo 51.840 lượt](study/index.html) · [R12 chờ dữ liệu thực địa](study/pilot_review.md).

[Khởi tạo kho và bộ nhớ](CASE_ROADMAP.md) · [Hàng đợi máy đọc](case_backlog.json) · [Bản đồ mã](../../ARCHITECTURE.md) · [Kết quả ghép cặp](evidence/R07/decision.md)

## Đơn vị quyết định

Kho neo là mô phỏng 3PL thương mại điện tử cải tạo, ba xe, một VNA và một cửa D dùng chung. Mỗi lần có tín hiệu, lập danh sách xe, khóa, pallet, chuyến và cửa liên quan. Dừng an toàn độc lập với phân loại kinh tế. Mỗi phương án khả thi bắt đầu từ cùng ảnh chụp trước quyết định. Tổn thất dự báo của phương án a là

```text
J(a) = trung bình theo mẫu [
    tổng phí mỗi chuyến đến hạn + trễ đơn không có hợp đồng
    + điện và hao mòn + phí chuyển việc hoặc đặt lại + giá trị tồn cuối
]
ΔJ(a) = J(chờ) − J(a)
```

Tính một lần mỗi khoản phạt theo biểu phí. Pallet tới staging chưa phải đã chất hàng. Đổi ETA không thay hạn hợp đồng. Điện đã dùng là chi phí chìm, chỉ dùng làm cơ sở ngưỡng đổi lệnh. Ghi hệ số dự báo riêng với thanh toán. Tồn chịu 12 đơn vị mỗi pallet ở cuối ca thử. Đây là giá trị xử lý tiếp theo giả định, cần hiệu chuẩn độc lập với tiền phạt. Trường cost của CLI là chi phí đã ghi sổ, benchmark còn cộng tồn và rủi ro chưa đóng theo measure.

Mô hình R05 nhìn trước 15 giây với ba cặp thời gian mở lối và phục vụ đã quan sát hoặc giả định ban đầu. Cùng cú sốc, từng phương án tự tạo tắc nghẽn. Khi xe về dùng quy tắc hạn gần trước. Không đọc đơn tương lai. Cửa FIFO dự báo không cấp ACK. R07 có mô phỏng phục vụ cửa riêng cho từng nhánh. Không tối ưu toàn cục mọi hoán vị hoặc chứng minh thời gian thực.

## Vòng phát triển một hạng mục

| Bước | Người phụ trách và đối chứng | Kiểm định, phản biện và điều kiện dừng |
|---|---|---|
| 1. Chọn | Điều phối đọc JSON, ưu tiên doing rồi một mục bắt buộc đủ phụ thuộc | Kiểm thứ tự, bằng chứng, cờ dữ liệu tùy chọn và phạm vi mô phỏng. Hai việc doing hoặc phụ thuộc chưa đạt thì dừng |
| 2. Khóa giả thuyết | Chủ mục ghi giả thuyết, đối chứng, kịch bản âm, đơn vị và ngưỡng trước khi chạy | Người phản biện tìm biến gây nhiễu, rò nhãn, điều kiện khiến kết luận đảo chiều. Chốt seed, tách ngày và layout, trần tính toán |
| 3. Chạy mốc | Twin phát cùng sự kiện đầu, cấu hình đã duyệt, cùng nguồn nhiễu | So sổ tay với log. Không dùng kết quả canary làm mốc. Hồi quy sai thì điều tra trước khi sửa mốc |
| 4. Thử thay đổi | Chủ mục thay đúng yếu tố cần đo. Ghi trace, nhánh, chỉ số, mã nguồn và phiên bản | Edge và Zone loại phương án bất khả thi. Thử mất mạng, mất ACK, tải đang giữ và hết giờ. Không loại im lặng các ca khó |
| 5. Đối chiếu | Critic đọc bản sao, kiểm chi phí, tồn, dịch vụ từng khách, đuôi 5%, độ trễ | Đối chiếu từng cặp, kiểm biến cố hiếm, đo theo ngày độc lập. Từ chối nếu đánh đổi khách hoặc đẩy chi phí qua ca sau |
| 6. Phản biện | Người khác chủ mục mở tệp gốc, tái lập và nêu một phản ví dụ | PASS khi đủ tiêu chí, REVISE một lần khi có lỗi sửa được, OPEN khi nghi vấn còn lại. Lưu cả kết quả âm và dữ liệu đã xem |
| 7. Bàn giao | Cập nhật evidence, review, status và hành động sau trong backlog | Chỉ chuyển done khi đạt acceptance. Ghi thiếu dữ liệu và điều kiện mở lại. Không sửa ngưỡng để qua cổng. Bộ chọn chỉ đọc, không tự sửa mã |

Trạng thái PASS trong backlog ghi nhận kiểm tra kỹ thuật. Khi đánh giá độc lập cho công bố cần biên nhận người rà soát kèm phiên bản, ý kiến phản bác và log tái lập. Kiểm tra tệp bằng SHA-256 sau chuẩn hóa xuống dòng chỉ phát hiện sai khác với mốc trong repo. Khi bổ sung kết quả mới, lưu thư mục riêng, đối chiếu rồi bổ sung băm đã duyệt vào [manifest](evidence/manifest.json). Không tái tạo mốc tự động khi kiểm thử thất bại.

## Đối chứng và điểm cuối từng chặng

| Mục | Đối chứng và phép thử | Câu hỏi phản biện trước bàn giao |
|---|---|---|
| [R00](evidence/R00/baseline.json) | Lặp demo, DRY 3 việc và 2 việc | Có thăng cấp khi thiếu mẫu hoặc chi phí mốc bị trôi? |
| [R01](evidence/R01/case-audit.jsonl) | Khóa mới, khởi động lại, đổi kho, profile, nguồn, nhánh và đường | Có rò chính sách thử? Chốt chặng 1 khi phục hồi đúng bản duyệt |
| [R02](evidence/R02/decision.md) | Khớp tay phí 24 + 100, nhận thiếu, đổi ETA | Đã cộng lại phạt đơn hoặc nhầm staging với ACK? |
| [R03](evidence/R03/decision.md) | Có và không sự cố trên cùng lịch, lặp mã nguồn, hai lý do chặn | Có mất cờ dừng L0, cấp lại tải hoặc hứa lịch L3 khi chưa xác nhận? |
| [R04](evidence/R04/decision.md) | Khóa nút, bật/tắt đường vòng, rỗng, hết giờ | Phương án nào không có lối ra, sai càng, vượt pin hoặc xâm phạm khóa? |
| [R05](evidence/R05/decision.md) | So chờ, vòng, đổi xe và dời. Ca một pallet phải hòa B1/B3 | Phần giảm ở A có ăn vào lợi ích B? Ví dụ triệu đồng chỉ kiểm phép tính |
| [R06](evidence/R06/decision.md) | ACK đủ, lặp, muộn, mất, mất LAN/WAN, đổi ảnh chụp | Có hai chủ hoặc mở vùng chưa xác nhận? Chốt chặng 2 ở quyền sở hữu và hoàn tác mô phỏng |
| [R07](evidence/R07/decision.md) | B1/B3, 20 cụm ngày cho từng bản đầu và 120 cụm mới cho v3, ba cú sốc, bootstrap 5.000 lần | Cận dưới 95% phải dương mới tuyên bố lợi ích. Tồn từng cặp không tăng, từng khách không giảm OTIF, không vi phạm hoặc bỏ dở tìm kiếm |
| R08 | So dự báo vật lý với hiệu chỉnh tại 0/1/5/20 ca. Đo độ phủ p90, Brier, hủy việc và chi phí | Có dùng dữ liệu sau thời điểm dự báo? Chốt chặng 3 bằng calibration.csv và local_model.json có quyết định giữ hoặc tắt ngoài miền |
| R09 tùy chọn | Giữ ngoài cả kho, local, tinh chỉnh, FedAvg và cá nhân hóa | 20 ca đầu có bù được giờ triển khai và chi phí truyền? Veto nếu kho tệ nhất thiệt |
| R10 | Cùng layout neo, đo 5, 15, 50, 100, 200 xe, p99, hàng chờ và timeout | Đã kiểm quy tắc ngành và giới hạn vật lý? Chốt chặng 4 bằng scale.csv và case_coverage.json, nêu rõ tổ hợp chưa hỗ trợ |
| R11 tùy chọn | So mẫu khối, mô hình tương quan và diffusion cùng số mẫu, cùng ngân sách | Có giảm mất mát ngoài mẫu mà không tăng p99? Bỏ nhánh nếu không |
| R12 | So vận hành gốc với gợi ý chỉ đọc, sổ giá hiệu chuẩn và xác nhận chủ kho | Chốt chặng 5 bằng pilot_review.md, chi phí triển khai, giới hạn và đường quay về. Không gửi lệnh |

Trong thí nghiệm tài nguyên, bốn nhánh pallet, local, fed_pallet và full lần lượt kết hợp phí pallet hoặc phí chuyến với dự báo cục bộ hoặc FL cá nhân hóa. Chính sách tìm kiếm ba xe của R07 được kiểm định riêng.

## Tái lập từ gốc Git

```powershell
python -X utf8 -B -m src.orchestration.loop --require-done R06
$run = Join-Path $env:TEMP ("cosh-" + [guid]::NewGuid())
foreach ($id in 'R03','R04','R05','R06') {
    python -B -m experiments.review_core $id --out "$run/$id"
    if ($LASTEXITCODE -ne 0) { throw "Dừng tại $id" }
}
python -B -m experiments.verify_paired --replay
python -B -m experiments.verify_paired docs/orchestration/evidence/R07/sensitivity --replay
python -B -m experiments.paired_shipments --out "$run/B1-B3"
python -B -m experiments.paired_shipments --protocol docs/orchestration/evidence/R07/sensitivity/protocol.json --out "$run/guarded"
```

Lệnh verify không có --replay kiểm lịch, dữ liệu ghép, thời gian, băm giao thức và tính lại thống kê từ tệp đã lưu. Có --replay sẽ khởi tạo lại Twin cho từng lượt và so mọi trường trừ độ trễ. Độ trễ phụ thuộc máy. Mã thoát 0 của verify xác nhận số liệu khớp ngay cả khi kết quả âm. Dùng `python -B -m src.orchestration.loop --require-done R07` để kiểm tra v3. R07 và R10 trả 0, R12 trả 2. Vòng nghiên cứu không cấp quyền sửa PolicyGate.

**Cổng vận hành độc lập.** Học theo mã kho, nguồn, profile, nhánh và layout. Chính sách mới phải giảm hơn 3% ở shadow, giữ SLA và tồn, không vi phạm, thử ba cặp xe hỏng, thay tối đa ±10% mỗi bước và ±25% tích lũy. Canary một vùng cần ba việc hợp lệ, kiểm lại cửa sổ kế tiếp, thiếu bằng chứng thì hoàn tác. Chỉ thay trọng số, không điều chỉnh phanh. Nhật ký và SQLite tại máy, không cung cấp khóa hay kết nối ra thiết bị.
