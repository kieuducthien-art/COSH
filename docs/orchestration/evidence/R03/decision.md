# R03 · Từ xe tới cửa xuất

**PASS kỹ thuật** trên Twin 3 xe, 50 ms, 24 giây. [Đầu vào](input.jsonl) và [nhật ký hai nhánh](incidents.jsonl). Đối chứng bỏ sensor và block, giữ nguyên đơn, giá, ETA và xác nhận chất hàng. Hai nhánh đều có đơn gấp.

| Chỉ số | Đối chứng | Sự cố |
|---|---:|---:|
| Pallet P1 tới staging | 6 s | 20 s |
| Pallet P2 tới staging | 12 s | 11 s |
| Việc được xác nhận | 2 | 2 |
| Phí hợp đồng | 0 | 0 |
| Chi phí mô phỏng | 7,872 | 8,736 |
| Vi phạm | 0 | 0 |

**Phản biện.** Chậm tới vùng gom chưa đủ để kết luận mất tiền. Hai nhánh vẫn được xác nhận trước hạn. Xe hỏng giữ P1 và khóa, lặp bản tin cùng mã không phát lệnh thứ hai. Không có mã thì hợp nhất theo khoảng đang hoạt động. Cờ dừng ở L0 độc lập với L3. Ngưỡng 60 giây là cảnh báo, không tự đổi hạn.

**Kiểm lại** bằng `python -B -m pytest -q -p no:cacheprovider tests/test_impact.py`. 5 ca đạt, gồm hai nguyên nhân chặn cùng lối phải được giải tỏa riêng. Sau tích hợp R06, chênh chi phí vận hành là 0,864. R04 chỉ lập phương án từ snapshot sau lớp bảo vệ.
