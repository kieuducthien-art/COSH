# Giải phẫu COSH · Từ ô sàn tới quyết định thu cả đội

[Kho 3D](https://kieuducthien-art.github.io/COSH/) · [Một chuyến](https://kieuducthien-art.github.io/COSH/simulation.html) · [Đội xe](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5d) · [Sơ đồ mã nguồn](ARCHITECTURE.md) · [Nhật ký](NHAT_KY.md)

[Lối về 5T](#tang-5t) · [Phí xoay 5U](#tang-5u) · [Dự báo lửa 5V](#tang-5v) · [Thu xe 5W](#tang-5w) · [Dashboard](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5w#objectives)

[Ghép đơn 5S](#tang-5s) · [Đối chiếu bốn tầng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5s#objectives)

[Đổi mặt kệ 5R](#tang-5r) · [Đối chiếu bốn tầng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5r#objectives)

[Giao và fill 5Q](#tang-5q) · [Đối chiếu ba tầng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5q#objectives)

[Né người 5P](#tang-5p) · [Mô phỏng 5P](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5p)

[Lửa gần cửa 5O](#tang-5o) · [Mở dashboard 5O](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5o#objectives)

[Chi phí xoay 5N](#tang-5n) · [Mở dashboard](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5n#objectives)

[Ba xe 5M](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5m#objectives) · [So sánh 5L và 5M](#tang-5m)

[Dự phòng 5L](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5l#objectives) · [So sánh 5K và 5L](#tang-5l)

[Năm mục tiêu 5K](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5k#objectives) · [So sánh 5J và 5K](#tang-5k) · [Học liên kết](#hoc-lien-ket)

[Hai đội 5J](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5j#balance) · [So sánh 5I và 5J](#tang-5j) · [Notebook 05J](notebooks/05j_can_bang_giao_va_fill.ipynb)

[Ghép chuyến 5I](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5i) · [So sánh 5H và 5I](#tang-5i) · [Notebook 05I](notebooks/05i_gom_hang_va_fill.ipynb)

[Giao hàng 5H](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5h) · [So sánh 5G và 5H](#tang-5h) · [Notebook 05H](notebooks/05h_giao_hang_va_an_toan.ipynb)

[Tối ưu 5G](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5g) · [So sánh 5E, 5F, 5G](#tang-5g) · [Notebook 05G](notebooks/05g_toi_uu_dieu_phoi.ipynb)

[Điều phối 5F](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5f) · [Luật lấy và fill](#tang-5f) · [Notebook 05F](notebooks/05f_dieu_phoi_lien_hop.ipynb)

[Xem trạm sạc 5E](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5e) · [Notebook 05E](notebooks/05e_tram_sac.ipynb) · [Luật sạc và kết quả](#10-trạm-sạc-và-quyết-định-trở-về)

**Bắt đầu với [kho nhỏ, seed 3, tick 40](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5d&size=60&fire=near&seed=3&tick=40).** Ba xe đang trên sàn. Biểu đồ cho phép 0 xe đi lấy hàng. Hai lệnh gọi về xuất hiện. Vì sao ba con số này khác nhau?

Ở tick 30, mạng cho phép ba xe đi lấy. Đến tick 40, lửa cách cửa 20 ô, mạng chấm Q cho các mức 0, 1, 2, 3 lần lượt là 0,6876, 0,4322, 0,4513 và 0,4513. Mức 0 thắng. R1 đã hướng về cửa. R2 và R3 nhận lệnh hủy đích. Cả ba vẫn cần đi về, tránh nhau và tiêu hao mana. Tua đến tick 60 sẽ thấy mạng được phép tăng giới hạn trở lại.

## 1. Tìm đúng phần cần đọc

| Câu hỏi | Tệp bắt đầu | Thử thay đổi |
| --- | --- | --- |
| Đường đi có hợp lệ không? | [Đồ thị](src/core/graph.py), [khoảng cách](src/core/heuristics.py), [bảng tra](src/core/apsp_lookup.py) | Chặn một ô rồi lập lại bảng cho bản đồ mới. |
| Kệ nào có hàng và xe mang được bao nhiêu? | [Bộ nhớ](src/warehouse/memory_map.py), [đơn và giỏ](src/warehouse/sku_manager.py), [giao dịch](src/warehouse/pipelines.py) | Cho hai xe cùng muốn lấy đơn vị cuối. |
| Lối xuyên dưới kệ nằm ở đâu? | [Mặt bằng](data/maps/), [kệ ba tầng](src/warehouse/racks_3d.py) | So sánh địa chỉ z = 1 và z = 2 của cùng lối xuyên. |
| Trước, trong và sau chuyến xử lý gì? | [Trước khi đi](src/handlers/pre_movement.py), [khi di chuyển](src/handlers/in_transit.py), [sau khi đến](src/handlers/post_movement.py) | Chạy độc lập chín tình huống ở mục 4. |
| Chọn kệ khác với tìm đường ở đâu? | [Ghép thuật toán](src/planners/trip.py), [môi trường cháy](src/simulation/env_warehouse_fire.py) | Giữ mạng chọn kệ, đổi A* sang D* Lite. |
| Ai quyết định xe nào được đi? | [Đội xe](src/simulation/fleet.py), [phân công 5C](src/planners/rl_dqn/team.py), [điều phối 5D](src/planners/rl_dqn/dispatch.py) | So sánh hai dòng 5D trên cùng một seed. |
| Kết quả sinh ra ở đâu? | [Chương trình chạy](experiments/), [trọng số](data/checkpoints/), [CSV](results/), [notebook](notebooks/) | Đối chiếu một dòng CSV với nhật ký trên web. |
| Tính đúng bằng cách nào? | [Kiểm thử](tests/), [kiểm tra quỹ đạo](experiments/run_p5_fleet.py) | Chạy lại từ trọng số và đối chiếu từng khung. |

## 2. Kho được tạo như thế nào?

### Mặt bằng phẳng và kệ ba tầng

Các tên 60 × 30 và 120 × 60 dùng **rộng × cao**. Tọa độ trong mã dùng **(hàng, cột)** từ 0, hàng tăng xuống dưới. Tệp phẳng lưu tường và các đoạn kệ dưới dạng cột, hàng đầu, hàng cuối, tính cả hai đầu. Mỗi ô sàn đi được là một đỉnh. Hai đỉnh kề cạnh nối nhau với chi phí 1. Không đi chéo. Chi phí quay 0,5 hoặc 0,75 trong [ví dụ tầng 1](configs/p1_static_graph.yaml) được tính riêng. Thí nghiệm đội xe không trừ thêm mana khi xoay hình xe.

| Thuộc tính sau khi ghép lớp kệ | [60 × 30](data/maps/60x30x3.json) | [120 × 60](data/maps/120x60x3.json) |
| --- | ---: | ---: |
| Cửa nhập | (0, 0) | (0, 0) |
| Cửa xuất | (0, 59) | (0, 119) |
| Vị trí có kệ | 238 | 1.015 |
| Lối xuyên dưới kệ | 21 | 98 |
| Ngăn chứa | 693 | 2.947 |
| Ô sàn đi được trước cháy | 1.569 | 6.269 |
| Hốc tránh được đánh dấu | 1 | 1 |

Lớp 3D lấy bản đồ phẳng, mở các ô trong `underpasses`, thêm `extra_walls`, rồi kiểm tra các hốc tránh. Lối xuyên bỏ ngăn thấp nhất và giữ hai ngăn cao. Ví dụ kho nhỏ có 238 × 3 − 21 = 693 ngăn. Xe chạy trên sàn hai chiều. Tọa độ z biểu diễn độ cao thao tác. Một robot tiếp cận kệ qua ô sàn kề cạnh. Một món tầng 3 cần ba tick nâng theo [cấu hình xe nâng](configs/p3_forklift.yaml). Với nhiều món, thời gian bằng số tick cơ sở × z × số lượng.

### Tồn kho, đơn hàng và giao dịch

Mỗi ngăn lưu trạng thái, nhãn SKU, số lượng và tick cập nhật. Có bốn trạng thái `EMPTY`, `OCCUPIED`, `BLOCKED`, `BURNING`. Sức chứa cấu hình là sáu đơn vị mỗi ngăn, giỏ mỗi xe chứa ba đơn vị. Đơn hàng quy định số lượng cần từng SKU. Một bit của mặt nạ đơn chỉ bật khi nhãn đó đủ số lượng. [Đơn mẫu](data/orders/example.json) dùng để đọc cấu trúc. Ca cứu hàng tự sinh danh sách riêng.

* **Fill** chuyển hàng từ giỏ nhập lên ngăn phù hợp. **Pick** kiểm tra số lượng còn thiếu và chỗ trống rồi chuyển từ ngăn sang giỏ. Bộ nhớ và giỏ được khóa trong lúc chuyển.
* Giữ chỗ trong bộ điều phối chỉ chặn một xe khác chọn cùng ngăn. Tồn kho thực giảm lúc nâng xong và giao dịch thành công. Báo hết hàng hoặc ngăn cháy có thể hủy việc đang làm.
* **Deliver** chỉ ghi nhận tại cửa xuất. Xe trả hàng, giỏ trống và giá trị đã giao tăng. Đồ còn trong giỏ khi cháy hoặc hết giờ không tính điểm. Không khởi tạo lại hàng sau mỗi chuyến.

## 3. Một kịch bản cháy gồm những gì?

[Scenario](src/simulation/env_warehouse_fire.py) dùng bộ sinh số giả ngẫu nhiên riêng theo seed. [shift_case](src/simulation/fleet.py) xác định vùng cháy và thời hạn. Khi so sánh hãy giữ cùng kích thước, vùng, seed và số xe. Đổi thuật toán có thể làm tồn kho thực tế khác đi vì các xe lấy hàng theo thứ tự khác nhau.

| Yếu tố | Quy tắc trong ca đội xe |
| --- | --- |
| Hàng | 20 ngăn khác nhau có ô tiếp cận, mỗi ngăn một món. Sáu món đầu cách cửa theo Manhattan tối đa một phần ba chiều rộng. Các món sau chọn từ toàn kho. Tầng luân phiên 1, 2, 3. Nhãn A, B, C và giá trị nguyên từ 8 tới 50. |
| Báo hết hàng | Chọn một trong sáu ngăn đầu. Ở một tick từ 4 tới 12, ghi nhận hết hàng. Nếu xe đã lấy trước đó, hàng đã lấy vẫn ở giỏ. |
| Người | Một người đi qua lại trên hàng 7, cột từ rộng − 10 đến rộng − 4. Thay vị trí sau hai tick, pha bắt đầu theo seed. Xe xét vị trí người hiện tại và tick kế. [Mô hình người ở tầng 2](src/warehouse/dynamic_agents.py) có bước ngẫu nhiên và phụ phí vùng lân cận riêng. |
| Cháy gần | Điểm đầu ở hàng 3–10, cột rộng − 16 tới rộng − 4. Nhãn gần mô tả nơi phát cháy ban đầu. Hai seed cùng nhãn có thể khác hẳn về thời điểm lửa tới cửa. |
| Cháy xa | Đặt lại nguồn lửa ở góc dưới trái. Giữ hàng, người và báo hết của cùng seed. |
| Lan lửa | [FireDynamics](src/warehouse/fire_dynamics.py) duyệt các ô cháy đầu tick theo thứ tự xác định. Mỗi cạnh tới một ô có thể cháy được thử với xác suất 0,06. Nếu có k láng giềng cháy, xác suất bắt lửa trong tick là 1 − 0,94ᵏ. Ô mới cháy chỉ lan tiếp từ tick sau. |
| Hậu quả | Lửa lan trên sàn và kệ, phá cả chồng ngăn cùng vị trí. Tường và cửa xuất không cháy. Ô dẫn tới cửa có thể cháy, khiến cửa bị cô lập. Không có dập lửa trong ca. |
| Thời hạn | Tầng 4 dùng chiều rộng + 35 tick cho một chuyến. 5B–5D dùng 120 tick chung cho nhiều chuyến. 5E có 360 tick, tạo 361 khung từ mốc 0 đến 360. |

## 4. Các bẫy được dựng ra sao?

Ở [tầng 2](experiments/run_p2_traps_opt.py), ba bản đồ nhỏ 10 × 15 thử riêng khả năng tìm đường. Bẫy chữ U buộc xe rời hướng gần đích, bốn vách có cửa lệch nhau buộc xe đổi hàng liên tiếp, còn khu thoáng có vật cản rải rác tạo nhiều đường đồng điểm. Chương trình lặp 50 lần để đo thời gian. Đây là phép đo tìm đường tĩnh.

Ở [tầng 3](experiments/run_p3_dynamic_kho.py), mỗi hàm dựng một trạng thái ban đầu, gây một sự kiện rồi ghi kết quả. [Notebook 03](notebooks/03_kho_3d_va_9_bay.ipynb) chạy từng hàm trên hai kho. Các bẫy cưỡng bức dưới đây được tách khỏi mẫu tính điểm trung bình 5D.

| Hàm | Cách gây khó | Điều cần quan sát |
| --- | --- | --- |
| `greedy_labels` | Đặt A gần xe và cụm A, B, C xa hơn ở ba tầng cùng vị trí. | Lấy A gần nhất có làm toàn chuyến lâu hơn đi thẳng tới cụm? |
| `stale_map` | Chụp tồn kho rồi để xe khác lấy đơn vị cuối. | Đọc lại trước khi đi và chuyển sang ngăn thay thế. |
| `exit_cutoff` | Đặt hàng tầng 3 gần cửa, lửa lan chắc chắn từng bước ở ví dụ này. | Cộng cả thời gian nâng khi so thời điểm qua nút cửa với lúc lửa tới. |
| `human_deadlock` | Người đi ngược chiều trên lối hẹp. | Tìm đường theo cả vị trí và thời gian, né vào hốc, đợi người qua. |
| `bottleneck` | Đốt ô (4, 7) trên tuyến đã chọn sau khi xe xuất phát. | D* Lite sửa đường từ vị trí hiện tại, đếm số đỉnh mở thêm. |
| `stockout` | Báo hết A khi xe đã đi hai bước, để cả A thay thế và B sai nhãn. | Đổi sang đúng SKU, không quay lại điểm khởi hành. |
| `vulnerable_pickup` | Đe dọa xe lúc nâng hàng tầng 3. | Kiểm tra theo tick, hủy thao tác dở dang trước khi ghi nhận hàng. |
| `dirty_state` | Nhập rồi lấy tại cùng ngăn. | Pick phải thấy giao dịch Fill mới và chặn lấy lặp. |
| `post_pick_greed` | Cho xe đã có A lựa chọn lấy thêm B khi đường về bị đe dọa. | So sánh lựa chọn lúc yên và lúc có cháy dù giỏ vẫn còn chỗ. |

## 5. Ba lớp quyết định của thuật toán

**Đi đường nào?** Bộ dẫn đường nhận một đích trên sàn. **Lấy gì?** Bộ chọn đích quyết định ngăn hoặc cửa. **Bao nhiêu xe đi lấy?** Bộ điều phối quyết định giới hạn đội. Một thuật toán tìm đường ngắn nhất vẫn có thể nhận đích kém hiệu quả.

### Tìm đường

| Thuật toán | Cách chọn đỉnh tiếp theo | Đặc điểm |
| --- | --- | --- |
| [DFS, BFS, UCS](src/planners/uninformed.py) | DFS đi sâu theo ngăn xếp. BFS mở từng lớp. UCS lấy chi phí tích lũy g nhỏ nhất. | DFS có thể đi vòng xa. BFS cho ít bước nhất khi cạnh đồng giá. UCS phù hợp chi phí không âm. |
| [GBFS](src/planners/informed.py) | Chỉ xét h, khoảng cách Manhattan tới đích. | Có thể bị hút vào ngõ cụt chữ U. |
| A* | Chọn f = g + h nhỏ nhất. h = trị tuyệt đối chênh hàng cộng chênh cột. | Manhattan là cận dưới trên lưới bốn hướng. Tường có thể làm đường thật dài hơn. |
| A* cắt nhánh | Tìm đường đầu bằng DFS, lấy độ dài làm cận trên, bỏ đỉnh có f không thể cải thiện cận. | Hiệu quả phụ thuộc chất lượng đường ban đầu. |
| A* phá hòa | Khi f bằng nhau ưu tiên h nhỏ hơn, tương đương g lớn hơn. | Có thể bớt mở đỉnh ở vùng trống. |
| A* tra bảng | [DistanceLookup](src/core/apsp_lookup.py) tính khoảng cách mọi cặp bằng Dijkstra không trọng số theo lô 32 nguồn. | Tốn bộ nhớ bậc hai theo số ô đi được. Phải kiểm tra bảng đúng bản đồ. |
| [D* Lite](src/planners/incremental.py) | Lan chi phí từ đích ngược về xe. rhs(u) lấy nhỏ nhất của 1 + g(v) ở láng giềng, rhs tại đích bằng 0 khi thông. Đỉnh có g khác rhs được sửa theo hàng đợi ưu tiên. | Khi xe đi hoặc ô bị chặn thay đổi, cập nhật khóa và vùng chịu tác động. Chọn đích mới sẽ tạo bộ tìm đường mới. |

### Chọn hàng và đường về

* [TripPlanner](src/planners/trip.py) ghép hai quyết định. Các dòng A* và D* Lite ưu tiên ít bước ước lượng cộng thời gian nâng. Bộ lọc loại ngăn hết hàng, đang được xe khác giữ, bị loại trước đó hoặc không đủ thời gian tối thiểu để về. Ước lượng đường đi dùng Manhattan, đường về dùng bảng BFS từ cửa trên sàn tĩnh.
* [Utility](src/planners/utility_search.py) chấm giá trị × hệ số khoảng cách lửa × hệ số dư thời gian / (1 + bước tới + thời gian nâng). Hai hệ số được chặn trên ở 1, lần lượt dùng (khoảng cách lửa − 1)/9 và dư thời gian/20. Nếu quá sát lửa hoặc hết thời gian dư thì điểm ngăn là −1. Về cửa có điểm 0 khi khả dụng. Dẫn đường bằng A* và tránh thêm ô kề lửa.
* [Double-DQN một chuyến](src/planners/rl_dqn/features.py) ghép 11 thông tin của xe và môi trường với 10 thông tin đích. Cùng một mạng chấm từng phương án. Dòng Double-DQN đi bằng A*. Dòng DQN + D* giữ trọng số và đổi bộ dẫn đường. DQN 4C học lại trực tiếp với D* Lite.
* [4C + Guard](src/planners/return_guard.py) dựng thử tuyến đi, thời gian nâng và tuyến về trên ảnh chụp hiện tại. Ước lượng biên nhỏ nhất từ khoảng cách lửa / (2 × xác suất lan) trừ thời gian đến và hai tick dự phòng, đồng thời xét hạn ca. Nếu ứng viên rủi ro mà có hàng thì có thể về ngay. Đây là dự báo gần đúng. Khi chưa có hàng và không ứng viên nào qua kiểm tra, mã vẫn có thể giữ lựa chọn Q ban đầu.

## 6. Điều phối nhiều chuyến và tránh va chạm

Đọc hàm [simulate](src/simulation/fleet.py) từ trên xuống. Một vòng xử lý chuyển đội từ khung t sang t + 1.

1. **Xét trạng thái.** Loại xe cháy, xe hết mana, xe ở hàng chờ và xe vừa giao khỏi danh sách đang chạy. Chỉ cho tối đa một xe vào qua cửa trong một tick. Khi cửa có xe, có xe đang về cách cửa tối đa hai ô hoặc có xe vừa giao, giữ xe mới ở ngoài. Khi có nhiều xe chờ, chọn xe có tổng thời gian hoạt động thấp nhất rồi tới số hiệu.
2. **Chọn quy mô và phân việc.** 5B đặt chỗ lần lượt. 5C và 5D chạy bộ điều phối trước khi di chuyển. Nếu vượt giới hạn, gọi xe có giá trị giỏ cao hơn về trước, sau đó xét khoảng cách tĩnh về cửa rồi số hiệu. Xe đang về không nằm trong danh sách cần gọi. Xe thu hồi nhả ngăn và bỏ tiến độ nâng. Việc mở thêm xe còn đòi hỏi số xe đang trên sàn thấp hơn giới hạn.
3. **Ghi khung.** Lưu tọa độ, trạng thái, giá trị trong giỏ, tổng giá trị đã giao, số chuyến, ngăn giữ chỗ và mana. Trạng thái mô tả hành động vừa hoàn tất hoặc xe vừa xuất phát. Đích có thể đã được thay bằng lệnh mới. Khung cuối không phát lệnh tiếp.
4. **Đề xuất.** Mỗi xe thử tiến một ô, nâng hoặc chờ. Tránh ô cháy và hai vị trí liên tiếp của người. Khi chuẩn bị nâng, nếu lửa hiện tại hoặc người ở tick kế cách vị trí thao tác tối đa một ô, xe hủy mục tiêu. Không có đường tới hàng thì bỏ ngăn. Khi về cửa mà bị chặn, thử bỏ chướng ngại tạm do người để phân biệt tắc tạm và đứt đường.
5. **Cập nhật ngoại cảnh.** Tính đợt cháy kế, cập nhật tồn kho và báo hết hàng đúng thời điểm. Xe đang đứng trên ô vừa bắt lửa bị cháy trước khi kịp rời. Không cho xe khác đi vào ô cháy mới.
6. **Giải xung đột.** Ưu tiên xe đang nâng rồi xe về cửa. Thứ tự còn tính số nhóm năm tick nhường liên tiếp và luân phiên theo nhóm tám tick. Hàm `reserve_moves` thử các đích trong thứ tự ưu tiên và quay lui nếu một xe sau hết lựa chọn. Cấm chung ô, đổi chỗ trực diện, va người hoặc đi xuyên người. Có thể theo xe vừa rời ô. Sau hai lượt nhường liên tiếp, thử né ngang trước khi đứng chờ. Đây là kiểm tra một bước, chưa bảo đảm giải được mọi bế tắc dài hạn.
7. **Ghi nhận.** Trừ mana cho cả bước đi, chờ, nhường hoặc nâng. Kiểm lại tồn và lửa trước khi chuyển hàng. Đến cửa thì dỡ và quay lại hàng chờ. Tất cả xe dùng chung bộ nhớ kho và đồng hồ, nhưng giữ giỏ, đường đi và bộ đếm riêng.

### Luật 200 mana

| Sự kiện | Thay đổi trên từng xe |
| --- | --- |
| Bắt đầu ca | 200 mana, chưa có hàng. |
| Hoạt động một tick trên sàn | Trừ 1 mana. Ví dụ nâng một món tầng 3 tốn 3 mana. Tính cả tick cuối nếu xe cháy trong bước đó. |
| Đợi bên ngoài hoặc đã ngừng | Giữ nguyên năng lượng. |
| Quay về cửa | Mỗi tick quay về vẫn trừ 1. Giao xong không hồi năng lượng. |
| Hết mana | Không nhận việc hoặc đi tiếp. Mô phỏng đưa xe hết năng lượng ra khỏi sàn, không tính hàng chưa giao. Nếu vừa giao bằng bước cuối thì vẫn giữ giao dịch đó. Chưa mô phỏng xe cứu hộ hoặc xe hỏng chắn lối. |

`MANA` và `TICK_COST` nằm trong [fleet.py](src/simulation/fleet.py). Đây là quy ước năng lượng rời rạc. Trong ca chuẩn 5B–5D, mỗi xe còn ít nhất 80 mana vì chỉ có 120 tick. [Kiểm thử 210 tick](tests/test_dispatch.py) ép một xe chờ trên sàn đến khi cạn năng lượng. Điểm tính bằng giá trị giao trừ 100 mỗi xe cháy và 0,1 mỗi tick hoạt động. Với cost 1, tổng tick hoạt động bằng tổng mana dùng. Không trừ thêm lần thứ hai. Đỉnh mở là công sức tìm đường của máy tính, không phải tiêu hao của xe.

## 7. Từ mạng chọn hàng đến mạng điều phối

### 5C · Chọn mục tiêu cho từng xe

[Mạng dùng chung](src/planners/rl_dqn/team.py) thêm tám đầu vào cho 21 đặc trưng gốc. Xe biết số xe khác đang hoạt động, giá trị giỏ của chúng, số xe đang về, khoảng cách tới xe gần nhất, khoảng cách tới đích đã giữ, khoảng cách lửa tới cửa, tỉ lệ nhường và giá trị trên thời gian ước lượng. Mạng 29 → 64 → 1 trả Q cho từng ứng viên. Phần thưởng kết hợp biến động điểm xe, điểm đội và giá trị giỏ với hệ số 0,65, 0,35 và 0,30, sau đó chia 100. Cuối ca loại giá trị giỏ tạm.

| Dòng trên dashboard | Cách ra quyết định |
| --- | --- |
| 5C Q | Chọn tuần tự theo Q, bỏ ngăn đã giữ. |
| 5C Ghép | Cộng điểm năng suất, trừ điểm đích gần nhau. Duyệt tổ hợp các xe đồng thời cần việc, bỏ tổ hợp trùng ngăn. Các xe đã nhận việc vẫn giữ đích. |
| 5C Linh hoạt | Thêm ngưỡng 7, 13 và 19 ô. Cho 0 xe nếu khoảng cách ≤ 7, 1 xe ở 8–13, 2 xe ở 14–19, 3 xe từ 20 trở lên, tối đa bằng số xe có trong đội. |

Phép ghép chỉ tối ưu tổng điểm ngay lúc phân công trong tập ứng viên. Số tổ hợp tăng theo tích số ứng viên từng xe. Bản hiện tại đo đội một và ba xe. [Chọn tham số 5C](experiments/tune_p5c.py) dùng 180 lượt hiệu chỉnh riêng.

### 5D · Cùng cách chọn hàng, hai cách quyết định số xe

[Dispatch](src/planners/rl_dqn/dispatch.py) giữ trọng số chọn hàng 5C. Cả hai dòng 5D dùng D* Lite và cùng cách chấm lại phương án. T là bước tới kệ + thời gian nâng + bước từ đó về cửa. Lúc xuất phát dùng khoảng cách sàn tĩnh, khi đang đi dùng Manhattan tới ô tiếp cận. H là số bước về thẳng từ vị trí hiện tại. D là khoảng cách nhỏ hơn giữa lửa tới cửa và lửa tới điểm thao tác.

* Đặt vòng đi thêm bằng max(1, T − H). Mức rủi ro bằng max(0, T / max(1, 3,5 × D) − 1).
* Điểm ngăn bằng 0,25 × Q chọn hàng + giá trị / (4 + vòng đi thêm) trừ phạt gần đích đã giữ và trừ (1 + giá trị giỏ / 70) × rủi ro. Phạt gần nhau giảm tuyến tính từ 0,18 về 0 khi cách nhau bốn ô. Ghép tổ hợp còn trừ phạt giữa các đích mới.
* Trừ thêm 50 nếu T vượt phần nhỏ hơn giữa mana còn lại và thời gian còn lại, hoặc lửa cách điểm thao tác tối đa một ô. Đây là mức phạt xếp hạng. Các điều kiện cấm đi và kiểm tra nâng nằm trong bộ mô phỏng. Điểm về cửa khi có hàng là 0.
* **5D Ngưỡng 5C** dùng quy tắc khoảng cách cũ. So sánh dòng này với 5C Linh hoạt để đo riêng thay đổi chọn hàng.
* **5D Double-DQN** dùng mạng mới. So sánh hai dòng 5D để đo tác động thay quy tắc quy mô đội bằng mạng học.

### Mạng điều phối đọc gì?

| Đầu vào | Ý nghĩa |
| --- | --- |
| 13 số trạng thái | Tỉ lệ thời gian đã qua, khoảng cách lửa tới cửa, 1/(1 + khoảng cách/10), quy mô vùng cháy, số xe còn dùng được, số xe trên sàn, số xe chưa quay về, giới hạn trước, tổng giá trị giỏ, đường về xa nhất, mana nhỏ nhất của xe còn dùng được, giá trị đã giao, tỉ lệ ngăn hàng ban đầu còn tồn. |
| 9 số mô tả phương án k | Bốn chỉ báo cho k từ 0 đến 3, k/3, k kết hợp độ gần lửa, k kết hợp thời gian, tỉ lệ xe cần gọi về, tỉ lệ xe có thể thêm. |
| Một đầu ra | Q ước lượng lợi ích dài hạn của mức k. Đây không phải xác suất. Q chọn ngăn và Q điều phối thuộc hai mạng khác nhau. |

Cứ 10 tick, mạng 22 → 48 ReLU → 1 chấm các mức 0 tới số xe còn dùng được. Khi đánh giá, lấy mức Q cao nhất và giữ đến kỳ tiếp theo. Lệnh thu phát ra nếu số xe còn đi lấy vượt mức mới. Danh tính xe được gọi về do quy tắc ưu tiên quyết định. Mạng không điều khiển từng bánh xe. Không dùng nhãn gần/xa, seed hay tọa độ lửa tương lai làm đầu vào.

**Cách học.** [Mạng trực tuyến](src/planners/rl_dqn/model.py) chọn k* tại trạng thái kế. Mạng đích đánh giá chính k* đó. Mục tiêu học là r + 0,96 × Q_đích(s′, k*) và chỉ còn r khi kết thúc. Phần thưởng r = Δ điểm đội / 100 + 0,96 × Φ_mới − Φ_cũ. Φ bằng 0,45 × giá trị hàng trên xe còn hoạt động / 100, đặt bằng 0 lúc kết thúc. Như vậy có tín hiệu tạm khi lấy được hàng dù phải nhiều tick sau mới giao.

[Chương trình học](experiments/train_p5d.py) chạy 24 ca mỗi đợt, giảm xác suất khám phá từ 0,8 xuống 0,06. Bộ nhớ giữ 8.192 chuyển trạng thái gần nhất. Mỗi lần cập nhật lấy 64 mẫu, dùng Adam với tốc độ học 0,001 và sao chép mạng đích mỗi 100 lần. Đã chạy 768 ca, 9.216 chuyển trạng thái, 3.840 lần cập nhật. Bản được chọn ở ca 576 sau 2.880 lần cập nhật.

## 8. Đọc kết quả mà không nhầm phạm vi

| Tập | Cách dùng |
| --- | --- |
| [Học](results/p5d_training.csv) | Seed 40000–40767, mỗi seed một ca ba xe, luân phiên hai kích thước và hai vùng cháy. |
| [Hiệu chỉnh](results/p5d_validation.csv) | Seed 42000–42007 × hai kho × hai vùng. Đánh giá sau ca 192, 384, 576, 768. Chọn điểm ròng trung bình cao nhất trên đúng 32 ca mỗi bản. |
| [Đối chứng](results/p5d_fleet.csv) | Bộ cũ dùng seed 0–9 cho một và ba xe. Bộ mới dùng 50000–50009 cho ba xe. Bốn cấu hình × (80 + 40) = 480 dòng. |

| Trung bình 80 ca ba xe | Điểm ròng | Giá trị giao | Xe cháy | Mana cả đội | Số chuyến |
| --- | ---: | ---: | ---: | ---: | ---: |
| Utility | 98,44 | 167,50 | 0,40 | 290,60 | 2,1125 |
| 5C Linh hoạt | 121,0775 | 169,025 | 0,30 | 179,475 | 2,35 |
| 5D Ngưỡng 5C | 123,67 | 170,4875 | 0,2875 | 180,675 | 2,3125 |
| 5D Double-DQN | 120,7675 | 145,05 | 0,10 | 142,825 | 2,05 |

So với Utility, 5D học giao ít hơn 22,45 điểm hàng, giảm phạt cháy 30 điểm và giảm chi phí hoạt động 14,7775 điểm. Tổng cộng tăng 22,3275 điểm. Với 80 ca, 5D thắng 43 và thua 37. Đội không xuất xe trong hai ca. Nếu mục tiêu là lượng hàng, cần nhìn cột giá trị giao thay vì chỉ nhìn điểm ròng.

So với 5C Linh hoạt, 5D học tăng 18,545 điểm ở bộ cũ và giảm 19,165 ở bộ mới. Kết quả gộp thấp hơn 0,31. [Notebook 05D](notebooks/05d_nang_luong_va_thu_xe.ipynb) lấy mẫu lại theo seed, giữ cùng nhau bốn kết quả từ hai kho và hai vùng. Khoảng phân vị 95% cho chênh lệch với Utility là [1,83 đến 43,92] và với 5C là [−22,23 đến 22,15]. Chỉ có 20 seed và một lần học. Chưa đo độ nhạy với khởi tạo mạng hoặc mặt bằng mới.

## 9. Từ kết quả Python tới GitHub Pages

1. [Xuất 5B](experiments/run_p5_fleet.py) tạo kịch bản, bản đồ và 560 lượt. [Xuất 5C](experiments/run_p5c.py) thêm 240 lượt. [Xuất 5D](experiments/run_p5d.py) chạy lại Utility và 5C Linh hoạt, kiểm tra khớp khung đã lưu, thêm 160 lượt thuộc hai cấu hình 5D. Bộ seed mới chỉ xuất bảng số liệu, không thêm vào danh sách phát.
2. [Trang đội xe](docs/fleet.html) nạp ba tệp dữ liệu. [JavaScript](docs/fleet.js) ghép theo rộng kho, vùng cháy, seed và số xe. Các lượt cũ dựng lại mana bằng trạng thái trên sàn ở đầu mỗi bước. Lượt 5D đọc trực tiếp lịch sử năng lượng. Nút Dừng đưa về tick 0. Tạm dừng giữ nguyên khung. Bấm biểu đồ để tua. Đổi phạm vi bảng chính không đổi bảng kiểm tra seed mới.
3. [Trình phát một chuyến](docs/simulation.html) dùng dữ liệu riêng từ [export_replays](experiments/export_replays.py). [Kho 3D](docs/index.html) minh họa vận hành. Trang web phát lại dữ liệu đã tính sẵn, không huấn luyện trong trình duyệt.

Từ gốc repo, dùng các lệnh sau với môi trường đã cài [phụ thuộc](requirements.txt). Bỏ lệnh huấn luyện nếu muốn dùng trọng số có sẵn. Hai lệnh thực nghiệm ghi lại các tệp kết quả tương ứng.

```bash
python -m experiments.train_p5d
python -m experiments.run_p5d
python -m pytest -q
```

Khi đổi cấu trúc kệ hay quy tắc môi trường, cần sinh lại các bộ đối chứng trên cùng bản đồ và cùng luật trước khi so sánh. [Các kiểm thử đội xe](tests/test_fleet.py) kiểm tra giao dịch, ca cháy, người, trùng ô, đổi chỗ và điểm. [Kiểm thử 5C](tests/test_team.py) kiểm tra ghép việc và ngưỡng. [Kiểm thử 5D](tests/test_dispatch.py) kiểm tra năng lượng, hạn mức theo Q, tách seed và phát lại từ trọng số.

Mô hình dùng ô và tick rời rạc, không mô phỏng quán tính, kích thước thân xe, tải trọng thực, khói, nhiệt độ pin hoặc động lực học cháy thực địa. Kết quả dùng cho so sánh thuật toán trong mô phỏng.

## 10. Trạm sạc và quyết định trở về

### Vòng đời một lượt sạc

1. [Charging](src/planners/rl_dqn/charging.py) nhận phương án lấy hàng từ 5D Ngưỡng 5C. Xe xét sạc khi vừa được chọn đích hoặc khi tick chia hết cho 16 trên hành trình tới kệ. Bỏ qua xe đầy, xe đã về cửa theo lệnh thu, xe không có đích lấy hàng và xe có đủ mana để chạy đến hết ca. Cả hai phương án có trạm đều áp dụng các điều kiện này.
2. Nếu chọn sạc, xe nhả ngăn và hủy tiến độ nâng. Xe ở hàng chờ ngoài cửa có thể vào trạm ngay. Xe ở trong kho dùng D* Lite để quay lại cửa và vẫn tranh quyền đi qua từng ô theo luật 5B. Yêu cầu sạc không giữ cổng trước khi đến.
3. Nếu đang mang hàng, xe phải bàn giao trước. Khung giao được giữ lại, sau đó xe ra ngoài sàn. [Station](src/simulation/station.py) chỉ nhận xe tại cửa không còn hàng. Xe đến sau chờ theo thứ tự đến. Trạm có một cổng. Chờ không tốn mana và vẫn tốn thời gian ca.
4. Mỗi tick cắm sạc, mana mới = min(200, mana cũ + 10). Tick cuối chỉ nạp phần còn thiếu. Xe đầy quay về hàng chờ xuất phát. Cổng chuyển sang xe kế tiếp, xe này bắt đầu nhận năng lượng ở bước sau. Không tự sạc chỉ vì đã giao hàng.
5. Xe cạn mana trên đường bị loại khỏi sàn. Giá trị giỏ chưa giao không được ghi nhận. Một yêu cầu sạc có thể thất bại khi xe bị cháy hoặc hết mana trước khi tới cửa. Mô phỏng chưa xét sạc một phần, hao pin khi chờ ngoài sàn hay suy giảm dung lượng.

Mỗi xe tuân theo **mana cuối = 200 + tổng nạp − tổng tiêu**. Ví dụ nạp từ 122 lên 200 mất tám tick, gồm bảy tick 10 mana và một tick 8 mana. Cột mana dùng tính toàn bộ năng lượng đã tiêu. Lấy 200 trừ lượng cuối sẽ thiếu phần đã nạp. Điểm ròng giữ công thức cũ, không trừ phí điện riêng hoặc phạt cạn pin lần thứ hai.

### Mạng chọn sạc hoạt động ra sao?

Mạng Double-DQN dùng chung cho từng xe, có 20 đầu vào, 48 nút ReLU và một điểm Q cho mỗi phương án. Mạng này độc lập với mạng chọn giới hạn đội 5D. Chế độ 5E giữ nguyên giới hạn lấy hàng theo khoảng cách lửa như dòng 5D Ngưỡng 5C.

| Nhóm | Tín hiệu |
| --- | --- |
| Năng lượng và quãng đường | Mana, số bước về cửa trên sàn tĩnh, mana dư nếu về ngay, thời gian ước lượng đi lấy và về, phần thiếu so với mana. |
| Ca và mục tiêu | Thời gian còn lại, giá trị giỏ, giá trị mục tiêu, có ở cửa hay không, khoảng cách lửa tới cửa và tới điểm lấy. |
| Trạm | Thời gian chờ ước lượng từ lượng pin các xe tại trạm, số xe đang về sạc, phần thời gian ca vượt mana còn lại. |
| Hành động | Tiếp tục hoặc sạc và năm tích tương tác với mana dư, thiếu năng lượng, hàng chờ, vị trí cửa và giá trị giỏ. |

[Mã huấn luyện](experiments/train_p5e.py) lấy mẫu 48 chuyển tiếp từ bộ nhớ tối đa 6.000. Mạng trực tuyến chọn hành động ở lần quyết định tiếp của cùng xe. Mạng đích ước lượng Q tại hành động đó. Mục tiêu là phần thưởng tức thời cộng 0,97 lần ước lượng kế tiếp, bỏ phần tương lai khi kết thúc. Adam dùng tốc độ học 0,001. Mạng đích đồng bộ sau 80 lần cập nhật.

Phần thưởng học lấy 80% biến động điểm xe và 20% biến động điểm đội, chia 100. Tín hiệu tạm thêm 0,97 × Φ_mới − Φ_cũ với Φ = 0,004 × giá trị giỏ và Φ cuối bằng 0. Mỗi yêu cầu sạc bị trừ 0,05. Chuyển tiếp cuối trừ thêm 0,45 nếu xe cạn pin. Các hệ số này chỉ dùng khi học.

### Cách tách dữ liệu và đối chứng

| Bước | Dữ liệu | Kết quả |
| --- | --- | --- |
| [Học](results/p5e_training.csv) | 384 ca ba xe, seed 60000–60383. Ba phần tư cháy xa để có nhiều chuyến đủ dài cần sạc. | 9.641 chuyển tiếp và 3.840 lần cập nhật. |
| [Chọn trọng số](results/p5e_validation.csv) | Seed 61000–61003 × hai kho × hai vùng, lặp lại cho bốn bản lưu. | Điểm cao nhất 201,575 sau ca 288. |
| [Hiệu chỉnh quyết định](experiments/tune_p5e.py) | Seed 61004–61011 × hai kho × hai vùng. [Bốn cặp điểm cộng](results/p5e_calibration.csv) gồm cả cặp 0, 0. | Chọn cộng 0,15 cho điểm sạc khi ở cửa và 0,06 khi ở trong kho. Điểm tiếp tục giữ nguyên. Trình phát hiển thị điểm sau hiệu chỉnh. |
| [Kiểm tra](results/p5e_charge.csv) | Seed 0–9 và 62000–62009 × hai kho × hai vùng × hai quy mô đội × ba chính sách. | 480 lượt, cùng 360 tick và 20 món mỗi ca. Dùng dữ liệu ca dài để so sánh cả ba dòng. |

Ở mức ba xe, 5E đạt 142,9575 điểm trên 40 ca cũ và 187,395 trên 40 ca mới. Hai mốc tương ứng của 5D gốc là 121,4225 và 173,3925. Khi gộp 80 ca, có trạm với quy tắc 50 mana giúp tăng 8,5575 điểm. Chọn lúc về bằng mạng đã hiệu chỉnh tăng thêm 9,21125 điểm. [Notebook 05E](notebooks/05e_tram_sac.ipynb) lấy mẫu theo cụm seed và phân tích từng vùng cháy. Đây là kết quả của một lần huấn luyện trên hai mặt bằng.

* [Seed 2, kho lớn](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5e&seed=2&tick=84) cho thấy R1 sạc từ tick 81, R3 chờ từ 82 đến 89 rồi sạc tới tick 97. Cuối ca, đội 5E đạt 401,4 điểm ròng so với 279 của 5D gốc.
* [Seed 3, kho nhỏ](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5e&size=60&seed=3&tick=28) có lần gọi về khi R3 còn 174 mana. Xe tới cổng sau 21 tick. Đội 5E kém 5D gốc 32,9 điểm trong ca này.
* [Seed 62000](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5e&seed=62000&tick=308) và [seed 62004](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5e&seed=62004&tick=284) là hai ca ba xe mà 5E vẫn cạn mana. Quãng đường tĩnh chưa thể đại diện hoàn toàn cho thời gian né tránh, thay đổi mục tiêu và chờ thực tế.

<a id="tang-5f"></a>
## 11. Tầng 5F · Từ giới hạn đội đến một lần fill

**Thử trước.** [Chọn kho lớn, seed 2](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5f&seed=2&tick=1). Tại tick 1, R2 nhận kiện cho ngăn (3, 115, 3). Tại tick 10, xe hoàn thành fill, được cộng 20 điểm vào phần nhập và nhận đích lấy kế tiếp. Giá trị giao vẫn bằng 0 cho đến khi xe thực sự giao. Màu tím chỉ đích cần fill, dấu ✓ cho biết đã nhập. Gantt thể hiện công việc vừa thực hiện, mũi tên là đích tiếp theo.

### Hàng nhập từ đâu?

Đây là giả định của thử nghiệm. Sáu kiện đã được đưa tới vùng chờ cạnh cửa chung trước ca. Chặng vận chuyển từ cửa nhập xa tới vùng chờ chưa được mô phỏng. [Bộ sinh](src/simulation/replenishment.py) lấy seed riêng bằng 900000 cộng seed ca, chọn ngăn cách cửa 4–22 ô theo Manhattan, mỗi tầng hai ngăn. D, E, F ứng với tầng 1, 2, 3. Đích nhập không trùng ngăn lấy dù có thể cùng cột kệ.

Xe trống nhận tối đa một kiện trước khi ra sàn. Kiện được rút khỏi danh sách chung. Xe phải đến đúng mặt kệ và nâng đủ thời gian theo tầng. Chỉ khi commit_fill thành công mới ghi tồn và điểm. Nếu hủy giữa đường, xe mang kiện về, trả lại khi tới cửa. Kiện đi cùng xe bị cháy hoặc mắc kẹt không tự xuất hiện lại. Hàng vừa fill không tạo đơn lấy mới. Khi hoàn thành fill, xe có thể đi lấy tiếp mà không cần quay lại cửa.

### Ba mạng học gì?

[Joint](src/planners/rl_dqn/joint.py) học ba hàm Q riêng trên cùng quỹ đạo. Mỗi mạng chấm một cặp trạng thái và hành động, qua một tầng ẩn ReLU rồi trả một số.

| Mạng | Đầu vào → ẩn | Thời điểm và hành động |
|---|---|---|
| Quy mô đội | 22 → 48 | Mỗi 15 tick, chọn từ 0 đến số xe chưa bị loại. Khi giảm giới hạn, ưu tiên gọi xe nhiều hàng, gần cửa về. |
| Công việc | 33 → 64 | Khi cần đích, chấm Q cho từng lựa chọn hợp lệ. Bổ sung cờ fill, tỷ lệ pin, dự trữ sau hành trình và tỷ lệ kiện còn lại vào 29 đặc trưng cũ. |
| Sạc | 20 → 48 | Khi nhận đích hoặc mỗi 16 tick trên đường tới kệ, nếu pin chưa đầy và thấp hơn số tick còn lại, so sánh Q tiếp tục với Q sạc. |

Phân công là quyết định lai. Điểm ghép việc lấy Q cộng 0,65 × giá trị / (4 + số tick đi vòng ước tính), trừ rủi ro lửa và trừ 50 nếu vượt ngân sách hoặc lửa quá sát. [Team](src/planners/rl_dqn/team.py) chọn tổ hợp không trùng ngăn, có phạt tập trung. D* Lite tính đường. [Bộ đặt chỗ](src/simulation/fleet.py) kiểm tra chung ô, đổi chỗ và người đi bộ. Giới hạn nhận việc có thể thấp hơn số xe thực tế trên sàn vì xe về vẫn cần đường đi.

[Huấn luyện](experiments/train_p5f.py) khởi tạo từ mạng quy mô 5D, bộ chọn việc cũ mở rộng và mạng sạc 5E. Mỗi mạng dùng bộ nhớ 6.000 mẫu, batch 48, Adam với tốc độ 0,0004, đồng bộ mạng đích sau 80 cập nhật. Mạng online chọn hành động kế tiếp, mạng đích định giá hành động đó. Mục tiêu Double-DQN bằng phần thưởng cộng 0,97 lần giá trị kế tiếp, bằng phần thưởng nếu đã kết thúc. Đầu việc phối hợp 70% điểm xe với 30% điểm đội, đầu sạc dùng 80% và 20%, đầu quy mô xét cả đội. Phần thưởng còn xét thay đổi giá trị giỏ, phạt yêu cầu sạc và phạt xe ở trạng thái cạn. Điểm công bố tách khỏi phần thưởng học.

384 ca ba xe từ seed 70000–70383 sinh 9.216 chuyển tiếp quy mô, 7.838 phân công và 7.809 sạc. Mỗi mạng cập nhật 1.920 lần trong toàn đợt. Kiểm tra mỗi 96 ca trên seed 71000–71003, chọn mốc 192 có 0 xe chạm 0 và 202,328 điểm/ca. Có 4 lượt xe chạm 0 trong tập huấn luyện trong quá trình khám phá. Điều kiện không cạn pin được kiểm tra riêng sau khi chốt trọng số.

### Vì sao vẫn cần dự phòng?

[Trạm](src/simulation/station.py) chỉ nạp khi xe đã về cửa. Bản dự phòng yêu cầu sạc nếu mana ≤ khoảng cách ngắn nhất trên sàn tĩnh + 18, kể cả khi mạng đề xuất tiếp tục. Thêm [quy tắc ưu tiên cửa](src/simulation/dock_priority.py) khi suy luận sau khi quan sát seed 71002. Nếu một xe đang đi ra bị đẩy ngược về ô cửa do nhường, còn xe về cách tối đa ba bước, xe ở cửa phải hoàn tất bước về và xếp hàng lại. Không dịch chuyển xe giữa đường. Quãng tĩnh không dự đoán đường vòng do lửa, nên 18 mana là biên dự phòng thực nghiệm.

**Đọc kết quả.** [960 lượt](results/p5f_joint.csv) dùng hai kho, hai vị trí cháy, 20 seed (0–9 và 62000–62009), một hoặc ba xe, hai loại công việc và ba chính sách. Tất cả trường cũ của 160 ca chỉ lấy 5E khớp [bản lưu](results/p5e_charge.csv). Cột zero đếm xe từng chạm 0, kể cả khi có thể nạp ngay. Cột depleted chỉ đếm xe bị loại do cạn pin. Bản 5F thuần có 44 lượt xe chạm 0. Bản dự phòng không có lượt nào, với 101 yêu cầu sạc bắt buộc và 33 lần giải phóng cửa. Hai biện pháp được đánh giá cùng nhau.

| Ba xe, chênh lệch 5F dự phòng so với đối chứng | Cháy xa | Cháy gần | Chung | Thắng / hòa / thua |
|---|---:|---:|---:|---:|
| Chỉ lấy so với 5E | −13,58 | +30,10 | +8,26 | 29 / 3 / 48 |
| Lấy và fill so với 5E + Fill | −23,16 | +17,28 | −2,94 | 25 / 3 / 52 |

Khi lửa gần, số xe bị cháy giảm, nhưng 5F cũng giữ cả đội ngoài sàn 6/40 ca mỗi loại việc so với 3/40 của 5E. Khi lửa xa, ở chế độ hỗn hợp 5F giao 382,05 điểm/ca, thấp hơn 402,28 của 5E + Fill. [80 ca bổ sung](results/p5f_stress.csv) chỉ chạy 5F dự phòng để kiểm tra pin. Kết quả 0 xe cạn và pin thấp nhất 16 trên 400 ca không bảo đảm cho mọi bố trí, tốc độ cháy hay thời gian chờ.

<a id="tang-5g"></a>
## 12. Tầng 5G · Chọn đúng chuyến và giữ đường về

**Xem hai quyết định khác nhau.** [R2 ở tick 128](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5g&size=60&seed=2&tick=128) có 74 mana, đường tĩnh về cửa dài 56 bước. Dự phòng 18 mana kích hoạt yêu cầu sạc. Xe phải chạy về và xếp sau các xe đến trước. [R2 ở tick 23 của ca khác](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5g&size=60&fire=near&seed=0&tick=23) được gọi về do rủi ro lửa. Thu xe vì lửa không tự động tạo yêu cầu sạc.

### Mạng đã học và các quy tắc bổ sung

[Huấn luyện](experiments/train_p5g.py) bắt đầu từ ba mạng 5F. Chia đều 240 ca cho hai cỡ đội và hai loại việc trên cả hai kho, vùng cháy gần và xa. Mỗi mạng có bộ nhớ tối đa 6.000 mẫu và lấy 48 mẫu mỗi lần cập nhật. Dùng Adam với bước học 0,00022, hệ số chiết khấu 0,97. Mỗi 80 cập nhật sao chép mạng online sang mạng đích. Ba mạng học cùng quỹ đạo với mục tiêu Double-DQN ở mục 11. Qua 240 ca, mỗi mạng cập nhật 1.200 lần. Mốc được chọn sau 160 ca, tương ứng 800 cập nhật mỗi mạng.

| Thành phần | Cách quyết định khi chạy |
|---|---|
| Số xe | Cứ 10 tick, cộng ưu tiên chạy song song vào Q khi lửa xa cửa, trừ phạt ùn tắc. Lửa cách cửa tối đa 7 ô thì phạt 10 điểm cho mọi lựa chọn xuất xe. Ở 8–15 ô phạt mức trên một xe, ở 16–25 ô phạt mức trên hai xe. Đây là điểm phạt, xe đang về vẫn ở trên sàn. |
| Nhận việc | BFS tính khoảng cách qua lối kệ, chọn mặt kệ theo tổng quãng đi và về. Loại việc quá thời gian hoặc vượt 182 mana, loại việc giữa đường nếu không đủ cả 18 mana dự trữ. Tại cửa, việc vượt mức pin hiện tại bị trừ điểm để xe có thể chọn sạc. |
| Ghép việc | Điểm bắt đầu bằng 0,28 × Q. Cộng (giá trị + 8 nếu fill) / (5 + số tick đi vòng), trừ chi phí gần xe khác và nguy cơ lửa. Khoản 8 chỉ dùng xếp hạng. Mỗi fill vẫn ghi đúng 20 điểm. D* Lite xử lý đường động và bộ đặt chỗ ngăn va chạm. |
| Sạc | Tại cửa, điều chỉnh điểm sạc bằng min(1, (nhu cầu gồm dự phòng + 30 − mana) / 100). Trên đường trừ 0,28 để hạn chế bỏ dở chuyến. Kiểm tra dự phòng và quyền ưu tiên vào cửa của 5F vẫn hoạt động. |

**Đường về có bị cắt không?** [Mã quyết định](src/planners/rl_dqn/budget.py) loại đích cách lửa dưới ba ô, đường tới kệ kể cả nâng dài hơn bốn lần khoảng cách từ mặt kệ tới lửa hoặc cả chuyến dài hơn bốn lần khoảng cách từ cửa tới lửa. Khi lửa cách cửa tối đa 25 ô, xe kiểm tra từng ô trên một đường ngắn nhất từ mặt kệ về cửa. Gọi t là thời gian từ hiện tại đến ô đó nếu làm xong việc, d là khoảng cách Manhattan từ ô tới lửa hiện tại. Nếu **5d < t + 4**, xe bỏ phương án hoặc được gọi về ngay. Phép tính lặp từng tick khi đang làm việc. Mô hình chỉ dùng đám cháy hiện tại. Đường thực tế có thể thay đổi do người đi bộ, xe khác và lửa mới.

### Tách huấn luyện và kiểm chứng

| Seed | Mục đích | Kết quả |
|---|---|---|
| 80000–80239 | [Huấn luyện](results/p5g_training.csv) | 8.640 chuyển tiếp quy mô, 3.381 phân công và 3.624 sạc |
| 81000–81002 | [Chọn trọng số](results/p5g_validation.csv) | Mốc 160 cao nhất trong ba mốc cùng không chạm 0 |
| 81500–81507 | [Hiệu chỉnh giới hạn đội](results/p5g_gate.csv) | Phương án 2 đạt 42,59 điểm/ca |
| 81600–81605 | [Hiệu chỉnh đường về](results/p5g_corridor.csv) | Trong 48 ca mỗi cấu hình, hệ số 5 đạt 81,45 điểm/ca, một xe cháy. Khi tắt kiểm tra có 29 xe cháy và 9,74 điểm/ca |
| 0–9 và 62000–62009 | [So sánh gốc](results/p5g_budget.csv) | Cùng bộ phát lại với 5E và 5F |
| 82000–82009 | [Kiểm tra lại](results/p5g_recheck.csv) | Bản đầu kém 5E 0,375 điểm/ca ba xe hỗn hợp. Bản cuối hơn 37,6275 điểm. Bộ này đã giúp phát hiện rủi ro, không còn là bộ độc lập |
| 83000–83009 | [Kiểm chứng độc lập](results/p5g_unseen.csv) | Cố định chính sách trước khi chạy cả ba phương án. Đội ba xe hơn 5E 47,77 điểm khi chỉ lấy và 48,54 điểm khi có fill |

[Bản lưu trước khi thêm kiểm tra đường về](results/p5g_before_corridor.csv) gồm 1.440 dòng của cả ba phương án. Không cộng lại vào kết quả cuối. Tác dụng của kiểm tra đường về có thể so trên cùng seed, cùng trọng số bằng [notebook](notebooks/05g_toi_uu_dieu_phoi.ipynb). So sánh 5G với 5F đo thay đổi của cả hệ thống, không tách riêng tác dụng của mạng.

### Đọc đúng điểm số

Trong 80 ca ba xe chỉ lấy, 5G thắng 49, hòa 5, thua 26 so với 5E. Khi kiêm fill, 5G thắng 43, hòa 3, thua 34. So với 5F, mỗi chế độ đều có 66 thắng, 3 hòa, 11 thua. **Cháy xa và lấy kèm fill** chỉ tăng 0,48 điểm/ca so với 5E. **Cháy gần** tăng 67,67 điểm/ca. Ở bộ gốc ba xe, 5G có một xe cháy trong mỗi chế độ, đồng thời có 6 ca chỉ lấy và 4 ca hỗn hợp không xuất xe. Không chạm 0 mana khác với luôn hoàn thành công việc hoặc tránh được lửa.

Mở dashboard, chọn một chính sách để đổi phát lại. Thẻ trên bản đồ luôn so sánh 5G với hai mốc trong phạm vi đã chọn. Dòng chênh lệch cạnh bảng so chính sách đang phát với đối chứng được chọn. Dữ liệu seed bổ sung có bảng tổng hợp riêng, không có phát lại từng tick.

<a id="tang-5h"></a>
## 13. Tầng 5H · Tăng giá trị thực giao và tránh mất xe

[Xem ca kho 120 × 60, seed 62002, tick 58](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5h&mode=mixed&size=120&fire=near&seed=62002&count=3&tick=58&scope=case&policy=5G%20Double-DQN). R3 của 5G cháy trên đường đi fill. Đổi sang 5H tại cùng tick. Cuối ca, cả hai giao 9 điểm hàng. 5H giữ cả đội và hoàn thành bốn kiện fill so với hai kiện của 5G. Ví dụ này cho thấy vì sao phải báo cáo riêng giá trị giao, số kiện fill và xe bị mất.

### Mạng chấm điểm chuyến hàng

[Ba mạng](experiments/train_p5h.py) bắt đầu bằng trọng số 5G. Đầu quy mô có 22 đầu vào, đầu sạc 20. Đầu phân công tăng từ 33 lên 37, đặt trọng số ban đầu của bốn đặc trưng mới bằng 0. Các đặc trưng mới gồm giá trị trên thời gian tăng thêm, giá trị nhóm, thời lượng nhóm và biên thời gian trước khi lửa đe dọa hành trình. Mạng online chọn hành động kế tiếp, mạng đích định giá. Mỗi mạng có 1.200 cập nhật trong đợt học. Chọn mốc 160, tương ứng 800 cập nhật mỗi mạng.

[Hàm bundle](src/planners/rl_dqn/delivery.py) xét đích đầu và tối đa hai lần lấy tiếp theo trong sức chứa còn lại. Xe chỉ giữ chỗ đích đầu, sau đó xét lại khi tới kệ. Chi phí gồm quãng đi theo BFS, nâng hàng, chặng giữa các kệ và đường về. Loại tổ hợp vượt ngân sách hoặc vượt biên của đích tiếp theo. Khi ghép việc, mạng kết hợp 0,22 × Q với tỷ lệ giá trị trên thời gian, ưu tiên các chuyến có thể lấy thêm hàng và phạt chồng lấn. Khoản 15 cho một kiện fill chỉ dùng ước lượng ưu tiên. Khi tính điểm cuối ca, fill đúng ngăn vẫn nhận 20, không cộng vào giá trị giao.

So với 5G, tín hiệu học cộng thêm 0,6 lần giá trị giao, trừ 0,4 lần giá trị fill và trừ thêm 300 khi mất xe. Cách chọn mốc ưu tiên tổng số xe cháy và chạm 0 nhỏ nhất, rồi xét giá trị thực giao, cuối cùng xét điểm tổng. Chính sách triển khai phối hợp các mạng với quy tắc hành trình. Không thể quy riêng mức tăng cho thay đổi trọng số.

### Kiểm tra khi đi, nâng và quay về

1. FireField cập nhật khoảng cách Manhattan tới ô cháy gần nhất từ các ô đã quan sát. Xe không dùng kịch bản cháy tương lai để quyết định.
2. Tính một đường tĩnh đến mặt kệ và về cửa. Ở mỗi ô, cộng thời gian đi và nâng đã dự kiến tới đó. Biên bằng hệ số dự báo nhân khoảng cách tới lửa, trừ thời gian này. Hệ số là 5 nếu lửa cách cửa tối đa 25 ô và 6 nếu xa hơn. Loại việc hoặc gọi về nếu biên dưới 5 tick. Khi đang làm việc và lửa chỉ còn cách xe hai ô, xe cũng quay về.
3. Tổng chuyến dự tính không quá bốn lần khoảng cách từ cửa đến lửa. Đi và nâng không quá bốn lần khoảng cách từ mặt kệ đến lửa. D* Lite tránh vùng hai ô quanh lửa khi đi lấy hoặc fill. Khi về, xe ưu tiên chừa một ô. Nếu phải đợi hoặc đi vòng hơn hai bước, xe thử lại đường qua các ô chưa cháy. Bước thực tế vẫn qua cơ chế đặt chỗ chung.
4. Giữ dự phòng 18 mana và một cổng sạc. 18 là ngưỡng yêu cầu sạc theo đường tĩnh. Mức thực có thể thấp hơn do chờ, nhường và đường vòng. Pin thấp nhất đo được là 16.

### Các bộ thực nghiệm

| Seed | Mục đích |
|---|---|
| 90000–90239 | [240 ca học](results/p5h_training.csv), gồm 8.640 chuyển tiếp quy mô, 3.135 phân công và 3.190 sạc |
| 91000–91002 | [Chọn mốc](results/p5h_validation.csv) trên 48 ca mỗi mốc |
| 92000–92005 | [Thử bốn cấu hình](results/p5h_calibration.csv), mỗi cấu hình 96 ca. [Cấu hình ban đầu](configs/p5h_selected.json) chưa đủ an toàn |
| 0–9, 62000–62009, 82000–82009, 83000–83009, 93000–93009 | [Bản đầu](results/p5h_first.csv) có 32 lượt xe 5H cháy. Sau phân tích đường vòng, dùng [quy tắc thoát](configs/p5h_safety.json) và chạy lại [800 cặp](results/p5h_delivery.csv). Các seed này đã được xem trong quá trình phát triển |
| 92500–92507 | [Thử bốn mức ưu tiên](results/p5h_priority.csv) khi cháy xa. Chọn [hệ số theo số xe](configs/p5h_priority.json) cho nhóm hàng xa trong 150 tick đầu và cơ hội lấy thêm trong chuyến |
| 94000–94009 | [160 cặp độc lập](results/p5h_unseen.csv), chạy cả 5G và 5H sau khi cố định cấu hình |

Trong 40 ca ba xe độc lập mỗi chế độ, giá trị giao tăng từ 239,125 lên 240,95 khi chỉ lấy, từ 224,45 lên 235,625 khi kiêm fill. Với một xe, mức tăng tương ứng là 0,65 và 1,90 điểm/ca. Phần lớn ca chỉ lấy của ba xe trên bộ độc lập có cùng kết quả giao (25 hòa, 8 thắng, 7 thua). Đây là chênh lệch trung bình quan sát được, chưa chứng minh chắc chắn ưu thế cho mọi kho.

[Notebook 05H](notebooks/05h_giao_hang_va_an_toan.ipynb) trình bày giá trị giao theo từng cặp, năng lượng và trường hợp xe cháy. Bảng trên cùng dashboard tính theo phạm vi phát lại đang chọn. Bảng cuối tách dữ liệu kiểm chứng và có dòng gộp 240 ca mỗi chính sách cho từng quy mô đội và loại việc.

<a id="tang-5i"></a>
## 14. Tầng 5I · Một xe có nên nhận thêm kiện fill?

[Dashboard 5I](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5i) · [Thực nghiệm 05I](notebooks/05i_gom_hang_va_fill.ipynb) · [Bộ điều phối](src/planners/rl_dqn/paired.py)

### Cùng một kho, cách ước lượng chuyến khác nhau

Một xe rời cửa được mang tối đa một kiện nhập. Đặt xong kiện này, xe có thể lấy tối đa ba món để giao về cửa. Khi đánh giá một đích fill, 5H chỉ xét tiếp tối đa hai món. 5I xét cả giỏ. Danh sách lấy có 20 món, sáu kiện nhập có đích riêng. Luật hết hàng, người đi bộ, cháy lan, trạm sạc một cổng và thời hạn 360 tick giữ nguyên.

Hàm `routes` sinh các hoán vị không lặp của các đích lấy khả dụng, giới hạn bởi số chỗ trống. Với 20 đích và giỏ trống, có 20 + 380 + 6.840 = 7.240 chuỗi. Hàm `tours` dùng khoảng cách dọc lối đi do BFS tính và lưu đệm. Thêm điểm fill F trước điểm lấy đầu P làm tăng thời gian một lượng

`Δt = d(x,F) + nâng(F) + d(F,P) − d(x,P)`.

Nếu chỉ fill, thời gian tăng bằng toàn bộ chuyến khứ hồi. Thời điểm phục vụ từng điểm lấy cùng lùi đi Δt. Phương án phải còn kịp về cửa, đủ pin dự trữ và đủ biên lửa ước tính cho mỗi điểm. Tại cửa, phép ước lượng cho phép sạc đầy trước khi đi. Quyết định xuất xe còn phụ thuộc vào pin thực tế và mạng sạc.

Với V là giá trị các món lấy dự kiến, F là số kiện nhập (0 hoặc 1), T là thời gian chuyến tính cả đường về và B là thời gian về thẳng từ vị trí hiện tại, điểm tốc độ là

`R = (V + 20 × F) / (24 + max(1, T − B))`.

5I chọn ước lượng R tốt nhất cho mỗi đích đầu, chấm việc bằng 0,22 × Q cộng R và các hiệu chỉnh cho giá trị tức thời, khoảng cách đến xe khác, thời gian tăng, pin và ưu tiên gom hàng của 5H. Chỉ đích đầu được giữ chỗ. Sau khi hoàn thành, xe tính lại với tồn kho và mặt lửa vừa quan sát. Một chuỗi dự kiến có thể bị hủy. Mỗi kiện fill thực sự đặt đúng ngăn được 20 điểm. Chỉ hàng lấy đã giao tại cửa mới tính vào giá trị giao.

### Học và chọn cấu hình

1. [Huấn luyện](experiments/train_p5i.py) kế thừa ba mạng 5H. Mạng phân công giữ 37 biến và thêm số món dự kiến chia 3, Δt chia 200 và V chia 150. Khởi tạo trọng số mới bằng 0. Điểm trạng thái học phân công tăng thêm giá trị fill thực hiện so với 5H. Mạng online chọn hành động kế tiếp và mạng đích đánh giá hành động đó. Ba mạng phân công, điều phối và sạc đều cập nhật 1.200 lần trong [240 ca](results/p5i_training.csv).
2. [Xác thực](results/p5i_validation.csv) tại các mốc 80, 160, 240 trên cùng 64 ca. Tối thiểu hóa số xe cháy cộng số xe chạm 0, sau đó tối đa hóa trung bình của `w × (giao + 20 × fill)`, w bằng 2 cho một xe và 1 cho ba xe. Mốc 240 thắng. Khi báo cáo, mỗi ca tính một lần.
3. [Hiệu chỉnh đường vòng](results/p5i_calibration.csv) trên 96 ca một xe, seed 102000–102023. Khi có lựa chọn lấy hàng, trừ `λ × max(0, Δt − 2)` khỏi điểm nhận fill. Trong bốn mức 0, 0,045, 0,085 và 0,14, mức 0,14 thắng theo an toàn rồi đến `giao + 4 × fill`. Hệ số 4 chỉ dùng khi hiệu chỉnh để ưu tiên giữ giá trị giao. Điểm tổng vẫn dùng 20.
4. [Hiệu chỉnh theo tình huống](results/p5i_solo.csv) trên 96 ca khác, seed 103000–103023. Thử bốn cấu hình cho một xe lấy kèm fill. Trong nhóm ít sự cố nhất, chỉ đổi cấu hình mặc định khi mức tăng trung bình vượt một sai số chuẩn của chênh lệch ghép cặp, hoặc khi cấu hình mặc định có nhiều sự cố hơn. Đây là quy tắc chọn cấu hình. Kho 60 × 30 lửa ban đầu ở xa cửa đổi hệ số b của `b × 10 / (10 + Δt)` từ +0,23 sang −0,22. Ba nhóm khác giữ nguyên. Không chọn theo từng seed.

### Kết quả và giới hạn

Với một xe lấy kèm fill, thử đầu trên 240 ca cũ đạt 2,63 kiện nhưng chỉ giao 180,24 điểm. Phạt đi vòng đưa giá trị giao lên 181,83. Sau khi cân bằng theo tình huống, kết quả là 184,88 điểm và 1,97 kiện so với 182,48 và 1,75 của 5H. Trên 40 cặp mới, 5I đạt 179,90 điểm và 1,95 kiện so với 178,70 và 1,65 của 5H.

| Một xe lấy + fill, 70 cặp mỗi dòng | Δ giao | Δ fill | Δ điểm tổng |
|---|---:|---:|---:|
| 60 × 30, lửa xa | +10,81 | −0,36 | +3,44 |
| 60 × 30, lửa gần | −1,77 | +0,27 | +3,74 |
| 120 × 60, lửa xa | −0,17 | +1,00 | +19,97 |
| 120 × 60, lửa gần | +0,04 | +0,01 | +0,31 |

Trong 280 cặp trên, 51 ca tăng giá trị giao, 193 hòa, 36 giảm. Có 12 ca tăng cả hai chỉ số, 26 ca tăng fill nhưng giảm giá trị giao. Với ba xe lấy kèm fill, trung bình gộp tăng 1,02 điểm giao và 0,16 kiện. Riêng 40 cặp mới, giá trị giao giảm 0,925 dù số kiện tăng 0,10.

Công thức tổng là `giao + 20 × fill − 100 × xe cháy − 0,1 × mana dùng`. Gộp đều bốn nhóm, điểm tổng từ 213,83 lên 219,06, mana dùng từ 291,85 xuống 284,93. Mỗi chính sách có 76 ca không xuất xe trong 1.120 ca. Hai bên đều không mất xe do lửa hoặc pin, pin còn ít nhất 16/200. Biên lửa kiểm tra mỗi tick và ngưỡng dự phòng 18 mana kích hoạt yêu cầu về sạc. Chờ người hoặc tránh xe có thể tiêu thêm pin. Đây là quan sát trong mô phỏng, chưa bảo đảm cho mọi diễn biến lửa.

<a id="tang-5j"></a>
## 15. Tầng 5J · Cân bằng hai mục tiêu cho cả hai đội

[Dashboard 5J](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5j#balance) · [Notebook 05J](notebooks/05j_can_bang_giao_va_fill.ipynb) · [Mã phân công](src/planners/rl_dqn/balanced.py)

### Quyết định lấy trực tiếp hay ghé kệ nhập

Khi lửa ở xa cửa, ba xe của 5I đã fill đủ sáu kiện trên 140 ca hỗn hợp cũ. Muốn tăng số kiện trung bình, đội cần tận dụng thêm thời gian khi lửa ở gần. Một xe thì cần giữ cơ hội lấy đủ giỏ có giá trị cao, nhất là khi việc nhập phát sinh một vòng xa.

5J giữ bộ sinh chuỗi 5I. Xe có thể đưa một kiện từ cửa tới kệ rồi lấy tối đa ba món. Gọi V và T là giá trị hàng lấy dự kiến và thời gian khứ hồi của ứng viên. V₀ và T₀ thuộc giỏ lấy trực tiếp có điểm tốc độ cao nhất. Nếu không có việc lấy hợp lệ thì hai giá trị tham chiếu bằng 0. Mạng phân công nhận thêm sáu biến, nâng số đầu vào từ 40 lên 46.

| Biến thêm | Ý nghĩa |
|---|---|
| (V − V₀) / 150 | Giá trị lấy thêm hoặc bỏ lỡ |
| (T − T₀) / 200 | Thời gian thay đổi |
| (mana − T) / 200 | Pin dự kiến sau chuyến trước khi tính sạc |
| min(1, (360 − tick − T) / 200) | Thời gian dự phòng cuối ca |
| Fill cạnh tranh với việc lấy | Bằng 1 khi đang xét kiện nhập và còn lựa chọn lấy |
| min(đã giao, giá trị đã fill) / 120 | Phần giá trị đã thực hiện ở cả hai luồng |

Điểm chấm việc kết hợp Q của mạng với ước lượng thời gian và giá trị của 5I. 5J cộng thêm trọng số theo V, trừ phần giá trị bị mất và thời gian tăng khi ghép fill. Ở cửa, trừ thêm 0,25 nếu cả chuỗi dự kiến cộng 18 mana dự trữ vượt pin hiện có. Mỗi lần chỉ đặt chỗ cho một đích. Mạng sạc vẫn so sánh tiếp tục và về trạm. D* Lite lập lại đường khi có vật cản.

Khi ba xe làm cả hai việc và lửa xuất phát gần cửa, nếu đã có xe khác trên sàn và còn việc lấy, điểm fill tăng thêm `1,25 × 12 / (12 + bước đi + tick nâng)`. Kiện gần nhận nhiều ưu tiên hơn. Ngưỡng hạn chế số xe theo khoảng cách lửa thay đổi thành 4, 6 và 8 ô. Chỉ dùng trạng thái hiện tại và vùng cháy ban đầu để quyết định.

### Học, hiệu chỉnh và bảo vệ xe

- [Huấn luyện](experiments/train_p5j.py) tiếp ba mạng từ 5I trên 240 ca, 1.200 cập nhật mỗi mạng. Các hàng trọng số mới ban đầu bằng 0. Điểm trạng thái dùng khi học cộng thêm `0,35 × min(đã giao, giá trị đã fill)`. Double-DQN dùng mạng online để chọn hành động kế tiếp và mạng đích để định giá. Điểm tổng báo cáo giữ nguyên công thức của 5I.
- [Xác thực](results/p5j_validation.csv) tại 80, 160 và 240 trên 80 ca mỗi mốc. So với [5I trên cùng 40 ca hỗn hợp](results/p5j_control.csv), tính bốn tỷ lệ thay đổi bằng trung bình mới chia trung bình cũ rồi trừ 1. Ưu tiên số xe cháy cộng số xe chạm 0 thấp nhất, rồi cực đại hóa tỷ lệ thấp nhất, sau đó xét trung bình bốn tỷ lệ và điểm tổng. Chọn mốc 160. Cả 160 và 240 còn giảm 1,23% ở chỉ số yếu nhất trước hiệu chỉnh.
- [Hiệu chỉnh](experiments/tune_p5j.py) trên seed 112000–112011. Ghép ba cấu hình lửa gần với ba cấu hình lửa xa cho từng quy mô đội. Chọn theo an toàn rồi mức tăng thấp nhất của giao và fill. Bộ đầu trên 280 ca cũ của ba xe hỗn hợp tăng giá trị giao lên 247,92 nhưng chỉ đạt 3,97 kiện/ca so với 4 của 5I.
- [Kiểm tra bổ sung](experiments/near_p5j.py) trên 56 ca ba xe lửa gần, seed 113000–113027. Trong năm cấu hình, ưu tiên ít sự cố, tiếp đến tối thiểu hóa `max(0, −Δgiao) + 20 × max(0, 0,15 − Δfill)`, sau đó xét `Δgiao + 10 × Δfill`. Cấu hình 3 thắng. Đây là mục tiêu hiệu chỉnh riêng cho vùng gần cửa.
- Bộ lọc sơ bộ cho phép tổng thời gian chuyến tới 5 lần khoảng cách từ lửa tới cửa, so với 4 của 5I. Vẫn kiểm tra biên lửa ít nhất 5 tick dọc đường đi, lúc nâng và đường về dự kiến. Xe thu hồi nếu biên không đạt hoặc cách lửa tối đa hai ô. Ngưỡng về sạc là khoảng cách tĩnh tới cửa cộng 18 mana. Nhường đường và chờ người có thể tiêu thêm pin. Không thay đổi quy luật lan lửa, giới hạn giỏ, lượng hàng hay chi phí.

### Kết quả theo cặp ca lấy kèm fill

Mỗi dòng có 100 cặp. Δ bằng 5J trừ 5I. Điểm tổng bằng giá trị đã giao cộng 20 cho mỗi kiện fill, trừ 100 cho mỗi xe cháy và 0,1 cho mỗi mana đã dùng.

| Xe | Kho | Lửa | Δ giao | Δ fill | Δ tổng |
|---|---|---|---:|---:|---:|
| 1 | 60 × 30 | Xa | −2,81 | +0,93 | +15,680 |
| 1 | 60 × 30 | Gần | +2,63 | −0,01 | +2,418 |
| 1 | 120 × 60 | Xa | +7,14 | −0,46 | −2,276 |
| 1 | 120 × 60 | Gần | +0,10 | 0,00 | +0,098 |
| 3 | 60 × 30 | Xa | +5,83 | 0,00 | +6,039 |
| 3 | 60 × 30 | Gần | +0,15 | +0,27 | +5,469 |
| 3 | 120 × 60 | Xa | +2,16 | −0,01 | +2,314 |
| 3 | 120 × 60 | Gần | −0,87 | +0,06 | +0,502 |

Một xe tăng cả hai chỉ số trong 23/400 cặp và tăng fill nhưng giảm giao trong 29 cặp. Ba xe có 6 và 12 cặp tương ứng. Số ca còn lại bao gồm các ca bằng nhau ở ít nhất một chỉ số. Ở seed 2 kho nhỏ, một xe lửa xa giao 342 thay vì 321 điểm, fill 2 thay vì 1 kiện. Ba xe lửa gần giao 106 thay vì 82 điểm, cũng tăng từ 1 lên 2 kiện.

[480 cặp mới](results/p5j_unseen.csv) gồm 10 seed đầu có xem kết quả sơ bộ và 20 seed cuối chạy sau khi chốt cấu hình. Giữ cả 30 seed trong báo cáo. Trên 20 seed cuối, một xe tăng 2,10 điểm giao và 0,10 kiện, ba xe tăng 3,575 điểm giao và 0,0875 kiện mỗi ca. Trong chế độ chỉ lấy, ba xe giảm 0,1625 điểm/ca trên cả 100 seed.

[Notebook](notebooks/05j_can_bang_giao_va_fill.ipynb) lấy mẫu lại 5.000 lần theo cụm seed, giữ cặp chính sách và các tình huống của cùng seed đi cùng nhau. Khoảng phân vị 95% cho Δ giao ba xe là −0,073 đến +3,700 điểm/ca, nên mức tăng trung bình chưa đủ chắc chắn để khẳng định ưu thế ổn định. Trên 1.600 ca 5J có 110 ca không xuất xe, pin thấp nhất 16/200, không ghi nhận xe cháy hay chạm 0. Kết quả chỉ áp dụng cho các ca mô phỏng đã chạy.

<a id="tang-5k"></a>
## 16. Tầng 5K · Chọn lối về và ghép việc

**Một ca diễn ra thế nào?** Giữ nguyên giới hạn 360 tick, 200 mana mỗi xe, một cổng sạc, giỏ ba kiện, 20 kiện cần lấy và tối đa sáu kiện fill. Lấy hàng chỉ đóng góp giá trị giao khi hàng về cửa. Fill tính theo kiện đã đưa lên kệ. Tách hai thước đo để một kiện fill không che mất phần giá trị giao bị giảm.

### Quyết định ở mỗi tick

1. [Bộ điều phối 5K](src/planners/rl_dqn/corridor.py) kế thừa ba mạng Double-DQN của 5J cho quy mô đội hoạt động, phân công và sạc. Mạng phân công tăng từ 46 lên 50 đầu vào. Bốn biến mới là phần pin còn lại sau chi phí dự tính và dự phòng, thời gian làm việc thêm so với về thẳng, tỷ số quãng về trên khoảng cách tới lửa có làm trơn và khả năng ghép một kiện fill với chuyến hiện tại.
2. Điểm phân công cộng ưu tiên cho việc lấy ở xa khi xe đang chờ xuất phát và lửa cách cửa hơn 25 ô. Với fill, điểm cộng giảm tuyến tính theo chi phí đi thêm, về 0 ở 15. Việc ghép này giúp tận dụng chiều đi tới kệ.
3. Khi lửa khởi phát gần cửa và biên an toàn dự kiến dưới 5 tick, xe thử tìm đường từ đầu kia của mỗi chặng rồi đảo lại. Hai đường ngắn nhất có thể trùng nhau. Với mỗi lối, xe lấy giá trị nhỏ nhất của **nhịp lan × khoảng cách tới lửa hiện tại − thời gian tới ô**, tính cả thời gian nâng tại kệ và chặng về. Xe ưu tiên lối có biên lớn hơn, trừ thêm biên dự phòng khi nhận việc. Mỗi bước vẫn phải qua kiểm tra vùng cấm và phân xử xung đột chung. Khi không chọn được bước thay thế, xe dùng lại luồng D* Lite của tầng trước.
4. Dự phòng khi nhận việc giữ ở 18 tick nếu lửa khởi phát gần. Khi lửa khởi phát xa, ngưỡng là 12, riêng ba xe lấy + fill là 10. Đây là ngưỡng dự báo khi nhận việc. Chờ tại lối giao nhau hoặc đổi đường có thể làm pin thực tế xuống thấp hơn.

### Huấn luyện và đánh giá

- [Huấn luyện](experiments/train_p5k.py) tiếp 240 ca từ 5J với seed 120000–120239. Cứ 80 ca, đánh giá trên 80 tình huống từ seed 121000–121004. Ưu tiên ít sự cố nhất rồi tối đa hóa mức tăng tương đối thấp nhất trong năm mục tiêu. So sánh mức tăng trung bình và điểm tổng khi hòa. Bản sau 80 ca được chọn. Mỗi mạng đã cập nhật 400 lần ở mốc này.
- [Hiệu chỉnh](experiments/tune_p5k.py) trên seed 122000–122011 chọn tham số theo số xe, chế độ và vùng khởi phát. Sau khi quan sát điểm yếu của một xe trong lần chạy thử trên bộ cũ, [thử thêm năm cấu hình](experiments/solo_p5k.py) khi lửa xa trên seed 123000–123023. Ghép lựa chọn của hai bản đồ theo thứ tự ít sự cố, ít thiếu hụt fill so với 5J rồi giá trị giao cao. Chỉ cấu hình bản đồ nhỏ thay đổi. Vì vậy cần đọc riêng nhóm seed mới.
- [Đối chiếu](experiments/run_p5k.py) trên 100 seed cũ dùng lại kết quả 5J và 30 seed mới 124000–124029 chạy cả hai phiên bản. Mỗi seed cho 16 cặp từ hai bản đồ, hai vùng lửa, hai quy mô đội và hai chế độ. Tính cả ca không xuất xe. Dashboard có thể phát lại 80 ca mỗi nhóm và mỗi phiên bản. Bảng năm mục tiêu dùng cả 520 cặp mỗi nhóm.
- **Riêng 30 seed mới**, ba xe chỉ lấy tăng từ 249,875 lên 257,367 điểm/ca. Một xe hỗn hợp tăng từ 187,000 lên 187,467 điểm và từ 1,942 lên 2,017 kiện. Ba xe hỗn hợp tăng từ 247,633 lên 250,567 điểm và từ 3,983 lên 4,100 kiện.
- [Đổi trọng số](experiments/ablation_p5k.py) giữ các luật và tham số 5K, chạy lại với trọng số 5J và đặt bốn hàng trọng số đầu vào mới bằng 0. Với luật 5K giữ cố định trên 30 seed mới, thay trọng số 5J bằng trọng số đã học tiếp làm giá trị giao của một xe lấy kèm fill tăng 0,97 điểm nhưng số kiện giảm 0,017. Ba xe chỉ lấy giảm 0,29 điểm và ba xe lấy kèm fill giảm 0,98 điểm, số kiện không đổi. Phần tăng giá trị giao ở đội ba xe chủ yếu đến từ thay đổi lập đường và điều phối trong cấu hình 5K.

### Đọc kết quả theo từng ca

[Notebook 05K](notebooks/05k_hai_loi_ve.ipynb) lấy mẫu lại theo cụm seed 5.000 lần. Khoảng 95% cho chênh lệch fill một xe là [−0,023 · +0,104] kiện/ca, vẫn bao gồm 0. Với ba xe, khoảng tương ứng là [+0,031 · +0,102]. Trên 520 cặp mỗi nhóm, một xe fill thêm tổng cộng 21 kiện và ba xe thêm 34 kiện. Cả hai chỉ số cùng tăng trong 12 ca một xe và 15 ca ba xe. Có 42 ca một xe và 11 ca ba xe tăng fill nhưng giảm giao.

Ở kho 60 × 30 khi lửa xa, ba xe chỉ lấy giảm 5,331 điểm/ca, còn một xe hỗn hợp tăng 4,962 điểm và giảm 0,400 kiện. Nên dùng bộ lọc vùng lửa và xem cả ca bất lợi. Tính trên 2.080 ca mỗi phiên bản, tiêu hao bình quân của đội tăng từ 283,90 lên 290,05 mana/ca. Pin thấp nhất giảm từ 16 xuống 8/200. Không ghi nhận cháy hoặc chạm 0 ở cả hai phiên bản trong bộ so sánh. Kết quả này chỉ áp dụng cho các tình huống đã đo.

<a id="tang-5l"></a>
## 17. Tầng 5L · Tính pin cho cả chuyến

[Điều phối và kiểm tra đường về](src/planners/rl_dqn/reserve.py) · [Cấu hình](configs/p5l_reserve.json) · [Phân tích từng nhóm](notebooks/05l_du_phong_nang_luong.ipynb)

### Từ ngăn hàng tới quyết định sạc

Giả sử xe ở cửa còn 70 mana. Một kiện fill ghép với giỏ lấy hàng cần 65 tick cả đi, nâng và về. Nếu chỉ nhìn điểm đầu, xe có thể khởi hành. Khi cộng 19 mana dự phòng, cả chuyến cần 84 mana. 5L đưa thời gian chờ và sạc đầy vào điểm ưu tiên cho phương án này.

- Gọi **C** là chi phí của tổ hợp dự kiến, **E** là pin đang có. Mỗi tick hoạt động tốn một mana. Khi ở cửa và **C + 19 > E**, thời gian **W** là tổng số tick sạc đầy từng xe đang xếp hàng và chính xe này, làm tròn lên cho từng xe. Nếu đủ pin, **W = 0**. Xe đang đi về trạm có thể tới sau, nên đây là ước lượng.
- Mạng phân công thêm sáu đầu vào, từ 50 lên 56. Chúng mô tả W, thời gian dư **360 − t − C − W**, cờ fill một xe, khả năng ghép món lấy sau fill, lượng pin thiếu so với dự phòng và giá trị dự kiến chia cho **10 + C + W**. Chỉ giữ ngăn đầu tiên, tính lại sau khi làm xong việc.
- Khi cần sạc và vẫn đủ thời gian làm cả chuyến, 5L tăng điểm sạc tại cửa. Nếu đủ pin, 5L giảm ưu tiên sạc. Nếu phải sạc nhưng dự kiến trễ hạn, phương án ghép bị trừ điểm. Mạng sạc và kiểm tra pin từng tick của tầng trước tiếp tục hoạt động. Mốc **19** là dự phòng kế hoạch. Mốc **15** dùng để theo dõi ca có pin thấp và xếp hạng mô hình.
- [Dashboard](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5l#objectives) có nút **Dự báo trước chuyến** tại trạm để xem C, W và số tick dư. **Pin thấp nhất** tua tới lần đầu một xe đạt mức thấp nhất toàn đội trong ca đang xem. Dùng **Đổi thuật toán** để đối chiếu cùng tick.

### Huấn luyện và kiểm tra

[Huấn luyện](experiments/train_p5l.py) khởi tạo bằng ba mạng 5K. Sáu hàng trọng số đầu vào mới bắt đầu bằng 0. Mạng online chọn hành động kế, mạng đích ước lượng giá trị của nó. Phần thưởng tăng theo giá trị đã giao và hàng đã fill, ưu tiên fill cho một xe, trừ điểm khi mức pin thấp nhất quan sát được giảm dưới 24. Dùng 240 ca từ seed 130000–130239, 1.200 cập nhật mỗi mạng. Kiểm tra ở ca 80, 160 và 240 trên cùng 96 ca từ seed 131000–131005. Chọn mốc 240 theo thứ tự ít sự cố, ít hụt dưới 15 mana, mức tăng thấp nhất của năm chỉ tiêu, tăng trung bình rồi điểm tổng.

[Hiệu chỉnh](experiments/tune_p5l.py) trên seed 132000–132011 thử ba cấu hình mỗi vùng lửa. Sau hai tiêu chí an toàn, điểm xếp hạng so sánh tỷ lệ tăng giao và cộng 0,3 lần tỷ lệ tăng fill giới hạn trên ở 6% cho một xe. Với ba xe, chỉ trừ điểm nếu fill giảm.

**Lỗi phát hiện trong bản thử.** Trên 2.560 ca gồm bộ cũ và seed 134000–134029, có 22 ca cháy khi lửa xuất phát gần cửa. Một số cấu hình dự báo tới 7 tick mỗi ô. Điều này khiến xe đánh giá quá cao thời gian còn lại. Ở kho lớn seed 62002, xe nhận việc sau khi fill, đường về bị cắt và xe cháy ở tick 93.

**Lớp kiểm tra bổ sung sau hiệu chỉnh.** Khi lửa xuất phát gần cửa, 5L giới hạn dự báo ở 6 tick mỗi ô. Tại mỗi lần xét việc, nếu lửa đã tiến gần cửa ít nhất hai ô và số ô tiến tới nhân 5 lớn hơn tick hiện tại, xe dùng hệ số 5 cho phần còn lại của ca. Cả giới hạn thời gian chuyến theo khoảng cách tới cửa lẫn phép tính biên trên đường đều dùng hệ số mới. Quyết định chỉ đọc lửa lúc đầu và tại tick hiện tại. Không thay đổi tốc độ lan lửa của mô phỏng.

[Kiểm tra lại 22 ca lỗi](results/p5l_regressions.csv) tách riêng với [bộ cũ 2.080 cặp](results/p5l_reserve.csv) và [480 cặp mới](results/p5l_unseen.csv). Bộ cũ dùng kiểm thử hồi quy vì đã được xem khi chỉnh thuật toán. Nhóm 134000–134029 không tham gia tổng kết. Sau khi sửa dùng 30 seed khác, mỗi seed có 16 tổ hợp bản đồ, vùng lửa, số xe và chế độ. Tổng hợp tính cả ca không xuất xe. Mỗi nhóm có 640 cặp, trong đó phát lại được 80 cặp.

### Đọc kết quả

- Trên 640 ca một xe hỗn hợp, số kiện tăng từ 1.354 lên 1.424. Khoảng tin cậy 95% theo cụm seed cho chênh lệch fill là +0,058 đến +0,161 kiện/ca. Với điểm giao, khoảng từ −0,263 đến +2,905 vẫn bao gồm 0. Có 26 ca tăng đồng thời cả hai chỉ tiêu và 61 ca tăng fill nhưng giảm giao.
- Đội ba xe được lợi chủ yếu khi lửa gần cửa. Giá trị giao tăng 12,794 điểm/ca khi chỉ lấy và 6,531 khi lấy kèm fill. Với lửa xa, hai giá trị lần lượt giảm 4,134 và 1,766 điểm/ca. Trung bình cả bốn nhóm tăng, nhưng có sự khác biệt giữa các vùng lửa.
- Riêng 30 seed mới 135000–135029, một xe chỉ lấy tăng 5,892 điểm/ca. Một xe hỗn hợp tăng 3,075 điểm và 0,083 kiện/ca. Ba xe chỉ lấy tăng 5,808 điểm/ca. Ba xe hỗn hợp giảm 1,708 điểm và tăng 0,133 kiện/ca. Không bỏ các ca bất lợi.
- [Đổi trọng số](results/p5l_ablation.csv) trên 480 ca mới, giữ nguyên luật 5L và thay ba mạng đã học bằng mạng 5K, đặt sáu hàng trọng số mới bằng 0. Lấy bản đã huấn luyện trừ bản đóng băng, chế độ chỉ lấy tăng 0,308 điểm với một xe và 0,050 điểm với ba xe. Chế độ hỗn hợp tăng 0,017 và 0,008 kiện, nhưng giảm 1,058 và 1,400 điểm giao/ca. Hiệu quả gộp còn phụ thuộc vào các luật điều phối và dự phòng.
- Cả 22 ca lỗi đều vượt qua khi thử lại. Không ghi nhận cháy hoặc chạm 0 trong 2.560 ca đánh giá 5L. Pin thấp nhất tăng từ 8 lên 18/200. Tiêu hao bình quân cả đội tăng từ 290,027 lên 291,829 mana/ca. Các quan sát này có giới hạn trong mô phỏng.

<a id="tang-5m"></a>
## 18. Tầng 5M · Điều phối ba xe khi lửa xa cửa

[Dashboard](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5m#objectives) · [Notebook 05M](notebooks/05m_ba_xe_giao_va_fill.ipynb) · [Bộ điều phối](src/planners/rl_dqn/relay.py) · [Cấu hình](configs/p5m_relay.json)

### Vì sao thay đổi cách phân công?

Trong 320 ca có fill và lửa xa của bộ cũ, 5L đã hoàn tất 1.918 trong 1.920 kiện. Ở kho 120 × 60, seed 83002 và 124015 đều còn một kiện khi hết giờ. Do trần sáu kiện, 5M theo dõi thêm số kiện hoàn tất đến tick 180 và thời điểm đặt kiện cuối. Ca chưa đủ sáu kiện nhận mốc 360 trong phép tính thời gian. Biểu đồ tỷ lệ trong notebook chỉ ghi nhận kiện thực sự hoàn tất.

Giữ nguyên 20 món cần lấy, 6 kiện nhập trong chế độ hỗn hợp, 360 tick, 200 mana mỗi xe và một cổng sạc. Mỗi xe chỉ mang một kiện fill khi rời cửa rồi có thể lấy tối đa ba món. 5M chuyên cho ba xe. Các cấu hình một xe vẫn xem ở [5L](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5l).

### Mạng và luật chấm việc

1. Khởi tạo ba mạng điều phối số xe, phân công và sạc từ 5L. Mạng phân công tăng từ 56 lên 64 đầu vào. Tám biến thêm vào mô tả áp lực hoàn tất số kiện còn lại, lợi ích fill sớm, số món lấy có thể ghép với chi phí đi vòng, giá trị hàng lấy trên thời gian, độ gấp của món xa cửa, khoảng cách đến đích của xe khác, giá trị có nguy cơ mất vì lửa và pin dư theo độ đầy của giỏ.
2. [Huấn luyện](experiments/train_p5m.py) 192 ca ba xe, seed 140000–140191, mỗi đầu mạng cập nhật 960 lần. Mạng online chọn hành động kế tiếp, mạng đích định giá hành động đó. Phần thưởng cộng thêm vào 5L bằng **0,8 × giá trị giao + 0,45 × điểm fill + 8 × tổng (360 − tick fill)/360**. Đây là thành phần học, không thay đổi cách chấm điểm thực nghiệm. Kiện bị thu hồi chưa đưa lên kệ không nhận thưởng.
3. Xét các mốc 64, 128 và 192 trên cùng 48 ca seed 141000–141005. Ưu tiên ít sự cố, ít thiếu hụt dưới 18 mana, rồi mức tăng thấp nhất của sáu chỉ số. Ba chỉ số giao khi chỉ lấy, giao kèm fill và số kiện fill được đo riêng khi lửa xa và khi gộp mọi vị trí lửa. Hai mốc đầu có xe cháy, mốc 192 được chọn.
4. [Hiệu chỉnh](experiments/tune_p5m.py) trên seed 142000–142011. Khi lửa xa ở kho nhỏ, xe ưu tiên các món ở xa cửa có nguy cơ mất sớm. Điểm ghép ưu tiên kiện có thể kết hợp với nhiều món lấy và ít đi vòng. Sau mốc đã chọn, xe ở cửa được cộng điểm lớn cho việc fill còn chờ. Đội xe báo đích hiện tại để giảm tập trung vào cùng khu vực. Chỉ giữ ngăn đầu, tiếp tục phân xử xung đột di chuyển từng tick.
5. [Thử riêng kho lớn](experiments/large_p5m.py) trên seed 143000–143023. Với lửa xa, phương án dự phòng 19 mana khi lấy kèm fill từng xuống 17 ở hai ca hồi quy do xe phải nhường tại cửa. Giữ cấu hình 20 mana cho chế độ này. Khi chỉ lấy, kho lớn dùng 19, kho nhỏ dùng 20. Khi lửa gần cả hai dùng 19.

### Kiểm tra đường về

- Sau khi fill, nếu lửa tiến gần cửa so với đầu ca và còn cách tối đa chín ô, xe chỉ nhận thêm việc khi tổng thời gian đi, nâng và về không quá ba lần khoảng cách từ cửa tới lửa. Tình huống 94001 từng khiến xe bị chặn ở lối vào.
- Ở seed 144006, nhiều xe đi qua cùng một lối phía trên rồi lửa cắt đường về. 5M theo dõi mười tick đầu khi lửa gần cửa. Khi có ít nhất năm ô cháy, lửa trải qua bốn hàng trở lên, tiến về phía hàng trên cùng tới hàng 4 hoặc gần hơn và đồng thời tiến sang phải, xe coi cột ngoài cùng bên phải của vùng lửa là giới hạn. Các đích ở cột đó hoặc bên trái bị loại. Xe đang tới các đích này được gọi về. Chỉ dùng ô cháy ban đầu và ô đang quan sát. Quy tắc này gắn với cửa ở góc trên bên phải của hai bản đồ.
- Ở seed 145006, xe mang hàng đi xa cửa hơn để lấy thêm món, trong khi lửa đã lan theo bề ngang ngay cạnh đường về. Khi xe đang ở một trong năm hàng trên cùng, đã có hàng trong giỏ và có ba ô cháy liên tiếp cùng hàng phía về cửa trong dải này, 5M loại đích đưa xe tiếp tục sang trái. Quy tắc chỉ áp dụng cho nhóm lửa gần cửa.
- Bộ cũ gồm [1.280 cặp](results/p5m_relay.csv) của riêng đội ba xe. Giữ [240 cặp hồi quy](results/p5m_regressions.csv) từ 144000–144029, kể cả ca lỗi, và chạy [240 cặp mới](results/p5m_unseen.csv) từ 145000–145029 trong vòng kiểm tra cuối. Mỗi seed ứng với hai kho, hai vùng lửa và hai chế độ. Gộp 1.760 cặp, mỗi chế độ có 880 cặp, trong đó có 80 cặp phát lại. Các ca không xuất xe vẫn được tính.

Trong 80 ca kiểm tra bổ sung, seed 146012 từng khiến xe cháy sau khi nhận chuyến thứ hai. Khi lửa gần, từ tick 10, nếu đã có ít nhất 10 ô cháy ở tick 10, số ô đang cháy đạt ít nhất số tick đã trôi qua và lửa cách cửa tối đa 12 ô, 5M giới hạn thời gian đi, nâng và về của nhiệm vụ nhận tại cửa bằng ba lần khoảng cách từ cửa tới lửa. Đã chạy lại tất cả ca lửa gần, gồm cả ca lỗi này.

Nhóm 145000–145029 được tách riêng trong dashboard. Vì đã dùng ca 145006 để sửa luật lửa gần, nhóm này không còn độc lập hoàn toàn. Giữ tất cả ca trong kết quả, chạy lại 880 ca lửa gần và bổ sung [80 ca kiểm tra an toàn](results/p5m_audit.csv) trên seed 146000–146019, không cộng 80 ca này vào trung bình so với 5L. Các ca bổ sung cũng là kiểm tra hồi quy sau lần sửa cuối. Cả hai thay đổi chỉ áp dụng khi lửa gần.

### Đọc kết quả

- **Lửa xa**. Trong 440 cặp mỗi chế độ, giá trị giao bình quân tăng 14,50 điểm khi chỉ lấy và 11,38 khi lấy kèm fill. Riêng kho nhỏ tăng tương ứng 27,53 và 25,42. Với kho lớn, chỉ lấy tăng 1,48 nhưng lấy kèm fill giảm 2,66. Hai kiện bổ sung đều ở kho lớn. Seed 83002 fill đủ sáu kiện nhưng giao ít hơn 50 điểm, còn seed 124015 giữ nguyên giá trị giao.
- **Tiến độ fill**. Khi lửa xa, 5M đạt 440/440 ca đủ sáu kiện so với 438 của 5L. Đến tick 180, số kiện bình quân giảm từ 3,98 còn 3,74. Thời gian hoàn tất tăng từ 224,27 lên 224,85 tick dù riêng kho lớn giảm 21,07 tick. Trong 30 seed cuối, hai bản đều fill đủ 360 kiện khi lửa xa. Giá trị giao vẫn tăng 18,70 điểm khi chỉ lấy và 13,37 khi lấy kèm fill.
- **Lửa gần**. Tổng fill tăng từ 1.078 lên 1.086. Giá trị giao giảm 0,12 điểm/ca khi chỉ lấy và 0,58 điểm/ca khi lấy kèm fill. 5L có sáu xe cháy ở nhóm bổ sung, còn 5M không ghi nhận xe cháy hay cạn pin trong 1.760 ca so sánh và 80 ca kiểm tra thêm.
- **Chi phí**. Tính cả 75 ca mỗi phiên bản không xuất xe, điểm tổng bình quân tăng từ 259,30 lên 264,59. Cả đội dùng bình quân 417,04 mana/ca so với 402,48 của 5L. Cả hai giữ mức pin thấp nhất 18/200. Đây là mức quan sát, có thể thấp hơn dự phòng lúc nhận việc vì phải nhường đường.
- **Đổi riêng trọng số**. Giữ nguyên bộ điều phối 5M và [chạy 240 ca](results/p5m_ablation.csv) với mạng 5L có thêm các trọng số 0 ở đầu vào mới. Khi chuyển sang trọng số 5M, với lửa xa, chỉ lấy tăng 0,62 điểm, lấy kèm fill giảm 0,02 và số kiện giữ nguyên. Khi lửa gần, hai mức tăng tương ứng là 1,75 và 1,00 điểm, thêm 0,033 kiện/ca có fill. Như vậy, khi lửa xa, thay đổi ở cách phân công và ghép tuyến đóng góp phần lớn mức tăng quan sát được.
- **Độ bất định**. Khoảng bootstrap 95% theo seed cho chênh lệch giá trị giao khi lửa xa là [12,66 đến 16,41] khi chỉ lấy và [9,30 đến 13,50] khi lấy kèm fill. Với số kiện fill gộp hai vùng, khoảng từ −0,0045 đến +0,0273 kiện/ca bao gồm 0. Chênh lệch 10 kiện trên bộ này chưa đủ để khẳng định 5M sẽ fill nhiều hơn trên kho mới.

<a id="tang-5n"></a>
## 19. Tầng 5N · Giao hàng theo ngân sách năng lượng có phí xoay

[Dashboard](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5n#objectives) · [Thực nghiệm 05N](notebooks/05n_chi_phi_xoay.ipynb) · [Cấu hình](configs/p5n_eco.json)

### Pin thay đổi lúc nào?

[Đồng hồ năng lượng](src/simulation/steering.py) ghi hướng của bước đã đi sau phân xử va chạm. Hướng đầu tiên miễn phí. Nếu xe đứng yên, nâng, chờ hoặc sạc thì hướng cũ vẫn được giữ. Xe phải nhường sang ô bên cũng mất phí khi đổi hướng. Không cộng tick giả khi rẽ. Với hướng được đánh số vòng tròn từ 0 đến 3, gọi d là trị tuyệt đối của hiệu hai hướng.

- Mỗi tick hoạt động trên sàn tiêu 1 mana. Phí bổ sung khi di chuyển bằng 0,5 × min(d, 4 − d), theo [chi phí đường đi](src/core/graph.py).
- Mỗi ca tính lượng dùng bằng tổng tick hoạt động của cả đội cộng tổng phí xoay. Đối chiếu với 600 trừ pin cuối của ba xe rồi cộng lượng đã nạp. Một cổng nạp tối đa 10 mana/tick cho đến khi xe đầy 200.
- Điểm tổng bằng giá trị giao cộng 20 cho mỗi kiện fill hoàn tất, trừ 100 cho mỗi xe cháy và 0,1 cho mỗi mana dùng. Cả 5M và 5N chịu cùng phí khi chạy trên trang 5N. Dữ liệu lịch sử 5M ở trang cũ chỉ tính tick.

### Ba mạng và cách chọn tuyến

1. [Huấn luyện](experiments/train_p5n.py) từ ba mạng 5M trên 128 ca ba xe trong kho 120 × 60, seed 150000–150127. Mỗi mạng cập nhật 640 lần. Mạng phân công có 70 đầu vào. Sáu biến mới mô tả phí xoay, năng lượng hai chiều, pin dư, hiệu suất nhóm việc, giá trị theo chi phí đi thêm và số món nhân khoảng cách về cửa. Trọng số mới khởi tạo bằng 0.
2. Mạng online chọn hành động kế tiếp. Mạng đích định giá hành động đó. Phần thưởng cộng thêm vào 5M bằng 0,5 × giá trị giao + 0,65 × điểm fill − 0,24 × mana đã dùng − 0,35 × phí xoay. Đây là phần điều chỉnh trong học. Khi báo cáo, phí xoay chỉ tính một lần.
3. [Hai mốc](results/p5n_validation.csv) 64 và 128 so với [5M chạy lại](results/p5n_control.csv) trên 32 ca riêng. Xếp theo số sự cố, độ hụt so với 18 mana, rồi giá trị giao + 24 × số kiện fill − 0,2 × mana. Mốc 128 đứng đầu. [Hiệu chỉnh](results/p5n_calibration.csv) bốn cấu hình trên seed 152000–152019. Từ đó tiếp tục sửa luật trên bộ chính. Cấu hình 4 kế thừa cách gom hàng của cấu hình 2 khi lửa xa.
4. [Bộ điều phối](src/planners/rl_dqn/eco.py) so phí xoay của hai đường ngắn nhất theo thứ tự duyệt ngược nhau. Khi lửa xa, xe đi theo đường ít tốn hơn và quay về bộ lập đường tránh vật cản nếu gặp người hoặc vùng nguy hiểm. Đây là lựa chọn giữa hai đường ứng viên. Có thể tồn tại đường khác ít rẽ hơn.
5. Ghép tối đa ba món lấy sau một kiện fill. Điểm ghép xét quãng đường tiết kiệm so với đi từng món, giá trị, thời gian và điểm phân công. Chỉ giữ chỗ chắc chắn cho đích đầu, hạ ưu tiên của món mà xe khác dự kiến lấy. Khi lửa xa, ưu tiên chuyến cần từ 163 mana trong mười tick đầu khi chỉ lấy. Khi có fill, dành tick đầu cho món cần từ 170 mana rồi tăng ưu tiên fill từ tick 1. Khi lửa gần và có fill, nếu còn cách lửa ít nhất 7 ô tại cửa thì cho phép tối đa ba xe, vẫn kiểm tra an toàn từng đích.
6. Dự phòng thông thường 22 mana, ngưỡng xét phí xoay ở cửa khi lửa xa là 19 ở tick đầu và 20 ở các tick sau. Sau khi nhường, xe đang đi làm việc trong nhóm lửa xa tính lại phí tới kệ, nâng và về. Nếu không còn đủ 22 mana dự phòng, xe về sạc. Ở seed 124008, bản thử từng xuống 17 vì một xe bị đẩy lùi liên tiếp rồi cố trở lại kệ. Mức pin tối thiểu được đo sau mô phỏng.

### Đọc kết quả

- [5M](results/p5n_baseline.csv) và [5N](results/p5n_eco.csv) cùng 250 seed × 2 vùng lửa × 2 chế độ, giữ cả ca không xuất xe. Bảng phát lại dùng 20 seed trong số này. Bộ chính có các tình huống dùng để sửa luật nên cần xem thêm nhóm kiểm tra độc lập.
- Giá trị giao tăng từ 199,298 lên 200,805 điểm/ca. Tổng fill tăng 2.142 → 2.148, thêm sáu kiện khi lửa gần. Lửa xa đã đạt trần 1.500 kiện ở cả hai bản. Phí xoay giảm 24,290 → 18,834 mana/ca. Tổng tiêu hao giảm 447,258 → 385,811. Riêng khi lửa gần, chi phí tăng 0,232 mana/ca chỉ lấy và 1,556 khi có fill.
- [Thử đổi trọng số](results/p5n_ablation.csv) trên 120 cặp seed 153000–153029, giữ nguyên luật 5N. Mạng mới tăng 0,175 điểm giao/ca, thêm một kiện và giảm 0,183 mana/ca so với mạng 5M có sáu trọng số đầu vào mới bằng 0. Phần lớn cải thiện năng lượng gắn với cách chọn và ghép tuyến.
- [Kiểm tra độc lập](results/p5n_holdout.csv) trên 120 cặp mới, seed 154000–154029. Giao tăng 197,85 → 198,90 điểm/ca. Riêng nhóm chỉ lấy khi lửa xa giảm 0,47 điểm/ca. Pin thấp nhất của 5N là 20. Cả hai fill 251 kiện. Trong 1.120 ca 5N chưa thấy xe cháy hay cạn pin. Kết quả có giới hạn theo sơ đồ, quy luật lửa và các seed đã chạy.
- Bootstrap 5.000 lần theo seed trên bộ chính cho khoảng 95% của mức tăng giao từ 0,746 đến 2,258 điểm/ca. Khoảng của số kiện thay đổi từ −0,002 đến +0,014 tính trên mọi ca, gồm cả ca chỉ lấy. Chưa đủ bằng chứng rằng số kiện fill sẽ tăng trên các seed mới.

<a id="tang-5o"></a>
## 20. Tầng 5O · Giữ đường về cho ba xe khi lửa gần cửa

[Dashboard 5O](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5o#objectives) · [Notebook 05O](notebooks/05o_lua_gan_cua.ipynb) · [Cấu hình](configs/p5o_gate.json) · [Mã điều phối](src/planners/rl_dqn/gate.py)

### Thế nào là một ca có hiệu quả?

Mỗi ca dài 360 tick trong kho 120 × 60. Ba xe dùng chung cửa và một cổng sạc. Mỗi xe có 200 mana. Một tick hoạt động tốn 1 mana, mỗi lần đổi hướng 90° tốn thêm 0,5. Một món chỉ ghi điểm khi về tới cửa. Trong chế độ lấy + fill, xe có thể mang một trong sáu kiện nhập rồi lấy tối đa ba món. Đặt kiện đúng ngăn được 20 điểm. Điểm tổng bằng **giá trị giao + 20 × số kiện fill − 100 × số xe cháy − 0,1 × mana đã dùng**. So sánh ghép từng ca với 5N, giữ nguyên hàng hóa, người đi bộ, diễn biến lửa và phí xoay. Giữ cả ca không xuất xe.

### Ba mạng quyết định gì?

- [Huấn luyện](experiments/train_p5o.py) tiếp ba mạng Double-DQN của 5N trên 160 ca lửa gần, seed 160000–160159. Mạng điều phối chọn số xe hoạt động mỗi 10 tick, mạng phân công chấm việc và mạng sạc chấm quyết định về trạm. Với mỗi chuyển trạng thái, mạng trực tuyến chọn hành động tiếp theo, mạng mục tiêu định giá hành động đó. Hệ số chiết khấu 0,97 và đồng bộ sau 80 cập nhật.
- Mạng phân công giữ 70 đầu vào cũ, thêm tám đầu vào với trọng số ban đầu bằng 0. Các biến mới đo tốc độ tăng diện tích cháy trong tám tick, tỷ lệ năng lượng chuyến so với thời gian ước tính còn lại ở cửa, tỷ lệ này riêng cho fill, khả năng ghép lấy hàng sau fill, độ gần kệ fill, giá trị trên năng lượng có xét biên thời gian, tỷ trọng phí xoay và giá trị trên thời gian dư. Xe chỉ dùng lửa đã quan sát.
- Hàm thưởng bổ sung 0,8 × giá trị giao và 1,5 × số kiện đã đặt, trừ 0,45 × mana tiêu hao và 0,6 × số tick nhường đường. [Kiểm định](results/p5o_validation.csv) hai mốc 80 và 160 trên 12 seed × 2 chế độ. Ưu tiên ít sự cố, sau đó xét thiếu hụt so với 19 mana, cuối cùng xét giao + 28 × fill − 0,32 × mana. Mốc 160 đứng đầu. [Hiệu chỉnh](experiments/tune_p5o.py) so sánh bốn cấu hình ban đầu và 5N trên 48 seed riêng, sau đó tinh chỉnh luật trên các ca đã biết.

### Khi nào xe bỏ việc để về?

Xe ước lượng năng lượng đến kệ, nâng và về cửa, kể cả phí xoay, cộng dự phòng 22 mana khi xét việc. Ở mỗi ô, biên lửa bằng số tick lan dự kiến mỗi ô nhân khoảng cách tới lửa trừ thời gian cần để đến ô đó. Nhịp dự báo thường là 6 tick/ô, giảm còn 5 khi lửa áp sát nhanh. Một số chuyến nối về phía cửa dùng 7 khi lửa còn cách cửa ít nhất 12 ô. Các con số này là ước lượng trong mô phỏng.

Khi xe đã có hàng, lợi ích lấy tiếp phải bù được năng lượng đi thêm so với quay về. Xe vừa fill gần cửa có thể quay lại nhận kiện mới nếu không có điểm lấy thuận đường. Sau hai tick phải nhường, xe thử tránh các ô đồng đội đang đứng. Khi lửa lan sát hành lang trên, xe tránh đi vòng sâu qua bên kia đám cháy và ưu tiên rẽ sớm sang phía cửa trên tuyến ngắn còn thông. Các luật này bổ sung cho điểm Q. Bộ phân xử di chuyển, mô phỏng lửa và cách tính pin dùng chung với 5N.

### Đọc các kết quả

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

- **Bộ chính** dùng cho phát triển. Khoảng cách ban đầu là tổng chênh lệch hàng và cột với cửa. Trên dashboard có thể tách các ca cách cửa tối đa 12 ô và các ca trên 12 ô. Cả hai nhóm đều thuộc kịch bản lửa gần.
- **[Hồi quy](results/p5o_regression.csv)** gồm 500 seed ở năm dải 164000–164099, 165000–165099, 166000–166099, 167000–167099 và 168000–168099. Đã xem các bộ này khi điều chỉnh thuật toán. Trong các bản thử, seed 62006 cho thấy xe đang chở hàng có thể đi sâu qua lửa sau khi lấy. Ở 164023, rẽ sang phía cửa muộn làm xe bị chặn. Ở 164024, xe vừa fill nhận việc mới khi lửa lan ngang. Ở 166019, kệ còn xa lửa nhưng lối về phía trên đã bị cắt. Ở 168041, xe nhận thêm hàng khi số ô cháy đã lớn hơn số tick trôi qua. Bản cuối kiểm tra cả tốc độ tăng diện tích cháy và hướng đi tiếp. Xe đi xa về bên trái trên hàng đầu nay kiểm tra thời gian trở lại phía cửa trước khi tiếp tục.
- **[Độc lập](results/p5o_holdout.csv)** dùng 100 seed 169000–169099 sau khi chốt cấu hình. Hai chế độ trên cùng seed chia sẻ môi trường, do đó 200 cặp tương ứng với 100 kịch bản gốc.
- **[Thay trọng số](results/p5o_ablation.csv)** trên 60 cặp thuộc 30 seed 153000–153029. Dùng cùng luật 5O, thay ba mạng 5N mở rộng bằng mạng đã học tiếp. Điểm giao tăng 55,95 → 57,30 mỗi ca, số kiện giữ ở 84, tiêu hao tăng 0,45 mana/ca và số xe cháy giảm từ 1 xuống 0. Không thể quy toàn bộ mức tiết kiệm năng lượng của 5O cho huấn luyện.

### Khi nào 5O còn yếu?

Ở nhóm chính có lửa ban đầu cách cửa tối đa 12 ô, số kiện fill giảm 73 → 65. Ở nhóm trên 12 ô, fill tăng 575 → 591. Mức tăng gộp tám kiện vì thế che đi phần giảm sát cửa. Trong bộ hồi quy, điểm giao trung bình giảm 56,513 → 55,659. Trên cả ba bộ, 5O tăng 2.258 → 2.290 kiện fill, giảm tiêu hao 107,803 → 107,206 mana/ca, điểm tổng tăng 71,829 → 72,075 nhưng giao giảm 56,456 → 55,855 điểm/ca. Cần xem riêng điểm giao và số kiện khi cân nhắc việc đổi chính sách.

<a id="tang-5p"></a>
## 21. Tầng 5P · Ba xe tránh năm người đi bộ

[Mô phỏng 5P](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5p) · [Dashboard đối chiếu](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5p#objectives) · [Notebook 05P](notebooks/05p_ne_nguoi.ipynb)

### Từ quan sát đến bước đi

1. [Bộ tạo kịch bản](src/simulation/pedestrians.py) đặt năm người trên các lối ngang ở hàng 0, 1, 7, 9 và 15. Vị trí đầu và hướng đi thay đổi theo seed. Bình thường mỗi người đi một ô sau hai tick. Khi lửa đến gần, họ có thể rút về phía tây mỗi tick. Bộ tạo kịch bản dùng lịch lửa để đặt thời hạn rút lui. Mô hình này chưa mô phỏng người đi tự do hoặc chen lấn.
2. Tại tick $t$, robot ở $(r,c)$ thấy người ở $(u,v)$ nếu $|r-u|+|c-v|≤3$. Vùng hình thoi trên bản đồ gồm cả biên và không xét che khuất bởi kệ. Xe dùng vị trí hiện tại, ý định bước kế tiếp và chuyển động trước đó để ước lượng đường đi. Xe không dùng lịch lửa tương lai hay quỹ đạo thật sau $t+1$ để chấm phương án.
3. [Bộ lập đường](src/planners/rl_dqn/flow.py) dùng khoảng cách BFS từ đích. Trong các đường ngắn nhất, quy hoạch động chọn đường ít tốn phí xoay. Khi có người, A* cục bộ xét trạng thái gồm ô, hướng xe và số bước đã đi. Mỗi phương án có tối đa 5 bước, bao gồm cả chờ. Loại ô bị cấm, ô dự kiến có người ở đầu hoặc cuối bước và vùng lửa cần tránh. Nếu đường cục bộ không dùng được, xe còn có cơ chế tìm đường và thu hồi của 5O.
4. Bản triển khai chấm đường bằng tổng chi phí các bước cộng khoảng cách BFS còn lại. Một bước có chi phí $1 + 0{,}5q + 0{,}65w + 0{,}55p$. Trong đó $q$ là số góc vuông đã xoay, $w$ bằng 1 khi chờ và $p$ lần lượt bằng 1, 0,08 hoặc 0 khi cách người 1, 2 hoặc ít nhất 3 ô. Hai khoản phạt sau chỉ dùng để chọn đường. **Mana bị trừ theo thời gian hoạt động và góc xoay thực tế**. Tối ưu trong cửa sổ dự báo không bảo đảm đường ngắn nhất cho cả ca.
5. [Bộ đặt chỗ](src/simulation/fleet.py) kiểm tra chung ba xe và cả năm người trước khi di chuyển. Nó cấm trùng ô và đổi chỗ trực diện, kể cả khi xe dùng phương án dự phòng. Xe phải nhường người đi bộ khi nâng hàng. Khi gặp xe ngược chiều, xe đã phải nhường có thể thử sang làn ngang. [Bộ kiểm tra phát lại](experiments/run_p5_fleet.py) đối chiếu độc lập các vị trí và cạnh đã đi.

### Học phân công và bảo vệ đường về

[Huấn luyện](experiments/train_p5p.py) khởi tạo ba mạng từ 5O. Mạng phân công nhận 84 biến cho mỗi lựa chọn. Sáu biến mới diễn tả tỷ lệ người ở gần, mức áp sát trong bốn bước đầu, tương tác với việc fill, phí rẽ theo chiều dài đoạn đầu, giá trị giỏ theo thời gian và điểm trên chi phí có tính đến người. Các hàng trọng số mới khởi tạo bằng 0.

Biến tương tác giữa fill và mức áp sát không phát sinh tín hiệu trong lần học này. Xe chỉ nhận kiện fill ở cửa, nơi người gần nhất vẫn cách ít nhất 4 ô. Năm biến mới còn lại đều có trọng số đã cập nhật. Hai mạng khác chấm số xe hoạt động và thời điểm sạc. Luật giới hạn số xe và thu hồi có thể thay đổi lựa chọn của mạng.

Trong Double-DQN, mạng online chọn hành động kế tiếp, mạng đích định giá lựa chọn ấy. Phần thưởng bổ sung so với 5O tăng theo hàng đã giao và giá trị kiện đã đặt, giảm theo thời gian hoạt động, phí rẽ và số lần nhường. Mạng học qua [160 ca](results/p5p_training.csv) từ seed 170000. Mốc 80 và 160 được [kiểm định](results/p5p_validation.csv) ở 16 seed khác từ 171000, mỗi seed hai chế độ. Sau khi xét sự cố và mức pin thấp, điểm kiểm định tương ứng là 25,904 và 25,880. Chọn mốc 80.

Khi triển khai, [cấu hình điều phối](experiments/tune_p5p.py) còn xét hiệu suất đơn, mức độ bận của lối đi và thời gian trở về. Ô (0, 118) là lối duy nhất vào cửa (0, 119). Xe có thể mất đường về ngay khi cửa chưa cháy. Xe kiểm tra hành lang phía trên, lối tiếp cận phía nam và khoảng trống giữa mặt lửa với mép phải. Nếu lửa lan nhanh trong tám tick gần nhất, xe có thể bỏ việc đang làm. Các điều kiện này chỉ ước lượng khả năng quay về.

### Cách đọc phép so sánh

- Chạy lại **5O với cùng năm người** và cùng cơ chế chặn va chạm. Kho 120 × 60, 360 tick, ba xe, mỗi xe tối đa 200 mana. Cùng seed có chung lửa, biến cố hết hàng và nhu cầu. Mỗi chế độ tính cả ca không xuất xe.
- 100 seed [phát triển](results/p5p_flow.csv) từ 172000, trong đó 20 seed có phát lại. Nhóm [hồi quy](results/p5p_regression.csv) bao gồm cả những bộ từng phát hiện lỗi trong quá trình sửa luật. Các nhóm đó không dùng để kết luận khả năng khái quát.
- Điểm tổng bằng giá trị giao cộng 20 điểm mỗi kiện fill, trừ 100 điểm mỗi xe cháy và 0,1 điểm mỗi mana tiêu hao. Lượt áp sát đếm mỗi xe mỗi tick nếu có ít nhất một người trong 1 ô. Lần đổi bước đếm khi bước đầu của A* khác đường ít rẽ ban đầu và thực sự được thực hiện. Hai đại lượng này khác số va chạm.
- Trong [phép thử thay trọng số](results/p5p_ablation.csv), giữ luật 5P rồi thay mạng học tiếp bằng trọng số 5O trên 30 seed phát triển. Vì vậy cần phân biệt tác động của huấn luyện với tác động của cả hệ thống.

### Từ ca lỗi tới kiểm tra độc lập

Các nhóm seed trong khoảng 180000–187199 được thử theo từng đợt trong quá trình phát triển. Sau khi dùng một đợt để sửa luật, dự án đưa toàn bộ đợt đó vào hồi quy, bao gồm cả ca thành công và ca lỗi. Một số ví dụ giúp giải thích quyết định của xe.

| Seed | Điều đã xảy ra ở phiên bản thử | Cách xử lý trong 5P |
|---|---|---|
| 173078 | Xe nhường đường bằng cách lùi dọc lối đi trong khi làn bên cạnh còn trống. | Thử bước ngang hợp lệ trước khi tiếp tục lùi. |
| 180087 | Sau khi fill, xe nhận thêm việc phía nam đám cháy. Lửa chặn lối vào cửa trước khi xe quay lại. | Kiểm tra cả ô tiếp cận phía nam và quãng đường về. |
| 181267 | Hai xe ở sâu trong kho khi đám cháy lan tới rìa phải. | Kiểm tra số ô mới cháy trong tám tick và thời gian cần để vượt lại hành lang. |
| 185053 | Xe có hàng đi từ phía cửa sang phía tây, rồi mất đường về ở lối trên cùng. | So thời gian vượt lại vùng cháy với khoảng trống còn lại phía trên. |
| 185188 | Xe tới kệ phía dưới đám cháy và hướng về vùng lửa đang tiến ngang. | Xét lại việc nâng khi lửa đã tới hàng trên cùng và còn ít ô cách ly. |
| 186199 | Xe còn ở kệ gần cửa khi lửa chạm lối vào. | Tính cả thời gian nâng còn lại khi đánh giá một chuyến ngắn. |
| 187005 | Lửa vươn lên lối ngang khi xe đang lấy hàng phía tây. | Ước lượng thời gian quay lại trước khi vượt phía trên đám cháy. |

Các mốc lỗi này mô tả các phiên bản trong quá trình điều chỉnh. [CSV hồi quy](results/p5p_regression.csv) lưu kết quả khi chạy lại cùng phiên bản cuối.

**Hồi quy · 1.707 seed, 3.414 cặp ca, 5O → 5P**

| Chế độ | Điểm giao/ca | Tổng kiện fill | Mana đội/ca | Điểm tổng/ca | Xe cháy | Xe cạn | Pin thấp nhất |
|---|---:|---:|---:|---:|---:|---:|---:|
| Chỉ lấy | 57,252 → 52,888 | — | 82,669 → 78,885 | 48,634 → 44,999 | 6 → 0 | 0 → 0 | 71 → 68 |
| Lấy + fill | 52,639 → 46,081 | 4.341 → 4.342 | 130,929 → 125,985 | 89,822 → 84,355 | 10 → 0 | 0 → 0 | 53 → 61 |

**5O → 5P trên [400 cặp ca độc lập](results/p5p_holdout.csv)** · 200 seed 188000–188199, mỗi seed hai chế độ.

| Chế độ | Điểm giao/ca | Tổng kiện fill | Mana đội/ca | Điểm tổng/ca | Xe cháy | Xe cạn | Pin thấp nhất |
|---|---:|---:|---:|---:|---:|---:|---:|
| Chỉ lấy | 54,365 → 49,755 | — | 84,21 → 74,715 | 45,444 → 42,284 | 1 → 0 | 0 → 0 | 91 → 93 |
| Lấy + fill | 50,915 → 44,905 | 505 → 508 | 129,96 → 125,92 | 88,419 → 83,113 | 0 → 0 | 0 → 0 | 73 → 78 |

Gộp hai chế độ, đội xe tiết kiệm 6,77 mana/ca (6,32%). Số lượt xe cách người tối đa 1 ô giảm từ 757 xuống 568. 5P đã đổi bước hoặc chờ 580 lần sau khi phát hiện người.

Trên từng cặp, số ca 5P giao nhiều điểm hơn / bằng / ít hơn 5O là **21 / 126 / 53** khi chỉ lấy và **23 / 120 / 57** khi lấy + fill. Số ca có nhiều kiện fill hơn / bằng / ít hơn là **28 / 145 / 27**.

Trong thử nghiệm chỉ thay trọng số, tính chung 60 cặp phát triển, giá trị giao tăng 0,45 điểm/ca, số kiện fill giữ nguyên ở 74 và mức tiêu hao giảm 0,9 mana/ca. Khi chỉ thay trọng số, 58/60 cặp giữ nguyên giá trị giao. Khi thay cả luật và bộ lập đường, 5P giao ít điểm hơn ở 110/400 cặp độc lập, bằng ở 246 cặp và nhiều hơn ở 44 cặp. Vì mỗi xe có thể quay về sớm, cần xem đồng thời số đơn hoàn tất và lượng mana đã dùng. Tiết kiệm mana tuyệt đối chưa chứng minh hiệu quả trên mỗi điểm giao được cải thiện.

**Giới hạn** · 5P chưa tăng đồng thời giá trị giao ở cả hai chế độ và số kiện fill. Kết quả an toàn chỉ áp dụng cho các ca mô phỏng.

<a id="tang-5q"></a>
## 22. Tầng 5Q · Chi phí nhận thêm đơn khi lửa gần cửa

[Mô phỏng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5q) · [Đối chiếu](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5q#objectives) · [Notebook](notebooks/05q_giao_va_fill.ipynb)

**Ca thử** · Kho 120 × 60, ba xe, mỗi xe 200 mana, 360 tick, năm người di chuyển. Cùng seed cho cùng vị trí kệ, đơn hàng, lửa và lịch đi bộ ở cả ba tầng. Khi chỉ lấy, xe giao hàng tại cửa. Khi có fill, mỗi xe có thể mang một kiện từ cửa tới kệ, sau đó lấy hàng. Tối đa sáu kiện fill mỗi ca.

**Học tiếp** · [Ba mạng](experiments/train_p5q.py) khởi tạo từ 5P. Mạng phân công giữ 84 đầu vào cũ, thêm tám hàng trọng số khởi tạo bằng 0. Hai cờ xác định kệ ở phía đông hoặc phía bắc đám cháy. Sáu biến còn lại mô tả giá trị trên chi phí đi thêm, mức xa cửa hơn, sức hấp dẫn của món gần kệ, khả năng ghép fill với món đó, giá trị giỏ dự kiến sau khi trừ điểm fill và hàng đang chở so với chi phí ghé thêm. Hai mạng còn lại ước lượng số xe hoạt động và quyết định sạc. Khi triển khai, luật điều phối kế thừa có thể ưu tiên cả ba xe khi lửa còn cách cửa ít nhất sáu ô.

Hàm đánh giá trạng thái mỗi xe là `4 × giao + 2,5 × giá trị fill − 0,88 × (tick hoạt động + phí xoay) − 0,75 × tick chờ − 700 × chỉ báo xe mất khả năng hoạt động`. Mỗi bước xoay 90° trừ 0,5 mana. Chỉ tính giao khi hàng về cửa. Double-DQN chọn hành động tiếp theo bằng mạng đang học và định giá hành động ấy bằng mạng đích.

[192 ca huấn luyện](results/p5q_training.csv) dùng seed 190000–190191. [Kiểm định](results/p5q_validation.csv) dùng 20 seed 191000–191019, mỗi seed hai chế độ. Ưu tiên ít sự cố, ít hụt dự phòng 22 mana, rồi mới xét điểm. Mốc 64 và 128 bằng điểm, giữ mốc 64. Mỗi mốc 64, 128 và 192 vẫn còn một xe cháy ở phiên bản huấn luyện. Lớp kiểm tra đường về khi triển khai được hiệu chỉnh sau đó.

**Chọn việc** · [YieldVehicle](src/planners/rl_dqn/yielding.py) tính tổng thời gian đến kệ, nâng hàng, quay về và phí xoay. Trước khi xuất xe, đơn lấy phải đáng chi phí cả chuyến. Một đơn thứ hai trong bốn ô có thể đóng góp 45% giá trị vào phép sàng lọc. Đó là ước lượng, chưa phải điểm được giao. Khi xe đang về, còn chỗ trống và cách cửa ít nhất sáu bước, bộ điều phối có thể xét lại một lần trong ca nếu lửa cách cửa ít nhất tám ô. Kệ đã có xe khác nhận sẽ bị loại. Đường vòng được phép dài thêm tối đa tám tick và phải còn ít nhất sáu tick dự phòng theo mô hình lửa.

**Giảm chuyến về tay không** · Khi chỉ lấy, giữ cấu hình 0 để cân bằng điểm giao và năng lượng. Khi kèm fill, dùng cấu hình 2 có điểm tổng trung bình cao nhất trên bộ phát triển. Trước khi đi xa để lấy hàng, xe xét thời gian quay qua mặt lửa theo bề rộng lối thoát hiện tại. Khi còn tối đa 5 tick tới lúc lấy xong (6 khi có fill), xe có thể hoàn tất chặng ngắn nếu đường đi và về thỏa `min(5 × khoảng cách từ ô tới lửa − thứ tự bước) ≥ 5` và hành lang còn đủ rộng. Nhánh này không cho phép xe đã chở hàng đi sâu hơn về phía tây đám cháy.

**Lối thoát** · Khi kệ ở bên kia đám cháy, xe ước lượng thời gian cắt qua làn ngang phía bắc. Khi kệ ở sâu phía nam, xe kiểm tra bề rộng còn lại của lối phía đông và ô tiếp cận cửa. Tốc độ lan được đánh giá từ tám tick gần nhất. Phép thử theo từng cột tránh ghép hai đầu xa nhau của vùng cháy thành một vật cản giả. Các ngưỡng dự báo là kinh nghiệm mô phỏng. Xe tiếp tục dùng A* cục bộ của 5P khi phát hiện người trong bán kính Manhattan ba ô, thực hiện một bước rồi quan sát lại. Bộ kiểm tra cuối chặn trùng ô và đổi chỗ trực diện.

**Đọc đúng kết quả** · Điểm tổng so sánh là `giao + 20 × số kiện fill − 100 × số xe cháy − 0,1 × mana`. Chi phí trên 100 điểm hàng bằng `100 × tổng mana / (tổng giao + 20 × tổng kiện fill)`, tính cả ca không xuất xe. [Bộ phát triển](results/p5q_yield.csv) dùng 100 seed đầu từng là bộ kiểm tra 5P. [Hiệu chỉnh](results/p5q_calibration.csv) còn dùng 43 seed kiểm định và sự cố trước đây. [Bộ hồi quy](results/p5q_regression.csv) có thêm 100 seed cuối của bộ kiểm tra 5P và 200 seed 200000–200199. Nhóm 200 seed ban đầu được giữ riêng. Sau khi thấy 5Q dùng 83,88 mana/ca khi chỉ lấy và 132,83 khi có fill ở lần chạy đầu, tôi dùng nhóm này để kiểm tra lại thay đổi về sàng lọc chuyến xa. Kế đó, trên 200 seed 210000–210199, cấu hình thử gặp ba lượt xe cháy. Toàn bộ nhóm thứ hai cũng chuyển sang hồi quy. Các bảng hồi quy phản ánh lần chạy lại với luật mới. Hai phát hiện được giữ lại để giải thích cách sửa.

| Seed | Lỗi trước khi sửa | Điều kiện bổ sung |
|---|---|---|
| 210056, chỉ lấy | Sau báo hết hàng, xe đổi đích ở tick 10, quay về khi làn bắc sắp bị cắt. | Từ tick 8, kiểm tra thời gian băng ngược làn phía bắc nếu lửa đã lan về phía cửa và chỉ còn tối đa bốn hàng phía trên. |
| 210190, cả hai chế độ | Xe có hàng ở hàng 13, nhận thêm đơn ở hàng 28. Lửa chặn lối phía đông lúc xe quay về. | Nếu đám cháy đã lan ngang ít nhất ba cột và diện tích tăng nhanh, hạn chế chuyến đi sâu khi thời gian trở lại vượt dự phòng hành lang. |

Bộ hồi quy cuối gồm 543 seed, tức 1.086 ca cho mỗi thuật toán. Không cộng những nhóm này vào bộ đánh giá độc lập.

### Phân tích theo bộ ca

| Nhóm | Giao chỉ lấy 5P → 5Q | Giao kèm fill 5P → 5Q | Tổng kiện 5P → 5Q | Xe cháy 5P → 5Q |
|---|---:|---:|---:|---:|
| Phát triển, 100 seed | 45,48 → 48,15 | 42,61 → 44,27 | 244 → 241 | 0 → 0 |
| Hồi quy, 543 seed | 54,182 → 54,632 | 46,514 → 47,144 | 1.427 → 1.416 | 5 → 0 |

Trên bộ hồi quy, 5Q giảm 6,005 mana/ca chỉ lấy nhưng tăng 2,881 mana/ca khi có fill so với 5P. 5O giao 60,716 và 53,297 điểm/ca, ghi nhận 19 xe cháy. Nhóm hồi quy có nhiều ca từng gây sự cố, nên tỉ lệ này không đại diện cho tần suất trong kho.

**Tách ảnh hưởng trọng số** · [60 cặp phát triển](results/p5q_ablation.csv) dùng cùng luật 5Q. Mạng 5P đóng băng được nối thêm tám đầu vào có trọng số bằng 0. Khi chuyển sang mạng học tiếp, mana giảm 0,433/ca chỉ lấy và 1,067/ca kèm fill, trung bình giảm 0,75. Giá trị giao chỉ lấy giảm 0,30 điểm/ca. Giao kèm fill và số kiện không đổi. Chưa có bằng chứng rằng riêng mạng mới tăng giá trị giao. Các so sánh giữa tầng còn bao gồm thay đổi luật và đường đi.

### Đối chiếu độc lập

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

**Chênh lệch theo từng ca** · Khi chỉ lấy, 5Q giao nhiều hơn / bằng / ít hơn 5P trong 14 / 155 / 31 ca. Khi lấy + fill, các con số là 22 / 161 / 17 cho giá trị giao và 18 / 161 / 21 cho số kiện fill. Trong chế độ hỗn hợp, phần tăng giao còn nhỏ và khoảng bootstrap 95% trong notebook chứa 0. Chưa thể kết luận 5Q giao tốt hơn ở chế độ này. Số lượt xe cách người tối đa một ô giảm từ 577 xuống 568 khi gộp hai chế độ. Đây là số lượt tiếp cận gần, tách biệt với số va chạm.

**Hai tình huống đối chứng** · Ở seed 220102 khi lấy + fill và seed 220128 khi chỉ lấy, 5O mất một xe mỗi ca. Cả 5P lẫn 5Q không mất xe. Mọi ca không xuất xe vẫn nằm trong mẫu số, nên việc hạn chế chuyến có thể hạ mức tiêu hao đồng thời làm hụt giá trị giao.

<a id="tang-5r"></a>
## 23. Tầng 5R · Khi nào nên đổi mặt kệ?

[Mô phỏng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5r) · [So sánh bốn tầng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5r#objectives) · [Notebook](notebooks/05r_doi_mat_ke.ipynb)

**Bài toán** · Ba xe dùng chung một cửa trong kho 120 × 60. Mỗi ca kéo dài 360 tick, với 20 món cần lấy, năm người đi bộ và lửa gần cửa. Chế độ hỗn hợp có thêm sáu kiện fill, mỗi kiện trị giá 20 điểm. Điểm giao chỉ ghi nhận khi xe về cửa. Mỗi xe xuất phát với 200 mana, mất 1 mana mỗi tick hoạt động kể cả khi chờ và 0,5 mana mỗi góc xoay 90°.

### Từ quan sát đến quyết định

1. **Quan sát.** Kế thừa cảm biến bán kính Manhattan 3 ô và A* dự báo 5 tick từ 5P. Mỗi bước xe biết ý định đi một ô tiếp theo của người trong vùng, sau đó dự đoán bằng chuyển động gần đây. Lớp đặt chỗ chung vẫn chặn trùng ô và đổi chỗ trực diện. Bộ tạo tình huống có lịch lửa để bố trí tuyến thoát cho người. Bộ điều phối xe chỉ đọc đám cháy hiện tại và lịch sử.
2. **Ước lượng thời gian qua vùng lửa.** Gọi `s` là thời gian đến mặt kệ cộng thời gian nâng còn lại, `(r,c)` là ô tiếp cận và `(y,x)` là từng ô đang cháy. Ở làn bắc, tính `min(k × y − s − r − (x − c) − 2)` cho các ô có `x ≥ c`. Ở làn đông, tính `min(k × max(0,118 − x) − s − (118 − c) − (r − y) − 2)` cho các ô có `y ≤ r`. Hai tick cuối dành cho xoay hoặc nhường đường. Lấy k bằng 4 khi lửa lan nhanh và 5 khi chậm hơn. Mạng nhận cả hai ước lượng chuẩn hóa ở k bằng 5. Đây là dự báo theo hai lối biên, không phải cam kết thời điểm lửa đến.
3. **Chọn đơn.** [Mạng phân công](src/planners/rl_dqn/crossing.py) mở rộng từ 92 lên 100 biến. Ngoài hai biến dự phòng, sáu đầu vào mới đo khoảng cách tới mục tiêu gần nhất của xe khác, giá trị dự kiến khi lấy thêm hàng trên đường về, tương tác của giá trị đó với fill, phần chi phí xoay, giá trị trên chi phí và biên thời gian so với năng lượng cần thiết. Ước lượng ghép đơn dùng khoảng cách Manhattan để xếp hạng. Khi đi thật, bộ lập đường vẫn phải kiểm tra kệ và vật cản.
4. **Đổi mặt kệ.** Khi phát hiện biên thời gian không đủ và chưa nâng hàng, xe thử lối khác quanh cùng kệ. Ô mới phải cách lửa ít nhất 4 ô, xa thêm tối đa 2 bước so với mặt cũ, còn dự phòng ít nhất 6 tick và đủ pin sau khi trừ 22 mana dự trữ. Xe chỉ đổi đích di chuyển, giữ đơn và kiện đã nhận. Nếu không tìm được, luật thu xe vẫn có hiệu lực. Trên dashboard, nút **Tới lần đổi mặt kệ** chỉ bật khi lượt phát lại có sự kiện.
5. **Kiểm tra lại đơn fill.** Khi còn ở cửa trong 30 tick đầu, xe thử thêm các mặt kệ gần cho đơn fill đã bị bộ lọc thời gian sơ bộ bỏ qua. Xe vẫn kiểm tra quãng đường đi và về, thời gian phục vụ, pin, lửa và tình trạng kệ. Chỉ được tính một kiện khi đặt hàng thành công.

### Học và kiểm định

[Huấn luyện](experiments/train_p5r.py) khởi tạo từ ba mạng 5Q và thêm tám hàng trọng số ban đầu bằng 0 vào lớp đầu của mạng phân công. Hai mạng còn lại xử lý số xe và sạc. Double-DQN chọn hành động tiếp theo bằng mạng đang học và định giá bằng mạng đích. Luật an toàn và giới hạn đội xe có thể thay đổi lựa chọn cuối.

Hàm đánh giá trạng thái là `4 × giao + 3,4 × giá trị fill − 1,08 × (tick hoạt động + phí xoay) − 0,5 × số lần nhường − 900 × chỉ báo mất xe`. Bảng đối chiếu của cả bốn tầng vẫn tính `giao + 20 × kiện fill − 100 × xe cháy − 0,1 × mana`. Mana trên 100 điểm hàng tính bằng `100 × tổng mana / (tổng giao + 20 × tổng kiện fill)`, kể cả ca không xuất xe.

- [192 ca học](results/p5r_training.csv) dùng seed 230000–230191. [Kiểm định](results/p5r_validation.csv) dùng 20 seed 231000–231019 ở cả hai chế độ. Cả ba mốc đều không mất xe. Điểm chọn mô hình lần lượt là 37,067 ở mốc 64, 36,647 ở mốc 128 và 36,776 ở mốc 192. Giữ mốc 64.
- [Hiệu chỉnh](results/p5r_calibration.csv) dùng 100 seed 220000–220099 từ bộ kiểm tra cũ của 5Q và các tình huống từng gặp rủi ro. Những seed này không tính vào bộ độc lập mới. Phần mô phỏng phát lại 20 seed đầu ở hai chế độ cho 5Q và 5R.
- [Thực nghiệm](experiments/run_p5r.py) dùng lại kết quả lịch sử của 5O, 5P và 5Q trên các ca phát triển và hồi quy có cùng seed và chế độ. Bộ độc lập chạy mới cả bốn tầng, cùng lịch người, đơn, hết hàng và đám cháy trên từng ca.

Cấu hình 0 được giữ lại cho cả hai chế độ. Cấu hình 1 thử bán kính xét đơn fill 16 bước và biên lửa nhỏ hơn, gặp một lượt xe cháy khi có fill ở seed 210022. Cấu hình 0 dùng 14 bước và yêu cầu biên ít nhất 3 tick. Kiểm tra riêng lượt xuất xe thứ hai vì lửa có thể tiến sát lối đông dù khoảng cách tới cửa còn lớn.

### Kết quả trên bộ đã biết

| Nhóm | Giao chỉ lấy 5Q → 5R | Giao kèm fill 5Q → 5R | Kiện fill 5Q → 5R | Mana chỉ lấy 5Q → 5R | Mana kèm fill 5Q → 5R |
|---|---:|---:|---:|---:|---:|
| [100 seed phát triển](results/p5r_crossing.csv) | 41,07 → 41,19 | 35,29 → 35,85 | 236 → 232 | 66,31 → 66,79 | 116,90 → 117,47 |
| [646 seed hồi quy](results/p5r_regression.csv) | 53,313 → 53,624 | 46,351 → 46,576 | 1.676 → 1.657 | 73,212 → 74,310 | 129,043 → 129,136 |

Trên 1.292 ca hồi quy, cả 5Q và 5R đều không có xe cháy hoặc cạn pin. Mức pin thấp nhất của 5R là 68/200, thấp hơn 83/200 của 5Q. Trong cùng nhóm, 5O mất 21 xe do lửa và 5P mất 5 xe. Đây là bộ có chủ đích giữ các tình huống khó, không đại diện cho tần suất sự cố khi vận hành thực tế. Dù giá trị giao nhích lên ở cả hai chế độ so với 5Q, điểm tổng khi lấy + fill giảm từ 85,336 còn 84,963 vì có ít kiện fill hơn.

**Ảnh hưởng của trọng số** · [60 cặp phát triển](results/p5r_ablation.csv) giữ nguyên luật 5R, chỉ thay trọng số. Ba mạng đều thay đổi sau khi học. Giới hạn số xe hoạt động trung bình khác nhau trong 17/60 ca nhưng không có cặp nào khác về điểm giao, số kiện fill, mana và điểm tổng. Ở mỗi ca, số xe thực sự xuất phát còn phụ thuộc lối ra, nhiệm vụ khả thi và lớp kiểm tra an toàn. Phép thử này chưa cho thấy lợi ích riêng của trọng số mới.

### Đối chiếu độc lập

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

### Đọc từng trường hợp

| Chỉ tiêu | Số ca 5R tốt hơn / bằng / kém 5Q | Nhận xét |
|---|---:|---|
| Giao khi chỉ lấy | 4 / 185 / 11 | Ở seed 240178, 5R giao hơn 48 điểm. Ở seed 240014, 5R hụt 67 điểm. |
| Giao kèm fill | 13 / 173 / 14 | Seed 240007 tăng 47 điểm, seed 240013 giảm 94 điểm. Các ca giảm nhiều kéo trung bình xuống. |
| Kiện fill | 5 / 185 / 10 | Ở seed 240014, 5R ít hơn hai kiện dù dùng ít hơn 79 mana. |
| Mana khi chỉ lấy | 18 / 166 / 16 | Tiết kiệm 1,860 mana/ca. |
| Mana kèm fill | 42 / 122 / 36 | Tiết kiệm 1,225 mana/ca. |

Khi lửa cách cửa tối đa 12 ô, 5R giao trung bình 10,23 điểm/ca chỉ lấy và 8,87 khi có fill. Với khoảng cách trên 12 ô, hai giá trị tăng lên 54,71 và 50,77. Khoảng cách được tính từ điểm cháy ban đầu theo hàng và cột. Đây là hai nhóm kịch bản khác nhau, không thể suy trực tiếp tác động nhân quả của khoảng cách.

Ở seed 240042 có fill, cả 5Q và 5R đều đặt được hai kiện và không giao được hàng. 5Q có một xe cháy, 5R không mất xe và dùng thêm 1 mana. Chênh lệch điểm tổng ở ca này là +99,9 nhờ tránh mất xe. Tổng lượt xe cách người tối đa một ô của 5R là 591, so với 582 của 5Q. Đây là số lượt tiếp cận gần, không phải số va chạm.

Trong 20 lượt phát lại 5R có fill, hai lần đổi mặt kệ đã được ghi nhận. Xe 1 ở seed 220012 đổi từ (9,111) sang (10,112) để lấy hàng tại kệ (10,111,1) ở tick 24 rồi giao tại tick 47. Xe 3 ở seed 220015 đổi từ (3,104) sang (3,102) nhưng không lấy được hàng. Hai ví dụ mô tả cách xử lý, chưa đủ để kết luận đổi mặt kệ luôn có lợi.

<a id="tang-5s"></a>
## 24. Tầng 5S · Có thể ghép thêm đơn nào trên đường về?

[Mô phỏng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5s) · [So sánh bốn tầng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5s#objectives) · [Notebook](notebooks/05s_ghep_don.ipynb)

**Bài toán** · Ba xe dùng chung một cửa trong kho 120 × 60. Mỗi ca kéo dài 360 tick, với 20 món cần lấy, năm người đi bộ và lửa gần cửa. Chế độ hỗn hợp có thêm sáu kiện fill, mỗi kiện trị giá 20 điểm. Điểm giao chỉ ghi nhận khi xe về cửa. Mỗi xe xuất phát với 200 mana, mất 1 mana mỗi tick hoạt động kể cả khi chờ và 0,5 mana mỗi góc xoay 90°.

### Từ quan sát đến quyết định

1. **Quan sát.** Kế thừa cảm biến bán kính Manhattan 3 ô và A* dự báo 5 tick từ 5P. Mỗi bước xe biết ý định đi một ô tiếp theo của người trong vùng, sau đó dự đoán bằng chuyển động gần đây. Lớp đặt chỗ chung vẫn chặn trùng ô và đổi chỗ trực diện. Bộ tạo tình huống có lịch lửa để bố trí tuyến thoát cho người. Bộ điều phối xe chỉ đọc đám cháy hiện tại và lịch sử.
2. **Lập kế hoạch ghép.** Với mỗi điểm đầu hợp lệ, xét tối đa hai điểm lấy khác trong bán kính Manhattan 16 ô quanh điểm đầu, có đủ chỗ trong giỏ và chưa được đồng đội dự kiến ghé. Mỗi chặng dùng khoảng cách BFS trên lối đi. Gọi `Δ` là thời gian tăng so với đi thẳng về sau điểm đầu, tính cả nâng. Chỉ giữ phương án có `Δ ≤ 30`, đủ thời gian, còn dự trữ 22 mana theo ước lượng và đủ biên lửa. Chọn chuỗi có `G = tổng giá trị lấy thêm − 0,65 × Δ` lớn nhất nếu G dương. Đây là tìm kiếm cục bộ. Ước lượng ban đầu chưa tính mọi lần chờ hay xoay phát sinh, xe vẫn phải kiểm tra lại từng điểm.
3. **Phân công.** [Mạng phân công](src/planners/rl_dqn/bundles.py) mở rộng 100 đầu vào của 5R thành 110. Mười biến mới gồm độ dài chuỗi, G, quãng đường tiết kiệm ước tính, phần đi vòng, biên thời gian, ý định xe khác, điểm đã dự kiến tiếp theo, khả năng ghép fill với lấy, trạng thái chuyến chưa có hàng và số lần về tay không. Điểm ưu tiên kết hợp Q với luật thưởng khi tiết kiệm đường và trừ khi trùng ý định. Chỉ điểm đang làm được giữ chỗ chắc chắn. Kế hoạch đi tiếp có thể thay đổi sau từng nhiệm vụ.
4. **Giảm chuyến trống.** Xe ở cửa tránh nhận lại đơn vừa bị hủy và hạn chế xuất phát cho một điểm đồng đội có thể tiện đường ghé. Khi xe chưa có hàng quay về, nó được xét một điểm lấy với tối đa 12 tick đi vòng và biên lửa ít nhất 5 tick. Xe đã yêu cầu sạc tiếp tục về trạm. Nếu lửa có thể cắt lối về ở mép trên, xe hủy chặng đi sâu hơn, kể cả sau khi fill thành công.
5. **Học và chọn cấu hình.** [Ba mạng](experiments/train_p5s.py) chọn số xe, phân công và sạc được học tiếp từ 5R qua 192 ca. Double-DQN dùng mạng trực tuyến chọn hành động tiếp theo, mạng đích định giá hành động đó. Hàm điểm trạng thái dùng trong huấn luyện là `5 × điểm giao + 4 × giá trị fill − 1,04 × mana − 0,6 × lượt nhường − 45 × chuyến tay không − 1.000 × chỉ báo mất xe`. Điểm báo cáo chung vẫn là `giao + 20 × số kiện fill − 100 × số xe cháy − 0,1 × mana`.
6. **Đếm chuyến.** Rời ô cửa bắt đầu một chuyến. Quay về mà không giao hàng và chưa fill được kiện nào tính là tay không. Fill thành công rồi quay về với giỏ trống vẫn là một chuyến hữu ích. Cột nhiều việc đếm chuyến về đã hoàn tất ít nhất hai việc, kể cả lấy nhiều kiện. Một chuyến bị gián đoạn trước khi về nằm ở cột chưa về. Kiểm tra [nhật ký từng ca](results/p5s_audit.csv) để biết số kế hoạch đề xuất, số kế hoạch làm được hai việc đầu và số hoàn tất cả chuỗi theo thứ tự. Một chuyến có thể có nhiều kế hoạch nối tiếp.

### Các bộ ca

- [Huấn luyện](results/p5s_training.csv) dùng seed 250000–250191. [Kiểm định](results/p5s_validation.csv) dùng 251000–251019 cho cả hai chế độ. Cả ba mốc 64, 128 và 192 đều gặp một ca cháy ở 251003 khi có fill. Chọn mốc 192 theo điểm kiểm định, sửa bộ lọc lối về và giữ ca đó trong hồi quy.
- [Hiệu chỉnh](results/p5s_calibration.csv) dùng 100 seed phát triển 240000–240099 cùng 41 seed rủi ro. Chọn phương án số 2 khi chỉ lấy và số 0 khi có fill, đánh số từ 0. [Hồi quy](results/p5s_regression.csv) kiểm tra 359 seed gồm các ca rủi ro, 240100–240199, kiểm định và toàn bộ đợt thử đầu sau khi bỏ trùng. Các bộ này dùng để phát triển thuật toán.
- [Đợt thử đầu](results/p5s_pilot.csv) dùng 260000–260199. Xe cháy trong ba ca tại hai seed 260130 và 260167. Ở 260130, xe vừa fill xong tiếp tục đi xa trong khi lửa có thể cắt làn bắc. Ở 260167, xe mắc kẹt khi quay về từ kệ phía nam. Bản cuối bổ sung kiểm tra thời gian qua làn bắc khi khe phía đông còn tối đa bốn ô và hạn chế chuyến dài xuống phía nam khi điểm cháy ban đầu ở gần mép trên. Để tránh đánh giá trên những ca đã xem, toàn bộ 200 seed này được chuyển vào hồi quy. Bộ đánh giá cuối dùng 100 seed mới, mỗi seed chạy hai chế độ.
- [Phát lại](results/p5s_bundles.csv) hiển thị 20 seed đầu của bộ phát triển cho mỗi chế độ. Bấm **Tới lần ghép đơn** để xem thứ tự kệ dự kiến, sau đó xem sự kiện lấy, fill và giao. Bảng dưới dùng bộ độc lập riêng.

### Đánh giá độc lập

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

### Chuyến đã hoàn thành và giới hạn

| Chế độ | Tầng | Đã về | Tay không | Tỷ lệ tay không | ≥ 2 việc | Fill kèm giao |
|---|---|---:|---:|---:|---:|---:|
| Chỉ lấy | 5R | 185 | 48 | 25,95% | 40 | 0 |
| Chỉ lấy | 5S | 165 | 39 | 23,64% | 36 | 0 |
| Lấy + fill | 5R | 332 | 78 | 23,49% | 117 | 116 |
| Lấy + fill | 5S | 331 | 71 | 21,45% | 113 | 113 |

- **Ghép đơn.** Trong 274 kế hoạch, xe làm đúng hai điểm đầu rồi giao hàng 102 lần và hoàn tất toàn bộ chuỗi 83 lần. Số chuyến thực hiện ít nhất hai việc giảm từ 157 xuống 149. Tổng số chuyến cũng giảm từ 517 xuống 496, vì vậy chưa thể quy toàn bộ mức tiết kiệm cho ghép đơn. Trên 718 ca hồi quy, hai tầng cùng có 424 chuyến tay không. Mức giảm trên bộ độc lập chưa lặp lại ở mọi tập.
- **Giao và fill.** Khi chỉ lấy, 5S giao nhiều hơn 5R ở 10 ca, bằng ở 71 và thấp hơn ở 19. Khi có fill, số ca tương ứng là 12, 71 và 17. Về fill, 5S tốt hơn ở 10 ca, bằng 84 và kém 6. Ở seed 270096, 5S giao ít hơn 64 điểm trong cả hai chế độ. Bộ lọc đường thoát có thể hủy những chuyến xa có giá trị cao. Trong 25 seed lửa cách cửa tối đa 12 ô, chế độ hỗn hợp chỉ đạt 4,12 điểm giao/ca, so với 61,92 ở 75 seed còn lại.
- **Năng lượng.** Tính gộp hai chế độ, mana cho 100 điểm hàng giảm từ 131,46 xuống 125,47 so với 5R. Tỷ lệ này tính cả 20 điểm mỗi kiện fill. Tiêu hao tuyệt đối và giá trị giao cùng giảm. Cần đọc cả hai chỉ số khi chọn chính sách.
- **Riêng trọng số.** [Thử thay ba mạng](results/p5s_ablation.csv) trên 30 seed phát triển với cùng luật 5S. Khi chỉ lấy, mạng học tiếp giữ nguyên giá trị giao và giảm 0,87 mana/ca. Khi có fill, giá trị giao tăng 0,37 điểm/ca, mana tăng 0,47/ca. Số kiện fill và số chuyến tay không bằng nhau ở cả hai phép thử. Hiệu quả chung còn chịu ảnh hưởng của bộ lọc và cách phân công.
- **An toàn.** Bộ độc lập ghi nhận 292 lượt đổi bước hoặc chờ khi gặp người. [Kiểm tra quỹ đạo](experiments/audit_p5s.py) so vị trí xe với người và xe khác từng tick. Kết quả không sự cố chỉ áp dụng cho các lượt đã kiểm tra với năm người và mô hình lửa này.

<a id="tang-5t"></a>
## 25. Tầng 5T · Ghép đơn khi còn nhiều lối về

[Mô phỏng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5t) · [Đối chiếu bốn tầng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5t#objectives) · [Notebook](notebooks/05t_loi_ve.ipynb)

**Một quyết định cụ thể.** Sau khi đặt xong một kiện fill, xe có thể quay về, nhận đơn khác hoặc tiếp tục kế hoạch lấy hàng. Một kệ gần xe có thể nằm phía bên kia hành lang sắp bị lửa cắt. Khi hai lối về dài bằng nhau, xe 5T tính lối nào còn nhiều thời gian hơn để đi qua điểm nguy hiểm nhất. Mỗi bước xe kiểm tra lại đám cháy, người đi bộ và các xe khác.

### Tính biên thời gian và phí xoay

1. Dùng BFS để có số bước ngắn nhất `H(p)` từ mỗi ô đi được về cửa. Chỉ xét cạnh `p → q` có `H(q) = H(p) − 1`. Đồ thị này không có chu trình.
2. Gọi `d(p)` là khoảng cách Manhattan từ ô p đến lửa đã quan sát, `k` là số tick giả định để lửa lan một ô. Từ cửa đi ngược lại, tính biên cho từng nhánh bằng `min(k × d(p), B(q) − 1)`. Cửa được bảo vệ nên khởi tạo `B(cửa) = 10.000`. Mỗi nhánh cũng cộng 0,5 mana cho mỗi 90° đổi hướng. [Hàm escape](src/planners/rl_dqn/routes.py) ưu tiên biên thời gian, coi mọi biên từ 65 tick trở lên cùng mức rồi chọn ít xoay hơn. Nếu vẫn bằng nhau, chọn biên gốc lớn hơn. Kết quả được lưu theo ô, hướng và k trong một tick.
3. Trừ thời gian tới kệ và nâng hàng để ước lượng phần thời gian còn lại. Khi đi về, dùng `k = 5` và chỉ đổi bước nếu tăng biên so với đường ngắn ít xoay, ô tiếp theo trống và nằm ngoài vùng sát lửa. Chỉ ghi lại bước đã thực hiện. Nếu phát hiện người trong 3 ô, ưu tiên bộ tránh người 5P và cơ chế đặt chỗ chung. Một lối có biên lớn vẫn có thể bị cắt khi tốc độ cháy thay đổi.
4. Trong triển khai, xe dùng bộ lọc 5S trước và kiểm tra lại các khả năng còn thời gian bằng ước lượng trên. Xe không nhận thêm đơn đi sâu về phía nam khi đang chở hàng mà lối phía đông thu hẹp nhanh. Khi đám cháy dồn tới lối bắc, xe tính thời gian đến kệ, nâng, đi lên và băng qua cột lửa ngoài cùng, cộng hai tick dự phòng. Nếu thời gian này vượt ba lần khoảng cách từ lửa tới mép bắc trong tình huống lối hẹp, xe rút về.

### Double-DQN và ghép đơn

- Ba mạng chọn số xe hoạt động, phân công đơn và sạc học tiếp từ 5S. Mạng phân công mở rộng từ 110 lên 118 đầu vào. Bốn biến đầu đo số ô vừa cháy trong tám tick, khoảng trống phía đông và phía bắc, cùng biên thời gian. Bốn biến cuối mô tả giá trị của chuỗi trên chi phí tăng thêm, tổng giá trị lấy thêm, hiệu suất khi tính thêm phí xoay và khả năng lấy sau khi fill.
- [Kế hoạch ghép](src/planners/rl_dqn/bundles.py) vẫn xét tối đa hai điểm lấy sau điểm đầu, giữ chỗ cho việc đang thực hiện và báo ý định cho đồng đội. Mỗi lần phân công lại có thể đổi chuỗi. Xếp hạng kết hợp dự đoán Q với giá trị hàng, chi phí, phần dự phòng và mức trùng nhiệm vụ.
- Mạng trực tuyến chọn hành động kế tiếp, mạng đích ước lượng giá trị của hành động đó. Hàm điểm trạng thái dùng khi học là `7 × giao + 5 × giá trị fill − 1,1 × mana − 0,7 × lượt nhường − 65 × chuyến tay không − 1.800 × chỉ báo mất xe`. Để so sánh công bằng, báo cáo vẫn dùng `giao + 20 × số kiện fill − 100 × số xe cháy − 0,1 × mana`. Chuyến tay không là chuyến đã rời cửa rồi về mà chưa giao hoặc fill được kiện nào.
- [Huấn luyện](results/p5t_training.csv) dùng 192 ca từ seed 280000. [Kiểm định](results/p5t_validation.csv) trên 281000–281019 ở hai chế độ chọn mốc 128. Điểm lần lượt là 40,54325 ở mốc 64, 40,94375 ở mốc 128 và 40,93625 ở mốc 192. Bộ lọc hành động khi học cho phép thử nhiều cách chọn mặt kệ hơn bộ lọc triển khai. [Hiệu chỉnh](results/p5t_calibration.csv) dùng các seed 270000–270099 và ca rủi ro đã biết. Bản cuối chọn phương án 0 cho chỉ lấy và 2 cho lấy kèm fill. Khi có fill, xe có thể hoàn tất việc đặt hàng còn tối đa 6 tick nếu có đủ biên lửa và lối thoát. Xe đang mang hàng chỉ xét đi tiếp sau khi kiểm tra hành lang.
- [Đợt thử đầu](results/p5t_pilot.csv) ghi nhận hai lượt cháy tại seed 290075. Đợt này được giữ nguyên trong [hồi quy](results/p5t_regression.csv) sau khi bổ sung kiểm tra làn bắc. [Đợt thứ hai](results/p5t_interim.csv) không ghi nhận xe 5T cháy nhưng tăng từ 116 lên 129 chuyến tay không so với 5S. Đưa cả đợt này vào hồi quy và siết điều kiện xuất xe lấy hàng xa khi có khả năng bị gọi về sớm. Bộ độc lập dưới đây tách riêng khỏi các ca đã dùng để chỉnh luật. Phát lại dùng 20 seed đầu của bộ phát triển mỗi chế độ.

### Kết quả độc lập

Ba xe dùng chung một cửa trong kho 120 × 60, năm người đi bộ, 360 tick, 200 mana mỗi xe. Các tầng dùng cùng lịch người, lửa, đơn hàng và báo hết hàng. Mana tính theo tick hoạt động và xoay, kể cả khi xe không giao được hàng.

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

### Đọc kết quả theo từng mục tiêu

- **Số chuyến trống.** Khi chỉ lấy, số chuyến trống giảm từ 28/153 chuyến về ở 5S xuống 24/147 ở 5T. Khi có fill, số chuyến trống tăng từ 60/329 lên 64/332. Nếu gộp hai chế độ, 5T có cùng số chuyến trống và ít hơn ba chuyến về. Tỷ lệ tay không tăng nhẹ từ 18,26% lên 18,37%.
- **Giá trị và fill.** Khi chỉ lấy, so với 5S, 5T giao nhiều hơn ở 5 ca, bằng ở 84 và ít hơn ở 11. Khi có fill, các con số là 4, 83 và 13. Số kiện fill tăng ở 8 ca, bằng ở 82 và giảm ở 10. Seed 310012 giảm 102 điểm giao trong cả hai chế độ. Mở bảng chi tiết và sắp theo mức giảm để kiểm tra những ca này. Khi chỉ lấy ở seed 310025, 5S có một xe cháy còn 5T đưa hàng về và tăng 41 điểm giao.
- **Hiệu suất năng lượng.** Tiêu hao giảm 3,255 mana/ca khi chỉ lấy và 2,76 khi có fill. Số điểm giao cũng giảm, lần lượt 2,36 và 4,05 so với 5S. Nếu tính 20 điểm cho mỗi kiện fill, 5T tiêu hao khoảng 125,69 mana trên 100 điểm hàng, so với 124,27 ở 5S. Vì vậy lợi ích về tổng mana chưa chuyển thành lợi ích trên mỗi đơn vị hàng.
- **Khả năng thực hiện kế hoạch.** Trong [272 kế hoạch](results/p5t_audit.csv), xe xử lý đúng hai điểm đầu rồi giao hàng 87 lần và hoàn tất cả chuỗi đúng thứ tự 63 lần. Số chuyến hoàn tất từ hai việc trở lên giảm từ 179 xuống 163. Một chuyến có thể cập nhật kế hoạch nhiều lần. [Ví dụ R1 tại tick 50](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5t&mode=mixed&seed=270000&tick=50#sensor) cho thấy xe đổi bước từ (11,113) sang (12,114) sau khi fill và lấy ba kiện. R1 giao 104 điểm tại tick 68.
- **Riêng phần học.** [Thay trọng số](results/p5t_ablation.csv) trên 30 seed phát triển, giữ nguyên luật 5T. So với trọng số 5S nối thêm tám hàng bằng 0, khi chỉ lấy, mạng mới tăng 0,27 điểm giao và giảm 0,9 mana/ca. Khi có fill, mạng mới giảm 0,17 điểm giao và 0,17 mana/ca, cùng 83 kiện fill. Số chuyến trống giảm một chuyến ở mỗi chế độ. Không thể quy toàn bộ khác biệt giữa hai tầng cho trọng số.
- **An toàn và giới hạn.** [Kiểm toán](experiments/audit_p5t.py) xét từng tick, bao gồm cả đổi chỗ trực diện. Có 322 lượt đổi bước hoặc chờ khi nhận diện người, không ghi nhận xung đột. Trên 1.118 ca hồi quy, 5T không có xe cháy hoặc cạn pin và giảm chuyến trống từ 645 xuống 632, song fill ít hơn 5S 13 kiện. Kết quả an toàn giới hạn trong các mô phỏng đã chạy.

<a id="hoc-lien-ket"></a>
## Mở rộng · Học liên kết trên từng xe

**Đề xuất thử nghiệm riêng, chưa triển khai trong 5K.** [FedAvg của McMahan và cộng sự](https://proceedings.mlr.press/v54/mcmahan17a.html) cho phép mỗi xe giữ lịch sử tại chỗ, huấn luyện cục bộ rồi gửi cập nhật để tổng hợp theo số mẫu. [Liu, Wang và Liu](https://arxiv.org/abs/1901.06455) đã nghiên cứu chia sẻ kinh nghiệm học tăng cường cho robot di chuyển. Hiệu quả với kho COSH cần được đo riêng.

- **Khi chạy** mỗi xe tự chấm việc, ước tính đường về và thời điểm sạc. Xe gửi vài lựa chọn tốt nhất cùng mức pin và thời gian dự kiến. Trung tâm giữ quyền phân công cuối, khóa ngăn, giải quyết xung đột di chuyển và điều tiết cửa, trạm sạc. Phần giảm tải theo tick đến từ chuyển suy luận sang xe.
- **Giữa các ca** có thể thử FedAvg cho phần chung của mạng phân công, giữ lớp cuối riêng để mỗi xe thích nghi với tuyến thường đi. Chỉ cập nhật khi đỗ hoặc sạc. Xe làm việc ở các vùng khác nhau có thể học lệch nhau, một rủi ro được phân tích trong [SCAFFOLD](https://proceedings.mlr.press/v119/karimireddy20a.html).
- **Cách kiểm chứng** so sánh 5K tập trung, suy luận cục bộ với trọng số cố định và suy luận cục bộ kèm FedAvg trên cùng seed. Đo thời gian CPU trung tâm, độ trễ p95 mỗi tick, byte trao đổi mỗi ca, chi phí tính toán từng xe, giao, fill, cháy và chạm 0 pin. Một xe đơn lẻ chỉ cần học cục bộ. Chi phí đồng bộ có thể lớn hơn phần tiết kiệm khi đội chỉ có ba xe.

<a id="tang-5u"></a>
## 26. Tầng 5U · Phí xoay trong bán kính ba ô

[Bật/tắt t(n)](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5u&scene=clear&tick=11#turns) · [Đối chiếu 5O, 5S, 5T và 5U](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5u#objectives) · [Biểu đồ](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-5u) · [Cây thuật toán](https://kieuducthien-art.github.io/COSH/tree.html#5u) · [Notebook 05U](notebooks/05u_phi_xoay.ipynb)

### Khi nào tính phí xoay?

[Trình tìm đường](src/planners/turns.py) lưu vị trí, hướng đến ô và thời điểm dự báo khi có người. Hàng đợi A* sắp theo **f(n) = g(n) + h(n) + t(n)**.

- **g** cộng một đơn vị mỗi bước hoặc tick chờ. Khi dự báo người đi bộ, g còn cộng chi phí đến gần và chờ. Cấm bước vào ô người đang đứng hoặc sắp tới. Tầng đặt chỗ kiểm tra lại cả đội trước khi di chuyển.
- **h** là khoảng cách BFS trên lưới kho tĩnh tới đích, bỏ qua vật cản di động. Khi dự báo người trong năm tick, h ước lượng phần đường còn lại sau chân trời dự báo.
- **t** cộng dồn 0,5 cho mỗi góc 90° tại các **ô nơi xe đổi hướng** thỏa |Δhàng| + |Δcột| ≤ 3, đo từ vị trí xe khi bắt đầu lần tìm đường này. Đổi hướng 180° cộng 1. Xe chưa có hướng hoặc đứng chờ không phát sinh góc xoay. Một góc ở ô thứ tư chưa ảnh hưởng lần tìm này. Sau mỗi bước, xe đặt lại tâm và tính lại.
- **Công tắc** `turn_enabled` trong [cấu hình](configs/p5u_local.json) bật mặc định. Chỉ cần quan sát có lửa ở bất cứ vị trí nào, đội 5U đặt t = 0. [Kiểm thử báo cháy giữa chuyến](tests/test_local.py) kiểm tra t còn bật ở tick 11 và tắt từ tick 12 khi có lửa. Ưu tiên thoát hiểm và các ràng buộc về người, ô cấm, lối về vẫn áp dụng. Khi đường ngắn đã biết còn trống và không cần tính t, xe dùng trực tiếp đường ngắn đó. Phép kiểm tra ngân sách chuyến vẫn ước lượng cả năng lượng xoay.
- **Pin thực** luôn trừ 1 mana/tick hoạt động và 0,5 mana/góc 90° đã thực hiện, gồm cả khi nhường đường. [Bộ đo](src/simulation/steering.py) ghi giao dịch khi xe thực sự di chuyển. Không trừ t lần thứ hai.

### Thử riêng công tắc khi không có lửa

[20 cặp ca](results/p5u_turns.csv) dùng 10 seed 322000–322009, mỗi seed ở hai chế độ. Giữ cùng mạng, đơn hàng, đường đi của năm người và ba xe. Dashboard phát lại cả hai phương án của seed 322000. Bấm **Tới bước đầu tiên khác nhau** rồi đổi công tắc để xem khác biệt. Chuyển công tắc thay toàn bộ lượt chạy từ tick 0 và giữ con trỏ ở cùng tick.

| Chế độ | Tắt → bật · mana xoay/ca | Tổng mana/ca | Giao/ca | Fill tổng |
|---|---:|---:|---:|---:|
| Chỉ lấy | 22,2 → 11,4 | 304,5 → 300,5 | 231 → 234,9 | — |
| Lấy + Fill | 34,4 → 25,2 | 445,4 → 441,1 | 234,3 → 233,8 | 56 → 60 |

Phí xoay giảm 35,34% nhưng tổng mana chỉ giảm 1,11%. Đổi đường có thể làm thay đổi số bước và những việc được giao tiếp theo. Trong quá trình phát triển, một xe đi sau hai người bị cạn pin tại seed 322008 khi tắt t. 5U bổ sung dự phòng bằng nửa quãng đường về trong ca không lửa và kiểm tra khả năng chờ an toàn. Ở 40 lượt thử cuối, pin thấp nhất còn 21 mana. Bộ này có tham gia sửa luật.

### Ghép đơn khi lửa gần cửa

[LocalDispatch](src/planners/rl_dqn/local.py) học tiếp ba mạng phân công, giới hạn xe và sạc từ 5T. Mạng phân công mở rộng 118 → 124 đầu vào. Sáu biến mới mô tả giá trị trên mỗi bước tăng thêm, tỷ lệ này sau khi xét biên thời gian, giá trị của điểm đầu trên thời gian phục vụ, cơ hội ghép Fill, chi phí đi thêm và biên thời gian chuẩn hóa. Biên được chia cho 8 cộng thời gian đến và nâng, rồi chặn trong [0,1]. Đây là hệ số xếp hạng, không phải xác suất thống kê.

Mỗi phương án gồm điểm đầu và tối đa hai lượt lấy tiếp. Xe giữ chỗ cho điểm đầu, thông báo dự định, chấm lại sau mỗi lần phục vụ. Điểm trạng thái dùng khi học là 9 × (giá trị đã giao + giá trị Fill) − 1,75 × (tick hoạt động + mana xoay) − số lần nhường − 110 × số chuyến trống − 2.200 × chỉ báo mất xe. Mạng dùng chênh lệch điểm và thông tin cả đội. Điểm báo cáo giữ công thức chung **giao + 20 × Fill − 100 × xe cháy − 0,1 × mana**.

[Huấn luyện](results/p5u_training.csv) dùng 192 ca từ seed 320000. [Kiểm định](results/p5u_validation.csv) so mốc 64, 128 và 192 trên 20 seed từ 321000 ở cả hai chế độ. Chọn mốc 64. [Bộ phát triển](results/p5u_calibration.csv) dùng lại 100 seed của 5T. Chọn cấu hình 2 khi chỉ lấy và 1 khi có Fill, đánh số từ 0. Sau hiệu chỉnh, chạy lại ba cấu hình để lưu số liệu cùng luật. Không dùng bộ độc lập mới để chọn luật.

Xe 5U từng đi sát lửa khi né người ở seed 310025. Khi còn một đường về cách lửa ít nhất ba ô, xe giữ vùng đệm này trong tìm kiếm né người. Tám ca hồi quy ban đầu bị cắt lối về ở sáu seed 172060, 173063, 186096, 191017, 260009 và 260192. Xe kiểm tra thêm thời gian đi tới kệ, nâng và băng qua lối phía bắc hoặc phía đông khi lửa lan. [1.118 ca hồi quy](results/p5u_regression.csv) sau sửa không có xe 5U cháy hoặc cạn pin. Chuyến tay không giảm từ 632 xuống 604 so với 5T.

### Kết quả độc lập

[800 lượt](results/p5u_holdout.csv) dùng cùng 100 seed 330000–330099 cho hai chế độ và bốn phiên bản. Mỗi ca 360 tick, kho 120 × 60, ba xe, năm người. Vì cả bộ có lửa ngay từ đầu, kết quả này không đo tác dụng riêng của t(n).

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

Trên **200 ca độc lập**, 5U giảm tiêu hao từ 81,92 xuống 77,97 mana/ca (−4,82%) và giảm số chuyến tay không từ 92 xuống 86 so với 5T. Không ghi nhận xe 5U cháy, cạn pin, trùng ô hoặc đổi chỗ trực diện. Pin thấp nhất còn 92/200. Giá trị giao chưa vượt 5O ở cả hai chế độ và Fill thiếu 4 kiện so với 5S. Điểm tổng của 5U giảm từ 54,948 xuống 52,708 điểm/ca so với 5T.

- **Hiệu quả ghép việc.** 5U giảm số chuyến về từ 431 xuống 414. Tỷ lệ tay không giảm từ 21,35% còn 20,77%, nhưng số chuyến làm ít nhất hai việc cũng giảm từ 123 xuống 114. Trong 194 kế hoạch có ghép, 43 lần xe thực hiện đúng hai điểm đầu và giao hàng, 33 lần thực hiện đủ chuỗi. Một chuyến có thể phát sinh nhiều kế hoạch.
- **Năng lượng.** So với 5T, 5U giảm 4,88 tick hoạt động/ca, phí xoay lại tăng từ 6,97 lên 7,90 mana/ca. Mức giảm tiêu hao chung chủ yếu đến từ việc xe hoạt động ít hơn.
- **An toàn.** [Kiểm tra từng tick](results/p5u_audit.csv) cho thấy 276 lượt đổi bước hoặc chờ khi thấy người, không có xe trùng ô hay đổi chỗ trực diện với người hoặc xe khác. Số lượt xe cách người tối đa một ô giảm từ 217 xuống 167. Kết quả mô phỏng chưa bảo đảm cho kịch bản khác.
- **Tác động riêng của trọng số.** [Giữ luật 5U, đổi mạng](results/p5u_ablation.csv) trên 30 seed phát triển. Chỉ lấy cho cùng kết quả trung bình. Khi có Fill, mạng mới giao thêm 0,30 điểm/ca và dùng thêm 1,63 mana/ca, cả hai cùng đặt 81 kiện. Chưa có bằng chứng việc học thêm giúp giảm tiêu hao riêng rẽ.

<a id="tang-5v"></a>
## 27. Tầng 5V · Dự báo lửa chặn lối về

[Theo dõi xe](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5v#passage) · [So bốn thuật toán](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-5v) · [Notebook](notebooks/05v_du_bao_lua.ipynb) · [Tái lập](ARCHITECTURE.md#tai-lap-5v)

### Xe còn đủ thời gian ghé kệ không?

Giả sử xe cần 6 tick để tới kệ và đặt hàng. Trên lối về, xe phải đi thêm 4 bước để qua một ô hẹp. Nếu lửa có thể tới ô này sau 13 tick, xe còn 3 tick dự phòng. Chỉ cần chờ người đi bộ thêm 4 tick thì kế hoạch cũ đã trễ. Vì vậy xe tính lại sau mỗi bước.

1. **Quan sát.** [ForecastVehicle](src/planners/rl_dqn/passage.py) so đám cháy hiện tại với tối đa tám tick trước. Gọi ΔA là số ô mới cháy, N và E là số ô mặt lửa đã tiến về phía bắc và đông. Tốc độ lan được biểu diễn bằng số tick cần để lan một ô. Với cấu hình 6, thời gian danh định là 7,15 tick/ô khi có lửa.
2. **Ước tính.** Hệ số giảm nếu lửa lan nhanh. Đây là quy tắc ước tính, không phải xác suất cháy. Dùng khoảng cách Manhattan đến ô cháy gần nhất theo [FireField](src/planners/rl_dqn/delivery.py). Lửa lan ngẫu nhiên nên có thể tới sớm hơn.
3. **Tìm lối về.** [escape](src/planners/rl_dqn/routes.py) xét các bước giảm khoảng cách BFS tới cửa. Mỗi đường nhận điểm bằng số tick còn dư tại ô bất lợi nhất. Chọn đường có điểm lớn nhất trong các đường ngắn nhất. Cửa được bảo vệ. Tổng thời gian tính cả đi tới mặt kệ và nâng hàng. Hai hướng tiếp cận kệ cũng phải được xem xét. Chỉ cần một hướng đi hợp lệ.
4. **Chặn chuyến rủi ro.** Từ chối nếu không giữ được biên tối thiểu 2 tick hoặc nếu mặt kệ cách lửa dưới 3 ô. Khi điểm phát lửa ban đầu cách cửa dưới 16 ô, kiểm tra riêng thời gian đi qua lối bắc và đông, thêm dự phòng cho xe mới xuất phát. Từ 16 ô trở lên, dùng thêm luật hành lang 5U. Xe có thể đổi mặt kệ hoặc quay về khi điều kiện xấu đi.
5. **Ghép đơn.** [bundle_plans](src/planners/rl_dqn/bundles.py) xét tối đa hai điểm lấy sau điểm đầu. Những điểm này chỉ là dự kiến. Sau mỗi điểm, xe xét lại công việc và nguy cơ, tránh để nhiều xe cùng nhận một ngăn. Chuyến đã hoàn thành fill được tính có ích kể cả khi không mang hàng về.
6. **Di chuyển.** Xe nhận biết người trong bán kính Manhattan 3 ô. Dùng ý định bước kế tiếp và vận tốc vừa quan sát để dự báo tối đa 5 tick. Hệ thống chặn trùng ô và đổi chỗ trực diện. Trong tình huống có lửa, t(n) tự tắt nhưng xoay thật vẫn trừ 0,5 mana mỗi góc 90°. Mỗi xe khởi đầu với 200 mana và dành 22 mana dự phòng khi xét nhiệm vụ.

```text
τ = max(3.8, 7.15 − 0.17 × max(0, ΔA − 4) − 0.45 × max(0, max(N,E) − 1))
ETA_lửa(p) = τ × khoảng_cách_đến_lửa(p)
ETA_xe(p)  = bước_đến_kệ + tick_nâng_còn_lại + bước_từ_kệ_đến_p
biên(P)    = min trên các ô p của P [ETA_lửa(p) − ETA_xe(p)]
```

**Đọc bản phát lại.** Chọn 5V rồi bấm **Tới lúc ít dư nhất**. Đường đứt là lối về dự kiến của xe có biên nhỏ nhất ở tick đang xem. Vòng cam đánh dấu ô quyết định trên lối về. Thanh ngang so dự báo với lúc lửa thực sự tới ô này. Mọi thông tin tương lai về lửa chỉ dùng ở bước kiểm tra sau ca và hiển thị. Biên cuối cùng để nhận việc có thể nhỏ hơn số trên màn hình vì còn kiểm tra đường đi và lối hẹp.

### Mạng đã học gì?

[Ba mạng Double-DQN](experiments/train_p5v.py) khởi tạo từ 5U và học tiếp trên 192 ca, seed 340000–340191. Mạng phân công giữ 124 đầu vào cũ và thêm 8 đầu vào, gồm tốc độ lan, thời gian lửa tới, thời gian xe tới, phía của ô nguy hiểm, biên an toàn, dự phòng của chuỗi, hiệu suất và giá trị ghép có xét dự phòng. Mạng trực tuyến chọn hành động tiếp theo. Mạng đích đánh giá hành động đó. Điểm Q được kết hợp với quy tắc chấm đơn, chi phí và giới hạn an toàn.

- Hàm thưởng dùng thay đổi của biểu thức `11 × giá trị giao + 12 × số kiện fill − 2,1 × (tick hoạt động + phí xoay) − số lần chờ − 135 × chuyến tay không − 3000 × chỉ báo sự cố`.
- [Kiểm định](results/p5v_validation.csv) dùng 20 seed 341000–341019 ở hai chế độ. Ưu tiên ít xe gặp sự cố, ít thiếu hụt so với dự phòng 22 mana, sau đó mới xét `giao + 28 × fill − 0,32 × mana − 0,3 × lượt sát người − 18 × chuyến tay không`. Ba mốc 64, 128 và 192 bằng điểm 38,6365, chọn mốc sớm nhất.
- [Thử ban đầu](results/p5v_preliminary.csv) có xe cháy ở 330069, 330073 và 330077. Sau khi thêm kiểm tra qua lối hẹp, [tám cấu hình](results/p5v_calibration.csv) được so trên bộ phát triển 330000–330099. [Thử hồi quy](results/p5v_stress_trial.csv) với cấu hình 4 chỉ lấy và 1 lấy kèm fill có xe cháy ở 181130. Cấu hình 6 có điểm tổng bình quân tốt nhất ở cả hai chế độ trên bộ phát triển.
- **Điểm báo cáo** vẫn dùng cùng công thức cho bốn phiên bản, bằng `giao + 20 × fill − 100 × số xe cháy − 0,1 × mana`. Điểm huấn luyện và kiểm định không thay thế điểm báo cáo.

### Bốn thuật toán trên cùng dữ liệu

[800 lượt chạy](results/p5v_holdout.csv) gồm 100 seed 350000–350099, hai chế độ và bốn chính sách. Mỗi ca dài 360 tick trong kho 120 × 60 có ba xe, năm người, lửa gần cửa và cùng lịch hết hàng. Bộ độc lập tách khỏi huấn luyện, kiểm định, phát triển và hồi quy. Các ca không xuất xe vẫn có mặt trong mẫu.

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

Trên **200 ca độc lập**, 5V dùng 77,405 mana/ca, giảm **9,22%** so với 85,2675 của 5U. Số chuyến tay không giảm từ 93 xuống 83. Cả 10 chuyến giảm đều ở chế độ lấy kèm fill. Không ghi nhận xe 5V cháy, cạn pin, trùng ô hay đổi chỗ trực diện. Mức pin thấp nhất là 112/200 mana.

**Chưa đạt mục tiêu sản lượng.** Giá trị giao của 5V thấp hơn 5O lần lượt 17,79 và 14,69 điểm/ca. 5V hoàn thành 230 kiện fill, ít hơn 5S 17 kiện. So với 5U, điểm tổng bình quân giảm từ 51,688 xuống 49,525. Đội dùng ít pin hơn nhưng cũng thực hiện ít chuyến có nhiều việc hơn.

- **Chỉ lấy.** Cả hai bản 5U và 5V có 37 chuyến tay không, nhưng tỷ lệ tăng từ 37/131 lên 37/128. So với 5U, 5V giảm 4,905 mana và mất 2,69 điểm giao mỗi ca. Ở seed 350011, 5U và 5S đều mất một xe vì cháy. 5V không mất xe.
- **Lấy kèm fill.** So với 5U, 5V tiết kiệm 10,82 mana/ca, giảm tỷ lệ tay không từ 56/294 xuống 46/280. Đổi lại, 5V giao ít hơn 3,61 điểm/ca và đặt ít hơn ba kiện. Số chuyến có cả fill và giao giảm từ 101 xuống 91.
- **Điểm tổng và năng lượng.** 5V tốt hơn 5U ở 53 ca, bằng ở 96 ca và kém ở 51 ca về điểm tổng. Trung bình 5V giảm 7,295 tick hoạt động và 0,5675 mana xoay mỗi ca. Tính cả hai chế độ, đội chỉ có 112 chuyến hoàn thành ít nhất hai việc so với 127 của 5U.
- **Ghép đơn.** [Kiểm tra sau ca](results/p5v_audit.csv) ghi 210 kế hoạch, 43 lần xe giao hàng sau khi làm đúng hai điểm đầu và 33 lần hoàn tất toàn chuỗi. Mỗi lần lập lại được tính riêng nên số kế hoạch khác số chuyến.
- **Dự báo.** Trong 7.838 dự báo xe–tick, lửa tới ô đánh dấu sớm hơn dự kiến 1.515 lần (19,33%). Có 109 lộ trình (1,39%) sẽ gặp ô cháy nếu xe đi đúng đường và thời điểm đã dự báo. Đây là kiểm tra giả định trên lịch lửa sau ca. Xe có thể thu ngắn chuyến hoặc đổi đường ngay ở tick tiếp theo.
- **Né người.** Có 233 lần đổi bước hoặc chờ khi thấy người. Ghi nhận 162 lượt xe–tick cách người không quá một ô, so với 169 của 5U. Số lần gặp thấp hơn có thể do thời gian hoạt động giảm. Không ghi nhận va chạm theo tiêu chí trùng ô hoặc đổi chỗ với người và xe khác.
- **Tách tác động của học.** [30 seed phát triển](results/p5v_ablation.csv) cho mỗi chế độ giữ nguyên luật 5V và thay riêng trọng số. Mạng mới tăng 1,40 điểm giao/ca khi có fill nhưng giảm 0,73 khi chỉ lấy. Số kiện fill và chuyến tay không không đổi. Không thể quy toàn bộ thay đổi giữa 5U và 5V cho mạng.
- **Giới hạn.** Ngoài bộ độc lập, [200 ca phát triển](results/p5v_passage.csv) và [1.118 ca hồi quy](results/p5v_regression.csv) của cấu hình cuối không có xe cháy hay cạn pin. Biên pin thấp nhất trên cả ba bộ là 98 mana. Các kết quả này không bảo đảm với lịch lửa hay kho khác.

### Vì sao R3 bỏ điểm thứ ba?

Trong [ca phát triển 330009](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5v&mode=mixed&seed=330009&robot=2&tick=15#passage), R3 lấy hai kiện trị giá 10 và 38 điểm ở tick 12 và 15. Tại tick 15, xe dự kiến qua ô (2, 112) ở tick 28 và ước tính lửa tới sau đó 12,2 tick. Đến tick 20, kiểm tra an toàn yêu cầu quay về. R3 giao đủ 48 điểm ở tick 25. Ô (2, 112) thực tế cháy ở tick 28. Nếu giữ nguyên lịch cũ, xe và lửa sẽ tới ô đó cùng lúc.

<a id="tang-5w"></a>
## 28. Tầng 5W · Làm tiếp hay quay về?

[Phát lại](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5w#finish) · [So bốn tầng](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-5w) · [Notebook](notebooks/05w_thu_xe.ipynb) · [Tái lập](ARCHITECTURE.md#tai-lap-5w)

### Vấn đề từ 5V

Trong bộ phát lại 5V, xe về tay không có thể vì hàng đã hết trước khi xe đến, hoặc vì phát hiện nguy cơ mất đường về. Ví dụ ở chế độ chỉ lấy, seed 330005 có sự kiện mất hàng ở tick 4. Ở seed 330010 có lệnh thu vì lửa tại tick 25. Giảm số lần gọi xe về chỉ tác động trực tiếp tới nguyên nhân thứ hai. 5W đo riêng lệnh thu vì lửa và kết quả từng việc được giữ lại.

### Hai lần kiểm tra ở mỗi bước

**Bước 1.** [FinishVehicle](src/planners/rl_dqn/finish.py) kế thừa điều kiện quan sát và biên lửa của [5V](src/planners/rl_dqn/passage.py). Nếu đủ biên thì giữ kết quả đó. Khi chuẩn bị rời cửa, xe loại một số chuyến đi đơn lẻ đến kệ xa, giá trị thấp và biên dưới 20 tick. Xe cũng tránh xuất phát muộn để fill ở xa nếu không đủ thời gian dự phòng.

**Bước 2.** Khi biên của bước 1 không đạt, xe đã ở trên sàn có thể xét lại. Đây là một phương án có điều kiện để hoàn tất việc ở gần hoặc ghé thêm một điểm ngắn. Với cấu hình 1, điều kiện gồm những điểm sau.

- Cửa cách lửa ít nhất 8 ô. Số ô mới cháy trong tối đa 8 tick vừa qua không vượt 9. Cả vị trí xe và mặt kệ cách lửa ít nhất 4 ô.
- Cần tối đa 13 tick để đến kệ và hoàn tất nâng hàng. Đường tới kệ tránh vùng cách lửa hai ô. Vẫn còn đủ thời gian ca và ít nhất 26 mana dự kiến sau khi về, gồm mức dự phòng 22 mana của 5V và 4 mana bổ sung.
- Xe và kệ cùng ở phía đông mặt lửa với hành lang đông rộng tối thiểu 7 ô, hoặc cùng ở phía bắc với biên trên tối thiểu 6 ô. Nếu chỉ dựa vào lối bắc, hành lang đông cũng phải còn tối thiểu 7 ô và từ kệ về cửa không quá 18 bước. Loại trường hợp lửa đồng thời tiến sát hai mép kho.
- Đường về dự kiến phải ra cửa và không cắt vùng đệm lửa hiện tại. Kiểm tra lại với tốc độ lan giả định nhanh hơn hoặc bằng dự báo thường, đồng thời dành 2 tick cho chờ người hoặc xe khác. Lấy biên nhỏ hơn giữa dự báo hai chiều và phép thử này. Chỉ cho phép xét tiếp khi còn ít nhất 4 tick.

```text
τ_thử = min(τ_5V, 4.9)                           # tick/ô
T = số bước đến mặt kệ + thời gian nâng còn lại
B(p) = τ_thử × khoảng cách tới lửa ở p − T − số bước từ kệ tới p − 2
biên xét lại = min(biên hai chiều, min B(p) trên lối về trước cửa)
```

Ở khoảng cách 5 ô, lửa có thể đến sau 24,5 tick theo hệ số 4,9. Nếu cần 8 tick để xong việc và 9 bước tới ô này, biên còn 5,5 tick sau khi trừ 2 tick chờ. Nếu một ô khác chỉ dư 3 tick thì cả đường không đạt. Lệnh tiếp tục chỉ có hiệu lực cho bước hiện tại. Những kiểm tra va chạm, báo hết hàng, pin, lửa và nhường đường vẫn có thể đổi quyết định.

### Double-DQN ghép đơn

[Ba mạng](experiments/train_p5w.py) khởi tạo từ trọng số 5V. Mạng phân công giữ 132 biến và thêm 8 biến cho mỗi hành động. Các biến mới mô tả thời gian hoàn tất, tỷ lệ dự phòng trên thời gian phục vụ, tình trạng chuyến chưa có hàng hoặc fill, giá trị trên chi phí đi thêm, khả năng fill, số bước có thể tiết kiệm khi ghép và hai cờ vị trí so với mặt lửa. Xe có thể dự định thêm hai điểm lấy, nhưng chỉ giữ chỗ ở đích hiện tại.

- **Học.** Mạng trực tuyến chọn hành động tiếp, mạng đích tính giá trị của hành động đó. Hàm thưởng đánh giá thay đổi của `14 × giá trị giao + 24 × số kiện fill − 1,9 × (tick hoạt động + phí xoay) − 1,4 × số lần chờ − 155 × chuyến tay không − 4500 × chỉ báo sự cố`. Các quy tắc chấm đơn và ngưỡng an toàn vẫn tham gia cùng điểm Q.
- **Kiểm định.** [96 ca huấn luyện](results/p5w_training.csv) dùng seed 360000–360095. [12 seed kiểm định](results/p5w_validation.csv) từ 361000 đến 361011 chạy ở hai chế độ. Ưu tiên không cháy, không cạn pin và dự phòng 22 mana, rồi xếp theo `giao + 32 × fill − 0,25 × mana − 0,3 × lượt sát người − 20 × chuyến tay không`. Mốc 96 đạt 44,1042 so với 42,0958 ở mốc 48.
- **Chọn cấu hình.** [Bốn cấu hình](results/p5w_exploration.csv) được thử trên 100 seed 350000–350099 từng là bộ độc lập của 5V. Ở chế độ chỉ lấy, cấu hình 1 đạt điểm tổng cao nhất. Khi có fill, cấu hình 3 giao 35,60 điểm/ca nhưng có 50 chuyến tay không và 228 kiện fill. Chọn cấu hình 1 với 34,87 điểm giao/ca, 45 chuyến tay không và 229 kiện fill, ưu tiên giảm tay không trong khi giữ gần mức giao cao nhất.
- **Sửa luật sau hồi quy.** [Lần thử đầu](results/p5w_stress_trial.csv) ghi nhận xe cháy ở hai ca lấy kèm fill. Seed 188108 có chuyến đi sâu về phía tây sau khi đã fill. Seed 260130 vẫn cho xe đi tiếp khi lối đông chỉ còn 4 ô. Cả hai đều có lúc đường phía bắc còn trống nhưng không đủ thời gian để quay lại. Sau đó bổ sung giới hạn hành lang đông và độ dài đường về từ phía tây, áp dụng cho mọi ca. [Đối chiếu trước và sau sửa](results/p5w_calibration.csv) dùng cùng bộ phát triển. Không dùng hai ca lỗi làm bộ kiểm tra độc lập.
- **Đánh giá.** Điểm tổng vẫn là `giá trị giao + 20 × fill − 100 × xe cháy − 0,1 × mana`. Xe có 200 mana, mất một mana mỗi tick hoạt động và 0,5 mana mỗi góc xoay 90°. Khi có lửa, t(n) tự tắt trong tìm đường. Xe nhận biết người trong bán kính Manhattan 3 ô và dự báo 5 tick từ tín hiệu chuyển động. Mỗi ca có ba xe, năm người, một cửa và 360 tick trong kho 120 × 60.

### Cách đọc đối chiếu

[Kiểm tra sau ca](experiments/run_p5w.py) đếm một lần cho mỗi cặp xe và kệ đã có quyết định làm tiếp. Hoàn tất tại kệ nghĩa là đã lấy hoặc đặt hàng. Việc lấy chỉ được tính có kết quả khi giao về cửa trong chính chuyến đó. Lệnh thu được đếm riêng theo cặp tick và xe. 5V và 5W có thể nhận đơn khác nhau, vì vậy không thể coi mỗi lệnh thu giảm đi là một lần tránh được quyết định sai.

[Phân tích ghép cặp](experiments/compare_p5w.py) tính 5W trừ từng mốc trên cùng seed và chế độ. Khi gộp, lấy trung bình hai chế độ của mỗi seed rồi lấy mẫu lại 100 seed có hoàn lại, 10.000 lần. Các khoảng 95% dùng phân vị 2,5% và 97,5%, tính riêng từng chỉ số. Đơn vị là thay đổi bình quân mỗi ca, khác với số kiện hoặc chuyến cộng dồn. Khoảng bao gồm 0 không cho thấy chiều thay đổi rõ trên bộ mẫu này.

### Kết quả trên 100 seed độc lập ở hai chế độ

[Bảng 800 lượt chạy](results/p5w_holdout.csv) áp dụng bốn chính sách cho cùng 200 ca. Kết quả [ghép cặp theo seed](results/p5w_paired.csv) cho thấy chi phí pin giảm chủ yếu khi chỉ lấy hàng.

- **Chỉ lấy.** 5W giảm từ 43 xuống 37 chuyến tay không và từ 51,46 xuống 48,25 mana/ca so với 5V. Khoảng 95% của chênh lệch mana là −6,28 đến −0,37. Giá trị giao giảm 0,80 điểm/ca và thấp hơn 5O 15,45 điểm/ca. Không có lần giữ việc nào ở chế độ này. Phần tiết kiệm xuất hiện khi đội thay đổi cách nhận việc và số chuyến về giảm từ 145 xuống 134.
- **Lấy kèm fill.** 5W giao 35,65 điểm/ca, thấp hơn 5V 1,77 điểm và thấp hơn 5O 12,54 điểm. Đội fill 232 kiện so với 237 của 5V và 245 của 5S. So với 5V, số chuyến tay không tăng từ 44 lên 50 và mana tăng 0,07/ca. Điểm tổng giảm 2,777/ca, với khoảng 95% từ −5,714 đến −0,235.
- **Gộp hai chế độ.** So với 5V, mức dùng pin giảm từ 77,45 xuống 75,88 mana/ca. Khoảng 95% từ −3,57 đến +0,33 còn chứa 0. Giá trị giao giảm 1,285 điểm/ca với khoảng từ −2,75 đến +0,025. Số lượt về tay không vẫn là 87, nhưng tỷ lệ tăng từ 87/431 (20,19%) lên 87/421 (20,67%). Điểm tổng giảm từ 54,775 xuống 53,147, với khoảng chênh lệch từ −3,231 đến −0,218. Kết quả chưa ủng hộ việc thay 5V bằng 5W để tăng hiệu quả chung.
- **Né người và thoát lửa.** 5W đổi đường 399 lần. Lượt sát người tăng từ 245 lên 260. [Nhật ký kiểm tra](results/p5w_audit.csv) không ghi nhận trùng ô hay đổi chỗ trực diện. Pin thấp nhất còn 97/200. Không có xe cháy hoặc cạn pin ở bộ độc lập, [200 ca phát triển](results/p5w_finish.csv) và [1.118 ca hồi quy](results/p5w_regression.csv) sau sửa. Các số 0 chỉ mô tả những ca đã chạy.

### Khi nào việc giữ xe lại giúp ích?

Trong 240 kế hoạch ghép, 45 chuyến thực hiện hai điểm đầu và giao hàng, 34 chuyến hoàn thành cả kế hoạch. Lệnh thu vì lửa giảm từ 53 xuống 48 khi chỉ lấy nhưng tăng từ 81 lên 93 khi có fill. Tám quyết định cho phép đi tiếp chỉ ứng với bốn việc, đều ở chế độ có fill.

1. [Seed 370078, R1](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5w&subset=holdout#finishCase) đã fill tại tick 16. 5V thu xe ở tick 37. 5W cho R1 tiếp tục ở tick 37, 38 và 42, lấy hàng tại tick 43 và giao 34 điểm tại tick 80. Cả đội giao 91 thay vì 57 điểm, cùng fill hai kiện và dùng thêm 11 mana. Ca này được chọn sau đánh giá để xem cách quyết định thay đổi. Thanh thời gian riêng không cộng lại ca này vào bảng thống kê.
2. [Seed phát triển 350046, R2](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5w&mode=mixed&seed=350046&robot=1&tick=24#finish) cho thấy giới hạn của việc kiểm tra từng tick. 5W làm tiếp ở tick 24 rồi thu xe ở tick 25. Cả hai đội giao 0 điểm và fill hai kiện, 5W dùng 97 mana so với 94 của 5V. Các ca 350046 và 350055 được chọn bổ sung cho 18 seed đầu trong phần phát lại để minh họa quyết định hiếm này.

[Thử giữ nguyên trọng số 5V trong cùng luật 5W](results/p5w_ablation.csv) giúp tách ảnh hưởng của huấn luyện. Trên 30 seed phát triển mỗi chế độ, học tiếp giữ nguyên 1.136 điểm giao khi chỉ lấy và tăng từ 1.140 lên 1.168 điểm khi có fill. Tổng mana giảm lần lượt 6 và 21. Số kiện fill và chuyến tay không giữ nguyên. Lợi ích trên mẫu phát triển này chưa chuyển thành mức tăng sản lượng khi so toàn bộ 5W với 5V trên bộ độc lập.

<a id="tang-5x"></a>
## Tầng 5X · Quyết định nhận đơn trước khi rời cửa

5W xét lại một việc ngắn khi xe đã ở trong kho. 5X đánh giá ngay lúc nhận việc, rồi tính lại sau khi fill hoặc lấy xong một kiện. Mục đích là hạn chế những chuyến chỉ có lợi khi mọi điểm ghép đều thành công. [Xem mô phỏng theo tick](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5x#accept) hoặc [mở notebook](notebooks/05x_nhan_don.ipynb).

### Từ một đơn đến quyết định của đội

1. **Kiểm tra mặt kệ.** [Xe 5X](src/planners/rl_dqn/accept.py) loại các ngăn hết hàng, bị giữ chỗ hoặc không còn đủ thời gian và pin. Chi phí cho điểm đầu gồm đi tới kệ, nâng hàng, về cửa và phí xoay dự kiến. Xe giữ dự phòng 22 mana, trả phí xoay thực tế 0,5 mana mỗi góc 90°. Khi có lửa, bộ tìm đường tắt thành phần t(n). Phí xoay thực tế vẫn được trừ.
2. **Dự báo người.** Xe nhận biết người trong bán kính Manhattan 3 ô, dùng ý định bước kế tiếp và vận tốc đã quan sát để dự báo tối đa 5 tick. Mỗi tick có người dự kiến ở cách đường đi không quá một ô làm tăng mức chờ ước tính thêm một. Bộ điều phối vẫn kiểm tra xung đột khi xe thực sự di chuyển.
3. **Chọn chuỗi.** [Bộ ghép 5S](src/planners/rl_dqn/bundles.py) thử thêm tối đa hai lần lấy, có xét sức chứa, hạn về cửa, đơn của đồng đội và quãng đường tăng thêm. Chỉ giữ chỗ chắc chắn cho ngăn đầu. Tại cửa, đơn lấy phải thỏa `giá trị đầu + 0,42 × giá trị đơn lấy tốt nhất trong 7 ô ≥ hệ số × chi phí đầu`. Đơn đi kèm ở đây là đơn có giá trị lớn nhất trong bán kính 7 ô, có thể khác chuỗi được chọn sau đó.
4. **Chấm khả năng hoàn tất.** Với biên dự báo lửa B, số tick chờ D và chi phí C, tính `S = clip((B − D) / (6 + 0,22 × C), 0, 1)`. Điểm đầu dùng chi phí khứ hồi. Điểm ghép dùng biên của chuỗi, cộng quãng đi vòng vào chi phí và cộng một tick chờ cho mỗi điểm ghép. Đây là chỉ số dự phòng. Điểm 0,8 không có nghĩa là xe chắc chắn thành công 80% số lần.
5. **Định giá.** `V = S_đầu × giá_trị_đầu + min(S_đầu, S_ghép) × tổng_giá_trị_ghép`. Ví dụ, một lần fill 20 điểm có chỉ số 0,9, sau đó dự kiến lấy 40 điểm với chỉ số 0,4. Giá trị sau điều chỉnh là 34 điểm. Khi tính kết quả thực, chỉ ghi nhận 20 điểm nếu xe đã fill nhưng chưa giao kiện lấy.
6. **Phân công.** Tám biến mới là hai điểm khả thi, mức chờ, hiệu quả trên chi phí tăng thêm, V, chi phí có nguy cơ lãng phí, khả năng ghép sau fill và tín hiệu đồng đội đang dự định lấy cùng đơn. Mạng phân công dùng 148 biến. Điểm Q kết hợp với các quy tắc ưu tiên và chi phí. Đội phân công đồng thời, tránh chọn trùng ngăn. Khi một kiện fill gần cửa đang chờ và xe vừa đặt xong kiện trước, xe có thể bỏ qua các đơn lấy có giá trị thấp so với chi phí đi thêm.

### Học, chọn cấu hình và sửa lỗi

[Ba mạng Double-DQN](experiments/train_p5x.py) kế thừa trọng số 5W. Trọng số nối tám biến mới ban đầu bằng 0. Trong cập nhật Double-DQN, mạng trực tuyến chọn hành động kế tiếp còn mạng đích định giá hành động đó. Điểm dùng để tính thay đổi phần thưởng là `17 × điểm giao + 26 × điểm fill − 2 × (tick hoạt động + phí xoay) − 1,5 × lượt nhường − 200 × chuyến tay không − 5.500 × chỉ báo sự cố`. Điểm fill bằng 20 lần số kiện. Điểm công bố cho cả bốn thuật toán vẫn là `giao + 20 × kiện fill − 100 × xe cháy − 0,1 × mana`.

- [128 ca học](results/p5x_training.csv) dùng seed 380000–380127. [Kiểm định](results/p5x_validation.csv) chạy hai chế độ trên 16 seed 381000–381015 ở mỗi mốc. Không có xe cháy hay cạn pin ở cả hai mốc. Chọn mốc 64 với 40,471875 điểm kiểm định so với 39,696875 ở mốc 128. Điểm này dùng công thức riêng `giao + 32 × kiện fill − 0,25 × mana − 0,3 × lượt sát người − 20 × chuyến tay không`.
- [Thử cấu hình](results/p5x_exploration.csv) trên 100 seed phát triển 370000–370099, từng là bộ độc lập của 5W. Lần đầu thử các cấu hình 0–11 và chọn 5 cho chỉ lấy, 11 cho lấy kèm fill. [Trên bộ phát triển](results/p5x_accept_trial.csv), không có xe cháy. [Hồi quy ban đầu](results/p5x_regression_trial.csv) lại có 10 xe cháy trên 1.118 ca. Seed 172060 cho thấy xe đã lấy hàng ở tick 26, lửa lên tới hàng trên cùng khi xe đang về và xe cháy ở tick 120. Ở seed 186096, việc tiếp tục lấy hàng phía nam khiến xe không kịp qua lối đông ở cả hai chế độ.
- Thêm kiểm tra thời gian qua lối phía bắc và đông khi mặt lửa lan theo hai hướng. [Thử lại trên bộ hồi quy](results/p5x_regression_crossing.csv) không ghi nhận xe cháy hoặc cạn pin, nhưng [trên bộ phát triển](results/p5x_accept_crossing.csv) số kiện fill giảm từ 240 xuống 225. Vì vậy thử thêm các cấu hình 12–14 để so sánh cách kiểm tra đường về. Các ca đã dùng để sửa lỗi được tách khỏi bộ độc lập.
- Ở chế độ lấy kèm fill, cấu hình 12 dùng lại phép kiểm tra đường thoát của 5W, ưu tiên kiện có hành trình dài vừa phải và cho phép quay lại lấy kiện gần. Trên bộ phát triển, cấu hình này đạt 240 kiện và 44 chuyến tay không, so với 231 kiện và 51 chuyến tay không của cấu hình 13. Cấu hình 13 có giá trị giao cao hơn 3,29 điểm/ca. Tôi chọn cấu hình 12 để ưu tiên số kiện fill và giảm chuyến tay không. Chỉ lấy dùng cấu hình 5 với kiểm tra hành lang, ưu tiên hạn chế các chuyến tốn pin.
- [Lượt thử tiếp theo](results/p5x_regression_witness.csv) ghi nhận một xe cháy ở seed 181267. R2 hoàn thành kiện đầu ở tick 12. Tới tick 20, xe nhận thêm việc với điểm 0,558 và dự tính mất 46 mana. Xe đã fill xong ở tick 44, nhưng bị chặn lối đông và cháy ở tick 89. Phiên bản cuối từ chối việc ở chế độ lấy kèm fill khi đồng thời thỏa năm điều kiện gồm nhận ở cửa từ tick 12, lối đông rộng tối đa 8 ô, kệ nằm phía nam điểm phát lửa, đường về dài ít nhất 15 bước và điểm khả thi dưới 0,8. Không dùng mã seed để ra quyết định.

### Đọc kết quả

[Bộ kiểm tra](experiments/run_p5x.py) theo dõi từ lần nhận việc đến lần về cửa hoặc kết thúc hoạt động của xe. Một việc lấy được ghi nhận thành công khi đơn được lấy đúng thứ tự và giao trong chuyến đó. Một kiện fill được ghi nhận ngay khi đặt đúng kệ. Nếu xe hoàn thành đơn khác thì chuyến đi có thể có ích dù việc đầu đã dự báo không thành công. Số lượt nhận việc khi xe ở cửa vì vậy khác số chuyến xe đã rời cửa.

Trên dashboard, nút **Đơn ghép kế tiếp** chuyển tới một kế hoạch nhiều điểm. **Xem 5W ở tick hiện tại** cho phép đối chiếu cách chọn đơn trên cùng lịch cháy và cùng năm người. Thanh phát lại dùng 20 seed đầu của bộ phát triển. Bảng mặc định dùng 100 seed 390000–390099 ở cả hai chế độ, giữ riêng trong suốt quá trình học và chọn luật. [Khoảng tin cậy](results/p5x_paired.csv) tính trên 10.000 lần lấy mẫu lại theo seed như tầng 5W.

### Kết quả độc lập trên 200 ca

[Bảng kết quả](results/p5x_holdout.csv) có 800 dòng cho bốn chính sách. Mỗi ca kéo dài 360 tick, ba xe trong kho 120 × 60, năm người, lửa gần cửa. Không loại ca có xe cháy hay ca không xuất xe.

| Chỉ số | Chỉ lấy, 5W → 5X | Lấy kèm fill, 5W → 5X |
|---|---:|---:|
| Giá trị giao/ca | 36,62 → 33,94 | 33,64 → 33,97 |
| Kiện fill | — | 247 → 243 |
| Chuyến tay không | 29 → 32 | 56 → 53 |
| Mana/ca | 46,19 → 41,23 | 108,38 → 103,73 |
| Điểm tổng/ca | 32,001 → 29,817 | 72,202 → 72,197 |
| Lượt sát người | 38 → 33 | 105 → 127 |

**Năng lượng.** Trung bình hai chế độ, 5X giảm từ 77,285 xuống 72,480 mana/ca, tiết kiệm 6,22%. Khoảng bootstrap 95% của chênh lệch 5X trừ 5W là −8,035 đến −1,695 mana/ca. Cả hai chế độ đều giảm. Ở chế độ chỉ lấy, 5X dùng ít hơn 4,96 mana mỗi ca nhưng giao ít hơn 2,68 điểm. Khi có fill, 5X tiết kiệm 4,65 mana và giao thêm 0,33 điểm, gần như vừa đủ bù phần điểm mất đi do giảm bốn kiện fill.

**Sản lượng.** Giá trị giao vẫn kém 5O 17,54 điểm/ca ở chế độ chỉ lấy và 8,30 điểm/ca khi có fill. So với 5S, 5X ít hơn sáu kiện fill trên 100 ca. Hai bản 5W và 5X cùng có 85 chuyến tay không. Tỷ lệ tăng từ 85/428 (19,86%) lên 85/419 (20,29%). Điểm tổng gộp giảm từ 52,1015 xuống 51,007. Khoảng 95% của chênh lệch là −3,200 đến +1,070, chưa cho thấy bản nào có lợi thế rõ về điểm tổng.

**Mức độ hữu ích của dự báo.** [Nhật ký](results/p5x_audit.csv) ghi 420 lần nhận đơn ở cửa. Ở nhóm điểm từ 0,8 trở lên, xe hoàn thành đúng việc đầu 321/397 lần (80,86%). Nhóm dưới 0,8 hoàn thành 5/23 lần (21,74%). Nhóm điểm thấp khá nhỏ. Số liệu này chỉ phản ánh những việc đã nhận. Trong 220 kế hoạch ghép, 67 lần xe thực hiện đúng hai điểm đầu và giao về cửa, 52 lần xe hoàn thành toàn bộ chuỗi. Một chuyến có thể lập nhiều kế hoạch. Chốt chuyến ngay khi xe về cửa, kể cả khi được phân công lại trong cùng tick.

**An toàn.** Bản cuối không ghi nhận cháy xe, cạn pin hoặc chuyến chưa về trên [1.118 ca hồi quy](results/p5x_regression.csv), [200 ca phát triển](results/p5x_accept.csv) và 200 ca độc lập. Trên bộ độc lập, pin thấp nhất còn 92/200 mana, xe đổi bước hoặc chờ để tránh người 232 lần. Không ghi nhận trùng ô hay đổi chỗ trực diện. Số lượt cách người tối đa một ô tăng từ 143 lên 160 so với 5W. Kết quả này chưa bảo đảm an toàn ở tình huống ngoài mô phỏng.

**Ảnh hưởng riêng của học tiếp.** [Giữ nguyên luật 5X và đổi trọng số](results/p5x_ablation.csv) trên 30 seed phát triển mỗi chế độ cho thấy chỉ lấy có cùng 1.195 điểm giao, tám chuyến tay không và 1.306 mana. Ở chế độ lấy kèm fill, hai bộ trọng số đều giao 1.139 điểm. Học tiếp tăng từ 79 lên 80 kiện, giảm từ 11 xuống 10 chuyến tay không và dùng thêm 26 mana. Do đó không thể quy toàn bộ mức tiết kiệm pin cho việc huấn luyện mạng.

### Hai ví dụ phát triển

- [Seed 370007, tick 2](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5x&mode=mixed&seed=370007&tick=2&robot=2#accept) cho thấy R3 ghép một đơn lấy vào chuyến fill. Xe đặt kiện ở tick 15, lấy hai kiện tại tick 18 và 43, rồi giao 55 điểm tại tick 68. R2 quay về ở tick 14 và nhận việc tiếp ngay. Cả đội giao 73 thay vì 55 điểm, fill bốn thay vì ba kiện và dùng 172 thay vì 180 mana.
- [Seed 370005, tick 0](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5x&mode=mixed&seed=370005&tick=0&robot=0#accept) cho thấy chi phí của việc quay về sớm. 5W giao 81 điểm, fill bốn kiện và dùng 189 mana. 5X giao 13 điểm, fill ba kiện và dùng 108 mana. Đây là lý do phải theo dõi đồng thời sản lượng và năng lượng.

<a id="tang-5y"></a>
## Tầng 5Y · Dự báo xác suất trước khi phân công ba xe

[Phát lại từng lần nhận đơn](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5y#probability) · [Xem các nhóm xác suất](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5y&subset=holdout#calibration) · [Tái lập thí nghiệm](ARCHITECTURE.md#tai-lap-5y)

### Xác suất này trả lời câu hỏi gì?

Khi xe nhận một việc, liệu xe có làm đúng việc đó trước khi kết thúc chuyến? Với việc lấy, xe phải đưa hàng về cửa trong chính chuyến này. Với fill, chỉ cần đặt đúng kiện vào đúng ngăn. Nếu đổi sang việc khác, việc ban đầu không được tính thành công. Một xe có thể đóng góp nhiều mẫu trong một chuyến. Khi xe trở lại cửa và nhận việc ngay trong cùng tick, chuyến trước được chốt trước khi tính kết quả chuyến mới.

[Trình tạo dữ liệu](experiments/fit_p5y.py) chạy lại 5X với ba xe và năm người trên các lịch cháy khác nhau. Nhật ký gồm các việc được nhận tại cửa và trong chuyến. [Bảng huấn luyện](results/p5y_orders.csv) có 1.315 việc trên 200 seed 400000–400199, cùng 294 việc kiểm định trên 50 seed 401000–401049. Mỗi seed được chạy ở cả hai chế độ. Mẫu chỉ chứa việc 5X đã nhận. Mô hình chưa biết việc bị từ chối có thành công nếu xe nhận hay không.

### Mạng 18 → 12 → 1

[Mạng dự báo](src/planners/rl_dqn/completion.py) dùng 18 biến tại thời điểm phân công. Chúng mô tả vị trí xuất phát, loại việc, tick, thời gian phục vụ, đường về, chờ tránh người, biên lửa, khoảng cách từ lửa đến kệ và cửa, tốc độ tăng diện tích cháy, khoảng trống hai hành lang, áp lực thời gian qua từng lối, hàng đang chở, số xe khác, điểm khả thi 5X và cờ lối hẹp. Mã seed, diễn biến lửa tương lai và kết quả cuối chuyến không đi vào mạng.

1. Chuẩn hóa theo trung bình và độ lệch chuẩn của tập học. Chặn giá trị chuẩn hóa trong khoảng −4 đến 4.
2. Tính lớp ẩn `h = tanh(xW + b)`, sau đó `p = sigmoid(hv + c)`. Tối ưu bằng mất mát entropy chéo nhị phân và phạt trọng số lớn. Dự báo p áp dụng cho việc đầu tiên ở thời điểm quyết định. Điểm cho những việc ghép sau vẫn là chỉ số dự phòng của 5X.
3. Chọn [vòng 73 trong 80 vòng](results/p5y_fit.csv) theo Brier thấp nhất trên bộ kiểm định. Brier là trung bình của `(p − kết quả)²`, càng nhỏ càng tốt. Mạng đạt 0,1204 so với 0,1969 khi luôn dự báo tỷ lệ thành công trung bình của tập học. Chỉ số 5X nếu dùng trực tiếp như xác suất đạt 0,2041. Đây là kết quả chọn mạng. Phần đánh giá độc lập dùng quyết định do chính 5Y đưa ra.

### Phân công khi chỉ có một cửa

Xe đánh giá một việc đầu và tối đa hai điểm lấy thêm. Với mỗi ứng viên, 5Y tính `giá trị kỳ vọng = p × (giá trị đầu + điểm khả thi phần ghép × giá trị phần ghép)`. Đây là ước lượng dùng để xếp thứ tự. Khi chấm kết quả, hệ thống chỉ cộng hàng thực giao và kiện đã fill.

- [Bộ điều phối](src/planners/rl_dqn/probability.py) xét tối đa mười ứng viên có điểm cao để tìm một hoặc hai việc khác cho các xe còn lại. Nó trừ điểm nếu các chuỗi định lấy cùng kiện hoặc các mặt kệ cách nhau dưới sáu ô. Kế hoạch này ước tính lợi ích cho đồng đội, không cấp quyền xuất ba xe cùng lúc. Mỗi tick chỉ một xe được phép rời cửa. Các xe tiếp theo sẽ tính lại bằng quan sát mới.
- Mạng phân công có 156 biến, kế thừa 148 biến từ 5X. Tám biến mới gồm xác suất, giá trị đầu có trọng số, giá trị dự kiến cả chuỗi, hiệu quả trên chi phí tăng thêm, chi phí rủi ro, xác suất kết hợp cờ fill, tín hiệu trùng đơn và điểm cho đồng đội. Đơn có xác suất thấp tại cửa bị trừ 150 điểm khi đấu giá. Xe có thể chọn ở lại. Đơn trong chuyến vẫn được xem xét vì chi phí đi thêm có thể rất nhỏ.
- Các ràng buộc về pin, đường thoát, tránh trùng ô và đổi chỗ vẫn hoạt động. Khi có lửa, thành phần t(n) không tham gia tìm đường. Mỗi xe có 200 mana và trả 0,5 mana cho mỗi góc xoay 90° đã thực hiện. Xe nhận biết người trong bán kính ba ô, dự báo chuyển động đến năm tick và chọn lại đường khi cần.

### Huấn luyện Double-DQN

[Ba mạng](experiments/train_p5y.py) điều khiển số xe, phân công và sạc được khởi tạo từ 5X. Mạng dự báo xác suất được giữ cố định. Mạng trực tuyến chọn hành động kế tiếp, mạng đích định giá hành động đó. Phần thưởng lấy biến thiên của `19 × điểm giao + 30 × điểm fill − 2,35 × (tick hoạt động + phí xoay) − 2 × số lần nhường − 250 × chuyến tay không − 6.500 × chỉ báo sự cố`. Một kiện fill có giá trị 20 điểm.

[128 ca học](results/p5y_training.csv) dùng seed 410000–410127. Hai mốc 64 và 128 hòa nhau ở 51,2984 điểm trên [16 seed kiểm định](results/p5y_validation.csv) từ 411000 đến 411015 mỗi chế độ. Giữ mốc sớm hơn. Bộ phát triển 390000–390099 là bộ độc lập cũ của 5X. Dùng bộ này để chọn cấu hình, tách khỏi các seed 430000–430099 dùng báo cáo cuối.

Cả bốn chính sách dùng chung điểm tổng `giao + 20 × kiện fill − 100 × xe cháy − 0,1 × mana`. Mỗi ca có 360 tick, kho 120 × 60, ba xe, năm người và lửa gần cửa. Các số trung bình gồm cả ca không xuất xe. Khoảng 95% lấy mẫu lại 10.000 lần theo seed, giữ hai chế độ cùng nhau. Các lượt nhận trong một chuyến có liên hệ với nhau nên không coi chúng là những ca thử độc lập.

### Khi nào cần thận trọng hơn ở cửa?

[Chín cấu hình](experiments/tune_p5y.py) được [đo trên cùng 100 seed phát triển](results/p5y_exploration.csv). Với chế độ chỉ lấy, cấu hình 8 tiêu hao 3.773 mana và có 10 chuyến tay không. Cấu hình 5 giao nhiều hơn 293 điểm nhưng tốn thêm 684 mana và có thêm sáu chuyến tay không. Với chế độ hỗn hợp, cấu hình 7 có điểm tổng cao nhất trên bộ phát triển.

Khi thử cặp 8 và 7 trên [bộ hồi quy](results/p5y_trial.csv), R3 ở ca 260085 nhận việc tại tick 2, quay về từ tick 16 rồi liên tiếp phải nhường người trong lối hẹp. Xe hết pin ở tick 204. Đây là sự cố của bản thử trước khi mở bộ độc lập.

Khi có fill và đám lửa ban đầu cách cửa tối đa 12 ô Manhattan, [hàm chọn cấu hình](experiments/run_p5y.py) dùng [cấu hình 2](results/p5y_profile2.csv) cho cả ca. Ngưỡng trừ điểm ở cửa tăng từ 0,41 lên 0,56 cho đơn lấy và từ 0,25 lên 0,42 cho đơn fill. Quy tắc này chỉ nhìn bản đồ tại tick 0. Trong ca 260085, mức pin thấp nhất của cả đội sau thay đổi là 166 mana. Trên [1.118 lượt hồi quy](results/p5y_regression.csv), 5Y không có xe cháy hoặc cạn pin. Đây là biện pháp hạn chế việc xuất xe rủi ro, chưa giải quyết triệt để tình huống xe liên tục phải nhường người.

### Tái lập từ thư mục gốc

```sh
python -m experiments.fit_p5y
python -m experiments.train_p5y
python -m experiments.tune_p5y
python -m experiments.controls_p5y
python -m experiments.run_p5y all
python -m experiments.build_tree
python -m pytest -q
```

Để tái hiện riêng hai bản thử hồi quy, dùng `python -m experiments.run_p5y trial` và `python -m experiments.run_p5y profile2`. Lệnh `python -m experiments.run_p5y publish` tạo lại dữ liệu web từ các bảng đã lưu và mô phỏng lại 20 seed minh họa.

### Kết quả trên 100 seed độc lập ở hai chế độ

[Đối chiếu từng ca](results/p5y_holdout.csv) và [chênh lệch theo cặp](results/p5y_paired.csv) cho thấy việc nhận ít chuyến hơn có cả lợi ích lẫn chi phí.

- **Chỉ lấy.** Số chuyến về cửa giảm từ 120 xuống 79, trong đó chuyến tay không giảm từ 33 xuống 7. Tỷ lệ về tay không giảm từ 27,50% xuống 8,86%. Đội tiết kiệm 1.063 mana nhưng chỉ có 72 chuyến về có hàng, so với 87 ở 5X. Giá trị giao giảm từ 3.809 xuống 3.399 điểm. Chênh lệch mỗi ca là −4,10 điểm, khoảng 95% từ −7,93 đến −0,06. So với 5O, 5Y thiếu 22,20 điểm mỗi ca.
- **Lấy kèm fill.** Đội giao 3.500 điểm, tăng 150 so với 5X. Khoảng 95% cho mức tăng mỗi ca từ −1,14 đến +4,17 điểm nên chưa thể khẳng định cải thiện ổn định. Chuyến tay không giảm từ 45 xuống 36 và mana tăng từ 9.709 lên 9.766. Giá trị giao còn kém 5O 16,54 điểm mỗi ca. 5Y và 5X cùng fill 236 kiện. So với 5S, 5Y fill nhiều hơn trong 15 ca, bằng trong 63 ca và ít hơn trong 22 ca, tổng cộng thiếu sáu kiện.
- **Gộp hai chế độ.** Chuyến tay không giảm từ 78 xuống 43 và tiêu hao giảm từ 14.082 xuống 13.076 mana. Khoảng 95% của mức tiết kiệm là 1,93–8,09 mana/ca. Điểm tổng giảm từ 10.470,8 xuống 10.311,4. Chênh lệch trung bình −0,797 điểm/ca có khoảng 95% từ −3,33 đến +1,85.
- **An toàn.** [Đối chiếu vị trí từng tick](results/p5y_audit.csv) không ghi nhận xe trùng ô hoặc đổi chỗ trực diện với xe khác hay người. Có 201 lần đổi đường và 148 lượt xe cách người tối đa một ô, so với 185 lượt sát người của 5X. Cả 358 chuyến của 5Y đều khép lại. Không có xe cháy hay chạm 0 mana. Mức thấp nhất là 100 mana. Kết quả chỉ áp dụng cho mô phỏng đã chạy.

### Dự báo tốt đến đâu?

Trên [573 lượt nhận việc](results/p5y_predictions.csv), 456 việc hoàn tất. [Xác suất trung bình](results/p5y_calibration.csv) là 80,17%, tỷ lệ thực tế 79,58%. Điểm Brier 0,1124 thấp hơn mức 0,1628 khi luôn dự báo bằng tỷ lệ học và 0,1678 khi dùng trực tiếp chỉ số khả thi 5X trên cùng việc. Nhóm dự báo từ 80% trở lên hoàn tất 340/365 việc. Ở nhóm 20–40%, mô hình dự báo trung bình 32,13% nhưng chỉ có 7/33 việc thành công. Chỉ đo được những việc mà thuật toán đã nhận.

Trong 240 dự định ghép, 61 lần xe theo đúng hai điểm đầu và 34 lần đi đủ chuỗi theo phép đếm của 5S. Xác suất hoàn thành việc đầu không đại diện cho cả chuỗi. Hai ví dụ dưới đây thuộc bộ phát triển.

- [Ca 390003, R3 ở tick 17](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5y&mode=mixed&seed=390003&tick=17&robot=2#probability) nhận đơn tại (26, 111, 1) với dự báo 81,77%, rồi nhận thêm (30, 115, 1) ở tick 38 và hoàn tất chuỗi ở tick 82. Cả đội giao 105 thay vì 67 điểm, cùng fill bốn kiện và dùng thêm bốn mana.
- [Ca 390009, R3 ở tick 2](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5y&mode=mixed&seed=390009&tick=2&robot=2#probability) nhận việc có dự báo 34,97% rồi kết thúc chuyến ở tick 8 mà chưa hoàn thành. Đội giảm một chuyến tay không và bảy mana so với 5X nhưng giá trị giao giảm từ 54 xuống 21 điểm.

### Phần đóng góp của Double-DQN

[Thử giữ nguyên trọng số 5X](results/p5y_ablation.csv) trên 30 seed phát triển mỗi chế độ, giữ chung mạng xác suất và quy tắc đấu giá 5Y. Khi học tiếp, chế độ chỉ lấy giảm 13 điểm giao và tiết kiệm 21 mana, chế độ hỗn hợp giữ nguyên 1.140 điểm giao và 75 kiện fill nhưng tốn thêm 63 mana. Số chuyến về tay không bằng nhau. Chưa có bằng chứng việc học tiếp riêng ba mạng làm tăng điểm tổng. Hiệu quả tiết kiệm so với 5X là kết quả của toàn bộ cách chọn việc và điều phối.

<a id="tang-5z"></a>

## Tầng 5Z · Xác suất hoàn thành cả chuỗi trong cùng chuyến

[Phát lại 5Z và 5Y](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5z#chain) · [Đánh giá dự báo](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5z&subset=holdout#calibration) · [Bốn chính sách cùng bộ thử](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-5z) · [Tái lập](ARCHITECTURE.md#tai-lap-5z)

### Vì sao cần thêm một dự báo?

Khi xe mang một kiện fill từ cửa tới kệ A, bộ điều phối có thể dự kiến lấy thêm hàng ở B rồi C. Đặt kiện vào A hoàn tất việc đầu. Nếu người chặn lối, xe có thể bỏ B, ghé C rồi quay về. Lúc đó ca vẫn được cộng giá trị hàng thực giao, nhưng chuỗi A → B → C được gắn nhãn thất bại. Một xe khác làm tiếp hoặc chính xe ấy quay lại ở chuyến sau cũng không làm thay đổi nhãn.

Gọi A là biến cố làm xong việc đầu, B là biến cố hoàn tất các điểm còn lại theo thứ tự và giao hàng đã lấy về cửa trong chuyến. [Mạng 5Y](src/planners/rl_dqn/completion.py) dự báo p = P(A). [Mạng 5Z](src/planners/rl_dqn/sequence.py) dự báo q = P(B | A). Khi xe nhận một chuỗi, xác suất hoàn tất là **p × q**. Công thức này không giả định các điểm lấy độc lập. Ví dụ, p = 90% và q = 40% cho xác suất hoàn thành chuỗi 36%. Với đơn lẻ q = 1 theo quy ước. Các bảng kiểm tra xác suất chuỗi loại đơn lẻ.

### Dữ liệu và cách huấn luyện

- [Tạo nhãn](experiments/fit_p5z.py) bằng cách chạy 5Y trên 400 seed, hai chế độ mỗi seed. Chỉ giữ những lượt có ghép việc và đã xong việc đầu để học xác suất có điều kiện. Trong [886 mẫu](results/p5z_orders.csv), 716 mẫu đến từ seed 440000–440319, trong đó 149 chuỗi hoàn tất. 170 mẫu kiểm định đến từ seed 441000–441079, trong đó 39 chuỗi hoàn tất.
- Mạng 20 → 12 → 1 nhận bối cảnh xuất xe, tình trạng hàng, lửa, dự phòng đường về, chi phí ghép, số điểm, khả năng xung đột và xác suất việc đầu. Chuẩn hóa theo tập học, dùng tanh cho lớp ẩn và sigmoid cho đầu ra. Chọn [vòng 21 trong 80](results/p5z_fit.csv) vì Brier kiểm định thấp nhất, 0,1441 so với 0,1772 khi dùng tỷ lệ cố định. Đây là sai số của q khi A đã xảy ra. Phép đo độc lập bên dưới chấm p × q trên mọi chuỗi đã nhận, kể cả khi việc đầu thất bại.
- [Ba mạng Double-DQN](experiments/train_p5z.py) điều khiển số xe hoạt động, phân công và sạc. Mạng phân công giữ 156 biến của 5Y, thêm tám biến gồm p × q, q, giá trị phần ghép có trọng số, giá trị chuỗi có trọng số, hiệu quả trên chi phí tăng thêm, phạt đi vòng, điểm tiếp tục kế hoạch và cơ hội của đồng đội. Trọng số đầu vào mới khởi tạo bằng 0. Mạng trực tuyến chọn hành động kế tiếp và mạng đích định giá hành động đó.
- Phần thưởng là biến thiên của `26 × giá trị giao + 38 × điểm fill − 2,6 × mana − 3 × lượt chờ − 290 × chuyến tay không − 8.000 × chỉ báo sự cố`. [128 ca học](results/p5z_training.csv) dùng seed 450000–450127. [Kiểm định](results/p5z_validation.csv) dùng 16 seed 451000–451015 ở cả hai chế độ. Mốc 64 và 128 cùng đạt 61,710938, giữ mốc 64.

### Ba xe chia việc thế nào?

[Bộ phân công](src/planners/rl_dqn/chain.py) ước lượng giá trị mỗi ứng viên bằng `p × giá trị đầu + p × q × tổng giá trị phần ghép`. Công thức bỏ qua lợi ích một phần khi chỉ làm xong một trong hai điểm ghép. Khi chấm điểm cuối, vẫn ghi nhận mọi kiện hợp lệ. Tại cửa, xe xem xét tối đa mười phương án đứng đầu cho hai xe còn lại, trừ điểm khi các chuỗi trùng kiện hoặc mặt kệ quá gần. Mỗi tick chỉ một xe được rời cửa. Đồng đội tính lại lựa chọn khi tới lượt. Xác suất ảnh hưởng cả điểm Q và phần điều chỉnh giá đấu.

[Chín cấu hình](results/p5z_exploration.csv) được so trên 100 seed phát triển 430000–430099, tức bộ độc lập cũ của 5Y. Cấu hình 2 giao 4.154 điểm khi chỉ lấy nhưng dùng 4.905 mana và có 17 chuyến tay không. Cấu hình 0 và 2 từng làm R3 cạn pin ở ca hồi quy 260085 khi có fill. Để cân bằng các mục tiêu, [cấu hình cuối](configs/p5z_chain.json) dùng phương án 5 khi lửa ban đầu cách cửa tối đa 18 ô Manhattan. Xa hơn, dùng phương án 8 khi chỉ lấy và 6 khi lấy kèm fill. Mốc 18 được chọn khi phân tích bộ phát triển. Đó là quyết định đầu ca, không đọc diễn biến lửa tương lai.

Trên bộ phát triển, phương án đã chọn giao 3.498 điểm khi chỉ lấy và 3.407 điểm khi lấy kèm fill. Tổng cộng có 243 kiện fill, 40 chuyến tay không và tiêu hao 13.054 mana. Các số liệu này dùng để chọn cấu hình, không dùng làm bằng chứng trên tình huống mới.

Mỗi xe có 200 mana, chịu phí 0,5 mana cho mỗi góc xoay 90°. Khi có lửa, t(n) tắt trong tìm đường nhưng phí xoay thực tế vẫn được tính. Xe quan sát người trong bán kính ba ô và lập lại đường khi cần. Mỗi ca có năm người, kho 120 × 60, ba xe và 360 tick. [Bộ độc lập](results/p5z_holdout.csv) gồm 100 seed mới 470000–470099, mỗi seed chạy cả hai chế độ với 5O, 5S, 5Y và 5Z. Bốn chính sách dùng chung thước đo `điểm tổng = giao + 20 × kiện fill − 100 × xe cháy − 0,1 × mana`.

### Kết quả độc lập và nguyên nhân chênh lệch

[Đối chiếu 5Y với 5Z](results/p5z_chains.csv) bằng cách chạy lại 5Y trên cùng 200 ca rồi kiểm tra số liệu của từng lượt với [bảng đối chứng](results/p5z_controls.csv). Mỗi lần nhận một kế hoạch nhiều việc được tính riêng, kể cả khi thay kế hoạch giữa chuyến.

| Chuỗi | 5Y hoàn thành / nhận | 5Z hoàn thành / nhận |
|---|---:|---:|
| Hai việc | 52 / 149 | 50 / 122 |
| Ba việc | 6 / 71 | 6 / 22 |
| Tất cả | 58 / 220 | 56 / 144 |
| Chỉ lấy | 15 / 57 | 13 / 43 |
| Lấy kèm fill | 43 / 163 | 43 / 101 |

Tỷ lệ hoàn thành tăng từ 26,36% lên 38,89%. 5Z nhận ít hơn 76 chuỗi và hoàn tất ít hơn hai chuỗi. Riêng chế độ chỉ lấy, 5Z không hoàn thành chuỗi nào trong tám chuỗi ba việc đã nhận. Hai chính sách tự chọn đơn nên độ khó của các chuỗi có thể khác nhau.

Trong [144 chuỗi 5Z](results/p5z_predictions.csv), 127 lần hoàn thành việc đầu. 17 lần thất bại ngay việc đầu, 71 lần xong việc đầu nhưng không xong chuỗi. [Dự báo](results/p5z_calibration.csv) trung bình 34,75%, thấp hơn quan sát 4,14 điểm phần trăm. Brier 0,2106 so với 0,2773 khi thay q bằng tỷ lệ học và 0,4128 khi thay q bằng điểm khả thi phần ghép. Nhóm dự báo 60–80% có 14/22 chuỗi hoàn tất, nhóm từ 80% không có mẫu. Không thể suy ra kết quả những đơn bị từ chối.

- **Chỉ lấy.** Giao tăng từ 3.089 lên 3.136 điểm, tay không tăng từ 8 lên 11 chuyến và tiêu hao tăng 243 mana. Mức tăng giao trung bình 0,47 điểm/ca có khoảng 95% từ −1,67 tới +2,76, chưa cho thấy cải thiện ổn định. 5Z còn kém 5O 1.619 điểm.
- **Lấy kèm fill.** Giao giảm từ 3.479 xuống 3.049 điểm. Mức chênh trung bình −4,30 điểm/ca có khoảng 95% từ −7,71 đến −1,14. Đội tiết kiệm 690 mana, cùng có 28 chuyến tay không nhưng fill giảm từ 245 xuống 237 kiện. 5Z còn kém 5O 1.440 điểm giao và kém 5S 11 kiện fill.
- **Hai chế độ.** Đội tiết kiệm 447 mana, giảm 3,45%. Điểm tổng giảm từ 10.173,5 xuống 9.675,2. Chênh lệch −498,3 gồm −383 điểm giao, −160 điểm fill và +44,7 điểm từ tiết kiệm năng lượng. [Khoảng 95%](results/p5z_paired.csv) của chênh lệch điểm tổng mỗi ca là −4,65 đến −0,52, lấy mẫu lại 10.000 lần theo seed. Với mức giảm này, nên giữ 5Y làm mốc vận hành khi ưu tiên tổng điểm.
- **An toàn.** 5Z đổi đường 206 lần. Số lượt xe cách người tối đa một ô giảm từ 180 xuống 167. [Kiểm tra từng tick](results/p5z_audit.csv) không ghi nhận trùng ô hoặc đổi chỗ trực diện với người hay xe khác. 355 chuyến đều kết thúc, mức năng lượng thấp nhất 112/200. Không có xe cháy hoặc cạn pin ở 200 ca độc lập và [1.118 lượt hồi quy](results/p5z_regression.csv). Kết quả chỉ áp dụng cho các mô phỏng đã chạy.
- **Tác động học tiếp.** [Giữ nguyên luật 5Z và thay trọng số](results/p5z_ablation.csv) trên 30 seed phát triển, mỗi seed hai chế độ. Học tiếp Double-DQN tiết kiệm tám mana khi lấy kèm fill, không thay đổi tổng giá trị giao, fill hay số chuyến tay không. Chưa có bằng chứng riêng phần học tiếp làm tăng sản lượng.

Hai ca phát triển để xem lại từng tick

- [430016 · R1 ở tick 0](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5z&mode=mixed&seed=430016&tick=0&robot=0#chain) dự báo 98,02% cho việc đầu, 67,77% cho cả chuỗi. Xe hoàn thành hai việc ở tick 18. Đội giao thêm 22 điểm và tiết kiệm năm mana so với 5Y.
- [430004 · R1 ở tick 0](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5z&mode=mixed&seed=430004&tick=0&robot=0#chain) dự báo 98,01% cho việc đầu nhưng chỉ 45,83% cho chuỗi ba việc. Khi chuyến khép lại ở tick 30, việc đầu thành công nhưng kế hoạch không hoàn tất. Cả hai phiên bản giao 50 điểm và fill ba kiện.

<a id="tang-5aa"></a>

## Tầng 5AA · Hoàn thành từng phần và chuyển giao giữa ba xe

[Phát lại](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5aa#handoff) · [Bảng chuyển giao](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5aa&subset=holdout#partial) · [Biểu đồ bốn chính sách](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-5aa) · [Tái lập](ARCHITECTURE.md#tai-lap-5aa)

### Nếu xe phải bỏ kệ cuối thì còn thu được gì?

Giả sử R1 định fill ở A, lấy hàng ở B và C, với giá trị lần lượt 20, 30 và 40. Xác suất hoàn thành việc đầu là 0,8 và xác suất xong cả chuỗi là 0,2. 5Z định giá phần ghép theo xác suất hoàn thành toàn bộ nên kỳ vọng là 30 điểm. Nếu xe làm xong A và B rồi giao về cửa, thực tế vẫn thu được 50 điểm.

[5AA](src/planners/rl_dqn/handoff.py) dùng lại hai mạng xác suất của 5Y và 5Z. Gọi p₁ là xác suất xong việc đầu, p₃ là xác suất xong cả ba. Với chuỗi ba việc, giả sử hai bước ghép có cùng xác suất thành công có điều kiện. Suy ra p₂ = √(p₁ × p₃). Đây là phép nội suy, chưa có mạng độc lập dự báo bước hai. Ở ví dụ trên, p₂ = 0,4 và giá trị ước lượng tăng lên 36 điểm.

- Một việc có kỳ vọng p₁v₁.
- Hai việc có kỳ vọng p₁v₁ + p₂v₂. Khi đó p₂ là xác suất cả chuỗi của 5Z.
- Ba việc có kỳ vọng p₁v₁ + p₂v₂ + p₃v₃. Khi một kế hoạch bị đổi, [bộ kiểm tra](experiments/audit_p5aa.py) đếm các việc đã hoàn tất liên tiếp từ đầu, dừng ở điểm đầu tiên sai thứ tự. Mỗi lần lập lại kế hoạch được xem là một quyết định mới. Một kiện có thể xuất hiện trong nhiều dự báo nên không cộng điểm của các dự báo để tính tổng hàng giao.

### Một việc được chuyển như thế nào?

1. Xe công bố các điểm lấy dự định ghé sau việc đầu. Nếu xe hủy một việc lấy do phải đổi đường hoặc về cửa, việc đó cũng có thể được đưa lên bảng chung. Mỗi mục lưu xe đề xuất, ngăn hàng, thời điểm và lý do. Loại mục khi kệ hết hàng hoặc quá 28 tick.
2. Khi đến lượt phân công, xe khác đánh giá công việc cùng với các ứng viên hợp lệ của mình. Điểm thưởng nhận việc phụ thuộc vào xác suất thành công, chi phí đi thêm và thời gian chờ. Các giới hạn về pin, lửa, giỏ hàng và kệ đang có xe nhận vẫn áp dụng. Lệnh lấy đang thực hiện được bảo lưu cho tới khi xe đó hủy việc.
3. Sau khi phân công, hệ thống xóa điểm lấy khỏi kế hoạch dự kiến của xe cũ và ghi xe nhận. Đây là chuyển nhiệm vụ lấy hàng chưa thực hiện. Hàng trên xe và kiện đang mang đi fill không được chuyển vật lý giữa các xe.
4. [Kiểm tra sau chuyến](results/p5aa_transfers.csv) xác nhận đúng xe, đúng ngăn và mục tiêu liên tục tới khi lấy. Hàng phải được giao ngay trong chuyến nhận việc. Cột delivered là phần giá trị đã nằm trong tổng giao của đội. Nếu xe khác giao sau đó hoặc xe nhận phải thử lại ở chuyến sau, lượt chuyển ban đầu không được cộng điểm.

### Double-DQN học điều gì?

[Ba mạng](experiments/train_p5aa.py) khởi tạo từ 5Z, lần lượt chọn số xe, phân công và sạc. Mạng phân công mở rộng từ 164 lên 172 biến. Tám biến mới là xác suất làm tới việc thứ hai, giá trị kỳ vọng, phần giá trị tăng so với 5Z, hiệu quả theo chi phí tăng thêm, cờ nhận việc, tuổi của đề nghị, lợi ích nhận việc và khả năng tránh một chuyến tay không. Khởi tạo trọng số của các biến mới bằng 0. Mạng trực tuyến chọn hành động kế tiếp, mạng đích định giá hành động đó.

Hàm thưởng dùng biến thiên của `29 × điểm giao + 41 × điểm fill + 65 × số kiện lấy thêm đã giao + 45 × số kiện nhận chuyển đã giao − 3,1 × mana − 3 × số lần nhường − 385 × chuyến tay không − 9.500 × chỉ báo sự cố`. Nếu xe đã fill trong chuyến, mọi kiện lấy kèm thực giao đều là kiện lấy thêm. Khi chỉ lấy, bỏ qua kiện đầu trong khoản thưởng này. Điểm so sánh công khai giữ nguyên công thức `giao + 20 × kiện fill − 100 × xe cháy − 0,1 × mana`.

[128 ca học](results/p5aa_training.csv) dùng seed 490000–490127. Trên [16 seed kiểm định](results/p5aa_validation.csv) 491000–491015 ở hai chế độ, mốc 64 đạt 56,098438 điểm, mốc 128 đạt 54,554688. Giữ mốc 64. [Mười cấu hình](results/p5aa_exploration.csv) chạy trên 100 seed phát triển 470000–470099 của 5Z. Quyết định cấu hình dựa vào khoảng cách Manhattan từ lửa tới cửa tại tick 0.

| Khoảng cách lúc bắt đầu | Chỉ lấy | Lấy kèm fill |
|---|---:|---:|
| Tối đa 12 ô | 2 | 8 |
| 13–18 ô | 3 | 3 |
| Trên 18 ô | 3 | 5 |

Đây là lựa chọn cân bằng giữa sản lượng, chuyến tay không và mana. Trong thử nghiệm chỉ lấy, cấu hình 6 giao 3.390 điểm nhưng tốn 4.177 mana. Với fill, cấu hình 7 đạt 246 kiện và dùng 9.981 mana. Các cấu hình này được lưu để đối chiếu. [Cấu hình cuối](configs/p5aa_handoff.json) được chốt trước khi chạy 5AA trên các seed độc lập 510000–510099.

Điều kiện thử gồm kho 120 × 60, ba xe, 360 tick, năm người, lửa gần cửa và 200 mana mỗi xe. Xe phát hiện người trong bán kính ba ô. Khi có lửa, t(n) tắt trong tìm đường nhưng xe vẫn chịu phí 0,5 mana cho mỗi lần xoay 90°. Cùng một seed dùng chung lịch lửa, người, tồn kho và đơn hàng ở từng chế độ.

### Hiệu quả trên 200 ca độc lập

[Toàn bộ 800 lượt chạy](results/p5aa_holdout.csv) so sánh bốn chính sách trên cùng 100 seed ở hai chế độ. Có cả những ca không xuất xe. So với 5Z, 5AA tăng 80 điểm giao và một kiện fill, tiết kiệm chín chuyến về tay không, đồng thời tốn thêm 515 mana. Mức tăng điểm tổng là **80 + 20 − 51,5 = 48,5 điểm**.

| Chỉ tiêu | 5Z | 5AA | Thay đổi |
|---|---:|---:|---:|
| Chỉ lấy · Giá trị giao | 3.866 | 4.037 | +171 |
| Chỉ lấy · Chuyến tay không | 13 | 7 | −6 |
| Chỉ lấy · Mana | 4.193 | 4.719 | +526 |
| Lấy kèm fill · Giá trị giao | 3.568 | 3.477 | −91 |
| Lấy kèm fill · Kiện fill | 232 | 233 | +1 |
| Lấy kèm fill · Chuyến tay không | 45 | 42 | −3 |
| Lấy kèm fill · Mana | 9.814 | 9.803 | −11 |

Khi chỉ lấy, đội giao nhiều hơn nhưng phải bỏ thêm 526 mana. Khi có fill, mức tiết kiệm 11 mana và một kiện bổ sung chưa bù được 91 điểm giao bị mất. So với 5O, 5AA thiếu 18,91 điểm giao/ca khi chỉ lấy và 21,43 điểm/ca khi có fill. So với 5S, tổng số kiện fill thấp hơn 13.

[Bảng chênh lệch](results/p5aa_paired.csv) dùng 10.000 lần lấy mẫu lại theo seed, giữ hai chế độ cùng nhau. Chuyến tay không giảm trung bình 0,045 chuyến/ca, khoảng 95% từ −0,090 đến −0,005. Mana tăng trung bình 2,575/ca, khoảng 95% từ +0,27 đến +4,99. Điểm tổng tăng 0,2425/ca, khoảng 95% từ −1,26 đến +1,94. Dữ liệu chưa xác nhận điểm tổng tăng ổn định.

### Việc đã chuyển và phần chuỗi thực hiện được

- [91 lượt chuyển](results/p5aa_transfers.csv) có 72 lượt giao đúng trong chuyến nhận. Trong 83 lượt nhận điểm dự kiến ghép, 67 lượt giao thành công. Tám lượt còn lại là mục tiêu đã hủy, năm lượt được xe khác giao. Giá trị 2.110 điểm của các kiện này **đã nằm trong** 7.514 điểm giao. Đây không phải mức tăng do chuyển việc đem lại.
- [Đối chiếu chuỗi](results/p5aa_chains.csv) cho thấy 5AA nhận 251 chuỗi, gồm 49 chuỗi xong hết, 165 chuỗi xong một phần, 37 chuỗi chưa xong việc đầu. 5Z nhận 174 chuỗi, tương ứng 54, 92 và 28. Các chuỗi có thể được lập lại trong cùng chuyến. Số chuỗi nhiều hơn không đồng nghĩa với số chuyến hay số kiện giao nhiều hơn.
- [Kiểm tra vị trí](results/p5aa_audit.csv) ghi nhận 305 lần đổi đường và 241 lượt xe cách người tối đa một ô, so với 238 lượt sát người ở 5Z. Không có trùng ô hoặc đổi chỗ trực diện với xe khác hay người. Cả 384 chuyến đều khép lại. Mức pin thấp nhất trên bộ độc lập là 94/200 mana. Không có xe cháy hay cạn pin trong 200 ca độc lập và [1.118 lượt hồi quy](results/p5aa_regression.csv). Các kết quả chỉ áp dụng cho mô phỏng đã chạy.

### Hai phép thử tách tác động

1. [Tắt bảng chuyển việc](results/p5aa_no_handoff.csv) trên cùng 200 ca phát triển, giữ nguyên trọng số, cấu hình và cách tính phần chuỗi. Khi bật, đội giảm một chuyến tay không và 41 mana nhưng cũng giảm 33 điểm giao, số kiện fill giữ nguyên. Các xe vẫn có thể tự chọn việc trống khi bảng tắt. Bảng chủ yếu thay đổi ưu tiên nhận lại việc.
2. [Thay riêng trọng số](results/p5aa_ablation.csv) trên 30 seed phát triển mỗi chế độ. So với trọng số 5Z giữ cố định, học tiếp tăng 10 điểm giao, giảm một kiện fill, tăng một chuyến tay không và tiết kiệm 45 mana. Không thể quy toàn bộ thay đổi so với 5Z cho việc học tiếp.

### Xem lại hai quyết định

- [Ca 470000 · Tick 11](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5aa&mode=mixed&seed=470000&tick=11&robot=1#handoff) cho thấy R2 nhận điểm ghép (4, 115, 3) của R1 và giao 13 điểm ở tick 29. Cả 5Z và 5AA giao 13 điểm, fill ba kiện và dùng 106 mana. Một lượt chuyển thành công không nhất thiết làm tăng sản lượng.
- [Ca 470015 · Tick 25](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5aa&mode=mixed&seed=470015&tick=25&robot=0#handoff) có hai lượt chuyển cùng ngăn (19, 111, 2). R1 nhận từ R2 rồi bỏ việc ở tick 28. Tới tick 36, R2 nhận lại và giao 43 điểm khi về cửa ở tick 67. Chỉ lượt thứ hai được ghi nhận. Đội giữ nguyên 98 điểm giao, tăng từ ba lên bốn kiện fill và dùng thêm 19 mana.

<a id="tang-5ab"></a>
## Tầng 5AB · Khi nào chuyển việc giúp cả đội?

Giả sử R1 có thể ghé một ngăn trên đường về. R2 ở gần hơn, nhưng R2 cũng có thể làm một đơn khác. Nếu chỉ so khoảng cách tới ngăn, ta bỏ qua cả phần R1 làm được và đơn R2 phải từ bỏ. 5AB định giá hai cơ hội này trước khi cho phép chuyển.

### Từ một đề nghị tới một quyết định

1. Giữ bảng 5AA trong 28 tick. Chỉ chuyển **việc lấy còn trên kệ**. Xe đã lấy hàng phải tự chở về cửa. Năm người di chuyển, bán kính nhận biết ba ô, các ràng buộc tránh va chạm, lửa và pin vẫn được kiểm tra.
2. Với mỗi phương án khả thi, tính kỳ vọng theo phần đầu chuỗi như 5AA. Ký hiệu $p_i$ là xác suất làm xong đến việc thứ $i$ theo thứ tự, $v_i$ là giá trị việc đó. Với ba việc, dùng $p_2=\sqrt{p_1 p_3}$. Không đọc kết quả tương lai của ca.
3. [Bộ điều phối](src/planners/rl_dqn/net_handoff.py) ước lượng lợi ích bằng điểm.

```text
G = Σ pᵢ vᵢ
M = max(0, chi phí qua việc đầu − chi phí về thẳng) + p₂ × phần đường ghép thêm
R = b × (1 − p₁) × (1 + 2 × I) + 0,5 × số tick dự kiến chờ người
B = G − a × M − R − D − A
```

- **M** là mana tăng thêm ước lượng. Hai phương án đầu đều tính chi phí xoay. Đoạn ghép dùng quãng đường ước lượng. Xe thực trả 0,5 mana cho mỗi 90° xoay kể cả khi lửa làm tắt ưu tiên ít xoay trong tìm đường.
- **I** bằng 1 khi xe chưa làm được việc và chưa mang hàng. **D** là kỳ vọng tại ngăn của xe đang giữ kế hoạch, giảm theo hệ số `1 − tuổi / 29`. Đặt D bằng 0 khi xe bỏ việc, không còn dự định ghé hoặc bị thu về.
- **A** là giá trị lớn nhất giữa 0 và các phương án không nhận chuyển của xe nhận, tính theo `G − aM − R`. Đây là xấp xỉ tại lúc xét việc. Một xe khác cũng có thể tranh cùng phương án. Không có cam kết rằng B sẽ trở thành số điểm tăng thực tế.
- **a**, **b** và trọng số cộng B vào điểm đấu giá phụ thuộc [cấu hình](experiments/tune_p5ab.py). Mạng phân công nhận thêm tám biến gồm G, M, aM, R, D, A, B và cờ đủ điều kiện. Đội lọc đề nghị có B ≤ 0 trước cả bước thăm dò. Với B > 0, đề nghị còn phải thắng khi chọn tổ hợp không trùng ngăn cho các xe.

### Học và kiểm tra an toàn

Học tiếp ba mạng từ 5AA qua 128 ca. Mạng phân công tăng từ 172 lên 180 đầu vào. Phần thưởng học tính trên chênh lệch trạng thái, có điểm giao, fill, kiện ghép thêm, trừ thời gian hoạt động, xoay, chờ, chuyến tay không và sự cố. Không cộng 45 điểm cố định cho mỗi kiện chuyển thành công như 5AA. Khi báo cáo vẫn dùng thang chung của dự án `giao + 20 × fill − 100 × xe cháy − 0,1 × mana`.

Mốc 64 đạt 62,291 so với 62,003 ở mốc 128 theo [tiêu chí xác thực](experiments/train_p5ab.py). Thử 12 cấu hình trên 100 seed phát triển với hai chế độ. Khoảng cách Manhattan từ lửa ban đầu tới cửa quyết định cặp cấu hình chỉ lấy / lấy + fill.

| Khoảng cách ban đầu | Chỉ lấy | Lấy + fill |
|---|---:|---:|
| Đến 12 ô | 8 | 8 |
| 13–18 ô | 5 | 1 |
| Trên 18 ô | 6 | 10 |

Ở lượt hồi quy đầu tiên, cấu hình 11 cho nhóm giữa ở chế độ lấy + fill làm R3 cháy sau khi fill ở tick 18 trong ca 290074. Chưa có chuyển việc trong ca này. Thay bằng cấu hình 1 cho cả nhóm, cả ba xe về được, pin thấp nhất còn 164 mana. [Kiểm thử hồi quy](tests/test_net_handoff.py) giữ lại tình huống này. Kết quả độc lập dùng bộ seed khác sau khi khóa cấu hình.

### Vì sao có hai bộ 200 ca?

[Đợt thử ban đầu](results/p5ab_pilot_holdout.csv) dùng seed 550000–550099. Ở ca 550047 lấy + fill, cả 5AA và 5AB mất R3. Xe đi qua hàng có lửa để fill ở (12, 115, 1) lúc tick 18. Khi lối sát mép kho bị chặn, xe phải vòng xa và cháy tại (11, 105) lúc tick 51. Xe chưa nhận chuyển việc nào.

Bản triển khai kiểm tra thêm trước khi rời cửa. Nếu điểm phục vụ nằm sâu hơn hàng khởi cháy và khoảng trống ngang đến mép cửa còn tối đa sáu ô, ước lượng thời gian tới kệ, thao tác và quay lại qua hàng lửa. Khi tổng thời gian này lớn hơn 3,6 lần khoảng trống, loại hướng tiếp cận đó. Quy tắc áp dụng cho mọi xe và mọi ca, kể cả cấu hình chọn đường theo tuyến dự phòng. Hệ số kế thừa từ 5X và là một xấp xỉ trong mô phỏng.

[Chạy lại bộ cũ](results/p5ab_recheck.csv), ca 550047 còn hai kiện fill thay vì ba. Cả ba xe về được và còn ít nhất 166 mana. Vì đã dùng bộ này để sửa luật, [bảng so sánh cuối](results/p5ab_holdout.csv) dùng riêng 100 seed 570000–570099, mỗi seed chạy hai chế độ với cùng đơn, người và lửa cho bốn chính sách.

Trên cả 200 lượt chạy lại, 5AB vẫn giao 6.707 điểm. So với trước khi kiểm tra lối hẹp, tổng fill giảm từ 229 xuống 227, mana giảm từ 13.249,5 xuống 13.150 và số chuyến tay không tăng từ 48 lên 49. Số xe cháy giảm từ một xuống không. Bộ hồi quy 1.118 lượt cũng không còn xe cháy, cạn pin hay kẹt ngoài kho vào cuối ca.

### Tách tác động của luật và trọng số

| Thay đổi trên bộ phát triển | Giao | Fill | Tay không | Mana | Điểm tổng |
|---|---:|---:|---:|---:|---:|
| Bật lọc và cộng lợi ích ròng, 200 lượt | +8 | +2 | 0 | −153 | +63,3 |
| Học tiếp thay cho mạng 5AA đóng băng, 60 lượt | −21 | +1 | −1 | +10 | −2 |

[Thử tắt bộ lọc và điểm cộng](results/p5ab_no_net.csv) vẫn giữ các biến đầu vào và cùng mạng 5AB. [Thử cố định trọng số](results/p5ab_ablation.csv) dùng cùng luật, giữ tám hàng trọng số mới bằng 0 ở mạng đối chứng. Hai thử nghiệm khác tập con và trả lời hai câu hỏi khác nhau. Chưa thấy bằng chứng rằng riêng việc học tiếp giúp tăng điểm tổng.

### Kết quả độc lập và điểm còn yếu

So với 5AA, chế độ chỉ lấy giao ít hơn 112 điểm, thêm hai chuyến tay không, tiết kiệm 29 mana. Khi có fill, đội giao thêm 15 điểm, giảm ba kiện fill, giữ nguyên 32 chuyến tay không và tiết kiệm 221 mana. [Bảng chênh lệch](results/p5ab_paired.csv) lấy mẫu lại 10.000 lần theo seed, giữ hai chế độ cùng nhau. Khoảng 95% của chênh lệch điểm tổng mỗi ca là [−2,643 đến +1,146], của mana là [−3,420 đến +0,880]. Cả hai đều chứa 0.

| Khoảng cách lửa ban đầu | Δ giao | Δ fill | Δ tay không | Δ mana |
|---|---:|---:|---:|---:|
| Đến 12 ô | +4 | 0 | +3 | +25 |
| 13–18 ô | −190 | −1 | −4 | −258 |
| Trên 18 ô | +89 | −2 | +3 | −17 |

Các số là tổng 5AB trừ 5AA trong từng nhóm, gộp hai chế độ. Ở nhóm giữa, đội xuất xe 180 lần so với 186, giảm chuyến tay không nhưng bỏ lỡ giá trị giao. So với 5O trên cả bộ, 5AB xuất xe 377 lần so với 531 và giao 7.102 so với 10.565 điểm. 5O có hai xe cháy. 5AB còn thiếu 13 kiện so với 255 kiện fill của 5S. Chỉ thay cách chuyển việc chưa giải quyết được số cơ hội lấy hàng ít hơn.

- [Chuyển việc](results/p5ab_transfers.csv) thành công 56/76 lượt (73,7%), so với [5AA](results/p5ab_baseline_transfers.csv) 72/96 (75%). 1.659 điểm của hàng chuyển đã nằm trong tổng giao. 683 lần loại đề nghị có thể bao gồm cùng ngăn được xét lại ở nhiều tick.
- [Chuỗi đơn](results/p5ab_chains.csv) có 254 quyết định ghép. Trong đó 62 kế hoạch xong hết, 151 xong một phần và 41 chưa xong việc đầu. 5AA lần lượt đạt 63, 147 và 31 trên 241 kế hoạch.
- [An toàn](results/p5ab_audit.csv) có 210 lần đổi hướng né người và 177 lượt xe ở sát người trong một tick. Kiểm tra vị trí và đổi chỗ trực diện giữa các xe và với người không phát hiện xung đột. Pin thấp nhất còn 108/200. Không có xe cháy, cạn pin hoặc chưa về. Đây là kết quả mô phỏng trên các ca đã chạy.

### Hai ví dụ có thể phát lại

- [Ca 510000, tick 12](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5ab&mode=mixed&seed=510000&tick=12&robot=0#handoff) cho thấy R1 có phương án khác trị giá 64,92. Lợi ích nhận việc từ R3 là −71,94 nên đề nghị bị loại. Ở tick 18, R1 nhận một việc khác từ R2 với lợi ích +4,12 nhưng không giao được. R3 nhận lại ở tick 25 với lợi ích +12,26 và giao 31 điểm ở tick 58. Chỉ lần sau được ghi điểm.
- [Ca 510002, tick 18](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5ab&mode=mixed&seed=510002&tick=18&robot=2#handoff) cho thấy R3 nhận từ R2 với lợi ích dự báo +8,41. R3 giao 16 điểm tại tick 40. Toàn đội giao 102 thay vì 56 điểm nhưng dùng 164 thay vì 117 mana. Chênh lệch toàn ca bao gồm các quyết định khác.

<a id="tang-5ac"></a>
## 5AC · Từ quyết định xuất xe đến hai bước liên tiếp

[Trình sinh ca](src/simulation/cascade.py) đặt nguồn lửa ở khoảng cách Manhattan 13 + (seed mod 6) đến cửa. Tối đa ba kệ có hàng dễ cháy nằm cách nguồn 5–11 ô, tách khỏi vị trí lấy và fill. Các kiện này nằm cố định để mọi chính sách gặp cùng lịch lửa. Một ô cháy mới cách kiện tối đa 1 kích hoạt các ô được phép cháy trong hình thoi bán kính 2 quanh kiện. Tính cả tâm có tối đa 13 ô. Mỗi kiện chỉ bùng một lần. Sau mỗi đợt, chỉ xét vùng cháy mới đến khi hết kích hoạt cùng nhịp. Cửa và tường không cháy.

[Ba mạng Double-DQN](experiments/train_p5ac.py) kế thừa trọng số 5AB. Mạng phân công thêm tám biến vào 180 biến cũ, gồm khoảng cách tới hàng dễ cháy, cờ nguy hiểm, khoảng cách lửa tới cửa và biên, thời lượng, độ tin cậy khi xuất xe, tương tác chuyển việc và ưu tiên fill gần. Lúc khởi tạo trọng số tám biến mới bằng 0. Xe nhận phải đủ điều kiện và lợi ích ròng dự báo phải dương. Điểm chọn việc còn tính sản lượng trên thời gian tăng thêm và rủi ro khởi hành. Đây là kết hợp học và luật. Hàm thưởng học cộng thêm 12 lần giá trị giao và 24 lần biến filled, trừ 110 mỗi chuyến rỗng và 4,2 mỗi lần tăng tốc, so với hàm của 5AB. Điểm báo cáo dùng cùng thước đo cho bốn thuật toán.

[Chốt an toàn](src/planners/rl_dqn/sprint.py) ước lượng thời gian tới kệ, thao tác và về cửa. Nếu lửa sắp chặn biên bắc hoặc đông, xe từ chối việc đi sâu. A* tăng chi phí gần lửa và vùng sắp bùng khi tìm lối về. Xe cảm nhận người trong ba ô. [Bộ giữ chỗ](src/simulation/fleet.py) kiểm tra bước đầu rồi mới xét bước thứ hai. Đi liên tục 1 rồi 2 ô cho tốc độ trung bình 1,5 ô/nhịp. Nhịp đi hai ô tốn tổng 2 mana di chuyển, mỗi lần xoay 90° cộng 0,5 mana. Thiếu dự trữ, sát người, gặp ô bị chiếm hoặc vùng nguy hiểm thì bỏ bước thêm.

Trong [200 ca độc lập](results/p5ac_audit.csv), 50 trong 59 lượt chuyển giao có hàng giao thành công. 1.538 điểm này đã nằm trong tổng giao. Ở chế độ chỉ lấy, 5AC tốn thêm 222 mana và 5 chuyến rỗng so với 5AB. Ở chế độ hỗn hợp, đội tiết kiệm 567,5 mana và 17 chuyến rỗng. Trên 60 ca phát triển, bật tăng tốc tăng 270 điểm giao và 5 kiện fill, đồng thời tốn thêm 306 mana. Giữ trọng số 5AB với luật mới cho cùng giá trị giao và hơn một kiện fill so với mô hình đã học tiếp. Chưa tách được lợi thế riêng của việc huấn luyện tiếp.

[Báo cáo](docs/bao-cao-5ac.pdf) · [Tái lập](ARCHITECTURE.md#tai-lap-5ac) · [Nhật ký chuyển việc](results/p5ac_transfers.csv)

### 5AC.2 · Dự báo thời gian theo nhịp, tính mana theo từng bước

Trên lối trống cần ⌈2d/3⌉ nhịp để đi d ô. Thao tác nâng giữ nguyên số nhịp. Bộ điều phối trừ 0,74 lần mana tăng thêm khi xuất xe và 0,6 lần mana tăng thêm khi đã rời cửa. Q có hệ số 0,45 và phần chuyển giao được cộng một phần tư lợi ích ròng nếu vượt điều kiện của 5AB. Giá ưu tiên fill nội bộ 39 không thay đổi điểm fill thực 20. Bộ dự báo giữ chốt cũ ở hành lang bắc hẹp. Khi lửa áp sát phía đông và tiến ít nhất hai ô trong sáu nhịp, thu hẹp thời gian cho phép xe vượt vùng này.

Đợt hai có [40 lần chuyển](results/p5ac_cadence_events.csv), trong đó 36 lần giao được tổng cộng 1.048 điểm. Số điểm này đã nằm trong tổng 5.605. [Phụ lục 5AC.2](https://kieuducthien-art.github.io/COSH/bao-cao-5ac.pdf#page=15) · [Tái lập](ARCHITECTURE.md#nhip-5ac)

<a id="ghep-5ac"></a>
## 5AC.3 · Tính lợi ích theo cả chuyến

Một xe đang cách cửa 12 ô có thể ghé kệ cách nó ba ô rồi về cửa qua chín ô. Nếu nâng hàng mất hai nhịp và xoay thêm hai góc vuông, phần tăng thêm là 3 + 9 + 2 + 1 − 12 = **3 mana**. Trên đường trống, thời gian đi giảm nhờ nhịp 1 rồi 2 ô. Mỗi bước vẫn trừ một mana. Nếu cử xe mới, riêng đi và về từ cửa đã mất 18 mana.

1. [PackingVehicle](src/planners/rl_dqn/packing.py) lọc mặt kệ theo năng lượng, cửa, lửa, kệ dễ cháy và hướng về. Lúc ở cửa, xe có thể chờ cập nhật tồn cho đơn lẻ gần. Xe chưa biết trước ô nào hết hàng.
2. [PackingDispatch](src/planners/rl_dqn/packing.py) xét tối đa hai điểm lấy sau điểm đầu. Mỗi đoạn dùng đường ngắn nhất ít xoay để ước lượng mana. Bộ xếp hạng thử thêm điểm khi mỗi chặng ghép cách nhau tối đa 19 ô Manhattan, phần tăng không vượt 40 mana, còn ít nhất hai nhịp dự phòng và đủ chỗ trong giỏ. Xe ở cửa tạm nhường những đơn đồng đội có thể ghé với ước lượng đi thêm và nâng tối đa tám đơn vị. Lượt sau xét lại.
3. Điểm xếp hạng cộng 0,16 × Q, giá trị nhóm việc sau khi trừ phần mana tăng thêm và 0,18 × lợi ích ròng khi nhận việc. Điều chỉnh theo rủi ro, giữ việc và chi phí mất phương án khác. Với việc chuyển giao, giữ điều kiện lợi ích ròng của 5AB. Giá trị ưu tiên một kiện fill là 40 khi xếp hạng và 20 khi ghi điểm. Ba mạng dùng lại trọng số 5AC.
4. Lúc thực thi, xe xét lại đích sau khi lấy hoặc fill. Hai điểm dự kiến chưa trở thành cam kết cứng. Tại lối phía bắc có người chặn, xe xét đi hoặc chờ trong năm nhịp dựa trên quan sát và ý định bước kế. Khi phải đi vòng tránh lửa, xe tạm dừng tăng tốc để tránh quay ngược về ô cũ.

[Đối chiếu năm chính sách](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-ghep) · [Dữ liệu từng lần chuyển việc](results/p5ac_packing_events.csv) · [Tái lập](ARCHITECTURE.md#ghep-5ac)

<a id="nhom-5ac"></a>
## 5AC.4 · Xếp hạng các nhóm việc của cả đội

### Vì sao tính chi phí cơ hội?

Giả sử một xe có hai phương án A và B được 42 và 36 điểm xếp hạng. Hai xe khác có thể kiếm tổng 50 điểm nếu xe đầu chưa giữ việc. Chọn A làm hai xe còn lại mất 20 điểm, còn B chỉ làm mất 2. Với hệ số 0,42, A còn 33,60 điểm và B còn 35,16 điểm. Chưa xét Q và rủi ro riêng, đội ưu tiên B. Đây là ví dụ tính toán, số điểm xếp hạng không ghi vào kết quả giao.

- [Bộ tạo phương án](src/planners/rl_dqn/groups.py) xét điểm đầu và tối đa hai điểm lấy tiếp, loại các ngăn lặp và phần đuôi vượt sức chứa. Một lần xuất xe chỉ mang một kiện fill. Mỗi chặng tính thời gian tăng tốc riêng, năng lượng tính số ô, số nhịp nâng và số góc xoay.
- Ở cửa, với từng phương án đã xét, thử tổng hợp thêm tối đa hai nhóm việc có tập ngăn rời nhau. Danh sách sắp theo lợi ích giảm dần. Nếu còn k xe, k nhân với lợi ích hiện tại là cận trên của phần có thể thu thêm. Cắt nhánh khi cận đó không vượt kết quả tốt nhất. Lợi ích vẫn được ước lượng theo trạng thái lúc ra cửa. Lửa và người có thể buộc xe đổi việc.
- Khi hai xe đang ra cùng phía, bộ điều phối so bảy ô đầu của hai đường đi. Nếu có ít nhất bốn ô chung và xe trước còn gần cửa, tăng ưu tiên chờ một nhịp. Ở bước tiếp theo, đội tính lại. Xe quay về vẫn có quyền ưu tiên. Việc chuyển giữa xe đi qua bộ lọc lợi ích ròng của 5AB. Chỉ khi giao ở cửa mới tính điểm lấy.
- Đường vòng qua đám cháy được kiểm tra theo lối thực sự dự kiến đi qua. Nếu mặt kệ nằm phía bên kia cả hai trục của điểm cháy, xe xác định lối bắc hoặc đông trên đường về ước tính. Kiểm tra thêm tình huống lửa bùng sát biên. Hai ca hồi quy 690044 và 680005 lần lượt kiểm tra việc nhận điểm ghé muộn và xuất chuyến thứ hai khi hàng dễ cháy đe dọa lối bắc.

### Mạng học gì?

[Huấn luyện](experiments/train_groups_p5ac.py) tiếp tục từ ba mạng 5AC. Mạng phân công có 196 đầu vào. Tám đặc trưng mới mô tả lợi ích nhóm, phần giảm do cạnh tranh, dự phòng, độ dài phần đuôi, số xe đang rời cửa, khoảng cách xa, mức gần lửa và fill kèm lấy. Các hàng mới của ma trận trọng số khởi tạo bằng 0. Nhờ vậy có thể dùng lại cùng cấu trúc để thử trọng số cũ.

Tín hiệu tích lũy dùng 30 × giá trị giao + 50 × điểm fill + 32 × số món lấy thêm − 19 × mana đã dùng − 270 × chuyến rỗng − 12.000 × cờ sự cố. Bộ học dùng thay đổi của tín hiệu, kết hợp kết quả xe và đội. Tại trạng thái kế tiếp, mạng trực tuyến chọn hành động và mạng đích ước lượng Q của hành động đó. Dùng γ = 0,97, lô 48, đồng bộ sau 80 lần cập nhật. Sau 256 tập, mạng điều phối số xe và mạng phân công đã cập nhật 1.280 lần mỗi mạng, mạng sạc 1.200 lần. Mạng sạc bắt đầu muộn hơn vì cần đủ mẫu.

[Tham số khi chạy](experiments/groups_p5ac.py) dùng 0,42 cho chi phí cơ hội, 0,16 cho Q của ứng viên, 0,18 cho lợi ích chuyển giao hợp lệ. Giá mana dùng để xếp hạng là 0,86 khi chỉ lấy, 1,17 khi có fill và 0,61 khi đang trên sàn. Ưu tiên fill là 46 khi xếp hạng. Luật thực nghiệm vẫn chấm mỗi kiện fill 20 điểm, phạt 0,1 mỗi mana và 100 mỗi xe cháy.

[Đối chứng trọng số](results/p5ac_group_ablation.csv) giữ nguyên tất cả quy tắc triển khai và thay đồng thời ba mạng, nên chỉ cho biết ảnh hưởng tổng hợp của việc học thêm. [Biểu đồ](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-nhom) tách chế độ và từng khoảng cách lửa. [Tái lập](ARCHITECTURE.md#nhom-5ac).

### Tại sao xe đã lấy xong hàng vẫn có thể cháy?

Trong [đợt thử 730000–730199](results/p5ac_group_pilot.csv), ở ca 730060 xe R2 lấy được món 47 điểm lúc nhịp 21. Bốn nhịp sau, xe mắc ở (9, 114). Ca 730100 cho thấy một nguy cơ khác. R1 lấy món 18 điểm ở nhịp 17. Khi xe còn ở phía nam, lửa lan tới mép đông và cắt lối về. Việc hoàn tất thao tác ở kệ chưa đủ để tính điểm giao.

Khi chỉ lấy, xe áp dụng kiểm tra bổ sung từ đầu. Với chế độ hỗn hợp, xe áp dụng từ nhịp 10 để ưu tiên đợt fill đầu. Từ nhịp 14, nếu xe đã mang hàng và nằm phía tây bắc điểm phát lửa, bộ lọc từ chối vòng qua phía nam để lấy thêm. Phạm vi kiểm tra gồm những điểm mới phía nam đám cháy, cách cửa theo đường đi ít nhất 16 ô và lối đông còn nhiều nhất tám ô. Gọi d là số bước ra mặt kệ, L là thời gian nâng, H là số bước từ kệ về cửa, y là hàng của điểm phát lửa, t là nhịp hiện tại và g là số ô từ mép lửa phía đông tới cột cửa. Từ chối phương án nếu

```
ceil(2d/3) + L + ceil(2(H − y)/3) + 3 + min(3, floor(t/2)) > 3,15 × g
```

Hệ số 3,15 là ước lượng thận trọng theo nhịp mỗi ô. Đây là bộ lọc kinh nghiệm, vẫn cần đo rủi ro trên kịch bản mới. [Lịch kiểm tra](ARCHITECTURE.md#nhom-5ac) đưa toàn bộ đợt thử vào hồi quy và tách bộ 740000–740199 để đánh giá.
