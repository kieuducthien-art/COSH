# Biên bản kiểm tra COSH

Các phép thử dùng fixture và dịch vụ cục bộ. Không gửi ra Discord hay gọi LLM thật.

| Kiểm tra | Bằng chứng và kết quả |
|---|---|
| R00–R02 | 54 kiểm thử Python đạt. [Sổ R02](../docs/orchestration/evidence/R02/ledger.jsonl) và [kết luận](../docs/orchestration/evidence/R02/decision.md). |
| n8n | n8n 2.50.19, Node 24 trên Windows, hồ sơ riêng. Import thành công COSH_Error và COSH_Review. CLI ghi status success, finished true, Manual_Trigger tới Dry_Result. |
| Reflection | 4 bản ghi, 10 lần sinh, 10 lần chấm, 6 lần tăng bộ đếm, 1 Fallback, 4 Wait_Batch, 1 fan-in. Kết quả theo thứ tự PASS/0, PASS/1, ALERT/3, PASS/2. Không chạy node HTTP hoặc thông báo. |
| Logic JS | Kiểm tra schema, trường sai, điểm thấp, trích dẫn sai, giữ trạng thái, reset false, liên kết workflow lỗi, che trường ngoài danh sách và fan-in. |
| Discord | discord.py 2.7.1, 8 kiểm thử ngoại tuyến. Gồm kiểm tra allowlist, chunk, tách session, xác thực HTTP localhost, chống duyệt lặp, từ chối, timeout và lỗi giao tin. |
| Snyk | snyk-policy 5.5.5 đọc chính sách không ngoại lệ, Agent Scan inspect đọc được tệp COSH. Không gửi dữ liệu lên dịch vụ quét. |
| Docker | Hai lượt kiểm tra đạt trên Linux với UID 10001, không mạng, mount chỉ đọc và tmpfs ghi được. Hai container cũ đã thoát trước đó. Không xóa dữ liệu. Dừng daemon rỗi, xác minh ba distro dừng và vmmemWSL biến mất. |

Chưa có bằng chứng giao nhận Discord thật, đánh giá trực tiếp từ LLM hoặc lỗi của webhook production. Phép thử dry-run cố ý tách khỏi credential. Không sử dụng số liệu mô phỏng làm bằng chứng an toàn hay hiệu quả kho thật. Không phát hành workflow, không tự khởi động bot và không kết nối thiết bị. Trên hồ sơ CLI n8n có cảnh báo thiếu Python task runner nội bộ. Tất cả Code node trong hai workflow đều dùng JS runner, Python bot chạy riêng.

## Cập nhật COSH202 trên Docker riêng

Daemon cũ đã dừng. Container cosh202-orchestration chạy trên daemon mới và chờ lệnh. Bộ PyQual kiểm 127 tệp trong image, giới hạn container, 31 ca điều phối, 8 ca bot và 23 ca đội xe trên Windows.  Bảng trên ghi lại lượt thử trước.
