# Kiến trúc kho hàng

Đọc cây từ trên xuống để tìm tệp. Trong sơ đồ, mũi tên đi từ mô-đun cung cấp dữ liệu hoặc hành vi đến mô-đun sử dụng nó. Bốn tầng đầu đã có notebook thực hành. Bộ xử lý bẫy gọi D* Lite để sửa đường và dùng WarehouseRun để thực hiện từng tick. Tầng 4 dùng FireTrip để đánh giá từng thuật toán trong một chuyến kho cháy. Thư mục `docs/` là nguồn GitHub Pages trên nhánh `main`. Mỗi lần cập nhật giao diện, cần giữ các tài nguyên web cùng thư mục và dùng liên kết tương đối.

```text
modern-warehouse-robot-pathfinding/
├── README.md                    # Liên kết web và hướng dẫn chạy
├── ARCHITECTURE.md              # Cây dự án, phụ thuộc và ghi chú dọn mã
├── NHAT_KY.md
├── requirements.txt
├── pyproject.toml
├── .devcontainer/               # Cấu hình môi trường phát triển
├── configs/
│   ├── p1_static_graph.yaml
│   ├── p2_adversarial_traps.yaml
│   ├── p3_dynamic_warehouse.yaml
│   ├── p3_forklift.yaml
│   └── p4_warehouse_fire.yaml
├── src/
│   ├── core/                    # graph.py, heap.py, heuristics.py, apsp_lookup.py
│   │                            # grid_map.py, memory_map.py, environment.py hỗ trợ bản cũ
│   ├── warehouse/               # memory_map.py, sku_manager.py, pipelines.py,
│   │                            # dynamic_agents.py, fire_dynamics.py, racks_3d.py
│   ├── handlers/                # pre_movement.py, in_transit.py, post_movement.py
│   ├── planners/                # base_planner.py, uninformed.py, informed.py,
│   │   │                        # incremental.py, utility_search.py
│   │   └── rl_dqn/              # features.py, model.py, trainer.py
│   ├── simulation/              # env_warehouse.py, env_warehouse_fire.py
│   ├── algorithms/              # Trùng vai trò với planners. Giữ đường dẫn import cũ
│   └── benchmarks/              # Trùng vai trò với experiments. Giữ lệnh chạy cũ
├── data/
│   ├── maps/                    # Hai bản đồ phẳng và hai cấu hình ba tầng
│   ├── orders/                  # Đơn Pick và lô Fill
│   └── checkpoints/             # trip_dqn.npz
├── experiments/
│   ├── run_p1_classical.py      # Vị trí dành cho chương trình P1
│   ├── run_p2_traps_opt.py      # Đối chiếu A* trên ba loại bản đồ
│   ├── run_p3_dynamic_kho.py
│   ├── run_p4_fire_benchmark.py
│   ├── export_replays.py        # Xuất hành trình cho dashboard
│   └── visualize.py             # Vị trí dành cho xuất hình độc lập
├── notebooks/                   # Bốn notebook 01–04 đang dùng
│   └── archive/                 # Bản gốc và hai liên kết thay cho tệp rỗng
├── results/                     # CSV của P2 và P4
├── docs/                        # index.html, simulation.html, simulation.js, replays.js,
│                                # ảnh xem trước và giấy phép Anatomy
└── tests/
    ├── test_memory_map.py
    ├── test_traps_3_phases.py
    ├── test_planners.py
    ├── test_fire_benchmark.py
    └── legacy/                  # Sáu ví dụ kiểm tra của repo gốc
```

<a id="don-ma"></a>
## Thư mục trùng chức năng và điều kiện xóa

| Vị trí | Nội dung đã sắp xếp | Có thể xóa khi nào? |
| --- | --- | --- |
| `stage1/` đến `stage4/` | Gom về [notebooks/archive](notebooks/archive/). CSV giai đoạn 2 chuyển tới [results](results/). | Các thư mục cũ đã trống sau khi chuyển. Git tự bỏ chúng khỏi cây. |
| [src/algorithms](src/algorithms/) | DFS, BFS, UCS nằm tại [uninformed.py](src/planners/uninformed.py). GBFS và các biến thể A* nằm tại [informed.py](src/planners/informed.py). | Ba tệp giữ chỗ `dqn_agent.py`, `dstar_lite.py`, `fire_aware.py` có thể bỏ. Giữ `classical.py` tới khi các ví dụ trong tests/legacy và mã bên ngoài chuyển sang src.planners. |
| [src/benchmarks](src/benchmarks/) | Thí nghiệm P2 đã chuyển tới [experiments](experiments/run_p2_traps_opt.py). | Bỏ thư mục khi các nơi dùng lệnh `python -m src.benchmarks.run_experiments` đã chuyển sang `python -m experiments.run_p2_traps_opt`. |
| [tests/legacy](tests/legacy/) | Sáu tệp minh họa theo API cũ in kết quả ra terminal. | Có thể bỏ sau khi ngừng dùng API cũ và chuyển các ví dụ cần giữ sang notebook hoặc kiểm thử có assertion. |
| [notebooks/archive](notebooks/archive/) | Static_graph và Optimized_graph có nội dung gốc. Hai tệp còn lại vốn rỗng, nay dẫn tới notebook 03 và 04. | Có thể bỏ hai tệp dẫn đường khi ngừng dùng tên cũ. Giữ hai bản gốc để đối chiếu kết quả. |
| [src/core](src/core/) và [src/warehouse](src/warehouse/) | Cùng có memory_map.py. Bản core còn cung cấp CellStatus dùng chung và hỗ trợ API cũ. | Giữ cả hai. Cần chuyển CellStatus và các nơi gọi API cũ trước khi cân nhắc bỏ bản core. |
| [results](results/) | Hai CSV của giai đoạn 2 có cột số liệu và kịch bản khác nhau. | Giữ cả hai để tra cứu thí nghiệm tương ứng. |
| `__pycache__/`, `.pytest_cache/`, `.ipynb_checkpoints/` | Bộ nhớ tạm cục bộ do công cụ tạo. | Có thể dọn sau khi đóng các phiên chạy và lưu notebook. |

## Luồng phụ thuộc mục tiêu

```mermaid
flowchart TD
  subgraph CORE["1 · Core"]
    G[graph] --> H[heuristics]
    G --> D[apsp_lookup]
    Q[heap]
  end
  subgraph WH["2 · Warehouse State"]
    M[memory_map] --> P[pipelines]
    S[sku_manager] --> P
    M --> A[dynamic_agents]
    M --> F[fire_dynamics]
  end
  G --> M
  G --> F
  G --> A
  subgraph TR["3 · Handlers"]
    PRE[pre_movement]
    MID[in_transit]
    POST[post_movement]
  end
  P & F --> PRE
  A --> MID
  P & F --> POST
  subgraph PL["4 · Planners"]
    B[base_planner] --> U[uninformed] & I[informed] & INC[incremental] & UTIL[utility_search] & RL[rl_dqn]
  end
  Q & H --> I
  D --> INC & UTIL
  F --> UTIL & RL
  S --> RL
  subgraph SIM["5 · Simulation và thực nghiệm"]
    E[env_warehouse / env_warehouse_fire] --> X[experiments]
  end
  TR & PL --> E
```

Tầng Core giữ hình học cố định. Warehouse State ghi hàng trên từng kệ và cung cấp các lớp chi phí thay đổi theo tick. Một kệ có tọa độ riêng, robot thao tác từ một ô lối đi kề cạnh. Cửa xuất là ô được bảo vệ khỏi cháy. Các notebook dùng chính các API này.


## Đường đi của một sự kiện ở tầng 3

`RackLayout` đọc mặt bằng gốc và phần bổ sung ba tầng. `RackMemory` giữ tồn kho theo ngăn. Khi một ô sàn cháy, tất cả các ngăn trong cột đó bị khóa. `WarehouseRun` dùng một đồng hồ cho di chuyển, sự kiện người/lửa và thời lượng nâng.

| Thời điểm | Mô-đun | Quyết định |
| --- | --- | --- |
| Trước chuyến | [pre_movement](src/handlers/pre_movement.py) | Xét đủ nhãn, giới hạn giỏ, cập nhật tồn và kiểm tra thời gian về Exit qua từng ô. |
| Đang đi | [in_transit](src/handlers/in_transit.py) | Nhường vào hốc theo quỹ đạo người, sửa đường bằng D* Lite khi nút bị chặn và đổi ngăn cùng SKU khi nhận stockout. |
| Tại ngăn hàng | [post_movement](src/handlers/post_movement.py) và [WarehouseRun](src/simulation/env_warehouse.py) | Kiểm tra từng tick nâng, né nguy hiểm, ghi Pick/Fill nguyên tử rồi xét tiếp tục hoặc về cửa. |

[Chín kịch bản chạy được](experiments/run_p3_dynamic_kho.py) kết nối các mô-đun trên với hai bản đồ và lưu kết quả trong [notebook tầng 3](notebooks/03_kho_3d_va_9_bay.ipynb).

## Tầng 4 · So sánh trên cùng diễn biến kho

- [Scenario và FireTrip](src/simulation/env_warehouse_fire.py) tạo lịch người, lửa, hết hàng và các mục tiêu ở ba độ cao. Bốn chính sách dùng chung lịch theo seed, mỗi lượt có tồn và giỏ riêng.
- [FreshAStar](src/planners/base_planner.py) và [DStarLite](src/planners/incremental.py) trả đường tới một mặt kệ cố định qua cùng giao diện. A* tìm lại khi vùng cấm thay đổi. D* Lite giữ cây trong suốt một chặng.
- [Utility](src/planners/utility_search.py) và [Double-DQN](src/planners/rl_dqn/) chọn ngăn tiếp theo hoặc quay về trên cùng danh sách hành động. A* xử lý đường đi chi tiết. Mạng Q nhận một vectơ 21 chiều cho mỗi cặp trạng thái và hành động.
- [Chương trình thực nghiệm](experiments/run_p4_fire_benchmark.py) tạo trọng số rồi nạp lại để chạy 50 seed ở mỗi kho. [Notebook 04](notebooks/04_so_sanh_3d.ipynb) đọc CSV, so sánh và phát lại một seed.
- [Mô hình thu nhỏ](docs/index.html) dùng hoạt cảnh cuộn với phép chiếu từ Anatomy. Nó minh họa dòng hàng trên một phần kho và có thể mở trực tiếp bằng trình duyệt.
