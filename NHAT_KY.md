# Nhật ký dự án COSH

## 12-12-2026 · Nền tảng đồ thị và trạng thái kho

| Hoạt động | Phần đã làm và cách kiểm tra |
| --- | --- |
| Nhận mã và đối chiếu đặc tả | Tải bản COSH gốc ở commit `9a8c925`. Đọc workbook *Giải phẫu bài toán tìm đường Robot trong kho hàng hiện đại* để đối chiếu quy tắc bản đồ, tồn kho, tác nhân và bẫy. |
| Tổ chức repo | Lập [cây thư mục và sơ đồ phụ thuộc](ARCHITECTURE.md), bổ sung cấu hình, dữ liệu đơn mẫu, hướng dẫn chạy và các vị trí dành cho phần phát triển tiếp. |
| Tầng 1 · Core | Triển khai lưới bốn hướng, hàng đợi ưu tiên, kiểm tra Manhattan và bảng khoảng cách mọi cặp ô. Chi phí đi một bước bằng 1. Ví dụ tách riêng chi phí xoay. [Notebook đồ thị](notebooks/01_core.ipynb) đối chiếu BFS với bảng tra, cho 62 và 122 bước ở hai tuyến minh họa. |
| Tầng 2 · Warehouse State | Triển khai trạng thái kệ theo tick, SKU, giỏ giới hạn sức chứa, giao dịch Pick/Fill, stockout, vùng đệm người, cháy lan và cửa xuất. [Notebook trạng thái kho](notebooks/02_warehouse_state.ipynb) theo dõi đơn A×2, B×1 tới lúc bàn giao. |
| Kiểm tra đợt đầu | Chạy và lưu kết quả hai notebook trên kho phẳng 60 × 30 và 120 × 60. Bộ kiểm thử khi đó đạt 13 ca, bao gồm tranh đơn vị cuối và giao đơn qua nhiều chuyến. |

## 12-12-2026 · Kho ba tầng và bộ xử lý chín bẫy

1. Đọc lại mã hiện tại và đối chiếu trực tiếp từng dòng 3–11 của tab `3_Phan_Tich_Bay_3_Giai_Doan`. Giữ thứ tự của bảng tính khi viết thí nghiệm.
2. Bổ sung [kho 60 × 30 × 3](data/maps/60x30x3.json) và [kho 120 × 60 × 3](data/maps/120x60x3.json). Hai tệp tham chiếu mặt bằng gốc. Các phần bổ sung gồm vị trí mở tầng 1, vách tạo hốc cụt, hành lang có hốc nhường và một ô tiếp cận cửa xuất.
3. Triển khai [địa chỉ kệ ba chiều](src/warehouse/racks_3d.py). Mỗi ngăn có trạng thái, nhãn, lượng và tick riêng. Kho nhỏ có 238 cột kệ, 21 lối xuyên và 693 ngăn. Kho lớn có 1.015 cột kệ, 98 lối xuyên và 2.947 ngăn. Đếm trực tiếp từ hai tệp map sau khi dựng mô hình.
4. Đặt chi phí cơ sở có thể chỉnh riêng cho Pick và Fill. Trong ví dụ, mỗi đơn vị ở tầng 1, 2, 3 lần lượt dùng 1, 2, 3 tick. Kiểm thử còn chạy với Pick cơ sở 2 và Fill cơ sở 3 để phân biệt hai tham số. Tồn kho chỉ đổi sau khi hoàn tất thời lượng nâng.
5. Kết nối [đồng hồ mô phỏng](src/simulation/env_warehouse.py) với di chuyển, sự kiện bất chợt, cháy theo footprint và giao dịch kệ–giỏ. Thêm [D* Lite](src/planners/incremental.py) để dùng lại kết quả tìm đường khi ô trên mặt sàn bị chặn hoặc mở lại.
6. Triển khai và chạy từng bẫy trong [chương trình thực nghiệm](experiments/run_p3_dynamic_kho.py). Mỗi dòng bên dưới đã được chạy trên cả hai kích thước.

| Dòng tab 3 | Bẫy | Hành động và kết quả quan sát |
| --- | --- | --- |
| 3 | Chọn nhãn theo khoảng cách | So sánh lấy A gần với lấy đủ A, B, C trong cùng cụm. Xét cả chuyến giảm từ 67 xuống 65 tick trên kho nhỏ và từ 127 xuống 125 trên kho lớn. Cả hai chuyến chọn cụm đều giao đủ ba món. |
| 4 | Trí nhớ lỗi thời | Xe khác lấy món cuối. Đọc lại Qty trước lúc đi phát hiện tồn đã giảm từ 1 xuống 0. Xe đổi sang ngăn dự phòng ở tầng 2. |
| 5 | Cắt đường thoát | Tính cả thời gian nâng tầng 3. Lửa đến ô tiếp cận cửa ở tick 6, còn xe lấy thêm chỉ có thể qua từ tick 9. Xe chọn thoát ngay và tới cửa ở tick 3. |
| 6 | Đối đầu với người | Xe rời hành lang vào hốc (1, 15), đợi người qua rồi đến (0, 21). Đối chiếu từng tick để phát hiện trùng ô hoặc đổi chỗ xuyên nhau. |
| 7 | Sập nút cổ chai | Lối xuyên (4, 7) cháy sau bước đi đầu tiên. D* Lite sửa đường từ ô xe đang đứng. Chế độ thận trọng tránh cả các ô kề lửa. |
| 8 | Hết hàng giữa đường | Xe nhận stockout tại (7, 2), đổi từ ngăn A cột 15 sang ngăn A cột 7 và lấy được hàng. Lượng B trong ngăn gần giữ nguyên. |
| 9 | Nguy hiểm lúc đứng nâng | Ở tick 2 của lượt Pick ba tick, xe hủy lượt, né sang ô an toàn. Kệ còn một món và giỏ rỗng. Kiểm thử dùng cả người và lửa. |
| 10 | Quên cập nhật tồn | Fill một món vào ngăn tầng 2, Pick thấy ngay rồi lấy món cuối. Kệ thành EMPTY, giỏ xuất có một món. Thử lấy lặp bị từ chối. |
| 11 | Tham lấy thêm sau Pick | So sánh giá trị giao ở cửa và thời gian còn đủ để về. Khi yên, xe chọn lấy B. Khi lửa tới, xe về giao A dù giỏ còn hai chỗ. |

### Xuất bản và kiểm chứng cục bộ

- Tạo [notebook 3D và chín bẫy](notebooks/03_kho_3d_va_9_bay.ipynb) với hai mặt bằng, phối cảnh kệ có lối xuyên, bảng thời gian nâng, hành trình nhường người và đường vòng sau khi cháy. Thêm liên kết vào [README](README.md) và cập nhật [kiến trúc](ARCHITECTURE.md).
- Chạy `python -m experiments.run_p3_dynamic_kho` để đối chiếu 18 lượt thí nghiệm. Chạy toàn bộ 13 ô mã của notebook bằng kernel mới và lưu bảng cùng hình vào tệp.
- Chạy `python -m pytest -q`. Tổng cộng **42 ca đạt**, gồm 13 ca nền tảng và 29 ca mới. [Kiểm thử tầng 3](tests/test_traps_3_phases.py) kiểm tra toàn bộ vị trí kệ trên hai bản đồ, sáu loại thao tác theo độ cao, từng bẫy, mất đồng thời các ngăn trong cột cháy, hai xe tranh món cuối và so sánh D* Lite với BFS khi đóng/mở đường.
- Kiểm tra lại tệp notebook đã lưu bằng nbformat. Cả chín mục có đầu ra cho hai kích thước và ba hình được nhúng trong tệp. Đã kiểm tra các liên kết trong notebook, README, sơ đồ kiến trúc và nhật ký.

## 13-12-2026 · Mô hình thu nhỏ và tầng 4

### Mô hình và nhánh GitHub

- Đối chiếu bản COSH trong máy với origin/main ở `9a8c925`, tạo nhánh `feature/tiny-warehouse-3d` để gom mã, dữ liệu và notebook từ các đợt làm việc.
- Clone [Anatomy](https://github.com/wheresryan22/anatomy/tree/1482e8469b0a9e0d8cc18ea2740a01423d29ae80), đọc ví dụ desk-computer và thích ứng hàm cameraOf, iso, fitProjection từ kit/iso-kit.mjs. Giữ thông tin bản quyền MIT trong HTML và [tệp giấy phép](docs/LICENSE-anatomy.txt).
- Dựng [kho thu nhỏ](docs/index.html) có kệ ba tầng, hai nhân viên, một xe nâng, băng nhận có thể thu vào và băng xuất. Kiện A chuyển từ băng qua càng nâng rồi tới cổng xuất. Camera phóng gần và trượt theo năm chặng. Các bộ đếm nhập, xuất dùng cùng tiến trình với kiện hàng.
- Kiểm tra năm chặng trên Chrome ở 1360 × 800 và 390 × 844. Thử cuộn thực ở 1440 × 860 và 390 × 844 tới khi nhập 1, xuất 1, sau đó quay về đầu. Lưu [ảnh tổng quan](docs/warehouse.png) cho README.

### Thuật toán và kết quả

1. Đọc lại tab 4 của workbook. Xây dựng môi trường một chuyến với 20 món, giỏ ba đơn vị, lửa lan với p = 0,06, một người tuần tra và sự kiện hết hàng. Giữ chi phí nâng theo z. Chọn thời hạn bằng chiều rộng cộng 35 tick và đặt chi phí 0,1 điểm mỗi tick.
2. Dùng A* ưu tiên g lớn khi bằng f và D* Lite sửa đường theo chặng. Thêm Utility xét giá trị, độ dư, khoảng cách lửa và đường về. Tạo mạng Double-DQN NumPy nhận 21 đặc trưng, chọn ngăn hàng hoặc Exit sau từng chặng.
3. Huấn luyện xen kẽ hai kho với 240 seed từ 10000 đến 10239, 2.262 lần cập nhật. Lưu [trọng số](data/checkpoints/trip_dqn.npz) rồi nạp lại để đánh giá với các seed 0–49 chưa dùng huấn luyện.
4. Ghi [400 lượt](results/p4_3d.csv). Điểm trung bình trên kho nhỏ và kho lớn lần lượt là 42,78 và 4,25 cho A*, 39,50 và 0,87 cho D* Lite, 63,45 và 23,16 cho Utility, 54,49 và −0,75 cho Double-DQN. Double-DQN có nhiều chuyến giao được hàng nhất ở hai kho, tương ứng 43 và 23. Utility dẫn đầu điểm trung bình song kẹt 34 lượt trên kho lớn.
5. Chạy sáu ô mã trong [notebook tầng 4](notebooks/04_so_sanh_3d.ipynb), kiểm tra trực quan hai biểu đồ, ví dụ xếp hạng Q, tám lượt phát lại seed 7 và đối chiếu điểm với CSV. Cập nhật README cùng sơ đồ mô-đun.
6. Chạy toàn bộ bộ kiểm thử với 46 ca đạt. Chạy lại riêng cả 400 lượt từ checkpoint và so sánh mọi cột trừ thời gian đo trên máy. Điểm, kết cục, tick, giá trị giao, số lần lập lại đường và số đỉnh mở trùng khớp từng dòng.

### 13-12-2026 · Phát lại từng thuật toán trên mặt sàn

- Đã đẩy bản đầu của nhánh `feature/tiny-warehouse-3d` lên GitHub COSH tại commit `314bb19`. Bổ sung [trình phát](docs/simulation.html) và liên kết qua lại với mô hình thu nhỏ.
- Gắn bộ ghi các đỉnh mở vào A* và D* Lite. [Chương trình xuất](experiments/export_replays.py) ghi vị trí xe và người, các ô vừa cháy, mục tiêu, sự kiện mất hàng, lượt nâng, thay đổi giỏ, đường dự kiến và số đỉnh mở của từng lần lập đường. Tổng cộng ghi được 20.091 lần lập đường trong 472 hành trình.
- Tạo 72 lượt minh họa theo chín bẫy, hai kho, bốn chính sách. Các tình huống này có sự kiện định trước. Chẳng hạn, bẫy 7 cho lửa xuất hiện ở tick 7 khi đang lấy món trên tầng 3. Bẫy 4 dùng chung quy tắc nhường người vào hốc trước khi mỗi thuật toán tiếp tục.
- Ghi thêm 400 lượt từ đúng seed dùng trong notebook 04. Khi xuất, đối chiếu từng dòng với kết cục, tick, số đỉnh, số lần lập đường, giá trị giao và điểm ròng trong CSV. Thời gian chạy trên máy phụ thuộc tải hệ thống.
- Dựng Gantt đồng bộ theo tick và dashboard ba chế độ. Kiểm tra trên Chrome bằng cách phát, dừng, tua, đổi kho, chuyển thuật toán qua Gantt, bật tắt lớp tìm kiếm, xem toàn kho và kiểm tra bảng đối chiếu ở 1440 × 960 cùng 390 × 844. Đã vẽ khung đầu và cuối của 472 hành trình, kiểm tra liên kết qua lại và chạy lại 46 kiểm thử thành công.

### 13-12-2026 · GitHub Pages và cấu trúc thư mục

- Đồng bộ main sau pull request #4. Sau khi chủ repo chuyển COSH sang công khai, kích hoạt GitHub Pages từ `main:/docs`. Thử trực tiếp [mô hình](https://kieuducthien-art.github.io/COSH/) và [dashboard](https://kieuducthien-art.github.io/COSH/simulation.html) bằng Chrome. Cả hai trả HTTP 200. Đã thử cuộn đến lúc xuất hàng, phát và dừng, chọn kho lớn, bẫy khi nâng và Double-DQN, kiểm tra 36 dòng của bảng chín bẫy.
- Chuyển sáu ví dụ cũ ở gốc vào `tests/legacy/`, đưa notebook gốc vào `notebooks/archive/` và gom hai báo cáo giai đoạn 2 vào `results/`. Hai notebook gốc không có nội dung được bổ sung liên kết đến notebook 03 và 04.
- Chuyển phần cài đặt thuật toán cổ điển sang `src/planners/` và chương trình thực nghiệm P2 sang `experiments/`. Giữ đường dẫn tương thích cho tác vụ cũ. [Cây thư mục](ARCHITECTURE.md#don-ma) ghi rõ các phần trùng chức năng và điều kiện có thể dọn.
- Xác thực tám notebook cùng các liên kết cục bộ, chạy 46 ca kiểm thử và kiểm tra 12 kết quả của thí nghiệm P2 trong thư mục tạm.

### 13-12-2026 · Dọn mã trùng và kiểm tra lại kết quả

- Xóa 19 tệp gồm 7 tệp ở `src/algorithms/` và `src/benchmarks/`, 3 mô-đun cũ ở `src/core/`, 6 ví dụ chỉ in kết quả ở `tests/legacy/`, 2 notebook chỉ chứa liên kết và tệp giữ chỗ trong thư mục đã có trọng số. Giữ hai notebook gốc có nội dung và cả hai báo cáo P2 vì chúng chứa dữ liệu khác nhau.
- Chuyển các thuật toán cổ điển sang dùng `GridMap` của `src.core.graph`. Dùng chung `CellStatus` ở `src.warehouse.memory_map`. Mỗi bản đồ P2 chỉ cần khởi tạo một bảng `DistanceLookup`. Cập nhật [README](README.md) và [hướng dẫn đổi đường dẫn](ARCHITECTURE.md#don-ma).
- Bổ sung 9 ca kiểm thử cho các thuật toán cổ điển và trường hợp dùng nhầm bảng khoảng cách của bản đồ khác. Chạy `python -m pytest -q` với 55 ca đạt, thực thi đủ 4 notebook chính và 2 notebook lưu trữ trong bản sao tạm.
- Đối chiếu 12 kết quả P2 về độ dài đường và số đỉnh mở. Chạy đủ 18 tình huống P3 trên hai kích thước kho. Huấn luyện lại mô hình P4 và đối chiếu 400 dòng với [bảng kết quả](results/p4_3d.csv). Mọi cột đều khớp trừ thời gian đo trên máy được loại khỏi phép so sánh. Tệp tạo lại cho 472 lượt phát khớp toàn bộ nội dung với [dữ liệu dashboard](docs/replays.js).

### 13-12-2026 · Phân tích từng quyết định và sửa trình phát

- Tái hiện lỗi khi thời điểm nhấn Phát muộn hơn dấu thời gian khung hình đầu tiên. Tick giảm xuống −1 khiến trình phát đọc một vị trí không tồn tại. Chuyển sang đo thời gian giữa hai khung hình liên tiếp, chặn bước âm và hủy lịch vẽ khi tạm dừng. Thêm nút Dừng về đầu cho cả mô hình kho và dashboard.
- Dùng chung hàm xếp hạng hành động khi đánh giá và xuất dữ liệu. Ghi 1.857 quyết định của 472 hành trình, gồm lựa chọn thứ hai nếu có, mức dư thời gian, khoảng cách tới lửa, số đỉnh mở và nguyên nhân hủy. Tách điểm hàng, chi phí thời gian và phạt cháy khi đối chiếu từng lượt. README có liên kết trực tiếp tới chín bẫy.
- [Bảng tổng thể](https://kieuducthien-art.github.io/COSH/simulation.html#overall) đối chiếu cùng kho và seed cho 400 lượt thử. Utility đạt 43,30 điểm trung bình, Double-DQN giao được hàng 66 lần trên 100 lượt, D* Lite mở trung bình 214,85 đỉnh. Tách 72 lượt bẫy khỏi thống kê này.
- Chạy 56 kiểm thử, chạy lại P2, P3, huấn luyện P4 và xuất lại dữ liệu trong bản sao tạm. Đối chiếu CSV trừ thời gian chạy và xác nhận nội dung 472 lượt phát khớp. Thử Chrome ở 1440 × 960 và 390 × 844, gồm phát, tạm dừng, tiếp tục, dừng, phát lại, đổi tình huống và tua. Kiểm tra khung đầu, khung cuối và chiều so sánh đỉnh mở trên mọi hành trình.

### 13-12-2026 · Tầng 4B · Double-DQN chọn đích, D* Lite sửa đường

- Tách xếp hạng mục tiêu và khởi tạo bộ tìm đường vào [TripPlanner](src/planners/trip.py). Giữ checkpoint đã học với A*, so sánh lại hai cách dẫn đường trên 50 seed cho mỗi kho. Đã xác nhận 100 lượt đối chứng khớp dữ liệu gốc ngoài thời gian chạy.
- [Notebook 04B](notebooks/04b_dqn_dstar_lite.ipynb) phân tích [100 cặp](results/p4_hybrid.csv). D* Lite giảm số đỉnh mở ở 99 cặp. Điểm tăng ở 7 cặp, giữ nguyên ở 87 cặp và giảm ở 6 cặp. Điểm trung bình giảm 4,603, trong đó 4 điểm đến từ phần phạt cháy.
- Thêm chế độ [so sánh bộ dẫn đường](https://kieuducthien-art.github.io/COSH/simulation.html?study=hybrid&seed=15), vệt xe đối chiếu, nút tua đến lần đầu khác vị trí và bảng chọn seed theo chênh lệch điểm. Chạy các ô mã notebook và 58 kiểm thử thành công. Kiểm tra Chrome trên hai kích thước màn hình, 472 lượt ở mỗi chế độ, tổng cộng 590 hành trình riêng biệt.

### 13-12-2026 · Tầng 4C và bước đầu của tầng 5

- Huấn luyện Double-DQN bằng D* Lite trong 240 chuyến, 2.610 lần cập nhật. Lưu [trọng số riêng](data/checkpoints/trip_dstar.npz) và [lịch huấn luyện](results/p4c_training.csv). Giữ nguyên trọng số đã học với A*.
- Kiểm tra tuyến đến kệ, thời gian nâng và từng ô trên đường về theo lửa đã quan sát. Chọn hệ số lan 2p và dự phòng 2 tick. Kiểm tra thay đổi 48 quyết định trong 40 chuyến. [Notebook 04C](notebooks/04c_duong_ve.ipynb) phân tích cả tác dụng và các trường hợp đánh giá sai.
- Xây dựng [vòng chạy chung](src/simulation/runner.py) cho các chuyến kho cháy, chạy [700 lượt](results/p5_suite.csv) và đối chiếu 500 dòng của năm cấu hình cũ ngoài thời gian máy. [Notebook 05](notebooks/05_dieu_phoi.ipynb) cho phép chạy riêng kho và seed.
- Học lại với D* Lite đạt 18,324 điểm, so với 22,268 của 4B. Bật kiểm tra đạt 33,303 điểm, giao có hàng 87 lần và cháy 8 lần trên 100 lượt. Utility dẫn đầu điểm trung bình với 43,303 điểm.
- Cập nhật [trình phát](https://kieuducthien-art.github.io/COSH/simulation.html?study=return&width=120&seed=46) với Gantt bảy dòng, thông tin biên thời gian và nút xem đổi đích. Kiểm tra cả hai notebook, 64 kiểm thử và ba chế độ Chrome. Có 826 lượt riêng biệt, gồm 126 lượt bẫy được loại khỏi đối chứng.

### 13-12-2026 · Tầng 5B · Nhiều xe, nhiều chuyến

- Đưa các xe vào một ca 120 tick, dùng chung đồng hồ, tồn kho và cửa xuất. Mỗi xe giữ chỗ một ngăn, giao xong có thể xếp hàng lại. Bộ điều phối kiểm tra trùng ô, đổi chỗ trên cùng cạnh và người tuần tra trước khi chấp nhận cả nhóm bước đi.
- Lần chạy thử cho thấy xe có thể tiến lùi mãi tại một lối hẹp. Thay đổi thứ tự ưu tiên để xe đang nâng và xe về cửa được đi trước, đồng thời thêm kiểm thử hồi quy ở kho nhỏ, seed 0.
- Chạy [560 ca](results/p5_fleet.csv), hai kho, hai vùng cháy, 10 seed, hai quy mô đội và bảy thuật toán. Có 260 ca ít nhất một xe giao từ hai chuyến. Kiểm tra quỹ đạo rời rạc không ghi nhận va chạm xe với xe hoặc với người. Khi lửa lan tới, xe vẫn có thể cháy.
- Thực thi [notebook 05B](notebooks/05b_doi_xe.ipynb) và chạy 70 kiểm thử đạt. [Dashboard đội xe](https://kieuducthien-art.github.io/COSH/fleet.html) có Gantt, tua đến lượt nhường, nhật ký giao dịch và bảng so sánh một với ba xe. Đã kiểm tra Chrome ở 1440 × 960 và 390 × 844 cùng khung đầu và cuối của 560 lượt.

### 13-12-2026 · Tầng 5C · Học phân công và thu xe khi lửa gần cửa

- Huấn luyện Double-DQN dùng chung trên 240 ca ba xe, seed 30000–30239. Thu 2.971 chuyển trạng thái và cập nhật 2.926 lần. Hiệu chỉnh trên 180 lượt dùng seed 31000–31009. Chọn hệ số 0,24 và 0,18 cùng ngưỡng 7, 13 và 19 ô.
- Đánh giá [240 lượt mới](results/p5c_team.csv) với cùng dữ liệu ngoại cảnh của 560 lượt 5B. Ba xe 5C Linh hoạt đạt 109,665 điểm, hơn DQN 4C 52,705 điểm và kém Utility 1,6575 điểm. [Notebook 05C](notebooks/05c_doi_xe_hoc_phoi_hop.ipynb) phân tích các seed 7 và 1 khi thu xe có lợi và bất lợi.
- [Dashboard 5C](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5c) hiển thị số xe trên sàn, giới hạn lấy hàng, điểm Q, lệnh thu và so sánh ghép cặp với từng mốc 5B. Kiểm tra Chrome ở 1440 × 960 và 390 × 844, đọc khung đầu và cuối của 800 lượt. Cả 76 kiểm thử đạt, gồm đối chiếu quỹ đạo, giữ chỗ, va chạm và điểm giao hàng.

### 13-12-2026 · Tầng 5D · Mana và Double-DQN điều phối

- Mỗi xe nhận 200 mana, trừ 1 mỗi tick hoạt động. Thêm thanh năng lượng cho từng robot trên bản đồ và cạnh Gantt trong [dashboard 5D](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5d).
- Huấn luyện 768 ca ba xe, 9.216 chuyển trạng thái và 3.840 lần cập nhật. Chọn trọng số sau ca 576 bằng 32 tình huống hiệu chỉnh mỗi bản. Đánh giá hai biến thể 5D, Utility và 5C Linh hoạt trong [480 lượt](results/p5d_fleet.csv). Hai lần chạy xuất CSV giống nhau.
- Gộp 80 ca ba xe, 5D học đạt 120,7675 điểm, hơn Utility 22,3275 và kém 5C Linh hoạt 0,31 điểm. 5D dùng ngưỡng cố định đạt 123,67. [Notebook 05D](notebooks/05d_nang_luong_va_thu_xe.ipynb) giải thích phần chênh do giao hàng, cháy và năng lượng.
- Viết [bản giải phẫu](GIAI_PHAU.md), cập nhật README và kiến trúc. Chạy 81 kiểm thử đạt, gồm ca 210 tick. Kiểm tra Chrome ở 1440 × 960 và 390 × 844, đối chiếu năng lượng, va chạm và giá trị giao trong 960 lượt phát lại.

### 13-12-2026 · Tầng 5E · Ca 360 tick và sạc tự động

- Thêm một cổng tại cửa xuất, hàng chờ theo thứ tự đến, tốc độ 10 mana/tick và trần 200. Ghi vị trí giao dịch lấy hàng ngay cả khi xe dùng hết mana ở tick nâng cuối.
- Huấn luyện Double-DQN 384 ca. Chọn trọng số sau ca 288 rồi hiệu chỉnh điểm hành động tại cửa và trong kho trên 32 tình huống riêng.
- Xuất [480 lượt](results/p5e_charge.csv). Gộp 80 ca ba xe, 5E đạt 165,17625 điểm so với 147,4075 của 5D gốc và 155,965 của quy tắc sạc 50 mana. Hai ca 5E vẫn cạn pin.
- Chạy [notebook 05E](notebooks/05e_tram_sac.ipynb), kiểm tra 89 ca kiểm thử và đối chiếu 480 lượt phát lại. [Dashboard](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5e) hiển thị trạng thái cổng, đồ thị năng lượng, điểm quyết định và nút tua đến các mốc sạc.

### 13-12-2026 · Tầng 5F · Điều phối đội, lấy, fill và sạc

- Huấn luyện ba mạng Double-DQN trong 384 ca, chọn mốc 192 trên bộ hiệu chỉnh. Bổ sung sáu kiện chờ tại cửa, ưu tiên xe về và dự phòng 18 mana.
- [960 lượt đối chiếu](results/p5f_joint.csv) và [80 lượt bổ sung](results/p5f_stress.csv). 5F có dự phòng giữ tối thiểu 16 mana trong 400 ca. Đội ba xe hơn 5E 8,26 điểm khi chỉ lấy và kém 5E + Fill 2,94 điểm khi kiêm nhập.
- Sửa nhật ký bỏ sót 328 lần nhận kiện sau chuyến trước bằng cách dùng lịch sử thay đổi kiện trên xe. Chạy [notebook 05F](notebooks/05f_dieu_phoi_lien_hop.ipynb), 101 kiểm thử đạt. Kiểm tra Chrome 1440 × 960 và 390 × 844, đối chiếu 960 lượt 5F cùng 480 lượt 5E. [Dashboard](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5f) cho phép đổi loại việc và tua tới lần fill, sạc, dự phòng hoặc giải phóng cửa.

### 13-12-2026 · Tầng 5G · Kiểm tra đường về theo từng ô

- Huấn luyện tiếp ba mạng 5F trên 240 ca một và ba xe. Chọn mốc 160, hiệu chỉnh mức phạt điều phối theo ngưỡng 7, 15, 25 ô.
- Bản đầu kém 5E ở chế độ hỗn hợp trên seed 82000–82009. Lưu kết quả, kiểm tra từng ô trên đường về và chọn hệ số 5 bằng bộ hiệu chỉnh riêng. Dành seed 83000–83009 để kiểm chứng độc lập sau cùng.
- Đối chiếu 1.920 lượt của ba phương án. Không xe 5G nào chạm 0 trong 640 ca, pin thấp nhất 17/200. Ở bộ gốc ba xe, điểm tăng 27,80% và 14,67% so với 5E, tăng 21,72% và 16,15% so với 5F.
- Chạy [notebook 05G](notebooks/05g_toi_uu_dieu_phoi.ipynb), 110 kiểm thử đạt. Duyệt 960 lượt phát lại trên Chrome, kiểm tra điều khiển ở 1440 × 960 và 390 × 844, kiểm tra lại các trang 5D–5F. [Dashboard 5G](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5g) tách kết quả gốc, kiểm tra lại và độc lập.

### 13-12-2026 · Tầng 5H · Gom hàng, kiểm tra hai chiều và lối thoát

- Huấn luyện tiếp ba mạng từ 5G qua 240 ca. Chọn mốc 160. Thêm ước tính nhóm hàng, thời gian và biên lửa vào đầu phân công.
- Bản thử đầu có 32 lượt xe cháy. Giữ lại dữ liệu, sửa quy tắc quay về khi lối tránh lửa quá dài, hiệu chỉnh ưu tiên gom hàng theo số xe. Dành 94000–94009 cho kiểm chứng cuối.
- 1.920 lượt đối chiếu gồm 960 ca mỗi phương án. 5H không ghi nhận xe cháy hay chạm 0, pin thấp nhất 16. Với ba xe, giá trị thực giao tăng 2,01% khi chỉ lấy và 5,77% khi lấy kèm fill. Một xe hỗn hợp hoàn thành ít kiện fill hơn.
- Thêm [biểu đồ giá trị giao](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5h) và chuyển chính sách cùng tick. Chạy [notebook](notebooks/05h_giao_hang_va_an_toan.ipynb), 121 kiểm thử đạt và đối chiếu 640 lượt phát lại trong Chrome. Kiểm tra điều khiển ở 1440 × 960 và 390 × 844 cùng các trang 5D–5G.

## 13-12-2026 · Tầng 5I

- Huấn luyện ba mạng Double-DQN thêm 240 ca từ 5H. Thử ghép một kiện fill với tối đa ba món lấy, tính thời gian đi vòng và giữ nguyên kiểm tra lửa, pin, tồn kho và va chạm.
- Điểm giao một xe lấy kèm fill ở lần thử đầu giảm xuống 180,24 so với 182,48 trên bộ cũ. Hiệu chỉnh riêng trên hai bộ 96 ca để bớt chuyến đi vòng và bảo vệ chuyến lấy có giá trị cao.
- Đối chiếu 960 cặp cũ và 160 cặp mới. Một xe lấy kèm fill đạt 184,17 điểm giao và 1,97 kiện/ca, so với 181,94 và 1,74 của 5H. Không có xe cháy hay chạm 0 trên 1.120 ca 5I. Chi tiết các nhóm giảm nằm trong [giải phẫu](GIAI_PHAU.md#tang-5i).
- Thêm [notebook 05I](notebooks/05i_gom_hang_va_fill.ipynb) và [dashboard](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5i). Mở mặc định một xe, đổi giữa giá trị giao và số kiện fill theo tick. Kiểm tra 640 lượt phát lại của hai chính sách, bố cục điện thoại và máy tính, phát, dừng, tua và đổi chính sách. Toàn bộ 126 kiểm thử đạt.

## 14-12-2026 · Tầng 5J

- Huấn luyện Double-DQN từ 5I trong 240 ca, chọn mốc 160 theo an toàn và chỉ số yếu nhất của hai đội. Bổ sung so sánh với giỏ lấy trực tiếp và ưu tiên chuyến fill ngắn khi có xe phối hợp.
- [Đối chiếu 1.120 cặp cũ](results/p5j_balanced.csv) và [480 cặp mới](results/p5j_unseen.csv). Lấy kèm fill tăng 1,765 điểm giao và 0,115 kiện cho một xe, tăng 1,8175 điểm và 0,080 kiện cho ba xe. Ba xe chỉ lấy giảm 0,1625 điểm/ca. Không ghi nhận xe cháy hay chạm 0.
- [Dashboard hai đội](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5j#balance) lọc bộ ca và vị trí lửa. [Notebook 05J](notebooks/05j_can_bang_giao_va_fill.ipynb) kiểm tra riêng 20 seed cuối, mô tả độ biến động và chạy lại hai ví dụ. 131 kiểm thử đạt, đã đối chiếu 640 lượt phát lại trong trình duyệt và kiểm tra điều khiển trên hai cỡ màn hình.

## 14-12-2026 · Tầng 5K

- Huấn luyện tiếp ba mạng Double-DQN, xét lối về thứ hai khi lửa gần cửa và hiệu chỉnh ghép việc. Chọn mốc 80/240 ca.
- Đối chiếu 2.080 cặp với 5J. Ba xe chỉ lấy tăng 7,456 điểm/ca. Khi lấy + fill, một xe tăng 2,598 điểm và 21 kiện trên 520 ca, ba xe tăng 6,327 điểm và 34 kiện trên 520 ca. Điểm giao tính bình quân mỗi ca. Không ghi nhận cháy hoặc chạm 0, pin thấp nhất 8/200.
- Chạy đối chứng đổi trọng số trên 480 ca mới. [Phân tích 05K](notebooks/05k_hai_loi_ve.ipynb) phân biệt phần đóng góp của mạng và luật điều phối. Độ tăng fill một xe còn bất định.
- Bổ sung [bảng năm mục tiêu](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5k#objectives), bộ lọc và nút xem bước đổi lối. Kiểm tra 640 lượt phát lại và 137 kiểm thử Python. [Học liên kết](GIAI_PHAU.md#hoc-lien-ket) ở mức đề xuất.

## 14-12-2026 · Tầng 5L

- Huấn luyện 240 ca, thêm sáu đầu vào cho phân công và tăng dự phòng kế hoạch lên 19 mana. Tái sử dụng danh sách ô lân cận và trường khoảng cách lửa để giảm tính toán lặp.
- Bản thử ghi nhận 22 ca cháy khi lửa gần cửa. Giới hạn dự báo ban đầu ở 6 tick mỗi ô, giảm còn 5 khi lửa tiến nhanh. Chạy lại [22 ca lỗi](results/p5l_regressions.csv), toàn bộ 1.040 ca lửa gần trong bộ cũ và kiểm tra độc lập trên seed 135000–135029.
- [So sánh 2.560 cặp](GIAI_PHAU.md#tang-5l) có 0 xe cháy hoặc cạn pin, pin thấp nhất 8 → 18. Một xe fill thêm 70 kiện. Điểm giao trung bình tăng ở cả bốn nhóm. Riêng 120 ca ba xe hỗn hợp mới giảm 1,708 điểm giao/ca.
- [Dashboard](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5l#objectives) thêm đối chiếu mức pin, dự báo từng chuyến và nút tua tới pin thấp nhất.

- Đã qua 144 kiểm thử Python, đối chiếu 640 lượt phát lại và kiểm tra các nút phát, dừng, đổi chính sách, tua tới pin thấp nhất và dự báo sạc trên giao diện máy tính và điện thoại.

## 14-12-2026 · Tầng 5M

- Huấn luyện tiếp Double-DQN từ 5L trên 192 ca ba xe. Bổ sung tám đầu vào cho mạng phân công, ghép việc lấy với fill, giới hạn chuyến đi khi lửa lan gần cửa. Giữ chế độ một xe tại 5L.
- So sánh 1.760 cặp ca. Khi lửa xa, giá trị giao tăng 14,50 điểm/ca chỉ lấy và 11,38 điểm/ca có fill. Fill cả hai vùng tăng 3.716 → 3.726. Giá trị giao giảm nhẹ khi lửa gần và ở kho lớn khi lửa xa có fill.
- Đã chạy lại 960 ca lửa gần sau khi sửa lỗi chuyến thứ hai ở seed 146012. Trong 1.840 ca 5M không có xe cháy hoặc chạm 0 mana. Pin thấp nhất 18/200. Các ca sửa luật được giữ lại làm kiểm tra hồi quy.
- Thêm [dashboard 5M](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5m#objectives), [notebook](notebooks/05m_ba_xe_giao_va_fill.ipynb) và [giải phẫu](GIAI_PHAU.md#tang-5m). Kiểm tra 151 bài kiểm thử Python và 320 lượt phát lại của hai chính sách ở cả hai chế độ.

## 15-12-2026 · Tầng 5N

- Chạy lại 5M với 0,5 mana mỗi góc vuông. Huấn luyện tiếp ba mạng trên 128 ca ba xe, kho 120 × 60. Bổ sung ghép tuyến và kiểm tra đường về sau khi nhường.
- Bộ chính gồm 1.000 cặp. Giao tăng 1,507 điểm/ca, fill thêm 6 kiện và tiết kiệm 13,74% mana. Pin thấp nhất 19/200. Trong 120 cặp độc lập, số kiện bằng nhau và giao tăng 1,05 điểm/ca. Không ghi nhận xe cháy hoặc cạn pin ở 5N.
- Kiểm tra 159 bài thử Python và 160 lượt phát lại. Cập nhật [dashboard](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5n#objectives), [giải phẫu](GIAI_PHAU.md#tang-5n) và [notebook](notebooks/05n_chi_phi_xoay.ipynb).

## 15-12-2026 · Tầng 5O

- Huấn luyện tiếp ba mạng Double-DQN từ 5N trong 160 ca lửa gần cửa. Tăng từ 70 lên 78 đầu vào phân công, xét phí xoay, hướng lửa lan và khả năng trở lại cửa. Đưa các ca từng mất đường về vào kiểm thử hồi quy.
- So 500 cặp chính, 1.000 cặp hồi quy và 200 cặp độc lập. Bộ chính tăng 0,184 điểm giao/ca và 8 kiện fill. Bộ độc lập thêm 5 kiện, giảm 2,248 mana/ca và giảm 1,305 điểm giao/ca. 5O có 0 xe cháy, 0 xe cạn pin, mức thấp nhất 74/200.
- Cập nhật [dashboard](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5o#objectives), [giải phẫu](GIAI_PHAU.md#tang-5o) và [notebook](notebooks/05o_lua_gan_cua.ipynb). Đạt 177 kiểm thử Python. Kiểm tra 80 lượt phát lại của hai chính sách, đổi chế độ, phát, tạm dừng, dừng, tua tới lần xoay và lúc lửa tiến gần.

## 17-12-2026 · Cây thuật toán COSH

- Thêm [cây thuật toán](CAY_THUAT_TOAN.md) từ các thử nghiệm tìm đường trên lưới đến tầng 5O. Mỗi nhánh liên kết tới mã nguồn, notebook hoặc kết quả thực nghiệm liên quan.
- Đối chiếu [ca 5N và 5O cùng seed 0](CAY_THUAT_TOAN.md#vi-du) để giải thích vì sao hai đội giao cùng giá trị hàng nhưng tiêu hao khác nhau. Tách kết quả bộ chính, hồi quy và độc lập trong [bảng so sánh](CAY_THUAT_TOAN.md#ket-qua).
- Thêm mục tra cứu ở đầu [README](README.md) và cập nhật số notebook thực hành lên 21.

## 17-12-2026 · 5P · Năm người đi bộ và lối về của ba xe

- Thêm [vùng phát hiện người 3 ô](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5p), năm người di chuyển, A* dự báo 5 tick và kiểm tra trùng ô, đổi chỗ. Giữ 5O làm đối chứng với cùng năm người.
- Học tiếp ba mạng Double-DQN qua 160 ca, chọn mốc 80. Bổ sung kiểm tra lửa lan về lối vào cửa và làn phía đông. Xem [giải phẫu](GIAI_PHAU.md#tang-5p) và [notebook](notebooks/05p_ne_nguoi.ipynb).
- [400 cặp độc lập](results/p5p_holdout.csv) theo thứ tự 5O → 5P. Chỉ lấy 54,365 → 49,755 điểm/ca. Lấy + fill 50,915 → 44,905 điểm/ca và 505 → 508 kiện. Xe cháy 1 → 0, xe cạn 0 → 0. Gộp hai chế độ, đội xe tiết kiệm 6,77 mana/ca (6,32%). Số lượt xe cách người tối đa 1 ô giảm từ 757 xuống 568. 5P đã đổi bước hoặc chờ 580 lần sau khi phát hiện người.
- Đạt 227 kiểm thử Python. Đã chạy notebook, kiểm tra 80 lượt phát lại trên Chrome, bộ lọc khoảng cách, sắp xếp từng cặp, phát, dừng và đổi thuật toán cùng tick.

## 17-12-2026 · 5Q · Giao hàng và giữ đường về

- Học tiếp ba mạng Double-DQN từ 5P trên 192 ca, chọn mốc 64. Thêm tám biến phân công, sàng lọc trước khi xuất xe, kiểm tra lối về khi đổi kệ và nhận thêm đơn. Giữ năm người và vùng cảm biến 3 ô.
- Chuyển hai nhóm đã dùng để sửa luật vào hồi quy. Xem [phân tích và sự cố trước khi sửa](GIAI_PHAU.md#tang-5q), [notebook](notebooks/05q_giao_va_fill.ipynb) và [dashboard](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5q#objectives).
- [400 ca độc lập](results/p5q_holdout.csv), mỗi ca chạy lại cả 5O, 5P và 5Q. So với 5P, 5Q giảm 3,76% mana bình quân, giá trị giao khi chỉ lấy giảm 3,495 điểm/ca, khi có fill tăng 0,455 điểm/ca. Fill 493 → 490 kiện. Giao vẫn dưới 5O. Không ghi nhận xe 5Q cháy hay cạn pin trong 400 ca độc lập và 1.086 ca hồi quy.
- Đạt 237 kiểm thử Python, chạy thành công notebook 05Q và kiểm tra 80 lượt phát lại trên Chrome. Đã thử phát, dừng, đổi thuật toán tại cùng tick, lọc khoảng cách, sắp xếp theo ca và giao diện rộng 390 px.

## 17-12-2026 · 5R · Đổi mặt kệ khi lửa lan

- Huấn luyện tiếp ba mạng Double-DQN từ 5Q qua 192 ca. Chọn mốc 64. Bổ sung dự báo thời gian qua từng làn và kiểm tra mặt khác của cùng kệ. Giữ cảm biến 3 ô, năm người đi bộ, pin 200 mana.
- [Giải phẫu 5R](GIAI_PHAU.md#tang-5r) · [Notebook](notebooks/05r_doi_mat_ke.ipynb) · [Đối chiếu bốn tầng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5r#objectives).
- [400 ca độc lập](results/p5r_holdout.csv) dùng seed 240000–240199. So với 5Q, giảm 1,52% mana trung bình, giao giảm 1,270 điểm/ca chỉ lấy và 0,640 điểm/ca khi có fill, fill giảm 6 kiện. Chưa vượt 5O về giá trị giao hoặc 5P về fill. Không có xe 5R cháy hay cạn pin trong 400 ca độc lập và 1.292 ca hồi quy.
- Đạt 237 kiểm thử hiện có và 8 kiểm thử mới. Đã chạy notebook 05R và kiểm tra 80 lượt phát lại trên Chrome, gồm hai liên kết đổi mặt kệ, bộ lọc, phát, dừng, đổi thuật toán và màn hình 390 px.

## 17-12-2026 · 5S · Ghép đơn và chuyến về tay không

- Huấn luyện tiếp ba mạng Double-DQN từ 5R qua 192 ca. Chọn mốc 192. Thêm mười biến phân công, ghép tối đa hai điểm lấy tiếp theo, phạt chuyến về tay không và kiểm tra lại đường thoát. Giữ cảm biến 3 ô, năm người đi bộ, pin 200 mana.
- [Giải phẫu 5S](GIAI_PHAU.md#tang-5s) · [Notebook](notebooks/05s_ghep_don.ipynb) · [Đối chiếu bốn tầng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5s#objectives).
- Giữ [đợt thử đầu](results/p5s_pilot.csv) có ba sự cố trong hồi quy sau khi sửa lối thoát. Bản cuối qua 718 ca hồi quy và 200 ca độc lập, không xe cháy hoặc cạn pin. Trên bộ độc lập, 5S giảm 16 chuyến tay không và 6,93% mana so với 5R, fill vượt 5P 8 kiện. Giao vẫn thấp hơn 5O ở cả hai chế độ.
- 245 kiểm thử cũ và 11 kiểm thử 5S đạt. Kiểm tra 80 lượt phát lại trên Chrome, bộ lọc, nút ghép đơn, phát, tạm dừng và đặt lại.

## 17-12-2026 · 5T · Định giá ghép đơn và chọn lối về

- Huấn luyện tiếp ba mạng Double-DQN từ 5S qua 192 ca. Chọn mốc 128. Mạng phân công nhận 118 đầu vào. Thêm kiểm tra lối bắc sau sự cố ở 290075 và giữ toàn bộ đợt thử đầu trong hồi quy.
- **Trên 200 ca độc lập**, 5T dùng 97,345 mana/ca, giảm 3,00% so với 5S. Không ghi nhận xe 5T cháy, cạn pin, trùng ô hoặc đổi chỗ trực diện với người hay xe khác. Pin thấp nhất còn 78/200. Cả hai tầng cùng có 88 chuyến tay không. 5T fill 264 kiện so với 265 của 5S. Giá trị giao của 5T thấp hơn 5O 10,15 điểm/ca khi chỉ lấy và 11,45 điểm/ca khi lấy kèm fill. Điểm tổng bình quân giảm từ 70,22 ở 5S xuống 67,72 ở 5T.
- [Dashboard](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5t#objectives) · [Biểu đồ 5T](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-5t) · [Cây thuật toán](https://kieuducthien-art.github.io/COSH/tree.html#5t) · [Thuật toán](GIAI_PHAU.md#tang-5t) · [Notebook](notebooks/05t_loi_ve.ipynb) · [Kiểm tra quỹ đạo](results/p5t_audit.csv).

## 17-12-2026 · 5U · Ghép đơn và phí xoay

- Kiểm thử toàn bộ 280 ca đạt. Bổ sung ca báo cháy trễ ở tick 12 và chạy lại đủ 14 kiểm thử riêng 5U. Kiểm tra phát, dừng, đổi công tắc cùng tick, bảng đối chứng và cây thuật toán trên Chrome ở 390 và 1.360 px.
- Thêm A* với t(n) tại ô xoay trong bán kính Manhattan 3. Có lửa thì tắt t, vẫn trừ mana xoay thực. Bổ sung hai lượt phát lại có và không tính t trên cùng seed 322000.
- Huấn luyện 192 ca, chọn mốc 64. Sửa nguy cơ cắt lối bắc và đông, né người sát lửa và cạn pin khi theo người đi bộ. Chạy lại 1.118 ca hồi quy và 40 lượt không lửa.
- Trên **200 ca độc lập**, 5U giảm tiêu hao từ 81,92 xuống 77,97 mana/ca (−4,82%) và giảm số chuyến tay không từ 92 xuống 86 so với 5T. Không ghi nhận xe 5U cháy, cạn pin, trùng ô hoặc đổi chỗ trực diện. Pin thấp nhất còn 92/200. Giá trị giao chưa vượt 5O ở cả hai chế độ và Fill thiếu 4 kiện so với 5S. Điểm tổng của 5U giảm từ 54,948 xuống 52,708 điểm/ca so với 5T.
- [Bật/tắt t(n)](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5u&scene=clear&tick=11#turns) · [Đối chiếu 5O, 5S, 5T và 5U](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5u#objectives) · [Biểu đồ](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-5u) · [Cây thuật toán](https://kieuducthien-art.github.io/COSH/tree.html#5u) · [Notebook 05U](notebooks/05u_phi_xoay.ipynb)

## 17-12-2026 · 5V · Dự báo lửa và ghép đơn

- Học tiếp ba mạng từ 5U qua 192 ca, tăng đầu vào phân công từ 124 lên 132. Chọn mốc 64 khi ba mốc đồng điểm. Thử tám cấu hình trên bộ phát triển sau khi điều chỉnh quy tắc cho hai hành lang.
- Lưu kết quả thăm dò và lần hồi quy gặp xe cháy tại seed 181130. Chọn cấu hình 6 cho cả hai chế độ. Chạy lại 559 seed hồi quy, 100 seed phát triển và 100 seed độc lập ở mỗi chế độ. Các đối chứng độc lập 5O, 5S, 5U được tính riêng trên cùng 100 seed.
- Bổ sung lựa chọn từng xe, lối về dự kiến, ô nguy hiểm, mốc lửa thực tế và phép kiểm tra sau ca. Cập nhật dashboard, biểu đồ, cây thuật toán và notebook. 281 kiểm thử trước 5V và 15 kiểm thử 5V đều đạt.

Trên **200 ca độc lập**, 5V dùng 77,405 mana/ca, giảm **9,22%** so với 85,2675 của 5U. Số chuyến tay không giảm từ 93 xuống 83. Cả 10 chuyến giảm đều ở chế độ lấy kèm fill. Không ghi nhận xe 5V cháy, cạn pin, trùng ô hay đổi chỗ trực diện. Mức pin thấp nhất là 112/200 mana.

**Chưa đạt mục tiêu sản lượng.** Giá trị giao của 5V thấp hơn 5O lần lượt 17,79 và 14,69 điểm/ca. 5V hoàn thành 230 kiện fill, ít hơn 5S 17 kiện. So với 5U, điểm tổng bình quân giảm từ 51,688 xuống 49,525. Đội dùng ít pin hơn nhưng cũng thực hiện ít chuyến có nhiều việc hơn.

[Theo dõi R3 ở tick 15](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5v&mode=mixed&seed=330009&robot=2&tick=15#passage) · [Phân tích 5V](GIAI_PHAU.md#tang-5v) · [Tái lập](ARCHITECTURE.md#tai-lap-5v) · [CSV độc lập](results/p5v_holdout.csv)

## 17-12-2026 · 5W · Xét lại lệnh thu xe khi lửa gần cửa

- Huấn luyện tiếp ba mạng Double-DQN qua 96 ca. Mạng phân công dùng 140 biến để đánh giá việc ghép đơn và khả năng hoàn tất trước khi lửa chặn lối về. Kiểm tra lại ở từng tick.
- Giữ lại dữ liệu hai ca cháy ở lần thử đầu. Bổ sung điều kiện về độ rộng lối đông và quãng đường về từ phía tây. Chạy lại 1.118 ca hồi quy và kiểm tra 200 ca độc lập. Bản cuối không ghi nhận xe cháy hoặc cạn pin ở hai bộ này.
- Thêm so sánh cùng tick, nút tìm lần tiếp tục hoặc thu xe kế tiếp, dòng thời gian cho R1, bảng chênh lệch ghép cặp và notebook 05W. Đã kiểm tra phát, dừng, chuyển 5V ↔ 5W và biểu đồ trên Chrome. 296 kiểm thử cũ và 18 kiểm thử 5W đều đạt.

**Kết quả độc lập.** So với 5V, mana giảm 2,03% nhưng số chuyến tay không giữ nguyên ở 87. Chỉ một trong bốn việc được giữ lại dẫn tới giao hàng. Giá trị giao thấp hơn 5O ở cả hai chế độ và fill ít hơn 5S 13 kiện. Điểm tổng giảm 1,628/ca so với 5V.

[Dashboard 5W](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5w#objectives) · [Ca 370078](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5w&subset=holdout#finishCase) · [Phân tích](GIAI_PHAU.md#tang-5w) · [Tái lập](ARCHITECTURE.md#tai-lap-5w) · [CSV độc lập](results/p5w_holdout.csv)

## 17-12-2026 · 5X · Dự báo khả năng hoàn tất trước khi nhận đơn

- Học tiếp ba mạng Double-DQN qua 128 ca. Mạng phân công có 148 biến, chọn mốc 64 theo kiểm định. Thử 15 cấu hình và chọn riêng hai chế độ trên seed phát triển.
- Lưu các ca cháy lúc thử, bổ sung kiểm tra thời gian qua hành lang và điểm khả thi tối thiểu cho chuyến muộn qua lối đông hẹp. Bản cuối qua 1.118 ca hồi quy và 200 ca độc lập mà không có xe cháy hay cạn pin.
- Tách hai chuyến khi xe về cửa rồi xuất phát ngay trong cùng tick. Chạy lại bộ độc lập và kiểm tra bảng kết quả không đổi. Số việc đầu hoàn tất trong cùng chuyến được sửa từ 327 xuống 326 trên 420 lượt nhận việc tại cửa.
- Bổ sung bảng điểm đầu và phần ghép, theo dõi từng lần xuất xe, so sánh 5W và 5X cùng tick, biểu đồ và notebook. Kiểm tra phát, dừng, chuyển phiên bản và các liên kết tới ví dụ trên Chrome ở hai kích thước. 314 kiểm thử cũ và 13 kiểm thử 5X đều đạt.

**Kết quả độc lập.** Mức tiêu hao giảm 6,22% so với 5W, còn 72,48 mana/ca. Chuyến tay không giữ nguyên 85. 5X giao ít hơn 5O ở cả hai chế độ và fill ít hơn 5S sáu kiện. Không ghi nhận trùng ô hoặc đổi chỗ trực diện, nhưng lượt sát người tăng từ 143 lên 160.

[Dashboard 5X](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5x#objectives) · [Phân tích](GIAI_PHAU.md#tang-5x) · [Tái lập](ARCHITECTURE.md#tai-lap-5x) · [CSV độc lập](results/p5x_holdout.csv)

## 18-12-2026 · 5Y · Dự báo xác suất hoàn thành và phân công ba xe

- Dùng 1.315 lượt nhận việc của 5X để học xác suất hoàn thành trong chuyến, kiểm định trên 294 lượt khác. Bổ sung tám biến cho mạng phân công và ước lượng phần việc còn lại cho hai xe khác. Học tiếp ba mạng Double-DQN qua 128 ca, chọn mốc 64.
- So sánh chín cấu hình. Bản thử cạn pin ở ca 260085 khi R3 phải nhường người liên tục. Tăng ngưỡng nhận đơn trong ca có fill và lửa ban đầu cách cửa tối đa 12 ô. Lưu cả bản thử và kết quả sau sửa. Không có xe cháy hoặc cạn pin trong 1.118 lượt hồi quy và 200 ca độc lập của bản cuối.
- Trên bộ độc lập, 5Y giảm từ 78 xuống 43 chuyến tay không và tiết kiệm 7,14% mana so với 5X. Khi chỉ lấy, giá trị giao giảm 410 điểm. Khi lấy kèm fill, giá trị giao tăng 150 điểm, tốn thêm 57 mana. 5Y chưa vượt 5O ở cả hai chế độ và còn thiếu sáu kiện fill so với 5S.
- Bổ sung đối chiếu xác suất theo năm nhóm, phát lại 5X và 5Y ở cùng tick, biểu đồ và notebook. Kiểm thử đạt 327 bài cũ và 12 bài 5Y. Kiểm tra phát, dừng, đổi chính sách và chuyển chế độ trên Chrome ở hai kích thước.

[Dashboard 5Y](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5y#objectives) · [Giải phẫu](GIAI_PHAU.md#tang-5y) · [Tái lập](ARCHITECTURE.md#tai-lap-5y) · [Dữ liệu độc lập](results/p5y_holdout.csv) · [Notebook](notebooks/05y_xac_suat.ipynb)

## 18-12-2026 · 5Z · Hoàn thành chuỗi đơn trong chuyến

- Học xác suất có điều kiện từ 716 chuỗi có việc đầu thành công, chọn vòng 21 trên 170 chuỗi kiểm định. Học tiếp ba mạng Double-DQN qua 128 ca. Chọn mốc 64 và so chín cấu hình phân công.
- Trên 200 ca độc lập, 5Z hoàn tất 56/144 chuỗi, 5Y hoàn tất 58/220. 5Z tiết kiệm 447 mana nhưng có thêm ba chuyến tay không và mất 4,90% điểm tổng. Giá trị giao chưa vượt 5O và fill thấp hơn 5S 11 kiện.
- Sau khi loại cấu hình cạn pin ở ca 260085, bản cuối không ghi nhận xe cháy hay cạn pin trong 1.118 lượt hồi quy và 200 ca độc lập. Đối chiếu quỹ đạo độc lập không có trùng ô hoặc đổi chỗ trực diện.
- Bổ sung xác suất chuỗi, đối chiếu độ dài hai và ba việc, biểu đồ, notebook, giải phẫu và cây thuật toán. Kiểm tra thao tác phát, dừng, chọn chuỗi và đổi 5Y/5Z ở cùng tick trên Chrome.

[Dashboard](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5z#objectives) · [Tái lập](ARCHITECTURE.md#tai-lap-5z) · [Dữ liệu](results/p5z_holdout.csv) · [Đối chiếu chuỗi](results/p5z_chains.csv)

## 18-12-2026 · 5AA · Hoàn thành từng phần và chuyển giao

- Học tiếp ba mạng Double-DQN qua 128 ca, chọn mốc 64. Bổ sung tám biến cho mạng phân công, ước lượng phần chuỗi có thể hoàn thành và mở bảng chuyển công việc lấy chưa thực hiện.
- Đối chiếu 10 cấu hình, giữ riêng 100 seed 510000–510099 cho mỗi chế độ. So với 5Z, 5AA tăng 80 điểm giao, thêm một kiện fill và giảm chín chuyến tay không nhưng tiêu hao thêm 515 mana. Chưa vượt 5O về giao hàng hay 5S về fill.
- Xe nhận giao đúng 72/91 lượt chuyển. Kiểm tra riêng khi tắt bảng chuyển việc và khi giữ trọng số 5Z. Không ghi nhận xe cháy hoặc cạn pin trong 1.118 lượt hồi quy và 200 ca độc lập.
- Bổ sung dòng thời gian chuyển việc, bảng hoàn thành từng phần, biểu đồ bốn chính sách, notebook và cây thuật toán. 353 kiểm thử cũ và 12 kiểm thử 5AA đều đạt.

[Dashboard 5AA](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5aa#handoff) · [Giải phẫu](GIAI_PHAU.md#tang-5aa) · [Tái lập](ARCHITECTURE.md#tai-lap-5aa) · [Dữ liệu độc lập](results/p5aa_holdout.csv)

## 18-12-2026 · 5AB · Chuyển việc theo lợi ích ròng

- Học tiếp ba mạng Double-DQN qua 128 ca, chọn mốc 64, mở rộng mạng phân công lên 180 biến. Thử 12 cấu hình, so với mạng đóng băng và thử tắt điều kiện lợi ích dương cùng điểm cộng trực tiếp.
- Xử lý hai tình huống mất đường về sau fill ở 290074 và 550047. Lưu đợt thử đầu và chạy lại 200 ca sau khi bổ sung kiểm tra lối hẹp. Kiểm tra độc lập trên 100 seed mới × hai chế độ. Bản cuối không có xe cháy hay cạn pin trong 1.118 lượt hồi quy, 200 lượt thử lại và 200 lượt độc lập.
- So với 5AA trên bộ độc lập, 5AB tiết kiệm 250 mana nhưng giảm 97 điểm giao, giảm ba kiện fill, tăng hai chuyến tay không. Chưa vượt 5O về giao và 5S về fill. Chuyển thành công 56/76 lượt. 210 lần đổi đường né người, không có va chạm hay đổi chỗ trực diện.
- Thêm phân tích từng khoản chi phí, nút xem đề nghị bị loại, biểu đồ theo khoảng cách lửa, notebook và cây thuật toán. 365 kiểm thử cũ và 17 kiểm thử 5AB đều đạt. Kiểm tra phát, dừng, đổi phiên bản và điều hướng trên Chrome ở hai cỡ màn hình.

[Dashboard 5AB](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5ab#handoff) · [Giải phẫu](GIAI_PHAU.md#tang-5ab) · [Tái lập](ARCHITECTURE.md#tai-lap-5ab) · [Dữ liệu độc lập](results/p5ab_holdout.csv)

## 18-12-2026 · 5AC, lửa dây chuyền và xuất xe

Thêm kích hoạt Manhattan 1 → 2, giữ chỗ khi tăng tốc 1,5×, tính mana từng lần xoay và phát lại hai bước. Huấn luyện tiếp ba mạng từ 5AB trên 128 tập. Hai lượt thử phát hiện xe cháy và cạn pin khi lửa cắt hành lang sát biên. Siết điều kiện đi sâu, kiểm tra lại 600 ca hồi quy rồi đánh giá 200 ca mới với năm người và lửa cách cửa 13–18 ô.

So với 5AB, 5AC giảm 12 chuyến rỗng, giảm 345,5 mana, thêm 4 kiện fill và giảm 189 điểm giao. Không ghi nhận cháy, cạn pin hoặc va chạm trong 200 ca cuối. Chưa vượt 5O về giao và 5S về fill. Đã bổ sung [mô phỏng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5ac#cascade), [đối chiếu](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-5ac), [hướng dẫn](ARCHITECTURE.md#tai-lap-5ac) và [báo cáo 14 trang](docs/bao-cao-5ac.pdf).

## 18-12-2026 · 5AC đợt hai

Đổi cách chấm điểm xuất xe và chuyển việc, giữ đơn khi người sắp vào ô thao tác. Sau sự cố ở ca 660018, theo dõi biên lửa sáu nhịp trước khi cho qua lối hẹp. Bản 5AC.2 dùng ba mạng 5AC, không huấn luyện thêm. Kiểm tra lại 920 lượt đã biết và so sánh trên [1.000 lượt mới](results/p5ac_cadence_test.csv). Bản mới hơn 5S 4 kiện fill, thấp hơn 5O 1.463 điểm giao. So với 5AB, giảm 25 chuyến tay không và 559,5 mana. Tập mới không ghi nhận xe 5AC.2 cháy, cạn pin hay va chạm. Bổ sung [phát song song](https://kieuducthien-art.github.io/COSH/cadence.html), [biểu đồ](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-nhip) và phụ lục trang 15–16.

## 18-12-2026 · 5AC đợt ba

Điều phối theo chi phí cả chuyến, trừ phần lợi ích mất đi nếu xe khác cần cùng kệ. Giữ ba mạng 5AC. Ca 690058 cho thấy rủi ro nhận đơn xa sau báo hết hàng. [Lần thử 700000–700099](results/p5ac_packing_pilot.csv) mất một xe ở 700069 do quay lại ô cũ khi đi vòng. Bản sửa ngắt bước tăng tốc trong đoạn đó và chặn đơn sâu qua hai trục lửa sau lỗi 640028. Kiểm tra [1.320 lượt hồi quy](results/p5ac_packing_check.csv) trước khi so sánh trên [1.000 lượt mới](results/p5ac_packing_test.csv).

5AC.3 vượt 5AB 179 điểm giao, tiết kiệm 1.420 mana và giảm hai chuyến tay không. Khi chỉ lấy, hai bản cùng giao 3.306 điểm nhưng 5AC.3 có thêm sáu chuyến rỗng. Khi lấy và fill, 5AC.3 tăng 179 điểm giao, giảm tám chuyến rỗng và ít hơn hai kiện fill. So với 5AC.2 trên cùng bộ, 5AC.3 thêm 166 điểm giao và tám kiện fill, dùng thêm 226 mana và chín chuyến rỗng. Không ghi nhận xe 5AC.3 cháy, cạn pin hoặc va chạm. Chưa vượt 5O về giao và 5S về fill. Xem [chuyển việc thành công](https://kieuducthien-art.github.io/COSH/cadence.html?version=3&seed=710006&tick=17), [chuyển việc thất bại](https://kieuducthien-art.github.io/COSH/cadence.html?version=3&seed=710001&tick=9) và [phụ lục trang 17–19](docs/bao-cao-5ac.pdf).

## 18-12-2026 · 5AC.4 · Xuất xe và chuyển việc giữa ba xe

Học tiếp ba mạng, tăng số đầu vào phân công từ 188 lên 196. Xét chi phí cơ hội, giữ chỗ ở cửa và bỏ điểm lấy thêm khi lối về bị thu hẹp. Trong huấn luyện có 1 xe cháy. [Đợt thử](results/p5ac_group_pilot.csv) ghi nhận hai xe cháy ở 730060 và 730100. Khi kiểm tra lại, ca 630068 cho thấy nguy cơ đi vòng qua đám cháy để lấy món thứ ba. Bổ sung dự phòng qua lối đông và kiểm tra riêng xe đã có hàng. Đưa cả 200 kịch bản thử vào hồi quy trước khi đánh giá trên [200 kịch bản mới](results/p5ac_group_test.csv).

So với 5AB, giá trị giao tăng 2.646 điểm, fill tăng 21 kiện, số chuyến tay không giảm 18 và tiêu hao giảm 1.033 mana. Giá trị giao thấp hơn 5O 3.935 điểm và số kiện fill bằng 5S (546 kiện). Bảng dưới lấy số liệu 5AC.4 trừ 5AB, mỗi chế độ có 200 cặp.

| Chế độ | Δ giao | Δ fill | Δ tay không | Δ mana | Δ điểm tổng |
|---|---:|---:|---:|---:|---:|
| Chỉ lấy | 982 | 0 | -2 | -916 | 1.873,6 |
| Lấy + fill | 1.664 | 21 | -16 | -117 | 3.895,7 |

[Đối chứng thêm 400 lượt](results/p5ac_group_ablation.csv) cho thấy khi giữ cách điều phối và thay ba mạng cũ bằng mạng học tiếp, giá trị giao giảm 293 điểm, fill giảm 16 kiện, số chuyến rỗng tăng 1 và tiêu hao giảm 1.221 mana. [Lịch sử chuyển việc](results/p5ac_group_events.csv) ghi nhận 82 lần giao được hàng trên 92 lần chuyển. So sánh [chuyển thành công](https://kieuducthien-art.github.io/COSH/cadence.html?version=4&seed=740001&tick=6) với [chuyển không giao được hàng](https://kieuducthien-art.github.io/COSH/cadence.html?version=4&seed=740014&tick=12). [Báo cáo trang 20–23](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=20) kèm [ước lượng ghép cặp](results/p5ac_group_paired.csv).

Kiểm thử đạt 399 bài ngoài nhóm điều phối và 33 bài trong nhóm. Đã đối chiếu từng cặp phát lại với CSV và kiểm tra trên Chrome ở chiều rộng 1.280 và 390 px.

## 18-12-2026 · 5AC.5 · Đường về cho chuyến ngắn

Thử bỏ chờ ở cửa, tăng ưu tiên nhóm đơn, điều chỉnh thời điểm xuất xe và giảm xoay khi gặp người. Phương án giảm xoay cả hai chặng gây chậm giao. Cấu hình giữ lại dùng [kiểm tra đường về](src/planners/rl_dqn/short_route.py) cho mục tiêu cách cửa tối đa 15 bước. Khi chỉ lấy, dùng lại ba trọng số 5AC với giá mana 0,78 tại cửa và 0,46 trên sàn. Chế độ hỗn hợp giữ trọng số 5AC.4.

[2.320 lượt mỗi chính sách](results/p5ac_short_pooled.csv) gồm 240 lượt chọn cấu hình và 2.080 lượt hồi quy khác. 5AC.5 đạt 129.413,7 điểm tổng. So với 5AC.4 trên cùng bộ, giao tăng 2.817 điểm và fill tăng tám kiện. Riêng nhóm 18 ô, giá trị giao tăng 651 điểm, vượt 5AB 146 điểm, còn kém 5O 6.938 điểm. Trong toàn bộ bộ thử, 5AC.5 dùng thêm 4.635 mana và 12 chuyến rỗng so với 5AC.4. So với 5AB, giảm 5.078,5 mana và 97 chuyến rỗng. Chưa vượt 5O về giao và 5S về fill.

[Sổ 553 lần chuyển](results/p5ac_short_events.csv) có 499 lần giao thành công, tổng 15.778 điểm đã nằm trong doanh số. Kiểm tra 2.196 lần đổi hướng tránh người, không ghi nhận xung đột, xe cháy hoặc cạn pin. Pin thấp nhất còn 112/200. [Phụ lục trang 24–25](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=24) dùng dữ liệu hồi quy. [Đánh giá độc lập 5AC.4](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-nhom) giữ riêng.

## 18-12-2026 · 5AC.6 · Đường thoát và giá chuyển việc

Xét thời điểm đi qua hành lang khi xuất xe, so chi phí đi vòng của xe đang giữ đơn dự kiến và xe nhận. Giữ mạng Double-DQN 5AC khi chỉ lấy và 5AC.4 khi lấy + fill. Đã sửa hai sự cố ở [bộ 750000–750199](results/p5ac_crossing_pilot.csv) và ba sự cố trong [bộ 760000–760199](results/p5ac_crossing_guards.csv). Các thay đổi gồm tránh vùng bùng khi đi nhận việc ở phía cửa, tránh dồn xe vào lối hẹp, dự phòng thời gian qua mép trên và tránh nâng ở lối dễ bị cô lập. Trên hai bộ này sau sửa có 800 lượt, không còn xe cháy, cạn pin hoặc xung đột.

[Hồi quy 2.320 lượt](results/p5ac_crossing_check.csv) ghi nhận 79.067 điểm giao, 3.000 kiện fill, 470 chuyến rỗng và 144.638 mana. Không ghi nhận xe cháy, xe cạn pin hay va chạm. Đợt [độc lập 770000–770199](results/p5ac_crossing_test.csv) có 2.000 lượt của năm bản. Riêng 5AC.6 đạt 14.839 điểm giao, 501 kiện fill, 80 chuyến rỗng và 25.256 mana, không ghi nhận sự cố. Điểm tổng tăng 4.138,3 so với 5AB nhưng giảm 891,25 so với 5AC.5. Chưa đạt mốc giao 5O và fill 5S. Khoảng tin cậy 95% của mức thay đổi số chuyến rỗng so với 5AB vẫn chứa 0.

[Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-loi-ve) lọc theo đợt, chế độ và khoảng cách, mở phát lại đồng bộ từng cặp. [Báo cáo](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=26) phân tích kết quả và năm sự cố trong giai đoạn phát triển ở trang 26–30. Kiểm tra 438 bài cũ và 18 bài mới. Đã chạy lại 57 bài liên quan, kiểm tra 42 tổ hợp bộ lọc mới cùng 63 tổ hợp của 5AC.5 trong Chrome.

## 18-12-2026 · 5AC.7 · Thời gian qua lối hẹp

- Giữ trọng số đã học. Thử nghiệm cho thấy xe nhận thêm việc sau khi mất hàng hoặc khi đã gần đầy giỏ có thể đi xuyên vùng sắp bị chặn. Giới hạn việc đi sâu và kiểm tra lại hành trình ở chặng cuối. Bổ sung kiểm thử chín kho có xe cháy trong quá trình thử.
- [3.520 lượt hồi quy](results/p5ac_window_check.csv) không ghi nhận sự cố. Trong 2.720 lượt đủ đối chứng, so với 5AC.6 tăng 3.836 điểm giao và 80 kiện fill, thêm 13 chuyến rỗng và 5.892 mana. 800 lượt còn lại chỉ dùng kiểm tra sự cố.
- [200 kho độc lập](results/p5ac_window_test.csv), 2.000 lượt cho năm bản. Chênh lệch của 5AC.7 so với 5AB là +2.208 điểm giao, +13 kiện fill, -33 chuyến rỗng và -2.426,5 mana. So với 5O, giá trị giao chênh -3.077 điểm. So với 5S, fill chênh -5 kiện.
- Thêm lọc theo khoảng cách và chế độ trên dashboard, phát lại 5AB và 5AC.7 đồng bộ và cập nhật báo cáo ở trang 1 và 31–33.
- 456 kiểm thử hiện có và 14 kiểm thử mới đều đạt. Chrome đã kiểm tra 42 tổ hợp bộ lọc, liên kết theo mã kho, phát, dừng, bước tiếp, cảm biến, tăng tốc và hiển thị trên màn hình hẹp.

## 18-12-2026 · 5AC.8 · Ước lượng giá trị đơn ở lối hẹp

- [Huấn luyện](results/p5ac_lane_training.csv) từ trọng số 5AC.4 trong 384 lượt. [Xác thực](results/p5ac_lane_validation.csv) ba mốc trên cùng 48 kho. Mốc 384 có tổng điểm trung bình cao nhất. Khi triển khai, xe kiểm tra nguy cơ lửa cắt lối về trước lúc nhận việc và hạn chế đi sâu khi đã có hàng.
- [3.920 lượt hồi quy](results/p5ac_lane_check.csv) không ghi nhận xe cháy, cạn pin hoặc xung đột. Trong đó 3.120 lượt đủ đối chứng. 5AC.8 giao 113.634 điểm, thấp hơn 5O 25.455 điểm và fill 4.197 kiện, hơn 5S 9 kiện.
- [200 kho độc lập](results/p5ac_lane_test.csv) có 2.000 lượt so sánh và [400 lượt đối chứng trước học](results/p5ac_lane_frozen.csv). Chênh lệch của 5AC.8 so với 5AB là +1.359 điểm giao, +15 kiện fill, -9 chuyến rỗng và -1.460,5 mana. So với 5O, giá trị giao chênh -5.047 điểm. So với 5S, fill chênh +9 kiện. So với 5AC.7, giao thêm 362 điểm và fill thêm 12 kiện, tăng 14 chuyến rỗng và 1.270 mana.
- Khi giữ nguyên quy tắc và chỉ đổi trọng số, giá trị giao tăng 276 điểm, mana tăng 36. Lấy mẫu lại 5.000 lần theo kho, khoảng 95% cho phần giao tăng thêm do đổi trọng số là 0,54–2,41 điểm mỗi kho. Số kiện fill và số chuyến rỗng giữ nguyên.
- Thêm dashboard theo chế độ và khoảng cách lửa, phát lại 5AB và 5AC.8 đồng bộ cho 200 kho, bổ sung trang 34–37 và cập nhật trang tổng quan báo cáo. [Hướng dẫn tái lập](ARCHITECTURE.md#lane-5ac).

## 19-12-2026 · 5AC.9 · Kiểm tra thời gian qua lối hẹp

- Giữ trọng số Double-DQN, thêm kiểm tra hai hành lang biên, thời gian đi qua vùng kệ có thể bùng cháy, giá trị dự kiến của các đơn sau fill và chi phí phát sinh do chuyến đơn.
- Lần đầu trên các nhóm [810000](results/p5ac_boundary_pilot.csv), [820000](results/p5ac_boundary_blind.csv) và [830000](results/p5ac_boundary_external.csv) lần lượt có 1, 5 và 3 xe cháy. Giữ lại các kết quả này. Sửa cách rẽ về phía cửa, kiểm tra trước khi xuất xe và hạn chế đổi việc sau khi mất hàng.
- Chạy lại 5.920 lượt 5AC.9 trên 2.960 kho, gồm 400 kho chỉ kiểm tra sự cố. Không có xe cháy, cạn pin, xung đột hay chuyến mắc kẹt. Trên 5.120 lượt đủ đối chứng, xe nhận giao thành công 1.021/1.157 lượt chuyển, đóng góp 32.641 điểm, đã tính vào tổng giao. Xe đổi hướng tránh người 3.314 lần. Pin thấp nhất còn 96/200.
- 5AC.9 đạt 193.135 điểm giao, thiếu 40.830 so với 5O. Fill 6.849 kiện, cao hơn 5S 17 kiện. So với 5AB, giảm 177 chuyến tay không và 8.661 mana. Riêng 200 kho cuối sau sửa, fill thấp hơn 5S 11 kiện.
- Thêm bộ lọc 5AC.9, bản phát lại đồng bộ 200 kho và đối chiếu trước, sau ở kho 810136. Cập nhật trang đầu và trang 38–41 của báo cáo. [Cách chạy lại](ARCHITECTURE.md#boundary-5ac).

## 19-12-2026 · 5AC.10 · Kiểm tra đường về sau ghép đơn

- Huấn luyện ba mạng Double-DQN 384 tập, bổ sung 12 đặc trưng cho mạng phân công. Kiểm định lặp lại trên cùng 48 kho. Thêm giới hạn thời gian hoàn thành chuyến sau sự cố ở kho 851025.
- Giữ [lần thử đầu trên 2.960 kho](results/p5ac_escape_pilot.csv) với 10 xe cháy. Hai biến thể giới hạn chặng tiếp theo thử trong quá trình điều chỉnh lần lượt đạt 174.916 và 193.382 điểm giao trên 2.560 kho có đối chứng. Bản đầu giảm fill còn 6.531. Bản sau còn một xe cháy. Không dùng hai biến thể đó khi triển khai.
- Bộ chọn dùng vị trí lửa, kệ dễ cháy và số đơn fill trong 13 ô. Ở [lần đầu trên 200 kho mới](results/p5ac_escape_external.csv), hai xe bị kẹt tại 840116 và 840150. Bổ sung điều kiện gần lửa ở lối trên, chạy lại toàn bộ 200 kho và tính lại 188 lượt bị thay đổi ở tập trước. Giữ nguyên các lượt có cùng chính sách. [Quy trình tái lập toàn bộ](ARCHITECTURE.md#escape-5ac).
- Trên 5.520 lượt sau sửa có đủ đối chứng, xe giao thành công 1.193/1.350 lượt chuyển, đóng góp 37.666 điểm trong tổng giao. Có 3.628 lần đổi hướng tránh người, pin thấp nhất 99/200. So với 5AC.9, tăng 8.794 điểm giao và một kiện fill, giảm 22 chuyến tay không, tăng 6.960 mana. Khoảng thiếu giao so với 5O là 35.426 điểm.
- 503 kiểm thử cũ và 17 kiểm thử mới đạt. Kiểm tra 105 tổ hợp bộ lọc, phát, dừng, chuyển đơn, cảm biến và tăng tốc trên trình duyệt. Cập nhật trang đầu và trang 42–47 trong báo cáo.

## 19-12-2026 · 5AC.11 · Kiểm tra lối về khi ghép đơn

- Giữ nguyên trọng số 5AC.10 và phần lấy + fill. Đổi cách tính giá cho chặng ghép và dùng quy hoạch động trên các lớp BFS để ước lượng thời điểm rời kệ. [Mã và quy trình tái lập](ARCHITECTURE.md#slack-5ac).
- Trước sửa, 760141 đổi sang đơn xa khi kệ hết hàng, 760169 và 870115 mắc kẹt gần cụm kệ bùng cháy. Giữ cả [3.160 kho cũ](results/p5ac_slack_pick.csv) và [200 kho mới](results/p5ac_slack_external.csv) lần đầu. Trong 200 kho mới, đội dùng nhiều hơn 5AB 984,5 mana và giao ít hơn 5O 3.608 điểm.
- Sau sửa, bộ chọn giữ 5AC.10 ở 1.061/3.360 ca chỉ lấy khi kệ gần lửa và một mép kho dễ bị chặn. Tại 2.760 kho cũ, so với 5AC.10, tăng 2.156 điểm giao, giảm 84 lượt về rỗng, giảm 775 mana. Pin thấp nhất còn 45 ở kho 820029.
- Gộp 2.960 kho sau sửa, 1.268/1.430 lần chuyển giao thành công với 40.231 điểm đã tính trong 236.083 điểm giao. Còn thiếu 37.009 điểm so với 5O, vượt 5S 65 kiện fill. Ở riêng 200 kho chạy lại, mức tiêu hao vẫn cao hơn 5AB 827,5 mana. Phụ lục mới ở trang 48–51.

## 19-12-2026 · 5AC.12 · Tính chi phí ghép đơn và bảo vệ đường về sát mép phải

- Học tiếp ba mạng Double-DQN trong 384 tập. Mạng phân công tăng từ 220 lên 232 đầu vào. Đánh giá ba mốc, mỗi mốc 96 lượt. Lưu [kết quả kiểm định](results/p5ac_balance_validation.csv) và [các bước tái lập](ARCHITECTURE.md#balance-5ac).
- Trong 6.720 lượt kiểm tra trên kho cũ, thử chọn ô ít nguy hiểm nhất mỗi nhịp làm 30 xe cháy. Sau khi bỏ quy tắc này, một xe vẫn cháy ở kho 750182. Dùng bản đồ và báo động ban đầu để giữ chính sách cũ ở lối dễ bị chặn. Trong 5.920 lượt có đủ đối chứng, 4.099 lượt dùng lại 5AC.11.
- Ở kho 890096, xe nhận thêm đơn, quay lại đúng vùng nổ ở nhịp 28. Chặn đơn kéo dài đường về qua cụm kệ sát mép phải. Giữ [bảng trước sửa](results/p5ac_balance_external.csv), [sau sửa](results/p5ac_balance_recheck.csv) và [phát lại hai bên](https://kieuducthien-art.github.io/COSH/cadence.html?version=edge). Sửa lỗi trùng biến trong chương trình chạy đối chứng, kiểm thử lại hai nhánh và chạy lại cả hai nhóm 120 kho.
- Bản cuối không có xe cháy hoặc cạn pin trong 6.720 lượt cũ, 240 lượt chạy lại và 240 lượt độc lập cuối. Trên 2.960 kho có đủ đối chứng, 1.333/1.500 lượt chuyển thành công, đóng góp 42.759 trong 236.416 điểm giao. Tránh người 3.886 lần, pin thấp nhất 45/200. So với 5AB, giảm 312 chuyến tay không và 1.506,5 mana. Vẫn thiếu 36.676 điểm giao so với 5O. Vượt 5S 50 kiện fill ở kho cũ nhưng kém 6 kiện ở 120 kho độc lập cuối.
- 530 kiểm thử trước và 21 kiểm thử mới đạt. Chrome kiểm tra 147 tổ hợp bộ lọc, liên kết đến ca phát lại, phát, dừng, cảm biến, chuyển giao, tăng tốc và nổ liên hoàn. Cập nhật tổng quan và trang 52–56 của báo cáo.

## 19-12-2026 · 5AC.13 · Dự báo xuất xe và nhường đường

- Giữ các mạng 5AC.12, so sánh ba phương án trên hai diễn biến giả lập. Trên 240 kho phát triển, luôn chọn ghép mở rộng vượt 5O 280 điểm giao và vượt 5S 25 kiện fill nhưng mất ba xe, tiêu tốn hơn 5AB 2.839,5 mana. Loại phương án này làm mặc định.
- [Kho 892009](https://kieuducthien-art.github.io/COSH/cadence.html?version=convoy) cho thấy đổi tầng kệ vẫn khiến xe mất đường về. Thêm dự phòng nhường đường. Sau hai sự cố ở 893064 và 894086, giới hạn chuyến qua góc gần kệ dễ cháy. Giữ lại kết quả ban đầu và chạy lại 118 lượt bị ảnh hưởng ở 600 kho đã biết.
- [Nhóm cuối](results/p5ac_horizon_holdout.csv) gồm 120 kho độc lập, 240 lượt mỗi bản. 5AC.13 giao 9.455 điểm, fill 291 kiện, có 38 chuyến tay không và dùng 14.924 mana. So với 5AC.12, tiết kiệm 514 mana và giảm 5 chuyến rỗng nhưng giảm 138 điểm giao và 1 fill. Chưa vượt 5O về giao hay 5S về fill.
- [Sổ sau sửa](results/p5ac_horizon_release.csv) gồm 1.440 lượt trên cả 720 kho. 2.589/2.589 chuyến về cửa, 320/362 lần chuyển việc thành công, 819 lần đổi hướng tránh người, không ghi nhận xe cháy, cạn pin hoặc xung đột. 600 kho đã dùng để điều chỉnh không được tính vào đánh giá độc lập.
- [Cách tái lập](ARCHITECTURE.md#horizon-5ac) và [báo cáo trang 57–60](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=57) phân biệt các lần đo, chi phí tính toán và mana. Có thể phát lại theo kho ở hai nhóm 892 và 895.
- Đạt 565 kiểm thử Python, gồm 530 kiểm thử cũ, 21 của 5AC.12 và 14 của 5AC.13. Đối chiếu 960 kết quả phát lại với CSV, kiểm tra 252 tổ hợp bộ lọc trong Chrome và 60 trang PDF. Giới hạn nút phát lại theo đúng nhóm để tránh mở nhầm phiên bản sau sửa.

## 19-12-2026 · 5AC.14 · Học giờ qua giao điểm và né hai người trên lối về

- Huấn luyện 384 tập với mạng phân công 244 đầu vào. Mốc 256 đứng đầu ba lần kiểm định. Trên 240 kho phát triển, giữ cùng luật ban đầu, sau học giảm 551 mana và 7 chuyến rỗng nhưng giao ít hơn 364 điểm và giảm 3 kiện fill. Cả trước và sau học đều mất hai xe. [Quy trình tái lập](ARCHITECTURE.md#passage-5ac).
- Sau khi thay luật điều phối, có sáu xe cháy ở 892009, 893029, 893064, 894031 và 894108. Giới hạn thời điểm qua giao điểm, thu hẹp điều kiện nhường vào lối ngang, kiểm tra xe khác cùng hành lang. [So sánh trước và sau](https://kieuducthien-art.github.io/COSH/cadence.html?version=aisle).
- Chạy lại cả 720 kho đã biết. 2.695/2.695 chuyến về cửa. Giao 54.504 điểm, 1.934 kiện fill, 239 chuyến rỗng, 96.079 mana. So với 5S, hơn 2 fill. So với 5O, còn thiếu 10.502 điểm giao. So với 5AB, giảm 79 chuyến tay không và 4.655 mana.
- [120 kho độc lập](results/p5ac_passage_fresh.csv) ghi nhận 8.009 điểm giao, 286 fill, 58 chuyến tay không, 14.934 mana. Cả 425 chuyến về cửa, tránh người 160 lần, không cháy, cạn pin hoặc xung đột. 5AC.13 mất hai xe tại 903034. 5AC.14 giao thêm 326 điểm khi chỉ lấy, giảm 493 điểm khi lấy + fill so với 5AC.13. Trên nhóm này 5AC.14 còn kém 5O 1.693 điểm giao, kém 5S 5 fill và bằng 5AB về chuyến rỗng.
- Xuất [báo cáo trang 61–64](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=61), biểu đồ và [phát lại từng kho](https://kieuducthien-art.github.io/COSH/cadence.html?version=14). Kiểm tra 147 tổ hợp bộ lọc và năm cảnh sự cố trong Chrome.
- Đạt 579 kiểm thử Python, gồm 14 kiểm thử mới. Đối chiếu 500 kết quả phát lại với CSV. Nhóm lửa cách cửa 16–18 ô chiếm 1.609 trong 1.693 điểm giao còn thiếu trên 120 kho độc lập.

## 19-12-2026 · 5AC.15 · Thời gian còn lại ở từng ô và cửa kho

- Huấn luyện tiếp ba mạng Double-DQN trong 384 tập. Trên 240 kho phát triển, cùng luật, sau học tăng 6 fill nhưng giảm 16 điểm giao, tăng 7 chuyến rỗng và 366 mana.
- Kho kiểm định 912009 mất một xe ở nhịp 31 sau khi ba kệ bùng ở nhịp 16. Bổ sung hạn qua cột kệ gần cửa. Chạy lại 48 kho, 189/189 chuyến trở về, giảm một fill. Giữ kết quả trước sửa trong tệp kiểm định.
- Trên 840 kho đã biết sau sửa, 3.139/3.139 chuyến về cửa. Đội giao 62.251 điểm, fill 2.232 kiện, dùng 111.768 mana và có 307 chuyến rỗng. Không ghi nhận cháy, cạn pin hoặc xung đột.
- [120 kho độc lập](results/p5ac_window_fresh.csv) có 463/463 chuyến về cửa, 9.187 điểm giao, 333 fill, 39 chuyến rỗng, 16.906 mana. So với 5AB, tăng 1.045 điểm giao, giảm 23 chuyến rỗng và 201,5 mana. Vượt 5S 17 fill. Thiếu 2.133 điểm so với 5O, trong đó 1.884 điểm thuộc nhóm 16–18 ô.
- [Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-cua-kho) · [Phát lại](https://kieuducthien-art.github.io/COSH/cadence.html?version=15) · [Báo cáo, trang 65–68](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=65). Kiểm tra 105 tổ hợp bộ lọc và đối chiếu 480 kết quả phát lại với CSV.
- Đạt 593 kiểm thử Python, gồm 579 kiểm thử cũ và 14 kiểm thử mới. Nhóm lửa cách cửa 16–18 ô hụt 437 điểm ở 18 lượt không xuất xe và 1.447 điểm ở 102 lượt có xuất xe.

## 19-12-2026 · 5AC.16 · Kiểm tra lối phía đông khi ghép đơn

- Giữ trọng số Double-DQN của đợt 15. Đổi cách xét lối về, chấm chuyến riêng và chuyển giao theo chi phí tăng thêm.
- [Bản thử](results/p5ac_east_pilot.csv) ghi nhận bốn lượt cháy ở ba kho 892071, 894031, 894108. Bộ chọn lối dùng hình học lúc báo động. Trên 960 kho ban đầu, bản lọc theo vị trí kệ đạt 77.231 điểm giao, 2.575 fill, 348 chuyến rỗng, 133.796 mana. Không ghi nhận cháy, cạn pin hay va chạm. Giao hơn 5AC.15 5.793 điểm, còn kém 5O 8.797 điểm.
- Ở [kho 923022](https://kieuducthien-art.github.io/COSH/cadence.html?version=narrow&tick=6), một xe mất lối về sau khi đổi đơn. Giới hạn chung làm hai xe cháy ở 820152 và 894013. Bộ lọc tiếp theo xét thêm vị trí cụm kệ. [Chạy lại 1.200 kho](results/p5ac_east_limited.csv) ghi nhận 4.543/4.543 chuyến về cửa, không cháy, cạn pin hoặc xung đột.
- Thêm kiểm tra trước khi nhận đơn ở lối hẹp, nối chuyến đi sâu hoặc khi mặt kệ nằm trong vùng bùng cháy. [Bản cuối trên 1.440 kho đã biết](results/p5ac_east_release.csv) giao 105.350 điểm, fill 3.853 kiện, 480 chuyến rỗng và 191.535 mana. Cả 5.306 chuyến về cửa, pin thấp nhất 109/200. Có 1.805 lần đổi hướng tránh người, 636/727 lượt chuyển giao hoàn tất. So với 5AC.15, giảm 5 lượt cháy, 34 chuyến rỗng và 1.772,5 mana, giao ít hơn 484 điểm và fill ít hơn 29 kiện.
- [120 kho độc lập](results/p5ac_east_fresh.csv). 5AC.16 giao 9.156 điểm, fill 306 kiện, tổng 13.715,9 điểm. So với 5AB, tăng 1.632 điểm giao, giảm 6 chuyến rỗng và 15,5 mana. Cả 436 chuyến về cửa, không ghi nhận cháy, cạn pin hoặc xung đột. Đội hoàn tất 56/62 lần chuyển giao. Còn kém 5O 2.382 điểm giao và 5S 6 kiện fill. Khoảng tin cậy 95% của chênh lệch tổng điểm với 5AB là +10,48 đến +33,24 điểm mỗi kho. Khoảng của chênh lệch mana và số chuyến rỗng vẫn chứa 0.
- [Dashboard](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-loi-dong) · [Phát lại](https://kieuducthien-art.github.io/COSH/cadence.html?version=16) · [Báo cáo, trang 69–73](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=69).
- Đạt 593 kiểm thử hồi quy và 29 kiểm thử 5AC.16. Đã kiểm tra 294 tổ hợp bộ lọc, 480 kết quả phát lại đối chiếu với CSV, nút phát và dừng, hiển thị điện thoại và bản PDF 73 trang.

## 19-12-2026 · 5AC.17 · Ghép đơn theo chi phí cả hành trình

- Học tiếp ba mạng Double-DQN trong 384 tập. Ở 240 kho phát triển, sau học tăng 32 điểm giao, giảm 7 fill, tăng một chuyến rỗng và giảm 242 mana so với cùng kiến trúc trước học. Cận trên của bộ chọn bốn chính sách là 21.857 điểm, thấp hơn yêu cầu 22.558.
- Giữ lại tám sự cố khi chạy mạng mới trên 1.320 kho hồi quy. Trong nhóm hiệu chỉnh 973000–973119, cả hai bản gặp cháy ở 973045 và 973094. Thêm kiểm tra đơn mới gần cụm kệ phía đông rồi chạy lại 192 ca chỉ lấy. Trong 1.680 kho đã biết, 6.159 chuyến về cửa, không cháy hay cạn pin.
- Sửa trạng thái xe hết khả năng đi tiếp ngoài cửa khi có yêu cầu sạc. Ở 983011, một xe 5O dừng ở 0,5 mana. Giữ nguyên kho và phân biệt số xe dừng với số lần chạm 0.
- Trên 120 kho độc lập, 5AC.17 đạt 8.624 điểm giao, 325 fill, 35 chuyến rỗng và 15.423 mana. Chênh lệch với 5AC.16 là +43 điểm giao, −2 fill, −2 chuyến rỗng và −102 mana. Còn kém 5O 2.497 điểm và 5S 7 fill. Cả 439 chuyến về cửa, không cháy, không cạn pin và không xung đột.
- Mở rộng dashboard và trình phát đồng bộ 1.200 lượt của năm chính sách. Báo cáo 78 trang, phụ lục 60–64. Kiểm tra 147 tổ hợp bộ lọc và đổi đối chứng ở cùng nhịp trên Chrome.
- Đã chạy lại 641 kiểm thử Python trong sáu nhóm tệp độc lập, tất cả đều đạt. Đã đối chiếu năm phương án theo từng kho và từng chế độ với CSV.

## 19-12-2026 · 5AC.18 · Chọn xe theo chi phí nhận thêm hàng

- Học tiếp Double-DQN qua 512 tập. Trên 240 kho phát triển, so với trước học, bản sau học giảm 205 điểm giao, tăng 6 fill, tăng 2 chuyến tay không và tốn thêm 144 mana. Giữ trọng số sau học và bật dự báo chi phí xe khác giúp tăng 13 điểm giao, tăng 3 fill và tiết kiệm 249 mana, đổi lại tăng 2 chuyến rỗng.
- Phân tích ba sự cố ở 903034, 973045 và 992063. Giới hạn lệnh xuất sau khi kệ bùng cháy và kiểm tra thời điểm xe có hàng đi qua lối phía đông. Cả 6.816 chuyến trên 1.800 kho đã biết về cửa, pin thấp nhất còn 104 mana.
- Trên 120 kho độc lập, 5AC.18 đạt 10.191 điểm giao, 338 fill, 37 chuyến rỗng và 16.866 mana. Cả 479 chuyến về cửa, không cháy, cạn pin hay xung đột. Hoàn tất 44/56 lần chuyển việc. So với 5AC.17, 624 trong 625 điểm giao tăng thêm đến từ chế độ chỉ lấy.
- So với 5AB, tổng điểm tăng 4.465,7 nhưng mana tăng 623. Vượt 5S 10 kiện fill, kém 5O 1.464 điểm giao. Cần xem lại quyết định giữ xe ở cửa khi lửa cách 18 ô và chi phí đi fill ở 14 ô.
- Báo cáo 83 trang, phụ lục 65–69. Đối chiếu dữ liệu phát lại với CSV và kiểm tra 168 tổ hợp bộ lọc trên Chrome. 654 kiểm thử Python đạt.

## 19-12-2026 · 5AC.19 · Dự báo tay không khi xuất xe đi fill

- Sửa bộ ghi dữ liệu học để không tính xe đứng nhường tại ô cửa là đã rời kho. Khớp bộ đếm từng ca của 5AC.18. Có 4.514 chuyến học, 901 chuyến xác thực. Brier 0,0615 so với 0,0900 nếu luôn dùng tỷ lệ chung.
- Thử ba cách lọc trên 240 kho phát triển. Khi chỉ lọc ca có fill, tăng 68 điểm giao, giảm 6 kiện fill, 27 chuyến rỗng và 630 mana so với 5AC.18 trước khi sửa lối về.
- Kho 933067, xe đổi sang đơn phía tây rồi cháy ở hàng 0 vào nhịp 25. Giữ bộ điều phối cũ khi cả hai hành lang đều hẹp. Trên 1.920 kho đã biết, 7.122 chuyến về cửa, tăng 178 điểm giao và 7 fill, giảm 180 chuyến rỗng và 2.218 mana so với 5AC.18.
- Trên 120 kho mới, 5AC.19 đạt 8.388 điểm giao, 313 kiện fill, 30 chuyến rỗng, 15.211 mana. Cả 427 chuyến về cửa, 0 xe cháy, cạn pin hoặc xung đột. Tiết kiệm 848 mana so với 5AB. Còn kém 5O 1.926 điểm và 5S 2 kiện. Riêng nhóm 16 ô kém 844 điểm và 13 kiện.
- Báo cáo 87 trang, phụ lục 70–73. Kiểm tra 661 bài Python, 1.200 lượt phát lại và 21 tổ hợp bộ lọc 5AC.19 trên Chrome.

## 19-12-2026 · 5AC.20 · Ghép đơn khi xuất xe và giữ lối qua làn người đi bộ

- Huấn luyện lại ba mạng Double-DQN trong 512 tập. Một xe cháy khi thăm dò. Trên 240 kho phát triển, so với trước học, tăng 276 điểm giao, giảm 13 fill và 194 mana, tăng 1 chuyến rỗng. Giữ mạng sạc cũ cho ca có fill.
- Hai sự cố 894013 và 933067 dẫn đến giữ cách phân công 5AC.19 ở góc hẹp. Hai sự cố 1013067 và 1013101 khiến 120 kho thử đầu được đưa vào phát triển. Lọc rộng làm mất xe ở 923114. Thu hẹp kiểm tra vào hàng 0–3. Trên 2.160 kho đã biết, cả 8.060 chuyến trở về.
- Trên 120 kho mới, cả 433 chuyến về cửa, chưa thấy cháy, cạn pin hoặc xung đột. Đội giao 7.998 điểm, fill 313 kiện, 36 chuyến rỗng, dùng 15.769 mana. Giảm 31 chuyến rỗng và 354,5 mana so với 5AB. Còn kém 5O 1.705 điểm và 5S 3 kiện. Riêng nhóm 15 ô kém 498 điểm và 6 kiện.
- Báo cáo 91 trang, phụ lục 74–77. Đã kiểm tra 667 bài Python, 1.200 lượt phát lại, năm cặp sự cố và 189 tổ hợp bộ lọc trên Chrome.

## 19-12-2026 · 5AC.21 · Kiểm tra đường thoát, khóa thu hồi và lửa sát mép đông

- Giữ trọng số 5AC.20. Mở lại các tuyến có đường về theo thời hạn từng ô. Trên 2.280 kho, 14 xe cháy trước sửa, 2 sau khi siết thời hạn, 0 sau dự phòng làn bắc.
- Ghi nhận lần lượt 1, 3 và 8 xe cháy ở ba nhóm thử tiếp. Đưa cả ba nhóm vào phát triển. Sửa nhường đường, khóa đơn khi thu hồi trong cùng nhịp và kiểm tra lối đông. Trên 2.880 kho đã biết, 9.952 chuyến về cửa.
- Trên 240 kho độc lập, đội giao 16.823 điểm, fill 594 kiện, dùng 29.069 mana, 71 chuyến rỗng. Không xe cháy, cạn pin hoặc xung đột. So với 5AC.20, giảm 2.164 mana nhưng mất 1.529 điểm giao, giảm 51 fill và tăng 7 chuyến rỗng. Mục tiêu vượt 5O về giao và 5S về fill còn mở.
- Bỏ riêng kiểm tra lối đông trên cùng bộ độc lập đạt 19.499 điểm, 643 kiện fill và 32.436 mana. Cần phân biệt kệ thực sự chặn tuyến với kệ ở ngoài đường về.
- Báo cáo 95 trang, phụ lục 78–81. Kiểm tra 672 bài Python, 2.400 lượt phát lại, 10 cặp sự cố và 231 tổ hợp lọc trên Chrome.

## 19-12-2026 · 5AC.22 · Tính thời điểm qua lối và giới hạn bước lùi

- Huấn luyện ba mạng Double-DQN trong 512 ca. Chọn mốc 256 từ bốn lần đánh giá trên cùng 64 kho xác thực. Cả bốn lần mất xe ở kho 1072059.
- Cho phép đi vòng qua đầu kệ để tránh tiến về phía lửa. Ở 893005 và 895098, xe lặp lại bước lùi khi có người. Giới hạn bước lùi, kiểm tra lại 6.368 ca. Trên 240 kho thử tiếp theo, R2 cháy sau khi fill ở 1073028. Hạn chế đơn fill xa ở góc hẹp và kiểm tra lại 6.848 ca, gồm cả 240 kho này. Cả 12.172 chuyến trở về. Trên 240 kho thử kế tiếp, xe bị kẹt sau khi lấy kiện xa ở 1083063. Thêm dự phòng cho đường về phía đông và kiểm tra lại 7.328 ca, cả 12.986 chuyến trở về. Sau sự cố ghép muộn ở 1093041, giới hạn đơn qua làn bắc và kiểm tra lại 7.808 ca, gồm cả ba đợt thử. Cả 13.831 chuyến trở về.
- Trên 240 kho độc lập, hai xe cháy ở 1103023 và 1103213. Khi chạy lại cùng kho sau sửa, 5AC.22 giao 17.226 điểm, fill 614 kiện, 52 chuyến rỗng và dùng 30.221 mana. So với 5AB, thay đổi là +2.422 điểm giao, -23 kiện fill, -59 chuyến rỗng và -4.319 mana. Chênh lệch giao so với 5O là **-4.908 điểm**. Chênh lệch fill so với 5S là **-49 kiện**.
- Cập nhật mô phỏng, dashboard và phụ lục 82–85 của báo cáo 99 trang.
- Sau sửa cuối, 14.594 chuyến trên 8.288 ca đã biết đều về cửa. Kiểm tra 684 bài Python, 2.400 lượt phát lại, 126 tổ hợp bộ lọc và sáu kho có sự cố. Chưa xác nhận bản sửa cuối trên bộ kho độc lập mới.

## 5AC.23 · So sánh bốn cách dự báo đường về

- Giữ ba mạng 5AC.22. Chạy 7.680 ca mới trên 960 kho cũ, hai chế độ và bốn phương án. Ghép cùng kết quả của 5O, 5S, 5AB và 5AC.22.
- Theo ô có chín xe cháy. Giới hạn chặt đưa đủ xe về nhưng chỉ giao 65.683 điểm. Kiểm tra lại giảm còn hai xe cháy tại kho 1093216. Thêm kiểm thử hai chế độ ở kho này.
- Dự phòng lối đông giao 86.900 điểm, fill 2.585 kiện, 332 chuyến rỗng và 135.782 mana. Cả 3.652 chuyến đều trở về. So với 5AB, giao thêm 26.026 điểm, fill thêm 91 kiện, giảm 135 chuyến rỗng và dùng thêm 1.393,5 mana. Giao còn kém 5O 4.034 điểm, fill vượt 5S 14 kiện.
- Thêm [bảng phân tích](docs/rolling.html) và trang 100–101 của [báo cáo](docs/bao-cao-5ac.pdf). Chưa xác nhận trên kho độc lập. Giữ 5AC.22 cho phát lại.

## 5AC.24 · Huấn luyện tiếp và kiểm tra lối đông

- Huấn luyện 512 lượt, kiểm tra bốn lần trên 64 kho riêng. Chọn trọng số ở lượt 256. Trên 240 kho đã biết, cùng quy tắc, sau học giảm 609 mana, một chuyến rỗng, 274 điểm giao và một kiện fill.
- Trên 960 kho phát triển, 5AC.24 giao 92.391 điểm nhưng có hai xe cháy. Bản sửa 5AC.24R giao 90.315 điểm và fill 2.600 kiện. Cả 3.641 chuyến về cửa. So với 5AB, giao tăng 29.441 điểm, fill tăng 106 kiện, giảm 145 chuyến rỗng và tăng 4.779,5 mana.
- Thêm [dashboard](docs/rolling.html?stage=24), [bảng số liệu](results/p5ac_tour_value_panel.csv) và trang 102–103 của báo cáo. Chưa vượt đồng thời các mốc và chưa xác thực bản sửa trên kho mới.

## 5AC.25 · Kiểm tra ba nhóm kho mới và chạy lại bốn sự cố

- Định giá lại chuyến đơn và cơ hội chuyển việc trên cùng trọng số Double-DQN của 5AC.24. Kiểm tra độc lập 240 kho cho mỗi bản 5AC.25, 5AC.25R và 5AC.25S. Số xe cháy lần lượt là 1, 1 và 2. Lưu cả lượt thất bại và khoảng bất định của bốn chỉ số.
- Phân tích kho 1113170, 1123068, 1133064 và 1133166. Bổ sung dự phòng lối bắc, cảnh báo kệ bùng nhanh và kiểm tra lối đông trong khi làm việc.
- 5AC.25T về cửa 6.244/6.244 chuyến, không cháy, không cạn pin và không xung đột trên 3.360 lượt chạy lại. So với 5AB, giảm 377 chuyến rỗng, tiết kiệm 2.276 mana. Fill hơn 5S 40 kiện, giao kém 5O 7.136 điểm. Chưa có kiểm tra độc lập cho bản T.
- [Dashboard](docs/rolling.html?stage=25) và [báo cáo trang 104–108](docs/bao-cao-5ac.pdf#page=104) tách từng lần đánh giá. Giữ 5AC.22 làm bản mô phỏng chính.

## 5AC.26 · Phân công sau khi nâng hàng và thử nghiệm nhóm D

- Điều chỉnh chi phí nhận thêm đơn, xét cơ hội của đồng đội trong 14 nhịp và dự báo khi nào phải rời từng ô. Kiểm tra lại kệ dễ cháy tại 1123068, thời gian qua lối đông tại 1133151 và lối bắc tại 1083096.
- Chạy lại 1.680 kho. Giao -812 điểm so với 5O, fill +11 kiện so với 5S. So với 5AB, số chuyến về rỗng chênh -340, năng lượng chênh -1.928 mana. Đội hoàn thành 474/522 lượt chuyển việc, về cửa 6.340/6.340 chuyến, có 0 xe cháy, 0 xe chạm 0 mana và 0 xung đột.
- Đánh giá độc lập trên 240 kho nhóm D. Giao -1.257 điểm so với 5O, fill -8 kiện so với 5S. So với 5AB, số chuyến về rỗng chênh -40, năng lượng chênh +10,5 mana. Đội hoàn thành 75/86 lượt chuyển việc, về cửa 917/918 chuyến, có 1 xe cháy, 0 xe chạm 0 mana và 0 xung đột.
- Thêm [dashboard](https://kieuducthien-art.github.io/COSH/rolling.html?stage=26), [phát lại](https://kieuducthien-art.github.io/COSH/cadence.html?version=26), [dữ liệu ghép cặp](results/p5ac_quote_independent.csv) và [trang 109–111](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=109).
- 5AC.26R kiểm tra thêm đơn đi xa trên xe đã có hàng. [So sánh kho 1143102](https://kieuducthien-art.github.io/COSH/cadence.html?version=26r&mode=pick&tick=16). Trên 1.920 kho đã biết, 7.287/7.287 chuyến về cửa, không sự cố. Giao kém 5O 1.456 điểm, fill hơn 5S 23 kiện, giảm 384 lượt về rỗng và 707 mana so với 5AB. Xem [bảng sau sửa](results/p5ac_quote_revised.csv).

## 5AC.27 · Dự phòng lối thoát và chi phí nhận đơn

- Giữ trọng số từ 5AC.24, thay cách sàng lọc chuyến fill, thời gian chờ khi gặp người và giới hạn ghép việc gần hàng dễ cháy. Các bản thử mắc kẹt ở 1073164, 1133064 và 1113238. Thêm ca hồi quy trước khi kiểm tra trên kho mới.
- [Chạy lại 1.920 kho](https://kieuducthien-art.github.io/COSH/rolling.html?stage=27&sample=known) · Đội giao 179.231 điểm (+661 so với 5O), fill 5.138 kiện (+9 so với 5S). So với 5AB, chênh -408 chuyến rỗng và -1.339 mana. Xe về cửa 7.254/7.254 chuyến, hoàn tất 561/616 lượt chuyển việc. Ghi nhận 0 xe cháy, 0 xe chạm 0 mana và 0 xung đột.
- [Nhóm E độc lập](https://kieuducthien-art.github.io/COSH/rolling.html?stage=27) · Đội giao 22.380 điểm (-2.149 so với 5O), fill 628 kiện (-4 so với 5S). So với 5AB, chênh -30 chuyến rỗng và -2.052,5 mana. Xe về cửa 890/896 chuyến, hoàn tất 77/91 lượt chuyển việc. Ghi nhận 6 xe cháy, 0 xe chạm 0 mana và 0 xung đột.
- [Phát lại](https://kieuducthien-art.github.io/COSH/cadence.html?version=27) có 240 kho và hai chế độ. [Báo cáo trang 113–115](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=113) trình bày quy tắc, sản lượng trên 100 mana và chênh lệch theo từng khoảng cách.

## 5AC.27R · Sau khi xem bốn sự cố nhóm E

- Thử lại trên 240 kho nhóm E. Đội giao 21.907 điểm (-2.622 so với 5O), fill 627 kiện (-5 so với 5S). So với 5AB, chênh -27 chuyến rỗng và -2.292,5 mana. Xe về cửa 896/896 chuyến, hoàn tất 74/89 lượt chuyển việc. Ghi nhận 0 xe cháy, 0 xe chạm 0 mana và 0 xung đột.
- Thử lại trên 1.920 kho ban đầu. Đội giao 172.437 điểm (-6.133 so với 5O), fill 5.108 kiện (-21 so với 5S). So với 5AB, chênh -348 chuyến rỗng và -3.574 mana. Xe về cửa 7.254/7.254 chuyến, hoàn tất 553/614 lượt chuyển việc. Ghi nhận 0 xe cháy, 0 xe chạm 0 mana và 0 xung đột.
- [Quy tắc thu xe](experiments/rapid_front_p5ac.py) · [Từng lượt](results/p5ac_timed_retest.csv) · [Tổng hợp](results/p5ac_timed_revised.csv). Cả hai mẫu đã dùng trong phát triển. Giữ riêng số liệu độc lập của 5AC.27.

## 5AC.28 · Chuyển đơn dự kiến và kiểm tra tốc độ lan

- Giữ trọng số 5AC.24. Tách chi phí nhận thêm đơn ở chế độ chỉ lấy và chế độ lấy kèm fill. Ở kho 1133043, thử cho xe xa nhận đơn sớm hơn một nhịp tốn thêm 36 mana mà vẫn giao 47 điểm. Giữ phương án ưu tiên xe gần kệ sắp rảnh khi lấy và fill.
- [Mẫu phát triển](https://kieuducthien-art.github.io/COSH/rolling.html?stage=28&sample=known) · Đội giao 203.373 điểm (+274 so với 5O), fill 5.772 kiện (+11 so với 5S). So với 5AB, chênh -399 chuyến rỗng và -535,5 mana. Xe về cửa 8.266/8.266 chuyến, hoàn tất 684/763 lượt chuyển việc. Ghi nhận 0 xe cháy, 0 xe chạm 0 mana và 0 xung đột.
- [Đánh giá độc lập](https://kieuducthien-art.github.io/COSH/rolling.html?stage=28) · Đội giao 22.507 điểm (+315 so với 5O), fill 643 kiện (-8 so với 5S). So với 5AB, chênh -52 chuyến rỗng và +699 mana. Xe về cửa 904/906 chuyến, hoàn tất 73/76 lượt chuyển việc. Ghi nhận 2 xe cháy, 0 xe chạm 0 mana và 0 xung đột.
- Thêm bộ lọc chuyển việc và liên kết mở đúng nhịp. [Báo cáo](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=117) đối chiếu dự báo với giao thực tế, tách chi phí xoay và tăng tốc. Xem [kiểm thử](tests/test_relay_quote_p5ac.py) và [hướng dẫn tái lập](ARCHITECTURE.md#relay-5ac).

## 5AC.28R · Giữ lối bắc sau khi xem nhóm F

- [Tình huống 1163131](https://kieuducthien-art.github.io/COSH/cadence.html?version=28r&mode=pick&tick=18) · Khi lửa cách kệ tối đa 5 ô và lối đông hẹp, kiểm tra lại đơn xa phải đi qua cụm kệ sát lối bắc. Hạ ngưỡng một quy tắc khuyến khích xuất xe từ 52 xuống 50 mana ở chế độ chỉ lấy.
- [Chạy lại trên 2.400 kho](https://kieuducthien-art.github.io/COSH/rolling.html?stage=28&sample=combined) · Đội giao 225.651 điểm (+360 so với 5O), fill 6.415 kiện (+3 so với 5S). So với 5AB, chênh -451 chuyến rỗng và -30,5 mana. Xe về cửa 9.169/9.169 chuyến, hoàn tất 757/839 lượt chuyển việc. Ghi nhận 0 xe cháy, 0 xe chạm 0 mana và 0 xung đột.
- [Riêng nhóm F sau sửa](https://kieuducthien-art.github.io/COSH/rolling.html?stage=28&sample=review) · Đội giao 22.452 điểm (+260 so với 5O), fill 643 kiện (-8 so với 5S). So với 5AB, chênh -51 chuyến rỗng và +637 mana. Xe về cửa 905/905 chuyến, hoàn tất 72/75 lượt chuyển việc. Ghi nhận 0 xe cháy, 0 xe chạm 0 mana và 0 xung đột.
- Giữ riêng lần thử độc lập của 5AC.28 và các kết quả đã dùng để sửa thuật toán. [Phân tích sự cố](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=121).
- Kiểm tra tại máy với 793 kiểm thử Python đạt. Dashboard qua 273 tổ hợp bộ lọc ở mỗi chiều rộng 390 và 1.400 pixel. Đã kiểm tra phát, dừng và tiến từng nhịp, cùng bố cục 122 trang báo cáo.
