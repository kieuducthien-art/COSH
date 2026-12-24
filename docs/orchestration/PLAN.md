# Kế hoạch thử nghiệm COSH hai tầng

[Đối chứng kế tiếp](../research/README.md) đã hoàn tất trong mô phỏng. Kiểm tra nguyên nhân chờ lâu và nguy cơ bỏ đói việc cũ khi kéo đơn mới lên. Không sử dụng lại 740001–740030 làm tập xác nhận của phiên bản sau. Giữ R12 chờ bằng chứng thực địa.

Theo [vòng nghiên cứu](RESEARCH_LOOP.md) và [hàng đợi](case_backlog.json). Chặng R02–R06 dừng ở giao dịch mô phỏng có đối soát. Chặng R07–R08 dừng ở quyết định có giữ dự báo cục bộ hay không, sau kiểm chứng ghép cặp và hiệu chuẩn ngoài mẫu. [R07 v3 và R08–R10](study/README.md) đã kiểm chứng trong mô phỏng. Giữ B1 và học tại chỗ. [Báo cáo 51.840 lượt](study/index.html) · [R12 chờ dữ liệu thực địa](study/pilot_review.md).

Đầu vào là sự kiện kho giả lập. Giữ nguyên bộ lập kế hoạch 5AC và dùng lại hàm giữ ô chung. Không ánh xạ mana sang pin hoặc gán điểm COSH thành tiền.

- `src/orchestration/agents.py` và `runtime.py` quản lý ba xe, quyền vào lối, đấu giá, tín hiệu kho, xử lý lỗi và nhật ký.
- `governance.py` nhận bản sao để kiểm thử chính sách và học liên kết. Chỉ thay đổi tham số kinh tế tại ranh giới lần đấu giá.
- Nghiệm thu bằng ca có gián đoạn, kiểm thử ràng buộc, phân quyền, canary và phục hồi. Giữ ví dụ chạy lại trong tài liệu.
