# COSH · Robot tìm đường trong kho hàng

[**Mô hình kho 3D**](https://kieuducthien-art.github.io/COSH/) · [**Dashboard bốn thuật toán**](https://kieuducthien-art.github.io/COSH/simulation.html) · [Cây thư mục và đường dẫn import](ARCHITECTURE.md#don-ma)

## Phát lại thuật toán từ trên cao

[![Bản đồ theo xe, Gantt, công thức và đối chiếu bốn thuật toán](docs/simulation.png)](https://kieuducthien-art.github.io/COSH/simulation.html)

Mở [trình mô phỏng](https://kieuducthien-art.github.io/COSH/simulation.html) để xem trực tiếp. Khi chạy ngoại tuyến, mở `docs/simulation.html` và giữ hai tệp `simulation.js`, `replays.js` trong cùng thư mục.

1. Chọn kho và tình huống. Mặc định là seed 7 trong notebook 04. Nhấn **Phát** để camera bám theo xe hoặc **Xem toàn kho** để quan sát từ xa.
2. Quan sát đường xanh liền đã đi, đường đứt dự kiến và các ô xanh nhạt mà bộ tìm đường vừa mở. A2 nghĩa là nhãn A tại tầng 2. Một cột kệ có nhiều ngăn sẽ ưu tiên hiển thị mục tiêu hiện tại.
3. Nhấn một thanh Gantt để đổi thuật toán và tua tới cùng tick. Hai nút ±1 dừng và dịch từng tick. Các thanh phân biệt đi tới kệ, nâng, về cửa và nhường người. Công thức, giá trị lựa chọn và số đỉnh mở thay đổi theo thuật toán.
4. Dashboard cho phép đối chiếu lượt hiện tại, 36 kết quả của chín bẫy trên kho đã chọn hoặc trung bình 50 seed. Chọn một dòng để xem lại hành trình đó.

Tổng cộng có 472 hành trình được xuất từ Python. Trong đó, 400 lượt khớp kết quả notebook và 72 lượt còn lại là biến thể minh họa riêng cho chín bẫy của tầng 3. Các bẫy này chủ động đặt sự kiện và có thể đổi vị trí xuất phát hoặc tốc độ cháy để quan sát rõ quyết định. Sau khi thay đổi thuật toán và chạy lại benchmark, dùng `python -m experiments.export_replays` để tạo lại dữ liệu trình phát.

## Một chuyến xe nâng

[![Mô hình thu nhỏ với xe nâng, hai nhân viên và hai băng chuyền](docs/warehouse.png)](https://kieuducthien-art.github.io/COSH/)

Mở [mô hình tương tác](https://kieuducthien-art.github.io/COSH/) trên GitHub Pages. Cuộn xuống để theo kiện A từ cửa nhập tới trạm xuất, cuộn ngược để xem lại hoặc chọn một trong năm chặng. Trình duyệt có thể chạy tệp ngoại tuyến. Mô hình dùng phép chiếu isometric của [Anatomy](https://github.com/wheresryan22/anatomy/tree/1482e8469b0a9e0d8cc18ea2740a01423d29ae80) theo [giấy phép MIT](docs/LICENSE-anatomy.txt).

Mô hình minh họa một chuyến nhập xuất với một xe. Các thí nghiệm kho cháy dùng hai bản đồ đầy đủ và được trình bày trong notebook 04.

## Notebook thực hành

| Notebook | Câu hỏi thực hành | Kết quả có sẵn trong tệp |
| --- | --- | --- |
| [01 · Đồ thị và khoảng cách](notebooks/01_core.ipynb) | Kệ chắn đường thẳng buộc robot đi vòng bao nhiêu bước? | Bản đồ hai cỡ kho, đường đi và bảng so sánh Manhattan, BFS, APSP cùng chi phí quay. |
| [02 · Trạng thái kho](notebooks/02_warehouse_state.ipynb) | Đơn A×2, B×1 được xử lý thế nào khi kệ chính báo hết? | Nhật ký Pick/Fill, mặt nạ SKU, phụ phí quanh người và diễn biến từng đợt cháy. |
| [03 · Kho ba tầng và chín bẫy](notebooks/03_kho_3d_va_9_bay.ipynb) | Xe nâng xử lý thế nào khi kệ cao, lối đi và tình trạng hàng thay đổi trong chuyến? | Bản đồ 3D, lượt Pick/Fill tại mỗi độ cao và chín thí nghiệm trước, trong, sau di chuyển trên cả hai kho. |
| [04 · So sánh bốn thuật toán](notebooks/04_so_sanh_3d.ipynb) | Xe nên lấy thêm hàng hay về Exit khi lửa đang lan? | 400 lượt thử, biểu đồ điểm và kết cục, 21 đầu vào Double-DQN cùng ví dụ phát lại seed 7. |

Hai bản đồ có kích thước **rộng × cao** là **60 × 30** và **120 × 60**. Tọa độ ô trong mã là **(hàng, cột)**, bắt đầu từ 0. Trong mô hình phẳng, mỗi kệ chứa tối đa một nhãn. Ở mô hình 3D, mỗi ngăn có một nhãn và địa chỉ riêng theo z. Sức chứa của kệ được đặt trong cấu hình P3. Robot tiếp cận kệ từ lối đi liền kề. Bốn notebook lần lượt triển khai Core, Warehouse State, bộ xử lý bẫy và các thuật toán lập kế hoạch trong [sơ đồ phụ thuộc và cây thư mục](ARCHITECTURE.md).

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

Xem [nhật ký dự án](NHAT_KY.md) để đối chiếu từng phần với kết quả kiểm tra.

### Dữ liệu và tham số

- [Hai bản đồ](data/maps/) lưu chiều rộng, chiều cao, tường, hai cửa kho và các đoạn kệ dọc. Mỗi đoạn gồm cột, hàng đầu và hàng cuối, tính cả hai đầu.
- Hai tệp bản đồ có hậu tố `x3.json` bổ sung các lối xuyên, hốc tránh và tường vào mặt bằng gốc. [Cấu hình xe nâng](configs/p3_forklift.yaml) đặt tick cơ sở riêng cho Pick và Fill, sức chứa giỏ và sức chứa mỗi ngăn.
- [Lô nhập và đơn xuất mẫu](data/orders/example.json) ghi số lượng theo nhãn. Hai giỏ độc lập giúp theo dõi hàng đến từ đâu và đi về đâu.
- [Cấu hình](configs/) dùng cú pháp JSON hợp lệ trong YAML. P1 điều khiển hình học và chi phí quay. P3 điều khiển sức chứa, tác nhân người và thời điểm stockout. P4 đặt xác suất cháy theo mỗi cạnh mỗi tick. P4 còn đặt số seed, tốc độ học và kích thước mẫu cho Double-DQN.
- [Core](src/core/graph.py) và [Warehouse State](src/warehouse/) là các điểm vào cho phần mới. Hai notebook gốc [Static_graph](notebooks/archive/Static_graph.ipynb) và [Optimized_graph](notebooks/archive/Optimized_graph.ipynb) lưu các thí nghiệm ban đầu.

---

## Thuyết minh và kết quả từ bản COSH gốc

Các mục dưới đây trình bày lộ trình dài hạn và số liệu có sẵn trong README gốc. Phần kiểm chứng của bốn tầng hiện tại nằm trong các notebook phía trên.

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
