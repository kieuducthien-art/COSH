# Kiến trúc COSH202 · Điều phối và kiểm chứng kinh tế

## Vòng huấn luyện có điều kiện

[Thiết kế](experiments/renewal/design.json) khóa khoảng seed, họ đối chứng và ngưỡng. [Bộ sinh](experiments/study/plant.py) tạo cùng đầu vào cho từng cặp. [Lõi nghiên cứu](experiments/renewal/kernel.py) tách luật chọn việc và kiểm tra FL trong [policy.py](experiments/renewal/policy.py) khỏi quyết toán cũ. [run.py](experiments/renewal/run.py) lưu mỗi tổ hợp qua tệp tạm và kiểm khi tiếp tục.

[transfer.py](experiments/renewal/transfer.py) tách lần lượt từng kho đích với khởi tạo mới. [analysis.py](experiments/renewal/analysis.py) chấm bốn đối chứng bắt buộc. [orchestrator.py](experiments/renewal/orchestrator.py) chỉ dùng trọng số để mở lượt mô phỏng tiếp theo khi đủ bằng chứng. [verify.py](experiments/renewal/verify.py) đối soát [bản công bố](docs/research/report.json) và dữ liệu của trang web. Các tệp của trang không thể thay đổi quyết định huấn luyện.

## Lõi hành động và phản biện

| Ranh giới | Tệp trong [src/orchestration](src/orchestration) | Quyền |
|---|---|---|
| Nhận sự kiện và mô phỏng | __main__.py, service.py, runtime.py, agents.py | Một nguồn ghi Twin, Edge và Zone có quyền dừng. Bộ giải nhận bản sao khi chạy live |
| Hợp đồng và gián đoạn | ledger.py, impact.py | Chốt phí tại xác nhận hoặc hạn cuối, liên kết xe, khóa, pallet, chuyến và cửa |
| Đề xuất | recovery.py, economics.py, controls.py | Tạo phương án khả thi và so mẫu ghép cặp. Ví dụ số trong controls chỉ kiểm phép tính |
| Giao dịch | commit.py | So phiên bản, giữ chỗ, nhận ACK, chuyển quyền hoặc giữ để đối soát |
| Học và xét duyệt | cases.py, governance.py | SQLite riêng theo kho. Critic đọc bản sao. PolicyGate chỉ chỉnh trọng số |
| Nghiên cứu | loop.py, [experiments](experiments) | Xác minh tệp, chọn một việc, chạy lại đối chứng. Không theo đường lệnh xe |

[Vòng nghiên cứu](docs/orchestration/RESEARCH_LOOP.md) tách kết quả kỹ thuật và bằng chứng kinh tế. Dữ liệu công bố nằm trong [evidence](docs/orchestration/evidence). SQLite và log ca riêng ở ngoài dữ liệu công bố. [Sandbox](automation/sandbox) dùng bản sao có danh sách tệp cho phép. n8n và Discord xử lý biên nhận kiểm toán, không phê duyệt thao tác xe.

## Nền mô phỏng và nhóm thí nghiệm tìm đường

Đọc cây từ trên xuống để tìm tệp. Trong sơ đồ, mũi tên đi từ mô-đun cung cấp dữ liệu hoặc hành vi đến mô-đun sử dụng nó. Bốn tầng đầu đã có notebook thực hành. Bộ xử lý bẫy gọi D* Lite để sửa đường và dùng WarehouseRun để thực hiện từng tick. Tầng 4 dùng FireTrip để đánh giá từng thuật toán trong một chuyến kho cháy. Thư mục `docs/` là nguồn GitHub Pages trên nhánh `main`. Mỗi lần cập nhật giao diện, cần giữ các tài nguyên web cùng thư mục và dùng liên kết tương đối.

```text
modern-warehouse-robot-pathfinding/
├── README.md                    # Liên kết web và hướng dẫn chạy
├── ARCHITECTURE.md              # Cây dự án, phụ thuộc và đường dẫn import
├── NHAT_KY.md
├── requirements.txt
├── pyproject.toml
├── .devcontainer/               # Cấu hình môi trường phát triển
├── configs/
│   ├── p1_static_graph.yaml
│   ├── p2_adversarial_traps.yaml
│   ├── p3_dynamic_warehouse.yaml
│   ├── p3_forklift.yaml
│   ├── p4_warehouse_fire.yaml
│   └── p5_fleet.json
├── src/
│   ├── core/                    # graph.py, heap.py, heuristics.py, apsp_lookup.py
│   ├── warehouse/               # memory_map.py, sku_manager.py, pipelines.py,
│   │                            # dynamic_agents.py, fire_dynamics.py, racks_3d.py
│   ├── handlers/                # pre_movement.py, in_transit.py, post_movement.py
│   ├── planners/                # base_planner.py, uninformed.py, informed.py,
│   │   │                        # incremental.py, utility_search.py, trip.py, return_guard.py
│   │   └── rl_dqn/              # features.py, model.py, trainer.py
│   └── simulation/              # env_warehouse.py, env_warehouse_fire.py, runner.py, fleet.py
├── data/
│   ├── maps/                    # Hai bản đồ phẳng và hai cấu hình ba tầng
│   ├── orders/                  # Đơn Pick và lô Fill
│   └── checkpoints/             # trip_dqn.npz, trip_dstar.npz
├── experiments/
│   ├── run_p1_classical.py      # Vị trí dành cho chương trình P1
│   ├── run_p2_traps_opt.py      # Đối chiếu A* trên ba loại bản đồ
│   ├── run_p3_dynamic_kho.py
│   ├── run_p4_fire_benchmark.py
│   ├── train_p4c.py             # Học với D* Lite
│   ├── run_p5_suite.py          # Bảy cấu hình dùng chung kịch bản
│   ├── run_p5_fleet.py          # Ca nhiều chuyến và kiểm tra quỹ đạo
│   ├── export_replays.py        # Xuất hành trình cho dashboard
│   └── visualize.py             # Vị trí dành cho xuất hình độc lập
├── notebooks/                   # Tám notebook 01–05, gồm 04b, 04c và 05b
│   └── archive/                 # Static_graph.ipynb, Optimized_graph.ipynb
├── results/                     # CSV của P2, P4, P5
├── docs/                        # index.html, simulation.html, simulation.js, replays.js,
│                                # fleet.html, fleet.js, fleet-data.js,
│                                # ảnh xem trước và giấy phép Anatomy
└── tests/
    ├── test_memory_map.py
    ├── test_traps_3_phases.py
    ├── test_planners.py
    ├── test_fire_benchmark.py
    ├── test_layer5.py
    └── test_fleet.py
```

<a id="don-ma"></a>
## Đường dẫn import và lệnh thực nghiệm

| Thành phần | Cách dùng hiện tại |
| --- | --- |
| Lưới, kiểu tọa độ và mặt bằng | `from src.core.graph import GridMap, Node, Layout` |
| Tra khoảng cách | Tạo `DistanceLookup(grid)` từ [apsp_lookup.py](src/core/apsp_lookup.py), rồi gọi `lookup.distance(start, goal)`. |
| DFS, BFS, UCS | `from src.planners.uninformed import dfs, bfs, ucs` |
| GBFS và các biến thể A* | `from src.planners.informed import gbfs, astar, astar_pruning, astar_tiebreaking, astar_lookup` |
| Trạng thái kệ và tồn kho | `from src.warehouse.memory_map import CellStatus, StatefulMemoryMap` |
| Kho 3D và mô phỏng cháy | [WarehouseRun](src/simulation/env_warehouse.py) quản lý từng tick. [FireTrip](src/simulation/env_warehouse_fire.py) chạy một chuyến cứu hàng. |
| Thí nghiệm P2 | `python -m experiments.run_p2_traps_opt` ghi bảng đối chiếu A* trong [results](results/). |

Trong một lần chạy P2, mỗi bản đồ dùng một bảng khoảng cách chung. Truyền bảng vào `astar_lookup(grid, start, goal, lookup=lookup)` để các lần tìm đường tiếp theo dùng lại dữ liệu. Hàm kiểm tra bảng thuộc đúng lưới trước khi tra cứu.

Hai notebook trong [archive](notebooks/archive/) lưu các thí nghiệm gốc có nội dung riêng. Hai báo cáo P2 cũng có phạm vi khác nhau. [Bảng từ notebook](results/stage2_performance_results.csv) so sánh các thuật toán cổ điển, còn [bảng thực nghiệm A*](results/stage2_benchmark.csv) ghi số đo theo ba bản đồ và thời gian tính trước.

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
    B & INC & UTIL & RL --> TP[trip / TripPlanner]
  end
  Q & H --> I
  D --> INC & UTIL
  F --> UTIL & RL
  S --> RL
  subgraph SIM["5 · Simulation và thực nghiệm"]
    E[env_warehouse / env_warehouse_fire] --> R[runner] --> X[experiments]
    TP & RG[return_guard] --> R
    TP & RG & E --> FL[fleet] --> FX[run_p5_fleet] --> WEB[fleet.html]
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

- [Scenario và FireTrip](src/simulation/env_warehouse_fire.py) tạo lịch người, lửa, hết hàng và các mục tiêu ở ba độ cao. Các chính sách dùng chung lịch theo seed, mỗi lượt có tồn và giỏ riêng.
- [FreshAStar](src/planners/base_planner.py) và [DStarLite](src/planners/incremental.py) trả đường tới một mặt kệ cố định qua cùng giao diện. A* tìm lại khi vùng cấm thay đổi. D* Lite giữ cây trong suốt một chặng.
- [Utility](src/planners/utility_search.py) và [Double-DQN](src/planners/rl_dqn/) chọn ngăn tiếp theo hoặc quay về trên cùng danh sách hành động. A* xử lý đường đi chi tiết. Mạng Q nhận một vectơ 21 chiều cho mỗi cặp trạng thái và hành động.
- [Chương trình thực nghiệm](experiments/run_p4_fire_benchmark.py) tạo trọng số rồi nạp lại để chạy 50 seed ở mỗi kho. [Notebook 04](notebooks/04_so_sanh_3d.ipynb) đọc CSV, so sánh và phát lại một seed.
- [TripPlanner](src/planners/trip.py) ghép bộ xếp hạng mục tiêu với bộ dẫn đường. [Notebook 04B](notebooks/04b_dqn_dstar_lite.ipynb) giữ nguyên mạng và đổi A* sang D* Lite. Tùy chọn `--hybrid` chỉ đọc checkpoint và ghi [kết quả ghép cặp](results/p4_hybrid.csv). Trong dữ liệu phát lại, mỗi tình huống giữ bốn lượt gốc trong `runs` và lưu lượt mới ở `hybrid`. Chế độ 4B truy xuất ba lượt gốc và lượt ghép mới.
- [Mô hình thu nhỏ](docs/index.html) dùng hoạt cảnh cuộn với phép chiếu từ Anatomy. Nó minh họa dòng hàng trên một phần kho và có thể mở trực tiếp bằng trình duyệt.

## Tầng 4C và bước đầu của tầng 5

[Huấn luyện 4C](experiments/train_p4c.py) dùng D* Lite trong từng chặng. [Return guard](src/planners/return_guard.py) chỉ kiểm tra lúc chọn ngăn, sau khi học. Nó dùng bản đồ cháy ở tick hiện tại và kiểm tra cả thời gian đứng nâng. Số đỉnh của bước này nằm trong `guard_nodes`, tách khỏi `expanded` dùng cho điều hướng.

[Runner](src/simulation/runner.py) dùng chung vòng lặp cho benchmark và phát lại. [Bộ thực nghiệm](experiments/run_p5_suite.py) tạo bảy xe độc lập trên cùng một Scenario, kiểm tra 500 kết quả cũ rồi ghi `p5_suite.csv`. [Trình xuất](experiments/export_replays.py) lưu hai lượt 4C vào `direct` và `guarded`. Lịch người và lửa được kéo dài theo lượt lâu nhất trong bảy lượt. Bảng phân tích dùng trường `guard` của từng quyết định để hiển thị lý do đổi ngăn, biên thời gian và chi phí kiểm tra.

## Tầng 5B · Đội xe và tồn kho chung

[Vehicle](src/simulation/fleet.py) dùng bộ chọn đích và dẫn đường của tầng 4. Mỗi xe giữ giỏ, mục tiêu, đường dự kiến và bộ nhớ D* Lite riêng. Các xe chia sẻ một RackMemory và một Scenario. Xe ở hàng chờ ngoài sàn có tọa độ trống. Khi xe giao hàng, PickPipeline dỡ giỏ, cộng giá trị và trả xe về hàng chờ.

Mỗi tick, xe giữ chỗ theo ngăn hàng rồi đề xuất bước. Điều phối ưu tiên nâng và về cửa, xét số tick nhường liên tiếp theo nhóm năm tick, luân phiên thứ tự sau tám tick. Hàm `reserve_moves` quay lui nếu lựa chọn của xe trước làm xe sau hết bước hợp lệ. Các xe có thể theo nhau vào ô vừa trống. Hai xe không được đổi chỗ trên cùng cạnh. Kiểm tra này chỉ xét tick kế tiếp.

[Chương trình xuất](experiments/run_p5_fleet.py) kiểm tra lại giao dịch và quỹ đạo rồi ghi [CSV](results/p5_fleet.csv) cùng dữ liệu cho [dashboard](docs/fleet.html). Mỗi khung hình lưu vị trí, hoạt động, giá trị trong giỏ, giá trị đã giao, số chuyến và ngăn đang giữ chỗ. Nhật ký riêng ghi lấy, giao và hủy do mất hàng. [Kiểm thử](tests/test_fleet.py) đọc lại toàn bộ các ca và so sánh với CSV.

## Tầng 5C · Học chọn đích và điều phối đội

1. [Huấn luyện](experiments/train_p5c.py) tạo một [Team](src/planners/rl_dqn/team.py) mỗi ca, lưu chuyển trạng thái giữa các lần cùng xe chọn đích. Mạng 29 → 64 → 1 dùng chung, học từ biến động điểm riêng, điểm đội và hàng trong giỏ. Đọc số đầu vào từ trọng số khi nạp để giữ được các mạng 21 đầu vào của tầng 4.
2. [Hiệu chỉnh](experiments/tune_p5c.py) lần lượt chọn hệ số phân công và các ngưỡng giới hạn xe bằng điểm trung bình trên seed riêng. [Cấu hình học](configs/p5c_team.json) lưu các phương án. [Cấu hình chạy](configs/p5c_selected.json) lưu kết quả.
3. Trước mỗi bước, `Team.step` đo khoảng cách Manhattan ngắn nhất từ cửa đến các ô đã cháy. Với 5C Linh hoạt, nếu vượt giới hạn, ưu tiên gọi xe có giá trị giỏ lớn rồi xe gần cửa. Giải phóng ngay ngăn đã giữ, dùng D* Lite về cửa và vẫn tham gia kiểm tra xung đột. Chỉ cho xe mới vào nếu số xe trên sàn thấp hơn giới hạn.
4. Xe chưa có đích cùng gửi phương án lấy hàng hoặc quay về. Hàm `allocation` duyệt tích Descartes các phương án, loại ngăn trùng và trừ điểm nếu hai vị trí tiếp cận quá gần. Phép duyệt chỉ dành cho tối đa ba xe cùng quyết định trong thí nghiệm này. Xe đang thực hiện việc tiếp tục giữ ngăn. Vòng di chuyển và tồn kho dùng chung với 5B.
5. [Xuất kết quả](experiments/run_p5c.py) đối chiếu kịch bản với dữ liệu 5B theo kích thước, vùng cháy, seed và số xe. [Trình phát](docs/fleet.js) ghép kết quả theo cùng khóa. Mỗi ca có 121 khung và 120 quyết định giới hạn. [Notebook](notebooks/05c_doi_xe_hoc_phoi_hop.ipynb) nạp lại trọng số và chạy hai ví dụ.

## Tầng 5D · Năng lượng và mạng điều phối

[Vehicle](src/simulation/fleet.py) ghi mana tại đầu mỗi khung và trừ chi phí khi xác nhận bước. Xe hết mana rời mô phỏng. [Team](src/planners/rl_dqn/team.py) cung cấp hai hàm có thể thay thế để chọn hạn mức và chấm ứng viên. [Dispatch](src/planners/rl_dqn/dispatch.py) kế thừa cách ghép việc và thu xe, dùng mạng 22 đầu vào để chọn giới hạn mỗi 10 tick. Mạng 29 đầu vào của 5C giữ nguyên trọng số và tham gia chấm ngăn.

[Huấn luyện](experiments/train_p5d.py) đọc [tham số](configs/p5d_dispatch.json), chạy các ca theo đợt, chọn [trọng số](data/checkpoints/dispatch_dqn.npz) bằng điểm trung bình hiệu chỉnh. [Đánh giá](experiments/run_p5d.py) đối chiếu hai mốc cũ theo khung, xuất [CSV](results/p5d_fleet.csv) và dữ liệu web cho 160 lượt bổ sung cùng 160 kết quả kiểm tra seed mới. [Giải phẫu COSH](GIAI_PHAU.md) trình bày luật, thứ tự cập nhật và từng công thức. [Notebook 05D](notebooks/05d_nang_luong_va_thu_xe.ipynb) phân tích chênh lệch điểm và tái tạo quyết định từ mạng.

## Tầng 5E · Sạc tại cửa xuất

[Charging](src/planners/rl_dqn/charging.py) kế thừa bộ chọn hàng 5D và dùng mạng khác để quyết định tiếp tục hay nhả đích để về trạm. [Station](src/simulation/station.py) tách xe đang về khỏi hàng chờ thực tế, quản lý một cổng và ghi sự kiện theo tick. [Vòng mô phỏng](src/simulation/fleet.py) nhận trạm tùy chọn. Chỉ bước sạc mới tăng mana. [Lửa](src/warehouse/fire_dynamics.py) bỏ qua ô bị bao kín vì đã hết cạnh có thể lan, giữ trật tự lấy mẫu các cạnh còn lại.

[Huấn luyện](experiments/train_p5e.py) → [hiệu chỉnh](experiments/tune_p5e.py) → [đối chứng và xuất dữ liệu](experiments/run_p5e.py). Trang [fleet.html](docs/fleet.html) chọn dữ liệu theo tham số stage. 5E nạp riêng charge-data.js và [charging.js](docs/charging.js), dùng chung [fleet.js](docs/fleet.js) cho bản đồ, Gantt và điều khiển. Các chế độ 120 tick giữ dữ liệu riêng. Xem [kiểm thử](tests/test_charging.py), [notebook](notebooks/05e_tram_sac.ipynb) và [luật chi tiết](GIAI_PHAU.md#10-trạm-sạc-và-quyết-định-trở-về).

## Tầng 5F · Ba quyết định trên cùng một ca

- [MixedVehicle](src/simulation/replenishment.py) mở rộng Vehicle bằng giỏ nhập và các điểm fill. Bộ mô phỏng cũ giữ nguyên kiểu xe mặc định.
- [Joint](src/planners/rl_dqn/joint.py) tái sử dụng Team, Dispatch và Charging. [ProtectedJoint](src/simulation/dock_priority.py) thêm ưu tiên giải phóng cửa ngoài kiểm tra pin của Joint.
- [Huấn luyện](experiments/train_p5f.py) → [đối chiếu](experiments/run_p5f.py) → [kiểm tra seed mới](experiments/stress_p5f.py). Trọng số gồm [quy mô đội](data/checkpoints/joint_capacity.npz), [phân công](data/checkpoints/joint_assignment.npz) và [sạc](data/checkpoints/joint_charge.npz).
- [Trang đội xe](docs/fleet.html) nạp một trong hai tệp [hỗn hợp](docs/joint-mixed.js) hoặc [chỉ lấy](docs/joint-pick.js). [Giao diện 5F](docs/joint.js) dùng chung bản đồ, Gantt và trạm sạc. Trường inbound ghi thời điểm đổi kiện trên xe. Mỗi bản ghi khác null là một lần nhận kiện.
- [Kiểm thử](tests/test_joint.py) kiểm tra tái lập từ trọng số, cổng sạc, tồn kho, pin và dữ liệu trên web. [Notebook 05F](notebooks/05f_dieu_phoi_lien_hop.ipynb) phân tích từng loại công việc.

## Tầng 5G · Chi phí hành trình và rủi ro đường về

- [BudgetVehicle và BudgetDispatch](src/planners/rl_dqn/budget.py) mở rộng xe hỗn hợp và bộ điều phối 5F. Tách phương thức chấm điểm sạc trong [Charging](src/planners/rl_dqn/charging.py) để giữ nguyên cách tính của 5E và 5F. Hàm rollout nhận kiểu xe, còn replay dùng chung bộ kiểm tra tồn và pin.
- [Huấn luyện](experiments/train_p5g.py) dùng [cấu hình](configs/p5g_budget.json) và ba bộ trọng số 5F. Kết quả gồm [quy mô](data/checkpoints/budget_capacity.npz), [công việc](data/checkpoints/budget_assignment.npz) và [sạc](data/checkpoints/budget_charge.npz).
- [Hiệu chỉnh](experiments/tune_p5g.py) chọn [ngưỡng](configs/p5g_gate.json). [Đánh giá](experiments/run_p5g.py) ghép theo loại việc, kho, vùng, seed và số xe. Đối chứng gốc lấy từ 5F, đối chứng kiểm tra lại từ bản lưu ban đầu và bộ độc lập chạy mới cả ba phương án.
- [Giao diện](docs/budget.js) tái dùng tệp phát lại của 5F và chỉ nạp thêm dữ liệu [chỉ lấy](docs/budget-pick.js) hoặc [hỗn hợp](docs/budget-mixed.js). Biểu đồ, nút phát và Gantt dùng chung với 5F. Bảng cuối tách bộ kiểm tra lại và bộ độc lập.
- [Kiểm thử](tests/test_budget.py) · [Notebook](notebooks/05g_toi_uu_dieu_phoi.ipynb) · [Quy tắc](GIAI_PHAU.md#tang-5g)

## Tầng 5H · Đánh giá cả hành trình

- [DeliveryVehicle và DeliveryDispatch](src/planners/rl_dqn/delivery.py) mở rộng xử lý xe có kiện nhập và điều phối 5G. FireField cập nhật khoảng cách tới các ô đã cháy. Hàm bundle ước tính nhóm việc, không đặt chỗ trước cho cả nhóm.
- [Huấn luyện 5H](experiments/train_p5h.py) dùng chung vòng huấn luyện minibatch với [5G](experiments/train_p5g.py). Tách riêng trọng số [quy mô](data/checkpoints/delivery_capacity.npz), [phân công](data/checkpoints/delivery_assignment.npz) và [sạc](data/checkpoints/delivery_charge.npz).
- Áp dụng [cấu hình học](configs/p5h_delivery.json), [hiệu chỉnh ban đầu](experiments/tune_p5h.py), [quy tắc an toàn cuối](configs/p5h_safety.json) rồi [ưu tiên theo số xe](experiments/priority_p5h.py). [Chạy đối chứng](experiments/run_p5h.py) ghép 5G và 5H theo các khóa dùng từ 5G.
- [Dashboard](docs/delivery.js) nạp dữ liệu 5G cùng tệp [lấy](docs/delivery-pick.js) hoặc [lấy và fill](docs/delivery-mixed.js). Hai chính sách cùng dùng một dòng thời gian ngoại cảnh. Trang không cần tải quỹ đạo 5E hoặc 5F ở chế độ này.
- [Kiểm thử](tests/test_delivery.py) · [Notebook](notebooks/05h_giao_hang_va_an_toan.ipynb) · [Thuật toán và giới hạn](GIAI_PHAU.md#tang-5h)

## Tầng 5I · Ghép kiện nhập với cả giỏ lấy

| Thành phần | Trách nhiệm |
|---|---|
| [paired.py](src/planners/rl_dqn/paired.py) | Liệt kê thứ tự lấy hàng, thử chèn một điểm fill trước giỏ, tính thời gian tăng và đặc trưng Q. |
| [delivery.py](src/planners/rl_dqn/delivery.py) | Giữ cùng bộ lọc hành động, kiểm tra biên lửa hai chiều, lệnh thu xe và tìm đường như 5H. |
| [train_p5i.py](experiments/train_p5i.py) | Nạp ba mạng 5H, thêm ba biến đầu vào cho mạng phân công, huấn luyện và chọn mốc. |
| [tune_p5i.py](experiments/tune_p5i.py) và [solo_p5i.py](experiments/solo_p5i.py) | Hiệu chỉnh chi phí đi vòng rồi cân bằng điểm nhận kiện riêng cho một xe. |
| [run_p5i.py](experiments/run_p5i.py) | Ghép lại 960 ca của 5H và chạy mới 160 cặp. Ghi dữ liệu 5I theo chế độ vào `docs/paired-*.js`. |
| [delivery.js](docs/delivery.js) | Dùng lại cảnh kho và đường chạy 5H, ghép 5I bằng chiều rộng, vùng lửa, seed và số xe. Đổi chỉ số tích lũy mà giữ nguyên tick. |
| [test_paired.py](tests/test_paired.py) | Kiểm tra hoán vị, thời hạn, tách tập, đối chiếu sổ hàng, mức pin, dữ liệu web và chạy lại ca mẫu. |

[Notebook 05I](notebooks/05i_gom_hang_va_fill.ipynb) kết hợp phân tích theo cặp và thực thi lại bộ điều phối. [Giải phẫu 5I](GIAI_PHAU.md#tang-5i) giải thích các công thức và giới hạn.

## Tầng 5J · Hai mục tiêu, hai quy mô đội

| Tệp | Vai trò |
|---|---|
| [paired.py](src/planners/rl_dqn/paired.py) và [balanced.py](src/planners/rl_dqn/balanced.py) | Dùng chung bộ sinh chuỗi 5I. Hai phương thức mở rộng thêm đặc trưng và hiệu chỉnh điểm cho 5J. |
| [train_p5j.py](experiments/train_p5j.py) | Chạy lại 5I trên bộ xác thực, học ba mạng, chọn mốc theo chỉ số tăng ít nhất sau khi xét sự cố. |
| [tune_p5j.py](experiments/tune_p5j.py) và [near_p5j.py](experiments/near_p5j.py) | Hiệu chỉnh theo quy mô đội và vùng lửa ban đầu. Bổ sung ưu tiên fill cho ba xe gần cửa. |
| [run_p5j.py](experiments/run_p5j.py) | Đối chiếu với 1.120 ca 5I đã lưu, chạy cả hai chính sách trên 480 ca mới. Xuất dữ liệu phát lại và tổng hợp. |
| [balanced.js](docs/balanced.js) | Ghép cặp theo số xe, chế độ, kích thước, vùng lửa và seed. Lọc hai đội và liên kết tới ca tăng cả hai chỉ số. |
| [test_balanced.py](tests/test_balanced.py) | Kiểm tra đặc trưng, chọn trọng số, tách dữ liệu, an toàn, tồn kho và sự khớp nhau giữa CSV, mô phỏng và dashboard. |

Xem [giải phẫu 5J](GIAI_PHAU.md#tang-5j) và [notebook 05J](notebooks/05j_can_bang_giao_va_fill.ipynb).

## Tầng 5K · Hai lối về

| Thành phần | Vai trò |
|---|---|
| [corridor.py](src/planners/rl_dqn/corridor.py) và [p5k_corridor.json](configs/p5k_corridor.json) | Kế thừa 5J, thêm bốn biến cho phân công và xét lối ngắn nhất từ hai phía. |
| [train_p5k](experiments/train_p5k.py) → [tune_p5k](experiments/tune_p5k.py) → [solo_p5k](experiments/solo_p5k.py) | Lưu ba mạng vào data/checkpoints/corridor_*.npz, chọn tham số từ bảng p5k_calibration và p5k_solo trong results. |
| [run_p5k](experiments/run_p5k.py) và [ablation_p5k](experiments/ablation_p5k.py) | Tạo dữ liệu cặp ca và thử lại với mạng 5J giữ nguyên. |
| [Dashboard](docs/fleet.html) và [bảng so sánh](docs/balanced.js) | Tham số stage=5k nạp corridor-pick.js hoặc corridor-mixed.js theo chế độ. |
| [Kiểm thử](tests/test_corridor.py) và [phân tích](notebooks/05k_hai_loi_ve.ipynb) | Kiểm tra lối đi, mạng, dữ liệu theo cặp và tính khoảng tin cậy theo seed. |

## Tầng 5L · Dự phòng năng lượng

| Thành phần | Vai trò |
|---|---|
| [reserve.py](src/planners/rl_dqn/reserve.py) và [p5l_reserve.json](configs/p5l_reserve.json) | Chấm cả chuyến với 56 đầu vào, dự phòng 19 mana và kiểm tra tốc độ tiến của lửa. |
| [train_p5l](experiments/train_p5l.py) → [tune_p5l](experiments/tune_p5l.py) | Huấn luyện từ 5K, chọn ba mạng reserve_*.npz trong data/checkpoints và tham số theo nhóm. |
| [run_p5l](experiments/run_p5l.py) | Đánh giá với lớp kiểm tra lửa sau hiệu chỉnh. Tạo bảng p5l_reserve, p5l_unseen, p5l_ablation trong results và hai tệp reserve-*.js trong docs. |
| [Bảng so sánh](docs/balanced.js) và [trạm sạc](docs/joint.js) | stage=5l đọc cảnh từ reserve và đối chiếu cùng tick với corridor của 5K. |
| [Kiểm thử](tests/test_reserve.py) và [notebook](notebooks/05l_du_phong_nang_luong.ipynb) | Đối chiếu trọng số, ca lỗi, pin thực tế, dự báo và phát lại. |

## Tầng 5M · Phân công riêng cho ba xe

| Thành phần | Vai trò |
|---|---|
| [relay.py](src/planners/rl_dqn/relay.py) và [p5m_relay.json](configs/p5m_relay.json) | Mạng phân công 64 đầu vào, điểm ghép kiện và kiểm tra lối về phía trên. |
| [train_p5m](experiments/train_p5m.py) → [tune_p5m](experiments/tune_p5m.py) → [large_p5m](experiments/large_p5m.py) | Học từ 5L với ba xe, hiệu chỉnh theo vùng lửa và thử riêng kho lớn. Các tầng trước giữ nguyên phân bố số xe. |
| [run_p5m](experiments/run_p5m.py) | Ghép theo khóa của 5L. Tạo bảng relay, regressions, unseen, ablation và audit trong results với tiền tố p5m_. |
| [Dashboard](docs/relay.js) | stage=5m dùng cảnh và đường đi 5L trong reserve-*.js, đường đi và bảng đối chiếu 5M trong relay-*.js. |
| [Kiểm thử](tests/test_relay.py) và [notebook](notebooks/05m_ba_xe_giao_va_fill.ipynb) | Kiểm tra an toàn, thời gian fill và mức đóng góp của các mạng. |

## Tầng 5N · Năng lượng khi xoay

| Thành phần | Vai trò |
|---|---|
| [steering.py](src/simulation/steering.py) | Tính phí sau khi đã phân xử di chuyển. Dùng chung cho 5M đối chứng và 5N. |
| [eco.py](src/planners/rl_dqn/eco.py) | So sánh đường, ghép món, tính lại chi phí sau khi nhường. |
| [baseline_p5n](experiments/baseline_p5n.py) → [train_p5n](experiments/train_p5n.py) → [tune_p5n](experiments/tune_p5n.py) | Đối chứng, tiếp tục huấn luyện và hiệu chỉnh. |
| [check_p5n](experiments/check_p5n.py) → [run_p5n](experiments/run_p5n.py) | Kiểm tra độc lập, so sánh trên bộ chính và tạo eco-mixed.js cùng eco-pick.js. |
| [Dashboard](docs/relay.js) và [kiểm thử](tests/test_eco.py) | Tua tới lần xoay, kiểm tra khấu trừ từng tick, so sánh mức pin và lượng tiêu hao. |

## Tầng 5O · Lửa gần cửa

| Tệp | Vai trò |
|---|---|
| [gate.py](src/planners/rl_dqn/gate.py) | Tám biến phân công mới, kiểm tra hành lang về và năng lượng chuyến nối. Kế thừa phí xoay của 5N. |
| [train_p5o](experiments/train_p5o.py) → [tune_p5o](experiments/tune_p5o.py) | Huấn luyện từ ba mạng 5N, chọn mốc và hiệu chỉnh trên ca riêng. Cấu hình triển khai trong [p5o_gate.json](configs/p5o_gate.json) trỏ đến hồ sơ cho từng chế độ. |
| [run_p5o](experiments/run_p5o.py) | Ghép lại đối chứng 5N từ p5n_eco.csv trên bộ chính, chạy cả hai chính sách trên bộ hồi quy và độc lập, thử thay trọng số và xuất gate-mixed.js, gate-pick.js. |
| [gate.js](docs/gate.js) · [test_gate.py](tests/test_gate.py) | Bộ lọc, thời điểm lửa tiến gần và kiểm tra dữ liệu từng lượt phát lại. |

## Tầng 5P · Tránh người và kiểm tra lối về

- `src/simulation/pedestrians.py` tạo quỹ đạo cố định theo seed. Các tầng cũ tiếp tục dùng một người qua `pedestrians(case, t)`.
- `src/planners/rl_dqn/flow.py` mở rộng GateVehicle và GateDispatch. Đường ít rẽ làm mốc cho A* theo thời gian. Mỗi xe quan sát lại sau một bước. Bộ đặt chỗ ở `fleet.py` kiểm tra phương án của toàn đội.
- `experiments/baseline_p5p.py` chạy lại 5O trong môi trường năm người. `train_p5p.py` học tiếp ba mạng. `tune_p5p.py` so sánh ba cấu hình. `run_p5p.py` ghép cặp theo seed và chế độ, ghi CSV và hai gói dữ liệu web.
- `docs/flow.js` vẽ vùng nhận biết và đường chỉnh hướng trên `fleet.html?stage=5p`. `flow-mixed.js` và `flow-pick.js` dùng chung cấu trúc dữ liệu của 5O, bổ sung năm vị trí tại mỗi tick và các bước né đã thực hiện. [Cách đọc kết quả](GIAI_PHAU.md#tang-5p).

```powershell
python -m experiments.baseline_p5p
python -m experiments.train_p5p
python -m experiments.tune_p5p
python -m experiments.run_p5p
python -m pytest -q
```

## Tầng 5Q · Giao và fill trên đường về

[YieldVehicle và YieldDispatch](src/planners/rl_dqn/yielding.py) kế thừa bộ né người 5P. [Cấu hình](configs/p5q_yield.json) ghi rõ thứ tự chỉ lấy, lấy + fill cho `selected_q`. [Thí nghiệm](experiments/run_p5q.py) chạy ba chính sách trên cùng kịch bản. Hai tệp `docs/yield-{mixed,pick}.js` chứa bản phát lại 5P và 5Q cùng bảng tổng hợp 5O. [Giao diện](docs/yield.js) dùng lại bộ lọc và cảm biến trong `flow.js`.

Chạy từ thư mục gốc, với ba tệp trọng số 5P và dữ liệu đối chứng 5P sẵn có. Hai lệnh đầu tạo lại trọng số và kết quả hiệu chỉnh. Lệnh thứ ba tự chạy lại toàn bộ ba nhánh đối chứng và xuất dữ liệu web.

```powershell
python -m experiments.train_p5q
python -m experiments.tune_p5q
python -m experiments.run_p5q
python -m pytest -q
```

## Tầng 5R · Thay đổi ô tiếp cận kệ

[CrossingVehicle và CrossingDispatch](src/planners/rl_dqn/crossing.py) kế thừa bộ điều phối 5Q. [Cấu hình](configs/p5r_crossing.json) lưu chỉ số phương án cho từng chế độ theo thứ tự chỉ lấy và lấy kèm fill. [Trình thực nghiệm](experiments/run_p5r.py) ghép theo seed và chế độ, chạy cả bốn chính sách trên bộ độc lập và kiểm tra sự cố trước khi xuất dữ liệu. [Dashboard](docs/crossing.js) dùng hai tệp `docs/crossing-{mixed,pick}.js`.

Chạy từ thư mục gốc với các tệp trọng số và bảng kết quả 5Q trong repo. Lệnh đầu tạo lại trọng số, lệnh thứ hai xuất bảng so sánh các phương án hiệu chỉnh. Để tái hiện kết quả với trọng số lưu sẵn, bắt đầu từ lệnh thứ ba.

```powershell
python -m experiments.train_p5r
python -m experiments.tune_p5r
python -m experiments.run_p5r
python -m pytest -q
```

## Tầng 5S · Phân công nhiều nhiệm vụ

[BundleVehicle và BundleDispatch](src/planners/rl_dqn/bundles.py) kế thừa bộ điều phối 5R. [Cấu hình](configs/p5s_bundles.json) lưu chỉ số phương án cho từng chế độ theo thứ tự chỉ lấy và lấy kèm fill. [Trình thực nghiệm](experiments/run_p5s.py) ghép theo seed và chế độ, chạy cả bốn chính sách trên bộ độc lập và kiểm tra sự cố trước khi xuất dữ liệu. [Dashboard](docs/bundles.js) dùng hai tệp `docs/bundles-{mixed,pick}.js`.

Chạy từ thư mục gốc với các tệp trọng số và bảng kết quả 5R trong repo. Lệnh đầu tạo lại trọng số, lệnh thứ hai xuất bảng so sánh các phương án hiệu chỉnh. Để tái hiện kết quả với trọng số lưu sẵn, bắt đầu từ lệnh thứ ba.

```powershell
python -m experiments.train_p5s
python -m experiments.tune_p5s
python -m experiments.run_p5s
python -m experiments.audit_p5s
python -m pytest -q
```

## Tầng 5T · Định giá chuỗi và chọn lối về

[RouteVehicle và RouteDispatch](src/planners/rl_dqn/routes.py) kế thừa 5S, bổ sung 8 biến phân công và so sánh đường về bằng quy hoạch động trên các mức khoảng cách BFS. [Cấu hình](configs/p5t_routes.json) chọn phương án theo thứ tự chỉ lấy, lấy kèm fill. Mạng học trên các lựa chọn mặt kệ mở rộng. Khi triển khai, xe dùng thêm bộ lọc an toàn 5S và kiểm tra lối hẹp. [Tệp thử đầu](results/p5t_pilot.csv) lưu nguyên kết quả trước khi sửa sự cố ở seed 290075.

[Dashboard](docs/routes.js) dùng chung phần ghép đơn với 5S, tải riêng hai tệp `docs/routes-{mixed,pick}.js`. Để chạy từ trọng số lưu sẵn, bắt đầu ở lệnh thứ ba. Tham số `--reuse-controls` của bước so sánh dùng các dòng 5O, 5R và 5S có cùng seed từ kết quả lịch sử khi chạy phát triển và hồi quy. [Đợt thử thứ hai](results/p5t_interim.csv) dùng seed 300000–300099. [Bảng hiệu chỉnh cũ](results/p5t_interim_calibration.csv) lưu số liệu các phương án trước lần đổi bộ lọc xuất xe. Cả hai đợt thử nằm trong hồi quy. Bộ độc lập chạy lại toàn bộ bốn tầng. Lệnh kiểm toán phát lại riêng 5T và đối chiếu từng dòng với bảng độc lập.

```powershell
python -m experiments.train_p5t
python -m experiments.tune_p5t
python -m experiments.run_p5t --reuse-controls
python -m experiments.audit_p5t
python -m pytest -q
```

<a id="tai-lap-5u"></a>
## Tầng 5U · Phí xoay và đối chiếu ghép đơn

[LocalVehicle](src/planners/rl_dqn/local.py) gọi [A* cục bộ](src/planners/turns.py). [Cấu hình](configs/p5u_local.json) lưu công tắc và chỉ số cấu hình theo thứ tự chỉ lấy rồi lấy kèm Fill. [Bộ xuất dùng chung](experiments/publish_bundles.py) kiểm tra cặp ca và ghi tệp tạm trước khi cập nhật dữ liệu 5T hoặc 5U.

```powershell
python -m experiments.train_p5u
python -m experiments.tune_p5u
python -m experiments.run_p5u --reuse-controls
python -m experiments.compare_turns
python -m experiments.build_tree
python -m pytest -q
```

Với trọng số đã lưu, có thể bỏ bước huấn luyện. Tham số `--reuse-controls` dùng lại các dòng 5O, 5S, 5T từ bộ cũ trên ca phát triển và hồi quy. Bộ độc lập chạy lại bốn phiên bản và kiểm tra xung đột ở từng tick. Chạy `python -m experiments.audit_p5u` để phát lại và kiểm tra riêng. [Trang 5U](docs/local.js) đọc `local-{mixed,pick}.js` cho ca cháy và `turns-{mixed,pick}.js` cho hai nhánh thử không lửa. Mỗi nhánh đã mô phỏng từ tick 0.

<a id="tai-lap-5v"></a>
## Tầng 5V · Dự báo lửa trên đường về

[ForecastVehicle và ForecastDispatch](src/planners/rl_dqn/passage.py) kế thừa điều phối 5U. Mỗi lần quan sát có bộ nhớ đệm riêng cho dự báo theo mặt kệ và thời gian nâng còn lại. Đồ thị các ô có thể bắt lửa được dùng lại theo bản đồ tĩnh. Thứ tự duyệt láng giềng và thứ tự rút số ngẫu nhiên không thay đổi. Khi tắt t(n), hướng vào không ảnh hưởng chi phí trong quy hoạch động tìm lối thoát.

```powershell
python -m experiments.train_p5v
python -m experiments.tune_p5v
python -m experiments.run_p5v --reuse-controls
python -m experiments.audit_p5v
python -m experiments.build_tree
python -m pytest -q
```

Có thể bỏ bước học khi đã có ba tệp `data/checkpoints/passage_*.npz`. Chỉ số cấu hình được lưu trong [p5v_passage.json](configs/p5v_passage.json), theo thứ tự chỉ lấy rồi lấy kèm fill. Tùy chọn `--reuse-controls` đọc kết quả 5O, 5S và 5U từ bảng cũ cho các seed phát triển và hồi quy. Lệnh mặc định chạy lại cả bốn thuật toán. Chạy `python -m experiments.run_p5v --publish --reuse-dev` để xuất lại hai tệp phát lại từ kết quả đã lưu và chạy lại 20 seed minh họa. Nếu thay luật hay trọng số, phải chạy lại bộ thử.

Chạy `python -m experiments.tune_p5v --preliminary` để tái lập bốn cấu hình thăm dò trước khi siết giới hạn hành lang. `results/p5v_stress_trial.csv` lưu kết quả riêng của 5V trong lần hồi quy với cấu hình 4 và 1, trước khi chọn cấu hình 6.

[Kiểm tra](experiments/audit_p5v.py) phát lại toàn bộ ca độc lập và đối chiếu theo khóa seed, chế độ, chính sách. Trong `deadlines`, mỗi bản ghi có tick, chỉ số xe từ 0, mặt kệ, ô nguy hiểm, thời gian lửa và xe tới tính từ tick hiện tại, biên hai chiều, đường dự kiến từ kệ tới cửa. [Trình xuất](experiments/publish_bundles.py) kiểm tra các ca ghép cặp, số liệu phát lại và sự cố trước khi ghi `docs/passage-{pick,mixed}.js`. [Giao diện](docs/passage.js) đọc diễn biến đã ghi, không gọi mô hình khi người xem tua.

<a id="tai-lap-5w"></a>
## Tầng 5W · Kiểm tra trước khi thu xe

[FinishVehicle](src/planners/rl_dqn/finish.py) dùng lại dự báo lửa 5V. [FinishDispatch](src/planners/rl_dqn/finish.py) mở rộng mạng lên 140 biến, giữ nguyên thứ tự 132 biến đầu. BFS dùng chỉ mục nguyên trên cùng đồ thị tĩnh. Trong lúc tìm đường thoát, trạng thái có tính góc xoay được xác định một lần cho cả lần tìm.

```powershell
python -m experiments.train_p5w
python -m experiments.tune_p5w
python -m experiments.run_p5w --reuse-controls
python -m experiments.audit_p5w
python -m experiments.compare_p5w
python -m experiments.example_p5w
python -m experiments.build_tree
python -m pytest -q
```

Có thể bỏ hai bước đầu khi đã có ba tệp `data/checkpoints/finish_*.npz` và bảng thăm dò. [Cấu hình](configs/p5w_finish.json) chọn chỉ số cho hai chế độ theo thứ tự chỉ lấy rồi lấy kèm fill. [Thăm dò](experiments/tune_p5w.py) tái lập các ứng viên trước khi thêm kiểm tra lối phía tây. Khi chạy bình thường, `variants` bật kiểm tra này. [Bộ thử](experiments/run_p5w.py) dùng lại hàng đối chứng 5O, 5S, 5V ở bộ phát triển và hồi quy nếu có `--reuse-controls`. Bộ độc lập chạy mới cả bốn chính sách. [Kiểm tra](experiments/audit_p5w.py) chạy lại 5W và 5V cho mỗi seed độc lập để đếm lệnh thu và kiểm tra nhật ký.

[Trình xuất](experiments/publish_bundles.py) ghi hai tệp `docs/finish-{mixed,pick}.js`. Mỗi bản ghi `extensions` gồm tick, chỉ số xe từ 0, ngăn kệ, số tick còn lại, biên đã trừ thời gian chờ và ô dự báo của 5V. [Ca minh họa độc lập](experiments/example_p5w.py) ghi hai dòng thời gian riêng vào `docs/finish-example.js` sau khi kiểm tra với bảng độc lập. [Phân tích ghép cặp](experiments/compare_p5w.py) ghi `docs/finish-stats.js`, `results/p5w_paired.csv` và `results/p5w_calibration.csv`. Chạy lần lượt `python -m experiments.run_p5w --publish --reuse-dev`, `python -m experiments.compare_p5w`, `python -m experiments.example_p5w` và `python -m experiments.build_tree` nếu chỉ xuất lại giao diện từ dữ liệu hiện có. Khi thay đổi luật hoặc trọng số cần chạy lại mô phỏng.

<a id="tai-lap-5x"></a>
## Tầng 5X · Nhận đơn theo khả năng hoàn tất

Chạy tại thư mục gốc. Với bộ trọng số và CSV có sẵn, hai lệnh cuối trước kiểm thử sẽ xuất lại giao diện và tính lại khoảng tin cậy.

```powershell
python -m experiments.controls_p5x
python -m experiments.train_p5x
python -m experiments.tune_p5x
python -m experiments.run_p5x stress
python -m experiments.run_p5x dev
python -m experiments.run_p5x test
python -m experiments.run_p5x publish
python -m experiments.build_tree
python -m pytest -q
```

- [Đối chứng](experiments/controls_p5x.py) chạy mới 5O, 5S và 5W trên từng seed độc lập. [Bộ thử](experiments/run_p5x.py) ghép theo seed, chế độ và chính sách. Bộ phát triển và hồi quy dùng lại các hàng đã đo từ 5W cho ba phiên bản cũ. Có thể thay bốn lệnh chạy từng phần bằng một lệnh `python -m experiments.run_p5x all`.
- [Huấn luyện](experiments/train_p5x.py) khởi tạo ba mạng từ 5W. Các hàng mới ở lớp vào mạng phân công ban đầu bằng 0. [Cấu hình](configs/p5x_accept.json) chứa chỉ số phương án trong [danh sách thử](experiments/tune_p5x.py), theo thứ tự chỉ lấy rồi lấy kèm fill. Lệnh tùy chọn `python -m experiments.run_p5x trials` tái lập các bảng `_trial.csv` và `_crossing.csv` của cấu hình 5 và 11 trước và sau khi sửa luật qua lối hẹp, cùng `_witness.csv` của cấu hình 5 và 12 trước khi chặn chuyến muộn có điểm thấp.
- Trong [phát lại](docs/accept.js), một dòng `admissions` có tick, chỉ số xe từ 0, ngăn đầu, các ngăn dự kiến ghép, điểm đầu, điểm ghép, số tick chờ dự kiến, chi phí ước tính, giá trị sau điều chỉnh và cờ nhận ở cửa. Dòng `outcomes` cùng chỉ số có tick kết thúc, kết quả việc đầu và kết quả cả chuỗi. Chỉ tính hai kết quả này sau khi mô phỏng kết thúc.
- [Kiểm tra độc lập](tests/test_accept.py) đối chiếu tập seed, trọng số, kết quả từng chuyến, tính toàn vẹn của dữ liệu ghép cặp, bảo toàn năng lượng và các ca từng gây cháy. Bảng `p5x_audit.csv` kiểm tra cả trùng ô và đổi chỗ giữa hai xe hoặc giữa xe và người.

<a id="tai-lap-5y"></a>
## Tầng 5Y · Xác suất hoàn thành và điều phối ba xe

Từ thư mục gốc, đặt `OPENBLAS_NUM_THREADS` và `OMP_NUM_THREADS` bằng 1 để tránh nhiều luồng BLAS trong mỗi tiến trình. Các lệnh dưới đây tái lập dữ liệu, mạng, thực nghiệm và dashboard. Nếu dùng các CSV và trọng số đã lưu thì chỉ cần ba lệnh cuối.

```powershell
python -m experiments.controls_p5y
python -m experiments.fit_p5y
python -m experiments.train_p5y
python -m experiments.tune_p5y
python -m experiments.run_p5y all
python -m experiments.run_p5y publish
python -m experiments.build_tree
python -m pytest -q
```

- [Fit](experiments/fit_p5y.py) ghi dữ liệu từ các lần chạy 5X, học mạng xác suất và lưu thông số chuẩn hóa cùng trọng số trong `data/checkpoints/completion.npz`. Không huấn luyện trên kết quả của bộ độc lập.
- [Huấn luyện](experiments/train_p5y.py) tạo ba mạng Double-DQN có tiền tố `probability_`. [Danh sách cấu hình](experiments/tune_p5y.py) đánh số từ 0. [Cấu hình đã chọn](configs/p5y_probability.json) ghi hai chỉ số theo thứ tự chỉ lấy, lấy kèm fill. Khi có fill và lửa ban đầu cách cửa tối đa 12 ô, dùng chỉ số 2. Hai lệnh tùy chọn `trial` và `profile2` của `run_p5y` tái lập các lần hồi quy trước thay đổi này.
- [Thực nghiệm](experiments/run_p5y.py) hỗ trợ từng bước `stress`, `dev`, `test` và `publish`. Lệnh `all` thực hiện cả bốn. [Bảng đối chứng](results/p5y_controls.csv) do [trình chạy riêng](experiments/controls_p5y.py) tạo trước khi đo 5Y. Các bộ phát triển và hồi quy dùng lại dòng 5O, 5S và 5X từ thí nghiệm trước, ghép theo seed và chế độ.
- [Dữ liệu dự báo](results/p5y_predictions.csv) lưu từng quyết định với tick, xe, ngăn, xác suất, điểm khả thi, cờ nhận ở cửa, cờ ghép đơn, kết quả và tick kết thúc. Trong hai tệp `docs/probability-{mixed,pick}.js`, mỗi dòng `probabilities` cùng thứ tự với `admissions` và `outcomes`. Dòng này ghi tick, chỉ số xe từ 0, ngăn, xác suất, giá trị cơ hội cho các xe còn lại và số xe tối đa được xét cùng nhau. [Dashboard](docs/probability.js) chỉ đọc kết quả mô phỏng.
- [Kiểm thử](tests/test_probability.py) kiểm tra tách tập, tái lập trọng số từ bảng học, giới hạn quan sát, trùng đơn, an toàn, đối chiếu số liệu hiển thị và phân nhóm dự báo.

<a id="tai-lap-5z"></a>

## Tái lập 5Z · Xác suất hoàn thành chuỗi

Chạy tại thư mục gốc theo thứ tự dưới đây với các trọng số 5Y đã lưu.

```powershell
python -m experiments.fit_p5z
python -m experiments.train_p5z
python -m experiments.tune_p5z
python -m experiments.controls_p5z
python -m experiments.run_p5z all
python -m experiments.audit_p5z
python -m experiments.build_tree
python -m pytest -q
```

- [Mạng xác suất](src/planners/rl_dqn/sequence.py) dùng `sequence.npz`. [Ba mạng điều phối](src/planners/rl_dqn/chain.py) dùng `chain_*.npz` trong `data/checkpoints`. Cấu hình chốt trong [p5z_chain.json](configs/p5z_chain.json).
- [Kịch bản thực nghiệm](experiments/run_p5z.py) hỗ trợ `stress`, `dev`, `test` và `publish`. Các bộ hồi quy và phát triển lấy đối chứng từ bảng 5Y tương ứng. Bộ độc lập ghép với 600 dòng mới của [ba đối chứng](results/p5z_controls.csv) theo seed, chế độ và chính sách. Kiểm tra khoảng cách lửa lúc bắt đầu và khóa trùng trước khi công bố.
- [CSV quyết định](results/p5z_predictions.csv) lưu cả đơn lẻ. Lọc `paired=True` để chấm xác suất chuỗi. `first_p` là p, `conditional` là q và `probability` là p × q. `first_done` chấm việc đầu, `done` chấm toàn bộ chuỗi. Trong `docs/chain-{mixed,pick}.js`, mỗi dòng `probabilities` của 5Z thêm hai cột p × q và q sau sáu cột 5Y.
- [Kiểm thử 5Z](tests/test_chain.py) kiểm tra thứ tự và ranh giới chuyến, tái lập trọng số, tách seed, giới hạn quan sát, an toàn, sai số, đối chứng và phát lại. [Notebook](notebooks/05z_chuoi_don.ipynb) đọc các bảng CSV, không chạy lại huấn luyện.

<a id="tai-lap-5aa"></a>

## Tái lập 5AA · Hoàn thành từng phần và chuyển giao

Chạy từ thư mục gốc với trọng số 5Z và hai mạng xác suất đã lưu.

```powershell
python -m experiments.controls_p5aa
python -m experiments.audit_p5aa
python -m experiments.train_p5aa
python -m experiments.tune_p5aa
python -m experiments.ablate_p5aa
python -m experiments.run_p5aa all
python -m experiments.build_tree
python -m pytest -q
```

- [Bộ đối chứng](experiments/controls_p5aa.py) chạy ba phiên bản trên cùng 100 seed mỗi chế độ. [Bộ kiểm tra](experiments/audit_p5aa.py) phát lại 5Z, kiểm tra kết quả và lưu mức hoàn thành từng phần của các kế hoạch. Mỗi dòng trong [bảng đối chiếu](results/p5aa_chains.csv) có độ dài 2, 3 hoặc 0 để gộp cả hai độ dài. Đơn lẻ được loại khỏi bảng này.
- [Điều phối](src/planners/rl_dqn/handoff.py) dùng trọng số `handoff_*.npz` trong `data/checkpoints`. [Cấu hình](configs/p5aa_handoff.json) liệt kê chỉ số trong [danh sách phương án](experiments/tune_p5aa.py) theo thứ tự chỉ lấy rồi lấy kèm fill. [Thử tắt chuyển giao](experiments/ablate_p5aa.py) giữ nguyên trọng số và cấu hình.
- [Thực nghiệm](experiments/run_p5aa.py) hỗ trợ `stress`, `dev`, `test`, `publish` và `all`. Lệnh publish tái tạo dữ liệu web cục bộ từ các bảng đã có và chạy lại 20 seed phát triển mỗi chế độ để phát lại. Lệnh này không tự đẩy lên GitHub.
- [Dữ liệu quyết định](results/p5aa_orders.csv) ghi prefix là số việc đầu liên tiếp đã hoàn thành, points là tổng điểm của phần đó. Trong `docs/handoff-{mixed,pick}.js`, phần tử của handoffs gồm tick, xe đề xuất, xe nhận, ngăn, tick đưa lên bảng, lý do, tick cuối chuyến và điểm thực giao. Chỉ số xe bắt đầu từ 0. [Kiểm thử](tests/test_handoff.py) và [notebook](notebooks/05aa_chuyen_giao.ipynb) đối chiếu các chỉ số này.

<a id="tai-lap-5ab"></a>
## Tái lập 5AB · Lợi ích ròng của đề nghị chuyển việc

Từ thư mục gốc, dùng môi trường Python của 5AA và các trọng số đã lưu của 5AA. Thứ tự chạy để tái tạo toàn bộ dữ liệu như sau.

```sh
python -m experiments.controls_p5ab
python -m experiments.audit_p5ab
python -m experiments.train_p5ab
python -m experiments.tune_p5ab
python -m experiments.pilot_p5ab
python -m experiments.run_p5ab all
python -m experiments.ablate_p5ab
python -m experiments.build_tree
python -m pytest -q tests
```

1. [Đối chứng](experiments/controls_p5ab.py) chạy 5O, 5S và 5AA. [Kiểm toán](experiments/audit_p5ab.py) chạy lại 5AA và xác nhận kết quả trùng trước khi xuất đơn và lượt chuyển.
2. [Huấn luyện](experiments/train_p5ab.py) tạo ba tệp `data/checkpoints/net_handoff_*.npz`. Giữ 172 hàng đầu của ma trận đầu vào mạng phân công, khởi tạo tám hàng mới bằng 0 và đồng bộ mạng đích. Các ca học bắt đầu từ 530000, xác thực từ 531000. [Chọn cấu hình](experiments/tune_p5ab.py) dùng bộ phát triển 510000–510099. Cặp chỉ số trong [JSON](configs/p5ab_net_handoff.json) lần lượt áp dụng cho chỉ lấy và lấy + fill.
3. [Thực nghiệm](experiments/run_p5ab.py) có các chế độ `stress`, `recheck`, `dev`, `test`, `publish`, `all`. [Thử nghiệm ban đầu](experiments/pilot_p5ab.py) lưu cả ca lỗi 550047. Lệnh `recheck` chạy lại seed 550000–550099 với kiểm tra bổ sung trước khi xuất xe. Bước kiểm tra độc lập dùng seed 570000–570099. Chạy riêng `publish` khi đã có các CSV để dựng lại các tệp `docs/net-handoff-*.js`. [Thử loại bỏ](experiments/ablate_p5ab.py) giữ mạng, bỏ bộ lọc và điểm cộng trực tiếp của lợi ích ròng.
4. [Điều phối](src/planners/rl_dqn/net_handoff.py) lưu mỗi báo giá theo thứ tự `gain, extra_mana, energy, risk, retained, alternative, net, eligible`. Trong bản phát lại, `prices[k]` đi với `handoffs[k]`. Mỗi phần tử `rejected` gồm tick, xe giao, xe nhận, ngăn và tám giá trị trên. [CSV](results/p5ab_transfers.csv) dùng chỉ số xe từ 0. [Notebook](notebooks/05ab_loi_ich_rong.ipynb) và [kiểm thử](tests/test_net_handoff.py) đối chiếu công thức, giao thật và an toàn.

<a id="tai-lap-5ac"></a>
## Tái lập 5AC

Chạy từ thư mục gốc sau khi cài môi trường của dự án. Bước xuất PDF cần thêm gói Python playwright và Google Chrome. Các lệnh dưới đây ghi lại kết quả và trọng số 5AC. Giữ các trọng số tiền nhiệm, dữ liệu lịch sử và bản đồ trong repo.

```powershell
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "1"
python -m experiments.controls_p5ac
python -m experiments.train_p5ac
python -m experiments.tune_p5ac
python -m experiments.run_p5ac all
python -m experiments.build_tree
python -m experiments.report_p5ac
python -m pytest -q
```

- [Cấu hình](configs/p5ac_sprint.json) đặt 128 tập học từ seed 600000, kiểm định mỗi 64 tập trên 16 seed từ 610000 và hai chế độ. So sánh 10 cấu hình trên 620000–620059. Chọn cấu hình 2 cho chỉ lấy và 6 cho hỗn hợp, đánh số từ 0.
- Bật chốt an toàn bổ sung khi triển khai. Dải 630000, 640000, 660000 dùng 100 seed mỗi dải để hồi quy. Hai tệp [pilot](results/p5ac_pilot.csv) và [second_trial](results/p5ac_second_trial.csv) lưu lỗi trước khi sửa, không tạo lại bằng phiên bản cuối.
- Kiểm tra cuối trên 680000–680099. Ghép theo seed và chế độ. Tệp [holdout](results/p5ac_holdout.csv) gồm 800 lượt. Kiểm tra [chênh lệch ghép cặp](results/p5ac_paired.csv), [từng đơn](results/p5ac_orders.csv) và [chuyển giao](results/p5ac_transfers.csv).
- Nếu chỉ cần dựng lại dữ liệu phát từ kết quả đã có, chạy `python -m experiments.run_p5ac publish`. Trang [mô phỏng](docs/fleet.html) đọc các tệp sprint trong docs. Mẫu phát lấy từ 20 seed đầu tập phát triển. [Báo cáo HTML](docs/bao-cao-5ac.html) và [PDF](docs/bao-cao-5ac.pdf) dùng kết quả lưu trong repo.

<a id="nhip-5ac"></a>
## Tái lập đợt hai của 5AC

Giữ nguyên các tệp trọng số và bộ so sánh đợt đầu. Bộ [kiểm tra 920 lượt](results/p5ac_cadence_check.csv) gộp ca phát triển, hồi quy và đối chiếu đợt trước. Bộ mới dùng 690000–690099 với hai chế độ và năm chính sách.

```powershell
python -m experiments.cadence_p5ac all
python -m experiments.publish_cadence_p5ac
python -m experiments.replay_cadence_p5ac
python -m experiments.report_p5ac
python -m pytest -q -p no:cacheprovider
```

[CadenceVehicle và CadenceDispatch](src/planners/rl_dqn/cadence.py) dùng trọng số 5AC cùng tham số trong [settings](experiments/cadence_p5ac.py). [Dashboard](docs/charts.html#kiem-tra-nhip) lấy tổng từ cadence-data.js. [Màn hình phát song song](docs/cadence.html) dùng cadence-runs.js. Trình tạo phát lại kiểm tra từng kết quả với CSV trước khi xuất. Trường bổ sung về chuyển việc và kiểm toán trong CSV chỉ có dữ liệu cho 5AC.2.

<a id="ghep-5ac"></a>
## Tái lập đợt ba của 5AC

Giữ nguyên ba mạng của 5AC. [Cấu hình](experiments/packing_p5ac.py) chọn đơn theo [chi phí của cả chuyến](src/planners/rl_dqn/packing.py). Chạy lại [1.320 lượt đã biết](results/p5ac_packing_check.csv) rồi so sánh trên [1.000 lượt mới](results/p5ac_packing_test.csv). Mỗi seed từ 710000 tới 710099 có hai chế độ và năm chính sách. Chỉ 5AC.3 có thêm các trường kiểm toán và chuyển việc. Các ô trống của chính sách khác là dữ liệu chưa thu thập.

```powershell
python -m experiments.packing_p5ac all
python -m experiments.publish_packing_p5ac
python -m experiments.report_p5ac
python -m pytest -q -p no:cacheprovider
```

Lệnh xuất tạo [chênh lệch ghép cặp](results/p5ac_packing_paired.csv), tổng cho [biểu đồ](docs/charts.html#kiem-tra-ghep) và quỹ đạo cho [trình phát](docs/cadence.html?version=3). Từng quỹ đạo 5AB và 5AC.3 được đối chiếu với kết quả ghi trong CSV. Dùng tham số `version=3` để tải dữ liệu đợt ba.

<a id="nhom-5ac"></a>
## Tái lập đợt bốn của 5AC

[Ba mạng 5AC](experiments/train_p5ac.py) là điểm khởi đầu. [Cấu hình học](experiments/train_groups_p5ac.py) và [cấu hình triển khai](experiments/groups_p5ac.py) dùng chung mã [điều phối](src/planners/rl_dqn/groups.py). Muốn tái lập kết quả bằng trọng số đã lưu, chạy từ lệnh thứ hai.

```powershell
python -m experiments.train_groups_p5ac
python -m experiments.groups_p5ac all
python -m experiments.publish_groups_p5ac
python -m experiments.report_p5ac
python -m pytest -q -p no:cacheprovider
```

- Huấn luyện từ seed 720000 đến 720255. Kiểm định 721000–721031 với cả hai chế độ sau mỗi 128 tập. Ba tệp `group_*.npz` lưu mạng đã chọn.
- Hồi quy dùng các tập cũ trong danh sách `KNOWN`, gồm cả [200 kịch bản thử](results/p5ac_group_pilot.csv) từ 730000 đến 730199. Hai xe cháy trong đợt thử này. Giữ lại [đối chứng](results/p5ac_group_pilot_ablation.csv) và [lịch sử chuyển việc](results/p5ac_group_pilot_events.csv) trước khi bổ sung kiểm tra lối phía đông. Lỗi sẽ dừng lệnh `all`. Chỉ sau khi qua hồi quy mới chạy bộ 740000–740199.
- [Bảng chính](results/p5ac_group_test.csv) gồm 2.000 lượt của 5O, 5S, 5AB, 5AC.3 và 5AC.4. [Bảng đối chứng](results/p5ac_group_ablation.csv) ghép 400 lượt 5AC.4 đã có với 400 lượt bổ sung từ trọng số đóng băng. Tổng số lượt chạy mới của hai bảng là 2.400.
- [Trình phát](docs/cadence.html?version=4) tải group-runs.js. [Bảng tra theo ca](docs/charts.html#kiem-tra-nhom) tải group-data.js. Lệnh xuất đối chiếu từng quỹ đạo với CSV và tính khoảng 95% bằng 10.000 lần lấy mẫu lại theo seed.

<a id="short-5ac"></a>
## Tái lập kiểm tra chuyến ngắn 5AC.5

```powershell
python -m experiments.short_p5ac
python -m experiments.short_p5ac --extended
python -m experiments.short_events_p5ac
python -m experiments.publish_short_p5ac
python -m experiments.report_p5ac
python -m pytest -q -p no:cacheprovider tests/test_short_p5ac.py tests/test_cadence.py
```

- Lệnh đầu chạy [920 lượt](results/p5ac_short_check.csv), trong đó 120 kịch bản chọn cấu hình và 340 kịch bản hồi quy. Lệnh thứ hai chạy [1.400 lượt](results/p5ac_short_extended.csv) của 700 kịch bản còn lại. Mỗi kịch bản có hai chế độ. Không chạy lại huấn luyện.
- [Bộ điều phối](src/planners/rl_dqn/short_route.py) giữ các kiểm tra pin, nhường đường và chuyển giao của 5AC.4. Lúc kiểm tra lối thay thế, xe chỉ dùng hình học kho, lửa đã quan sát và vị trí hàng dễ cháy. Chuyến bị loại nếu phải đồng thời vượt hai trục của điểm phát lửa. Chốt 15 bước áp dụng cho đường từ mặt kệ về cửa.
- [Sổ chuyển việc](experiments/short_events_p5ac.py) mô phỏng lại những ca có chuyển, đối chiếu với bảng đã đo và kiểm tra mỗi món chỉ giao một lần. Chỉ cộng giá trị đã về tới cửa. Các lượt tái lập không tính thêm vào cỡ mẫu.
- [Lệnh tổng hợp](experiments/publish_short_p5ac.py) ghép từng cặp seed và chế độ. Các mốc 5O, 5S và 5AB lấy từ sáu bảng lịch sử. 5AC.4 dùng bản đã sửa trong `group_check` và `group_test`, tránh lấy bản thử cũ ở 730000–730199. Lệnh kiểm tra đủ năm chính sách, số kệ bùng, số lần lan dây chuyền và khoảng cách lửa trước khi xuất bảng, không chọn chính sách theo kết quả từng seed.
- [Dashboard](docs/charts.html#kiem-tra-ngan) cho phép lọc theo chế độ, khoảng cách và bộ kịch bản. Toàn bộ kịch bản từng dùng trước đó nên kết quả chỉ phản ánh kiểm tra hồi quy. Báo cáo được tạo bằng lệnh trong thư mục gốc repo, cần Playwright và Chrome.

<a id="crossing-5ac"></a>
## Tái lập đợt 6 và kiểm tra chuyển việc

```powershell
python -m experiments.crossing_p5ac guard
python -m experiments.crossing_p5ac pilot
python -m experiments.crossing_p5ac check
python -m experiments.crossing_p5ac test
python -m experiments.publish_crossing_p5ac
python -m experiments.replay_cadence_p5ac --incidents
python -m experiments.replay_cadence_p5ac --crossing
python -m experiments.report_p5ac
python -m pytest -q -p no:cacheprovider tests/test_crossing_p5ac.py
```

- [Hai đợt kiểm tra](experiments/crossing_p5ac.py) dùng chung trọng số và cách chọn chính sách. Lệnh guard chạy lại 200 kho 760000–760199 có ba lỗi đường về. Lệnh pilot đối chiếu hai phiên bản trước và sau khi sửa lỗi ở 200 kho từ 750000 đến 750199. Sau đó chạy hồi quy trên 1.160 kho cũ. Lệnh test chạy lại cả năm bản trên 200 kho mới từ 770000 đến 770199, mỗi kho có hai chế độ. Mỗi lệnh kiểm tra xe cháy, pin cạn, hành trình chưa xong, xung đột và đổi chỗ. Kiểm tra cả ô trung gian của nhịp tăng tốc.
- [Điều phối](src/planners/rl_dqn/crossing_time.py) dùng ba mạng đã học từ 5AC cho chế độ chỉ lấy và 5AC.4 cho lấy + fill. Nếu có hàng dễ cháy cách mép trên tối đa ba ô thì dùng quy tắc xuất xe 5AC.5. Các kho khác xét khoảng cách đến hai mép ở lần xuất xe muộn, giới hạn việc mới ở 26 bước và đánh giá biên an toàn khi đi qua vùng nguy hiểm. Quy tắc được chọn từ vị trí hàng dễ cháy lúc bắt đầu.
- Nếu nhiệm vụ nằm trong kế hoạch của một xe khác còn sức chứa, lấy phần đường vòng của xe đó trừ chi phí tăng thêm của xe nhận, giới hạn chênh lệch trong [−18, 18] và nhân 0,52 để điều chỉnh điểm. Chỉ áp dụng cho xe nhận đang trên sàn. Kế thừa bộ kiểm tra lợi ích ròng của 5AB. Việc có giá ròng không dương bị loại.
- [Tổng hợp](experiments/publish_crossing_p5ac.py) kiểm tra đủ cặp, đối soát sổ chuyển, mana và tổng điểm. Ước lượng khoảng tin cậy 95% bằng 5.000 mẫu bootstrap ghép cặp trên kho, gộp hai chế độ trước khi lấy mẫu. Lịch sử và thử nghiệm độc lập hiển thị riêng.
- [Phát lại](docs/cadence.html?version=6) mô phỏng lại cặp 5AB và 5AC.6 rồi đối chiếu các chỉ số với bảng thử trước khi xuất. Không tính lần dựng phát lại vào cỡ mẫu. Lệnh tạo báo cáo dùng Playwright với Chrome.

<a id="window-5ac"></a>

## 5AC.7 · Còn kịp nhận đơn trước khi lửa chặn đường về?

Chạy từ thư mục gốc với các trọng số và kết quả 5AC.6 trong repo.

```powershell
python -m experiments.window_p5ac check
python -m experiments.window_p5ac test
python -m experiments.publish_window_p5ac
python -m experiments.window_p5ac replay
python -m experiments.report_p5ac
python -m pytest -q tests/test_window_p5ac.py tests/test_crossing_p5ac.py
```

- [WindowVehicle và WindowDispatch](src/planners/rl_dqn/window.py) dùng mạng đã huấn luyện của 5AC ở chế độ chỉ lấy và của 5AC.4 ở chế độ lấy + fill. Thay đổi ở lớp điều phối, giới hạn đi sâu, ước tính thời điểm qua lối hẹp và kiểm tra đường bên cạnh người. [RetryRoute](src/planners/rl_dqn/crossing_time.py) dùng chung phần tìm lối thay thế giữa hai đợt, giữ riêng ngưỡng thời gian.
- [Bộ thử](experiments/window_p5ac.py) chạy 1.360 kho có đối chứng và 400 kho để kiểm tra sự cố. Cả 1.760 kho đều đã biết. Đánh giá độc lập dùng 780000–780199, mỗi kho chạy hai chế độ cho 5O, 5S, 5AB, 5AC.6 và 5AC.7. Mỗi bản gặp cùng một môi trường. Tăng tốc chỉ áp dụng cho các bản 5AC theo chính sách của chúng.
- [Tổng hợp](experiments/publish_window_p5ac.py) kiểm tra khóa kho và chế độ, sổ chuyển việc, mana, điểm số, sự cố và tính khoảng tin cậy theo kho. Bộ kiểm tra sự cố tách riêng khỏi bảng năm bản. [Phát lại](docs/cadence.html) đối chiếu kết quả từng xe với CSV trước khi ghi `window-runs.js`. Mở với `?version=7`. Báo cáo dùng Chrome qua Playwright.

<a id="lane-5ac"></a>

## 5AC.8 · Định giá đơn gần cửa và lối hẹp

- [Huấn luyện](experiments/train_lane_p5ac.py) bắt đầu từ ba mạng 5AC.4. Lớp ẩn phân công nhận thêm 12 đầu vào, khởi tạo trọng số mới bằng 0. Các ca 802000–802383 được chia đều cho hai chế độ. Đánh giá ba mốc 128, 256, 384 trên 48 kho 803000–803047. Cả ba mốc dùng cùng tập xác thực.
- [Chính sách](src/planners/rl_dqn/lane_value.py) dùng các phương án đường đi và đường về, vị trí hàng dễ cháy đã đăng ký và lửa quan sát hiện tại. Khi xe ở cửa, giảm ưu tiên cho chuyến fill có nguy cơ bị thu hồi ở lối hẹp. Đơn lấy ngắn có thể được miễn chờ tồn kho nếu giá trị đủ lớn so với chi phí. Khi có nguy cơ mất lối, xe tránh đổi đơn hoặc đi sâu thêm.
- [Triển khai](experiments/lane_p5ac.py) thêm giới hạn sau huấn luyện. Khi lấy + fill và không có cụm dễ cháy nào cách mép trên tối đa ba ô, dùng lại 5AC.7. Cả hai nhánh của so sánh trước và sau học cùng dùng quy tắc này. Ở ca chỉ lấy và các ca hỗn hợp còn lại, dùng trọng số 5AC.4 mở rộng cho đối chứng và trọng số mới cho 5AC.8.
- [Tổng hợp](experiments/publish_lane_p5ac.py) ghép theo kho và chế độ. 1.560 kho cũ có đủ đối chứng, 400 kho riêng để phát hiện lỗi. 200 kho 790000–790199 dùng cho đợt độc lập, gồm 2.000 lượt so sánh chính và 400 lượt giữ trọng số ban đầu. Không cộng lượt của bản trước học vào tổng số kiện giao của bản sau học.

Chạy từ thư mục gốc. Có thể bỏ qua lệnh đầu nếu dùng ba tệp `data/checkpoints/lane_*.npz` đã lưu. Lệnh cuối sử dụng Chrome qua Playwright để kết xuất báo cáo.

```powershell
python -m experiments.train_lane_p5ac
python -m experiments.lane_p5ac check
python -m experiments.lane_p5ac test
python -m experiments.publish_lane_p5ac
python -m experiments.lane_p5ac replay
python -m pytest -q tests/test_lane_p5ac.py tests/test_window_p5ac.py
python -m experiments.report_p5ac
```

<a id="boundary-5ac"></a>

## 5AC.9 · Thời gian qua lối hẹp ở biên

[Điều phối](src/planners/rl_dqn/boundary.py) giữ mạng phân công 208 đầu vào của 5AC.8 cho nhánh đường biên. Các nhánh khác giữ mạng đã dùng trong 5AC.8. Không huấn luyện thêm ở đợt này. [Bộ chọn](experiments/boundary_p5ac.py) dùng vị trí ban đầu của lửa và kệ, không dùng mã kho để chọn chính sách. Nếu tất cả kệ dễ cháy cách mép trên hơn 4 ô và cách điểm cháy hơn 5 ô, xe có thêm phương án đường biên.

- Với hành trình thông thoáng, T(d) = ⌈2d/3⌉. Tính thời gian qua trục lửa và từng đoạn có thể bị cụm kệ cắt ngang. Giá trị 18 và 25 trong hàm đánh giá là điểm ưu tiên của phương án đã qua kiểm tra. Không diễn giải chúng thành số nhịp an toàn.
- Khi về từ phía nam và bên phải cụm kệ sắp bùng, xe có thể rẽ ra ngoài sớm nếu bước đi tiến gần cửa, tránh lửa và tránh người. Từng ô tăng tốc vẫn qua bộ giữ chỗ chung. Khi mất đơn, xe tránh nhận việc phía sau cụm kệ đang bị đe dọa ở mép trên.
- Trong ca hỗn hợp, cộng 3 vào điểm ưu tiên phân công fill. Số điểm ghi nhận khi thực sự đặt một kiện lên kệ là 20 như các đối chứng. Khi chuyển giao, chỉ chấp nhận lợi ích ròng dương.
- Các nhóm không giao nhau gồm 1.960 kho cũ, 400 kho 820000–820399 và 200 kho 830000–830199. Mỗi kho chạy hai chế độ. Cộng ba nhóm sau sửa thành 2.560 kho, không cộng lần đầu vào kết quả này. Loại 400 kho chỉ kiểm tra lỗi khỏi so sánh năm bản.
- Các tệp `pilot`, `blind` và `external` lưu các lần đầu trên từng nhóm. Tệp `external` và `retest` là cùng 200 kho trước và sau sửa. Trong [bộ tổng hợp](experiments/publish_boundary_p5ac.py), `fresh` là lần đầu trên 200 kho này. Khoảng 95% chỉ dùng lần đầu, lấy mẫu lại toàn bộ kho 5.000 lần. Để đối chiếu một ca với bản trước sửa, dùng `evaluate(case, pre_review=True)` cho nhóm 830000 hoặc `evaluate(case, pilot=True)` cho nhóm 810000.

Chạy từ thư mục gốc. Các lệnh đầu tính lại kết quả sau sửa. Các bản lưu trước sửa được giữ nguyên. Lệnh cuối cần Chrome qua Playwright.

```powershell
python -m experiments.boundary_p5ac check
python -m experiments.boundary_p5ac test
python -m experiments.boundary_p5ac retest
python -m experiments.publish_boundary_p5ac
python -m experiments.boundary_p5ac replay
python -m experiments.boundary_p5ac incident
python -m pytest -q tests/test_boundary_p5ac.py
python -m experiments.report_p5ac
```

<a id="escape-5ac"></a>
## 5AC.10 · Chọn đường về khi chuyển đơn

Chạy tại thư mục gốc. Để tạo lại dashboard từ kết quả đã lưu, chỉ cần hai lệnh cuối. Để chạy lại thử nghiệm từ đầu, thực hiện lần lượt các lệnh dưới đây. Các lệnh ghi lại bảng và trọng số tương ứng.

```powershell
python -m experiments.train_escape_p5ac
python -m experiments.escape_p5ac --pilot
python -m experiments.escape_p5ac
python -m experiments.external_escape_p5ac
python -m experiments.external_escape_p5ac --review
python -m experiments.publish_escape_p5ac
python -m experiments.report_p5ac
```

- [Huấn luyện](experiments/train_escape_p5ac.py) khởi tạo từ ba mạng 5AC.8 và thêm 12 đầu vào có trọng số bằng 0. Dùng 850000–850383 cho học và 851000–851047 cho chọn mốc. [Bộ điều phối](src/planners/rl_dqn/escape.py) đánh giá từng ô trên lối về. Hệ số 0,4 trong tìm đường vòng là trọng số ưu tiên. Chi phí thực vẫn là 0,5 mana cho mỗi góc vuông. Lửa dây chuyền và tăng tốc giữ nguyên như 5AC.
- [Cách chọn nhánh](experiments/escape_p5ac.py) dùng thông tin ban đầu. Khi chỉ lấy, dùng 5AC.9 nếu góc cửa có kệ dễ cháy trong vùng y ≤ 4 và cách mép phải ≤ 8 ô hoặc lửa cách mép phải ≤ 6 ô. Khi lấy kèm fill, xem số kệ đích trong bán kính Manhattan 13. Nếu góc cửa có nguy cơ, cần ít nhất hai đơn gần để thử nhánh mới. Nếu không, thử khi có một hoặc hai đơn gần. Sau lần đầu trên 200 kho mới, giữ 5AC.9 ở chế độ fill khi điểm cháy có y ≤ 6 và cách cụm tối đa 5 ô.
- [Đối chiếu](experiments/publish_escape_p5ac.py) kiểm tra đủ cặp, diễn biến lửa, chi phí, điểm số, giao hàng và từng đơn chuyển. Nhóm `all` cộng `combined` và `retest`. Nhóm `pilot` và `fresh` là các lượt trước sửa, không cộng vào `all`. Khoảng 95% chỉ tính từ `fresh`, lấy mẫu 5.000 lần theo kho. 400 kho kiểm tra riêng không tham gia tính điểm.
- [Phát lại](docs/cadence.html?version=10) dùng dữ liệu đối chiếu sau sửa 840000–840199. Tạo PDF cần Playwright và Chrome. Kiểm thử bằng `python -m pytest -q tests/test_escape_p5ac.py`.

<a id="slack-5ac"></a>
## 5AC.11 · Tính thời gian dự phòng trên lối về

`src/planners/rl_dqn/slack.py` kế thừa bộ lọc 5AC.10. Bảng hạn đi qua ô và thời gian còn lại về cửa chỉ có hiệu lực trong một nhịp. `depart` xét ô kề có mức BFS nhỏ hơn, lấy nhánh có hạn muộn nhất và chặn trên bằng hạn tại ô đang đứng. `margin` thử bổ sung lối này sau khi kiểm tra giờ vượt trục lửa, đợt nổ, nâng và quãng đường về. Hai bước tăng tốc vẫn qua bộ giữ chỗ và sổ năng lượng chung. Các hệ số thời gian trong báo cáo là dự báo thực nghiệm.

Từ thư mục gốc, dùng lại checkpoint và các bảng đối chứng đã lưu của 5AC.10. Hai lệnh đầu tái tạo lần đo trước sửa. Lệnh thứ ba chạy lại 3.360 kho ở chế độ chỉ lấy. Chế độ hỗn hợp dùng y nguyên 5AC.10. Lệnh thứ tư kiểm tra sổ chuyển giao, ghép từng cặp theo kho và chế độ, kiểm tra môi trường và xuất dữ liệu phát lại. Lệnh cuối cần Playwright và Chrome.

```powershell
python -m experiments.slack_p5ac --initial
python -m experiments.external_slack_p5ac
python -m experiments.slack_p5ac
python -m experiments.publish_slack_p5ac
python -m experiments.report_p5ac
```

Trong [bảng tổng hợp](results/p5ac_slack_summary.csv), `all` chỉ 2.760 kho cũ, `fresh` là lần đầu trên 200 kho 870000–870199 và `retest` là cùng nhóm sau sửa. `combined` chỉ gộp `all` với `retest`. Khoảng tin cậy dùng 5.000 lần lấy mẫu lại từ `fresh`. Các kho 750000–750199 và 760000–760199 chỉ kiểm tra an toàn. Không cộng số điểm giao qua chuyển việc thêm lần nữa.

<a id="balance-5ac"></a>
## 5AC.12 · Chi phí ghép đơn, chọn nhánh và kiểm tra lối phải

[BalanceDispatch](src/planners/rl_dqn/balance.py) bổ sung 12 đầu vào vào mạng phân công 220 chiều. Các trọng số mới bắt đầu bằng 0, ba mạng kế thừa 5AC.10 và học tiếp trên 384 kho. [Lựa chọn mốc học](experiments/train_balance_p5ac.py) xếp theo số sự cố rồi mới xét hiệu quả. Lần đánh giá mỗi 128 tập dùng 48 kho × hai chế độ. Phần thưởng học, tiêu chí chọn mốc và tổng điểm công bố khác nhau. Chuyển giao chỉ cộng vào giao một lần khi đưa hàng về cửa.

[Điều kiện ban đầu](experiments/release_balance_p5ac.py) dùng bản đồ, danh sách hàng và báo cháy nhịp 0. Đội giữ 5AC.11 nếu kệ dễ cháy ở hàng 0–3, cách lửa ban đầu tối đa sáu ô hoặc thỏa điều kiện giữ chính sách cũ của tầng trước. Với các kho còn lại, [lớp bảo vệ](src/planners/rl_dqn/balance_guard.py) chặn tuyến qua vùng sắp nổ. Ở nhánh chỉ lấy cạnh mép phải, xe bỏ qua đơn mới kéo dài lối về qua cụm kệ đang bị đe dọa. Kiểm tra đường không dùng mã kho hoặc lịch cháy tương lai.

Dùng các bảng 5AC.11 đã công bố cùng các trọng số trong repo. Có thể bỏ qua lệnh đầu nếu dùng trọng số 5AC.12 đã lưu. Xuất PDF cần Chrome và Playwright.

```powershell
python -m experiments.train_balance_p5ac
python -m experiments.balance_p5ac
python -m experiments.review_balance_p5ac
python -m experiments.release_balance_p5ac --mask
python -m experiments.release_balance_p5ac --edge
python -m experiments.release_balance_p5ac
python -m experiments.external_balance_p5ac original
python -m experiments.external_balance_p5ac recheck
python -m experiments.external_balance_p5ac confirm
python -m experiments.publish_balance_p5ac
python -m experiments.report_p5ac
python -m pytest -q -p no:cacheprovider tests
```

Bảng [tổng hợp](results/p5ac_balance_summary.csv) có bảy nhóm. Mỗi khoảng cách từ 13 tới 18 ô được lọc riêng cho cả hai chế độ, chỉ lấy và lấy + fill.

- `pilot`, `review` và `all` là ba phiên bản trên cùng 2.960 kho. Tách thêm 400 kho kiểm tra an toàn. Sổ cuối ghép nguyên lượt theo lựa chọn trước khi chạy, gồm cả các sự kiện của đúng lượt đó. Nhánh lối phải chạy lại 266 lượt, ghi vào `p5ac_balance_edge.csv`.
- `retest` là 200 kho 870000–870199 thuộc nhóm đã biết. Xuất 400 cặp phát lại 5AB và 5AC.12, đối chiếu từng kết quả với CSV. Giữ nguyên luật và thay trọng số trước học để tách ảnh hưởng huấn luyện.
- `fresh` và `recheck` dùng kho 890000–890119 trước và sau sửa. `confirm` dùng 891000–891119, không thay luật sau khi đánh giá. Mỗi nhóm có 20 kho mỗi khoảng cách và 240 lượt mỗi bản. Không cộng dồn các nhóm trùng kho.

<a id="horizon-5ac"></a>
## 5AC.13 · Dự báo trước khi xuất xe và kiểm tra lối về

[Horizon](src/planners/rl_dqn/horizon.py) kế thừa cách ghép đơn của 5AC.12. [Bộ chọn](experiments/horizon_p5ac.py) dùng bản đồ, đơn, kệ và báo động ở nhịp 0. Hai diễn biến giả lập dài 76 nhịp có chung thông tin ban đầu. Mỗi diễn biến lấy mẫu lại thời điểm và mặt hàng hết, lửa và hành trình năm người. Cả ba phương án A, C, O dùng chung hai diễn biến để so sánh. Ca đánh giá chạy 360 nhịp với dữ liệu riêng. Chi phí mô phỏng tính vào thời gian xử lý của máy, tách khỏi mana của xe.

- A kiểm tra hạn đi qua từng ô khi tới kệ và quay về, xét đường ngắn nhất khác nếu cần. C xét thêm chuyến ghép, kể cả lấy tiếp sau khi fill. O chạy 5AC.12. Ba mạng giữ trọng số đã học, bộ điều phối vẫn chấm lợi ích ròng của chuyển giao.
- Mỗi diễn biến cho điểm `giao + 43 × fill − 0,91 × mana − 5 × rỗng − 90 × dở − 1000 × cháy`. Lấy trung bình rồi cộng 6 cho C, 2 cho O. Lọc theo hình học hai hành lang trước khi lấy phương án có điểm cao nhất. Điểm báo cáo giữ nguyên `giao + 20 × fill − 0,1 × mana − 100 × cháy`.
- Với A và C, khi xe đang chạy nhận thêm đơn xa từ nhịp 10, dự phòng hai nhịp cho mỗi xe khác tới cùng giao điểm. Khi có nguy cơ cả hai lối bị chặn hoặc kệ có thể bùng tới hàng 0 sát cửa, dùng CompactGuard giới hạn chuyến qua kệ và xuất xe nối tiếp. Trong thử nghiệm vẫn ghi dự báo của những ca này để đối soát. Khi dùng trực tiếp, `evaluate` bỏ qua sáu lượt dự báo nếu đã chọn CompactGuard.

### Tái lập từ trọng số 5AC.12 và kết quả đối chứng đã lưu

```powershell
python -m experiments.horizon_p5ac development
python -m experiments.horizon_p5ac external
python -m experiments.recheck_horizon_p5ac
python -m experiments.horizon_p5ac confirm
python -m experiments.recheck_horizon_p5ac --convoy
python -m experiments.horizon_p5ac independent
python -m experiments.corner_horizon_p5ac
python -m experiments.horizon_p5ac holdout
python -m experiments.publish_horizon_p5ac
python -m experiments.report_p5ac
python -m pytest -q -p no:cacheprovider tests
```

Mỗi kho có hai chế độ. Đối chiếu [phương án](results/p5ac_horizon_choices.csv), [lượt cuối](results/p5ac_horizon_release.csv) và [chuyển giao](results/p5ac_horizon_release_events.csv) bằng seed và mixed. Mỗi sổ kết quả cuối chỉ tính một lần cho mỗi cặp kho và chế độ. [Bảng tổng hợp](results/p5ac_horizon_summary.csv) tách các lần thử khác nhau trên cùng kho.

| Kho | Lần chạy trên dashboard | Vai trò |
|---|---|---|
| 820000–820239 | pilot, timing, development | Điều chỉnh phương án |
| 892000–892119 | fresh, retry, retest | Lỗi nhường đường ở kho 892009. Phát lại với `version=13` |
| 893000–893119 | confirm, convoy, validated | Lỗi hai mép cùng bị chặn ở kho 893064 |
| 894000–894119 | first_edge, repaired | Lệnh independent gặp sự cố ở 894086. Đã dùng để sửa |
| 895000–895119 | independent | Lệnh holdout, 120 kho độc lập sau sửa. Phát lại với `version=13test` |

Mỗi bản phát lại được so với sổ kết quả trước khi ghi ra web. Kho 892009 có thêm `version=convoy` để so sánh trực tiếp sự cố ở nhịp 72 với bản sửa. Khoảng tin cậy lấy mẫu lại 5.000 lần theo kho, giữ hai chế độ và năm bản cùng nhau.

<a id="passage-5ac"></a>
## 5AC.14 · Điều phối ba xe và dự báo thời điểm qua giao điểm

- [Huấn luyện](experiments/train_passage_p5ac.py) dùng các mạng 5AC.12, giữ 232 đầu vào phân công và thêm 12 hàng trọng số ban đầu bằng 0. [PassageDispatch](src/planners/rl_dqn/passage_cost.py) mã hóa thời gian còn dư, chi phí chuyến, giá trị kỳ vọng của đơn ghép, lợi ích chuyển giao và áp lực ở lối hẹp. Mạng điều phối số xe và sạc cũng được học tiếp. Học 384 tập từ 901000, kiểm định mỗi 128 tập trên 48 kho từ 902000 với hai chế độ. Chọn ít xe cháy và cạn trước, sau đó tối đa hóa `giao + 40 × fill − mana − 14 × rỗng`. Mốc 256 đạt 1.734 điểm kiểm định. Giữ công thức báo cáo cũ với 20 điểm mỗi kiện fill.
- [SideAisle](src/planners/rl_dqn/side_aisle.py) dự tính giờ về bằng nhịp hiện tại, thời gian tới mặt kệ, nâng và về cửa. Với s bước, thời gian đi thuận lợi là `ceil(2s/3)`. Lấy giờ về trừ thời gian từ giao điểm về cửa, cộng hai nhịp cho mỗi xe khác cùng phía. So với giới hạn dự báo từ vị trí lửa, kệ và hai mép kho. Số nhịp còn dư cũng là đầu vào mạng. Xe đang quay về có thể nhận việc gần lối về, vẫn phải qua kiểm tra mana, chuyển giao và tránh người.
- Ở đoạn phía tây của lối trên, hai người trong bán kính ba ô cùng cột có thể buộc xe lùi nhiều nhịp. Xe thử vào hàng 2 nếu không có xe khác ở cùng đoạn và ô định vào cách lửa ít nhất bốn ô. Trong lúc nhường, xe không dùng bước tăng tốc. [Bộ điều phối](experiments/side_aisle_p5ac.py) chấm trực tiếp nhiệm vụ ở trạng thái quan sát được, không cần tạo sáu lượt dự báo trước ca như 5AC.13.

### Tái lập từ trọng số và đối chứng đã lưu

```powershell
python -m experiments.train_passage_p5ac
python -m experiments.passage_p5ac untrained
python -m experiments.passage_p5ac pilot
python -m experiments.side_aisle_p5ac known
python -m experiments.side_aisle_p5ac repair
python -m experiments.side_aisle_p5ac fresh
python -m experiments.publish_passage_p5ac
python -m experiments.report_p5ac
python -m pytest -q -p no:cacheprovider tests
```

| Nhóm | Kho | Ý nghĩa |
|---|---|---|
| untrained, pilot | 820000–820239 | So sánh mạng trước và sau học, giữ luật ban đầu |
| known, repair | 720 kho đợt 13 | Hai lần chạy cùng 1.440 ca trước và sau sửa. Có thể xem lại cả năm sự cố bằng `version=aisle` |
| development, retest | 240 và 480 kho | Hai phần không giao nhau của repair, không cộng lần nữa |
| fresh | 903000–903119 | 120 kho độc lập sau sửa. Chạy lại 5O, 5S, 5AB, 5AC.13 và 5AC.14. Đối chiếu 5AB và 5AC.14 bằng `version=14` |

[Chương trình công bố](experiments/publish_passage_p5ac.py) ghép theo kho, chế độ và thuật toán, kiểm tra lửa, số chuyến, sổ chuyển giao và năng lượng. Sử dụng 5.000 lần lấy mẫu lại theo kho cho [khoảng tin cậy](results/p5ac_passage_intervals.csv). Mỗi kho giữ cả hai chế độ và đủ năm phiên bản. [Kiểm thử](tests/test_passage_p5ac.py) tái hiện sự cố và đối chiếu 500 kết quả trong hai bộ phát lại.

<a id="return-window-5ac"></a>
## 5AC.15 · Ước tính hạn qua từng ô

[ReturnWindow](src/planners/rl_dqn/return_window.py) tính ngược từ cửa theo khoảng cách BFS giảm dần. Với mỗi ô q, lấy hạn tốt nhất trong các ô kế tiếp, trừ thời gian đi và nhường đường, rồi giới hạn bởi dự báo lửa ở chính q. Mọi kệ dễ cháy còn lại được xét cùng đợt để dự phòng lửa dây chuyền. Xe kiểm tra tiếp hành trình tới kệ, thời gian nâng hàng và biên dự phòng. Bộ nhớ dự báo được làm mới mỗi nhịp. Các hạn là ước lượng theo quan sát hiện tại.

DockWindow thêm hạn qua cột kệ gần cửa cả khi 5AC.14 đã cho phép nhận đơn. Mốc thời gian tính từ báo động đầu tiên. Luật này được thêm sau sự cố tại kho kiểm định 912009. Không dùng mã kho để ra quyết định. Mạng phân công 252 đầu vào giữ 244 biến cũ, thêm 8 biến về hạn, giá trị lấy thêm, chi phí và cơ hội chuyển việc. Ba mạng học từ trọng số 5AC.14. Xe nhận chỉ được chọn chuyển việc có giá trị ròng dương.

Chạy từ gốc repo trong môi trường Python của dự án. Hai lệnh đầu huấn luyện và đo, ghi lại trọng số và kết quả tương ứng.

```powershell
python -m experiments.train_window_p5ac
python -m experiments.return_window_p5ac before known validation_retest release fresh
python -m experiments.publish_return_window_p5ac
python -m experiments.report_p5ac
python -m pytest -q -p no:cacheprovider
```

- Huấn luyện trên 911000–911383. Chọn mốc 384 qua 96 lượt kiểm định tại mỗi mốc 128, 256 và 384, mỗi lần dùng hai chế độ của 48 kho 912000–912047. Ưu tiên ít sự cố rồi xét điểm giao + 40 × fill − 0,9 × mana − 16 × chuyến rỗng. Xe cháy khi còn ngoài kho được đếm ở cả cột cháy và chưa về.
- Nhóm `before` và `after` cùng dùng 240 kho 820000–820239, chỉ thay trọng số. Nhóm `after` được lọc từ `known`. Nhóm `known` và `release` chạy cùng 840 kho, lần lượt trước và sau khi bổ sung DockWindow. Đối chứng lấy từ cùng mã kho và chế độ của các lần đo trước. Không cộng dồn các nhóm chồng lặp.
- Nhóm `fresh` chạy lại cả 5O, 5S, 5AB, 5AC.14 và 5AC.15 trên 913000–913119. Lấy mẫu lại 5.000 lần theo kho, giữ nguyên hai chế độ và năm phương án. [Bảng theo khoảng cách](results/p5ac_window_comparison.csv) và [khoảng tin cậy](results/p5ac_window_paired.csv).
- Xuất bản dùng Chrome qua Playwright để in PDF. Trình phát tải riêng `return-window-runs.js` cho đợt 15. Bảng điều khiển dùng `return-window-data.js`. Phiên bản 5AC.7 tiếp tục dùng `window_p5ac.py` và dữ liệu cũ.

<a id="east-return-5ac"></a>
## 5AC.16 · Điều phối theo thời gian qua lối phía đông

- [EastReturn và EastAuction](src/planners/rl_dqn/east_return.py) mở rộng bộ dự báo đường về của 5AC.15 và dùng nguyên ba mạng Double-DQN đã học. Thời gian tới hàng phát lửa bằng thời gian hoàn tất trừ thời gian từ hàng đó về cửa. Xe dự phòng hai nhịp cho mỗi xe chung lối và xét khả năng lửa lan qua kệ. Điểm phân công tính thêm chi phí chạy riêng, quãng vòng khi ghép đơn và lợi ích ròng của việc đổi xe.
- [Bộ chọn](experiments/east_return_p5ac.py) dùng vị trí báo động ban đầu. Mở rộng lối phía đông khi góc không hẹp, lửa cách mép phải từ 9 ô và ở hàng 6 trở xuống theo chiều tăng chỉ số. Nếu lửa ở hàng 0–5, cần ít nhất 11 ô phía đông và kệ cách lửa từ 7 ô. Ở lối hẹp, xe kiểm tra thêm thời gian qua hàng phát lửa trước khi đổi đơn xuống phía nam nếu có kệ ở hàng 0–4 và khoảng cách từ lửa đến kệ gần nhất tối đa 7 ô. Nhóm pilot thử chính sách mới trước khi áp dụng bộ chọn. `EastCrossing` kiểm tra thêm phương án đi xuống phía nam ở lối hẹp hoặc khi ghép việc sau nhịp 12. Từ nhịp 6, ô phục vụ trong phạm vi ba ô quanh kệ dễ cháy được kiểm tra khi lửa ban đầu cách kệ gần nhất tối đa bảy ô. Đây là biên dự phòng, lửa bùng trong hai ô.
- 960 kho ban đầu dùng để so sánh trước và sau sửa. Bốn nhóm 120 kho bắt đầu từ 923000, 933000, 943000 và 953000 phục vụ kiểm tra thêm. Hai cấu hình `strict` và `flex` đối chiếu trên cùng 1.320 kho, sau đó ở `fourth` và `parallel` trên cùng 120 kho. Chạy lại toàn bộ 1.440 kho đã biết, tách riêng 960 kho để đối chiếu với trước sửa. 120 kho mới (963000–963119) chạy thêm 5O, 5S, 5AB và 5AC.15. Mỗi kho dùng cả hai chế độ. Không cộng nhóm cũ với nhóm mới để suy luận. Ở nhóm độc lập, lấy mẫu lại 5.000 lần theo kho.
- [Bộ xuất](experiments/publish_east_return_p5ac.py) đối chiếu năng lượng, số chuyến, chuyển giao, khoảng cách và đợt cháy, xuất CSV cùng dữ liệu biểu đồ và phát lại.

```powershell
python -m experiments.east_return_p5ac pilot broad first retest second limited third strict flex fourth parallel release fresh
python -m experiments.publish_east_return_p5ac
python -m pytest -p no:cacheprovider -q
python -m experiments.report_p5ac
```

[Dashboard](docs/charts.html#kiem-tra-loi-dong) · [Phát lại](docs/cadence.html?version=16) · [Báo cáo](docs/bao-cao-5ac.pdf#page=69)

<a id="tour-cost-5ac"></a>
## 5AC.17 · Ước tính chi phí sau khi fill

- [TourPricing](src/planners/rl_dqn/tour_cost.py) thêm tám biến cho mạng phân công. Khi xét fill từ cửa, hàm `best_followup` ước tính chi phí đi từ cửa tới kệ fill, qua mặt lấy hàng rồi về cửa với hướng xe được truyền qua cả hai lần đổi đích. Điểm tăng = giá trị lấy − 1,18 × mana tăng thêm. Dự báo này không đặt trước kiện. Bàn giao vẫn phải kiểm tra quyền nhận và khả năng về cửa.
- [Huấn luyện](experiments/train_tour_p5ac.py) dùng 384 tập, 971000–971383. Xếp hạng ba mốc 128, 256, 384 theo số sự cố rồi theo hàm thưởng trên 48 kho 972000–972047. Ba mạng tại tập 384 được lưu trong `data/checkpoints/tour_cost_*.npz`.
- [Bộ chọn](experiments/select_tour_p5ac.py) chỉ dùng bản đồ lúc báo động. Nhánh mới cần lửa cách mép phải ≥ 9, hàng lửa ≥ 6, khoảng cách tới kệ dễ cháy ≥ 7, mọi kệ dễ cháy ở hàng ≥ 4 và cách mép phải ≥ 5. Ở ca chỉ lấy có lối về hẹp và kệ sát mép phải, `RackGuard` hạn chế đơn mới đi sâu phía nam và đi ngược phía tây sau nhịp 8.
- [Đối chiếu](experiments/publish_tour_p5ac.py) ghép theo kho và chế độ. Nhóm `before` và `after` dùng cùng 240 kho. Nhóm `known` ghép `after` với 1.320 kho hồi quy. Tệp `p5ac_tour_fresh.csv` lưu lần thử ban đầu tại 973000–973119, hiển thị dưới tên `raw` do đã dùng sửa lỗi. Nhóm `release` gồm 1.680 kho đã biết, thay 192 ca chịu tác động bằng kết quả chạy lại. Nhóm độc lập cuối cùng `fresh` tại 983000–983119 nằm trong `p5ac_tour_fresh_selected.csv`. Không cộng dồn các nhóm chồng lặp.
- [Giới hạn](experiments/dispatch_ceiling_p5ac.py) dùng quy hoạch tuyến tính trên 480 ca phát triển và kiểm tra lại cận bằng số nguyên. Thử chọn giữa 5AC.15, 5AC.16 và hai bản mạng 260 đầu vào. Phép tính này chỉ phục vụ phân tích ngoại tuyến.
- [Phát lại](experiments/replay_tour_p5ac.py) ghép thêm ba đối chứng vào cặp 5AB và 5AC.17, kiểm tra số liệu từng ca và tính nhất quán của lửa và người. Đổi đối chứng bằng ô chọn hoặc tham số `ref` trên `cadence.html?version=17`.

Từ thư mục gốc, giữ các CSV của 5AC.16. Bỏ lệnh đầu nếu sử dụng trọng số kèm theo. Mỗi bước ghi lại các tệp kết quả cùng tên.

```powershell
python -m experiments.train_tour_p5ac
python -m experiments.tour_p5ac before after regression fresh
python -m experiments.select_tour_p5ac
python -m experiments.publish_tour_p5ac
python -m experiments.report_p5ac
python -m pytest -q -p no:cacheprovider
```

<a id="peer-cost-5ac"></a>
## 5AC.18 · Ước lượng chi phí chuyển đơn và kiểm tra lối về

- [Bộ phân công](src/planners/rl_dqn/peer_cost.py) bổ sung tám đặc trưng cho mạng phân công 252 đặc trưng của 5AC.15. Xe i kết thúc việc ở A, lấy ở B và về cửa C. Chi phí thêm bằng E(A,B) + thời gian nâng + E(B,C) − E(A,C), có tính hướng khi xoay. Xét xe dự kiến rảnh trong sáu nhịp, có chỗ và còn đủ pin. Với ca hỗn hợp, nếu xe đang xét tốn thêm từ 7 mana và xe khác tiết kiệm trên 5 mana, xét cả biên thời gian và khoảng cách đến lửa trước khi giảm điểm nhận ngay. Việc đã lấy vẫn do xe đang chở trả ở cửa.
- [Huấn luyện](experiments/train_peer_p5ac.py) cập nhật ba mạng qua 512 tập trên 991000–991511. So bốn mốc cách nhau 128 tập ở cả hai chế độ trên 64 kho 992000–992063. Cả bốn đều gặp sự cố 992063. Chọn mốc 128 theo điểm giao + 40 × fill − 0,87 × mana − 17 × chuyến rỗng. Kiểm tra lại lối về sau khi chọn mạng.
- [Đánh giá](experiments/peer_p5ac.py) tách 240 kho phát triển khỏi 1.560 kho hồi quy. Nhóm warm dùng mạng trước học, solo tắt ước lượng chi phí xe khác, after bật lại với cùng trọng số. Các nhóm reserve và release áp dụng hai cách kiểm tra thời điểm băng qua vùng lửa trên 1.800 kho đã biết. Nhóm fresh dùng 120 kho mới, ghép cặp theo kho và chế độ với 5O, 5S, 5AB, 5AC.17. Không dùng fresh để chọn trọng số hoặc hiệu chỉnh luật.
- [Tổng hợp](experiments/publish_peer_p5ac.py) xuất CSV, dữ liệu biểu đồ, 1.200 lượt phát lại và ba ca trước/sau sửa. Lấy mẫu lại 5.000 lần theo kho, giữ hai chế độ trong một cụm. Số điểm khi chuyển việc đã nằm trong điểm giao.

Chạy từ thư mục gốc với môi trường Python của dự án. Có thể bỏ lệnh đầu để dùng ba tệp trọng số có sẵn.

```bash
python -m experiments.train_peer_p5ac
python -m experiments.peer_p5ac warm solo after regression validation_guard local_validation reserve release fresh
python -m experiments.publish_peer_p5ac
python -m experiments.report_p5ac
python -m pytest -q -p no:cacheprovider
```

<a id="departure-5ac"></a>
## 5AC.19 · Dự báo tay không trước khi xuất xe

1. [Ghi nhận](experiments/label_departures_p5ac.py) 31 trường tại thời điểm báo giá, trước khi xe rời cửa. Chỉ tính chuyến khi xe đi ra ngoài ô cửa. Nối quyết định ở cửa với kết quả sau khi trở về, kể cả khi xe phải nhường đường trước lúc đi. Đối chiếu chuyến và nhãn với bộ đếm 5AC.18 trên từng cặp kho và chế độ.
2. [Học](experiments/fit_departures_p5ac.py) trên 1.200 kho, xác thực trên 240 kho riêng, giữ cả hai chế độ trong cùng nhóm. Mô hình gồm 72 cây gradient boosting, độ sâu 3, tối thiểu 18 mẫu mỗi lá. Khi chạy, [bộ điều phối](src/planners/rl_dqn/departure.py) đọc JSON và tính trực tiếp xác suất. Mã kho, nhãn và diễn biến tương lai không phải đầu vào. Tập học chỉ chứa những chuyến đã xuất theo 5AC.18, nên dự báo cho những chuyến khác có thể kém chính xác hơn.
3. [Thử ba cấu hình](experiments/departures_p5ac.py) ở 820000–820239. Giữ nguyên cả ba mạng Double-DQN và trọng số. Khi dùng dự báo cho ca có fill, nếu xác suất tay không từ 44%, hạ điểm đơn fill xuống tối đa −120. Có thể chọn đơn khác hoặc chờ. Xe đã ra khỏi cửa vẫn dùng cơ chế phân công và chuyển việc theo lợi ích ròng của 5AC.18.
4. [Kiểm tra hồi quy](experiments/check_departures_p5ac.py) 1.920 kho đã biết. Sau sự cố 933067, nếu điểm cháy ban đầu cách mép bắc tối đa 6 ô và mép đông tối đa 8 ô, dùng lại 5AC.18 cho cả ca. Chọn từ các lượt chạy đã lưu theo vị trí ban đầu. Không tra cứu kết quả để ra quyết định.
5. [Chạy kiểm tra độc lập](experiments/publish_departures_p5ac.py) 1003000–1003119. Giữ nguyên 5O, 5S và 5AB, gồm cả quy tắc di chuyển cũ. 5AC.18 và 5AC.19 đều có tăng tốc. So sánh hai bản này để tách thay đổi do chính sách xuất xe. Lấy mẫu lại 5.000 lần theo kho.

Chạy từ gốc dự án với các trọng số đã lưu. Hai lệnh đầu chỉ cần khi tạo lại dữ liệu học và mô hình. Bước huấn luyện dùng scikit-learn 1.9.0. Việc phát lại và dự báo không cần thư viện này.

```bash
python -m experiments.label_departures_p5ac
python -m experiments.fit_departures_p5ac
python -m experiments.departures_p5ac
python -m experiments.check_departures_p5ac
python -m experiments.publish_departures_p5ac
python -m experiments.report_p5ac
python -m pytest -q -p no:cacheprovider
```

<a id="launch-5ac"></a>
## 5AC.20 · Xuất xe ghép đơn và kiểm tra lối bắc

1. [Khảo sát](experiments/launch_frontier_p5ac.py) bằng quy hoạch tuyến tính trên danh sách việc đầu ca. Mỗi ô hàng được dùng tối đa một lần trong mỗi ca. Cho phép chia nhỏ chuyến, bỏ qua người, lửa lan, xoay và chờ. Không dùng nghiệm này để điều khiển xe hay kết luận về giới hạn của hệ thống thực.
2. [Xét lại quyết định chờ](src/planners/rl_dqn/launch_bundle.py) cho xe đầu ở nhịp 0–4 trong ca chỉ lấy. Yêu cầu phần ghép, dư ít nhất ba nhịp, cách lửa ít nhất năm ô, xác suất tay không dưới 27%. Với V bằng giá trị kiện đầu cộng 83% phần ghép, yêu cầu V ít nhất bằng 55% năng lượng dự kiến kể cả đi vòng. So sánh riêng thay đổi này trên 2.040 kho.
3. [Huấn luyện](experiments/train_launch_p5ac.py) trên 1011000–1011511, xác thực trên 1012000–1012063, chọn sau 512 tập. Từ ba mạng 5AC.18, mở rộng mạng phân công từ 260 lên 268 đầu vào. Tám biến mới mô tả xác suất tay không, năng lượng có nguy cơ mất, độ tin cậy của fill, lợi ích ròng, nguy cơ trong lúc nâng, hàng có thể lấy sau fill, giá trị theo phí đi vòng và khả năng chuyển việc kèm ghép. Chênh lệch điểm trạng thái làm tín hiệu học. Điểm bằng 54 × giá trị giao + 96 × giá trị fill + 75 × kiện thêm + 65 × kiện chuyển việc − 52 × mana − 960 × chuyến rỗng − 28.000 × xe mất. Đây là hàm huấn luyện, bảng đánh giá vẫn dùng thước đo chung.
4. [So sánh trước và sau học](experiments/run_launch_p5ac.py) trên 820000–820239. Giữ mạng sạc 5AC.18 trong ca có fill. Nếu lửa cách mép bắc tối đa 7 ô và mép đông tối đa 8 ô, ca có fill dùng cách phân công của 5AC.19. Chạy lại 2.040 kho và đưa 120 kho 1013000–1013119 vào phát triển sau khi phát hiện hai xe cháy.
5. [Kiểm tra lối về](experiments/north_launch_p5ac.py) khi nhận việc và khi đang đi. Dự phòng ba nhịp nhường đường ở hàng 0–3 cho việc phía tây, cách cửa từ 19 ô, ở hàng không lớn hơn hàng lửa ban đầu và lửa cách mép bắc tối đa 7 ô. Tái sử dụng kết quả nếu hình học loại trừ ảnh hưởng. Phiên bản kiểm tra rộng gây sự cố ở kho 923114. Trình phát dùng đúng phiên bản lịch sử cho từng sự cố. Chính sách chạy thử chỉ đọc trạng thái mô phỏng.
6. [Đánh giá](experiments/publish_launch_p5ac.py) trên 1023000–1023119 sau khi kiểm tra tách nhóm. Lấy mẫu lại 5.000 lần theo kho, luôn ghép hai chế độ. Dashboard trình bày chín nhóm có phần chồng lặp, không cộng số ca giữa các nhóm.

Chạy từ gốc dự án. Bước quy hoạch tuyến tính cần SciPy. Có thể bỏ qua bước huấn luyện nếu dùng ba tệp trọng số đã lưu. Để dựng lại dashboard với các bảng phát triển đã lưu, chỉ cần hai bước xuất bản và tạo báo cáo.

```bash
python -m experiments.launch_frontier_p5ac
python -m experiments.launch_bundle_p5ac
python -m experiments.train_launch_p5ac
python -m experiments.run_launch_p5ac
python -m experiments.check_launch_p5ac
python -m experiments.select_launch_p5ac
python -c "from experiments.publish_launch_p5ac import pilot; pilot()"
python -m experiments.north_launch_p5ac --broad
python -m experiments.north_launch_p5ac
python -m experiments.publish_launch_p5ac
python -m experiments.report_p5ac
python -m pytest -q -p no:cacheprovider
```

<a id="recovery-5ac"></a>
## 5AC.21 · Mở tuyến, khóa đơn thu hồi và dự phòng lửa chặn cửa

1. Từ trọng số 5AC.20, [đánh giá lại](src/planners/rl_dqn/passage_recovery.py) đơn bị loại. Ước lượng bước đi T(d) = ⌈2d/3⌉. Kiểm tra từng ô trên đường đi và tính ngược thời hạn về qua các đường ngắn theo lớp BFS. Ở cửa, cân nhắc xác suất rỗng và giá trị ghép sau khi trừ chi phí. Khi đang về, xét giá trị đơn mới cộng 35% phần ghép trừ 64% chi phí tăng thêm. Vẫn dùng bộ lọc chuyển việc theo lợi ích ròng.
2. Trên 2.280 kho đã biết, [siết hạn qua lối bắc và đông](experiments/limit_recovery_p5ac.py), giảm từ 14 xuống 2 xe cháy. [Giữ phân công cũ](experiments/select_recovery_p5ac.py) cho 252 ca chỉ lấy có đơn xa hàng 0–4 cần dự phòng năm nhịp. Chọn từ dữ liệu đã chạy theo hình học đầu ca, không dùng kết quả để chọn bản cho từng kho.
3. Ở 1033000–1033119, một xe mắc kẹt sau khi chậm ở làn bắc. [Giữ 5AC.20](experiments/detour_recovery_p5ac.py) cho ca chỉ lấy nếu mép đông cách lửa tối đa 6 ô và có việc phía tây ở hàng 0–4, cách cửa 19–33 bước.
4. Ở 1043000–1043239, cả hai bản 5AC mất xe ở ba ca. Khi lửa cách mép bắc tối đa 7 ô và mép đông tối đa 8 ô, [khóa ngay đơn bị thu hồi](experiments/lock_recovery_p5ac.py) trong cùng nhịp và đến hết ca. Kiểm tra thêm việc nhận đơn phía tây sau khi đã đi.
5. Ở 1053000–1053239, tám xe cháy trong sáu ca. Với kệ ở hàng 0–6 cách mép đông tối đa 4 ô, [kiểm tra lại hạn đi qua lối đông](experiments/approach_recovery_p5ac.py) theo khoảng cách lửa ban đầu đến kệ gần nhất. Với nguồn lửa cách mép đông tối đa 6 ô, dự phòng ba nhịp khi phải về từ phía tây. Các nhóm phát hiện sự cố đều được giữ trong dữ liệu phát triển. Chỉ chạy lại ca thuộc phạm vi thay đổi.
6. [Đánh giá độc lập](experiments/publish_recovery_p5ac.py) trên 1063000–1063239, rồi bỏ riêng kiểm tra bổ sung ở bước 5 trên cùng 240 kho. Dashboard có 11 nhóm chồng lặp. Chỉ nhóm độc lập có đầy đủ 2.400 lượt phát lại. Trình phát sự cố sử dụng bản tương ứng từng đợt trước sửa, chính sách điều phối chỉ đọc trạng thái và hình học.

Chạy từ gốc dự án theo thứ tự dưới đây. Nếu đã có các bảng phát triển đi kèm đến bước 5, có thể bắt đầu từ lệnh xuất kết quả độc lập.

```bash
python -m experiments.passage_recovery_p5ac
python -m experiments.limit_recovery_p5ac
python -m experiments.select_recovery_p5ac
python -c "from experiments.publish_recovery_p5ac import pilot; pilot()"
python -m experiments.detour_recovery_p5ac
python -c "from experiments.publish_recovery_p5ac import review; review()"
python -m experiments.lock_recovery_p5ac
python -c "from experiments.publish_recovery_p5ac import stress; stress()"
python -m experiments.approach_recovery_p5ac
python -m experiments.publish_recovery_p5ac
python -m experiments.report_p5ac
python -m pytest -q -p no:cacheprovider
```

<a id="clearance-5ac"></a>
## 5AC.22 · Thời gian qua lối hẹp và đường vòng

- [Huấn luyện](experiments/train_clearance_p5ac.py) bắt đầu từ 5AC.20, thêm tám đầu vào mạng phân công với trọng số ban đầu bằng 0. Ba mạng cập nhật trên 512 ca 1071000–1071511. Chọn mốc 256 trên 64 kho 1072000–1072063 ở cả hai chế độ. Xếp theo tổng lỗi trước rồi tối đa hóa giao + 39 × fill − 0,77 × mana − 22 × số chuyến rỗng. Một xe cháy chưa trở về được tính vào cả cháy và dở dang trong hàm chọn.
- [Định giá](src/planners/rl_dqn/clearance_price.py) dùng vị trí xuất phát, mặt kệ, độ dài đường đi và về, thời gian nâng, tiến độ lửa, giá trị chuỗi, nguy cơ tay không và chi phí nếu giao việc cho xe khác. Dữ liệu dự báo không đọc lịch lửa tương lai.
- [Điều phối](experiments/clearance_p5ac.py) giữ các nhánh cũ cho góc hẹp và hành lang phía bắc dễ kẹt. Tất cả nhánh kiểm tra lối đông bằng thời điểm qua vùng ảnh hưởng, phân biệt hướng tiếp cận và xét cả khoảng cách lửa tới kệ hiện tại. Đây là ước lượng thực nghiệm.
- Trên đường về phía đông nam của điểm cháy, nếu một trong tám ô đầu của tuyến ngắn cách lửa tối đa hai ô, kiểm tra lối ngang sang cột cách mép đông ba ô. Chỉ đổi hướng khi còn dự phòng mana, có lối cách lửa ít nhất bốn ô, bước đầu chưa bị giữ và cảm biến bán kính ba ô không thấy người. Bỏ bước tăng tốc khi đổi hướng. Sau một lần lùi, không lùi theo quy tắc này nữa cho tới khi xe lại đi nhận hàng.
- Ba tệp `audit`, `outer` và `safe` so sánh cách chọn đường trên cùng 3.120 kho đã biết và 64 kho xác thực. Trên 240 kho 1073000–1073239, đội mất một xe sau khi fill. [Bộ lọc đơn xa](experiments/putaway_clearance_p5ac.py) xét đơn phía tây có đường về ít nhất 17 ô khi lửa cách mép bắc tối đa 6 ô. Nếu thời gian qua lối có cộng 5 nhịp nhường người vượt 3,9 lần khoảng cách tới mép bắc, xe không nhận đơn ở cửa. Tệp `north` áp dụng trên cả hành lang rộng và hẹp. Tệp `selected` chỉ áp dụng cho góc hẹp cách mép đông tối đa 8 ô. Giữ nguyên số liệu các ca không đổi luật. Đợt thứ hai trên 1083000–1083239 gặp một ca cháy khi lấy đơn 50 điểm ở 1083063. [Bộ lọc chuyến xa](experiments/deep_clearance_p5ac.py) dự phòng bốn nhịp khi xuất xe đi lấy ở phía đông nam điểm cháy, đường về ≥ 27 ô và lửa cách mép đông ≤ 9 ô. Tệp `deep` kiểm tra lại cả hai nhóm trên 3.600 kho và 64 kho xác thực. Đợt thứ ba trên 1093000–1093239 gặp xe cháy khi ghép sau fill ở 1093041. [Bộ lọc ghép muộn](experiments/north_clearance_p5ac.py) chặn nhận thêm đơn phía tây từ nhịp 5 khi xe đang ở trong kho, đơn ở hàng 0–5 và cách mép đông 12–26 ô. Tệp `delay_guard` thử với lửa cách mép bắc tối đa 7 ô. Tệp `final` áp dụng cho tối đa 5 ô. Kết quả được dùng lại khi điều kiện kích hoạt không thay đổi. Tệp `blind` chứa 240 kho 1103000–1103239, chưa dùng để huấn luyện hay chọn luật khi chốt bản thử. Bản thử mất hai xe. [Kiểm tra bổ sung](experiments/blast_clearance_p5ac.py) loại đơn fill sát vùng nổ sớm và đơn xa về phía nam khi mép đông hẹp. Tệp `blast` cho thấy áp dụng rộng gây cháy ở 1033111. Tệp `retest` chỉ kích hoạt nếu kệ dễ cháy có thể lan đến mép bắc (hàng ≤ 2). Tệp `fresh` là tên kỹ thuật dùng cho trình phát, chứa lần chạy lại chính 240 kho sau sửa. Khi đánh giá khả năng khái quát, dùng `blind` và `blind_paired`. [Xuất dữ liệu](experiments/publish_clearance_p5ac.py) đối chiếu các lượt chuyển việc, tính khoảng tin cậy bằng lấy mẫu lại theo kho và ghi trang phát lại. So sánh với 5AC.21 bao gồm cả thay đổi trọng số và cách đi đường.

Chạy từ thư mục gốc, theo thứ tự sau để tái lập các đợt thử và kiểm tra sau sửa.

```bash
python -m experiments.train_clearance_p5ac
python -c "from experiments.clearance_p5ac import audit; audit('audit'); audit('outer')"
python -m experiments.clearance_p5ac
python -c "from experiments.publish_clearance_p5ac import pilot; pilot()"
python -m experiments.putaway_clearance_p5ac
python -c "from experiments.publish_clearance_p5ac import pilot; pilot('review')"
python -m experiments.deep_clearance_p5ac
python -c "from experiments.publish_clearance_p5ac import pilot; pilot('delay')"
python -m experiments.north_clearance_p5ac
python -c "from experiments.publish_clearance_p5ac import pilot; pilot('blind')"
python -m experiments.blast_clearance_p5ac
python -m experiments.publish_clearance_p5ac
python -m experiments.report_p5ac
python -m pytest -q -p no:cacheprovider
```

<a id="rolling-5ac"></a>
## 5AC.23 · Thời gian qua lối hẹp

Giữ ba mạng đã huấn luyện của 5AC.22. [RollingReturn](src/planners/rl_dqn/rolling_return.py) lưu thời hạn từng ô trong một tick, lấy giá trị tốt nhất qua các láng giềng có khoảng cách BFS về cửa nhỏ hơn. Dự báo xét mặt lửa quan sát được và bán kính bùng của cụm hàng. Đó là ước lượng, có thể sai khi lửa lan nhanh hoặc xe phải nhường người. Mạng phân công đóng góp 0,48 lần Q vào điểm chọn đơn trước các điều chỉnh về chi phí, giá trị chuỗi, đối tác, ngưỡng rủi ro và quyền giữ đơn. Kiểm tra lợi ích ròng của 5AB vẫn lọc các chuyển giao bất lợi.

Chạy từ thư mục gốc. Bốn lệnh đầu tạo lại từng tệp kết quả riêng. Có thể chỉ chạy hai lệnh cuối với CSV đi kèm.

```powershell
python -m experiments.rolling_p5ac
python -m experiments.guard_rolling_p5ac
python -m experiments.recheck_rolling_p5ac
python -m experiments.reserve_rolling_p5ac
python -m experiments.publish_rolling_p5ac
python -m experiments.report_p5ac
```

Đối chiếu 240 kho từ mỗi mốc 1073000, 1083000, 1093000 và 1103000, mỗi kho chạy chỉ lấy và lấy kèm fill. Mỗi tệp kết quả tương ứng một phương án. Nhãn mạng chung là 5AC.23. Trường `name` trong bảng tổng hợp phân biệt `admission` (theo ô), `guard` (giới hạn chặt), `recheck` (kiểm tra lại) và `reserve` (dự phòng). Tất cả đều là kho đã biết. Phép ghép kiểm tra mã kho, chế độ, khoảng cách, số kệ bùng và số lần bùng dây chuyền. Ô trống trong CSV nghĩa là bản cũ chưa ghi chỉ số đó.

Bản dự phòng hạn chế nhận việc đi sâu sau tick 15, tăng ưu tiên fill gần và thay giá cho cụm đơn ít rủi ro. Bản kiểm tra lại đã gặp hai ca cháy cùng kho 1093216. Hai ca đó được giữ trong [kiểm thử hồi quy](tests/test_rolling_p5ac.py). [Dashboard riêng](docs/rolling.html) công bố cả phương án thất bại và không thay dữ liệu mô phỏng chính.

<a id="tour-value-5ac"></a>
## 5AC.24 · Chi phí đơn ghép và lối đông

[Đặc trưng và quy tắc](src/planners/rl_dqn/tour_value.py) · [Huấn luyện](experiments/train_tour_value_p5ac.py) · [Sau sửa](experiments/guard_tour_value_p5ac.py)

Mở rộng mạng phân công từ 276 lên 288 đầu vào, giữ Q ban đầu bằng cách khởi tạo 12 hàng mới bằng 0. Huấn luyện tiếp cả ba mạng trên kho 1111000–1111511, xác thực sau mỗi 128 lượt bằng hai chế độ trên 1112000–1112063. Chọn lần có ít sự cố nhất rồi xét giao + 44 × fill − 0,96 × mana − 9 × chuyến rỗng. Các mạng có cập nhật tham số. Trên 960 kho đã biết, 5AC.24 ghi nhận 0 phiên sạc, 5AC.24R ghi nhận 4 phiên. Dữ liệu này quá ít để kết luận riêng về hiệu quả sạc.

```powershell
python -m experiments.train_tour_value_p5ac
python -m experiments.tour_value_p5ac
python -m experiments.guard_tour_value_p5ac
python -m experiments.publish_tour_value_p5ac
python -m experiments.report_p5ac
```

Lệnh đầu huấn luyện lại các mạng. Có thể bỏ qua khi dùng trọng số trong repo. Hai lệnh cuối dựng lại bảng và báo cáo từ CSV. Mỗi ca có 3 xe, 5 người, lửa cách cửa 13–18 ô. Nhóm `pilot` gồm 240 kho từ 1103000 giữ thêm đối chứng cùng quy tắc với trọng số trước huấn luyện. Nhóm `review` gồm ba khối 240 kho từ 1073000, 1083000 và 1093000. Nhóm `dev` là hợp của hai nhóm đó. Không cộng chồng ba nhóm.

5AC.24R giữ trọng số sau huấn luyện. Khi xe đã chở hàng và nhận việc phía nam từ tick 12, kiểm tra bổ sung nếu khoảng cách BFS từ điểm phục vụ về cửa ít nhất 24 bước và ngắn hơn đường hiện tại tối đa hai bước. Ước lượng thời gian qua phía đông và kệ dễ cháy, giữ thêm ba tick cho chặng qua kệ. Bộ định giá cũng thay đổi ưu tiên fill và loại một số đơn đắt. Vì có nhiều thay đổi đồng thời, không thể quy toàn bộ chênh lệch cho riêng bộ kiểm tra lửa.

Chạy `python -m pytest -q -p no:cacheprovider tests/test_tour_value_p5ac.py` để kiểm tra khởi tạo, dữ liệu, trọng số và hai ca hồi quy 1103062, 1083120.

<a id="remaining-5ac"></a>
## 5AC.25 · Xuất xe, chuyển việc và đường về

Chạy từ thư mục gốc với ba tệp trọng số `tour_value_*.npz` và dữ liệu 5AC.24 trong repo. Mỗi lệnh ghi đè bảng kết quả tương ứng. Để chỉ dựng lại dashboard, dùng hai lệnh cuối trước phần kiểm thử.

```bash
python -m experiments.remaining_p5ac
python -m experiments.publish_remaining_p5ac
python -m experiments.north_remaining_p5ac
python -m experiments.verify_remaining_p5ac
python -m experiments.monitor_remaining_p5ac
python -m experiments.final_remaining_p5ac
python -m experiments.east_remaining_p5ac
python -c "from experiments.east_remaining_p5ac import publish; publish()"
python -m experiments.report_p5ac
python -m pytest -q -p no:cacheprovider tests/test_remaining_p5ac.py
```

| Kho | Mã nhóm | Vai trò |
| --- | --- | --- |
| 960 kho của 5AC.24 | dev | Phát triển, gồm 240 kho thăm dò và 720 kho chạy lại |
| 1113000–1113239 | fresh | Nhóm A kiểm tra 5AC.25 |
| 1123000–1123239 | blind | Nhóm B kiểm tra 5AC.25R |
| 1133000–1133239 | final | Nhóm C kiểm tra 5AC.25S |

Mỗi kho có hai chế độ. Đối chiếu cùng kho và chế độ, kiểm tra số đợt bùng, số kích hoạt dây chuyền, khoảng cách và sổ năng lượng. Khoảng 95% lấy từ 5.000 lần lấy mẫu lại theo kho trong từng khoảng cách, giữ hai chế độ và các bản cùng kho đi chung. Tệp `p5ac_remaining_intervals.csv` chỉ tính cho bản được kiểm tra độc lập của từng nhóm.

- `remaining_trip.py` điều chỉnh điểm Double-DQN theo mana đi thêm, xác suất về rỗng, giá trị hàng ghép và chi phí mà xe khác tiết kiệm được. Xe xem xét lại đơn gần hoàn tất dựa trên lửa hiện tại.
- Bản R dự phòng lối bắc và siết ngưỡng chuyến fill lẻ. Bản S giữ dự phòng này, trở về ngưỡng fill ban đầu và theo dõi tốc độ lửa tiến gần kệ. Bản T kiểm tra lối đông cả khi xe đã xuất phát.
- Bản T chỉ có đánh giá hồi quy trên 1.680 kho. Dashboard cộng các nhóm rời nhau cho những bản chạy đủ cả bốn nhóm. Phát lại B và C có toàn bộ 240 kho mỗi nhóm, kèm ca hồi quy. Phát lại T chỉ có hai ca lối đông. Trang mô phỏng chính giữ 5AC.22.

<a id="quote-5ac"></a>
## 5AC.26 · Giá nhận đơn và thời gian còn lại

- `src/planners/rl_dqn/fleet_quote.py` định giá chuyến lấy hàng, phần ghép sau fill và chi phí chờ xe đang bận. Quyết định tạm nhường không khóa đơn. Bộ lọc chuyển giao theo lợi ích ròng của 5AB vẫn xét tính hợp lệ.
- `experiments/fleet_quote_p5ac.py` dùng ba mạng đã chọn ở 5AC.24, xét lại lối về sau mỗi nhịp và chạy lại 1.680 kho. Hàm dự báo lửa chỉ dùng bản đồ kệ, vị trí lửa đã quan sát và vị trí hiện tại. Mô hình không đọc mã kho để chọn hành động.
- `experiments/publish_quote_p5ac.py` kiểm tra tập D tách biệt, chạy năm phương án trên cùng 240 kho và ghép lại từng cặp. Để tái lập từ thư mục gốc với các trọng số và dữ liệu đối chứng có sẵn, chạy lần lượt các lệnh dưới đây.

```powershell
python -m experiments.fleet_quote_p5ac
python -m experiments.publish_quote_p5ac
python -m experiments.deadline_quote_p5ac
python -m experiments.report_p5ac
python -m pytest -q -p no:cacheprovider
```

`results/p5ac_quote_dev.csv` chứa 3.360 lượt 5AC.26. Các mốc dùng lại số liệu cùng mã kho từ đợt 25. `results/p5ac_quote_independent.csv` chứa 2.400 lượt độc lập. `docs/quote-data.js` phục vụ dashboard và `docs/quote-runs.js` lưu phát lại cả nhóm D. Tài liệu PDF cần Playwright và Chrome. Các khoảng 95% lấy mẫu lại 5.000 lần theo kho trong từng khoảng cách, bảo toàn hai chế độ và tất cả các phương án.

Bước `deadline_quote_p5ac` lưu riêng 3.840 lượt sau sửa và dữ liệu phát lại kho 1143102. Tệp `p5ac_quote_revised.csv` có hai nhóm lồng nhau. Nhóm `review` là phần D của `retest`, không cộng hai nhóm.

<a id="timed-5ac"></a>
## 5AC.27 · Kiểm tra thời gian quay về

[TimedRoute và TimedPrice](src/planners/rl_dqn/timed_route.py) kế thừa 5AC.26R, dùng ba mạng đã lưu của 5AC.24. [FleetQuote](src/planners/rl_dqn/fleet_quote.py) so chi phí với phương án để xe khác tiếp nhận sau khi nâng xong. Xe có thể nhận thêm việc nếu còn chỗ, đủ mana và có đường về. Mỗi ô trên đường ngắn nhất có một thời hạn ước tính từ lửa hiện tại và cụm kệ. Xe có thể chờ trước khi đi vòng, trừ lúc đang thoát hiểm. Quy tắc mở rộng chỉ bật cho 5AC.27.

Chạy từ thư mục gốc của repo với môi trường kiểm thử của dự án. Bước tạo PDF cần Playwright và Chrome.

```powershell
python -m experiments.timed_route_p5ac
python -m experiments.publish_timed_p5ac
python -m experiments.rapid_front_p5ac
python -m pytest -q -p no:cacheprovider
python -m experiments.report_p5ac
```

Lệnh đầu tạo 3.840 kết quả trên kho đã biết. Lệnh thứ hai chạy 5O, 5S, 5AB, 5AC.26R và 5AC.27 trên nhóm E từ 1153000 đến 1153239, độc lập với mẫu huấn luyện, chọn trọng số và phát triển. Kho có khoảng cách 13 + (mã kho mod 6) ô. Bộ điều khiển không dùng mã kho để ra quyết định. Mỗi kho chạy cả hai chế độ. Khoảng 95% lấy mẫu lại theo kho trong từng khoảng cách.

Dữ liệu nằm trong `results/p5ac_timed_*.csv`. Mở [dashboard](docs/rolling.html?stage=27) để đổi mẫu và xem số liệu. [Phát lại](docs/cadence.html?version=27) dùng `docs/timed-runs.js`. [Kiểm thử](tests/test_timed_route_p5ac.py) so từng bản ghi với bảng tổng hợp và kiểm tra bước tăng tốc trên đường đi.

Bước thứ ba chạy lại cả 2.160 kho sau khi xem sự cố nhóm E. [Shield](experiments/rapid_front_p5ac.py) kiểm tra mức thu hẹp ở lối bắc và lối đông, các kệ cách cửa tối đa chín ô và số ô đang cháy. Dữ liệu 5AC.27R ghi trong `p5ac_timed_retest.csv` và `p5ac_timed_revised.csv`. Bốn kho gặp sự cố có bản phát lại trước và sau sửa tại [5AC.27R](docs/cadence.html?version=27r).

<a id="relay-5ac"></a>

## 5AC.28 · Định giá lại đơn dự kiến

[RelayGuard và RelayPrice](src/planners/rl_dqn/relay_quote.py) dùng lại ba mạng 5AC.24 và cơ chế ghép đơn 5AC.27. Bộ kiểm tra lửa thay cho lớp Shield của 5AC.27R xét tốc độ lan đã quan sát, phần nâng còn lại và kệ gần cửa. Từ nhịp 0 đến 5 trong chế độ chỉ lấy, xe ở cửa có thể xét đơn dự kiến của đồng đội. Đơn đang được thực hiện vẫn bị khóa. Nếu có đơn chưa giữ chỗ được chấm cao hơn chờ, xe ưu tiên đơn đó. Ở chế độ lấy và fill, xe so chi phí với đồng đội sắp hoàn thành lượt nâng trước khi đi vòng.

Từ thư mục gốc, với dữ liệu các bản trước đã lưu trong repo, chạy lần lượt các lệnh dưới đây. Lệnh cuối cần Chrome và Playwright.

```powershell
python -m experiments.relay_quote_p5ac
python -m experiments.publish_relay_p5ac
python -m experiments.chain_crossing_p5ac
python -m pytest -q -p no:cacheprovider
python -m experiments.report_p5ac
```

[Chạy lại](experiments/relay_quote_p5ac.py) trên 2.160 kho đã biết rồi [kiểm tra độc lập](experiments/publish_relay_p5ac.py) trên nhóm F từ 1163000 đến 1163239. Mỗi kho chạy hai chế độ, mỗi chế độ có ba xe, năm người và lửa dây chuyền. Giữ cả ca lỗi. So với 5O, 5S, 5AB và 5AC.27R theo từng kho. Dữ liệu nằm trong `results/p5ac_relay_*.csv`. Trang [so sánh](docs/rolling.html?stage=28) đọc `docs/relay-data.js`. Trang [phát lại](docs/cadence.html?version=28) đọc `docs/relay-runs.js`. [Kiểm thử](tests/test_relay_quote_p5ac.py) đối chiếu dữ liệu theo khoảng cách, số lượt chuyển đơn, kết quả từng xe và ô trung gian khi tăng tốc.

Lệnh thứ ba tạo [5AC.28R](experiments/chain_crossing_p5ac.py) sau khi xem nhóm F. Dashboard đọc `relay-revision.js` cho ba mẫu chạy lại gồm 2.160 kho ban đầu, 240 kho F và tổng 2.400 kho. Dữ liệu tổng cộng chỉ đếm mỗi cặp kho và chế độ một lần. [Mô phỏng sự cố](docs/cadence.html?version=28r) dùng `relay-incident.js`. Đây là dữ liệu chạy lại, tách khỏi phép thử độc lập của 5AC.28.
