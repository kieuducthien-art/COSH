# COSH202 · Điều phối xe nâng theo tổn thất kinh tế của chuyến hàng

[**Mở phòng thí nghiệm COSH**](https://kieuducthien-art.github.io/COSH/) · [Kết quả và giới hạn](docs/research/README.md) · [Chẩn đoán 30 seed](docs/research/diagnosis.md) · [Hành trình một pallet](https://kieuducthien-art.github.io/COSH/legacy.html)

**Kết quả mới** · 51.840 lượt mô phỏng ở 12 kho. Ứng viên giảm 40,73% chi phí so với đối chứng thời gian cũ và 16,75% khi đối chứng có cùng danh sách lựa chọn. Có 116 cặp tăng tồn so với mốc thời gian cũ. Khoảng chờ dài nhất tăng lên 25,07 giờ. FL chưa vượt phương án học tại chỗ. Orchestrator dừng ở **HOLD**. Không phát lệnh xe.

## Kiểm tra từ một bản sao mới

Dùng môi trường ảo Python 3.12 tại thư mục vừa clone. Thư mục gốc chứa thiết kế và bằng chứng đi kèm mã.

```sh
git clone https://github.com/kieuducthien-art/COSH.git
cd COSH
python -m pip install -e ".[study]"
python -B -m experiments.renewal.verify
python -B -m experiments.diagnose_v1 --check
python -B -m pytest -q -p no:cacheprovider tests/test_renewal.py
```

Để dựng lại toàn bộ dải thí nghiệm mới, chạy `python -B -m experiments.renewal.orchestrator training-runs/v2 --workers 3 --max-cycles 3 --require-pass`. Orchestrator xác minh dữ liệu nền, ghép các nhánh, đánh giá giữ ngoài kho và chặn lượt tiếp theo nếu thiếu điều kiện. Mã thoát 2 biểu thị quyết định HOLD. Tệp báo cáo và checkpoint của từng chu kỳ ở ngoài các trang đã xuất bản. [Chi tiết mô hình, seed và cách diễn giải](docs/research/README.md).

## Sandbox nghiên cứu

```sh
docker build -f Dockerfile.research -t cosh-research .
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --tmpfs /tmp:rw,nosuid,nodev,size=128m --memory 1536m --cpus 2 cosh-research
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --tmpfs /tmp:rw,nosuid,nodev,size=128m --memory 1536m --cpus 2 -v cosh-training:/out cosh-research python -B -m experiments.renewal.orchestrator /out/v2 --workers 2 --max-cycles 3 --require-pass
```

Image chỉ mang theo mã, bằng chứng và kiểm thử cần cho mô phỏng. Mặc định cài gói khi build. Để dựng ngoại tuyến, chuẩn bị image nền Python 3.12 và bánh xe Linux phù hợp trong `wheelhouse/` theo [danh sách gói](configs/research-linux.txt), rồi thêm `--network=none --build-arg OFFLINE=1 --build-arg BASE_IMAGE=ten-image-nen`. Không cần token Discord, Snyk hoặc kết nối kho.

## Nhánh và kiến trúc

| Nhánh | Vai trò |
|---|---|
| [refactor/cosh-core](https://github.com/kieuducthien-art/COSH/tree/refactor/cosh-core) | Mốc mô phỏng hai tầng và bằng chứng R07–R10 |
| [feature/dispatch-learning](https://github.com/kieuducthien-art/COSH/tree/feature/dispatch-learning) | Học, kiểm định, điều phối nối tiếp, Docker và dữ liệu mới |
| [feature/research-pages](https://github.com/kieuducthien-art/COSH/tree/feature/research-pages) | Giao diện so sánh và liên kết tới mô phỏng 5AC |
| [main](https://github.com/kieuducthien-art/COSH/tree/main) | Bản tích hợp được GitHub Pages xuất từ docs |

Các nhánh mới kế thừa lịch sử từ `cb8729a`. Các nhánh stage2, tiny-warehouse-3d, python-architecture và setup-environment vẫn giữ mốc cũ. Cài thêm `python -m pip install -r requirements.txt` nếu cần chạy bộ notebook và biểu đồ cũ.

## Mốc R07–R10 và điều phối theo hợp đồng

Trong kho 3PL dùng chung lối hẹp và cửa xuất, một lần đổi xe có thể cứu chuyến A nhưng làm khách B lỡ hạn. Mô phỏng so chi phí của **tất cả chuyến bị ảnh hưởng** trên cùng điều kiện đầu. R06 đã kiểm chứng giao dịch mô phỏng. [R07 v3 và R08–R10](docs/orchestration/study/README.md) đã kiểm chứng trong mô phỏng. Giữ B1 và học tại chỗ. [Báo cáo 51.840 lượt](docs/orchestration/study/index.html) · [R12 chờ dữ liệu thực địa](docs/orchestration/study/pilot_review.md).

[Bắt đầu và học theo kho](docs/orchestration/CASE_ROADMAP.md) · [Vòng kiểm định và điểm dừng](docs/orchestration/RESEARCH_LOOP.md) · [Xem 120 cặp ca giữ ngoài](docs/orchestration/R07.html) · [Biên bản R07](docs/orchestration/evidence/R07/decision.md) · [Kiến trúc](ARCHITECTURE.md)

Chạy `python -B -m experiments.paired_report` để tạo lại bảng đối chiếu HTML từ hai bộ dữ liệu đã kiểm tra. [Phân tích ca 71003](docs/orchestration/analysis/R07-71003.md) giải thích vì sao chi phí bằng nhau nhưng khách nhận đủ hàng lại khác. [Biên bản kiểm thử và giới hạn](docs/orchestration/analysis/CHECKPOINT.md).

Chạy bằng Python 3.10+ từ thư mục Git sau khi cài phụ thuộc theo [hướng dẫn](docs/orchestration/README.md). Dùng tên nhật ký mới mỗi lần chạy.

```powershell
python -X utf8 -B -m src.orchestration.loop --require-done R06
python -B -m src.orchestration --trace docs/orchestration/evidence/R03/input.jsonl --seconds 24 --pricing pallet --output ca-B1.jsonl
python -B -m src.orchestration --trace docs/orchestration/evidence/R03/input.jsonl --seconds 24 --pricing shipment --output ca-B3.jsonl
```

Hai lệnh cuối minh họa cùng đầu vào. Chạy benchmark ghép cặp để đánh giá toàn ca với dịch vụ tại cửa phụ thuộc phương án. Tất cả hoạt động trong mô phỏng.

[Kiểm toán bằng n8n, duyệt báo cáo trên Discord và sandbox Snyk ngoại tuyến](automation/README.md)

[Điều phối hai tầng · Mô phỏng xe nâng, Critic và học liên kết](docs/orchestration/README.md) · [Nhật ký ca mẫu](docs/orchestration/demo.html)

## Nền tảng tìm đường và thí nghiệm 5AC

[**Cây thuật toán COSH**](CAY_THUAT_TOAN.md) đi từ bản đồ 10 × 10 đến đội ba xe ở tầng 5AC. Theo từng nhánh để xem cách robot [vượt chín bẫy](CAY_THUAT_TOAN.md#kho), [chọn việc và tìm đường](CAY_THUAT_TOAN.md#mot-chuyen), rồi [phối hợp với các xe khác](CAY_THUAT_TOAN.md#doi-xe).

[Xem một ca 5N và 5O theo từng tick](CAY_THUAT_TOAN.md#vi-du) · [Đọc kết quả 1.700 cặp ca](CAY_THUAT_TOAN.md#ket-qua) · [Nhật ký dự án](NHAT_KY.md)

**5AC.28R · Giữ lối về khi ba kệ bắt lửa** · [Kết quả 2.400 kho](https://kieuducthien-art.github.io/COSH/rolling.html?stage=28&sample=combined) · [Xem trước và sau sửa](https://kieuducthien-art.github.io/COSH/cadence.html?version=28r&mode=mixed&tick=32) · [Báo cáo PDF](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Bản HTML](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.html)

Ở kho 1163131, lửa kích hoạt ba kệ cùng nhịp 32. Bản sửa kiểm tra lối bắc từ nhịp 16, giảm điểm ưu tiên cho một số chuyến xa ở chế độ chỉ lấy. Cả hai chế độ giữ được 81 điểm giao và đưa đủ xe về cửa.

- [4.800 lượt chạy lại](results/p5ac_relay_retest.csv) · Đội giao 225.651 điểm (+360 so với 5O), fill 6.415 kiện (+3 so với 5S). So với 5AB, chênh -451 chuyến rỗng và -30,5 mana. Xe về cửa 9.169/9.169 chuyến, hoàn tất 757/839 lượt chuyển việc. Ghi nhận 0 xe cháy, 0 xe chạm 0 mana và 0 xung đột.
- [Riêng 240 kho F sau sửa](https://kieuducthien-art.github.io/COSH/rolling.html?stage=28&sample=review) · Đội giao 22.452 điểm (+260 so với 5O), fill 643 kiện (-8 so với 5S). So với 5AB, chênh -51 chuyến rỗng và +637 mana. Xe về cửa 905/905 chuyến, hoàn tất 72/75 lượt chuyển việc. Ghi nhận 0 xe cháy, 0 xe chạm 0 mana và 0 xung đột.

Tất cả kho trên đều đã dùng để phát triển. Kết quả trên kho mới trước khi sửa nằm ở phần 5AC.28 bên dưới. [Bảng đối chiếu sáu phương án](results/p5ac_relay_revised.csv) · [Phân tích trang 121–122](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=121).

**5AC.28 · Xuất xe và chuyển đơn giữa ba xe** · [Dashboard](https://kieuducthien-art.github.io/COSH/rolling.html?stage=28) · [Mô phỏng](https://kieuducthien-art.github.io/COSH/cadence.html?version=28) · [Báo cáo 122 trang](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Bản HTML](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.html) · [Tái lập](ARCHITECTURE.md#relay-5ac)

Giữ ba mạng Double-DQN từ 5AC.24. Xe ở cửa cân nhắc quãng đường và thời gian chờ xe khác làm xong việc. Khi lửa tiến nhanh, xe xét cả thời gian nâng còn lại trước khi quyết định thu xe. Trên dashboard, chọn nhóm F và lọc các lần chuyển việc để mở đúng nhịp trong mô phỏng.

- [240 kho mới, nhóm F](results/p5ac_relay_independent.csv) · Đội giao 22.507 điểm (+315 so với 5O), fill 643 kiện (-8 so với 5S). So với 5AB, chênh -52 chuyến rỗng và +699 mana. Xe về cửa 904/906 chuyến, hoàn tất 73/76 lượt chuyển việc. Ghi nhận 2 xe cháy, 0 xe chạm 0 mana và 0 xung đột.
- [2.160 kho đã dùng để phát triển](results/p5ac_relay_dev.csv) · Đội giao 203.373 điểm (+274 so với 5O), fill 5.772 kiện (+11 so với 5S). So với 5AB, chênh -399 chuyến rỗng và -535,5 mana. Xe về cửa 8.266/8.266 chuyến, hoàn tất 684/763 lượt chuyển việc. Ghi nhận 0 xe cháy, 0 xe chạm 0 mana và 0 xung đột.

[Bảng theo khoảng cách](results/p5ac_relay_panel.csv) · [Khoảng 95%](results/p5ac_relay_intervals.csv) · [Báo cáo trang 117–120](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=117). Mỗi kho chạy hai chế độ. Đọc riêng nhóm F khi đánh giá khả năng áp dụng cho kho mới.

**5AC.27 · Ghép đơn khi còn đủ thời gian về cửa** · [Dashboard](https://kieuducthien-art.github.io/COSH/rolling.html?stage=27) · [Phát lại 3 xe](https://kieuducthien-art.github.io/COSH/cadence.html?version=27) · [Báo cáo PDF](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Bản HTML](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.html) · [Tái lập](ARCHITECTURE.md#timed-5ac)

Bản này giữ các trọng số Double-DQN đã học ở 5AC.24. Xe kiểm tra thời hạn qua vùng kệ, có thể chờ một nhịp để tránh lùi và cân nhắc chi phí của cả chuyến khi nhận thêm đơn. Năm phương án cùng gặp lửa dây chuyền và năm người đi bộ. Hai phiên bản 5AC có thể tăng tốc.

- [240 kho mới, nhóm E](results/p5ac_timed_independent.csv) · Đội giao 22.380 điểm (-2.149 so với 5O), fill 628 kiện (-4 so với 5S). So với 5AB, chênh -30 chuyến rỗng và -2.052,5 mana. Xe về cửa 890/896 chuyến, hoàn tất 77/91 lượt chuyển việc. Ghi nhận 6 xe cháy, 0 xe chạm 0 mana và 0 xung đột.
- [1.920 kho đã dùng để phát triển](results/p5ac_timed_dev.csv) · Đội giao 179.231 điểm (+661 so với 5O), fill 5.138 kiện (+9 so với 5S). So với 5AB, chênh -408 chuyến rỗng và -1.339 mana. Xe về cửa 7.254/7.254 chuyến, hoàn tất 561/616 lượt chuyển việc. Ghi nhận 0 xe cháy, 0 xe chạm 0 mana và 0 xung đột.

Xem [bảng theo khoảng cách và công việc](results/p5ac_timed_panel.csv) và [khoảng 95% trên nhóm E](results/p5ac_timed_intervals.csv). Hai chế độ của cùng một kho được ghép cặp khi tính độ bất định.

**5AC.27R · Thu xe khi lửa lan nhanh** · [Nhóm E sau sửa](https://kieuducthien-art.github.io/COSH/rolling.html?stage=27&sample=review) · [Đối chiếu trước và sau](https://kieuducthien-art.github.io/COSH/cadence.html?version=27r&ref=5AC.27&seed=1153150&mode=mixed&tick=12) · [Phân tích sự cố](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=116)

Bốn kho thuộc nhóm E có xe cháy với 5AC.27. Bản sửa dùng kết quả quan sát tại các kho này nên cả hai bảng dưới đây đều là kết quả chạy lại.

- 240 kho nhóm E · Đội giao 21.907 điểm (-2.622 so với 5O), fill 627 kiện (-5 so với 5S). So với 5AB, chênh -27 chuyến rỗng và -2.292,5 mana. Xe về cửa 896/896 chuyến, hoàn tất 74/89 lượt chuyển việc. Ghi nhận 0 xe cháy, 0 xe chạm 0 mana và 0 xung đột.
- 1.920 kho ban đầu · Đội giao 172.437 điểm (-6.133 so với 5O), fill 5.108 kiện (-21 so với 5S). So với 5AB, chênh -348 chuyến rỗng và -3.574 mana. Xe về cửa 7.254/7.254 chuyến, hoàn tất 553/614 lượt chuyển việc. Ghi nhận 0 xe cháy, 0 xe chạm 0 mana và 0 xung đột.

**5AC.26R · Chạy lại sau sửa** · [Dashboard 1.920 kho](https://kieuducthien-art.github.io/COSH/rolling.html?stage=26&sample=retest) · [Phát lại trước và sau](https://kieuducthien-art.github.io/COSH/cadence.html?version=26r&mode=pick&tick=16) · [Báo cáo trang 112](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=112)

Ở kho 1143102, xe đã lấy hàng trị giá 73 điểm ở nhịp 16. Bản sửa từ chối chuyến đi xa kế tiếp khi lối về thu hẹp. Trên [3.840 lượt chạy lại](results/p5ac_quote_retest.csv), 7.287/7.287 chuyến về cửa, 558/618 lượt chuyển việc hoàn tất, không ghi nhận cháy, cạn pin hoặc xung đột. Giao 177.114 điểm, thấp hơn 5O 1.456. Fill 5.152 kiện, hơn 5S 23. So với 5AB, giảm 384 chuyến rỗng và tiết kiệm 707 mana. Bản sửa được đánh giá độc lập cùng 5AC.27 trên nhóm E.

**5AC.26 · Xuất xe và chuyển đơn cho xe sắp rảnh** · [Dashboard](https://kieuducthien-art.github.io/COSH/rolling.html?stage=26) · [Phát lại 3 xe](https://kieuducthien-art.github.io/COSH/cadence.html?version=26) · [Báo cáo 5AC](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Bảng số liệu](results/p5ac_quote_panel.csv) · [Tái lập](ARCHITECTURE.md#quote-5ac)

Ba mạng Double-DQN giữ trọng số từ 5AC.24. Bản này điều chỉnh giá nhận đơn và kiểm tra thời gian quay về qua các lối hẹp. Nhóm D gồm 240 kho mới, 40 kho ở mỗi khoảng cách 13–18 ô, chạy hai chế độ với cùng lịch người và lửa giữa các phương án. 5AC có tăng tốc, các mốc cũ giữ cơ chế di chuyển gốc.

| Nhóm D · 480 lượt mỗi bản | Điểm giao | Kiện fill | Về rỗng | Mana | Xe cháy | Pin về 0 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5O | 24.574 | 657 | 300 | 52.655,5 | 69 | 0 |
| 5S | 19.367 | 658 | 289 | 44.350 | 42 | 0 |
| 5AB | 16.375 | 636 | 112 | 34.526 | 22 | 0 |
| 5AC.25T | 21.991 | 656 | 66 | 34.319 | 2 | 0 |
| 5AC.26 | 23.317 | 650 | 72 | 34.536,5 | 1 | 0 |

**Kiểm tra độc lập.** Giao -1.257 điểm so với 5O, fill -8 kiện so với 5S. So với 5AB, số chuyến về rỗng chênh -40, năng lượng chênh +10,5 mana. Đội hoàn thành 75/86 lượt chuyển việc, về cửa 917/918 chuyến, có 1 xe cháy, 0 xe chạm 0 mana và 0 xung đột.

**Chạy lại 1.680 kho đã biết.** Giao -812 điểm so với 5O, fill +11 kiện so với 5S. So với 5AB, số chuyến về rỗng chênh -340, năng lượng chênh -1.928 mana. Đội hoàn thành 474/522 lượt chuyển việc, về cửa 6.340/6.340 chuyến, có 0 xe cháy, 0 xe chạm 0 mana và 0 xung đột.

Xem [khoảng 95%](results/p5ac_quote_intervals.csv) và [phân tích theo khoảng cách](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=111). Kết quả thử nghiệm không bảo đảm mọi kho đều an toàn.

**5AC.25 · Chi phí chuyển việc và dự phòng lối về** · [Dashboard](https://kieuducthien-art.github.io/COSH/rolling.html?stage=25) · [Báo cáo PDF 112 trang](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Dữ liệu](results/p5ac_remaining_panel.csv) · [Tái lập](ARCHITECTURE.md#remaining-5ac)

Bốn bản dùng lại ba mạng Double-DQN đã huấn luyện ở 5AC.24. Mỗi kho có ba xe, năm người đi bộ và lửa cách cửa 13–18 ô. Mỗi xe có 200 mana. Nhịp tăng tốc đi hai ô tốn 2 mana, mỗi góc 90° tốn thêm 0,5. Lửa trong bán kính Manhattan 1 kích hoạt hàng dễ cháy, gây cháy trong bán kính 2 và có thể kích hoạt kệ kế tiếp.

| Chạy lại 1.680 kho × 2 chế độ | Điểm giao | Kiện fill | Về rỗng | Mana | Xe cháy | Pin về 0 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5O | 153.996 | 4.586 | 2.113 | 359.339,5 | 525 | 6 |
| 5S | 123.664 | 4.471 | 2.109 | 300.113,5 | 371 | 0 |
| 5AB | 104.369 | 4.339 | 851 | 231.976 | 169 | 2 |
| 5AC.25S | 150.086 | 4.511 | 471 | 230.775 | 2 | 0 |
| 5AC.25T | 146.860 | 4.511 | 474 | 229.700 | 0 | 0 |

5AC.25T giao ít hơn 5O 7.136 điểm, vượt 5S 40 kiện fill và tiết kiệm 2.276 mana so với 5AB. Cả 6.244 chuyến về cửa, 661/732 lượt chuyển việc thành công. Ở đợt 25, bản T chỉ chạy trên các kho đã biết. Kết quả kiểm tra độc lập trước sửa ở trang 105–107 và kết quả chạy lại ở trang 108.

Xem các ca [lấy thêm đơn ở lối bắc](https://kieuducthien-art.github.io/COSH/cadence.html?version=25r&ref=5AC.25&seed=1113170&tick=21), [ba kệ bùng](https://kieuducthien-art.github.io/COSH/cadence.html?version=25&ref=5AC.25R&seed=1123068&mode=pick&tick=6) và [lối đông thu hẹp](https://kieuducthien-art.github.io/COSH/cadence.html?version=25t&ref=5AC.25S&seed=1133064&mode=pick&tick=18).

**5AC.24 · Định giá đơn ghép trên đường về** · [Dashboard](https://kieuducthien-art.github.io/COSH/rolling.html?stage=24) · [Báo cáo 112 trang](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=102) · [Số liệu](results/p5ac_tour_value_panel.csv) · [Tái lập](ARCHITECTURE.md#tour-value-5ac)

Huấn luyện tiếp ba mạng Double-DQN trên 512 kho, chọn trọng số ở lượt 256 bằng 64 kho riêng. Trên 960 kho phát triển khác, mỗi kho chạy hai chế độ, bản 5AC.24 vượt 5O 1.457 điểm giao nhưng có hai xe cháy. Bản 5AC.24R kiểm tra thời gian qua lối đông trước khi cho xe đã có hàng đi xa hơn và điều chỉnh cách chọn đơn. Các bản thử dùng cùng lịch lửa, kệ dễ cháy và người đi bộ với các mốc. Chưa đánh giá độc lập sau sửa.

| Bản | Điểm giao | Kiện fill | Rỗng | Mana | Cháy | Pin về 0 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5O | 90.934 | 2.643 | 1.154 | 208.117,5 | 282 | 4 |
| 5S | 71.983 | 2.571 | 1.163 | 172.927 | 213 | 0 |
| 5AB | 60.874 | 2.494 | 467 | 134.388,5 | 92 | 1 |
| 5AC.24 | 92.391 | 2.512 | 296 | 136.882 | 2 | 0 |
| 5AC.24R | 90.315 | 2.600 | 322 | 139.168 | 0 | 0 |

Ở 5AC.24R, **3.641/3.641 chuyến về cửa**, 396/428 lượt chuyển giao hoàn tất, 1.218 lần đổi đường tránh người và 0 xung đột. Fill cao hơn 5S 29 kiện và số chuyến rỗng ít hơn 5AB 145 chuyến. Giao thấp hơn 5O 619 điểm, mana cao hơn 5AB 4.779,5. Phát lại mặc định vẫn dùng 5AC.22.

**5AC.23 · Thử nghiệm thời hạn về cửa** · [Dashboard theo khoảng cách và chế độ](https://kieuducthien-art.github.io/COSH/rolling.html) · [Báo cáo 112 trang](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=100) · [Dữ liệu](results/p5ac_rolling_comparison.csv) · [Tái lập](ARCHITECTURE.md#rolling-5ac)

Bốn phương án dùng lại trọng số Double-DQN của 5AC.22, thay cách kiểm tra đường về và định giá đơn. Trên **960 kho đã biết, mỗi kho chạy hai chế độ**, phương án dự phòng lối đông hoàn tất 406/439 lượt chuyển giao. Cả 3.652 chuyến đều về cửa. Ghi nhận 1.239 lần đổi đường tránh người, không có xung đột, xe cháy hoặc cạn pin.

| Phương án | Giá trị giao | Kiện fill | Về rỗng | Mana | Cháy | Pin về 0 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5O | 90.934 | 2.643 | 1.154 | 208.117,5 | 282 | 4 |
| 5S | 71.983 | 2.571 | 1.163 | 172.927 | 213 | 0 |
| 5AB | 60.874 | 2.494 | 467 | 134.388,5 | 92 | 1 |
| 5AC.22 | 70.353 | 2.466 | 193 | 121.750 | 0 | 0 |
| 5AC.23 dự phòng | 86.900 | 2.585 | 332 | 135.782 | 0 | 0 |

**Đã vượt 5S 14 kiện fill và giảm 135 chuyến rỗng so với 5AB.** Giá trị giao còn thấp hơn 5O 4.034 điểm và mana cao hơn 5AB 1.393,5. Riêng nhóm 18 ô hụt 4.406 điểm so với 5O. Kết quả có tính cả ca lỗi và chỉ dùng để phát triển. Bản phát lại mặc định vẫn là 5AC.22.

**5AC.22 · Xuất xe, chuyển đơn và đi vòng qua đầu kệ** · [Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#vong-dau-ke) · [Phát lại](https://kieuducthien-art.github.io/COSH/cadence.html?version=22) · [Báo cáo PDF 112 trang](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [HTML](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.html) · [Tái lập](ARCHITECTURE.md#clearance-5ac)

Huấn luyện lại ba mạng Double-DQN trên 512 ca. Thêm thời điểm qua lối hẹp và lợi ích giao việc cho xe khác vào đầu vào mạng phân công. Khi đường về đi sát lửa, xe có thể lùi một ô để vòng qua đầu kệ. [Xem R1 giữ được kiện 27 điểm](https://kieuducthien-art.github.io/COSH/cadence.html?version=outer&tick=20).

**240 kho độc lập trước lần sửa cuối**. 5AC.22 giao 17.226 điểm, fill 620 kiện, có 55 chuyến rỗng, dùng 30.448,5 mana, hai xe cháy, không xe cạn pin. [Kết quả độc lập](results/p5ac_clearance_blind.csv) · [Khoảng tin cậy](results/p5ac_clearance_blind_paired.csv) · [Lối đông bị chặn](https://kieuducthien-art.github.io/COSH/cadence.html?version=outer&seed=1103023&tick=21) · [Kệ bùng sát R2](https://kieuducthien-art.github.io/COSH/cadence.html?version=outer&seed=1103213&tick=14)

**Bảng sau sửa chạy lại chính 240 kho trên**, mỗi kho hai chế độ, năm đội với ba xe mỗi đội. Đây là dữ liệu đã biết. Mỗi khoảng cách từ 13 đến 18 ô có 40 kho. Các đội gặp cùng năm người và lửa dây chuyền Manhattan 1 → 2. Hai bản 5AC có tăng tốc 1,5× giá 2 mana mỗi nhịp tăng tốc trước phí xoay.

| Bản | Điểm giao | Kiện fill | Chuyến rỗng | Mana | Cháy | Cạn pin | Tổng điểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 22.134 | 659 | 314 | 52.072 | 84 | 0 | 21.706,8 |
| 5S | 17.440 | 663 | 279 | 44.027 | 72 | 0 | 19.097,3 |
| 5AB | 14.804 | 637 | 111 | 34.540 | 39 | 0 | 20.190 |
| 5AC.21 | 16.669 | 592 | 60 | 29.067,5 | 2 | 0 | 25.402,25 |
| 5AC.22 | 17.226 | 614 | 52 | 30.221 | 0 | 0 | 26.483,9 |

So với 5AB, 5AC.22 có +2.422 điểm giao, -23 kiện fill, -59 chuyến rỗng và -4.319 mana. So với 5AC.21, thay đổi là +557 điểm giao, +22 kiện fill, -8 chuyến rỗng và +1.153,5 mana. Chênh lệch giao so với 5O là **-4.908 điểm**. Chênh lệch fill so với 5S là **-49 kiện**.

Đội về cửa 844/844 chuyến, đổi hướng tránh người 318 lần, hoàn thành 104/114 lượt chuyển việc và còn tối thiểu 112/200 mana. Không ghi nhận cháy, cạn pin hay xung đột trên bộ này. Ba đợt thử trước đó đều có xe cháy và đã được đưa vào nhóm phát triển. Xem [fill xa](results/p5ac_clearance_pilot.csv), [lấy xa](results/p5ac_clearance_review.csv) và [ghép sau fill](results/p5ac_clearance_delay.csv). [Từng ca](results/p5ac_clearance_fresh.csv) · [Khoảng tin cậy](results/p5ac_clearance_paired.csv) · [Tổng hợp theo khoảng cách và chế độ](results/p5ac_clearance_comparison.csv)

**5AC.21 · Thử nghiệm bảo vệ lối thoát** · [Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#thu-hoi-don) · [Mô phỏng ba xe](https://kieuducthien-art.github.io/COSH/cadence.html?version=21) · [Báo cáo PDF 95 trang](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [HTML](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.html) · [Tái lập](ARCHITECTURE.md#recovery-5ac)

Giữ trọng số Double-DQN của 5AC.20. Trước khi mở lại đơn, kiểm tra thời hạn qua các ô trên đường đi và lối thoát. Ở góc hẹp, đơn vừa thu hồi do lửa được khóa đến hết ca. [Xem một đơn được giao lại ngay nhịp 4](https://kieuducthien-art.github.io/COSH/cadence.html?version=recall&seed=1043149&tick=4) và [lửa chặn ba xe cùng lúc](https://kieuducthien-art.github.io/COSH/cadence.html?version=recall&seed=1053045&tick=24).

**240 kho độc lập** (1063000–1063239), 40 kho ở mỗi khoảng cách 13–18 ô, mỗi kho hai chế độ với năm người đi bộ. Cả năm đội gặp cùng lửa dây chuyền Manhattan 1 → 2. Hai bản 5AC có tăng tốc 1,5× giá 2 mana mỗi nhịp tăng tốc trước phí xoay.

| Bản | Điểm giao | Kiện fill | Chuyến rỗng | Mana | Cháy | Cạn pin | Tổng điểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 22.319 | 666 | 305 | 51.479,5 | 97 | 1 | 20.791,05 |
| 5S | 18.144 | 640 | 287 | 43.859,5 | 54 | 0 | 21.158,05 |
| 5AB | 15.184 | 630 | 117 | 32.907 | 25 | 0 | 21.993,3 |
| **5AC.20** | 18.352 | 645 | 64 | 31.233 | 0 | 0 | **28.128,7** |
| 5AC.21 | 16.823 | 594 | 71 | 29.069 | 0 | 0 | 25.796,1 |

5AC.21 đưa cả 822 chuyến về cửa, đổi hướng tránh người 241 lần, pin thấp nhất 100/200 mana và hoàn thành 87/97 lượt chuyển việc. Không ghi nhận cháy, cạn pin hay xung đột ở bản cuối trên bộ này. So với 5AB, tăng 1.639 điểm giao, giảm 46 chuyến rỗng và 3.838 mana, giảm 36 fill.

5AC.20 vẫn dẫn đầu tổng điểm trên bộ mới. 5AC.21 không xuất xe trong 90 ca, nhiều hơn 24 ca. Đội cần thêm 5.497 điểm giao và 47 kiện fill để vượt 5O và 5S. Khi chỉ tắt kiểm tra bổ sung ở lối đông, đội giao thêm 2.676 điểm và 49 kiện fill với 3.367 mana tăng thêm. Cấu hình đó từng mất 8 xe trên nhóm thử trước. [Từng ca](results/p5ac_recovery_fresh.csv) · [Bỏ kiểm tra bổ sung](results/p5ac_recovery_without.csv) · [Khoảng tin cậy](results/p5ac_recovery_paired.csv)

**5AC.20 · Xuất xe để ghép đơn và bảo vệ lối về phía bắc** · [Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#xuat-xe-ghep-don) · [Mô phỏng cùng nhịp](https://kieuducthien-art.github.io/COSH/cadence.html?version=20) · [Báo cáo · trang 88–91](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Bản HTML](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.html) · [Tái lập](ARCHITECTURE.md#launch-5ac)

Huấn luyện lại ba mạng Double-DQN để phân công đơn, chọn số xe hoạt động và quyết định sạc. Khi xe đầu định chờ, đội xét thêm đơn ghép có rủi ro tay không dưới 27%. Xe tính cả thời gian nhường đường ở hai làn người đi bộ phía bắc. [Xem R2 bỏ chuyến bị lửa chặn](https://kieuducthien-art.github.io/COSH/cadence.html?version=north&seed=1013067&tick=1).

Trên **120 kho độc lập** (1023000–1023119), mỗi bản chạy 240 ca gồm chỉ lấy và lấy kèm fill, ba xe, năm người, lửa cách cửa 13–18 ô. Kệ dễ cháy trong bán kính Manhattan 1 bùng lửa ra bán kính 2 và có thể kích hoạt kệ tiếp theo. Hai bản 5AC dùng tăng tốc 1,5×, tốn 2 mana cho nhịp tăng tốc trước phí xoay. 5O, 5S và 5AB giữ cách di chuyển cũ.

| Bản | Điểm giao | Kiện fill | Chuyến rỗng | Mana | Cháy | Cạn pin | Tổng điểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 9.703 | 332 | 149 | 24.985,5 | 35 | 1 | 10.344,45 |
| 5S | 8.331 | 316 | 155 | 21.068 | 13 | 0 | 11.244,2 |
| 5AB | 6.651 | 303 | 67 | 16.123,5 | 8 | 0 | 10.298,65 |
| 5AC.19 | 7.825 | 310 | 35 | 15.230 | 0 | 0 | 12.502 |
| **5AC.20** | **7.998** | **313** | **36** | **15.769** | **0** | **0** | **12.681,1** |

Cả 433 chuyến 5AC.20 về cửa, pin thấp nhất 116/200 mana, 134 lần đổi hướng tránh người, không ghi nhận xung đột. Hoàn tất 38/44 lượt chuyển việc. So với 5AB, giao thêm 1.347 điểm, tăng 10 kiện fill, giảm 31 chuyến rỗng và 354,5 mana. Khoảng tin cậy 95% của chênh lệch mana theo kho vẫn chứa 0.

So với 5AC.19 trên cùng bộ thử, đội tăng 173 điểm giao và 3 kiện fill, tăng 1 chuyến rỗng và 539 mana. Để **vượt** hai mốc riêng còn cần thêm 1.706 điểm giao và 4 kiện fill. [Từng ca](results/p5ac_launch_fresh.csv) · [Chuyển việc](results/p5ac_launch_events.csv) · [Khoảng tin cậy](results/p5ac_launch_paired.csv)

**5AC.19 · Dự báo chuyến tay không** · [Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#du-bao-tay-khong) · [Mô phỏng 3 xe](https://kieuducthien-art.github.io/COSH/cadence.html?version=19) · [Báo cáo · trang 84–87](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Bản HTML](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.html) · [Tái lập](ARCHITECTURE.md#departure-5ac)

Giữ ba mạng Double-DQN của 5AC.18, thêm mô hình dự báo khả năng xe quay lại mà chưa giao hoặc fill. Khi xác suất từ 44% trở lên, bộ điều phối giảm điểm xuất xe cho đơn fill đó. Đội giữ cách phân công cũ ở ca chỉ lấy và khi cả hai lối về đều hẹp.

Trên **120 kho mới** (1003000–1003119), mỗi bản chạy 240 ca. Mỗi khoảng cách lửa 13–18 ô có 20 kho. Năm đội dùng cùng bản đồ, đơn hàng, năm người di chuyển và kệ dễ cháy. Robot 5AC có thể đi ba ô trong hai nhịp, nhịp tăng tốc tốn 2 mana trước phí xoay.

| Bản | Điểm giao | Kiện fill | Chuyến rỗng | Mana | Xe cháy | Tổng điểm |
|---|---:|---:|---:|---:|---:|---:|
| 5O | 10.314 | 317 | 165 | 25.548 | 31 | 10.999,2 |
| 5S | 7.499 | 315 | 163 | 21.022 | 22 | 9.496,8 |
| 5AB | 6.725 | 295 | 66 | 16.059 | 6 | 10.419,1 |
| 5AC.18 | 8.389 | 311 | 39 | 15.333 | 0 | 13.075,7 |
| **5AC.19** | **8.388** | **313** | **30** | **15.211** | **0** | **13.126,9** |

Cả 427 chuyến 5AC.19 về cửa. Xe đổi hướng tránh người 126 lần, pin thấp nhất 107/200 mana, không ghi nhận cháy, cạn pin hoặc xung đột. Hoàn thành 44/48 lượt chuyển việc. So với 5AB, đội giao thêm 1.663 điểm, tăng 18 kiện fill, giảm 36 chuyến rỗng và tiết kiệm 848 mana. Khoảng tin cậy 95% của chênh lệch mana theo kho còn chứa 0. Đội cần thêm 1.927 điểm giao để vượt 5O và 3 kiện fill để vượt 5S.

So với 5AC.18 trên **cùng bộ thử**, đội giảm 9 chuyến rỗng và 122 mana, tăng 2 fill và mất 1 điểm giao. Xem [hai chuyến rỗng tránh được](https://kieuducthien-art.github.io/COSH/cadence.html?version=19&seed=1003021&ref=5AC.18&tick=8), [24 điểm tăng thêm](https://kieuducthien-art.github.io/COSH/cadence.html?version=19&seed=1003053&ref=5AC.18&tick=8) và [25 điểm bỏ lỡ](https://kieuducthien-art.github.io/COSH/cadence.html?version=19&seed=1003084&ref=5AC.18&tick=8). [Từng ca](results/p5ac_departure_fresh.csv) · [Khoảng tin cậy](results/p5ac_departure_paired.csv)

**5AC.18 · Khi nào nên chuyển đơn cho xe sắp rảnh?** · [Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#chi-phi-chuyen-viec) · [Phát lại cùng 5AB](https://kieuducthien-art.github.io/COSH/cadence.html?version=18&seed=993006&tick=15) · [Báo cáo · trang 79–83](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Bản HTML](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.html) · [Tái lập](ARCHITECTURE.md#peer-cost-5ac)

Ba xe cùng dùng một cửa. Double-DQN ước lượng chi phí nhận thêm kiện từ vị trí xe sắp xong việc. Trước khi xuất xe hoặc ghép đơn, đội kiểm tra thời gian qua cụm kệ dễ cháy. [Xem R2 trả hai kiện trước khi lửa chặn lối](https://kieuducthien-art.github.io/COSH/cadence.html?version=reserve&seed=903034&mode=pick&tick=23).

Trên **120 kho mới** (993000–993119), mỗi bản chạy 240 ca, gồm cả chỉ lấy và lấy kèm fill. Cứ mỗi khoảng cách lửa 13–18 ô có 20 kho. Năm bản dùng cùng luật cháy dây chuyền Manhattan 1 → 2 và tăng tốc 1,5× giá 2 mana.

| Bản | Điểm giao | Kiện fill | Chuyến tay không | Mana | Xe cháy | Tổng điểm |
|---|---:|---:|---:|---:|---:|---:|
| 5O | 11.655 | 327 | 146 | 24.974 | 48 | 10.897,6 |
| 5S | 9.239 | 328 | 142 | 21.259,5 | 32 | 10.473,05 |
| 5AB | 7.963 | 313 | 57 | 16.243 | 18 | 10.798,7 |
| 5AC.17 | 9.566 | 335 | 42 | 16.713 | 0 | 14.594,7 |
| **5AC.18** | **10.191** | **338** | **37** | **16.866** | **0** | **15.264,4** |

Cả 479 chuyến 5AC.18 về cửa. Xe đổi hướng tránh người 135 lần, không ghi nhận xung đột hoặc cạn pin. Mức thấp nhất là 114/200 mana. Đội giao thêm 2.228 điểm và giảm 20 chuyến rỗng so với 5AB, dùng thêm 623 mana. Riêng ca chỉ lấy tiết kiệm 11,5 mana. Ca lấy kèm fill dùng thêm 634,5 mana.

Đội vượt 5S 10 kiện fill trên mẫu này. Khoảng tin cậy 95% của chênh lệch fill và mana theo kho đều chứa 0. Còn thiếu 1.465 điểm để vượt 5O. Riêng nhóm 18 ô chiếm 70,4% phần hụt, nổi bật là [kho 993053](https://kieuducthien-art.github.io/COSH/cadence.html?version=18&seed=993053&mode=pick&ref=5O) và [kho 993095](https://kieuducthien-art.github.io/COSH/cadence.html?version=18&seed=993095&mode=pick&ref=5O). [Số liệu từng ca](results/p5ac_peer_fresh.csv) · [Khoảng tin cậy](results/p5ac_peer_paired.csv)

**5AC.17 · Ghép đơn và điều phối ba xe khi có lửa dây chuyền** · [Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#chi-phi-ghep-don) · [Phát cùng 5AB, 5O, 5S hoặc 5AC.16](https://kieuducthien-art.github.io/COSH/cadence.html?version=17) · [Báo cáo · trang 74–78](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Bản HTML](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.html) · [Tái lập](ARCHITECTURE.md#tour-cost-5ac)

Mỗi xe có 200 mana. Tăng tốc 1,5× cho phép đi ba ô trong hai nhịp thông thoáng. Nhịp đi hai ô tốn 2 mana, xoay 90° cộng 0,5. Lửa cách kệ dễ cháy một ô Manhattan kích hoạt vùng cháy bán kính hai ô, có thể kích hoạt tiếp trong cùng nhịp. Đội tránh năm người di chuyển và dùng chung một cửa.

**120 kho mới từ 983000 đến 983119**. Mỗi khoảng cách 13–18 ô có 20 kho. Mỗi kho chạy hai chế độ chỉ lấy và lấy kèm fill. Các đối chứng giữ chính sách gốc. Mạng phân công mới có 260 đầu vào, dùng trong 10 kho được chọn theo hình học khi báo động. 110 kho còn lại dùng 5AC.16 với kiểm tra kệ bổ sung cho 10 ca chỉ lấy.

| 240 ca mỗi bản | Giao | Fill | Tay không | Mana | Cháy | Dừng vì thiếu pin | Tổng điểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 11.121 | 330 | 149 | 24.622,5 | 26 | 1 | 12.658,75 |
| 5S | 9.364 | 332 | 133 | 21.451 | 21 | 0 | 11.758,9 |
| 5AB | 8.107 | 323 | 63 | 16.716,5 | 7 | 0 | 12.195,35 |
| 5AC.16 | 8.581 | 327 | 37 | 15.525 | 0 | 0 | 13.568,5 |
| **5AC.17** | **8.624** | **325** | **35** | **15.423** | **0** | **0** | **13.581,7** |

5AC.17 giao thêm 517 điểm, tăng 2 fill, giảm 28 chuyến rỗng và tiết kiệm 1.293,5 mana so với 5AB. Cả 439 chuyến về cửa, pin thấp nhất 108 mana, 151 lần đổi hướng tránh người, không ghi nhận xung đột. Đội hoàn thành 53/60 lần chuyển việc. Mức tiết kiệm mana chưa ổn định theo khoảng tin cậy 95%. Xe 5O tại 983011 dừng ở 0,5 mana, do đó cột `depleted` bằng 1 còn `zero` bằng 0.

**Chưa vượt hai mốc**. Cần thêm 2.498 điểm giao để vượt 5O và 8 kiện fill để vượt 5S. Trong 47 ca 5AC.17 giữ toàn bộ xe ở cửa, 5O giao 1.046 điểm và mất bảy xe. Xem [ca 5O giao thêm 122 điểm](https://kieuducthien-art.github.io/COSH/cadence.html?version=17&ref=5O&seed=983084&mode=pick&tick=8) và [ca 5O mất một xe](https://kieuducthien-art.github.io/COSH/cadence.html?version=17&ref=5O&seed=983024&mode=pick&tick=8).

[Theo khoảng cách](results/p5ac_tour_comparison.csv) · [Từng lượt](results/p5ac_tour_fresh_selected.csv) · [Chuyển việc](results/p5ac_tour_fresh_selected_events.csv) · [Khoảng tin cậy](results/p5ac_tour_paired.csv) · [Giới hạn chọn chính sách](results/p5ac_tour_ceiling.csv)

**5AC.16 · Có đủ thời gian ghép thêm đơn ở lối phía đông?** · [Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-loi-dong) · [Phát 5AB và 5AC.16](https://kieuducthien-art.github.io/COSH/cadence.html?version=16) · [Báo cáo · trang 69–73](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Bản HTML](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.html) · [Tái lập](ARCHITECTURE.md#east-return-5ac)

Ba xe dùng chung cửa và tránh năm người trong kho có kệ dễ cháy. Mỗi xe có 200 mana. Lửa tới cách kệ một ô Manhattan kích hoạt vùng cháy bán kính hai ô, có thể lan tiếp trong cùng nhịp. Tăng tốc đi ba ô trong hai nhịp thông thoáng, nhịp đi hai ô tốn 2 mana, chi phí xoay tính riêng.

**120 kho mới** từ 963000 đến 963119, mỗi khoảng cách 13–18 ô có 20 kho. Tất cả phương án đều chạy cả hai chế độ ở từng kho.

| 240 lượt mỗi bản | Giao | Fill | Tay không | Mana | Cháy | Cạn | Tổng điểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 11.538 | 313 | 178 | 25.066,5 | 23 | 0 | 12.991,35 |
| 5S | 8.877 | 312 | 159 | 21.078 | 16 | 0 | 11.409,2 |
| 5AB | 7.524 | 290 | 53 | 15.616,5 | 6 | 0 | 11.162,35 |
| 5AC.15 | 9.101 | 309 | 57 | 16.188 | 0 | 0 | 13.662,2 |
| 5AC.16 | 9.156 | 306 | 47 | 15.601 | 0 | 0 | 13.715,9 |

5AC.16 giao 9.156 điểm, fill 306 kiện, tổng 13.715,9 điểm. So với 5AB, tăng 1.632 điểm giao, giảm 6 chuyến rỗng và 15,5 mana. Cả 436 chuyến về cửa, không ghi nhận cháy, cạn pin hoặc xung đột. Đội hoàn tất 56/62 lần chuyển giao. Còn kém 5O 2.382 điểm giao và 5S 6 kiện fill. Khoảng tin cậy 95% của chênh lệch tổng điểm với 5AB là +10,48 đến +33,24 điểm mỗi kho. Khoảng của chênh lệch mana và số chuyến rỗng vẫn chứa 0.

[So sánh theo khoảng cách](results/p5ac_east_comparison.csv) · [Từng lượt](results/p5ac_east_fresh.csv) · [Chuyển giao](results/p5ac_east_fresh_events.csv) · [Khoảng tin cậy](results/p5ac_east_paired.csv)

**5AC.15 · Kiểm tra lối về trước khi nhận đơn** · [Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-cua-kho) · [Phát 5AB và 5AC.15](https://kieuducthien-art.github.io/COSH/cadence.html?version=15) · [Báo cáo · trang 65–68](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Bản HTML](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.html) · [Tái lập](ARCHITECTURE.md#return-window-5ac)

Ba xe dùng chung cửa, tránh năm người và tính thời gian còn lại để qua từng ô trên đường về khi lửa có thể kích hoạt cụm kệ. Kết quả dưới đây dùng 120 kho độc lập, mỗi khoảng cách ban đầu 13–18 ô có 20 kho. Mỗi kho chạy cả chế độ chỉ lấy và lấy kèm fill.

| 240 lượt mỗi bản | Giao | Fill | Tay không | Mana | Cháy | Cạn | Tổng điểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 11.320 | 318 | 158 | 25.827 | 29 | 0 | 12.197,30 |
| 5S | 8.533 | 316 | 156 | 21.012 | 17 | 0 | 11.051,80 |
| 5AB | 8.142 | 312 | 62 | 17.107,5 | 6 | 0 | 12.071,25 |
| 5AC.14 | 9.292 | 331 | 48 | 17.167 | 0 | 0 | 14.195,30 |
| **5AC.15** | **9.187** | **333** | **39** | **16.906** | **0** | **0** | **14.156,40** |

5AC.15 vượt 5S 17 kiện fill nhưng còn thiếu 2.133 điểm giao so với 5O. Đội giảm 23 chuyến rỗng và 201,5 mana so với 5AB. So với 5AC.14 trên cùng mẫu, đội giảm 9 chuyến rỗng và 261 mana, tăng 2 fill, đồng thời giảm 105 điểm giao. [Khoảng tin cậy 95%](results/p5ac_window_paired.csv) của chênh lệch fill và mana so với các mốc mục tiêu đều chứa 0.

Cả 463 chuyến về cửa, pin thấp nhất còn 124/200. Xe đổi hướng tránh người 156 lần. 59 trong 70 lần chuyển việc hoàn tất, đóng góp 1.877 điểm đã nằm trong tổng giao. [Dữ liệu gốc](results/p5ac_window_fresh.csv) · [Sổ chuyển việc](results/p5ac_window_fresh_events.csv) · [Báo cáo từ trang 65](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=65)

**5AC.14 · Dự báo thời điểm qua giao điểm và né người** · [Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-giao-diem) · [Phát lại 120 kho mới](https://kieuducthien-art.github.io/COSH/cadence.html?version=14) · [Năm kho trước và sau sửa](https://kieuducthien-art.github.io/COSH/cadence.html?version=aisle) · [Báo cáo PDF 64 trang](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Bản HTML](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.html) · [Tái lập](ARCHITECTURE.md#passage-5ac)

Đợt 14 huấn luyện tiếp ba mạng Double-DQN trong 384 tập. Xe dự báo giờ qua lối hẹp trên đường về, chỉ nhận chuyển giao có lợi ích ròng dương và có thể rẽ vào lối ngang khi hai người đi sát nhau. Kết quả dưới đây dùng cùng 120 kho độc lập, 20 kho cho mỗi khoảng cách lửa ban đầu 13–18 ô. Mỗi kho có ba xe, năm người và hai chế độ chỉ lấy hoặc lấy + fill.

| 240 lượt mỗi bản | Giao | Fill | Tay không | Mana | Cháy | Cạn | Tổng điểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 9.702 | 322 | 135 | 25.068,5 | 56 | 0 | 8.035,15 |
| 5S | 7.907 | 291 | 159 | 20.396 | 29 | 0 | 8.787,4 |
| 5AB | 7.147 | 295 | 58 | 16.737,5 | 11 | 0 | 10.273,25 |
| 5AC.13 | 8.176 | 286 | 50 | 14.635 | 2 | 0 | 12.232,5 |
| **5AC.14** | **8.009** | **286** | **58** | **14.934** | **0** | **0** | **12.235,6** |

Cả 425 chuyến đều về cửa, pin thấp nhất còn 127/200. Xe đổi hướng tránh người 160 lần. 52/62 lần chuyển giao thành công đóng góp 1.670 điểm đã tính trong tổng giao. So với 5AB, đội giao thêm 862 điểm, giảm 1.803,5 mana và có cùng số chuyến tay không. Còn thiếu 1.693 điểm giao so với 5O và 5 kiện fill so với 5S. So với 5AC.13, đội tránh được hai lần cháy nhưng giao ít hơn 167 điểm và dùng thêm 299 mana. [Dữ liệu gốc](results/p5ac_passage_fresh.csv) · [Khoảng tin cậy](results/p5ac_passage_intervals.csv)

**5AC.13 · Dự báo trước khi xuất xe** · [Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-du-bao) · [Phát 120 kho độc lập](https://kieuducthien-art.github.io/COSH/cadence.html?version=13test) · [Kho 892009 trước và sau sửa](https://kieuducthien-art.github.io/COSH/cadence.html?version=convoy) · [Báo cáo · trang 57–60](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Bản HTML](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.html) · [Tái lập](ARCHITECTURE.md#horizon-5ac)

Trước khi ba xe rời cửa, bộ điều phối thử ba phương án trên hai diễn biến giả lập. Khi nhận thêm đơn, xe tính cả thời gian nhường đường cho xe cùng lối. Các mạng Double-DQN giữ trọng số 5AC.12. Nhóm dưới đây gồm 120 kho mới, mỗi khoảng cách lửa ban đầu 13–18 ô có 20 kho. Mỗi kho chạy cả chỉ lấy và lấy + fill.

| 240 lượt mỗi bản | Giao | Fill | Tay không | Mana | Cháy | Cạn | Tổng điểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 10.969 | 311 | 134 | 24.652,5 | 52 | 0 | 9.523,75 |
| 5S | 8.759 | 306 | 151 | 20.775 | 28 | 0 | 10.001,5 |
| 5AB | 7.648 | 295 | 52 | 16.871,5 | 24 | 0 | 9.460,85 |
| 5AC.12 | 9.593 | 292 | 43 | 15.438 | 0 | 0 | 13.889,2 |
| **5AC.13** | **9.455** | **291** | **38** | **14.924** | **0** | **0** | **13.782,6** |

5AC.13 giảm 14 chuyến rỗng và 1.947,5 mana so với 5AB. Cả 414 chuyến đã về cửa. Đội đổi hướng tránh người 102 lần, hoàn tất 57/66 lượt chuyển việc và còn ít nhất 119/200 mana. Kết quả vẫn thiếu 1.514 điểm giao so với 5O và 15 kiện fill so với 5S. 5AC.12 có tổng điểm cao hơn 106,6, nên giữ 5AC.13 ở nhánh thử nghiệm. [Dữ liệu từng lượt](results/p5ac_horizon_holdout.csv) · [Khoảng tin cậy theo kho](results/p5ac_horizon_intervals.csv)

**5AC.12 · Chi phí ghép đơn và đường về** · [Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-chi-phi) · [Đối chiếu 5AB](https://kieuducthien-art.github.io/COSH/cadence.html?version=12) · [Sự cố ở kho 890096](https://kieuducthien-art.github.io/COSH/cadence.html?version=edge) · [Báo cáo · trang 52–56](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Tái lập](ARCHITECTURE.md#balance-5ac)

Ba xe dùng Double-DQN để điều phối xuất xe, ghép đơn và xét chuyển giao theo lợi ích ròng. Mạng phân công có thêm 12 đầu vào về chi phí, lối về và xe lân cận. Khi hàng dễ cháy ở cách lửa tối đa một ô Manhattan, vùng bùng cháy lan hai ô Manhattan và có thể kích hoạt kệ tiếp theo ngay trong cùng nhịp. Tăng tốc 1,5× cho phép đi ba ô trong hai nhịp. Nhịp đi hai ô tốn 2 mana, cộng 0,5 mana cho mỗi góc xoay 90°.

| 2.960 kho đã biết, 5.920 lượt mỗi bản | Giao | Fill | Tay không | Mana | Cháy | Cạn | Tổng điểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 273.092 | 8.195 | 3.689 | 629.486 | 838 | 4 | 290.243,4 |
| 5S | 220.993 | 7.874 | 3.650 | 533.617 | 592 | 0 | 265.911,3 |
| 5AB | 184.032 | 7.632 | 1.466 | 409.197,5 | 277 | 2 | 268.052,25 |
| 5AC.11 | 236.083 | 7.939 | 1.158 | 408.156 | 0 | 0 | 354.047,4 |
| **5AC.12** | **236.416** | **7.924** | **1.154** | **407.691** | **0** | **0** | **354.126,9** |

5AC.12 giao thêm 52.384 điểm so với 5AB và fill hơn 5S 50 kiện, còn thiếu 36.676 điểm giao so với 5O. So với 5AC.11, tăng 333 điểm giao, giảm 15 kiện fill, 4 chuyến rỗng và 465 mana. [Khoảng tin cậy 95%](results/p5ac_balance_intervals.csv) cho chênh lệch giao so với 5AC.11, fill so với 5S và mana so với 5AB đều chứa 0.

**Kiểm tra độc lập**. Trong [120 kho đầu](results/p5ac_balance_external.csv), một xe cháy ở 890096. Sau sửa lối phải, [chạy lại](results/p5ac_balance_recheck.csv) không còn xe cháy. Trên [120 kho khác](results/p5ac_balance_confirm.csv), không có xe cháy hoặc cạn pin, giảm 5 chuyến rỗng và 734,5 mana so với 5AB. Giao thấp hơn 5O 2.617 điểm và fill thấp hơn 5S 6 kiện. Các bảng này tách riêng với 2.960 kho trên.

**5AC.11 · Thời gian qua lối về** · [Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-du-phong) · [Phát cùng 5AB](https://kieuducthien-art.github.io/COSH/cadence.html?version=11) · [Báo cáo 51 trang](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=48) · [Tái lập](ARCHITECTURE.md#slack-5ac)

5AC.11 giữ ba mạng Double-DQN của 5AC.10. Trong chế độ chỉ lấy, xe xét các lối ngắn nhất về cửa, trừ thời gian nâng và kiểm tra lại trước khi nhận việc. Chế độ lấy + fill giữ nguyên, kể cả cơ chế chuyển giao theo lợi ích ròng.

| Cùng 5.520 lượt sau sửa | Giao | Fill | Tay không | Mana | Cháy | Cạn | Tổng điểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 253.417 | 7.651 | 3.429 | 587.701,5 | 796 | 4 | 268.066,85 |
| 5S | 205.825 | 7.350 | 3.391 | 498.771 | 552 | 0 | 247.747,9 |
| 5AB | 170.867 | 7.120 | 1.354 | 382.459 | 264 | 2 | 248.621,1 |
| 5AC.10 | 217.991 | 7.394 | 1.150 | 381.365 | 0 | 0 | 327.734,5 |
| **5AC.11** | **220.147** | **7.394** | **1.066** | **380.590** | **0** | **0** | **329.968** |

Giao còn thiếu 33.270 điểm so với 5O. Fill vượt 5S 44 kiện. Đội giảm 288 chuyến rỗng và 1.869 mana so với 5AB. Riêng chỉ lấy có 354 chuyến rỗng, cao hơn 5AB một chuyến. Riêng lấy + fill vẫn dùng hơn 5AB 4.752 mana.

[200 kho mới](results/p5ac_slack_external.csv) ghi nhận một xe cháy, hai xe nữa cháy trong nhóm kiểm tra an toàn riêng. [Sau sửa](results/p5ac_slack_summary.csv), gộp 2.960 kho có đối chứng được 5.920 lượt mỗi bản. Đội giao 236.083 điểm, fill 7.939 kiện, về rỗng 1.158 chuyến, dùng 408.156 mana. Tổng 6.720 lượt tính cả 400 kho an toàn không ghi nhận xe cháy, cạn pin hay xung đột. Pin thấp nhất giảm từ 99 xuống 45/200 so với đợt trước. Đánh giá sau sửa sử dụng lại các kho đã biết.

**5AC.10 · Đường về sau khi ghép đơn** · [Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-thoat) · [Phát 5AB và 5AC.10](https://kieuducthien-art.github.io/COSH/cadence.html?version=10) · [Báo cáo 47 trang](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Tái lập](ARCHITECTURE.md#escape-5ac)

Ba xe, năm người, lửa cách cửa 13–18 ô. Mỗi kho chạy hai chế độ. Bảng cộng 2.760 kho sau sửa, mỗi kho chỉ xuất hiện một lần trong từng chế độ. Mỗi phiên bản có 5.520 lượt.

| Bản | Giao | Fill | Tay không | Mana | Cháy | Cạn | Tổng điểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 253.417 | 7.651 | 3.429 | 587.701,5 | 796 | 4 | 268.066,85 |
| 5S | 205.825 | 7.350 | 3.391 | 498.771 | 552 | 0 | 247.747,9 |
| 5AB | 170.867 | 7.120 | 1.354 | 382.459 | 264 | 2 | 248.621,1 |
| 5AC.9 | 209.197 | 7.393 | 1.172 | 374.405 | 0 | 0 | 319.616,5 |
| **5AC.10** | **217.991** | **7.394** | **1.150** | **381.365** | **0** | **0** | **327.734,5** |

Giao còn thiếu 35.426 điểm so với 5O, trong đó 26.649 điểm ở chế độ chỉ lấy. Fill vượt 5S 44 kiện. So với 5AB, đội giảm 204 chuyến rỗng và 1.094 mana. Chế độ chỉ lấy vẫn có thêm 85 chuyến rỗng và chế độ lấy kèm fill dùng thêm 4.752 mana. [Tách theo chế độ và khoảng cách](results/p5ac_escape_summary.csv).

[Hai xe cháy trong lần đầu trên 200 kho mới](results/p5ac_escape_external.csv). [Lượt sau sửa](results/p5ac_escape_review.csv) không còn độc lập. Khi cộng 400 kho riêng để kiểm tra an toàn, cả 6.320 lượt sau sửa đều không cháy, cạn pin hay xung đột.

**5AC.9 · Lối về dọc biên kho** · [Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-bien) · [Phát 5AB và 5AC.9](https://kieuducthien-art.github.io/COSH/cadence.html?version=9) · [Sự cố kho 810136](https://kieuducthien-art.github.io/COSH/cadence.html?version=buffer&mode=mixed&tick=23) · [Báo cáo 41 trang](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Tái lập](ARCHITECTURE.md#boundary-5ac)

5AC.9 dùng lại các mạng Double-DQN, xét thêm đường biên khi vị trí lửa và kệ cho phép. Xe so sánh thời gian qua lối hẹp với thời gian lửa có thể cắt đường về. Sau một lần mất hàng, xe kiểm tra cụm kệ dễ cháy trước khi nhận đơn thay thế.

| Bản, 5.120 lượt mỗi bản sau sửa | Giá trị giao | Kiện fill | Tay không | Mana | Cháy | Cạn | Tổng điểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 233.965 | 7.108 | 3.184 | 545.947 | 749 | 4 | 246.630,3 |
| 5S | 190.124 | 6.832 | 3.142 | 463.719,5 | 526 | 0 | 227.792,05 |
| 5AB | 157.510 | 6.611 | 1.253 | 354.882 | 253 | 2 | 228.941,8 |
| 5AC.8 | 188.377 | 6.869 | 1.202 | 343.386,5 | 6 | 0 | 290.818,35 |
| 5AC.9 | 193.135 | 6.849 | 1.076 | 346.221 | 0 | 0 | 295.492,9 |

Trên 2.560 kho có đủ đối chứng, 5AC.9 giao hơn 5AB 35.625 điểm, giảm 177 chuyến rỗng và 8.661 mana. Fill hơn 5S 17 kiện. **Giá trị giao còn thấp hơn 5O 40.830 điểm**. So với 5AC.8, đội giao thêm 4.758 điểm và giảm 126 chuyến rỗng, nhưng mất 20 kiện fill và tốn thêm 2.834,5 mana. Riêng các kho có lửa cách cửa 17–18 ô thiếu 22.050 điểm giao so với 5O và 102 kiện fill so với 5S.

[Đợt độc lập 830000–830199](results/p5ac_boundary_external.csv) phát hiện ba xe cháy. Khi [chạy lại cùng 200 kho sau sửa](results/p5ac_boundary_retest.csv), 5AC.9 có 0 xe cháy, 0 xe cạn pin và 510 kiện fill, thấp hơn 5S 11 kiện. Kết quả sau sửa là kiểm tra hồi quy. Xem [tổng hợp từng nhóm](results/p5ac_boundary_summary.csv), [khoảng tin cậy trước sửa](results/p5ac_boundary_intervals.csv) và [các lượt chuyển giao](results/p5ac_boundary_retest_events.csv).

**5AC.8 · Ba xe chọn đơn ở lối hẹp** · [Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-hanh-lang) · [Phát 5AB và 5AC.8](https://kieuducthien-art.github.io/COSH/cadence.html?version=8) · [Báo cáo trang 34–37](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Tái lập](ARCHITECTURE.md#lane-5ac)

5AC.8 huấn luyện thêm ba mạng Double-DQN trong 384 lượt, mở rộng trạng thái phân công với 12 đặc trưng về tuyến đường và chi phí. Khi lấy + fill ở kho có toàn bộ hàng dễ cháy cách mép trên hơn ba ô, bộ điều phối giữ chính sách 5AC.7. Trên 200 kho độc lập từ 790000 đến 790199, mỗi kho chạy hai chế độ. 5AC.8 ghi nhận 0 xung đột và 240 lần đổi hướng tránh người. Pin thấp nhất còn 122/200. Xe nhận đã giao thành công 86/99 lượt chuyển, đóng góp 2.660 điểm trong tổng giao.

| Bản, 400 lượt mỗi bản | Giá trị giao | Kiện fill | Tay không | Mana | Cháy | Cạn | Tổng điểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 18.281 | 570 | 268 | 43.009,5 | 44 | 0 | 20.980,05 |
| 5S | 13.927 | 538 | 253 | 35.533,5 | 34 | 0 | 17.733,65 |
| 5AB | 11.875 | 532 | 110 | 27.942,5 | 18 | 0 | 17.920,75 |
| 5AC.7 | 12.872 | 535 | 87 | 25.212 | 0 | 0 | 21.050,8 |
| 5AC.8 | 13.234 | 547 | 101 | 26.482 | 0 | 0 | 21.525,8 |

Chênh lệch của 5AC.8 so với 5AB là +1.359 điểm giao, +15 kiện fill, -9 chuyến rỗng và -1.460,5 mana. So với 5O, giá trị giao chênh -5.047 điểm. So với 5S, fill chênh +9 kiện. [Từng lượt](results/p5ac_lane_test.csv) · [Khoảng tin cậy](results/p5ac_lane_intervals.csv) · [Sổ chuyển việc](results/p5ac_lane_events.csv)

So với [cùng bộ quy tắc trước khi học thêm](results/p5ac_lane_frozen.csv), bản đã học giao thêm 276 điểm và dùng thêm 36 mana. Số kiện fill và số chuyến rỗng giữ nguyên. Khoảng tin cậy 95% của chênh lệch fill so với 5S, số chuyến rỗng và mana so với 5AB đều chứa 0. Chưa thể kết luận ba cải thiện này sẽ lặp lại trên các kho mới.

**5AC.7 · Ba xe và thời điểm nhận thêm đơn** · [Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-thoi-gian) · [Phát 5AB và 5AC.7](https://kieuducthien-art.github.io/COSH/cadence.html?version=7) · [Báo cáo trang 31–33](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Tái lập](ARCHITECTURE.md#window-5ac)

5AC.7 giữ trọng số Double-DQN của đợt 6 và điều chỉnh cách xuất xe, kiểm tra từng chặng và định giá đơn khi lửa gần kệ. Trên 200 kho độc lập từ 780000 đến 780199, mỗi kho chạy hai chế độ. 5AC.7 ghi nhận 0 xung đột và 203 lần đổi hướng tránh người. Pin thấp nhất còn 120/200. Xe nhận đã giao thành công 85/91 lượt chuyển, đóng góp 2.911 điểm trong tổng giao.

| Bản, 400 lượt mỗi bản | Giá trị giao | Kiện fill | Tay không | Mana | Cháy | Cạn | Tổng điểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 17.137 | 547 | 253 | 40.764,5 | 48 | 0 | 19.200,55 |
| 5S | 14.497 | 521 | 257 | 35.507 | 36 | 0 | 17.766,3 |
| 5AB | 11.852 | 503 | 102 | 27.159,5 | 23 | 1 | 16.896,05 |
| 5AC.6 | 13.403 | 493 | 77 | 23.713 | 0 | 0 | 20.891,7 |
| 5AC.7 | 14.060 | 516 | 69 | 24.733 | 0 | 0 | 21.906,7 |

Chênh lệch của 5AC.7 so với 5AB là +2.208 điểm giao, +13 kiện fill, -33 chuyến rỗng và -2.426,5 mana. So với 5O, giá trị giao chênh -3.077 điểm. So với 5S, fill chênh -5 kiện. [Từng lượt](results/p5ac_window_test.csv) · [Khoảng tin cậy](results/p5ac_window_intervals.csv) · [Sổ chuyển việc](results/p5ac_window_events.csv)

**5AC.6 · Điều phối ba xe khi lửa cách cửa 13–18 ô** · [Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-loi-ve) · [Phát 5AB và 5AC.6](https://kieuducthien-art.github.io/COSH/cadence.html?version=6) · [Báo cáo trang 26–30](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Tái lập](ARCHITECTURE.md#crossing-5ac)

Đợt này dùng lại các mạng Double-DQN đã học, xét thêm thời gian thoát qua hành lang và ước lượng đường vòng của cả hai xe khi chuyển đơn. Trên 200 kho mới, mỗi kho chạy chỉ lấy và lấy + fill, 5AC.6 không ghi nhận xung đột, xe cháy hay cạn pin. Xe đổi hướng tránh người 343 lần. Pin thấp nhất còn 117/200. Có 90 trong 101 lượt chuyển việc giao thành công, đóng góp 2.786 điểm đã nằm trong tổng giao.

| Bản, 400 lượt mỗi bản | Giá trị giao | Kiện fill | Tay không | Mana | Cháy | Cạn | Tổng điểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 18.727 | 570 | 228 | 42.515,5 | 62 | 1 | 19.675,45 |
| 5S | 15.742 | 530 | 219 | 35.932,5 | 35 | 0 | 19.248,75 |
| 5AB | 12.733 | 511 | 103 | 28.579 | 19 | 1 | 18.195,1 |
| 5AC.5 | 15.868 | 506 | 77 | 26.633,5 | 1 | 0 | 23.224,65 |
| 5AC.6 | 14.839 | 501 | 80 | 25.256 | 0 | 0 | 22.333,4 |

So với 5AB, 5AC.6 tăng 2.106 điểm giao và tiết kiệm 3.323 mana, giảm 23 chuyến rỗng nhưng fill ít hơn 10 kiện. So với 5AC.5, đội tiết kiệm 1.377,5 mana nhưng giao ít hơn 1.029 điểm và giảm 5 kiện fill. **Chưa vượt 5O về giao hoặc 5S về fill.** Chênh lệch lần lượt là −3.888 điểm và −29 kiện. [Từng lượt](results/p5ac_crossing_test.csv) · [Khoảng tin cậy theo kho](results/p5ac_crossing_intervals.csv) · [Sổ chuyển việc](results/p5ac_crossing_events.csv)

Xem lại [kệ bùng khi R1 nhận thêm đơn](https://kieuducthien-art.github.io/COSH/cadence.html?version=incident&seed=750183&mode=pick&tick=17) và [R2 bị kẹt khi hai xe cùng qua lối hẹp](https://kieuducthien-art.github.io/COSH/cadence.html?version=incident&seed=750188&mode=mixed&tick=20). Hai ca này thuộc bộ tìm lỗi, tách riêng khỏi 400 lượt độc lập.

**5AC.5 · Kiểm tra hồi quy** · [Dashboard 1.160 kịch bản](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-ngan) · [Báo cáo trang 24–25](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=24) · [Đối chiếu theo khoảng cách](results/p5ac_short_pooled.csv) · [Cách chạy](ARCHITECTURE.md#short-5ac)

5AC.5 xét hai đường ngắn khi một chuyến gần cửa bị từ chối. Đội dùng trọng số gốc 5AC khi chỉ lấy, trọng số 5AC.4 khi lấy và fill. Trên 2.320 lượt cũ mỗi bản, 5AC.5 giao 83.385 điểm, fill 3.072 kiện, về tay không 471 chuyến và dùng 154.113 mana. So với 5AB, đội tăng 14.524 điểm giao, tăng 63 kiện fill và giảm 97 chuyến tay không, 5.078,5 mana. Không có xe 5AC.5 cháy, cạn pin hay va chạm trong bộ này.

So với 5AC.4 trên đúng các ca đó, 5AC.5 giao thêm 2.817 điểm và thêm tám kiện fill, dùng thêm 4.635 mana và tăng 12 chuyến rỗng. Để ngang 5O còn thiếu 19.840 điểm giao, để ngang 5S còn thiếu 65 kiện fill. Phần dưới giữ kết quả độc lập đợt bốn để đọc riêng với bộ hồi quy.

**5AC · Đợt 4** · [Dashboard và bảng từng ca](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-nhom) · [Phát lại hai đội](https://kieuducthien-art.github.io/COSH/cadence.html?version=4&seed=740001&tick=6) · [Báo cáo đợt 4, tr. 20–23](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Thuật toán](GIAI_PHAU.md#nhom-5ac) · [Tái lập](ARCHITECTURE.md#nhom-5ac)

Ba xe cùng dùng một cửa, năm người di chuyển và lửa khởi phát cách cửa 13–18 ô. Kệ dễ cháy ở cách lửa tối đa một ô bùng trong bán kính hai ô Manhattan. Xe có thể đi ba ô trong hai nhịp. Nhịp đi hai ô dùng 2 mana, thêm 0,5 cho mỗi góc xoay 90°. Có thể bật vùng nhận biết người và vùng bùng cháy trên bản phát lại.

5AC.4 học tiếp ba mạng qua 256 tập. Đội xét các nhóm việc không trùng nhau, ước lượng phần việc còn lại cho hai xe khác và kiểm tra đường về qua lối hẹp. Trong [2.000 lượt so sánh ghép cặp](results/p5ac_group_test.csv), mỗi bản chạy 200 kịch bản từ 740000 đến 740199 trong hai chế độ. Các bản 5O, 5S và 5AB giữ nguyên tốc độ gốc.

| Bản | Giá trị giao | Fill | Tay không | Mana | Xe cháy | Xe cạn | Tổng điểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 17.608 | 564 | 254 | 44.476,5 | 73 | 0 | 17.140,35 |
| 5S | 14.007 | 546 | 216 | 36.527 | 43 | 0 | 16.974,3 |
| 5AB | 11.027 | 525 | 87 | 27.776 | 26 | 0 | 16.149,4 |
| 5AC.3 | 13.533 | 548 | 68 | 27.253 | 2 | 0 | 21.567,7 |
| 5AC.4 | 13.673 | 546 | 69 | 26.743 | 0 | 0 | 21.918,7 |

So với 5AB, giá trị giao tăng 2.646 điểm, fill tăng 21 kiện, số chuyến tay không giảm 18 và tiêu hao giảm 1.033 mana. Giá trị giao thấp hơn 5O 3.935 điểm và số kiện fill bằng 5S (546 kiện). Có 82/92 lần chuyển việc giao thành công. Không ghi nhận xe 5AC.4 cháy, cạn pin, va chạm hay chuyến dang dở trong 400 lượt độc lập và [1.920 lượt hồi quy](results/p5ac_group_check.csv). Kết quả mô phỏng chưa bảo đảm an toàn cho mọi kho.

[Đối chứng 400 lượt bổ sung](results/p5ac_group_ablation.csv) giữ nguyên bộ điều phối. Mạng học tiếp tiết kiệm 1.221 mana nhưng giao ít hơn 293 điểm và giảm 16 kiện fill so với trọng số 5AC gốc. Mức giảm mana và tay không so với 5AB có [khoảng tin cậy 95%](results/p5ac_group_paired.csv) chứa 0.

**5AC · Đợt 3** · [Phát đồng bộ 5AB và 5AC.3](https://kieuducthien-art.github.io/COSH/cadence.html?version=3&seed=710006&tick=17) · [Biểu đồ năm chính sách](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-ghep) · [Phụ lục trang 17–19](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=17) · [Chi phí cả chuyến](GIAI_PHAU.md#ghep-5ac) · [Tái lập](ARCHITECTURE.md#ghep-5ac)

Trên [1.000 lượt độc lập](results/p5ac_packing_test.csv) từ 710000 đến 710099, mỗi chính sách chạy 200 lượt. 5AC.3 dùng lại ba mạng của 5AC, điều chỉnh thứ tự ghé kệ và đường về khi lửa hoặc người chắn lối.

| Bản | Giá trị giao | Fill | Tay không | Mana | Xe cháy | Xe cạn | Tổng điểm |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 8.780 | 277 | 137 | 21.997 | 39 | 0 | 8.220,30 |
| 5S | 6.528 | 271 | 128 | 17.846,5 | 30 | 0 | 7.163,35 |
| 5AB | 6.323 | 264 | 38 | 13.991 | 9 | 0 | 9.303,90 |
| 5AC.2 | 6.336 | 254 | 27 | 12.345 | 0 | 0 | 10.181,50 |
| 5AC.3 | 6.502 | 262 | 36 | 12.571 | 0 | 0 | 10.484,90 |

5AC.3 tiết kiệm 1.420 mana và giảm hai chuyến tay không so với 5AB. Còn kém 5O 2.278 điểm giao và kém 5S chín kiện fill. [Khoảng 95%](results/p5ac_packing_paired.csv) của chênh lệch điểm tổng với 5AB chứa 0. Xe nhận hoàn thành 49/56 lần chuyển việc. Không ghi nhận va chạm, xe cháy hay cạn pin ở 5AC.3.

**5AC · Đợt 2** · [Phát song song 5AB và 5AC.2](https://kieuducthien-art.github.io/COSH/cadence.html?seed=690082&tick=9) · [Đối chiếu năm chính sách](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-nhip) · [Phụ lục đợt 2](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=15) · [Tái lập](ARCHITECTURE.md#nhip-5ac)

**Tầng 5AC** · [Mô phỏng lửa dây chuyền và tăng tốc](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5ac&mode=mixed&seed=620000&tick=0#cascade) · [So sánh độc lập](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-5ac) · [Báo cáo PDF](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf) · [Bản HTML](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.html) · [Giải phẫu](GIAI_PHAU.md#tang-5ac) · [Tái lập](ARCHITECTURE.md#tai-lap-5ac)

**Tầng 5AB** · [Chuyển việc theo lợi ích ròng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5ab#handoff) · [So sánh 5O, 5S, 5AA và 5AB](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5ab#objectives) · [Đối chiếu chuyển việc](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5ab&subset=holdout#partial) · [Biểu đồ](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-5ab) · [Giải phẫu](GIAI_PHAU.md#tang-5ab) · [Notebook 05AB](notebooks/05ab_loi_ich_rong.ipynb)

**Tầng 5AA** · [Chuyển giao nhiệm vụ](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5aa#handoff) · [So sánh 5O, 5S, 5Z và 5AA](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5aa#objectives) · [Hoàn thành từng phần](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5aa&subset=holdout#partial) · [Biểu đồ](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-5aa) · [Giải phẫu](GIAI_PHAU.md#tang-5aa) · [Notebook 05AA](notebooks/05aa_chuyen_giao.ipynb)

**Tầng 5Z** · [Mô phỏng chuỗi đơn](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5z#chain) · [So sánh 5O, 5S, 5Y và 5Z](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5z#objectives) · [Xác suất và tỷ lệ thực tế](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5z&subset=holdout#calibration) · [Biểu đồ](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-5z) · [Giải phẫu](GIAI_PHAU.md#tang-5z) · [Notebook 05Z](notebooks/05z_chuoi_don.ipynb)

**Tầng 5Y** · [Xác suất hoàn thành đơn](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5y#probability) · [Đối chiếu 5O, 5S, 5X và 5Y](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5y#objectives) · [Kiểm tra dự báo](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5y&subset=holdout#calibration) · [Biểu đồ](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-5y) · [Notebook 05Y](notebooks/05y_xac_suat.ipynb) · [Giải phẫu 5Y](GIAI_PHAU.md#tang-5y)

**Tầng 5X** · [Nhận và ghép đơn](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5x#accept) · [Đối chiếu 5O, 5S, 5W và 5X](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5x#objectives) · [Biểu đồ](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-5x) · [Cây thuật toán](https://kieuducthien-art.github.io/COSH/tree.html#5x) · [Notebook 05X](notebooks/05x_nhan_don.ipynb) · [Giải phẫu 5X](GIAI_PHAU.md#tang-5x)

**Tầng 5W** · [Làm tiếp hay quay về?](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5w#finish) · [Đối chiếu 5O, 5S, 5V và 5W](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5w#objectives) · [Biểu đồ](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-5w) · [Cây thuật toán](https://kieuducthien-art.github.io/COSH/tree.html#5w) · [Notebook 05W](notebooks/05w_thu_xe.ipynb) · [Giải phẫu 5W](GIAI_PHAU.md#tang-5w)

**Tầng 5V** · [Dự báo lửa chặn lối về](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5v#passage) · [Đối chiếu 5O, 5S, 5U và 5V](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5v#objectives) · [Biểu đồ](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-5v) · [Cây thuật toán](https://kieuducthien-art.github.io/COSH/tree.html#5v) · [Notebook 05V](notebooks/05v_du_bao_lua.ipynb) · [Giải phẫu 5V](GIAI_PHAU.md#tang-5v)

**Tầng 5U** · [Bật/tắt t(n)](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5u&scene=clear&tick=11#turns) · [Đối chiếu 5O, 5S, 5T và 5U](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5u#objectives) · [Biểu đồ](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-5u) · [Cây thuật toán](https://kieuducthien-art.github.io/COSH/tree.html#5u) · [Notebook 05U](notebooks/05u_phi_xoay.ipynb) · [Giải phẫu 5U](GIAI_PHAU.md#tang-5u)

**Tầng 5T** · [Mô phỏng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5t) · [Đối chiếu 5O, 5R, 5S và 5T](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5t#objectives) · [Biểu đồ 5T](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-5t) · [Cây thuật toán](https://kieuducthien-art.github.io/COSH/tree.html#5t) · [Notebook 05T](notebooks/05t_loi_ve.ipynb) · [Giải phẫu 5T](GIAI_PHAU.md#tang-5t)

**Tầng 5S** · [Mô phỏng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5s) · [Đối chiếu 5O, 5P, 5R và 5S](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5s#objectives) · [Notebook 05S](notebooks/05s_ghep_don.ipynb) · [Giải phẫu 5S](GIAI_PHAU.md#tang-5s)

**Tầng 5R** · [Mô phỏng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5r) · [Đối chiếu 5O, 5P, 5Q và 5R](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5r#objectives) · [Notebook 05R](notebooks/05r_doi_mat_ke.ipynb) · [Giải phẫu 5R](GIAI_PHAU.md#tang-5r)

**Tầng 5Q** · [Giao và fill](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5q) · [Đối chiếu 5O, 5P và 5Q](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5q#objectives) · [Notebook 05Q](notebooks/05q_giao_va_fill.ipynb) · [Giải phẫu 5Q](GIAI_PHAU.md#tang-5q)

**Tầng 5P** · [Xem xe né người](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5p) · [Đối chiếu 5O và 5P](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5p#objectives) · [Notebook 05P](notebooks/05p_ne_nguoi.ipynb) · [Giải phẫu 5P](GIAI_PHAU.md#tang-5p)

**Tầng 5O** · [Ba xe khi lửa gần cửa](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5o#objectives) · [Notebook 05O](notebooks/05o_lua_gan_cua.ipynb) · [Giải phẫu 5O](GIAI_PHAU.md#tang-5o)

**Tầng 5N** · [Kho lớn và phí xoay](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5n#objectives) · [Notebook 05N](notebooks/05n_chi_phi_xoay.ipynb) · [Giải phẫu 5N](GIAI_PHAU.md#tang-5n)

**Tầng 5M** · [Ba xe khi lửa xa cửa](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5m#objectives) · [Cả hai vùng lửa](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5m&region=all#objectives) · [Notebook 05M](notebooks/05m_ba_xe_giao_va_fill.ipynb) · [Giải phẫu 5M](GIAI_PHAU.md#tang-5m)

**Tầng 5L** · [Giao hàng và dự phòng năng lượng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5l#objectives) · [Chỉ lấy](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5l&mode=pick) · [Notebook 05L](notebooks/05l_du_phong_nang_luong.ipynb) · [Giải phẫu 5L](GIAI_PHAU.md#tang-5l)

**Tầng 5K** · [Năm mục tiêu](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5k#objectives) · [3 xe chỉ lấy](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5k&mode=pick) · [Notebook 05K](notebooks/05k_hai_loi_ve.ipynb) · [Giải phẫu 5K](GIAI_PHAU.md#tang-5k) · [Mở rộng học liên kết](GIAI_PHAU.md#hoc-lien-ket)

**Tầng 5J** · [Lấy + fill](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5j) · [Chỉ lấy](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5j&mode=pick) · [Notebook 05J](notebooks/05j_can_bang_giao_va_fill.ipynb) · [Giải phẫu 5J](GIAI_PHAU.md#tang-5j)

**Tầng 5I** · [Lấy + fill](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5i) · [Chỉ lấy](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5i&mode=pick) · [Notebook 05I](notebooks/05i_gom_hang_va_fill.ipynb) · [Giải phẫu 5I](GIAI_PHAU.md#tang-5i)

**Tầng 5H** · [Lấy + fill](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5h) · [Chỉ lấy](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5h&mode=pick) · [Notebook 05H](notebooks/05h_giao_hang_va_an_toan.ipynb) · [Giải phẫu 5H](GIAI_PHAU.md#tang-5h)

**Tầng 5G** · [Lấy và fill hàng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5g) · [Chỉ lấy](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5g&mode=pick) · [Notebook 05G](notebooks/05g_toi_uu_dieu_phoi.ipynb) · [Giải phẫu 5G](GIAI_PHAU.md#tang-5g)

**Tầng 5F** · [Lấy và fill hàng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5f) · [Chỉ lấy](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5f&mode=pick) · [Notebook 05F](notebooks/05f_dieu_phoi_lien_hop.ipynb) · [960 lượt đối chiếu](results/p5f_joint.csv)

**Tầng 5E** · [Trạm sạc và ca dài](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5e) · [Notebook 05E](notebooks/05e_tram_sac.ipynb) · [480 lượt ca dài](results/p5e_charge.csv) · [Giải phẫu COSH](GIAI_PHAU.md)

**Tầng 5D** · [Mở dashboard điều phối và mana](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5d) · [Giải phẫu chi tiết repo](GIAI_PHAU.md) · [Notebook 05D](notebooks/05d_nang_luong_va_thu_xe.ipynb) · [480 lượt đối chiếu](results/p5d_fleet.csv)

**Tầng 5C** · [Dashboard phân công và thu xe](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5c) · [Notebook học phối hợp](notebooks/05c_doi_xe_hoc_phoi_hop.ipynb) · [240 lượt đánh giá](results/p5c_team.csv)

**Tầng 5B** · [Dashboard đội xe](https://kieuducthien-art.github.io/COSH/fleet.html) · [Notebook nhiều chuyến](notebooks/05b_doi_xe.ipynb) · [560 ca đối chứng](results/p5_fleet.csv)

**Tầng 4C & 5** · [So sánh 7 cấu hình](https://kieuducthien-art.github.io/COSH/simulation.html?study=return&width=120&seed=46) · [Học với D* Lite](notebooks/04c_duong_ve.ipynb) · [Chạy thí nghiệm](notebooks/05_dieu_phoi.ipynb) · [700 lượt](results/p5_suite.csv)

**Tầng 4B** · [Đổi A* sang D* Lite cho Double-DQN](https://kieuducthien-art.github.io/COSH/simulation.html?study=hybrid&seed=15) · [Notebook thực nghiệm](notebooks/04b_dqn_dstar_lite.ipynb) · [200 dòng kết quả](results/p4_hybrid.csv)

[**Mô hình kho 3D**](https://kieuducthien-art.github.io/COSH/) · [**Dashboard bốn thuật toán**](https://kieuducthien-art.github.io/COSH/simulation.html) · [Cây thư mục và đường dẫn import](ARCHITECTURE.md#don-ma)

## 5AC.2 · Thời gian đi nhanh và giá của chuyến đi

[Đợt kiểm tra thứ hai](results/p5ac_cadence_test.csv) dùng 100 seed mới, mỗi seed thử hai chế độ cho cả năm chính sách. 5AC.2 giữ ba mạng đã học ở 5AC. Xe xét chi phí tăng thêm khi nhận đơn, giữ đơn khi nhường người ở kệ và cập nhật thời gian qua lối hẹp theo tốc độ lửa.

| Chính sách | Giá trị giao | Kiện fill | Về tay không | Mana dùng | Cháy | Cạn | Điểm tổng |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 7.068 | 273 | 135 | 19.183 | 33 | 0 | 7.309,70 |
| 5S | 5.783 | 263 | 127 | 16.554,5 | 26 | 0 | 6.787,55 |
| 5AB | 5.015 | 253 | 57 | 13.191,5 | 16 | 0 | 7.155,85 |
| 5AC | 4.833 | 238 | 65 | 12.099 | 0 | 0 | 8.383,10 |
| **5AC.2** | **5.605** | **267** | **32** | **12.632** | **0** | **0** | **9.681,80** |

So với 5AB, 5AC.2 giao thêm 590 điểm, dùng ít hơn 559,5 mana và giảm 25 chuyến rỗng. So với 5AC trên cùng ca, đội dùng thêm 533 mana. Số kiện fill hơn 5S 4 kiện, [khoảng tin cậy 95%](results/p5ac_cadence_paired.csv) cho chênh lệch mỗi ca hỗn hợp vẫn bao gồm 0. Giá trị giao thấp hơn 5O 1.463 điểm. [Phát một lần chuyển thành công](https://kieuducthien-art.github.io/COSH/cadence.html?seed=690082&tick=9) · [Một lần dự báo dương nhưng không giao được](https://kieuducthien-art.github.io/COSH/cadence.html?seed=690051&tick=7)

## Tầng 5AC · Khi nào nên xuất xe nếu lửa có thể bùng qua nhiều kệ?

Trong [ca 620000](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5ac&mode=mixed&seed=620000&tick=2#cascade), xe đi thêm một ô ở nhịp 2. Tới [nhịp 41](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5ac&mode=mixed&seed=620000&tick=41#cascade), kệ (10, 107) bùng và kích hoạt hai kệ kế tiếp ngay trong nhịp đó. Hai nút trên mô phỏng cho phép tìm lần tăng tốc và đợt bùng tiếp theo.

**Kết quả trên 100 kho ngẫu nhiên, mỗi kho chạy hai chế độ**. Cả bốn chính sách gặp cùng năm người và cùng đám cháy khởi phát cách cửa 13–18 ô. Chỉ 5AC có tăng tốc. [Dữ liệu 800 lượt chạy](results/p5ac_holdout.csv) · [Thử tắt tăng tốc và giữ nguyên trọng số cũ](results/p5ac_ablation.csv)

| Chính sách | Giá trị giao | Kiện fill | Về tay không | Mana dùng | Cháy | Cạn | Điểm tổng |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 8.767 | 287 | 113 | 22.351,5 | 43 | 0 | 7.971,85 |
| 5S | 6.925 | 271 | 131 | 19.656 | 35 | 0 | 6.879,4 |
| 5AB | 5.292 | 262 | 44 | 13.231,5 | 6 | 0 | 8.608,85 |
| **5AC** | **5.103** | **266** | **32** | **12.886** | **0** | **0** | **9.134,4** |

5AC giảm 12 chuyến tay không và 345,5 mana so với 5AB. Điểm tổng tăng 6,1% chủ yếu nhờ tránh phạt cháy. Giá trị giao giảm 189 so với 5AB và còn thấp hơn 5O tới 3.664 điểm. Số kiện fill tăng 4 so với 5AB, vẫn kém 5S 5 kiện. Khoảng bootstrap 95% cho chênh lệch điểm tổng mỗi ca so với 5AB từ −2,31 đến +7,45, còn bao gồm 0. Tập thử chưa ghi nhận xe cháy, cạn pin hay va chạm.

## Tầng 5AB · Khi nào ba xe nên chuyển việc?

5AB chỉ xét chuyển việc khi giá trị dự kiến còn dương sau khi trừ năng lượng, rủi ro, phần xe giao có thể tự làm và phương án khác của xe nhận. [Xem một lần từ chối](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5ab&mode=mixed&seed=510000&tick=12&robot=0#handoff) hoặc [tua tới lúc xe nhận giao hàng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5ab&mode=mixed&seed=510002&tick=18&robot=2#handoff).

**Trên 200 ca độc lập**, 5AB giảm 250 mana so với 5AA, nhưng giảm 97 điểm giao, giảm 3 kiện fill và tăng 2 chuyến tay không. Điểm tổng giảm 1,24%. 5AB chưa vượt 5O về giao hàng hay 5S về fill. Không ghi nhận va chạm, đổi chỗ trực diện, cháy hay cạn pin ở 5AB.

| Bản | Giao chỉ lấy | Giao kèm fill | Kiện fill | Tay không | Mana | Điểm tổng | Cháy / cạn |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 5.467 | 5.098 | 256 | 132 | 21.944,5 | 13.290,55 | 2 / 0 |
| 5S | 4.923 | 4.434 | 255 | 116 | 19.641 | 12.492,9 | 0 / 0 |
| 5AA | 3.744 | 3.455 | 245 | 45 | 14.555 | 10.643,5 | 0 / 0 |
| **5AB** | **3.632** | **3.470** | **242** | **47** | **14.305** | **10.511,5** | **0 / 0** |

Mỗi chế độ dùng 100 seed 570000–570099 với ba xe, lửa gần cửa và năm người. Mọi cột là tổng. [Đợt thử ban đầu](results/p5ab_pilot_holdout.csv) phát hiện một xe cháy ở ca 550047. Sau khi bổ sung kiểm tra lối hẹp, đội chạy lại bộ cũ trước khi thử trên bộ mới. Không cộng hai bộ với nhau.

[So từng cặp](results/p5ab_paired.csv) · [Dữ liệu độc lập](results/p5ab_holdout.csv) · [Nhật ký chuyển giao](results/p5ab_transfers.csv) · [Tái lập](ARCHITECTURE.md#tai-lap-5ab)

## Tầng 5AA · Khi xe phải bỏ dở chuỗi, xe nào nhận việc còn lại?

5AA định giá cả phần chuỗi có thể thực hiện trước khi phải về cửa. Trên [200 ca độc lập](results/p5aa_holdout.csv), xe nhận giao đúng **72/91 lượt chuyển**. So với 5Z, số chuyến về tay không giảm **15,52%** nhưng tiêu hao tăng **3,68%**. Điểm tổng tăng 0,45%, khoảng 95% của chênh lệch trung bình vẫn chứa 0.

| Chính sách | Giao chỉ lấy | Giao kèm fill | Kiện fill | Tay không | Mana | Điểm tổng | Cháy / cạn |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 5.928 | 5.620 | 238 | 120 | 21.884 | 14.119,6 | 0 / 0 |
| 5S | 5.016 | 4.790 | 246 | 134 | 19.110 | 12.815 | 0 / 0 |
| 5Z | 3.866 | 3.568 | 232 | 58 | 14.007 | 10.673,3 | 0 / 0 |
| **5AA** | **4.037** | **3.477** | **233** | **49** | **14.522** | **10.721,8** | **0 / 0** |

Mỗi chế độ có 100 ca, ba xe, lửa gần cửa và năm người. 5AA chưa vượt giá trị giao 5O và còn kém 5S 13 kiện fill. Đội đổi đường 305 lần, không ghi nhận trùng ô hoặc đổi chỗ trực diện. Trong 251 kế hoạch nhiều việc, có 165 kế hoạch xong một phần và 49 kế hoạch xong hết.

[Một kiện chuyển hai lần](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5aa&mode=mixed&seed=470015&tick=25&robot=0#handoff) · [Nhật ký chuyển việc](results/p5aa_transfers.csv) · [Tái lập](ARCHITECTURE.md#tai-lap-5aa)

## Tầng 5Z · Ba xe có hoàn thành cả chuỗi đã nhận?

Trên [200 ca độc lập](results/p5z_holdout.csv), 5Z hoàn thành **56/144 chuỗi (38,89%)**, 5Y hoàn thành **58/220 (26,36%)**. 5Z nhận ít chuỗi hơn và hoàn tất ít hơn hai chuỗi. Mức tiêu hao giảm 3,45% nhưng điểm tổng giảm 4,90%. Giá trị giao chưa vượt 5O, số kiện fill còn thiếu 11 so với 5S.

| Chính sách | Giao chỉ lấy | Giao lấy + fill | Kiện fill | Tay không | Mana | Điểm tổng | Cháy / cạn |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5O | 4.755 | 4.489 | 240 | 129 | 19.628,5 | 11.981,15 | 1 / 0 |
| 5S | 3.953 | 3.786 | 248 | 101 | 16.538 | 11.045,2 | 0 / 0 |
| 5Y | 3.089 | 3.479 | 245 | 36 | 12.945 | 10.173,5 | 0 / 0 |
| **5Z** | **3.136** | **3.049** | **237** | **39** | **12.498** | **9.675,2** | **0 / 0** |

Mỗi chế độ có 100 ca chung cho bốn chính sách, với ba xe, năm người và lửa gần cửa. Các cột từ tay không trở đi cộng cả hai chế độ. 5Z đổi đường 206 lần, không ghi nhận trùng ô, đổi chỗ trực diện hoặc xe gặp sự cố. Mức pin thấp nhất còn 112/200 mana.

[Xem R1 hoàn tất chuỗi](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5z&mode=mixed&seed=430016&tick=0&robot=0#chain) · [Xem R1 phải đổi kế hoạch](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5z&mode=mixed&seed=430004&tick=0&robot=0#chain) · [Tái lập](ARCHITECTURE.md#tai-lap-5z)

## Tầng 5Y · Ba xe nên nhận những đơn nào?

5Y dự báo xác suất hoàn thành việc đầu trong chuyến. Khi xếp hạng đơn cho một xe, bộ điều phối cũng tính những việc còn lại cho hai xe kia. [Xem R3 ghép đơn](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5y&mode=mixed&seed=390003&tick=17&robot=2#probability) và chuyển sang 5X ở cùng tick để so sánh.

Trên [200 ca độc lập](results/p5y_holdout.csv), 5Y giảm **44,87% chuyến tay không** và **7,14% mana** so với 5X. Điểm tổng giảm 1,52%. Giá trị giao chưa vượt 5O ở cả hai chế độ. Số kiện fill bằng 5X và thấp hơn 5S sáu kiện.

| Chế độ | Thuật toán | Giá trị giao | Kiện fill | Chuyến tay không | Mana | Xe cháy / cạn |
|---|---|---:|---:|---:|---:|---:|
| Chỉ lấy | 5O | 5.619 | — | 49 | 8.559 | 0 / 0 |
| Chỉ lấy | 5S | 4.644 | — | 42 | 5.744 | 0 / 0 |
| Chỉ lấy | 5X | 3.809 | — | 33 | 4.373 | 0 / 0 |
| Chỉ lấy | **5Y** | **3.399** | — | **7** | **3.310** | **0 / 0** |
| Lấy + fill | 5O | 5.154 | 243 | 62 | 12.540 | 0 / 0 |
| Lấy + fill | 5S | 4.505 | 242 | 68 | 11.000,5 | 1 / 0 |
| Lấy + fill | 5X | 3.350 | 236 | 45 | 9.709 | 0 / 0 |
| Lấy + fill | **5Y** | **3.500** | **236** | **36** | **9.766** | **0 / 0** |

Mỗi dòng là tổng 100 ca có lửa gần cửa, ba xe và năm người. 5Y đổi đường 201 lần, không ghi nhận trùng ô hay đổi chỗ trực diện. Mức pin thấp nhất là 100/200 mana. [Kiểm tra từng quyết định](results/p5y_predictions.csv) cho thấy 456/573 việc hoàn thành, tương ứng 79,58% so với dự báo trung bình 80,17%. [Xem phân tích sai số và tác động của việc học tiếp](GIAI_PHAU.md#tang-5y).

## Tầng 5X · Nhận đơn nào trước khi rời cửa?

5X chấm riêng việc đầu và các kệ có thể ghép thêm. Trên [200 ca độc lập](results/p5x_holdout.csv), 5X dùng **ít hơn 6,22% mana** so với 5W. Hai phiên bản đều có 85 chuyến tay không. Giá trị giao chưa vượt 5O và số kiện fill còn thiếu 6 so với 5S.

| Chế độ | Bản | Giao/ca | Kiện fill | Chuyến tay không | Mana/ca | Điểm tổng/ca | Xe cháy |
|---|---|---:|---:|---:|---:|---:|---:|
| Chỉ lấy | 5O | 51,48 | — | 42 | 76,42 | 42,838 | 1 |
| Chỉ lấy | 5S | 41,97 | — | 45 | 56,365 | 35,334 | 1 |
| Chỉ lấy | 5W | 36,62 | — | 29 | 46,19 | 32,001 | 0 |
| Chỉ lấy | **5X** | 33,94 | — | 32 | 41,23 | 29,817 | 0 |
| Lấy + fill | 5O | 42,27 | 261 | 68 | 126,57 | 81,813 | 0 |
| Lấy + fill | 5S | 36,10 | 249 | 85 | 115,69 | 73,331 | 1 |
| Lấy + fill | 5W | 33,64 | 247 | 56 | 108,38 | 72,202 | 0 |
| Lấy + fill | **5X** | 33,97 | 243 | 53 | 103,73 | 72,197 | 0 |

Mỗi hàng có 100 ca, cùng seed 390000–390099, ba xe, năm người và lửa gần cửa. 5X không ghi nhận xe cháy, cạn pin, trùng ô hoặc đổi chỗ trực diện. Pin thấp nhất còn 92/200. Bảng 5W ở phần sau dùng bộ seed cũ.

[Ca ghép thành công](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5x&mode=mixed&seed=370007&tick=2&robot=2#accept) · [Ca tiết kiệm pin nhưng giao ít hàng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5x&mode=mixed&seed=370005&tick=0&robot=0#accept) · [Độ bất định](results/p5x_paired.csv) · [Tái lập](ARCHITECTURE.md#tai-lap-5x)

## Tầng 5W · Khi nào nên làm tiếp trước khi về cửa?

5W học tiếp từ 5V và kiểm tra lại đường thoát trước khi bỏ một việc gần xong. [So sánh R1 ở tick 37](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5w&subset=holdout#finishCase) để xem một lần giữ việc giúp giao thêm 34 điểm. Đây là **một trong bốn** việc được giữ lại và là việc duy nhất hoàn tất.

Trên [200 ca độc lập](results/p5w_holdout.csv), **5W chưa vượt 5O về giao hàng hay 5S về fill**. So với 5V, mana bình quân giảm 2,03% và tổng số chuyến tay không giữ nguyên ở 87. Chế độ chỉ lấy tiết kiệm pin và giảm sáu chuyến tay không. Khi thêm fill, số chuyến tay không lại tăng sáu.

| Chế độ | Bản | Giao/ca | Kiện fill | Chuyến tay không | Mana/ca | Điểm tổng/ca | Xe cháy |
|---|---|---:|---:|---:|---:|---:|---:|
| Chỉ lấy | 5O | 54,87 | — | 52 | 84,59 | 46,411 | 0 |
| Chỉ lấy | 5S | 44,15 | — | 53 | 62,90 | 37,860 | 0 |
| Chỉ lấy | 5V | 40,22 | — | 43 | 51,46 | 35,074 | 0 |
| Chỉ lấy | **5W** | 39,42 | — | 37 | 48,25 | 34,595 | 0 |
| Lấy + fill | 5O | 48,19 | 240 | 75 | 121,65 | 84,025 | 0 |
| Lấy + fill | 5S | 44,52 | 245 | 78 | 118,43 | 79,677 | 2 |
| Lấy + fill | 5V | 37,42 | 237 | 44 | 103,44 | 74,476 | 0 |
| Lấy + fill | **5W** | 35,65 | 232 | 50 | 103,51 | 71,699 | 0 |

Mỗi hàng gồm 100 ca cùng bộ seed 370000–370099, ba xe, năm người và lửa gần cửa. Không có xe 5W cháy, cạn pin, trùng ô hay đổi chỗ trực diện. Pin thấp nhất còn 97/200 mana. [Xem khoảng tin cậy và các ca giữ việc](GIAI_PHAU.md#tang-5w) · [Tái lập thí nghiệm](ARCHITECTURE.md#tai-lap-5w)

## Tầng 5V · Lửa có tới trước xe không?

Trên **200 ca độc lập**, 5V dùng 77,405 mana/ca, giảm **9,22%** so với 85,2675 của 5U. Số chuyến tay không giảm từ 93 xuống 83. Cả 10 chuyến giảm đều ở chế độ lấy kèm fill. Không ghi nhận xe 5V cháy, cạn pin, trùng ô hay đổi chỗ trực diện. Mức pin thấp nhất là 112/200 mana.

**Chưa đạt mục tiêu sản lượng.** Giá trị giao của 5V thấp hơn 5O lần lượt 17,79 và 14,69 điểm/ca. 5V hoàn thành 230 kiện fill, ít hơn 5S 17 kiện. So với 5U, điểm tổng bình quân giảm từ 51,688 xuống 49,525. Đội dùng ít pin hơn nhưng cũng thực hiện ít chuyến có nhiều việc hơn.

| Chế độ | Bản | Giao/ca | Fill tổng | Tay không | Mana/ca | Tổng điểm/ca | Cháy | Chạm 0 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Chỉ lấy | 5O | 53,69 | — | 43 | 84,290 | 45,261 | 0 | 0 |
| Chỉ lấy | 5S | 41,11 | — | 46 | 62,995 | 33,810 | 1 | 0 |
| Chỉ lấy | 5U | 38,59 | — | 37 | 55,665 | 32,024 | 1 | 0 |
| Chỉ lấy | 5V | 35,90 | — | 37 | 50,760 | 30,824 | 0 | 0 |
| Lấy + fill | 5O | 47,32 | 238 | 81 | 129,300 | 81,990 | 0 | 0 |
| Lấy + fill | 5S | 37,00 | 247 | 62 | 119,490 | 74,451 | 0 | 0 |
| Lấy + fill | 5U | 36,24 | 233 | 56 | 114,870 | 71,353 | 0 | 0 |
| Lấy + fill | 5V | 32,63 | 230 | 46 | 104,050 | 68,225 | 0 | 0 |

[Theo dõi R3 ở tick 15](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5v&mode=mixed&seed=330009&robot=2&tick=15#passage) · [Phân tích 5V](GIAI_PHAU.md#tang-5v) · [Tái lập](ARCHITECTURE.md#tai-lap-5v) · [CSV độc lập](results/p5v_holdout.csv)

## Tầng 5U · Ghép đơn và phí xoay cục bộ

**f(n) = g(n) + h(n) + t(n)**. Khi bật t, xe cộng 0,5 cho mỗi góc 90° tại ô xoay trong bán kính Manhattan ba ô. Khi có lửa, xe tự tắt t. Mana luôn trừ theo góc xoay thực. Trên 20 cặp ca không cháy, bật t giảm phí xoay bình quân 28,3 → 18,3 mana/ca.

Trên **200 ca độc lập**, 5U giảm tiêu hao từ 81,92 xuống 77,97 mana/ca (−4,82%) và giảm số chuyến tay không từ 92 xuống 86 so với 5T. Không ghi nhận xe 5U cháy, cạn pin, trùng ô hoặc đổi chỗ trực diện. Pin thấp nhất còn 92/200. Giá trị giao chưa vượt 5O ở cả hai chế độ và Fill thiếu 4 kiện so với 5S. Điểm tổng của 5U giảm từ 54,948 xuống 52,708 điểm/ca so với 5T.

| Chế độ | Tầng | Giao/ca | Fill | Tay không | Mana/ca | Điểm/ca | Cháy | Cạn pin |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Chỉ lấy | 5O | 50,64 | — | 44 | 73,365 | 42,304 | 1 | 0 |
| Chỉ lấy | 5S | 42,42 | — | 30 | 56,370 | 36,783 | 0 | 0 |
| Chỉ lấy | 5T | 40,17 | — | 28 | 53,590 | 34,811 | 0 | 0 |
| Chỉ lấy | 5U | 38,00 | — | 27 | 50,680 | 32,932 | 0 | 0 |
| Lấy + Fill | 5O | 48,09 | 241 | 76 | 124,310 | 82,859 | 1 | 0 |
| Lấy + Fill | 5S | 38,97 | 238 | 69 | 112,390 | 75,331 | 0 | 0 |
| Lấy + Fill | 5T | 38,71 | 237 | 64 | 110,250 | 75,085 | 0 | 0 |
| Lấy + Fill | 5U | 36,21 | 234 | 59 | 105,260 | 72,484 | 0 | 0 |

[Phân tích và giới hạn](GIAI_PHAU.md#tang-5u) · [Các lệnh tái lập](ARCHITECTURE.md#tai-lap-5u) · [Kết quả độc lập](results/p5u_holdout.csv)

## Tầng 5T · Chọn lối về sau khi ghép đơn

**[200 ca đối chiếu](results/p5t_holdout.csv)** · Seed 310000–310099, mỗi seed hai chế độ, bốn tầng trong cùng điều kiện.

| Chế độ | Tầng | Giao/ca | Fill tổng | Tay không | Mana/ca | Điểm tổng/ca | Cháy | Chạm 0 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Chỉ lấy | 5O | 64,890 | — | 47 | 98,470 | 55,043 | 0 | 0 |
| Chỉ lấy | 5R | 59,460 | — | 36 | 77,215 | 50,739 | 1 | 0 |
| Chỉ lấy | 5S | 57,100 | — | 28 | 70,225 | 49,078 | 1 | 0 |
| Chỉ lấy | 5T | 54,740 | — | 24 | 66,970 | 48,043 | 0 | 0 |
| Lấy + fill | 5O | 58,810 | 259 | 77 | 140,450 | 95,565 | 1 | 0 |
| Lấy + fill | 5R | 54,460 | 256 | 72 | 139,420 | 91,718 | 0 | 0 |
| Lấy + fill | 5S | 51,410 | 265 | 60 | 130,480 | 91,362 | 0 | 0 |
| Lấy + fill | 5T | 47,360 | 264 | 64 | 127,720 | 87,388 | 0 | 0 |

**Trên 200 ca độc lập**, 5T dùng 97,345 mana/ca, giảm 3,00% so với 5S. Không ghi nhận xe 5T cháy, cạn pin, trùng ô hoặc đổi chỗ trực diện với người hay xe khác. Pin thấp nhất còn 78/200. Cả hai tầng cùng có 88 chuyến tay không. 5T fill 264 kiện so với 265 của 5S. Giá trị giao của 5T thấp hơn 5O 10,15 điểm/ca khi chỉ lấy và 11,45 điểm/ca khi lấy kèm fill. Điểm tổng bình quân giảm từ 70,22 ở 5S xuống 67,72 ở 5T.

## Tầng 5S · Ghép đơn và chuyến về tay không

**[200 ca đối chiếu](results/p5s_holdout.csv)** · Seed 270000–270099, hai chế độ mỗi seed, bốn thuật toán mỗi ca.

| Chế độ | Tầng | Giao/ca | Fill tổng | Mana/ca | Mana/100 điểm hàng | Xe cháy | Chạm 0 | Điểm tổng/ca |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Chỉ lấy | 5O | 64,310 | — | 92,4000 | 143,68 | 0 | 0 | 55,070 |
| Chỉ lấy | 5P | 61,110 | — | 86,5600 | 141,65 | 0 | 0 | 52,454 |
| Chỉ lấy | 5R | 59,070 | — | 80,1200 | 135,64 | 0 | 0 | 51,058 |
| Chỉ lấy | 5S | 55,930 | — | 70,6500 | 126,32 | 0 | 0 | 48,865 |
| Lấy + fill | 5O | 55,800 | 256 | 133,6500 | 124,91 | 0 | 0 | 93,635 |
| Lấy + fill | 5P | 52,320 | 248 | 126,7100 | 124,32 | 0 | 0 | 89,249 |
| Lấy + fill | 5R | 48,870 | 253 | 128,3000 | 128,98 | 0 | 0 | 86,640 |
| Lấy + fill | 5S | 47,470 | 256 | 123,3200 | 124,98 | 0 | 0 | 86,338 |

**Kết quả 5S so với 5R.** Số chuyến về tay không giảm từ 126 xuống 110 (−12,70%), mana trung bình giảm từ 104,21 xuống 96,985 (−6,93%). Có 256 kiện fill, hơn 5R 3 kiện và hơn 5P 8 kiện. Giá trị giao thấp hơn 5O 8,38 điểm/ca khi chỉ lấy và 8,33 điểm/ca khi có fill. Điểm tổng bình quân giảm từ 68,849 xuống 67,602. Trong 200 ca độc lập, 5S không có xe cháy, cạn pin, trùng ô hoặc đổi chỗ trực diện. Mức pin thấp nhất là 90/200.

## Tầng 5R · Đổi mặt kệ khi lửa lan

**[400 ca đối chiếu](results/p5r_holdout.csv)** · Seed 240000–240199, hai chế độ mỗi seed, bốn thuật toán mỗi ca.

| Chế độ | Tầng | Giao/ca | Fill tổng | Mana/ca | Mana/100 điểm hàng | Xe cháy | Chạm 0 | Điểm tổng/ca |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Chỉ lấy | 5O | 54,510 | — | 83,8000 | 153,73 | 2 | 0 | 45,130 |
| Chỉ lấy | 5P | 49,875 | — | 79,7350 | 159,87 | 0 | 0 | 41,901 |
| Chỉ lấy | 5Q | 47,305 | — | 72,1550 | 152,53 | 0 | 0 | 40,090 |
| Chỉ lấy | 5R | 46,035 | — | 70,2950 | 152,70 | 0 | 0 | 39,006 |
| Lấy + fill | 5O | 48,570 | 531 | 132,7350 | 130,55 | 1 | 0 | 87,897 |
| Lấy + fill | 5P | 42,270 | 526 | 127,5900 | 134,49 | 0 | 0 | 82,111 |
| Lấy + fill | 5Q | 43,240 | 520 | 130,9500 | 137,49 | 1 | 0 | 81,645 |
| Lấy + fill | 5R | 42,600 | 514 | 129,7250 | 138,01 | 0 | 0 | 81,028 |

5R dùng **100,01 mana/ca**, giảm **1,52%** so với 5Q khi gộp hai chế độ. Trong 400 ca độc lập, 5R có **0 xe cháy, 0 xe cạn pin**, mức thấp nhất 81/200. Xe đổi bước hoặc chờ 564 lần khi nhận biết người trong bán kính 3 ô.

**5R chưa đạt mục tiêu về hàng.** Giá trị giao thấp hơn 5O 8,475 điểm/ca chỉ lấy và 5,970 điểm/ca kèm fill. Tổng fill kém 5P 12 kiện. So với 5Q, giao giảm lần lượt 1,270 và 0,640 điểm/ca, fill giảm 6 kiện. Năng lượng trên 100 điểm hàng tăng nhẹ ở cả hai chế độ. Điểm tổng bình quân giảm từ 60,867 xuống 60,017. Các kết quả an toàn chỉ áp dụng cho mô phỏng đã chạy.

[Xem dashboard](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5r#objectives) hoặc mở hai ca phát triển ở đúng tick đổi mặt kệ. [Xe 1 ở tick 14](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5r&mode=mixed&seed=220012&tick=14#sensor) lấy được hàng rồi giao 39 điểm. [Xe 3 ở tick 15](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5r&mode=mixed&seed=220015&tick=15#sensor) không hoàn thành đơn.

## Tầng 5Q · Giao và giữ đường về

**[400 ca đối chiếu](results/p5q_holdout.csv)** · Seed 220000–220199, hai chế độ mỗi seed, ba thuật toán mỗi ca.

| Chế độ | Tầng | Giao/ca | Fill tổng | Mana/ca | Mana/100 điểm hàng | Xe cháy | Chạm 0 | Điểm tổng/ca |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Chỉ lấy | 5O | 52,295 | — | 79,6500 | 152,31 | 1 | 0 | 43,830 |
| Chỉ lấy | 5P | 47,115 | — | 75,4900 | 160,22 | 0 | 0 | 39,566 |
| Chỉ lấy | 5Q | 43,620 | — | 65,6150 | 150,42 | 0 | 0 | 37,059 |
| Lấy + fill | 5O | 41,790 | 480 | 120,2375 | 133,91 | 1 | 0 | 77,266 |
| Lấy + fill | 5P | 38,280 | 493 | 116,9850 | 133,58 | 0 | 0 | 75,882 |
| Lấy + fill | 5Q | 38,735 | 490 | 119,6200 | 136,34 | 0 | 0 | 75,773 |

Gộp cả hai chế độ, 5Q tiêu thụ **92,618 mana/ca**, giảm **3,76%** so với 5P. 5Q đổi bước hoặc chờ 504 lần khi nhận biết người. Pin thấp nhất còn **75/200**, không có xe cháy hoặc cạn pin trên bộ độc lập và bộ hồi quy. Kết quả này chỉ áp dụng cho các ca đã chạy.

**Chưa đạt toàn bộ mục tiêu.** Giá trị giao của 5Q thấp hơn 5O ở cả hai chế độ. So với 5P, khi chỉ lấy, xe tiết kiệm 9,875 mana/ca nhưng giao ít hơn 3,495 điểm/ca. Khi lấy + fill, xe giao thêm 0,455 điểm/ca, dùng thêm 2,635 mana/ca và fill ít hơn ba kiện. Điểm tổng bình quân giảm từ 57,724 xuống 56,416. Giữ 5P để đối chiếu.

[Mở dashboard](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5q#objectives) để lọc theo khoảng cách lửa. Chọn **Chi tiết 200 cặp độc lập** để tìm các ca tăng, giảm hoặc tiết kiệm nhiều nhất. Phần mô phỏng dùng 20 seed phát triển ở mỗi chế độ.

## Tầng 5P · Ba xe và năm người đi bộ

[Chạy mô phỏng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5p) rồi bấm **Lần né tiếp theo**. N1–N5 là năm người đi bộ. Vùng hình thoi có bán kính 3 ô tính theo hàng và cột. Viền tím đánh dấu bước dự định, nét đứt xanh chỉ đường A* đề xuất cho tối đa 5 tick. Xe thực hiện bước đầu tiên đã được xác nhận rồi quan sát lại. Nút **Xem 5O cùng tick** cho phép đối chiếu tại cùng thời điểm.

[Dashboard](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5p#objectives) mở sẵn bộ độc lập. Mở **Chi tiết** để sắp xếp từng cặp theo mức tăng, giảm giá trị giao, số kiện fill hoặc mana tiết kiệm. 20 ca phát lại mỗi chế độ thuộc bộ phát triển. Cả hai chính sách đều có cùng năm người và cùng luật cấm trùng ô, đổi chỗ. Các tầng trước giữ nguyên dữ liệu một người.

**5O → 5P trên [400 cặp ca độc lập](results/p5p_holdout.csv)** · 200 seed 188000–188199, mỗi seed hai chế độ.

| Chế độ | Điểm giao/ca | Tổng kiện fill | Mana đội/ca | Điểm tổng/ca | Xe cháy | Xe cạn | Pin thấp nhất |
|---|---:|---:|---:|---:|---:|---:|---:|
| Chỉ lấy | 54,365 → 49,755 | — | 84,21 → 74,715 | 45,444 → 42,284 | 1 → 0 | 0 → 0 | 91 → 93 |
| Lấy + fill | 50,915 → 44,905 | 505 → 508 | 129,96 → 125,92 | 88,419 → 83,113 | 0 → 0 | 0 → 0 | 73 → 78 |

Gộp hai chế độ, đội xe tiết kiệm 6,77 mana/ca (6,32%). Số lượt xe cách người tối đa 1 ô giảm từ 757 xuống 568. 5P đã đổi bước hoặc chờ 580 lần sau khi phát hiện người.

**Giới hạn** · 5P chưa tăng đồng thời giá trị giao ở cả hai chế độ và số kiện fill. Kết quả an toàn chỉ áp dụng cho các ca mô phỏng. [Giải phẫu 5P](GIAI_PHAU.md#tang-5p) trình bày cách tính điểm, điều kiện thu xe và các ca lỗi.

## Tầng 5O · Ba xe khi lửa gần cửa

[Đối chiếu 5N → 5O](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5o#objectives) · [Kiểm tra độc lập](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5o&subset=holdout#objectives) · [Chỉ lấy](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5o&mode=pick) · [Dữ liệu](results/p5o_gate.csv)

Bộ chính có 250 seed × 2 chế độ, kho 120 × 60, mỗi ca 360 tick. Chỉ xét kịch bản lửa gần cửa. Mỗi xe vẫn có 200 mana và trả thêm 0,5 mana khi rẽ 90°. Bấm **Tới lúc lửa tiến gần** rồi đổi thuật toán để so cùng tick. Mỗi chế độ có 20 ca phát lại, bảng tổng hợp có thêm bộ hồi quy và bộ độc lập.

| Nhóm ca | Điểm giao/ca 5N → 5O | Tổng kiện fill | Mana đội/ca | Pin thấp nhất |
|---|---:|---:|---:|---:|
| Chính · chỉ lấy | 59,028 → 59,244 | 0 → 0 | 82,020 → 81,316 | 88 → 93 |
| Chính · lấy + fill | 53,404 → 53,556 | 648 → 656 | 131,496 → 131,276 | 69 → 86 |
| Hồi quy · chỉ lấy | 58,028 → 57,648 | 0 → 0 | 82,288 → 82,318 | 96 → 88 |
| Hồi quy · lấy + fill | 54,998 → 53,670 | 1353 → 1372 | 133,388 → 132,692 | 65 → 74 |
| Độc lập · chỉ lấy | 57,870 → 57,000 | 0 → 0 | 84,795 → 81,850 | 76,5 → 105 |
| Độc lập · lấy + fill | 55,680 → 53,940 | 257 → 262 | 135,680 → 134,130 | 97 → 100 |

Trên [500 cặp chính](results/p5o_gate.csv), giá trị giao bình quân tăng từ 56,216 lên 56,400 điểm/ca. Số kiện fill tăng 648 → 656. Tiêu hao giảm từ 106,758 xuống 106,296 mana/ca (−0,43%). Điểm tổng tăng từ 71,460 lên 72,010. Pin thấp nhất tăng 69 → 86 trên 200. Có 64 ca không xuất xe ở mỗi phiên bản.

**Giới hạn** · Trong 200 cặp độc lập, 5O thêm 5 kiện và tiết kiệm 2,248 mana/ca nhưng giảm 1,305 điểm giao/ca. Điểm tổng giảm 70,951 → 70,871. Tính trên 1.700 ca 5O của cả ba bộ, không ghi nhận xe cháy hoặc chạm 0, pin thấp nhất 74/200. 5N có 7 xe cháy và pin thấp nhất 65/200. Chưa thể kết luận 5O luôn tăng giá trị giao hoặc an toàn trước mọi diễn biến lửa.

Chạy từ thư mục gốc với ba mạng và dữ liệu 5N đã lưu. Lệnh cuối tái tạo kết quả và dashboard từ trọng số đã có.

```sh
python -m experiments.train_p5o
python -m experiments.tune_p5o
python -m experiments.run_p5o
python -m pytest -q
```

## Tầng 5N · Chi phí xoay của ba xe trong kho 120 × 60

[So sánh 5M và 5N](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5n#objectives) · [Xem R2 xoay tại tick 3](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5n&seed=2&tick=3&scope=case) · [Kiểm tra độc lập](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5n&subset=holdout#objectives)

Mỗi tick trên sàn tốn 1 mana, cộng 0,5 khi rẽ 90° hoặc 1 khi quay 180°. Thanh pin hiển thị số thực sau khi trừ phí. Bấm **Tới lần xoay tiếp** để kiểm tra, rồi đổi giữa hai thuật toán cùng tick. Bản 5M trong trang này đã được chạy lại với phí xoay. Trang 5M gốc giữ nguyên kết quả cũ.

| Nhóm ca | Điểm giao/ca 5M → 5N | Kiện fill 5M → 5N | Mana đội/ca 5M → 5N |
|---|---:|---:|---:|
| Xa · chỉ lấy | 345,27 → 347,46 | — | 741,56 → 635,41 |
| Xa · lấy + fill | 340,36 → 343,33 | 1.500 → 1.500 | 835,74 → 694,32 |
| Gần · chỉ lấy | 58,86 → 59,03 | — | 81,79 → 82,02 |
| Gần · lấy + fill | 52,69 → 53,40 | 642 → 648 | 129,94 → 131,50 |

Mỗi dòng có 250 cặp ca. Tính trên 1.000 cặp, giá trị giao tăng 1,507 điểm/ca, tiêu hao giảm **13,74%**. Mức tiết kiệm tập trung ở nhóm lửa xa. Pin thấp nhất 15 → 19 trên 200, số ca dưới 18 mana giảm 80 → 0. Không ghi nhận xe cháy hay cạn pin. Trên [120 cặp độc lập](results/p5n_holdout.csv), mức giao tăng 1,05 điểm/ca, tiêu hao giảm 66,05 mana/ca, hai bản cùng fill 251 kiện.

[Giải phẫu 5N](GIAI_PHAU.md#tang-5n) · [Notebook](notebooks/05n_chi_phi_xoay.ipynb) · [Mã điều phối](src/planners/rl_dqn/eco.py)

Để tái lập từ 5M, chạy theo thứ tự sau tại thư mục gốc.

```bash
python -m experiments.baseline_p5n
python -m experiments.train_p5n
python -m experiments.tune_p5n
python -m experiments.check_p5n
python -m experiments.run_p5n
python -m pytest -q
```

## Tầng 5M · Ba xe giao hàng và fill

5M chuyên cho ba xe. Mạng phân công xét thêm độ gấp của món xa, số kiện fill còn chờ, pin dự kiến và khoảng cách giữa các đích. Mỗi ca vẫn có 360 tick, 200 mana mỗi xe và một cổng sạc. [Cấu hình một xe của 5L](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5l&count=1) vẫn hoạt động.

**Khi lửa xa cửa**, mỗi chế độ có 440 cặp ca. 5M giao thêm 11,382 điểm/ca khi lấy kèm fill và 14,505 điểm/ca khi chỉ lấy. Đội xe đặt **2.640/2.640 kiện** so với 2.638 của 5L. Hai phiên bản đều đã gần trần sáu kiện mỗi ca. Thời gian hoàn tất bình quân tăng nhẹ từ 224,27 lên 224,85 tick, tính ca thiếu kiện ở tick 360.

| Vùng lửa | Chế độ | Cặp ca | Giá trị giao/ca 5L → 5M | Tổng kiện fill 5L → 5M |
|---|---|---:|---:|---:|
| Xa | Chỉ lấy | 440 | 421,24 → 435,74 | — |
| Xa | Lấy + fill | 440 | 418,64 → 430,02 | 2.638 → 2.640 |
| Gần | Chỉ lấy | 440 | 100,12 → 100,00 | — |
| Gần | Lấy + fill | 440 | 90,65 → 90,07 | 1.078 → 1.086 |
| Cả hai | Chỉ lấy | 880 | 260,68 → 267,87 | — |
| Cả hai | Lấy + fill | 880 | 254,65 → 260,05 | 3.716 → 3.726 |

Trong **1.760 cặp ca**, pin thấp nhất của cả hai là 18/200. 5L có sáu xe cháy ở nhóm bổ sung. 5M không ghi nhận xe cháy hoặc chạm 0 mana, kể cả [80 ca lửa gần chạy riêng](results/p5m_audit.csv). Một số ca đã được dùng để sửa luật an toàn. Kết quả này chỉ áp dụng cho tập đã chạy.

Mức tăng giao tập trung ở kho nhỏ. Tại kho 120 × 60 khi lửa xa và có fill, giá trị giao giảm 2,66 điểm/ca. [Phép thử đổi trọng số](results/p5m_ablation.csv) cho thấy phần lớn mức tăng khi lửa xa đến từ cách phân công và ghép tuyến. Xem [phân tích 5M](GIAI_PHAU.md#tang-5m) để đọc kết quả theo kho và mức tiêu hao.

[Phát lại 3 xe lấy + fill](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5m&mode=mixed&size=60&fire=far&seed=2&scope=case) · [Chỉ lấy](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5m&mode=pick&size=60&fire=far&seed=2&scope=case) · [Xem cả hai vùng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5m&region=all#objectives)

Chọn từng kiện trên biểu đồ để tua tới tick hoàn tất rồi đổi thuật toán tại cùng thời điểm. Các thẻ ở phần phát lại dùng 80 ca mỗi chế độ. Bảng ba xe tính cả dữ liệu bổ sung. [Notebook](notebooks/05m_ba_xe_giao_va_fill.ipynb) phân tích riêng từng kho, thời điểm hoàn thành fill, độ biến động theo seed và tác động của trọng số.

Để tái lập từ dữ liệu và trọng số 5L, chạy ở thư mục gốc.

```bash
python -m experiments.train_p5m
python -m experiments.tune_p5m
python -m experiments.large_p5m
python -m experiments.run_p5m
python -m pytest -q
```

## Tầng 5L · Giao hàng và dự phòng năng lượng

5L học tiếp ba mạng Double-DQN từ 5K. Mạng phân công tính thêm thời gian sạc cho cả chuyến ghép, ưu tiên fill một xe và kiểm tra lại đường về khi lửa tiến nhanh. Giữ nguyên 200 mana mỗi xe, 360 tick, một cổng sạc, hành trình của người đi bộ và quy luật lan lửa.

**2.560 cặp ca, 640 cặp mỗi nhóm.** Giá trị giao tính bằng điểm hàng đã về cửa mỗi ca. Fill tính bằng kiện đã đặt lên kệ mỗi ca.

| Đội và chế độ | Giao 5K → 5L | Δ giao | Fill 5K → 5L | Pin thấp nhất 5K → 5L |
|---|---:|---:|---:|---:|
| 1 xe lấy + fill | 186,780 → 188,134 | +1,355 | 2,116 → 2,225 | 11 → 18 |
| 3 xe lấy + fill | 251,423 → 253,806 | +2,383 | 4,120 → 4,202 | 8 → 18 |
| 1 xe chỉ lấy | 190,189 → 194,214 | +4,025 | — | 12 → 18 |
| 3 xe chỉ lấy | 256,186 → 260,516 | +4,330 | — | 11 → 18 |

Một xe fill thêm **70 kiện**, ba xe thêm 52 kiện. Số ca xuống dưới 15 mana giảm từ **288 xuống 0**. Cả hai phiên bản đều có 0 xe cháy và 0 xe cạn pin trên bộ so sánh. Điểm tổng tăng từ 223,321 lên 227,118. Trung bình đội xe dùng thêm 1,802 mana/ca.

Trên [480 cặp mới](results/p5l_unseen.csv), 4/5 mục tiêu tăng. Đội ba xe lấy + fill giảm 1,708 điểm giao/ca và thêm 16 kiện trong 120 ca. Mức tăng giao khi một xe lấy + fill còn bất định trên toàn bộ mẫu. [Notebook](notebooks/05l_du_phong_nang_luong.ipynb) tính khoảng tin cậy theo seed và [tách ảnh hưởng của trọng số](results/p5l_ablation.csv).

**Xem một ca** · [1 xe giao 350 → 366 và fill 2 → 3](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5l&mode=mixed&count=1&size=60&fire=far&seed=62001&scope=case) · [3 xe chỉ lấy giao 451 → 461](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5l&mode=pick&count=3&size=60&fire=far&seed=7&scope=case) · [3 xe lấy + fill khi lửa gần](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5l&mode=mixed&count=3&size=120&fire=near&seed=62002&scope=case)

Ở trạm sạc, chọn **Pin thấp nhất** hoặc **Dự báo trước chuyến**. Các thẻ phát lại dùng 80 ca mỗi nhóm. [Bảng năm mục tiêu](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5l#objectives) dùng toàn bộ 640 cặp mỗi nhóm.

Để tái lập từ dữ liệu và trọng số 5K, chạy ở thư mục gốc.

```bash
python -m experiments.train_p5l
python -m experiments.tune_p5l
python -m experiments.run_p5l
python -m pytest -q
```

## Tầng 5K · Giá trị giao và số kiện fill

So sánh 5K với 5J trên **2.080 cặp ca**, mỗi nhóm có 520 cặp cùng bản đồ, lửa, số xe, chế độ và seed. Đơn vị là điểm giao và số kiện đưa lên kệ trung bình mỗi ca. Cột chênh lệch dùng số gốc trước khi làm tròn.

| Đội và chế độ | Giao 5J → 5K | Δ giao | Fill 5J → 5K | Δ fill |
|---|---:|---:|---:|---:|
| 3 xe chỉ lấy | 248,875 → 256,331 | +7,456 | — | — |
| 1 xe lấy + fill | 184,358 → 186,956 | +2,598 | 2,052 → 2,092 | +0,040 |
| 3 xe lấy + fill | 244,687 → 251,013 | +6,327 | 4,058 → 4,123 | +0,065 |
| 1 xe chỉ lấy, đối chứng | 187,808 → 190,775 | +2,967 | — | — |

Hai phiên bản đều có **0 xe cháy và 0 xe chạm 0 mana** trên bộ đánh giá. Mức thấp nhất giảm từ 16 xuống 8/200. Cả năm mục tiêu đều tăng trung bình trên [1.600 cặp cũ](results/p5k_corridor.csv) và riêng [480 cặp mới](results/p5k_unseen.csv). Độ tăng fill của một xe còn nhỏ, khoảng tin cậy 95% theo seed từ −0,023 đến +0,104 kiện/ca. [Thử nghiệm đổi trọng số](results/p5k_ablation.csv) cho thấy lợi ích của đội ba xe chủ yếu đến từ luật chọn đường và điều phối.

**Mở lại một ca** · [3 xe chỉ lấy, giao 528 → 551](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5k&mode=pick&count=3&size=60&fire=far&seed=2&scope=case) · [1 xe fill 2 → 4](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5k&mode=mixed&count=1&size=60&fire=far&seed=4&scope=case) · [3 xe xét lối khác ở tick 16](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5k&mode=mixed&count=3&size=60&fire=near&seed=1&scope=case&tick=16)

Để tái lập từ trọng số và dữ liệu 5J, chạy lần lượt ở thư mục gốc. Hai lệnh hiệu chỉnh tạo bảng CSV dùng để chọn tham số khi chạy mô phỏng.

```bash
python -m experiments.train_p5k
python -m experiments.tune_p5k
python -m experiments.solo_p5k
python -m experiments.run_p5k
python -m experiments.ablation_p5k
python -m pytest -q
```

## Tầng 5J · Cân bằng giá trị giao và số kiện fill

[Đối chiếu hai đội](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5j#balance) · [Ví dụ một xe](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5j&size=60&fire=far&count=1&seed=2&scope=case) · [Ví dụ ba xe](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5j&size=60&fire=near&count=3&seed=2&scope=case)

**Trong nhóm lấy kèm fill, cả hai quy mô đội đều tăng giá trị giao và số kiện fill trung bình.** Mỗi dòng dưới đây gồm 400 cặp ca. Dùng cùng 100 seed, hai bản đồ, hai vùng lửa, 360 tick mỗi ca và 200 mana mỗi xe.

| Xe | Công việc | Giá trị giao 5I → 5J | Kiện fill 5I → 5J | Điểm tổng 5I → 5J |
|---|---|---:|---:|---:|
| 1 | Lấy + fill | 181,800 → 183,565 | 1,970 → 2,085 | 202,860 → 206,840 |
| 3 | Lấy + fill | 241,985 → 243,803 | 4,000 → 4,080 | 280,167 → 283,748 |
| 1 | Chỉ lấy | 184,450 → 187,033 | — | 167,804 → 170,077 |
| 3 | Chỉ lấy | 248,738 → 248,575 | — | 212,148 → 211,656 |

Trên 1.600 ca mỗi chính sách, cả hai ghi nhận **0 xe cháy, 0 xe chạm 0 mana** và pin thấp nhất 16/200. Giữ cả 110 ca không xuất xe của mỗi bên. Giá trị giao của ba xe chỉ lấy giảm 0,1625 điểm/ca. Trong nhóm ba xe lấy kèm fill, ước lượng mức tăng giá trị giao còn bất định giữa các seed.

Bốn thẻ đầu trang mặc định dùng 80 ca phát lại của nhóm đang chọn. Bảng **5J so với 5I** cho phép lọc 400 ca mỗi nhóm, 30 seed mới hoặc 20 seed cuối sau khi chốt cấu hình. Trong 20 seed cuối, nhóm lấy kèm fill tăng 2,10 điểm giao và 0,10 kiện với một xe, tăng 3,575 điểm giao và 0,0875 kiện với ba xe.

[1.120 cặp cũ](results/p5j_balanced.csv) · [480 cặp mới](results/p5j_unseen.csv) · [Công thức và giới hạn](GIAI_PHAU.md#tang-5j) · [Phân tích theo seed](notebooks/05j_can_bang_giao_va_fill.ipynb)

Để tái lập, chạy từ thư mục gốc với dữ liệu và trọng số 5I trong repo.

```bash
python -m experiments.train_p5j
python -m experiments.tune_p5j
python -m experiments.near_p5j
python -m experiments.run_p5j
python -m pytest -q
```

## Tầng 5I · Ghép chuyến lấy và fill

**Một xe lấy kèm fill** giao thêm 2,23 điểm và đặt thêm 0,23 kiện mỗi ca so với 5H. Hai chính sách dùng cùng dữ liệu và quy tắc kho. Bảng dưới gộp 960 cặp ca cũ với 160 cặp mới, mỗi dòng có 280 ca cho mỗi chính sách.

| Xe | Công việc | Điểm giao 5H → 5I | Kiện fill 5H → 5I | Điểm tổng 5H → 5I |
|---|---|---:|---:|---:|
| 1 | Chỉ lấy | 185,05 → 187,90 | — | 168,42 → 171,14 |
| 1 | Lấy + fill | 181,94 → 184,17 | 1,74 → 1,97 | 198,34 → 205,21 |
| 3 | Chỉ lấy | 248,33 → 252,48 | — | 210,93 → 215,66 |
| 3 | Lấy + fill | 245,30 → 246,32 | 3,84 → 4,00 | 277,62 → 284,24 |

Cả hai chính sách có **0 xe cháy, 0 xe chạm 0 mana** và mức pin thấp nhất 16/200. Mỗi bên có 76 ca không xuất xe, vẫn tính trong trung bình. Kết quả giới hạn ở các ca đã chạy. Trên 40 cặp mới cho ba xe lấy kèm fill, số kiện tăng 0,10 nhưng giá trị giao giảm 0,925 điểm/ca.

[Xem ví dụ một xe ở tick 215](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5i&mode=mixed&size=60&fire=far&seed=9&count=1&scope=case&tick=215). Chọn **Xem 5H cùng tick** hoặc **Biểu đồ kiện fill**. Cuối ca 5I giao 296 điểm và fill 3 kiện, 5H giao 277 điểm và fill 2 kiện. Thẻ đầu trang mặc định tính trên 80 ca có thể phát lại. [Bảng tổng hợp](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5i#repeat) tính cả 280 ca mỗi nhóm.

[960 cặp ca cũ](results/p5i_paired.csv) · [160 cặp mới](results/p5i_unseen.csv) · [Phân tích thực nghiệm](notebooks/05i_gom_hang_va_fill.ipynb)

Chạy từ thư mục gốc với trọng số và dữ liệu 5H có sẵn trong repo.

```bash
python -m experiments.train_p5i
python -m experiments.tune_p5i
python -m experiments.solo_p5i
python -m experiments.run_p5i
python -m pytest -q
```

## Tầng 5H · Giá trị giao và an toàn đội xe

[Xem R3 gặp lửa ở tick 225](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5h&mode=pick&size=60&fire=far&seed=9&count=3&tick=225&scope=case&policy=5G%20Double-DQN). Nhấn **Xem 5H cùng tick** để đối chiếu. Ở ca này, 5G giao 323 điểm và mất một xe. 5H giao 406 điểm và giữ được cả đội.

**Giá trị giao trung bình** chỉ tính hàng lấy đã về cửa, tách khỏi điểm fill và chi phí. Mỗi dòng gồm 240 ca mỗi chính sách, cùng kho, lửa, người, hàng, quy mô đội và thời hạn. Bảng trên cùng của dashboard hiển thị 80 ca có thể phát lại. [Bảng tổng hợp](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5h#repeat) gộp thêm 120 ca kiểm tra lại và 40 ca độc lập.

| Xe | Công việc | 5G | 5H | Thay đổi | Xe cháy 5G → 5H |
|---|---|---:|---:|---:|---:|
| 1 | Chỉ lấy | 183,21 | 185,38 | +1,18% | 1 → 0 |
| 1 | Lấy + fill | 178,18 | 182,48 | +2,42% | 1 → 0 |
| 3 | Chỉ lấy | 245,15 | 250,08 | +2,01% | 1 → 0 |
| 3 | Lấy + fill | 233,61 | 247,08 | +5,77% | 1 → 0 |

**Không ghi nhận xe cháy hoặc chạm 0 mana trong 960 ca của bản 5H cuối cùng.** Pin thấp nhất 16/200. 5H có 66 ca không xuất xe, 5G có 72. Hai bên đều giữ các ca này trong trung bình. Mức tăng không đồng đều. Với một xe chỉ lấy trong riêng 80 ca phát lại, giá trị giao giảm 0,375 điểm/ca. Với một xe lấy kèm fill trên toàn bộ dữ liệu, số kiện fill giảm từ 2,19 xuống 1,75 mỗi ca. Đây là kết quả mô phỏng, chưa bảo đảm an toàn cho mọi diễn biến lửa.

Ba mạng Double-DQN học tiếp từ 5G qua 240 ca. Bộ phân công ước tính giá trị các món có thể gom trong cùng chuyến, giữ chỗ từng đích một. Xe xét nguy cơ cháy cả lúc đi, nâng và về. D* Lite tránh vùng sát lửa và xét lại đường ngắn khi đường vòng quá dài. Giữ nguyên 200 mana, 360 tick, dự phòng 18 mana và sáu kiện chờ tại cửa trong chế độ hỗn hợp.

[Dữ liệu đối chiếu](results/p5h_delivery.csv) · [Kiểm chứng độc lập 94000–94009](results/p5h_unseen.csv) · [Thử nghiệm đầu trước khi sửa quy tắc thoát](results/p5h_first.csv)

Từ thư mục gốc, chạy các lệnh dưới đây. Nếu dùng trọng số và cấu hình đã lưu, có thể bỏ ba lệnh đầu. Giữ kết quả 5G và bản thử đầu để tái sử dụng đúng các đối chứng.

```shell
python -m experiments.train_p5h
python -m experiments.tune_p5h
python -m experiments.priority_p5h
python -m experiments.run_p5h
python -m pytest -q
```

## Tầng 5G · Tối ưu điểm và bảo toàn năng lượng

[Theo dõi R2 về sạc ở tick 128](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5g&size=60&seed=2&tick=128) · [Xem lệnh thu xe trước khi lửa cắt đường](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5g&size=60&fire=near&seed=0&tick=23) · [Mở bảng đối chiếu](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5g#results)

5G huấn luyện tiếp ba mạng Double-DQN từ 5F trên 240 ca. Trước khi nhận việc, robot tính quãng đường qua lối kệ và dự trữ cho đường về. Khi cháy gần cửa, robot kiểm tra lại từng ô trên đường về dự kiến. Ưu tiên sạc tại cửa trước chuyến dài. Giữ 200 mana, 360 tick, trạm một cổng và dự phòng 18 mana của 5F.

**Điểm tổng trung bình mỗi ca.** So với 5E gốc khi chỉ lấy, 5E + Fill khi có sáu kiện chờ tại cửa và 5F có dự phòng. Mỗi cột dùng cùng kịch bản trong từng hàng. Điểm = giá trị giao + 20 × kiện fill − 100 × xe cháy − 0,1 × mana dùng.

| Bộ dữ liệu | Xe | Công việc | 5E | 5F | 5G |
|---|---:|---|---:|---:|---:|
| Gốc · 80 ca | 1 | Lấy | 147,63 | 145,10 | **173,91** |
| Gốc · 80 ca | 1 | Lấy + fill | 177,45 | 178,58 | **208,42** |
| Gốc · 80 ca | 3 | Lấy | 165,18 | 173,44 | **211,10** |
| Gốc · 80 ca | 3 | Lấy + fill | 232,20 | 229,26 | **266,27** |
| Độc lập · 40 ca | 1 | Lấy | 152,93 | 130,98 | **169,30** |
| Độc lập · 40 ca | 1 | Lấy + fill | 179,39 | 172,47 | **217,34** |
| Độc lập · 40 ca | 3 | Lấy | 178,00 | 196,29 | **225,77** |
| Độc lập · 40 ca | 3 | Lấy + fill | 242,19 | 258,64 | **290,73** |

Trên [bộ gốc](results/p5g_budget.csv), đội ba xe hơn 5E **27,80%** khi chỉ lấy và **14,67%** khi lấy kèm fill. So với 5F, mức tăng tương ứng là **21,72%** và **16,15%**. Giá trị giao ở chế độ hỗn hợp giảm nhẹ so với 5E, từ 237,93 xuống 236,75. Ít xe cháy hơn giúp tăng điểm tổng. Không phải ca nào 5G cũng thắng.

Không xe nào chạm 0, pin thấp nhất **17/200** trên 640 ca 5G gồm 320 ca gốc, 160 ca [kiểm tra lại](results/p5g_recheck.csv) và 160 ca [kiểm chứng độc lập](results/p5g_unseen.csv). Hệ thống vẫn có thể mất xe do cháy. Kết quả áp dụng cho các ca đã đo. [Bản trước khi kiểm tra hành lang](results/p5g_before_corridor.csv) được giữ riêng vì seed 82000–82009 đã giúp nhận ra điểm yếu. Chỉ dùng 83000–83009 cho kiểm chứng độc lập cuối cùng.

Chạy từ gốc repo. Có thể bỏ hai lệnh đầu để dùng trọng số và cấu hình đã chọn. Giữ các tệp dữ liệu 5F và bản trước cải tiến nếu cần tái tạo đối chứng.

```shell
python -m experiments.train_p5g
python -m experiments.tune_p5g
python -m experiments.run_p5g
python -m pytest -q
```

## Tầng 5F · Điều phối, phân công và sạc

[Đến tick 154 của seed 2](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5f&seed=2&tick=154). R2 có 48 mana và cách cửa 31 bước. Dự phòng 18 mana kích hoạt lệnh sạc. Chọn **5F DDQN** rồi **Tới lúc hết mana** để xem cùng xe chạm 0 ở tick 209 khi tắt lớp dự phòng.

Ba mạng Double-DQN cùng học trong 384 ca. Một mạng chọn giới hạn xe, một mạng chấm điểm công việc, một mạng chọn lúc sạc. D* Lite tìm đường. 5F dự phòng còn kiểm tra từng tick và giải phóng cửa cho xe về. Xem [giải phẫu](GIAI_PHAU.md#tang-5f), [cấu hình](configs/p5f_joint.json), [lịch học](results/p5f_training.csv) và [hiệu chỉnh](results/p5f_validation.csv).

**Mỗi dòng gồm 80 ca ba xe.** Điểm tổng = giá trị giao + 20 × kiện fill − 100 × xe cháy − 0,1 × mana tiêu hao. Ba cột cuối đếm tổng số. 5E + Fill là bản mở rộng danh sách việc của 5E, dùng cùng sáu kiện đặt trước tại cửa như 5F.

| Công việc | Chính sách | Điểm/ca | Kiện fill/ca | Xe chạm 0 | Xe cháy | Ca không xuất xe |
|---|---|---:|---:|---:|---:|---:|
| Chỉ lấy | 5E gốc | 165,18 | 0 | 2 | 29 | 3 |
| Chỉ lấy | 5F DDQN | 174,67 | 0 | 7 | 12 | 6 |
| Chỉ lấy | 5F dự phòng | 173,44 | 0 | **0** | 12 | 6 |
| Lấy và fill | 5E + Fill | 232,20 | 3,38 | 4 | 24 | 3 |
| Lấy và fill | 5F DDQN | 237,22 | 3,25 | 14 | 10 | 6 |
| Lấy và fill | 5F dự phòng | 229,26 | 3,30 | **0** | 13 | 6 |

**Pin nhỏ nhất là 16/200** trong 320 ca 5F dự phòng (một và ba xe) cùng [80 ca ba xe bổ sung](results/p5f_stress.csv). Đây là kết quả thực nghiệm. Với ba xe, 5F dự phòng hơn 5E 8,26 điểm khi chỉ lấy, kém 2,94 điểm khi có fill. Với một xe, chênh lệch lần lượt là −2,53 và +1,13. Không gộp điểm của hai loại công việc.

Chạy từ gốc repo. Có thể bỏ lệnh đầu nếu dùng trọng số đã lưu. Dashboard đọc từng bộ phát lại theo chế độ.

```shell
python -m experiments.train_p5f
python -m experiments.run_p5f
python -m experiments.stress_p5f
python -m pytest -q
```

## Tầng 5E · Double-DQN chọn lúc về sạc

[Xem R3 chờ R1 nhả cổng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5e&seed=2&tick=84) · [Xem R3 yêu cầu sạc từ trong kho](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5e&size=60&seed=3&tick=28) · [Xem R1 cạn pin](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5e&seed=62000&tick=308)

Tầng 5E kéo dài ca từ 120 lên **360 tick**. Xe xuất phát với 200 mana, mất 1 mỗi tick hoạt động. [Trạm một cổng](src/simulation/station.py) nằm ở cửa xuất, phục vụ theo thứ tự đến, nạp tối đa 10 mana/tick tới khi đầy. Xe trên đường về vẫn phải tránh người, xe khác và lửa. Xe chờ sạc ở ngoài sàn. Mở **Tới lúc cắm sạc**, **Tới lúc đầy** hoặc nhấn biểu đồ mana để tua. Cả 20 seed đều phát lại được.

So sánh cùng mặt bằng, hàng, người, cháy, thời hạn và bộ chọn hàng 5D. Mỗi dòng là trung bình 80 ca ba xe. Số xe cạn pin là tổng trên 80 ca.

| Điều phối | Điểm ròng/ca | Giá trị giao/ca | Chuyến/ca | Mana dùng/ca | Xe cạn pin |
| --- | ---: | ---: | ---: | ---: | ---: |
| 5D Ngưỡng 5C · không sạc | 147,41 | 219,69 | 2,93 | 347,80 | 89 |
| 5D + sạc 50 · cùng trạm | 155,97 | 232,60 | 3,34 | 391,35 | 24 |
| 5E Double-DQN | **165,18** | **241,36** | **3,63** | 399,36 | **2** |

5E hơn 5D gốc **12,05%** điểm ròng và hơn quy tắc sạc ở 50 mana **5,91%**. So với 5D gốc, 5E thắng 39, hòa 31, thua 10 ca. Khi cháy gần cửa, 5E còn âm 8,13 điểm/ca. Hai ca hết mana ở kho lớn có seed [62000](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5e&seed=62000&tick=308) và [62004](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5e&seed=62004&tick=284).

Mạng học thời điểm sạc. Quy mô đội vẫn theo ngưỡng 7, 13, 19 ô của 5D Ngưỡng 5C. Xem [cấu hình](configs/p5e_charge.json), [lịch học](results/p5e_training.csv), [chọn bản lưu](results/p5e_validation.csv), [hiệu chỉnh](results/p5e_calibration.csv) và [điểm cộng đã chọn](configs/p5e_selected.json). Chạy từ gốc repo. Có thể bỏ hai lệnh đầu để dùng [trọng số đã lưu](data/checkpoints/charge_dqn.npz) và cấu hình đã chọn.

```bash
python -m experiments.train_p5e
python -m experiments.tune_p5e
python -m experiments.run_p5e
python -m pytest -q
```

Để chạy ngoại tuyến, giữ `fleet.html`, `fleet.js`, `charging.js` và `charge-data.js` trong `docs/`, mở `fleet.html?stage=5e` trên trình duyệt. Các chế độ 120 tick dùng bộ dữ liệu riêng.

## Tầng 5D · Học số xe lấy hàng và thời điểm gọi về

Mở [ca ba xe ở tick 40](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5d&seed=3&tick=40). Mạng chọn mức 0. R1 đã quay về nên chỉ R2 và R3 nhận lệnh. Cả ba vẫn phải chạy qua cửa. Nhấn **Tới lần đổi giới hạn** để xem quyết định tiếp theo. So sánh với [ca hai xe cháy ở kho lớn](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5d&size=120&seed=6&tick=40).

Mỗi xe có **200 mana** cho cả ca. Cứ một tick hoạt động trên sàn thì trừ 1 mana, kể cả nâng, chờ và nhường. Chờ ngoài sàn không hao. Không hồi mana khi giao. Điểm ròng = giá trị giao − 100 × số xe cháy − 0,1 × tổng mana tiêu hao. Ca chuẩn dài 120 tick. [Kiểm thử ca dài](tests/test_dispatch.py) xác nhận xe ngừng khi hết năng lượng.

Mỗi 10 tick, [Double-DQN điều phối](src/planners/rl_dqn/dispatch.py) chấm các mức 0 tới số xe còn dùng được. Mạng chọn giới hạn lấy hàng. Quy tắc ưu tiên chọn xe cụ thể cần gọi về. Hai dòng 5D dùng cùng bộ chấm ngăn hàng và D* Lite. Dòng **5D Ngưỡng 5C** giữ ngưỡng 7, 13, 19 để tách tác động của mạng điều phối.

| Ba xe · điểm ròng | 40 ca cũ | 40 ca mới | Gộp 80 ca | Xe cháy/ca | Mana đội/ca |
| --- | ---: | ---: | ---: | ---: | ---: |
| Utility | 111,3225 | 85,5575 | 98,44 | 0,40 | 290,60 |
| 5C Linh hoạt | 109,665 | 132,49 | 121,0775 | 0,30 | 179,475 |
| 5D Ngưỡng 5C | 115,3625 | 131,9775 | **123,67** | 0,2875 | 180,675 |
| 5D Double-DQN | **128,21** | 113,325 | 120,7675 | **0,10** | **142,825** |

5D Double-DQN hơn Utility 22,33 điểm trung bình trên 80 ca, thắng 43 ca và thua 37. Lợi thế đến từ giảm cháy và giảm tiêu hao. Giá trị giao bình quân giảm 22,45 điểm và hai ca không xuất xe. So với 5C Linh hoạt, 5D học cao hơn ở bộ cũ và thấp hơn ở bộ mới, gộp lại thấp hơn 0,31 điểm. [Giải phẫu COSH](GIAI_PHAU.md) trình bày chi tiết luật, bẫy, công thức, thời điểm quyết định và giới hạn của thí nghiệm.

[Huấn luyện](results/p5d_training.csv) dùng 768 ca. [Hiệu chỉnh](results/p5d_validation.csv) chọn bản sau ca 576 trong bốn bản lưu. Có thể bỏ lệnh đầu để chạy thẳng từ [trọng số đã chọn](data/checkpoints/dispatch_dqn.npz) và dữ liệu 5B, 5C có trong repo.

```bash
python -m experiments.train_p5d
python -m experiments.run_p5d
python -m pytest -q
```

## Tầng 5C · Double-DQN dùng chung cho đội xe

Mở [seed 7 ở tick 18](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5c&seed=7&tick=18). Khi lửa cách cửa 13 ô, R1 nhận lệnh về. Hai xe vẫn ở trên sàn nhưng chỉ một xe được lấy hàng. Chọn **Xem ghép việc** để đọc điểm Q và điểm phân công. Chọn **Tới lệnh thu xe** để theo dõi lệnh gọi về, rồi đổi sang [seed 1](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5c&seed=1&tick=3) để xem trường hợp thu quá sớm.

Mạng dùng chung được [huấn luyện](results/p5c_training.csv) trên 240 ca ba xe. **5C Q** lần lượt chọn đích còn trống. **5C Ghép** chấm thêm năng suất và khoảng cách giữa các đích, rồi xét các tổ hợp phân công không trùng ngăn ở cùng tick. **5C Linh hoạt** thêm quy tắc thu xe. [180 lượt hiệu chỉnh](results/p5c_validation.csv) chọn [trọng số và ngưỡng](configs/p5c_selected.json) trước khi chấm trên seed 0–9. Khi lửa cách cửa ≤7, 8–13, 14–19 hoặc ≥20 ô, giới hạn tương ứng là 0, 1, 2 hoặc 3 xe lấy hàng. Cả ba dùng D* Lite.

| Ba xe · 40 ca mỗi cấu hình | Điểm xa cửa | Điểm gần cửa | Điểm chung | Xe cháy/ca gần cửa |
| --- | ---: | ---: | ---: | ---: |
| 5B · DQN 4C | 203,695 | −89,775 | 56,960 | 1,60 |
| 5B · Double-DQN | 207,470 | −23,475 | 91,9975 | 1,20 |
| 5B · Utility | 250,965 | −28,320 | 111,3225 | 0,80 |
| 5C Q | 234,605 | −80,545 | 77,030 | 1,40 |
| 5C Ghép | 245,595 | −114,705 | 65,445 | 1,50 |
| 5C Linh hoạt | 245,595 | −26,265 | 109,665 | 0,80 |

Khi lửa gần cửa, thu xe giúp tăng 88,44 điểm so với chỉ ghép việc. Điểm trung bình vẫn âm. Trên cả hai vùng, 5C Linh hoạt thắng DQN 4C ở 34/40 ca. So với Utility, 5C thắng 18, hòa 1, thua 21 và thấp hơn trung bình 1,6575 điểm. Xem đủ bảy mốc 5B trong bảng **So sánh hiệu quả cuối ca**.

Để tái lập, dùng dữ liệu 5B trong repo hoặc tạo lại bằng `python -m experiments.run_p5_fleet` trước. Ba bước sau lần lượt ghi [trọng số](data/checkpoints/team_dqn.npz), chọn tham số rồi cập nhật CSV cùng dữ liệu web. Có thể chỉ chạy bước cuối với trọng số và cấu hình đã lưu.

```bash
python -m experiments.train_p5c
python -m experiments.tune_p5c
python -m experiments.run_p5c
```

## Tầng 5B · Nhiều chuyến và nhiều robot

Mở [ca ba xe D* Lite](https://kieuducthien-art.github.io/COSH/fleet.html?seed=4&tick=7). R3 nhường đường ở tick 7 và 8. Sau đó, cả ba xe đều hoàn thành hai chuyến, giao 12 món với tổng giá trị 328. Chọn **Tới lượt nhường** để tua giữa các lần xe phải nhường. So sánh với [ca cháy gần cửa](https://kieuducthien-art.github.io/COSH/fleet.html?fire=near&seed=0&policy=Utility).

Mỗi ca có một cửa xuất, 20 món, giỏ ba món mỗi xe và 120 tick. Xe xếp hàng ngoài sàn và trở lại hàng chờ sau khi giao. Tồn kho, lửa, người và đồng hồ được giữ xuyên suốt các chuyến. Một ngăn chỉ được một xe đặt trước. [Bộ điều phối](src/simulation/fleet.py) xét đề xuất của cả đội trước khi di chuyển, cho phép chờ hoặc né, cấm trùng ô và đổi chỗ trực diện. Xe cháy dừng hoạt động.

Thí nghiệm dùng hai kho, hai vùng phát cháy, seed 0–9, đội một hoặc ba xe và bảy thuật toán. Mỗi ô dưới đây là trung bình 40 ca. Điểm đội bằng giá trị hàng đã giao trừ 100 cho mỗi xe cháy và 0,1 cho mỗi tick mỗi xe hoạt động, kể cả thời gian chờ trên sàn.

| Thuật toán | Điểm 1 xe | Điểm 3 xe | Chuyến giao 3 xe | Giá trị giao 3 xe |
| --- | ---: | ---: | ---: | ---: |
| A* | 76,34 | 41,18 | 1,975 | 151,80 |
| D* Lite | 73,39 | 34,51 | 2,100 | 159,45 |
| Utility | 82,27 | 111,32 | 2,300 | 180,50 |
| Double-DQN | 75,38 | 92,00 | 3,175 | 176,18 |
| DQN + D* | 75,20 | 65,78 | 3,150 | 177,93 |
| DQN 4C | 60,86 | 56,96 | 3,125 | 160,55 |
| 4C + Guard | 70,43 | 53,01 | 3,625 | 166,03 |

Khi lửa bắt đầu xa cửa, điểm trung bình của bảy thuật toán tăng từ 139,00 lên 221,70 khi thêm hai xe. Khi lửa gần cửa, điểm giảm từ 7,82 xuống −91,77 vì phần phạt cháy tăng mạnh. Các mạng dùng trọng số đã học cho một chuyến. Đây là kiểm tra trên lưới rời rạc, chưa xét quán tính và kích thước thật của robot.

Chạy lại từ thư mục gốc bằng hai lệnh dưới đây. [Cấu hình](configs/p5_fleet.json) xác định thời lượng, số xe và nhóm kịch bản. Trình phát ngoại tuyến cần `fleet.html`, `fleet.js`, `fleet-data.js`, `team-data.js` và `dispatch-data.js` trong cùng thư mục `docs/`.

```shell
python -m experiments.run_p5_fleet
python -m pytest -q
```

## Phát lại thuật toán từ trên cao

[![Bản đồ theo xe, Gantt, công thức và đối chiếu bốn thuật toán](docs/simulation.png)](https://kieuducthien-art.github.io/COSH/simulation.html)

Mở [trình mô phỏng](https://kieuducthien-art.github.io/COSH/simulation.html) để xem trực tiếp. Khi chạy ngoại tuyến, mở `docs/simulation.html` và giữ hai tệp `simulation.js`, `replays.js` trong cùng thư mục.

1. Chọn kho và tình huống. Mặc định là seed 7 trong notebook 04. Nhấn **Phát** để camera bám theo xe hoặc **Xem toàn kho** để quan sát từ xa. **Tạm dừng** giữ nguyên vị trí, **Tiếp tục** chạy tiếp và **Dừng** đưa xe về tick 0. Khi hết lượt, chọn **Phát lại**.
2. Quan sát đường xanh liền đã đi, đường đứt dự kiến và các ô xanh nhạt mà bộ tìm đường vừa mở. A2 nghĩa là nhãn A tại tầng 2. Một cột kệ có nhiều ngăn sẽ ưu tiên hiển thị mục tiêu hiện tại.
3. Nhấn một thanh Gantt để đổi thuật toán và tua tới cùng tick. Hai nút ±1 dừng và dịch từng tick. Các thanh phân biệt đi tới kệ, nâng, về cửa và nhường người. Công thức, giá trị lựa chọn và số đỉnh mở thay đổi theo thuật toán.
4. Dashboard cho phép đối chiếu lượt hiện tại, 36 kết quả của chín bẫy trên kho đã chọn hoặc trung bình 50 seed. Chọn một dòng để xem lại hành trình đó.
5. Mở [Quyết định](https://kieuducthien-art.github.io/COSH/simulation.html#analysis) để xem từng chặng, phương án xếp thứ hai, số đỉnh mở và lý do hủy. Chọn khoảng tick để tua về đầu chặng. Hai quyết định có thể cùng tick khi xe hủy mục tiêu trước khi di chuyển.

Chế độ gốc và 4B hiển thị bốn cấu hình mỗi chế độ. Tầng 4C hiển thị cả bảy cấu hình với 700 lượt đối chứng và 126 lượt bẫy. Các bẫy đặt trước sự kiện, vị trí xuất phát hoặc tốc độ cháy nên được loại khỏi điểm trung bình.

## Tầng 4C · Học lại và kiểm tra đường về

Double-DQN học trực tiếp với D* Lite trong [240 chuyến](results/p4c_training.csv), cập nhật 2.610 lần rồi lưu [checkpoint riêng](data/checkpoints/trip_dstar.npz). Hai bản mới dùng chung trọng số. Thử trên 50 seed mỗi kho, tách khỏi seed học 10000–10239.

| Cấu hình | Điểm TB | Giao có hàng | Cháy xe | Kẹt | Tổng đỉnh mở TB |
| --- | ---: | ---: | ---: | ---: | ---: |
| A* | 23,515 | 56% | 20% | 24% | 1.944,58 |
| D* Lite | 20,184 | 54% | 22% | 24% | 214,85 |
| Utility | 43,303 | 48% | 2% | 49% | 3.581,57 |
| Double-DQN + A* | 26,871 | 66% | 14% | 20% | 1.702,53 |
| DQN + D* · 4B | 22,268 | 64% | 18% | 18% | 171,35 |
| DQN 4C | 18,324 | 65% | 17% | 18% | 248,21 |
| 4C + Guard | 33,303 | 87% | 8% | 5% | 302,86 |

Utility còn một lượt hết giờ. Riêng việc học lại làm giảm 3,944 điểm trung bình so với 4B. Bật kiểm tra đường về trên mạng mới giúp tăng 14,979 điểm so với DQN 4C. Trong 100 cặp, điểm tăng 28 lần, bằng 62 lần và giảm 10 lần. Kiểm tra chiếm 188,13 trong 302,86 đỉnh mỗi lượt. Các kết quả này dùng một lần huấn luyện trên hai bản đồ.

**Khi xe chọn thêm hàng**, A* thử tuyến đến kệ, nâng và trở về trên bản đồ cháy hiện tại. Biên thời gian M lấy mức nhỏ nhất giữa thời gian còn dư của chuyến và thời gian dư trước khi lửa tới từng ô theo ước lượng. Mô hình dùng tốc độ 2p và dự phòng 2 tick. Nếu không thấy đường hoặc M ≤ 0, xe có hàng quay về. Xe trống thử ngăn khác theo thứ tự Q, giữ đề xuất đầu khi mọi ngăn đều rủi ro. D* Lite dẫn đường thực tế. Lửa và người vẫn có thể cắt lối về.

Chọn **Xem đổi đích** ở [kho lớn, seed 46](https://kieuducthien-art.github.io/COSH/simulation.html?study=return&width=120&seed=46) để thấy xe quay về tại tick 46. Ở [kho nhỏ, seed 12](https://kieuducthien-art.github.io/COSH/simulation.html?study=return&seed=12), xe bật kiểm tra đổi ngăn và bị cháy. Có thể đổi seed trong bảng màu để xem những trường hợp còn lại.

## Tầng 5 · Chạy cùng tình huống cho bảy cấu hình

Phần đầu của tầng 5 điều phối mô phỏng kho cháy một chuyến. Lệnh sau chạy riêng một tình huống, không ghi đè dữ liệu.

```shell
python -m experiments.run_p5_suite --width 120 --seed 46
```

Để huấn luyện lại 4C, tạo bảng đầy đủ, xuất dữ liệu cho web và kiểm thử, chạy từ thư mục gốc. Có thể bỏ lệnh đầu khi dùng checkpoint có sẵn.

```shell
python -m experiments.train_p4c
python -m experiments.run_p5_suite
python -m experiments.export_replays
python -m pytest -q
```

## Tầng 4B · Giữ mạng chọn hàng, đổi bộ dẫn đường

Chọn **Tầng 4 · Double-DQN + D* Lite** trong trình phát. Bảng đặt hai cách chọn hàng (ưu tiên kệ gần và mạng Q) cạnh hai cách dẫn đường (A* và D* Lite). Chọn ô seed rồi nhấn **Tới điểm rẽ**. Vệt tím đứt nét cho biết đường đã đi của xe đối chiếu. Khi hai xe chọn khác ngăn ở chặng sau, hãy đối chiếu vị trí và thời điểm kết thúc chặng trước.

| Dẫn đường cho cùng Double-DQN | Điểm TB | Giao có hàng | Cháy xe | Kẹt | Đỉnh mở TB |
| --- | ---: | ---: | ---: | ---: | ---: |
| A* | 26,871 | 66/100 | 14/100 | 20/100 | 1.702,53 |
| D* Lite | 22,268 | 64/100 | 18/100 | 18/100 | 171,35 |

Mạng đã học với A*. Dùng D* Lite khi đánh giá giúp giảm 89,94% tổng số đỉnh mở. Thời gian trung vị đo trên máy lại tăng ở cả hai kho. Có 7 cặp tăng điểm, 87 cặp bằng điểm và 6 cặp giảm. Bốn lần cháy tăng thêm làm mất trung bình 4 điểm mỗi chuyến trong mức giảm 4,603 điểm. [Kho nhỏ, seed 15](https://kieuducthien-art.github.io/COSH/simulation.html?study=hybrid&seed=15) cho thấy một lần cháy làm mất lợi thế. [Kho lớn, seed 47](https://kieuducthien-art.github.io/COSH/simulation.html?study=hybrid&width=120&seed=47) cho thấy xe D* Lite giao được hàng khi xe A* kẹt.

## [Hiệu quả tổng thể](https://kieuducthien-art.github.io/COSH/simulation.html#overall)

Mỗi thuật toán chạy cùng 50 seed trên mỗi kho. Bảng dưới lấy trung bình trên 100 lượt mỗi thuật toán từ [CSV gốc](results/p4_3d.csv). Điểm ròng bằng giá trị đã giao trừ 0,1 điểm mỗi tick và trừ thêm 100 điểm nếu cháy xe.

| Thuật toán | Điểm TB | Giao có hàng | Cháy | Kẹt | Hết giờ | Đỉnh mở TB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A* | 23,52 | 56% | 20% | 24% | 0% | 1.944,58 |
| D* Lite | 20,18 | 54% | 22% | 24% | 0% | 214,85 |
| Utility | 43,30 | 48% | 2% | 49% | 1% | 3.581,57 |
| Double-DQN | 26,87 | 66% | 14% | 20% | 0% | 1.702,53 |

**Đọc một lượt cụ thể.** Trên kho 60 × 30 × 3 ở seed 7, A* và D* Lite cùng giao 99 điểm hàng trong 47 tick, đạt 94,3 điểm. D* Lite sửa đường trong từng chặng nên chỉ mở 121 đỉnh ở lượt này, so với 320 của A*. Double-DQN về sau 27 tick với 85 điểm hàng, đạt 82,3. Utility cháy ở tick 45, mất hàng trong giỏ và nhận −104,5 điểm. Điểm của một lượt có thể khác xa xu thế chung.

**Chọn tiêu chí.** Utility đạt điểm trung bình cao nhất và chỉ cháy 2 lần, nhưng bị kẹt 49 lần. Double-DQN giao hàng thường xuyên nhất, đạt trung bình 68,32 điểm hàng mỗi lần giao thành công so với 106,77 của Utility. D* Lite mở ít đỉnh nhất. Số đỉnh mở chỉ đo công tìm đường, chưa tính chi phí cập nhật hàng đợi hay suy luận mạng. Từng cặp được đối chiếu trên cùng kho và seed trong bảng tổng thể. Kết quả phụ thuộc chi phí thời gian, mức phạt cháy và hai bản đồ đã thử.

### Chín bẫy trên kho 60 × 30 × 3

Mở từng liên kết để thử lại tình huống. Chuyển sang kho lớn bằng bộ chọn kích thước để kiểm tra ảnh hưởng của quãng đường về cửa.

| Thực nghiệm | Điều cần quan sát |
| --- | --- |
| [1 · Tham kệ gần](https://kieuducthien-art.github.io/COSH/simulation.html?trap=1) | A* lấy món 8 điểm trước và hết chỗ cho món 49 điểm. Utility lấy ba món cùng cột, đạt 110,5 thay vì 69,5 điểm trong cùng 65 tick. |
| [2 · Tồn kho lỗi thời](https://kieuducthien-art.github.io/COSH/simulation.html?trap=2) | Ngăn A hết ngay tick 0. A* và Utility đảo thứ tự hai ngăn còn lại nhưng cùng về ở tick 33 với 72,7 điểm. |
| [3 · Đường thoát bị cắt](https://kieuducthien-art.github.io/COSH/simulation.html?trap=3&policy=D%2A%20Lite) | D* Lite kẹt ở tick 5, ba xe khác cháy ở tick 4. Điểm −0,5 tốt hơn −100,4 dù cả bốn đều không giao được hàng. |
| [4 · Nhường người](https://kieuducthien-art.github.io/COSH/simulation.html?trap=4) | Xe vào hốc nhường người trước khi chọn ngăn ở tick 6. Đây là bước xử lý chung. Cả bốn cùng đạt 65 điểm. |
| [5 · Cháy lối xuyên](https://kieuducthien-art.github.io/COSH/simulation.html?trap=5) | Sau khi lối xuyên cháy ở tick 1, A* mở 1.711 đỉnh, D* Lite mở 355. Cả hai giao hai món và đạt 64,5 điểm. |
| [6 · Hết hàng giữa đường](https://kieuducthien-art.github.io/COSH/simulation.html?trap=6) | Tick 3, A* hủy ngăn 48 điểm để tới ngăn 26 điểm. Giao ở tick 20 còn 24 điểm ròng. |
| [7 · Nguy hiểm khi nâng](https://kieuducthien-art.github.io/COSH/simulation.html?trap=7) | A* hủy nâng ở tick 7, lấy được món B ở tick 20 rồi kẹt. Hàng trong giỏ chưa tới cửa nên điểm cuối là −2. |
| [8 · Ghi tồn kho](https://kieuducthien-art.github.io/COSH/simulation.html?trap=8&policy=Utility) | A* nâng từ tầng 1 lên 3, Utility lấy theo thứ tự ngược lại. Cả hai lấy đủ ba món riêng biệt, cùng đạt 88,4 điểm. |
| [9 · Lấy thêm hay về](https://kieuducthien-art.github.io/COSH/simulation.html?trap=9) | A* lấy ba món, Utility lấy hai món. Cả hai kẹt nên chênh lệch 0,1 điểm chỉ do số tick. |

## Một chuyến xe nâng

[![Mô hình thu nhỏ với xe nâng, hai nhân viên và hai băng chuyền](docs/warehouse.png)](https://kieuducthien-art.github.io/COSH/)

Mở [mô hình tương tác](https://kieuducthien-art.github.io/COSH/) trên GitHub Pages. Nhấn **Phát** để theo kiện A từ cửa nhập tới trạm xuất, **Dừng** để trở về đầu, cuộn hoặc chọn một trong năm chặng. Trình duyệt có thể chạy tệp ngoại tuyến. Mô hình dùng phép chiếu isometric của [Anatomy](https://github.com/wheresryan22/anatomy/tree/1482e8469b0a9e0d8cc18ea2740a01423d29ae80) theo [giấy phép MIT](docs/LICENSE-anatomy.txt).

Mô hình minh họa một chuyến nhập xuất với một xe. Các thí nghiệm kho cháy dùng hai bản đồ đầy đủ và được trình bày trong notebook 04.

## Notebook thực hành

| Notebook | Câu hỏi thực hành | Kết quả có sẵn trong tệp |
| --- | --- | --- |
| [01 · Đồ thị và khoảng cách](notebooks/01_core.ipynb) | Kệ chắn đường thẳng buộc robot đi vòng bao nhiêu bước? | Bản đồ hai cỡ kho, đường đi và bảng so sánh Manhattan, BFS, APSP cùng chi phí quay. |
| [02 · Trạng thái kho](notebooks/02_warehouse_state.ipynb) | Đơn A×2, B×1 được xử lý thế nào khi kệ chính báo hết? | Nhật ký Pick/Fill, mặt nạ SKU, phụ phí quanh người và diễn biến từng đợt cháy. |
| [03 · Kho ba tầng và chín bẫy](notebooks/03_kho_3d_va_9_bay.ipynb) | Xe nâng xử lý thế nào khi kệ cao, lối đi và tình trạng hàng thay đổi trong chuyến? | Bản đồ 3D, lượt Pick/Fill tại mỗi độ cao và chín thí nghiệm trước, trong, sau di chuyển trên cả hai kho. |
| [04 · So sánh bốn thuật toán](notebooks/04_so_sanh_3d.ipynb) | Xe nên lấy thêm hàng hay về Exit khi lửa đang lan? | 400 lượt thử, biểu đồ điểm và kết cục, 21 đầu vào Double-DQN cùng ví dụ phát lại seed 7. |
| [04B · Double-DQN và D* Lite](notebooks/04b_dqn_dstar_lite.ipynb) | Khi giữ nguyên trọng số, đổi bộ dẫn đường ảnh hưởng thế nào? | 100 cặp thử, biểu đồ, phân rã điểm và ba tình huống chạy trực tiếp. |
| [04C · Đường về](notebooks/04c_duong_ve.ipynb) | Học lại và kiểm tra khứ hồi đóng góp bao nhiêu điểm? | Lịch huấn luyện, bảng theo kho, chênh lệch từng seed và hai trường hợp trái ngược. |
| [05 · Điều phối](notebooks/05_dieu_phoi.ipynb) | Làm sao chạy lại cùng tình huống cho bảy cấu hình? | Chạy theo seed, kiểm tra dữ liệu và đọc quyết định đổi đích. |
| [05B · Đội xe](notebooks/05b_doi_xe.ipynb) | Thêm hai xe có giúp giao hàng hiệu quả hơn? | 560 ca, biểu đồ so sánh theo vùng cháy, giao dịch và Gantt ba xe. |
| [05C · Học phối hợp](notebooks/05c_doi_xe_hoc_phoi_hop.ipynb) | Khi nào nên giảm số xe đi lấy hàng? | Huấn luyện, hiệu chỉnh, đối chứng 10 cấu hình và chạy lại hai ca có kết quả trái ngược. |
| [05D · Mana và thu xe](notebooks/05d_nang_luong_va_thu_xe.ipynb) | Mạng học có chọn thời điểm gọi về tốt hơn quy tắc cố định? | Điểm Q, biểu đồ mana, ghép cặp 80 ca ba xe và phân tích biến động theo seed. |
| [05E · Trạm sạc](notebooks/05e_tram_sac.ipynb) | Xe nên quay về sạc khi nào? | So sánh 480 lượt, điểm theo vùng cháy, đồ thị mana và hai ca chạy lại từ mạng. |
| [05F · Điều phối liên hợp](notebooks/05f_dieu_phoi_lien_hop.ipynb) | Làm sao vừa lấy vừa fill mà vẫn giữ pin? | Ba mạng, 960 lượt đối chiếu và 80 ca bổ sung. |
| [05G · Tối ưu điều phối](notebooks/05g_toi_uu_dieu_phoi.ipynb) | 5G có vượt 5E ở cả hai loại việc mà vẫn giữ pin? | Chênh lệch từng cặp, rủi ro đường về, 1.920 lượt đối chiếu. |
| [05H · Giao hàng và an toàn](notebooks/05h_giao_hang_va_an_toan.ipynb) | Làm thế nào tăng hàng giao và tránh mất xe? | 960 cặp 5G/5H, giá trị giao, mức pin và số xe cháy. |
| [05I · Ghép chuyến lấy và fill](notebooks/05i_gom_hang_va_fill.ipynb) | Một xe có thể tăng cả fill lẫn giá trị giao? | 1.120 cặp 5H/5I, chi phí đi vòng và các nhóm đánh đổi. |
| [05J · Cân bằng giao và fill](notebooks/05j_can_bang_giao_va_fill.ipynb) | Mỗi đội tăng cả hai chỉ số đến mức nào? | 1.600 cặp 5I/5J và độ biến động theo seed. |
| [05K · Hai lối về](notebooks/05k_hai_loi_ve.ipynb) | Chọn lối về và huấn luyện tiếp giúp gì cho từng đội? | 2.080 cặp 5J/5K và 480 ca đổi trọng số. |
| [05L · Dự phòng năng lượng](notebooks/05l_du_phong_nang_luong.ipynb) | Tăng fill và giao mà vẫn còn bao nhiêu pin? | 2.560 cặp 5K/5L và 480 ca đổi trọng số. |
| [05M · Ba xe giao và fill](notebooks/05m_ba_xe_giao_va_fill.ipynb) | Tăng giá trị giao khi gần chạm trần fill bằng cách nào? | 1.760 cặp 5L/5M và 80 ca kiểm tra an toàn. |
| [05AA · Chuyển giao](notebooks/05aa_chuyen_giao.ipynb) | Xe nhận có giao đúng kiện đã chuyển? | Kiểm tra chuyển việc, phần chuỗi hoàn tất và tác động khi tắt bảng chung. |
| [05AB · Lợi ích ròng](notebooks/05ab_loi_ich_rong.ipynb) | Khi nào đội nên chuyển việc? | Đối chiếu chi phí, giao thực tế, kiểm tra lối hẹp và kết quả độc lập. |
| [05Z · Chuỗi đơn](notebooks/05z_chuoi_don.ipynb) | Xe hoàn thành chuỗi hai và ba việc ra sao? | Đo sai số chuỗi và đối chiếu số việc, giá trị giao, fill, mana và an toàn. |
| [05Y · Xác suất hoàn thành](notebooks/05y_xac_suat.ipynb) | Xe có thực sự làm xong đơn đã nhận? | Phân nhóm xác suất, kiểm tra sai số và đối chiếu bốn chính sách. |
| [05X · Nhận đơn](notebooks/05x_nhan_don.ipynb) | Khi nào nên nhận và ghép đơn? | Đối chiếu dự báo ở cửa với việc hoàn tất trong chuyến, xem chênh lệch trên cùng seed. |
| [05W · Thu xe](notebooks/05w_thu_xe.ipynb) | Có nên làm nốt việc ở kệ? | Theo dõi lệnh thu, đơn được giữ lại và hàng về cửa. |
| [05V · Dự báo lửa](notebooks/05v_du_bao_lua.ipynb) | Lửa có chặn lối về? | So các dự báo với lửa thực tế và đo hiệu quả ghép đơn. |
| [05U · Phí xoay](notebooks/05u_phi_xoay.ipynb) | Khi nào t(n) đổi đường đi? | Tách kiểm tra bật/tắt và đối chiếu bốn tầng khi có cháy. |
| [05T · Lối về](notebooks/05t_loi_ve.ipynb) | Lối về nào còn đủ thời gian sau khi ghép đơn? | So sánh giao, fill, năng lượng, số chuyến và các sự cố theo từng cặp ca. |
| [05S · Ghép đơn](notebooks/05s_ghep_don.ipynb) | Ghép đơn giúp giảm bao nhiêu chuyến về tay không? | So sánh bốn tầng trên cùng ca và kiểm tra ảnh hưởng của trọng số. |
| [05R · Đổi mặt kệ](notebooks/05r_doi_mat_ke.ipynb) | Khi nào xe có thể giữ đơn nếu lửa lan? | So sánh bốn tầng, hiệu quả từng mục tiêu và thử đổi trọng số. |
| [05Q · Giao và fill](notebooks/05q_giao_va_fill.ipynb) | Khi nào lấy thêm hàng trên đường về? | Đối chiếu ba thuật toán, chi phí năng lượng và ảnh hưởng của trọng số. |
| [05P · Né người](notebooks/05p_ne_nguoi.ipynb) | Khi gặp người trong 3 ô, xe đổi bước thế nào? | Chênh lệch theo cặp, khoảng tin cậy và bản đồ lúc né |
| [05O · Lửa gần cửa](notebooks/05o_lua_gan_cua.ipynb) | Khi nào cần dừng lấy hàng để về cửa? | 500 cặp chính, kiểm tra độc lập và thử đổi trọng số. |
| [05N · Chi phí xoay](notebooks/05n_chi_phi_xoay.ipynb) | Đội ba xe tiết kiệm bao nhiêu khi tính cả phí xoay? | 1.000 cặp 5M/5N và 120 cặp độc lập. |

Hai bản đồ có kích thước **rộng × cao** là **60 × 30** và **120 × 60**. Tọa độ ô trong mã là **(hàng, cột)**, bắt đầu từ 0. Trong mô hình phẳng, mỗi kệ chứa tối đa một nhãn. Ở mô hình 3D, mỗi ngăn có một nhãn và địa chỉ riêng theo z. Sức chứa của kệ được đặt trong cấu hình P3. Robot tiếp cận kệ từ lối đi liền kề. 26 notebook thực hành lần lượt triển khai Core, Warehouse State, bộ xử lý bẫy và các thuật toán lập kế hoạch trong [sơ đồ phụ thuộc và cây thư mục](ARCHITECTURE.md).

### Chạy lại

Mở terminal tại thư mục chứa README này, dùng Python 3.10 trở lên và chạy:

```shell
python -m pip install -r requirements.txt
python -m pytest -q
python -m jupyter notebook notebooks
```

Mở từng notebook và chọn **Restart Kernel and Run All Cells**. Có thể đọc các kết quả đã lưu trực tiếp trong tệp. Ma trận khoảng cách trên kho lớn dùng khoảng 73 MiB, ngoài bộ nhớ của Python và các phép tính tạm.

### Dùng các mô-đun hiện tại

Các chương trình từng nhập từ `src.algorithms.classical` cần chuyển sang `src.planners.uninformed` hoặc `src.planners.informed`. Lưới tĩnh dùng `src.core.graph`. Trạng thái kệ dùng `src.warehouse.memory_map`. Ví dụ sau cho hai cách tìm đường trên cùng một lưới.

```python
from src.core.graph import GridMap
from src.core.apsp_lookup import DistanceLookup
from src.planners.uninformed import bfs
from src.planners.informed import astar_lookup

grid = GridMap(5, 5, {(1, 1), (1, 2), (3, 2)})
lookup = DistanceLookup(grid)
start, goal = (0, 0), (4, 4)
path, _ = bfs(grid, start, goal)
route, _ = astar_lookup(grid, start, goal, lookup=lookup)
assert len(path) - 1 == len(route) - 1 == lookup.distance(start, goal) == 8
```

Chạy đối chiếu bốn biến thể A* trên ba bản đồ bằng lệnh sau. Kết quả được ghi vào [báo cáo P2](results/stage2_benchmark.csv).

```shell
python -m experiments.run_p2_traps_opt
```

Để chạy chín bẫy trên cả hai kích thước kho, dùng lệnh sau.

```shell
python -m experiments.run_p3_dynamic_kho
```

### So sánh trên kho 3D

Mỗi thuật toán chạy 50 seed trên từng kho. Mỗi ô ghi **điểm ròng trung bình** và số lượt giao được hàng. Điểm trừ 0,1 cho mỗi tick và 100 nếu xe cháy. Các lượt kẹt hoặc hết giờ chỉ chịu chi phí thời gian và mất hàng chưa giao.

| Thuật toán | 60 × 30 × 3 | 120 × 60 × 3 |
| --- | ---: | ---: |
| A* | 42,78 · 36/50 | 4,25 · 20/50 |
| D* Lite | 39,50 · 34/50 | 0,87 · 20/50 |
| Fire-aware Utility | 63,45 · 33/50 | 23,16 · 15/50 |
| Double-DQN | 54,49 · 43/50 | −0,75 · 23/50 |

Ở kho lớn, Utility gặp lửa một lần và kẹt 34 lần. Double-DQN giao được hàng nhiều lần hơn nhưng bị cháy 11 lần. Có thể xem từng chuyến trong [CSV](results/p4_3d.csv) và phát lại bằng [trọng số đã lưu](data/checkpoints/trip_dqn.npz). Chạy lệnh dưới đây để huấn luyện lại và ghi mới cả hai tệp.

```shell
python -m experiments.run_p4_fire_benchmark
```

Để chạy lại tầng 4B với trọng số hiện có và đồng bộ dashboard sau khi thay đổi bản gốc, dùng các lệnh sau. Lệnh đầu kiểm tra 100 lượt đối chứng với CSV gốc ngoài cột thời gian.

```shell
python -m experiments.run_p4_fire_benchmark --hybrid
python -m experiments.run_p5_suite
python -m experiments.export_replays
```

Xem [nhật ký dự án](NHAT_KY.md) để đối chiếu từng phần với kết quả kiểm tra.

### Dữ liệu và tham số

- [Hai bản đồ](data/maps/) lưu chiều rộng, chiều cao, tường, hai cửa kho và các đoạn kệ dọc. Mỗi đoạn gồm cột, hàng đầu và hàng cuối, tính cả hai đầu.
- Hai tệp bản đồ có hậu tố `x3.json` bổ sung các lối xuyên, hốc tránh và tường vào mặt bằng gốc. [Cấu hình xe nâng](configs/p3_forklift.yaml) đặt tick cơ sở riêng cho Pick và Fill, sức chứa giỏ và sức chứa mỗi ngăn.
- [Lô nhập và đơn xuất mẫu](data/orders/example.json) ghi số lượng theo nhãn. Hai giỏ độc lập giúp theo dõi hàng đến từ đâu và đi về đâu.
- [Cấu hình](configs/) dùng cú pháp JSON hợp lệ trong YAML. P1 điều khiển hình học và chi phí quay. P3 điều khiển sức chứa, tác nhân người và thời điểm stockout. P4 đặt xác suất cháy theo mỗi cạnh mỗi tick. P4 còn đặt số seed, tốc độ học và kích thước mẫu cho Double-DQN.
- [Core](src/core/graph.py) và [Warehouse State](src/warehouse/) là các điểm vào cho phần mới. Hai notebook gốc [Static_graph](notebooks/archive/Static_graph.ipynb) và [Optimized_graph](notebooks/archive/Optimized_graph.ipynb) lưu các thí nghiệm ban đầu.

---

## Thuyết minh và kết quả từ bản COSH gốc

Các mục dưới đây trình bày lộ trình dài hạn và số liệu có sẵn trong README gốc. Phần kiểm chứng đến tầng 5O nằm trong các notebook phía trên.

Hệ thống Tìm đường & Lập kế hoạch cho Robot trong Kho hàng Hiện đại (Từ Tìm kiếm Cổ điển đến Học tăng cường)

Dự án nghiên cứu, mô hình hóa và triển khai hệ thống điều hướng tự động cho robot (AMR/AGV) trong môi trường kho hàng thông minh. Bài toán được phát triển tiến hóa qua 4 giai đoạn từ đồ thị tĩnh cơ bản đến môi trường kho hàng động phức tạp có đa nhãn hàng hóa, biến động tồn kho, con người di chuyển và rủi ro hỏa hoạn.

1. Tổng quan & Đặc tả bài toán

Hệ thống giải quyết bài toán lập kế hoạch đường đi và tối ưu hóa tác vụ lấy/nhập hàng dựa trên các ràng buộc thực tế của kho hàng hiện đại:

Không gian lưới biết trước & Chi phí đồng nhất (Known Grid & Unit-Cost): Bản đồ cấu trúc tĩnh (tường, kệ hàng, lối đi, cửa xuất/nhập) được biết trước dưới dạng lưới 2D $G = (V, E)$ với khoảng cách giữa các node kề nhau bằng nhau ($c(u, v) = 1$). Cho phép tính trước ma trận khoảng cách tĩnh $D[u, v]$ và dùng khoảng cách Manhattan làm heuristic nhất quán.

Bản đồ có trí nhớ (Stateful Memory Map): Mỗi vị trí kệ $M[x, y]$ lưu giữ trạng thái động theo thời gian thực:


$$M[x, y] = \{\text{Status} \in \{\text{EMPTY}, \text{OCCUPIED}, \text{BLOCKED}, \text{BURNING}\},\ \text{SKU\_Label},\ \text{Qty},\ \text{Timestamp}\}$$

Tách bạch luồng Lấy hàng (Pick) và Nhập hàng (Replenish/Fill):

Luồng Lấy (Pick): Chỉ truy vấn các node OCCUPIED khớp nhãn SKU yêu cầu. Ngay khi hoàn tất lấy hàng, hệ thống thực hiện cập nhật nguyên tử (commit_pick), trừ tồn kho và đánh dấu EMPTY nếu hết hàng.

Luồng Fill (Replenish): Chỉ truy vấn các node EMPTY (hoặc đúng phân khu nhãn). Khi hoàn tất fill hàng, hệ thống thực hiện commit_fill, gán nhãn SKU và chuyển trạng thái sang OCCUPIED để mở khóa nguồn hàng cho các robot lấy hàng.

Hàng hóa dán đa nhãn (Multi-label SKUs): Đơn hàng yêu cầu thu gom tổ hợp nhiều loại nhãn SKU khác nhau trong giới hạn tải trọng (capacity) của robot.

Biến cố động thời gian thực:

Hết hàng bất ngờ (Stockout): Vị trí mục tiêu hết hàng trước khi robot tới nơi, buộc phải cập nhật map trí nhớ và chuyển mục tiêu tức thời.

Con người di chuyển (Dynamic Human Obstacles): Nhân viên kho di chuyển ngẫu nhiên tạo vùng đệm an toàn tạm thời và nguy cơ khóa chết (deadlock) trong lối đi hẹp.

Hỏa hoạn (Warehouse Fire): Đám cháy lan ngẫu nhiên theo bước thời gian (tick), thiêu rụi hàng hóa (gây hết hàng vĩnh viễn), cắt đứt lối đi và phá hủy robot nếu va chạm.

2. Lộ trình 4 Giai đoạn Phát triển

Giai đoạn
Môi trường
Thuật toán trọng tâm
Mục tiêu kỹ thuật


GĐ 1: Nền tảng Cổ điển
Đồ thị tĩnh đơn giản, chi phí đồng nhất
DFS, BFS, UCS, GBFS, A*
Xây dựng kiến trúc dữ liệu lõi (GridMap, Node, PriorityQueue), kiểm chứng tính chấp nhận được của heuristic Manhattan.

GĐ 2: Đồ thị Bẫy & Tối ưu
Bản đồ có ngõ cụt chữ U, hành lang dài, vùng đồng bằng
A* tối ưu (Pruning, Tie-breaking, Precomputed Lookup)
Khắc phục điểm mù của tìm kiếm cổ điển, giảm số node mở rộng và thời gian truy vấn khoảng cách xuống $O(1)$.

GĐ 3: Kho hàng Động
Map có trí nhớ, đa nhãn SKU, tách bạch Pick/Fill, hết hàng, có người di chuyển
D* Lite (so sánh với A* tái lập kế hoạch từ đầu)
Tái sử dụng cây tìm kiếm khi bản đồ biến đổi cục bộ; xử lý triệt để các bẫy trước, đang và sau khi di chuyển.

GĐ 4: Kho hàng Hỏa hoạn & ML
Kho hàng động kèm lửa lan ngẫu nhiên theo xác suất $p$
Fire-aware Utility Search & Double-DQN (Trip Planner)
Cân bằng giữa lợi nhuận thu gom hàng hóa và xác suất sống sót khi rút lui về cửa thoát hiểm (Exit).

3. Phân tích Bẫy 3 Giai đoạn cho Tác vụ Lấy hàng (Pick)

Hệ thống được thiết kế để nhận diện và phòng tránh 9 bẫy vận hành điển hình trong suốt vòng đời một lượt lấy hàng:


Trước di chuyển (Pre-movement):
Bẫy mù nhãn tham lam: Chọn kệ gần nhất nhưng sai nhãn SKU hoặc không tối ưu tổ hợp đa nhãn.
Bẫy dữ liệu map lỗi thời: Lập kế hoạch tới kệ đang ở trạng thái EMPTY do chưa đồng bộ giao dịch commit_pick từ robot khác.
Bẫy khóa cửa thoát hiểm (Exit Cut-off): Chỉ tính đường đi tới món hàng mà bỏ qua thời gian quay về Exit, dẫn đến bị lửa vây kín.

Đang di chuyển (In-transit):
Bẫy khóa chết (Deadlock) trong hẻm 1 làn: Đối đầu trực diện với người đang đi tới mà không lùi về hốc tránh (Passing Bay).
Bẫy sập nút cổ chai: Vùng đệm an toàn quanh người hoặc lửa bất ngờ bịt kín lối đi chính, đòi hỏi tái lập kế hoạch cục bộ bằng D* Lite.
Bẫy hết hàng giữa đường (Stockout): Nhận tín hiệu hết hàng tại đích khi đang di chuyển $\rightarrow$ kích hoạt Dynamic Goal Switching ngay lập tức.

Sau di chuyển (Post-movement):
Bẫy chết đứng khi thao tác (STAY vulnerability): Robot phải đứng yên nhiều ticks tại kệ để nhặt hàng nhưng không giám sát lửa/người áp sát, dẫn đến va chạm.
Bẫy quên cập nhật map: Lấy hàng xong nhưng không khóa giao dịch commit_pick, làm sai lệch trạng thái map trí nhớ.
Bẫy tham lam quá tải: Đã đủ hàng hoặc cận kề nguy hiểm nhưng vẫn cố nhặt thêm món mới thay vì rút về trạm xuất.

4. Kiến trúc Đề xuất (Hybrid Two-Tier Architecture)

Để đạt hiệu quả cao nhất trong kho hàng hiện đại có yếu tố rủi ro, hệ thống kết hợp sức mạnh của Học tăng cường và Tìm kiếm gia tăng:

Tầng 1 — Lập kế hoạch Chiến lược (Double-DQN Trip Planner):

Hoạt động ở cấp độ chuyến đi (Trip-level): đánh giá chuỗi $1 \rightarrow k$ món hàng hợp lệ (đủ nhãn, đúng sức chứa) dựa trên 21 đặc trưng không gian – thời gian (tổng giá trị, chiều dài lộ trình, độ dư thời gian trước khi lửa chạm đích slack time, mức độ bao phủ của lửa).

Quyết định thứ tự gom hàng và thời điểm tối ưu để rút lui an toàn về Exit.

Tầng 2 — Điều hướng Thực thi & Phản xạ Cục bộ (D* Lite + Safety Guard):

Nhận chuỗi tọa độ mục tiêu từ Tầng 1 để dẫn đường từng bước.

Tự động sửa chữa lộ trình cục bộ khi gặp người di chuyển hoặc xử lý chuyển mục tiêu tức thời khi xảy ra hết hàng (Stockout).

6. Kết quả Thực nghiệm Tiêu biểu (Môi trường Kho Hỏa hoạn)

Đánh giá trung bình trên 50 kịch bản ngẫu nhiên độc lập (unseen test seeds, lưới $30 \times 60$, 20 vật phẩm đa giá trị, sức chứa robot = 3):

Thuật toán
Điểm ròng trung bình (Net Score)
Tỷ lệ robot bị cháy (Death Rate)
Đặc điểm vận hành

Baseline (BFS / A* ngây thơ)
11.30
58%
Chỉ tránh ô đang cháy trước mắt, dễ bị lửa bao vây khi đang đứng nhặt hàng.

Fire-aware Utility Search
33.18
38%
Biết chiết khấu rủi ro theo khoảng cách lửa và hủy nhặt hàng khi nguy hiểm.

ML Agent (Double-DQN)
60.62
16%
Cân bằng xuất sắc giữa lòng tham gom hàng và thời điểm rút lui an toàn về Exit.
