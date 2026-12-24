# R05 · Chi phí cơ hội giữa các chuyến

**PASS kỹ thuật.** [Kết quả từng phương án](decision.jsonl) · [Ca kiểm](../../../../tests/test_marginal_loss.py). Tách hai bộ đơn vị.

| Điều kiện | Chờ | Vòng | Đổi xe | Dời B | Quyết định |
|---|---:|---:|---:|---:|---|
| Phạt A = 2, B = 3 | 0,85 | 0,65 | 0,73 | 3,10 | Vòng |
| Không có vòng | 0,85 | — | 0,73 | 3,10 | Đổi xe |
| Một pallet A chắc chắn lỡ | 2,15 | 2,25 | 2,53 | 5,04 | Chờ |

Đây là triệu đồng giả định, chấm 100 phân vị chung qua sổ hợp đồng. Phí cứu hộ chung triệt tiêu khi so hành động. Thử thêm A = 36, dời B chỉ được xét khi có quyền. Không dùng xác suất trong bảng làm dự báo cho Twin.

**Đối chứng âm.** Hai chuyến một pallet, cùng cửa và ba mẫu thời gian, mỗi nhánh 37 kế hoạch. Hai thước đo đều chọn C lấy a, A lấy b, 29,40267 đơn vị mô phỏng. Không có bằng chứng vượt trội trên ca này. Kiểm riêng phí thiếu, tồn chưa phát đơn và thời gian xếp hàng tại cửa. Các giá trị thời gian ban đầu là giả định, chưa hiệu chỉnh tại kho. Mốc chờ giữ nguyên lệnh trong cửa sổ dự báo 15 giây. Đây không phải đối chứng toàn ca R07.

Kiểm lại với đơn thứ hai có phí lớn nhưng hạn ở ngoài cửa sổ. Không thu phí sớm. Dùng trọng số dự báo đã duyệt, tách khỏi giá thật của mô phỏng. R06 phải nhận ACK, kiểm phiên bản và từ chối chuyển quyền khi thiếu bằng chứng.
