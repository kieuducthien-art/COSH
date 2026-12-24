# Nghiệm thu COSH202 · 24/12/2026

**Cập nhật sau xác nhận** · [R07 v3, R08, R09 và R10](../study/README.md) đã hoàn tất đánh giá mô phỏng. Giữ B1 và học tại chỗ. [R12](../study/pilot_review.md) chưa chạy thực địa. [Phân tích 72 đối chiếu sự cố](R10-stress.md).

Kiểm tra KDTPJ ghi đủ bốn cổng, 212 tệp đối chiếu trong image, 83 kiểm thử trên Linux và 29 kiểm thử bổ sung trên Windows có phần trùng. Bộ 83 kiểm thử mục tiêu chạy riêng trên Windows cũng đạt. Đối soát độc lập thống kê, số pallet, chi phí theo đơn vị mô phỏng và nhóm khách. Kiểm báo cáo HTML có ba đường 60 điểm cùng 20 liên kết. Kiểm quyền Discord ngoại tuyến đúng ba ID đã chỉ định. Chưa kết nối bot thật.

## Lịch sử trước v3

**R06 đạt trong Twin ba xe. R07 còn mở ở thời điểm này.** Không chuyển mốc ứng viên, không bật FL cá nhân hóa và không thay đổi điều khiển thiết bị. [Giao thức từng vòng](../RESEARCH_LOOP.md) · [So từng cặp](../R07.html) · [Phản ví dụ 71003](R07-71003.md)

| Phép kiểm trên bản làm việc | Kết quả |
|---|---|
| Windows, toàn bộ tests | 865 đạt trong 1.119,96 giây. Ruff đạt trên các mô-đun và kiểm thử điều phối đã thay đổi. git diff --check đạt |
| Khớp sổ | R02 phí 124 và tổng đã ghi 127,936. Hai nhánh R03 đều hoàn tất hai pallet trong ca sự cố, tổng 8,736. Không sự cố 7,872 |
| Tái lập R03, R04, R05 và R06 | Bốn lượt review_core khớp dữ liệu tham chiếu. Kiểm tra 23 tệp bằng chứng và hai tóm tắt R07 |
| DRY và khởi động lại | Sáu việc, tổng 96,2352, không phạt. Canary phiên bản 1, promote phiên bản 2, nạp lại phiên bản 2. Không dùng làm ước lượng tiết kiệm |
| Dòng sự kiện mô phỏng 8 giây | Nhận quyết định, từ chối 4 snapshot cũ và 1 kết quả hết hạn hoặc mất kết nối. Không có worker_error. Chưa hết cửa sổ nghiệm thu |
| KDTPJ | Syntax, Security, Architecture và Tests đạt. Kiểm 170 tệp trong image. Docker 70 kiểm thử, thêm 8 kiểm tra bot ngoại tuyến và 23 kiểm tra đội xe trên Windows. Các bộ này chồng lắp với tests, không cộng gộp |
| Obsidian | 26 tệp, 19 hồ sơ, liên kết hợp lệ. Mục tiếp tục R07 |
| Cổng nghiên cứu | --require-done R06 trả 0, --require-done R07 trả 2. Giữ B1. Kết quả âm được lưu trong [biên bản R07](../evidence/R07/decision.md) |

**Rà soát độc lập sau sửa.** Một lượt kiểm quyền đặt lại chuyến, dự báo hao mòn và cách ly khóa case. Một lượt kiểm hai nguyên nhân khóa VNA, giới hạn cửa sổ dự báo và đối soát A–B khi xe C đã hoàn tất. Cả hai chấp nhận sửa kỹ thuật. Lượt thứ hai đối chiếu số liệu ghép cặp và giữ OPEN về kinh tế. Đây là rà soát mã và bằng chứng bằng agent, không phải chứng nhận tại kho.

**Giới hạn.** Khi chạy đồng thời với bộ kiểm thử khác đã gặp một lần hết ngân sách bộ giải trong lượt truy vết bổ sung. Chưa xác nhận độ trễ thực địa. Snyk dùng kiểm tra và chính sách ngoại tuyến. Không xác nhận Discord trực tuyến. Phiên không được phép truy xuất AgentCairn. Bàn giao bằng backlog và vault. HTML đã được đối chiếu số dòng và liên kết bằng mã, chưa kiểm tra hiển thị trong trình duyệt.

**Tái lập cục bộ** từ gốc repo

```powershell
python -B -m pytest -p no:cacheprovider -q tests --disable-warnings --tb=short
python -X utf8 -B -m src.orchestration.loop --require-done R06
python -X utf8 -B -m experiments.study.check
```
