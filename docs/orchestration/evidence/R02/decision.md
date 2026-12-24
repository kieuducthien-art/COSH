# R02 · Sổ pallet và hợp đồng

Mô phỏng COSH, Python 3.14.6. Đầu vào [input.jsonl](input.jsonl) và kết quả [ledger.jsonl](ledger.jsonl). Mốc là cùng bộ lập lịch R00/R01, đồng hồ 50 ms và biểu phí mô phỏng. Hồi quy 54 kiểm thử gồm 5 ca sổ pallet.

```powershell
python -B -m src.orchestration --trace docs/orchestration/evidence/R02/input.jsonl --seconds 12 --output ledger-new.jsonl
python -B -m pytest -p no:cacheprovider -q tests/test_shipment_ledger.py tests/test_orchestration.py tests/test_orchestration_cases.py tests/test_orchestration_stream.py tests/test_fleet.py tests/test_fleet_quote_p5ac.py
```

Khai báo contract trước đơn. required ánh xạ mã đơn sang pallet duy nhất. Đơn gắn hợp đồng chỉ tới staging khi kết thúc chuyến xe nâng. Cần sự kiện loaded từ Bridge xác nhận chất hàng. Hạn chốt theo cutoff bất biến, tính cả xác nhận tại đúng mốc. ETA mới chỉ cập nhật với version lớn hơn. Lấy thời điểm xác nhận từ đồng hồ tiếp nhận, không hồi tố.

| Ca | Bằng chứng | Quyết định |
|---|---|---|
| S1 | P1 tới staging 6 s, xác nhận 7 s, ETA mới 40 s, chốt 10 s | 2 pallet thiếu × 12 = 24 |
| S2 | Thiếu cả 3, chốt 11 s | 1 phí cố định 100 |
| Cũ | Ca mặc định 37 đơn, chi phí 230,61816. DRY 6 đơn, 96,2352 và canary → promote | Giữ mốc cũ, 0 vi phạm ghi nhận |

Tổng phí S1 và S2 bằng 124, cộng di chuyển 3,936. Sổ không cộng thêm phạt trễ từng đơn hợp đồng. Hàng chưa xác nhận không tính đã giao. Chưa xử lý chuyển chuyến hoặc bù quyền. Vòng kế tiếp R03 truy từ sự cố tới xe, khóa, pallet và dock. Không có lệnh thiết bị.
