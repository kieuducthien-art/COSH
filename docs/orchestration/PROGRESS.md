# Biên bản chạy thử hai tầng COSH

## Đối chứng mới · 24/12/2026

[Điều phối hàng đợi và FL](../research/README.md) đã chạy đủ 30 seed mới và 10 seed chuyển giao. Thắng mốc thời gian cũ trên 30/30 seed. Cổng nghiên cứu giữ HOLD vì tăng tồn từng cặp và bất lợi ở kho đích. Không mở huấn luyện tiếp hay điều khiển thiết bị. [Đối soát](../research/receipt.json).

## Xác nhận v3 và đánh giá mở rộng · 24/12/2026

[R07 v3 và R08–R10](study/README.md) đã kiểm chứng trong mô phỏng. Giữ B1 và học tại chỗ. [Báo cáo 51.840 lượt](study/index.html) · [R12 chờ dữ liệu thực địa](study/pilot_review.md).

360 cặp giữ ngoài. B3 giảm 0,047% và không đạt ngưỡng thăng cấp. Mô phỏng tài nguyên 30 seed, 60 vòng. Chuyển giao R09 giữ ngoài từng kho, 10 seed và 80 vòng. Không triển khai.

[Nghiệm thu mới](analysis/CHECKPOINT.md) · [Tác động theo mức sự cố](analysis/R10-stress.md). Kiểm quyền Discord bằng dữ liệu thử ngoại tuyến. Chưa nối bot thật.

## Chốt lõi và mở kiểm chứng kinh tế · 24/12/2026

[R03](evidence/R03/decision.md) truy vết ảnh hưởng, [R04](evidence/R04/decision.md) lọc phương án, [R05](evidence/R05/decision.md) so tổn thất, [R06](evidence/R06/decision.md) giao dịch có đối soát. [R07](evidence/R07/decision.md) giữ B1 sau hai giao thức độc lập. Đây là mốc trước v3. [Lệnh tái lập và điều kiện dừng](RESEARCH_LOOP.md).

## KDTPJ · 24/12/2026

Đã tách Docker và vault. Kết quả kiểm tra gắn với bản làm việc tại thời điểm chạy.

Nhật ký 900 giây gồm 5.646 sự kiện đúng thứ tự, 5.400 heartbeat, 37 đơn và 37 lần hoàn thành. Policy Gate ghi 0 vi phạm, 0 việc tồn, chi phí 230,61816 và phần phạt SLA 0,75 theo đơn vị mô phỏng. Quyền Discord đạt trên fixture. Kết nối thật, quyền hook của Codex, thử nghiệm mô hình Mesa và dữ liệu hiện trường vẫn chưa được xác nhận.

## Lượt thử ban đầu

[Ca mẫu tương tác](demo.html) · [Cách chạy lại và giới hạn](README.md)

Kiểm tra cục bộ trên Python 3.14.6, cryptography 49.0.0. Kết quả áp dụng cho mô hình đồ thị rút gọn và bộ tín hiệu tổng hợp của `src/orchestration/__main__.py`.

| Kiểm tra | Kết quả quan sát |
|---|---|
| Ca tăng tốc 900 giây | 5.646 sự kiện đánh số liên tục, 5.400 heartbeat, 37/37 đơn hoàn tất, 0 vi phạm ghi nhận |
| Giao việc | 40 lượt giao, 2 lần nhường đường và 1 lần thu hồi do đơn gấp |
| Kinh tế | 230,618 đơn vị tổng chi phí, bao gồm 0,75 phạt trễ |
| FL hai kho | Hệ số cục bộ 1,90, trung bình 1,42, cá nhân hóa 1,78. Sai số tuyệt đối trung bình trên 9 mẫu giảm từ 0,984 xuống 0,23616 |
| Shadow | Thử theta 0,165, SLA 1,10 và hệ số lạnh 1,54. Cùng chi phí 230,618 nên không mở canary. Nhật ký ghi `decision=gain` cho trường hợp chưa vượt ngưỡng lợi ích |
| Stress | Với A+B hoặc A+C hỏng, còn 33 đơn và phạt dự phóng 12.592,5. Với B+C hỏng, còn 16 đơn và phạt dự phóng 6.000. Bridge nhận cảnh báo dự phòng |
| Phát lại 1.800 giây | Hai cửa sổ kiểm toán, 10.800 heartbeat, cùng chi phí và số giao như ca gốc. Cửa sổ thứ hai không có thêm đơn |
| Chạy theo đồng hồ thực 14 giây | 84 heartbeat. Hai lần nhường đường. Xe C giao P2 ở giây 12 trong lúc mất mạng |
| Kiểm thử mã | 20 kiểm thử điều phối và 23 kiểm thử đội xe cũ đều đạt. Kiểm tra Ruff đạt trên các tệp triển khai và kiểm thử mới khi chạy |
| Giao diện | Chrome qua Playwright ở 390 và 1.360 px. Đủ 3 xe, 3 kịch bản stress, chuyển được từ mất mạng sang pallet lệch và hỏng xe, không tràn ngang |

```powershell
python -B -m pytest -p no:cacheprovider -q tests/test_orchestration.py tests/test_orchestration_stream.py tests/test_fleet.py tests/test_fleet_quote_p5ac.py
```

Nhánh chấp nhận canary, chặn cập nhật quá biên, phủ quyết FL, giữ lệnh đang thực hiện, từ chối kết quả cũ, thăng cấp và hoàn tác được kiểm thử với tình huống dựng riêng. Ca mẫu giữ cấu hình gốc. Các kiểm tra trên không xác nhận thời hạn đáp ứng cứng, độ tin cậy 24/7 hoặc an toàn thiết bị thực.
