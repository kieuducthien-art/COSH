# COSH
Final. Bài toán tìm đường Robot trong kho hàng hiện đại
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

5. Cấu trúc Dự án & Hướng dẫn Sử dụng

├── src/
│   ├── core/
│   │   ├── grid_map.py          # Biểu diễn lưới tĩnh & Ma trận khoảng cách tĩnh O(1)
│   │   ├── memory_map.py        # Map trí nhớ động, quản lý đa nhãn SKU & commit Pick/Fill
│   │   └── environment.py       # Mô phỏng kho hàng động, người di chuyển & cơ chế lửa lan
│   ├── algorithms/
│   │   ├── classical.py         # DFS, BFS, UCS, GBFS, A* (GĐ 1 & GĐ 2)
│   │   ├── dstar_lite.py        # Thuật toán tái lập kế hoạch gia tăng D* Lite (GĐ 3)
│   │   ├── fire_aware.py        # Tìm kiếm heuristic nhận thức rủi ro cháy lan (GĐ 4)
│   │   └── dqn_agent.py         # Mạng Double-DQN Trip Planner viết bằng NumPy (GĐ 4)
│   └── benchmarks/
│       └── run_experiments.py   # Kịch bản kiểm thử đối chứng 4 giai đoạn
├── notebooks/
│   └── warehouse_fire.ipynb     # Môi trường mô phỏng trực quan & huấn luyện Double-DQN
└── README.md


Cài đặt & Chạy thử nghiệm

Yêu cầu môi trường:

Python $\ge 3.9$

Thư viện: numpy, matplotlib, jupyter

Khởi chạy mô phỏng & đối chiếu thuật toán:

pip install numpy matplotlib jupyter
jupyter notebook notebooks/warehouse_fire.ipynb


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
