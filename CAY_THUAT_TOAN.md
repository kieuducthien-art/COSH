# Cây thuật toán COSH · Từ tìm đường trên lưới đến điều phối ba xe

**Câu hỏi xuyên suốt** — Xe có thể lấy thêm một món và vẫn kịp mang hàng về cửa không? Để trả lời, COSH phải ghép ba quyết định. Bộ tìm đường chọn lối đi, bộ chọn việc quyết định có ghé kệ, còn bộ điều phối quyết định xe nào đi và khi nào phải quay về.

[Đồ thị](#do-thi) · [Kho và chín bẫy](#kho) · [Một chuyến](#mot-chuyen) · [Đội xe](#doi-xe) · [5G đến 5AC](#toi-uu) · [Theo dõi một ca mô phỏng](#vi-du) · [Đọc kết quả](#ket-qua)

```text
COSH
├── 1. Đi từ ô đầu tới ô đích
│   ├── Nguyên mẫu     DFS · BFS · UCS · GBFS · A*
│   ├── Tối ưu tĩnh    DFS có hướng · BFS hai chiều · Weighted A* · IDA*
│   └── Tầng 1         Lưới · Manhattan · hàng đợi ưu tiên · bảng khoảng cách
├── 2. Lấy đúng hàng trong kho đang thay đổi
│   ├── Tầng 2         Tồn kho · giỏ · Pick/Fill · người · lửa
│   └── Tầng 3         Kệ ba tầng · chín bẫy
│       ├── Trước đi   Duyệt tổ hợp điểm dừng · kiểm tra đường về
│       ├── Đang đi    BFS theo thời gian · D* Lite · đổi ngăn
│       └── Tại kệ     Ngắt nâng · cập nhật tồn · chọn lấy tiếp hay về
├── 3. Chọn việc cho một xe
│   ├── Tầng 4         Gần nhất · Utility · Double-DQN
│   ├── 4B             Đổi bộ dẫn đường dưới cùng mạng Q
│   ├── 4C             Học lại với D* Lite · kiểm tra nguy cơ mất lối về
│   └── Tầng 5         So bảy chính sách trên cùng kịch bản một chuyến
└── 4. Điều phối nhiều chuyến
    ├── 5B             Giữ ngăn · phân xử từng bước đi
    ├── 5C → 5F        Phân công → giới hạn xe → sạc → học phối hợp
    ├── 5G → 5J        Ngân sách chuyến → giao thực → gom hàng → cân bằng fill
    ├── 5K → 5M        Hai lối về → dự phòng pin → phối hợp ba xe
    ├── 5N → 5O        Phí xoay → giữ hành lang về khi lửa gần cửa
    ├── 5P             Năm người đi bộ → cảm biến 3 ô → đổi đường trong 5 tick
    ├── 5Q             Gom đơn gần nhau → kiểm tra lối hẹp → lấy thêm trên đường về
    ├── 5R             Ước lượng thời gian qua làn → thử mặt kệ khác → kiểm tra lại đường về
    ├── 5S             Ghép tối đa hai điểm lấy tiếp theo → báo đồng đội → xét lại từng điểm
    ├── 5T             Định giá chuỗi → so các lối về cùng độ dài → kiểm tra từng bước
    ├── 5U             Tính phí xoay trong ba ô → tắt khi có lửa → trừ mana thực
    ├── 5V             Dự báo lúc lửa tới → kiểm tra đường về → ghép đơn
    ├── 5W             Xét lại việc ngắn → kiểm tra pin và lối thoát → làm tiếp hoặc về
    ├── 5X             Chấm việc đầu và phần ghép → nhận đơn → kiểm tra lúc về cửa
    ├── 5Y             Dự báo xác suất → so các phương án phân công → kiểm tra sai số
    ├── 5Z             Dự báo chuỗi → cân đối ba xe → kiểm tra thứ tự trong chuyến
    ├── 5AA            Định giá từng phần → chuyển việc → xác nhận giao tại cửa
    ├── 5AB            Chuyển việc khi lợi ích ròng dương
    └── 5AC            Xuất xe khi kệ có thể bùng cháy dây chuyền
```

Cây trên nhóm theo bài toán. Các nhánh sau có thể dùng lại nhiều nhánh trước. Ví dụ, 5O vừa dùng mạng Q để chấm việc, vừa tính đường trên lưới, vừa dùng luật tránh va chạm. Xem [kiến trúc thư mục](ARCHITECTURE.md) để tìm nơi đặt mã và [nhật ký](NHAT_KY.md) để tra lịch sử.

<a id="do-thi"></a>
## 1. Từ bản đồ đầu tiên đến đường đi ngắn nhất

Lịch sử Git bắt đầu phần tìm đường bằng [bản đồ 10 × 10](https://github.com/kieuducthien-art/COSH/commit/e8685e3), rồi thêm [BFS và DFS](https://github.com/kieuducthien-art/COSH/commit/09bfd94), sau đó là [UCS, GBFS và A*](https://github.com/kieuducthien-art/COSH/commit/63917b2). Mục tiêu ban đầu là tìm được đường và đo số ô phải xét trên cùng bản đồ.

Hai notebook lưu trữ gọi các thử nghiệm đầu là *Stage 1* và *Stage 2*. Trong bộ notebook hiện hành, **tầng 2 đã chuyển sang trạng thái kho**. Vì vậy, khi tra một thuật toán cũ, hãy bắt đầu từ [Static_graph](notebooks/archive/Static_graph.ipynb) và [Optimized_graph](notebooks/archive/Optimized_graph.ipynb).

```text
Một ô đi được là một đỉnh, một bước ngang hoặc dọc là một cạnh
├── Chưa dùng ước lượng tới đích
│   ├── DFS   lấy ô vào sau cùng, đi sâu rồi quay lui
│   ├── BFS   lấy ô vào trước, mở lần lượt từng lớp khoảng cách
│   └── UCS   lấy ô có chi phí đã đi g nhỏ nhất
└── Dùng ước lượng tới đích h
    ├── GBFS  ưu tiên h nhỏ nhất
    └── A*    ưu tiên f = g + h nhỏ nhất
```

Với ô hiện tại `(r, c)` và đích `(R, C)`, Manhattan cho `h = |r − R| + |c − C|`. Từ (2, 3) tới (5, 7), xe cần ít nhất 7 bước. Nếu bị kệ chắn, đường thật có thể dài hơn. GBFS vẫn dễ đi vào hốc có vẻ gần đích. A* cộng cả phần đường đã trả nên có thể ưu tiên một nhánh vòng ngắn hơn.

| Nhánh | Lý do dùng | Điểm cần lưu ý |
|---|---|---|
| [DFS, BFS, UCS](src/planners/uninformed.py) | DFS tìm một đường khả thi. BFS làm mốc kiểm tra số bước. UCS ưu tiên chi phí tích lũy. | Mã UCS cộng 1 mỗi cạnh nên cho cùng độ dài tối ưu với BFS. DFS phụ thuộc thứ tự xét ô. |
| [GBFS và A*](src/planners/informed.py) | Hướng tìm kiếm về đích. Với lưới bốn hướng, giá bước bằng 1, Manhattan là cận dưới nhất quán. | GBFS có thể trả đường dài hơn. A* ở đây tối ưu số bước, chưa tính hướng quay. |
| [DFS có hướng và BFS hai chiều](notebooks/archive/Optimized_graph.ipynb) | DFS xếp ô kề theo khoảng cách tới đích. BFS mở từ hai đầu và nối tại điểm gặp. | DFS vẫn có thể chọn nhánh cụt. BFS hai chiều cần lưu cả hai miền đã duyệt. |
| [Weighted A* và IDA*](notebooks/archive/Optimized_graph.ipynb) | Weighted A* dùng `g + w × h`, mặc định `w = 2`. IDA* duyệt sâu với ngưỡng `f` tăng dần. | Tăng trọng số có thể mất đường ngắn nhất. IDA* tiết kiệm bộ nhớ nhưng có thể mở lại đỉnh. |

### Ba cách cải tiến A* trong mã Python

```text
astar
├── astar_pruning      DFS lấy đường dài B bước → bỏ nhánh có g + h ≥ B
├── astar_tiebreaking  cùng f → ưu tiên h nhỏ hơn, tức đã đi xa hơn
└── astar_lookup       thay Manhattan bằng khoảng cách chính xác trên sàn tĩnh
```

- **Cắt nhánh** hữu ích khi DFS sớm tìm được đường khá ngắn. Nếu DFS đi vòng xa, cận trên lỏng và chi phí chạy DFS vẫn phải trả.
- **Phá hòa** đổi thứ tự mở đỉnh. Có thể giảm số đỉnh mở dù độ dài đường giữ nguyên.
- **Tra bảng** dùng [DistanceLookup](src/core/apsp_lookup.py) chạy Dijkstra trên đồ thị không trọng số theo lô 32 nguồn. Với `V` ô đi được, bảng dùng bộ nhớ bậc `V²`, tra một khoảng cách mất thời gian hằng số. Khi lửa chặn đường, bảng cũ vẫn giúp ước lượng nhưng cần kiểm tra lại lối đi.

[Thí nghiệm tĩnh](experiments/run_p2_traps_opt.py) dùng bẫy chữ U, hành lang và sàn mở trên lưới 10 hàng × 15 cột. [Notebook tầng 1](notebooks/01_core.ipynb) đối chiếu BFS với bảng tra trên hai kho 60 × 30 và 120 × 60. Kích thước kho viết theo **rộng × cao**, còn [tọa độ trong mã](src/core/graph.py) theo **hàng, cột**, bắt đầu từ 0.

<a id="kho"></a>
## 2. Từ ô đích đến ngăn hàng có thể phục vụ

```text
Kho
├── Mặt sàn (hàng, cột)       xe di chuyển trên đây
├── Ngăn (hàng, cột, z)       SKU, số lượng, trạng thái, tick cập nhật
│   ├── Pick                  chuyển từ ngăn vào giỏ
│   ├── Fill                  chuyển từ giỏ nhập lên ngăn
│   └── Drop                  bàn giao hàng xuất tại cửa
└── Tác nhân thay đổi theo tick
    ├── Người                 có thể chặn lối tạm thời
    ├── Stockout              ngăn vẫn tồn tại nhưng hết món cần lấy
    └── Lửa                   có thể phá tồn và cắt đường về
```

**Tầng 2** dùng [bộ nhớ tồn kho](src/warehouse/memory_map.py) và [giao dịch kệ–giỏ](src/warehouse/pipelines.py). Nếu hai xe cùng thấy còn một món, thao tác lấy phải kiểm lại tồn tại thời điểm ghi. Xe đến sau không thể lấy lại món đã chuyển sang giỏ xe trước. [Notebook 02](notebooks/02_warehouse_state.ipynb) minh họa đơn A×2 và B×1.

**Tầng 3** thêm [kệ ba tầng](src/warehouse/racks_3d.py). Xe chọn một ô đứng thao tác cạnh ngăn. Mỗi lần Pick hoặc Fill mất `tick cơ sở của thao tác × z × số lượng`. Ở cột có lối xuyên, tầng 1 dành cho xe đi qua, tầng 2 và 3 vẫn chứa hàng. Khi chân cột cháy, mọi ngăn phía trên bị ảnh hưởng. Với chi phí cơ sở 1, một món ở tầng 3 cần 3 tick. Vì vậy một ngăn gần hơn 1 bước nhưng nâng lâu hơn 2 tick có thể làm chuyến chậm hơn, ngay cả khi đường về dài bằng nhau.

[Lửa](src/warehouse/fire_dynamics.py) lan đồng bộ. Chỉ các ô đã cháy đầu tick được phát tán trong tick đó. BFS đa nguồn từ các ô cháy tính số cạnh có thể lan tới một ô. Lối vào cửa có thể bị cắt dù bản thân cửa được bảo vệ.

### Chín bẫy theo thời điểm ra quyết định

```text
Một lần phục vụ
├── Trước khi đi
│   ├── 1. Chọn A gần nhất    → xét cả cụm A, B, C và chặng về
│   ├── 2. Tồn đã cũ          → đọc lại SKU, trạng thái và số lượng
│   └── 3. Lối thoát sắp mất  → cộng cả thời gian nâng vào lịch đi và về
├── Trên đường
│   ├── 4. Gặp người đối đầu  → tìm lúc né vào hốc, chờ rồi đi tiếp
│   ├── 5. Cháy nút cổ chai   → cập nhật ô chặn và sửa tuyến từ vị trí hiện tại
│   └── 6. Hết hàng           → tìm ngăn cùng SKU còn hàng và còn đường tới
└── Khi nâng hoặc vừa lấy
    ├── 7. Nguy hiểm khi nâng → hủy trước khi chuyển hàng, chọn ô né
    ├── 8. Lệch số tồn        → ghi giao dịch để lần đọc tiếp theo thấy ngay
    └── 9. Tham lấy thêm      → so giá trị giao nếu về ngay với đi thêm một chặng
```

- [Trước khi đi](src/handlers/pre_movement.py) — `plan_trip` duyệt đệ quy các thứ tự lấy và mặt kệ trong giới hạn giỏ. So sánh theo khóa `(−số món, tổng tick)`. Trên kho nhỏ của bẫy 1, cùng lấy đủ ba món, chọn cụm mất 65 tick so với 67 tick khi chọn gần nhất. Số tổ hợp tăng nhanh theo sức chứa.
- [Trên đường](src/handlers/in_transit.py) — Khi biết quỹ đạo người trong bài thử, BFS dùng trạng thái `(ô, tick)` và cho phép đứng chờ. Nó loại cả trùng ô lẫn đổi chỗ trực diện. Với lối bị cháy, [D* Lite](src/planners/incremental.py) giữ chi phí về đích `g(u)` và ước tính một bước `rhs(u) = min(1 + g(v))` qua các ô kề hợp lệ, với `rhs(đích) = 0`. Khi một ô đóng hoặc mở, thuật toán cập nhật vùng bị ảnh hưởng và xử lý các đỉnh có `g ≠ rhs`. Đổi đích sẽ khởi tạo bộ dẫn đường cho chặng mới.
- [Tại kệ](src/handlers/post_movement.py) — `after_pick` so giá trị hàng trừ chi phí thời gian cho hai lựa chọn. Chỉ lấy thêm khi còn lối thoát và điểm cao hơn về ngay. Nếu chưa tìm được lối về, hàm trả `hold`. [Môi trường](src/simulation/env_warehouse.py) quản lý đồng hồ và thời điểm chuyển hàng.

[Xem đủ chín bẫy](notebooks/03_kho_3d_va_9_bay.ipynb) · [Mã dựng tình huống](experiments/run_p3_dynamic_kho.py) · [Kiểm thử](tests/test_traps_3_phases.py)

<a id="mot-chuyen"></a>
## 3. Một chuyến · Tách việc chọn đích khỏi việc đi tới đích

[Bộ ghép chính sách](src/planners/trip.py) giúp trả lời hai câu hỏi độc lập. `rank` xếp hạng các việc hợp lệ. `navigator` tạo bộ dẫn đường tới ô đứng phục vụ. Cùng một mạng chọn đích có thể đi với hai bộ dẫn đường khác nhau.

```text
Tầng 4 → 4B → 4C → bộ so sánh tầng 5
├── Chọn ngăn có bước đi + thời gian nâng nhỏ nhất
│   ├── A*            tính lại đường với các ô đang bị chặn
│   └── D* Lite       sửa đường trong cùng chặng
├── Chọn bằng công thức
│   └── Utility       chấm theo giá trị, độ dư thời gian, lửa → A*
└── Chọn bằng giá trị Q học được
    ├── Double-DQN    huấn luyện với A* → đi bằng A*
    ├── DQN + D*      giữ trọng số trên → đi bằng D* Lite               [4B]
    └── DQN 4C        huấn luyện trực tiếp với D* Lite → đi bằng D* Lite
        └── 4C + Guard   kiểm tra phương án đi, nâng, trở về trước khi nhận
```

[Kịch bản một chuyến](src/simulation/env_warehouse_fire.py) dùng một seed để tạo 20 món, một người tuần tra, một lần hết hàng và một đám cháy. Sáu món đầu ở nhóm kệ gần cửa, một trong sáu ngăn có thể hết hàng vào tick 4–12. Thời hạn là chiều rộng kho cộng 35 tick. Khi chuyển sang ca đội xe, [shift_case](src/simulation/fleet.py) đặt lại thời hạn và có thể chuyển điểm cháy ban đầu sang góc dưới bên trái.

### Utility và Double-DQN chấm cùng một đích ra sao?

**[Utility](src/planners/utility_search.py)** cho phương án về cửa 0 điểm. Ngăn cách lửa tối đa một ô hoặc không còn thời gian dư nhận −1. Với các ngăn còn lại, gọi `d` là khoảng cách tới lửa và `s` là số tick dư sau khi tính cả đường về.

```text
hệ số an toàn = min(1, (d − 1) / 9) × min(1, s / 20)
điểm ngăn     = giá trị × hệ số an toàn / (1 + bước tới kệ + tick nâng)
```

Ví dụ cùng cách kệ 5 bước, nâng 2 tick, thời gian dư ít nhất 20 tick. Món 40 điểm cách lửa 2 ô chỉ được `40 / 9 / 8 ≈ 0,56`. Món 20 điểm cách lửa 10 ô được `20 / 8 = 2,5`. Utility ưu tiên món thứ hai.

**[Double-DQN](src/planners/rl_dqn/model.py)** học giá trị dài hạn của một hành động. [Bộ mã hóa](src/planners/rl_dqn/features.py) ghép 11 biến chung của xe và môi trường với 10 biến của từng ứng viên. Mỗi hàng đi qua mạng `21 → 48 → 1`. Khi một ngăn hết hàng, chỉ cần bỏ hàng ứng viên tương ứng.

```text
Trạng thái s và các hành động hợp lệ a
├── Ra quyết định     tính Q(s,a) cho từng ứng viên
└── Học từ một bước   lưu (s, a, phần thưởng r, ứng viên ở trạng thái s′)
    ├── Mạng online   chọn a* = argmax Q_online(s′, a)
    ├── Mạng mục tiêu định giá y = r + γ × Q_target(s′, a*)
    └── Cập nhật      kéo Q_online(s,a) về y, định kỳ đồng bộ mạng mục tiêu
```

Khi không còn hành động tiếp theo, `y = r`. [Vòng huấn luyện một chuyến](src/planners/rl_dqn/trainer.py) thỉnh thoảng chọn ngẫu nhiên để khám phá, lưu các chuyển trạng thái và lấy mẫu lại theo lô. Sau mỗi 50 lần cập nhật, mạng mục tiêu nhận bản sao trọng số của mạng online. Hai mạng trong Double-DQN tách khâu chọn và định giá. Từ 5F còn có **ba bài toán học riêng** cho số xe, phân công và sạc. Mỗi bài toán dùng cơ chế Double-DQN trên.

### Vì sao phải làm 4B rồi 4C?

| Cặp thực nghiệm | Giữ nguyên và thay đổi | Quan sát trên 100 ca mỗi chính sách |
|---|---|---|
| [4B](results/p4_hybrid.csv) | Giữ mạng chọn đích, đổi A* sang D* Lite. | Số đỉnh mở trung bình giảm 1.702,53 → 171,35. Điểm ròng giảm 26,87 → 22,27. |
| [4C](experiments/train_p4c.py) | Học lại từ các chặng thực hiện bằng D* Lite. Thử thêm [Guard](src/planners/return_guard.py) với cùng trọng số 4C. | Trong [bộ so sánh](results/p5_suite.csv), thêm Guard làm số ca giao thành công tăng 65 → 87 và số ca cháy giảm 17 → 8. |

Guard dựng thử hai tuyến bằng A* trên ảnh chụp hiện tại, chèn các tick nâng rồi tìm biên nhỏ nhất giữa hạn ca và nguy cơ cháy. Với [cấu hình tầng 4](configs/p4_warehouse_fire.yaml), biên lửa tại ô dự kiến chiếm ở tick tương đối `t` là `khoảng cách tới lửa / (2 × 0,06) − t − 2`. Nếu không đạt và đã có hàng, xe có thể về ngay. Nếu giỏ rỗng và không có lựa chọn đạt, mã vẫn có thể giữ đề xuất Q ban đầu. Biên này là dự báo.

**Tầng 5** dùng [vòng chạy ghép cặp](src/simulation/runner.py) để cho bảy chính sách gặp cùng ngoại cảnh, mỗi lượt có xe và kho khởi tạo lại. Đây là 700 lượt của 100 kịch bản. Số đỉnh mở đo công tìm kiếm. Khi tính chi phí kiểm tra của Guard, cần xem thêm cột `guard_nodes`.

[Notebook 04](notebooks/04_so_sanh_3d.ipynb) · [04B](notebooks/04b_dqn_dstar_lite.ipynb) · [04C](notebooks/04c_duong_ve.ipynb) · [05](notebooks/05_dieu_phoi.ipynb)

<a id="doi-xe"></a>
## 4. Từ nhiều chuyến đến ba mạng điều phối

```text
5B · Một hoặc ba xe cùng hoạt động trong kho
├── Giữ ngăn hàng      xe nào được quyền lấy món này?
├── Giữ ô ở tick tới   xe nào được bước vào ô này?
└── Ba quyết định học dần qua các phiên bản
    ├── 5C · assignment   mỗi xe nên nhận việc nào?        29 đầu vào
    ├── 5D · capacity     nên cho bao nhiêu xe làm việc?    22 đầu vào
    ├── 5E · charge       tiếp tục hay về sạc?             20 đầu vào
    └── 5F · ghép cả ba   thêm nhiệm vụ fill cho phân công  33 đầu vào
```

### 5B · Hai xe có thể khác đích mà vẫn va nhau

Trong [fleet.py](src/simulation/fleet.py), hai xe không cùng giữ một ngăn. Tuy nhiên, đường tới hai ngăn có thể cắt nhau. Mỗi tick, `reserve_moves` thử tổ hợp bước đi theo thứ tự ưu tiên và quay lui khi xe sau hết lựa chọn. Xe đang nâng và xe đang về được ưu tiên, thời gian đã nhường cũng ảnh hưởng thứ tự.

```text
R1 đang ở A, R2 đang ở B
├── R1 → C và R2 → C   loại vì cùng chiếm C
├── R1 → B và R2 → A   loại vì đổi chỗ trực diện
└── R1 → B và R2 → C   có thể dùng nếu C trống và các điều kiện khác đều đạt
```

Xe còn phải tránh người và ô vừa bắt lửa. Phân xử từng bước giải quyết xung đột cục bộ, chưa chứng minh cả đội luôn thoát được mọi bế tắc. [Notebook 05B](notebooks/05b_doi_xe.ipynb) cho thấy xe giao xong có thể quay lại hàng chờ để nhận chuyến mới.

### 5C đến 5F · Mỗi mạng chịu trách nhiệm gì?

| Mốc | Thuật toán và dữ liệu vào | Quyết định cuối cùng |
|---|---|---|
| [5C](src/planners/rl_dqn/team.py) | Mạng phân công dùng chung thêm 8 biến về đồng đội, đích đã giữ, khoảng cách lửa, nhường đường và năng suất. | Bản Q chọn tuần tự. Bản Ghép duyệt tích các danh sách đề xuất, bỏ trùng ngăn và phạt đích quá sát nhau. Bản Linh hoạt còn giới hạn xe theo khoảng cách tới lửa. |
| [5D](src/planners/rl_dqn/dispatch.py) | Mỗi 10 tick, mạng trung tâm chấm từng giới hạn từ 0 tới số xe còn hoạt động được. Đầu vào gồm pin, giỏ, cửa, tải đội và giới hạn trước. | Nếu vượt giới hạn, ưu tiên gọi xe đang chở giá trị lớn về. Giới hạn 0 dừng nhận việc mới. Các xe vẫn cần thời gian đi về. |
| [5E](src/planners/rl_dqn/charging.py) | Ca kéo dài 360 tick. Giữ cách phân công và ngưỡng số xe của bản đối chứng 5D. Mạng sạc so hai hành động dựa trên pin, việc đang làm và hàng chờ. | [Trạm một cổng](src/simulation/station.py) phục vụ theo thứ tự đến, nạp tối đa 10 mana/tick tới 200. Sớm quá mất thời gian làm việc, muộn quá có thể hết pin trên đường về. |
| [5F](src/planners/rl_dqn/joint.py) | [Khởi tạo](experiments/train_p5f.py) từ ba mạng trước và học tiếp trong cùng ca. Xe có thể mang một [kiện nhập](src/simulation/replenishment.py), đặt lên kệ, rồi lấy hàng xuất. | Bản có dự phòng kiểm tra lại từng tick. Khi pin không vượt chi phí về cộng dự phòng, xe ngừng nhận việc hoặc được gọi về sạc. |

Ví dụ cho [ngưỡng 5C](configs/p5c_selected.json), đội ba xe có giới hạn bằng số mốc trong `[7, 13, 19]` mà khoảng cách lửa tới cửa vượt qua. Nếu lửa cách 14 ô, giới hạn là 2. Nếu lửa cách đúng 7 ô, giới hạn là 0. Các mốc này thuộc bản 5C, còn các tầng sau có hiệu chỉnh riêng.

<a id="toi-uu"></a>
## 5. Từ 5G đến 5AC · Mỗi lần sửa giải quyết điểm yếu nào?

Các số trong ngoặc là số biến **cho một ứng viên phân công**, đối chiếu từ lớp đầu tiên của các [tệp trọng số](data/checkpoints). Từ 5F tới 5P, mạng giới hạn số xe giữ 22 biến và mạng sạc giữ 20 biến. Số biến lớn hơn tự nó chưa chứng minh chính sách tốt hơn.

```text
5F · Học phối hợp (33)
├── Kiểm tra tính khả thi
│   ├── 5G (33)   đủ thời gian và pin cho một chuyến?
│   └── 5H (37)   lối đi, chỗ nâng và lối về còn đủ biên?
├── Chọn tổ hợp việc
│   ├── 5I (40)   có thể đặt kiện rồi lấy thêm những món nào?
│   └── 5J (46)   việc đặt kiện làm mất bao nhiêu giá trị lấy hàng?
├── Giữ đường về và phối hợp
│   ├── 5K (50)   có tuyến cùng độ dài nhưng xa lửa hơn?
│   ├── 5L (56)   sạc trước có còn kịp hoàn thành cả giỏ?
│   └── 5M (64)   khi nào nên tách ba xe ra các cụm kệ?
└── Kho 120 × 60, ba xe
    ├── 5N (70)   hai đường dài bằng nhau có tốn pin bằng nhau?
    ├── 5O (78)   sau lần lấy tiếp theo còn vượt được vùng lửa trước cửa?
    ├── 5P (84)   có người trong 3 ô, xe nên đi tiếp, chờ hay rẽ sang lối khác?
    ├── 5Q (92)   ghé thêm một kệ có đủ bù chi phí và còn đường về không?
    ├── 5R (100)  còn mặt kệ nào cùng đơn với đủ thời gian đi và về không?
    ├── 5S (110)  có thể làm thêm việc nào trên đường về để bớt chuyến trống?
    ├── 5T (118)  giá trị lấy thêm có đáng với chi phí và thời gian qua vùng lửa?
    ├── 5U (124)  ghép thêm một điểm có đủ thời gian giao hàng không?
    ├── 5V (132)  lửa có tới hành lang trước khi xe kịp đi qua không?
    ├── 5W (140)  có đủ thời gian để làm nốt việc ở kệ và giao hàng không?
    ├── 5X (148)  giá trị nào còn lại nếu không ghé được các kệ tiếp theo?
    ├── 5Y (156)  đơn nào có khả năng hoàn thành và còn việc cho hai xe khác?
    ├── 5Z (164)  xe có thể làm xong cả chuỗi và giao trong cùng chuyến không?
    ├── 5AA (172) việc còn lại nên giao cho xe nào nếu xe đầu phải về sớm?
    ├── 5AB (180) đổi xe có hơn giữ kế hoạch cũ sau khi trừ chi phí?
    └── 5AC (188) còn đủ thời gian về cửa nếu lửa bùng qua các kệ?
```

### 5G–5J · Chọn đúng chuyến

| Nhánh | Cách giải | Hệ quả |
|---|---|---|
| [5G · BudgetVehicle](src/planners/rl_dqn/budget.py) | Chọn mặt kệ theo tổng quãng đi và về. Lọc theo thời hạn, pin dự phòng và độ gần lửa. [Luật nhường cửa](src/simulation/dock_priority.py) xử lý xe vừa bị ép lùi vào cửa khi có xe sắp về. | Một món có Q cao vẫn có thể bị loại trước khi ghép việc. |
| [5H · FireField và bundle](src/planners/rl_dqn/delivery.py) | Cập nhật khoảng cách Manhattan tới ô cháy mới. Dựng tuyến đi, lặp vị trí nâng theo số tick rồi nối đường về. Lấy biên nhỏ nhất trên tuyến và ước tính giá trị các lần ghé tiếp. | Một kệ xa lửa vẫn có thể bị loại vì chặng về cắt qua vùng nguy hiểm. |
| [5I · tours](src/planners/rl_dqn/paired.py) | Duyệt hoán vị tối đa ba điểm lấy theo chỗ trống trong giỏ. Thử chèn một điểm fill ở đầu và kiểm tra thời gian tăng thêm với hạn từng điểm. | Chỉ giữ chỗ cho việc đầu tiên. Khi đến kệ, xe đánh giá lại vì các xe khác có thể đã lấy hàng. |
| [5J · BalancedDispatch](src/planners/rl_dqn/balanced.py) | So từng phương án fill với giỏ chỉ lấy được đánh giá tốt nhất. Đưa chênh lệch giá trị, thời lượng và pin dư vào mạng. | Một kiện fill thuận tiện có thể khiến xe bỏ lỡ cả giỏ hàng giá trị cao. Hình phạt này giúp cân nhắc hai dòng hàng. |

### 5K–5O · Giữ lối về khi đội xe hoạt động lâu hơn

- **[5K · Hai tuyến](src/planners/rl_dqn/corridor.py)** — Tìm đường từ A đến B, sau đó tìm từ B về A và đảo lại. Khi liên tục có nhiều cách đi ngắn nhất, hai thứ tự có thể cho hai lối khác nhau. So biên lửa trên cả đoạn đi và về. Hai kết quả có thể trùng nhau nên đây chỉ là hai ứng viên.
- **[5L · Dự phòng](src/planners/rl_dqn/reserve.py)** — Ước tính thời gian chờ và sạc bằng tổng số tick cần để nạp đầy các xe phía trước và chính xe đang xét. Từ thời gian còn lại, trừ thời gian sạc và chi phí cả giỏ. Kết quả ảnh hưởng cả điểm phân công lẫn điểm về sạc.
- **[5M · Ba xe](src/planners/rl_dqn/relay.py)** — Đưa khoảng cách tới đích đồng đội, độ gấp của chuyến, số kiện chờ và khả năng ghép việc vào điểm chọn. Khi lửa xa cửa, xe có thể phục vụ hàng xa sớm rồi tăng ưu tiên fill. Khi lửa lan ngang gần cửa, hạn chế việc đi sâu qua phía có nguy cơ bị chặn.
- **[5N · Phí xoay](src/planners/rl_dqn/eco.py)** — So hai đường ngắn theo hướng hiện tại và ưu tiên đường ít xoay khi đủ an toàn. [MeteredVehicle](src/simulation/steering.py) tính phí trên bước **thực hiện sau phân xử**, kể cả bước né. Bước đầu chưa có hướng. Rẽ 90° tốn thêm 0,5 mana, quay 180° thêm 1. Đứng yên giữ nguyên hướng. Chọn giữa hai đường ngắn chưa bảo đảm tìm được đường tiết kiệm pin nhất trên toàn bản đồ.
- **[5O · Lửa gần cửa](src/planners/rl_dqn/gate.py)** — Tám biến mới mô tả mức tăng diện tích cháy trong tám tick, áp lực thời gian ở cửa, cơ hội ghép fill, phí xoay và giá trị so với năng lượng hoặc thời gian dư. Bộ điều phối còn kiểm tra lối về, giới hạn việc đi sâu sau khi có hàng và thử rẽ sớm sang phía cửa. Sau hai tick nhường liên tiếp, xe đang đi làm việc thử tránh vị trí đồng đội.

### 5Y · Xác suất hoàn thành và phối hợp đội

```text
5Y
├── Học từ 5X
│   ├── Lưu 18 biến lúc nhận đơn
│   ├── Gắn nhãn lúc kết thúc chuyến
│   └── Mạng 18 → 12 → 1, chọn vòng có điểm Brier thấp nhất
├── Quyết định tại cửa
│   ├── Ước lượng xác suất làm xong việc đầu
│   ├── So các phương án dành việc cho tối đa hai xe khác
│   └── Double-DQN và luật an toàn → chọn đơn hoặc chờ
└── Kiểm tra độc lập
    ├── So xác suất dự báo với tỷ lệ thực theo nhóm
    └── Đo giao hàng, fill, mana, chuyến tay không và an toàn
```

[Mạng xác suất](src/planners/rl_dqn/completion.py) · [Điều phối](src/planners/rl_dqn/probability.py) · [Giải phẫu](GIAI_PHAU.md#tang-5y) · [Kiểm tra dự báo](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5y&subset=holdout#calibration)

### 5X · Nhận và ghép đơn

```text
Double-DQN 5X
├── Trước khi nhận
│   ├── Kiểm tra pin, lối về và thời gian chờ khi có người trong 3 ô
│   ├── Ước lượng việc đầu riêng với tối đa hai điểm lấy thêm
│   └── So giá trị còn lại trên mỗi bước đi thêm và điểm Q
├── Sau khi fill
│   ├── Còn một kiện gần cửa và điểm lấy quá tốn pin → quay về nhận kiện
│   └── Còn thời gian và chỗ trong giỏ → xét lại đơn ghép
└── Khi về cửa
    ├── Ghi nhận kiện fill tại kệ và điểm hàng thực giao
    └── So thứ tự dự kiến với nhật ký trong cùng chuyến
```

[Mã nguồn](src/planners/rl_dqn/accept.py) · [Giải phẫu 5X](GIAI_PHAU.md#tang-5x) · [Mô phỏng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5x#accept)

### 5W · Kiểm tra trước khi thu xe

```text
Double-DQN 5W
├── Từ cửa → loại chuyến đơn lẻ đi xa có biên thấp và giá trị thấp
├── Trên sàn → xét điểm dừng và hai điểm lấy tiếp
│   ├── Biên ban đầu đủ → tiếp tục đánh giá bằng mạng và luật phân công
│   └── Biên không đủ → kiểm tra lại trên lối bắc hoặc đông
│       ├── Cần quá 13 tick để làm xong hoặc thiếu pin → bỏ việc
│       ├── Thêm 2 tick chờ, lửa lan nhanh, vẫn dư ít nhất 4 tick → xét tiếp
│       └── Đường bị chặn → về cửa hoặc đổi mặt kệ nếu có thể
└── Sau ca → đếm lệnh thu và kiểm tra kiện có về cửa trong chuyến đó hay không
```

[Mã nguồn](src/planners/rl_dqn/finish.py) · [Giải phẫu 5W](GIAI_PHAU.md#tang-5w) · [Mô phỏng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5w#finish)

### 5V · Dự báo lửa chặn lối về

```text
Double-DQN 5V
├── Quan sát → so mặt lửa hiện tại với tối đa 8 tick trước
├── Dự báo → thời gian lửa tới từng ô trừ thời gian xe đi qua ô đó
│   ├── Đường đi → kiểm tra hai hướng tiếp cận và thời gian nâng
│   └── Đường về → chọn lối ngắn dư nhiều thời gian nhất ở điểm nguy hiểm
├── Phân công → chấm điểm kệ đầu và tối đa hai điểm lấy tiếp
│   └── Tính lại nếu lửa thu hẹp lối về hoặc người đi bộ chắn đường
└── Sau ca → đối chiếu dự báo với thời điểm cháy thực tế và kiểm tra va chạm
```

[Mã dự báo](src/planners/rl_dqn/passage.py) · [Giải phẫu 5V](GIAI_PHAU.md#tang-5v) · [Phát lại](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5v#passage)

### 5U · Xoay trong bán kính ba ô

```text
Double-DQN 5U
├── Phân công → tính giá trị ghép thêm trên mỗi bước → xét thời gian qua lối hẹp
├── Tìm đường → f(n) = g(n) + h(n) + t(n)
│   ├── Có lửa hoặc tắt công tắc → t(n) = 0
│   └── Bật và không lửa → cộng 0,5 mỗi góc 90° tại ô xoay cách xe ≤ 3 ô
├── Né người → dự báo năm tick → giữ ô an toàn → thực hiện bước đầu
└── Năng lượng → trừ phí theo góc thực hiện, kể cả khi t(n) = 0
```

[Điều phối](src/planners/rl_dqn/local.py) · [A*](src/planners/turns.py) · [Phân tích](GIAI_PHAU.md#tang-5u) · [Thử công tắc](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5u&scene=clear#turns)

### 5T · Chọn lối về sau khi ghép đơn
```text
Double-DQN 5T
├── 110 đầu vào của 5S và 8 đầu vào bổ sung
│   ├── Tốc độ lan, khoảng trống hai lối biên và thời gian dự phòng
│   └── Giá trị dự kiến và giá trị trên chi phí của chuỗi
├── So sánh lối về ngắn nhất qua từng ô kề
│   ├── Ưu tiên biên thời gian lớn hơn rồi xét phí xoay
│   └── Gặp người trong 3 ô → ưu tiên bộ tìm đường né người
└── Ghi lại bước thực hiện và đối chiếu với kế hoạch
```

[Mã nguồn](src/planners/rl_dqn/routes.py) · [Công thức và kết quả](GIAI_PHAU.md#tang-5t) · [Dashboard](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5t#objectives)

### 5S · Ghép đơn theo đường về
```text
Double-DQN 5S
├── Lọc nhiệm vụ đầu theo pin, sức chứa và đường thoát
├── Xét thêm 0, 1 hoặc 2 điểm lấy gần kệ đầu
│   ├── Tính đường qua lối đi bằng BFS và định giá phần đi vòng
│   └── Chấm điểm bằng mạng 110 đầu vào kết hợp luật ưu tiên
├── Đặt trước điểm đầu, báo các điểm dự kiến cho xe khác
└── Mỗi lần hoàn tất một việc
    ├── Kiểm tra lại hàng, người đi bộ, lửa, pin và chỗ trống
    └── Quyết định đi tiếp, đổi đơn hoặc về cửa
```

[Mã nguồn](src/planners/rl_dqn/bundles.py) · [Công thức và kết quả](GIAI_PHAU.md#tang-5s) · [So sánh bốn tầng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5s#objectives)

### 5R · Khi lửa tiến gần kệ
```text
Double-DQN 5R
├── Nhận biết người và giữ chỗ cho bước tiếp theo như 5Q
├── Phân công dựa trên 100 đầu vào
│   ├── Khoảng thời gian đi qua làn phía bắc và phía đông
│   └── Độ gần xe khác, chi phí xoay và cơ hội ghép đơn
└── Khi mặt kệ không còn đủ biên thời gian
    ├── Có ô khác đủ an toàn và pin → giữ đơn, đổi ô tiếp cận
    └── Không còn phương án → gọi xe về
```

[Mã nguồn](src/planners/rl_dqn/crossing.py) · [Công thức và kết quả](GIAI_PHAU.md#tang-5r) · [So sánh bốn tầng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5r#objectives)

### 5Q · Ghé kệ trên đường về
```text
Double-DQN 5P
├── Giữ cảm biến 3 ô và dự báo 5 tick
├── Mở rộng phân công từ 84 lên 92 đầu vào
│   ├── Ước lượng chi phí thêm và giá trị đơn gần kệ
│   └── Xét kệ cùng phía cửa hay bên kia mặt lửa
├── Kiểm tra thời gian qua làn phía bắc và tiếp cận cửa phía đông
└── Xét lại một lần khi về nếu xe còn chỗ và đường vòng ngắn
```

[Mã nguồn](src/planners/rl_dqn/yielding.py) · [Luật và kiểm định](GIAI_PHAU.md#tang-5q) · [Đối chiếu ba tầng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5q#objectives)

### 5P · Khi nào xe đổi bước?

```text
Năm người trên năm lối ngang
├── Phân công · Double-DQN và luật bảo vệ lối về
│   ├── Ước lượng điểm hàng trên mana và mật độ người
│   └── Kiểm tra lối vào cửa và tốc độ lửa lan
├── Dẫn đường
│   ├── BFS và quy hoạch động chọn đường ngắn ít rẽ
│   └── Người trong 3 ô → A* theo thời gian, có bước chờ
└── Đặt chỗ đồng thời → thực hiện một bước → quan sát lại
```

[Quỹ đạo](src/simulation/pedestrians.py) · [Mạng và bộ tìm đường](src/planners/rl_dqn/flow.py) · [Giải phẫu 5P](GIAI_PHAU.md#tang-5p) · [Xem bước né](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5p)

Bảng 5N → 5O ở dưới dùng mô hình một người trước đây. [Thử nghiệm 5O → 5P](results/p5p_holdout.csv) chạy lại cả hai chính sách với năm người.

### Một việc được nhận ở 5O như thế nào?

Từ [chương trình chạy 5O](experiments/run_p5o.py), theo hàm `evaluate` sang [run](experiments/train_p5o.py). Hai lớp `GateDispatch` và `GateVehicle` lần lượt xử lý quyết định toàn đội và hành vi trên từng xe.

```text
Quan sát ở tick t
├── Lửa đe dọa chặng đang chạy? → xét gọi xe về trước khi phân công
├── Đến chu kỳ 10 tick?         → chấm giới hạn số xe, áp dụng luật gần cửa
├── Xe nào sẵn sàng?
│   ├── Sinh ứng viên            → lấy, fill hoặc về cửa nếu hợp lệ
│   ├── Kiểm tra                 → thời gian, biên lửa, năng lượng và phí xoay
│   ├── Chấm                     → Q, giá trị giỏ, thời gian đi thêm, khả năng ghép
│   └── Ghép việc                → bỏ tổ hợp trùng ngăn
├── Cần sạc hoặc thu xe?         → kiểm tra lại trước khi cho di chuyển
└── Phân xử bước đi              → cập nhật pin, giỏ và tồn kho → tick t + 1
```

[Huấn luyện 5O](experiments/train_p5o.py) nạp ba mạng của 5N, sao chép 70 hàng đầu của ma trận phân công và khởi tạo tám hàng mới bằng 0. Mạng học tiếp trên 160 ca gần cửa. [Cấu hình](configs/p5o_gate.json) và [hồ sơ triển khai](experiments/tune_p5o.py) phối hợp với nhau. Ví dụ, 22 mana là phần dự phòng khi xét việc. Pin thấp nhất thực đo phải đọc từ kết quả mô phỏng.

Ba chi tiết giúp giải thích tại sao hành động thực tế đôi khi khác phương án có Q cao nhất.

1. **Số xe.** Ở chế độ lấy + fill, khi lửa còn cách cửa ít nhất 6 ô, luật triển khai cho phép tối đa ba xe. Khi khoảng cách còn ít nhất 5 ô và có xe mang kiện cách đích tối đa 4 ô, bộ điều phối có thể giữ đủ chỗ cho các xe đang làm việc. Xe vẫn phải đạt kiểm tra đường về.
2. **Chuyến nối.** Với xe đã mang hàng, gọi `ΔE` là năng lượng ước tính đi lấy thêm và về trừ số bước tĩnh về thẳng. Trong chế độ lấy + fill, ngưỡng giá trị là `0,45 × ΔE`. Nếu `ΔE = 30`, món 12 điểm bị loại vì thấp hơn 13,5. Ở chế độ chỉ lấy, hệ số là 0,30 nên món này qua được riêng phép lọc đó.
3. **Bước đi.** [Team](src/planners/rl_dqn/team.py) gán bộ dẫn đường D* Lite cho chặng. [GateVehicle](src/planners/rl_dqn/gate.py) có thể đề xuất trực tiếp bước trên tuyến ít xoay khi đủ thoáng hoặc ưu tiên rẽ sớm về phía cửa. Bộ phân xử của đội vẫn có thể đổi bước đó thành nhường đường.

<a id="vi-du"></a>
## 6. Theo một ca từ quyết định đến điểm số

[Mở 5O ở tick 20 của seed 0](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5o&mode=mixed&seed=0&tick=20&scope=case). Chọn **Đổi thuật toán** để xem cùng thời điểm ở 5N. Ca này có ba xe, lửa gần cửa và cả việc lấy lẫn fill.

```text
5O · Seed 0
├── R1
│   ├── Tick 1    đi từ (0,119) tới (0,118)     200 → 199 mana
│   ├── Tick 2    rẽ xuống (1,118)              199 → 197,5 mana
│   ├── Tick 8    đặt kiện vào (4,115,1)        +1 fill
│   ├── Tick 20   lấy món ở (11,115,1)          27 điểm còn trong giỏ
│   └── Tick 34   về cửa                        +27 điểm giao
├── R2
│   └── Tick 21   đặt kiện vào (11,111,2)       +1 fill
└── R3
    ├── Tick 18   đặt kiện vào (10,115,3)       +1 fill
    ├── Tick 27   lấy món ở (14,115,3)          21 điểm còn trong giỏ
    └── Tick 44   về cửa                        +21 điểm giao
```

| Từ [dữ liệu phát lại](docs/gate-mixed.js) | 5N | 5O |
|---|---:|---:|
| Xe bàn giao hai món | R1 mang cả hai | R1 và R3 mỗi xe một món |
| Giá trị giao / số kiện fill | 48 / 3 | 48 / 3 |
| Tổng tick hoạt động của ba xe | 112 | 114 |
| Mana do xoay | 11 | 15 |
| Tổng mana đã dùng | 123 | 129 |
| Điểm tổng | 95,7 | 95,1 |

```text
Mana đội  = tổng tick hoạt động + phí xoay
Điểm tổng = giá trị đã giao + 20 × fill − 100 × xe cháy − 0,1 × mana đội
5O        = 48 + 20 × 3 − 100 × 0 − 0,1 × 129 = 95,1
```

Ở tick 34, 5O đã giao được 27 điểm. 5N giao cả hai món ở tick 41. Đến tick 44 hai bên mới bằng nhau về giá trị giao. Trong ca này, 5O giao món đầu sớm hơn nhưng tốn thêm 6 mana. Đây là lý do cần xem cả biểu đồ theo tick lẫn bảng cuối ca.

<a id="ket-qua"></a>
## 7. Kiểm tra một kết luận bằng dữ liệu nào?

```text
Muốn đánh giá 5O
├── So với 5N cùng kịch bản     → ghép theo seed và chế độ làm việc
│   ├── 250 seed chính          → đã dùng khi điều chỉnh chính sách
│   ├── 500 seed hồi quy        → gồm các tình huống từng làm xe mất lối về
│   └── 100 seed độc lập        → đánh giá trên tình huống mới
├── Tách đóng góp của mạng     → giữ luật 5O, thay trọng số trên 30 seed
└── Giải thích một hành động   → phát lại theo tick, đối chiếu Gantt và pin
```

Mỗi seed chạy hai chế độ. Bảng ghi **chênh lệch 5O trừ 5N**, tính cả các ca không xuất xe. Cột fill là tổng số kiện tăng thêm. Giá trị giao và mana là trung bình mỗi ca trên cả hai chế độ.

| Bộ đối chiếu | Số cặp ca | Δ giao/ca | Δ fill | Δ mana/ca | Xe cháy 5N → 5O |
|---|---:|---:|---:|---:|---:|
| [Chính](results/p5o_gate.csv) | 500 | +0,184 | +8 | −0,462 | 0 → 0 |
| [Hồi quy](results/p5o_regression.csv) | 1.000 | −0,854 | +19 | −0,333 | 6 → 0 |
| [Độc lập](results/p5o_holdout.csv) | 200 | −1,305 | +5 | −2,248 | 1 → 0 |

Trên 1.700 ca 5O, không ghi nhận xe cháy hoặc cạn pin. Pin thấp nhất là 74/200. **Mức tăng giao ở bộ chính chưa lặp lại trên bộ độc lập.** Ngay trong bộ chính, ở nhóm lửa ban đầu cách cửa tối đa 12 ô, số kiện fill giảm từ 73 xuống 65. Nhóm trên 12 ô tăng từ 575 lên 591 nên tổng vẫn tăng 8 kiện.

[Thử thay trọng số](results/p5o_ablation.csv) trả lời một câu hỏi khác. Giữ luật điều phối 5O và thay ba mạng 5N bằng mạng đã học tiếp, điểm giao tăng 55,95 → 57,30 mỗi ca, fill giữ ở 84 kiện và tiêu hao tăng 0,45 mana/ca. Mức tiết kiệm của toàn hệ thống vì vậy còn phụ thuộc cách chọn chuyến và dẫn đường.

### Đi từ mã nguồn tới màn hình

```text
experiments/train_p5o.py    → học và lưu ba mạng
experiments/tune_p5o.py     → định nghĩa các cấu hình so sánh
experiments/run_p5o.py      → chạy ghép cặp, ghi CSV và dữ liệu phát lại
docs/gate-{mixed,pick}.js   → chứa ca mô phỏng và bảng tổng hợp
docs/fleet.js + gate.js     → điều khiển phát lại và bộ lọc trên GitHub Pages
```

[Kho 3D](https://kieuducthien-art.github.io/COSH/) minh họa quy trình kho. [Dashboard một chuyến](https://kieuducthien-art.github.io/COSH/simulation.html) cho xem cách tìm đường. [Dashboard đội xe](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5o#objectives) phát lại kết quả đã tính trong Python. [Notebook 05O](notebooks/05o_lua_gan_cua.ipynb) phân tích số liệu theo nhóm.

**Nhánh mở rộng** — [Federated Learning](GIAI_PHAU.md#hoc-lien-ket) mới là hướng nghiên cứu. Ý tưởng là cho từng xe học từ trải nghiệm cục bộ rồi tổng hợp cập nhật. Các phiên bản đến 5O vẫn dùng bộ điều phối chung để phân việc và xử lý tranh chấp.

### 5Z · Dự báo chuỗi và phân công ba xe

```text
5Z
├── Tại thời điểm nhận việc
│   ├── Mạng 5Y → p, khả năng xong việc đầu
│   ├── Mạng 5Z → q, khả năng xong phần ghép nếu việc đầu thành công
│   └── Xác suất cả chuỗi = p × q
├── Phân công
│   ├── Điểm giao kỳ vọng, chi phí đi thêm, điểm trùng kệ và cơ hội của đồng đội
│   └── Double-DQN → số xe, phân công 164 biến, sạc
├── Trên đường → tránh người trong bán kính ba ô, kiểm tra lửa, tính mana khi xoay
└── Khi kết thúc chuyến
    ├── Kiểm tra thứ tự từng điểm và hàng giao về cửa
    └── Đo Brier trên chuỗi nhiều việc, so 5O, 5S, 5Y và 5Z theo seed
```

[Học xác suất](src/planners/rl_dqn/sequence.py) · [Điều phối](src/planners/rl_dqn/chain.py) · [Giải phẫu](GIAI_PHAU.md#tang-5z) · [Phát lại](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5z#chain)

### 5AA · Hoàn thành từng phần và chuyển giao nhiệm vụ

```text
5AA
├── Ước lượng giá trị theo thứ tự
│   ├── 5Y → xác suất xong việc đầu
│   ├── 5Z → xác suất xong cả chuỗi
│   └── Ba việc → nội suy xác suất tới điểm thứ hai, cộng kỳ vọng từng điểm
├── Bảng việc lấy còn lại
│   ├── Điểm ghép dự kiến hoặc mục tiêu đã hủy
│   ├── Bỏ mục quá 28 tick, kệ hết hàng và việc đang thực hiện
│   └── Xe khác nhận việc qua đấu giá nếu đường về và pin cho phép
├── Double-DQN → số xe, mạng phân công 172 biến, sạc
└── Kiểm tra sau chuyến
    ├── Không hoàn thành việc đầu / hoàn thành một phần / hoàn thành hết
    └── Giao đúng kiện, đúng xe nhận và đúng chuyến, chỉ tính điểm một lần
```

[Điều phối](src/planners/rl_dqn/handoff.py) · [Giải phẫu 5AA](GIAI_PHAU.md#tang-5aa) · [Kiểm tra chuyển việc](experiments/audit_p5aa.py) · [Mô phỏng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5aa#handoff)

### 5AB · Khi nào việc đổi xe có lợi?

```text
5AB
├── Đọc bảng việc 5AA và kiểm tra đường về, lửa, người, năng lượng
├── Tính lợi ích nếu đổi xe
│   ├── Cộng giá trị kỳ vọng của phần có thể giao
│   ├── Trừ mana tăng thêm đã quy đổi và rủi ro không giao được
│   └── Trừ việc xe giao còn có thể làm và lựa chọn khác của xe nhận
├── Double-DQN → số xe, mạng phân công 180 biến, sạc
│   ├── Chỉ giữ đề nghị có lợi ích dương, kể cả khi học thăm dò
│   └── Chọn tổ hợp không trùng ngăn, cho phép về cửa
└── Hậu kiểm → đối chiếu đề nghị với kiện giao đúng chuyến
```

[Điều phối](src/planners/rl_dqn/net_handoff.py) · [Giải phẫu 5AB](GIAI_PHAU.md#tang-5ab) · [Đối chiếu 5AA](notebooks/05ab_loi_ich_rong.ipynb) · [Mô phỏng](https://kieuducthien-art.github.io/COSH/fleet.html?stage=5ab#handoff)

### 5AC · Khi lửa gần cửa, còn đủ thời gian để chuyển việc không?

```text
5AC
├── Sinh ca tại khoảng cách Manhattan 13–18
│   └── Lan một ô → kích hoạt kệ trong 1 ô → bùng trong 2 ô → xét kệ mới
├── Double-DQN từ 5AB
│   ├── Số xe → xuất hoặc giữ xe tại cửa
│   ├── Phân công (188 đầu vào) → so giá trị ròng khi chuyển việc
│   └── Sạc → xét dự trữ năng lượng
└── Thi hành
    ├── Kiểm tra đường về sát biên và vùng có thể bùng
    ├── A* về cửa với chi phí gần lửa và vùng nguy hiểm
    └── Giữ chỗ từng bước → đi 1 rồi 2 ô khi đủ điều kiện
```

[Giải phẫu](GIAI_PHAU.md#tang-5ac) · [Mã điều phối](src/planners/rl_dqn/sprint.py) · [Đồ thị](https://kieuducthien-art.github.io/COSH/tree.html#5ac) · [Báo cáo](docs/bao-cao-5ac.pdf)

### 5AC.2 · Chặng trở về có kịp không?

```text
5AC.2 · Dùng lại ba mạng Double-DQN của 5AC
├── Cửa kho → xếp hạng theo Q, giá trị dự kiến và mana tăng thêm
├── Hành lang → tính thời gian đi 1 rồi 2 ô, theo dõi biên lửa sáu nhịp
├── Kệ hàng → nhường ô cho người, xét lại đơn khi ô trống
└── Chuyển việc → giữ điều kiện lợi ích ròng dương, kiểm tra giao thực tế
```

[Thuật toán](src/planners/rl_dqn/cadence.py) · [Tái lập](ARCHITECTURE.md#nhip-5ac) · [Phát song song](https://kieuducthien-art.github.io/COSH/cadence.html)

### Nhánh 5AC.3 · Ghép theo chi phí của cả chuyến

```text
5AC.2 · Thời gian tăng tốc và chi phí từng bước
└── 5AC.3 · Chọn thứ tự ghé kệ
    ├── Cửa kho → nhường các đơn tiện đường cho xe đang chạy
    ├── Mỗi mặt kệ → thử thêm tối đa hai điểm lấy bằng tìm kiếm sâu
    ├── Xếp hạng → Q + lợi ích ròng − chi phí cơ hội của xe khác
    └── Đường về → dự báo người trong năm nhịp và kiểm tra lối thoát
```

[Xem thuật toán](src/planners/rl_dqn/packing.py) · [Phát lại](https://kieuducthien-art.github.io/COSH/cadence.html?version=3) · [Đối chiếu](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-ghep)

### Nhánh 5AC.4 · Phân công nhóm đơn không trùng nhau

```text
5AC.3 · Lợi ích một chuyến
└── 5AC.4 · Chi phí cơ hội của đội
    ├── Mặt kệ → so chi phí và khoảng cách tới lửa
    ├── Nhóm đơn → duyệt sâu các điểm lấy tiếp theo
    ├── Hai xe còn lại → cắt nhánh theo cận trên của tổng lợi ích
    ├── Double-DQN → 196 đầu vào cho phân công, học tiếp cả ba mạng
    ├── Xuất xe → tránh khởi hành sát nhau trên cùng lối
    └── Đường về → xét từng ô qua lối hẹp và cụm hàng dễ cháy
```

[Mã nguồn](src/planners/rl_dqn/groups.py) · [Đối chứng trọng số](results/p5ac_group_ablation.csv) · [Xem từng lượt](https://kieuducthien-art.github.io/COSH/charts.html#kiem-tra-nhom)
