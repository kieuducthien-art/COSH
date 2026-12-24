# Vì sao điểm kinh tế v1 thua tiêu chí thời gian?

**Đội 10 xe chiếm 96,7% chênh lệch chi phí ròng** dù chỉ chiếm một phần ba số cặp. So với `time_only`, nhánh `full` tốn thêm **28 027,61 điểm** trung bình cho một kho trong năm ngày. Khoản phạt trễ tăng mạnh hơn phần phí tiết kiệm được khi ít đổi lựa chọn ban đầu.

[Dữ liệu phân rã](diagnosis.csv) · [Thiết kế gốc](../orchestration/study/design.json) · [Đối chứng bổ sung](../orchestration/study/ablation.json) · [Mã kiểm tra](../../experiments/diagnose_v1.py)

## Đọc kết quả

Ở đây **Δ = full − time_only**. Δ chi phí dương nghĩa là `full` đắt hơn. Dấu đảo so với chỉ tiêu tiết kiệm của nghiên cứu gốc. Mỗi seed gộp đều 12 kho × 3 quy mô × 4 mức gián đoạn. Cả 30/30 seed có Δ dương, từ 22 846,5 đến 31 786,5 điểm. Khoảng 95% lấy mẫu lại theo seed trong đối chứng gốc, sau khi đảo dấu, là [27 250,4 đến 28 733,4].

Đây là chẩn đoán khám phá sau khi đã xem kết quả v1. 4.320 cặp không phải 4.320 quan sát độc lập. Xét từng cặp, `full` đắt hơn 2 460 lần, rẻ hơn 1 497 lần và hòa 363 lần trong sai số 10⁻⁷ điểm. Các ô con dùng để nhận diện nơi cần kiểm tra tiếp.

## Đối soát chi phí mỗi lượt kho

| Thành phần, điểm mô phỏng | full | time_only | Δ |
|---|---:|---:|---:|
| Phạt theo chuyến | 637 260,4549 | 609 210,4424 | 28 050,0125 |
| Chọn khác FIFO | 329,3144 | 893,8710 | -564,5566 |
| Vận hành còn lại | 14 366,2492 | 14 371,3095 | -5,0603 |
| Tồn cuối kỳ | 1 057,2861 | 510,0722 | 547,2139 |
| Huấn luyện | 0,7164 | 0,7182 | -0,0018 |
| Truyền tham số | 0,0173 | 0,0173 | 0,0000 |
| **Tổng** | 653 014,0382 | 624 986,4306 | 28 027,6077 |

Phí chọn khác FIFO là 0,25 điểm/lần, đã tách khỏi chi phí vận hành để tránh cộng hai lần. Phí tồn là 12 điểm/pallet. Chuyến chưa tới hạn không bị phạt trễ. `full` có thêm 152,7 chuyến trễ mỗi lượt và tồn cao hơn trong 579 cặp. Chiều ngược lại, `time_only` cũng làm tăng tồn ở 8 cặp. Kết quả không cho phép tự động thay chính sách.

## Hàng đợi và cam kết giao hàng

Trung bình trên toàn bộ cặp, `full` làm đỉnh hàng đợi cao hơn 23,1 chuyến và tồn cuối kỳ cao hơn 45,6 pallet. Tỷ lệ giao đủ và đúng hạn (OTIF) là 71,46% với `full` và 72,89% với `time_only`. Mức giảm lần lượt ở ba nhóm khách A, B, C là 1,419, 1,432 và 1,427 điểm phần trăm.

Phần lớn chênh lệch tập trung ở đội nhỏ. Tuy nhiên, với 60 xe và `stress20`, `full` rẻ hơn trung bình 84,3 điểm dù thua 12/30 seed. Dấu của hiệu ứng chung không áp dụng cho mọi tổ hợp.

Mỗi hàng dưới đây có 360 cặp. Cột cuối đếm seed mà chi phí trung bình của `full` cao hơn trong riêng hàng đó. Cú sốc kết hợp tỷ lệ xe hỏng kỳ vọng 0/5/10/20% mỗi ca với đơn gấp và cản trở, nên không tách được riêng tác động hỏng xe.

| Xe | Kịch bản | Δ điểm | Δ phạt | Δ chờ (s) | Δ đỉnh hàng đợi | Δ đổi | Δ tồn | Δ OTIF (đpt) | Thua / 30 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 10 | normal | 71 161,4 | 71 795,9 | 1 207,0 | 27,5 | -6 040,8 | 71,100 | -3,835 | 30 |
| 10 | stress05 | 78 254,5 | 78 680,5 | 1 576,2 | 37,2 | -6 230,4 | 93,008 | -4,112 | 30 |
| 10 | stress10 | 85 197,4 | 85 052,5 | 2 253,4 | 62,5 | -6 512,5 | 149,417 | -4,299 | 30 |
| 10 | stress20 | 90 557,3 | 89 535,8 | 3 180,9 | 104,2 | -6 802,9 | 233,783 | -4,222 | 30 |
| 30 | normal | 2 728,8 | 2 789,9 | 31,1 | 9,0 | -345,2 | 0,000 | -0,159 | 27 |
| 30 | stress05 | 1 937,4 | 2 018,2 | 30,7 | 8,6 | -363,9 | 0,000 | -0,112 | 21 |
| 30 | stress10 | 2 139,9 | 2 236,0 | 36,1 | 9,4 | -375,3 | 0,025 | -0,123 | 24 |
| 30 | stress20 | 1 169,5 | 1 302,3 | 37,5 | 9,8 | -375,2 | -0,119 | -0,069 | 19 |
| 60 | normal | 1 249,7 | 1 264,5 | 3,9 | 3,1 | -74,0 | 0,000 | -0,072 | 26 |
| 60 | stress05 | 1 386,3 | 1 395,2 | 3,9 | 3,0 | -41,2 | 0,000 | -0,080 | 22 |
| 60 | stress10 | 633,6 | 630,5 | 2,2 | 2,1 | 4,6 | 0,000 | -0,035 | 20 |
| 60 | stress20 | -84,3 | -101,2 | 1,0 | 1,2 | 58,1 | 0,000 | 0,006 | 12 |

Chờ tính từ lúc phát đơn tới lúc bắt đầu dùng lối, trung bình trên pallet đã điều phối trong mỗi lượt. Đỉnh hàng đợi đếm chuyến chưa phân hết pallet tại thời điểm điều phối. Đổi là lượt bỏ qua đầu hàng FIFO trước khi lấy hàng, không đo số lần hủy lệnh xe đang mang tải. OTIF là tỷ lệ chuyến đúng hạn và đủ pallet trên số chuyến đến hạn. Các tỷ lệ trong bảng là trung bình đều theo lượt, khác với gộp toàn bộ mẫu số. Đpt là điểm phần trăm.

| Kho | Δ điểm | Δ phạt | Δ chờ (s) | Δ đỉnh hàng đợi | Δ đổi | Δ tồn | Δ OTIF (đpt) | Thua / 30 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| cold-sme-1 | 26 162,9 | 26 599,3 | 162,1 | 7,5 | -1 806,5 | 0,000 | -1,347 | 30 |
| cold-sme-2 | 25 587,7 | 26 127,5 | 246,9 | 8,7 | -2 235,5 | 0,250 | -1,311 | 30 |
| cold-sme-3 | 28 037,0 | 28 492,3 | 348,0 | 12,8 | -2 512,7 | 14,919 | -1,413 | 30 |
| cold-sme-4 | 30 476,9 | 30 687,7 | 476,9 | 14,3 | -2 756,5 | 47,622 | -1,521 | 30 |
| ecom-brown-1 | 35 479,0 | 35 791,4 | 737,2 | 25,0 | -3 314,7 | 39,817 | -1,909 | 30 |
| ecom-brown-2 | 38 001,6 | 37 920,2 | 1 052,5 | 30,2 | -3 529,0 | 78,267 | -2,040 | 30 |
| ecom-brown-3 | 40 452,6 | 39 981,8 | 1 732,6 | 49,8 | -3 762,6 | 117,214 | -2,169 | 30 |
| ecom-brown-4 | 35 983,8 | 34 067,2 | 3 338,3 | 113,7 | -3 884,7 | 248,644 | -1,886 | 30 |
| mega-green-1 | -7 947,5 | -7 863,1 | 8,6 | 1,3 | -354,0 | 0,000 | 0,171 | 2 |
| mega-green-2 | 12 540,2 | 12 667,2 | 30,1 | 2,4 | -535,6 | 0,000 | -0,587 | 29 |
| mega-green-3 | 34 497,0 | 34 712,7 | 75,3 | 4,9 | -904,4 | -0,003 | -1,498 | 30 |
| mega-green-4 | 37 060,1 | 37 415,9 | 155,3 | 7,0 | -1 502,5 | 0,483 | -1,603 | 30 |

Ô bất lợi nhất theo trung bình 30 seed là `ecom-brown-3`, 10 xe, `stress20`. Chi phí tăng 138 705,8 điểm, chờ tăng 8 835,5 giây và OTIF giảm 6,96 điểm phần trăm. Ngược lại, ở `mega-green-1` tính trên mọi quy mô và cú sốc, `full` chờ lâu hơn 8,6 giây nhưng rẻ hơn 7 947,5 điểm. Chờ ngắn không bảo đảm chi phí thấp cho mọi kho.

## Từ cơ chế đến giả thuyết kiểm tra

1. Hai bộ chọn nhìn tối đa tám chuyến mở. [Điểm kinh tế](../../experiments/study/plant.py) ước lượng mức tăng xác suất lỡ chuyến nếu chậm thêm nửa thời gian phục vụ, nhân biểu phí, cộng 0,006 điểm mỗi giây tuổi đơn và trừ 0,01 điểm mỗi giây đi và chờ lối. Khi nhiều chuyến đã chắc lỡ, hai xác suất cùng tiến tới 1. Lợi ích cứu chuyến tiến tới 0, còn tuổi đơn có thể giữ chuyến cũ ở đầu hàng. Chi phí chờ gây ra cho các chuyến ngoài tám ứng viên không được cộng trực tiếp vào điểm.
2. [Nhánh thời gian](../../experiments/study/ablate.py) chỉ lấy âm của dự báo thời gian đi và chờ lối. Cả hai dùng cùng quy tắc chống đổi, nhưng ngưỡng phụ thuộc độ lớn của điểm đầu hàng. Cùng hệ số chưa chắc tạo cùng mức cản. Tỷ lệ chọn khác FIFO là 7,33% với `full` và 20,00% với `time_only`. Nhật ký gộp không cho biết hai nhánh chọn cùng một mã đơn bao nhiêu lần.
3. Hai nhánh dùng cùng cơ chế học, chia sẻ tham số và phản biện. Dữ liệu đã hoàn tất đi vào các vòng học sau có thể khác do lịch phục vụ khác. MAE dự báo đi và cản trở là 14,2791 so với 14,2790 giây, trong khi chờ từ lúc phát đơn chênh 697,0 giây. Đây là hai đại lượng khác nhau. Chưa thể quy kết thất bại cho FL hoặc riêng hàm phạt.

**Phép thử tiếp theo.** Khóa một bộ seed mới trước khi so sánh. Giữ dự báo cố định ở một nhánh đối chứng, ghi thứ hạng tám ứng viên, điểm trước và sau ngưỡng đổi, hàng đợi lối và cửa xuất. Thay từng yếu tố, kiểm lại số đơn trễ của từng khách, tồn từng cặp, thời gian tính và chi phí toàn kỳ. Dùng cả kho có dấu ngược để thử bác bỏ giả thuyết nghẽn lối. Không dùng 30 seed này để xác nhận phương án đã hiệu chỉnh.

## Tái lập

Từ gốc kho mã, chạy `python -B -m experiments.diagnose_v1 --check` để kiểm tra hai tệp, hoặc bỏ `--check` để tạo lại. Công cụ đọc [panel](../orchestration/study/panel.csv.gz) và [time_only](../orchestration/study/time_only.csv), kiểm dấu băm, cặp đầu vào, số sự cố, mẫu số từng khách, sổ chi phí và số liệu cấp seed. Không chạy mô phỏng mới.

Trong CSV, `scope` chọn một trong các mức tổng, seed, đội xe, cú sốc, đội xe × cú sốc, kho hoặc từng tổ hợp kho × đội xe × cú sốc. Không cộng các mức chồng lặp. Tiền tố `gap_` luôn lấy `full_` trừ `time_only_`. Các tỷ lệ `_pct` ghi theo phần trăm, chênh lệch theo điểm phần trăm. `sd_seed_gap` để trống nếu chỉ có một seed. Tất cả chi phí dùng đơn vị giả lập.
