# R06 · Cam kết theo phiên bản

**PASS kỹ thuật trên Digital Twin.** [Nhật ký giao dịch](commit_log.jsonl) · [Kiểm thử và các điều kiện âm](../../../../tests/test_commit.py). Chạy từ gốc Git với `python -B -m experiments.review_core R06 --out results/check-R06-01`. Chọn thư mục chưa tồn tại.

| Bằng chứng | Đối chứng và tiêu chí bác bỏ | Kết quả |
|---|---|---|
| Đổi x từ A sang B | Thiếu ACK hủy của A thì B chưa được sở hữu x | B chỉ nhận sau xác nhận từ A, B và Bridge tại kho. Phiên bản 1 → 2 |
| Lặp, trễ hoặc mất ACK | Không thể tính phí hoặc cấp lại hai lần | Lặp được bỏ qua. Trễ hoặc mất giữ khóa DRY của A và giữ chỗ cho B tới lúc đối soát |
| Mất LAN, WAN | LAN mất không thể xác nhận. WAN mất vẫn có Bridge tại kho | LAN giữ A. WAN cho phép chuyển cục bộ, không cho dời lịch |
| Snapshot đã đổi | Không công bố quyết định cũ | Đổi giá trước khi chuẩn bị hoặc có vật cản khi chờ đều giữ A |
| Dời chuyến | Cấm xếp lại dưới nhãn cấp lệnh thông thường | Cần quyền, hạn bù và ACK Bridge. Giữ phí chốt gốc, thêm phí xử lý 0,5, ghi khách và chủ trách nhiệm |
| C bị tách khỏi giao dịch A–B | C hoàn thành và nhả khóa riêng trong lúc chờ | Đối soát phạm vi A–B vẫn hoàn tất, C không phải quay lại điểm đầu |

**Điểm chốt.** 84 kiểm thử gồm cả hồi quy đội xe đạt trên Windows. Chặn lỗi ở R03–R05 sau phản biện, tái dựng bằng chứng với mã tích hợp. Đối chứng có và không có lối vòng trong ca khóa nút giao cho kết quả 1 và 0 pallet xác nhận, phạt tương ứng 0 và 200 đơn vị mô phỏng. Đây là ca kiểm khả thi, chưa chứng minh lợi ích kinh tế tổng quát.

Quyền và giao dịch nằm trong RAM của mô phỏng một tiến trình ghi. Chế độ CLI dùng ACK tổng hợp, lệnh ETA chỉ là sự kiện nội bộ. Log mất điện, giao dịch phân tán, xác nhận bù thực tế, nguồn dữ liệu WMS và vận hành thiết bị nằm ngoài phép thử này. R07 phải so sánh cùng thông tin, chặn kết luận khi chỉ chuyển tồn hoặc làm tệ dịch vụ.
