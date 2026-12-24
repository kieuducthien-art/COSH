# COSH202 • Khởi động từng kho và roadmap cho orchestration loop

[R07 v3 và R08–R10](study/README.md) đã kiểm chứng trong mô phỏng. Giữ B1 và học tại chỗ. [Báo cáo 51.840 lượt](study/index.html) · [R12 chờ dữ liệu thực địa](study/pilot_review.md). [Vòng nghiên cứu](RESEARCH_LOOP.md) · [Điểm chốt R06](evidence/R06/decision.md) · [Đối chứng R07](evidence/R07/decision.md). Xem [bằng chứng sổ pallet R02](evidence/R02/decision.md). Chưa nối thiết bị. [Hàng đợi JSON](case_backlog.json) dành cho người hoặc agent triển khai từng hạng mục. Supervisor chạy điều phối nghiệp vụ, không tự sửa mã từ hàng đợi này.

## Chạy ngay trong mô phỏng

Mở PowerShell ở thư mục COSH202, dùng môi trường Python đã cài phụ thuộc của [loop hai tầng](README.md). Mỗi lần tạo thư mục mới cho thử nghiệm độc lập. Thư mục nằm dưới đường dẫn tạm của người dùng.

```powershell
Set-Location .\modern-warehouse-robot-pathfinding
$run = Join-Path $env:TEMP ("cosh-case-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $run
python -B -m src.orchestration --case sme-ecom-brown --site dry --case-db "$run/state.sqlite3" --trace docs/orchestration/dry-canary.jsonl --seconds 1800 --output "$run/first.jsonl"
Get-Content "$run/first.jsonl" | ForEach-Object { ConvertFrom-Json $_ } | Where-Object topic -eq audit | Select-Object t,action,version,@{n='reason';e={$_.result.decision}},@{n='base';e={$_.result.base.cost}},@{n='trial';e={$_.result.shadow.cost}}
```

Để tiếp tục học, giữ cùng tệp SQLite, mã kho, mã case và loại nguồn. Dùng **ca tiếp theo có dữ liệu mới** và tên nhật ký mới. Mẫu sau nhận một đường dẫn trace JSONL như định dạng của README. Trường t được tính từ đầu phiên mới, theo ms và chia hết cho 50. Đặt thời lượng phù hợp với dữ liệu thực của ca.

```powershell
$trace = Read-Host "Đường dẫn tệp trace của ca mới"
python -B -m src.orchestration --case sme-ecom-brown --site dry --case-db "$run/state.sqlite3" --trace "$trace" --seconds 1800 --output "$run/next.jsonl"
```

- Muốn giữ qua nhiều ngày, chọn đường dẫn SQLite bền vững từ lần đầu. Mỗi khóa gồm phiên bản schema, nguồn demo/trace/live, site, profile, nhánh định giá và cờ đường vòng. Dùng một tiến trình ghi cho mỗi khóa. Đổi profile, đổi nguồn hoặc đổi mã kho tạo bộ nhớ riêng. Nếu layout thay lớn, tạo mã kho phiên bản mới để kiểm tra lại.
- Không truyền cả hai cờ --case và --site để dùng loop gốc. Với --live đây vẫn là mô phỏng nhận JSONL theo đồng hồ thực. Không dùng log của demo làm bằng chứng vận hành thực. Không cấp lại cùng trace cho đánh giá độc lập. Chương trình không tự phát hiện trace trùng.
- Khi khởi động lại chỉ phục hồi cấu hình đã duyệt, số phiên bản và bộ thống kê. Trạng thái xe, khóa, đơn dở, FL đang tính và canary chưa xong không được nối tiếp. Không dùng thao tác này để khôi phục quyền điều khiển thiết bị. Cơ sở dữ liệu phải nằm ở vị trí tin cậy.
- Mã case có ba phần. Quy mô sme hoặc large, ngành cold/fmcg/ecom/jit, mặt bằng brown hoặc green. Ví dụ large-cold-green, sme-jit-brown. 16 tổ hợp chỉ đặt giả thuyết ban đầu cho **cùng mô phỏng 3 xe**. Chúng chưa thay đồ thị, thông lượng, luật nhiệt, FEFO hay ràng buộc sản xuất.

## Điều chỉnh tương đối

Giữ nguyên Policy() khi bắt đầu kho mới. Mỗi hệ số r nhân với tham số gốc, không nhân dồn vào chính sách đã học. Chỉ đưa vào shadow trước khi cho phép thử. Các con số là giả định có thể bác bỏ, chưa phải mức tối ưu.

| Chiều | Hệ số ban đầu so với gốc |
|---|---|
| Cold | wear ×1,09 và cold ×1,08 |
| FMCG | sla ×1,05 |
| E-commerce | sla ×1,09 và theta ×0,96 |
| JIT | sla ×1,10 và theta ×0,94 |
| SME / Large | SME cộng 0,01 vào hệ số wear. Large cộng 0,04 vào hệ số congestion |
| Brownfield / Greenfield | Brownfield cộng 0,06 vào hệ số congestion. Greenfield giữ phần này |

Ví dụ sme-ecom-brown bắt đầu với đề xuất theta 0,144, wear 1,01, sla 1,09, cold 1,4 và congestion 1,06. Đây là giá dùng khi đấu giá. Hàm tính chi phí thực hiện giữ nguyên để không tự tạo ra thành tích bằng cách đổi đơn giá chấm điểm.

Sau cửa sổ đủ ít nhất ba việc hoàn tất và phát lại đúng, học từng tín hiệu riêng. Gọi n là số quan sát mới, chặn ở 100. W bằng 24 cộng số quan sát tích lũy có chặn ở 100. Hệ số kế tiếp bằng **r + n/(W+n) × (mục tiêu − r)**. Mục tiêu được chặn trong khoảng 0,75–1,25. Khi thiếu dữ liệu của một trường thì giữ trường đó. Trọng số quá khứ có giới hạn để kho vẫn có thể thích ứng khi nhu cầu đổi.

| Tham số | Mục tiêu tương đối | Nguồn |
|---|---|---|
| sla | 1 + tỷ lệ đơn độc lập trễ hoặc chuyến đóng thiếu | complete.late và settled.reason |
| wear | 1 + tỷ lệ việc hoàn tất còn pin dưới 25 đơn vị | complete.battery |
| cold | Trung bình energy/base của đơn COLD chia 1,4 | complete.energy và complete.base |
| theta | 1 + số preempt hoặc recovery / lượt giao − 0,10 | cancel, award |
| congestion | 1 + số nhường / lượt giao | yield, award |

Đây là quy tắc hiệu chỉnh từ tín hiệu quan sát, không ước lượng nhân quả. Đơn tồn chưa vào mẫu trễ của bộ học, nên phải kiểm soát tồn và chi phí toàn cửa sổ ở bước duyệt. Trong chế độ case, hệ số học thay phần đề xuất trọng số của critic. Vẫn giữ ticket, phủ quyết FL và chỉ báo dự phòng. FL có thể đề xuất cold nếu kết quả đã có trước cửa sổ đánh giá. Khi chưa có ba đơn lạnh hoàn tất, không thử thay cold. FL hiện chỉ hiệu chỉnh năng lượng lạnh trên dữ liệu mô phỏng.

## Một chu kỳ vận hành

| Nhịp | Thành phần thực thi | Quyền hạn |
|---|---|---|
| 50 ms | Edge và bộ bảo vệ bên trong Twin | Kiểm tra sự cố và chuyển động. Không đọc SQLite, không tự đổi ngưỡng an toàn |
| 500 ms | Heartbeat và watchdog | Ghi quan sát và xử lý chờ |
| 2 giây hoặc sự kiện | Dispatcher và Zone | Dùng bộ giá đã duyệt. Khi có canary chỉ một lối nhận giá thử |
| 10 phút hoặc cập nhật đầu vào | Bridge | Xác định áp lực hạn chót, lịch dock, điện và dự phòng |
| 15 phút | Critic, replay, stress, PolicyGate | So trên cùng đầu vào, kiểm tra cả ba cặp xe hỏng. Ghi trạng thái theo kho ở luồng nền |
| 8 giờ hoặc cuối phiên mô phỏng | FL worker | Học nền, không chặn lệnh xe. Chế độ phát lại đợi kết quả để có thể tái lập |

1. Chụp trạng thái đầu cửa sổ. Dùng thống kê từ trước cửa sổ để đề xuất, lưu quan sát mới cho lần sau. Từ chối học nếu phát lại không khớp hoặc có vi phạm. Cửa sổ thiếu việc không tăng bộ đếm học.
2. Giới hạn mỗi bước ±10% so với bộ đang dùng và toàn khoảng ±25% so với gốc. Không chỉnh phanh, tải, khóa, quyền sạc hay ngưỡng dự trữ vật lý.
3. Shadow phải giảm **hơn 3%** chi phí, đủ mẫu, không tăng phạt SLA hoặc tồn, không giảm số hoàn tất ở ca chính, không có vi phạm và đạt stress. Nếu FL làm tăng lỗi kiểm định thì veto. Trong log, decision=gain có nghĩa chưa đạt ngưỡng lợi ích.
4. Nếu đổi cold thì thử tại COLD. Còn lại chọn lối có nhiều việc hoàn tất nhất. Chỉ đếm đơn được giao với bộ thử và hoàn tất trong cửa sổ canary. Cần ít nhất ba việc, chi phí, SLA và tồn không xấu đi. Kiểm lại toàn bộ chính sách trên cửa sổ kế tiếp, gồm stress và ngưỡng hơn 3%. Không đạt thì rollback. Nếu không có quyết định sau hai cửa sổ, Supervisor thu hồi bản thử.
5. Chỉ promote mới đổi bộ chính thức. Mọi lần lưu dùng twin.policy, không lưu twin.trial làm chính sách chính thức. Đọc case_start, audit.action, audit.result, worker_error, incomplete_window và timeout_rollback trong JSONL. Khi checkpoint lỗi, kiểm tra trạng thái trước khi chạy tiếp. Không dùng kết quả của cửa sổ lỗi để công bố hiệu quả.

## Giao việc cho loop phát triển

Đọc mục sẵn sàng từ JSON ở thư mục gốc của repo. Chạy lệnh sau để xem đúng một hạng mục ưu tiên.

```powershell
python -X utf8 -B -m src.orchestration.loop --require-done R06
```

**Prompt dùng lại cho từng vòng**

> Đọc docs/orchestration/case_backlog.json và CASE_ROADMAP.md. Tiếp tục mục doing nếu có, nếu chưa có thì chọn mục bắt buộc đầu tiên ở todo có đủ phụ thuộc done. Đánh dấu doing. Chỉ sửa phần thuộc mục đó, giữ hồi quy R00/R01. Tạo fixture, chạy kiểm thử, so với baseline cùng đầu vào. Lưu bằng chứng dưới docs/orchestration/evidence/<ID>/ hoặc đường dẫn kết quả cục bộ phù hợp, ghi phiên bản, đầu vào, số liệu, giới hạn và lý do quyết định. Chỉ chuyển done khi đạt acceptance và điền evidence. Nếu thiếu dữ liệu thì ghi blocked, nêu điều kiện bỏ chặn và chuyển sang mục độc lập. Nếu giả thuyết bị bác bỏ, giữ chính sách cũ, ghi kết quả âm. Không tự hạ ngưỡng. Không sửa lớp bảo vệ hoặc gửi lệnh xe thật. Cuối vòng ghi ID tiếp theo và việc còn tồn. R09 và R11 chỉ chạy khi có dữ liệu phù hợp.

## Roadmap chi tiết

### R00 · Mốc hồi quy

**Phụ trách** Meta. **Phụ thuộc** không có.

- **Đầu vào** tests/test_orchestration*.py, docs/orchestration/dry-canary.jsonl.
- **Công việc** Khóa lịch, đơn vị ms, phí mô phỏng và seed. Chạy luồng cũ, luồng DRY hai cửa sổ và kiểm thử thiếu mẫu.
- **Bằng chứng** `baseline.json`.
- **Nghiệm thu** Luồng mặc định giữ kết quả. DRY đi từ canary đến promote với 3 việc, rollback với 2. Không có vi phạm.

### R01 · Khởi tạo và nhớ theo kho

**Phụ trách** Meta + Dispatcher. **Phụ thuộc** R00.

- **Đầu vào** cases.py, service.py, case DB riêng.
- **Công việc** Khởi tạo 16 hồ sơ. Dùng bộ mặc định cho phiên mới, lưu tín hiệu tương đối sau replay và chỉ phục hồi policy đã duyệt.
- **Bằng chứng** `case_start + audit JSONL`.
- **Nghiệm thu** Thử khởi động lại, khác site, nguồn và profile. Chặn dữ liệu sai và tách canary chưa duyệt.

### R02 · Sổ pallet và hợp đồng

**Phụ trách** L3 Bridge. **Phụ thuộc** R01.

- **Đầu vào** Ánh xạ order → pallet → shipment → dock, biểu phí và giờ xác nhận.
- **Công việc** Thêm mã chuyến, pallet bắt buộc, thời hạn, giờ chất xong, cho phép nhận thiếu, phiên bản ETA. Phân biệt đến staging với đã giao. Lưu đúng một khoản trên mỗi nguyên nhân.
- **Bằng chứng** `ledger.jsonl + tests/test_shipment_ledger.py`.
- **Nghiệm thu** Ba pallet cùng chuyến bị thiếu chỉ chịu một phí cố định. Nhận thiếu đúng biểu phí. Đổi ETA không tự đổi hạn. Đơn cũ thiếu trường giữ kết quả cũ.

### R03 · Đồ thị ảnh hưởng sự cố

**Phụ trách** L1 Edge + Zone + Bridge. **Phụ thuộc** R02.

- **Đầu vào** Nhật ký xe, lối, pallet, cửa và sổ R02.
- **Công việc** Ánh xạ interrupt tới incident_id, cờ an toàn độc lập và phạm vi L0–L3. Truy vết xe → khóa → đơn → chuyến → dock. Phát lại hỏng xe, khóa VNA, xe người lái, pallet lệch và đơn gấp.
- **Bằng chứng** `incidents.jsonl + tests/test_impact.py`.
- **Nghiệm thu** Không nhân đôi sự cố cùng nguồn. Hỏng xe đang có tải không cấp pallet lần hai. Cờ bảo vệ vẫn dừng ở L0. Không dời lịch L3 nếu chưa xác nhận.

### R04 · Lập phương án phục hồi

**Phụ trách** L2 Dispatcher + Zone. **Phụ thuộc** R03.

- **Đầu vào** Snapshot, quyền đặt chỗ, danh sách ảnh hưởng, hạn chót tính toán.
- **Công việc** Giữ phần đã cam kết. Sinh chờ, đi vòng nếu đồ thị cho phép, đổi xe, đổi đồng thời hai xe, dời đơn khi được phép. Loại phương án bất khả thi trước khi định giá.
- **Bằng chứng** `options.jsonl + tests/test_recovery_options.py`.
- **Nghiệm thu** Không có đường thay thế thì không có phương án đi vòng. Tôn trọng khóa, tải, pin, hàng đang giữ. Tập rỗng có xử lý an toàn.

### R05 · Định giá theo chuyến

**Phụ trách** L2 + Economic Critic. **Phụ thuộc** R04.

- **Đầu vào** R02, R04 và mẫu thời gian quan sát tại t.
- **Công việc** Dùng cùng cú sốc ngoại sinh cho mọi phương án. Tính lại tắc do quyết định. Ghi Δ phạt, Δ điện/mòn, Δ đổi việc, Δ tồn cuối và chi phí lan sang khách khác.
- **Bằng chứng** `decision.jsonl + tests/test_marginal_loss.py`.
- **Nghiệm thu** Tái hiện bộ ví dụ 0,85 / 0,65 / 0,73 / 3,10 triệu giả định trong hồ sơ nghiên cứu. Loại đường vòng thì đổi xe. A chắc chắn lỡ thì chờ. Không cộng trùng phạt.

### R06 · Cam kết và hoàn tác

**Phụ trách** L2 + L3 + Health Critic. **Phụ thuộc** R05.

- **Đầu vào** Quyết định đề xuất, phiên bản snapshot, ACK từ xe và Bridge.
- **Công việc** Giữ chỗ mới, xác nhận hủy trước khi chuyển quyền. Dùng số phiên bản, thời hạn, chống lặp, ngưỡng đổi lệnh và kế hoạch bù đơn dời.
- **Bằng chứng** `commit_log.jsonl + tests/test_commit.py`.
- **Nghiệm thu** Thử ACK mất, trễ, lặp, mất LAN, mất WAN và trạng thái đổi khi đang giải. Một chủ cho mỗi pallet. Không tự giải phóng vùng chưa rõ.

### R07 · Kiểm chứng lõi tại kho đầu

**Phụ trách** Meta + Counterfactual Critic. **Phụ thuộc** R06.

- **Đầu vào** Ca bình thường và sự cố cùng seed, hợp đồng và ngân sách tính.
- **Công việc** So theo pallet với theo chuyến trên cùng thông tin. Tách tập phát triển và ngày/layout giữ ngoài. Chạy 3 xe trước, mở 5–15 sau R10. Ghi chi phí/ca, tồn, OTIF theo khách, p99, đuôi 5%.
- **Bằng chứng** `paired.csv + decision.md`.
- **Nghiệm thu** Không vi phạm, không chuyển tồn, không phá sàn dịch vụ. Chỉ tuyên bố lợi ích nếu cận dưới 95% của tiết kiệm ghép cặp > 0. Nếu chưa đủ thì báo inconclusive và giữ mốc.

### R08 · Hiệu chỉnh dự báo tại kho

**Phụ trách** L4 Local + Health Critic. **Phụ thuộc** R07.

- **Đầu vào** Dữ liệu trước quyết định, thời gian thực hiện và các việc bị hủy.
- **Công việc** Học phần dư log thời gian thực/cơ sở, tách xác suất chờ và độ dài chờ. Thêm phát hiện lệch phân phối, lưu phiên bản và bằng chứng tại 0/1/5/20 ca. Không học nhãn tương lai.
- **Bằng chứng** `local_model.json + calibration.csv`.
- **Nghiệm thu** So với dự báo vật lý. Đo độ phủ p90, Brier lỡ chuyến, tổng chi phí và từng nhóm khách. Tắt mô hình khi ngoài miền hỗ trợ hoặc bất lợi.

### R09 · FL cá nhân hóa có điều kiện (tùy chọn)

**Phụ trách** L4 + Transfer Critic. **Phụ thuộc** R08.

- **Đầu vào** Kho nguồn tương thích, cho phép chia sẻ cập nhật. Nếu thiếu, thử miền tổng hợp và gắn nhãn mô phỏng..
- **Công việc** Tách encoder chung và hiệu chỉnh riêng. Giữ ngoài toàn kho. So local, mô phỏng tinh chỉnh, FedAvg và FL cá nhân hóa. Đo 20 ca đầu, giờ triển khai, lưu lượng và kho tệ nhất.
- **Bằng chứng** `transfer.csv + commissioning.md`.
- **Nghiệm thu** Veto chuyển giao âm. Không xuất log thô. Đạt lợi ích sau chi phí quản trị và truyền, nếu không giữ local. Không suy rộng bảo mật từ mô phỏng.

### R10 · Quy mô và ngành

**Phụ trách** Zone + L2 + Bridge. **Phụ thuộc** R07.

- **Đầu vào** Một layout neo, lịch sự kiện và trần thời gian xử lý đã chốt.
- **Công việc** Tham số hóa số xe, vị trí, thiết bị và năng lực tài nguyên. Thay tìm kiếm tổ hợp và stress mọi cặp trước khi tăng quy mô. Kiểm tra 5, 15, 50, 100, 200 xe. Bổ sung FEFO, nhiệt, JIT riêng.
- **Bằng chứng** `scale.csv + case_coverage.json`.
- **Nghiệm thu** Mỗi tổ hợp ghi supported / unsupported kèm bằng chứng. Báo p99, hàng đợi và hành vi timeout. Không suy rộng khi chỉ đổi nhãn case.

### R11 · Diffusion tùy chọn (tùy chọn)

**Phụ trách** L4 + Counterfactual Critic. **Phụ thuộc** R08.

- **Đầu vào** Chuỗi ETA, nhu cầu và chiếm lối có tương quan.
- **Công việc** So lấy mẫu theo khối, mô hình tương quan đơn giản và diffusion có điều kiện. Cùng số mẫu và ngân sách. Loại mẫu cũ khi sự cố đổi.
- **Bằng chứng** `scenario_ablation.csv`.
- **Nghiệm thu** Chỉ dùng nếu giảm tổn thất ngoài mẫu và không làm xấu p99. Nếu không, giữ lấy mẫu theo khối. Không chặn vòng xe.

### R12 · Chạy song song và quyết định mở rộng

**Phụ trách** Meta + chủ kho. **Phụ thuộc** R08, R10.

- **Đầu vào** Sổ giá hiệu chuẩn, luồng kho chỉ đọc, trạng thái R09/R11 nếu có.
- **Công việc** So phương án mới với vận hành hiện hữu ở chế độ chỉ đề xuất. Ghi sai lệch, thời gian người xử lý, chi phí tránh được, chính sách và phương án quay về.
- **Bằng chứng** `pilot_review.md`.
- **Nghiệm thu** Chỉ kết luận cho quy mô đã đo. Tách tiền thật khỏi điểm mô phỏng. Mọi kết nối điều khiển xe thực cần quy trình xác minh tại cơ sở riêng.

## Biên bản R00 và R01

Môi trường Python 3.14.6. Ruff check đạt. Chạy 49 kiểm thử thành công, gồm 6 ca mới trong [test_orchestration_cases.py](../../tests/test_orchestration_cases.py).

```powershell
python -B -m pytest -q -p no:cacheprovider tests/test_orchestration.py tests/test_orchestration_cases.py tests/test_orchestration_stream.py tests/test_fleet.py tests/test_fleet_quote_p5ac.py
```

| Kiểm tra | Quan sát | Kết luận |
|---|---|---|
| Demo cùng SME E-commerce Brownfield hai lần | 37 việc mỗi lượt, chi phí 230,61816, SLA 0,75, 0 vi phạm. Hai lần decision=gain. Số cửa sổ học 1 → 2 | Học thống kê dù giữ policy gốc |
| [DRY](dry-canary.jsonl) với giá điện mô phỏng tăng từ 5,3 lên 9 | Hai cửa sổ có cùng mẫu giá, mã đơn khác nhau. Replay mốc 59,04 và phương án thử 37,1952 mỗi cửa sổ. Ba việc thử được xác nhận | canary rồi promote. Chi phí quan sát hai cửa sổ là 96,2352. Không có phạt trễ và vi phạm ghi nhận |
| Khởi động lại với cùng site, case, trace và DB trên 900 giây đầu | Phiên bản 2, ba đơn, chi phí 37,1952. Hệ số học SLA từ 1,08 sang 1,072, trọng số SLA đã duyệt vẫn 1,09 | Bộ nhớ và policy được tách biệt |
| Cửa sổ xác nhận chỉ có hai đơn DRY | Kiểm thử tự động nhận rollback | Không đủ bằng chứng để đổi cấu hình |
| Mã kho, loại nguồn hoặc profile khác | Mở bộ nhớ riêng, bắt đầu từ Policy() | Không trộn dữ liệu |

Đây là các phép thử kỹ thuật có chủ đích. Ca DRY dùng lịch giá thiết kế để kiểm tra cổng duyệt. Lặp lại cùng mẫu chỉ để thử lưu và nạp. Không dùng chênh lệch này dự báo mức tiết kiệm thực tế hoặc tuyên bố đã học chiến lược tối ưu. Đơn vị là chi phí mô phỏng. Xem [thiết kế và ma trận thử nghiệm](study/README.md).
