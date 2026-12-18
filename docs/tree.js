"use strict";
const $ = id => document.getElementById(id);
const source = "https://github.com/kieuducthien-art/COSH/blob/main/";
const suite = "simulation.html?study=return";
const groups = [
  ["Đường đi trên lưới", ["1","search","astar"]],
  ["Kho thay đổi theo thời gian", ["2","3","traps"]],
  ["Một chuyến qua kho cháy", ["4","dstar","utility","q","4b","4c","guard","5"]],
  ["Đội xe · Phân công và sạc", ["5b","5c","5d","5e","5f","5g"]],
  ["Đội xe · Giao và bổ sung hàng", ["5h","5i","5j","5k","5l","5m"]],
  ["Kho lớn · Ba xe cùng về cửa", ["5n","5o","5p","5q","5r","5s","5t","5u","5v","5w","5x","5y","5z","5aa","5ab","5ac"]]
];

// Short label, question, change, finding, optional link and evidence file.
const nodes = {
  root:["Tìm đường từ ô đầu tới đích",
    "Một xe cần tới một ô cố định trên lưới 10 × 10. Làm sao đi ít bước nhất mà không xuyên qua vật cản?",
    "Mỗi ô trống là một đỉnh. Hai ô kề ngang hoặc dọc nối bằng cạnh giá 1. Xe phải trả về một đường hợp lệ hoặc báo không có đường.",
    "Đây là mốc gốc. Độ dài đường đo chất lượng lời giải, còn số đỉnh mở đo công tìm kiếm. Khi có đơn hàng, xe còn phải quyết định đi tới đâu.",
    "guide.html#mo-rong"],
  "1":["Lưới tĩnh",
    "Tìm được đường có đồng nghĩa với tìm được đường ngắn nhất?",
    "DFS đi sâu và quay lui. BFS duyệt theo lớp. UCS ưu tiên chi phí đã đi. GBFS ưu tiên ước lượng còn lại. A* cộng cả hai và dùng khoảng cách Manhattan trên lưới bốn hướng.",
    "Trên bản đồ thử lưu trong notebook, DFS đi 32 bước, BFS và A* cùng đi 24 bước. A* mở 38 đỉnh, BFS mở 46. UCS cũng tối ưu số bước khi mọi cạnh giá 1. GBFS có thể sa vào ngõ cụt.",
    "guide.html#toi-uu","stage2_performance_results"],
  search:["Tìm hai phía",
    "Có thể ít duyệt ô hơn mà vẫn tìm ra đường tốt?",
    "DFS có hướng xếp ô kề theo độ gần đích. BFS hai chiều tìm từ hai đầu. Weighted A* tăng trọng số của ước lượng lên 2. IDA* duyệt sâu với ngưỡng chi phí tăng dần.",
    "Trong cùng bài thử, DFS giảm từ 32 xuống 24 bước. BFS hai chiều mở 39 thay vì 46 đỉnh. Weighted A* mở 34 thay vì 38 đỉnh nhưng có thể mất tối ưu ở bản đồ khác. IDA* cũng đi 24 bước, đổi lại phải mở 1.107 đỉnh.",
    "guide.html#toi-uu","stage2_performance_results"],
  astar:["Cải tiến A*",
    "A* phải xét nhiều ô khi nhiều nhánh có cùng chi phí dự kiến hoặc kệ chắn lối thẳng.",
    "Cắt nhánh dùng đường DFS làm cận trên. Phá hòa ưu tiên ô gần đích khi cùng f. Tra bảng thay Manhattan bằng khoảng cách ngắn nhất tính trước trên sàn tĩnh.",
    "Ở bẫy chữ U, cả bốn đường dài 22 bước. A* gốc và cắt nhánh cùng mở 115 đỉnh, phá hòa mở 33, tra bảng kèm phá hòa mở 23. Lập bảng tốn 59,59 ms. Ở hành lang, phá hòa riêng lẻ lại tăng từ 85 lên 99 đỉnh.",
    "guide.html#toi-uu","stage2_benchmark"],
  "2":["Tồn kho",
    "Đến đúng ô nhưng ngăn đã hết hàng, xe có được tính là đã lấy hàng?",
    "Mỗi ngăn lưu mã hàng, số lượng, trạng thái và thời điểm cập nhật. Khi lấy hoặc bổ sung hàng, hệ thống kiểm tra lại tồn và ghi thay đổi cho cả ngăn lẫn giỏ.",
    "So với lưới tĩnh, xe phân biệt được ô có thể tới với món thực sự còn lấy được. Một món đã lấy không thể bị ghi nhận hai lần. Đây là thay đổi về tính đúng của giao dịch, chưa có điểm ròng đối chứng.",
    "simulation.html?trap=2"],
  "3":["Kệ ba tầng",
    "Kho phẳng coi hai món cùng cột như một vị trí. Xe mất bao lâu để lấy món trên cao?",
    "Tách ô đứng trên sàn khỏi ngăn (hàng, cột, z). Lấy một món ở tầng z tốn z tick. Cột có lối xuyên giữ tầng dưới cho xe đi qua.",
    "Cùng một vị trí đứng, nâng lên tầng 3 lâu hơn tầng 1 hai tick. Xe có thể chọn kệ xa hơn một bước mà vẫn hoàn tất sớm hơn. Đây là hệ quả của luật mới.",
    "simulation.html?trap=8"],
  traps:["Chín bẫy",
    "Kế hoạch ban đầu có thể mất hiệu lực trước khi đi, giữa đường hoặc ngay lúc nâng.",
    "Trước khi đi, xét tổ hợp kệ, tồn và lối về. Trên đường, BFS theo thời gian giúp né người, D* Lite sửa đường, xe đổi ngăn khi hết hàng. Tại kệ, xe có thể hủy nâng, ghi tồn rồi quyết định có lấy tiếp.",
    "Trong bài thử lập kế hoạch ở bẫy 1, cả hai cách lấy đủ ba món. Chọn theo cụm mất 65 tick, chọn gần nhất mất 67. Phép thử này tối ưu số món rồi thời gian. Lượt phát lại kho cháy chấm theo giá trị đã giao.",
    "guide.html#bay"],
  "4":["Chọn đích",
    "Xe đến kệ nhanh nhưng lửa có thể cắt đứt đường về. Nên tính thành công ở đâu?",
    "Xe chọn ngăn hoặc quay về. Mốc A* chọn ngăn có khoảng cách Manhattan cộng số tick nâng nhỏ nhất rồi tìm đường. Chỉ hàng về cửa mới được tính. Mỗi tick mất 0,1 điểm và cháy xe mất 100 điểm.",
    "So với bài thử chín bẫy, tầng 4 thêm giá trị hàng và rủi ro cháy vào điểm cuối chuyến. A* đạt 23,52 điểm trung bình, giao thành công 56/100 ca. Đây là mốc chung cho ba nhánh tiếp theo.",
    "simulation.html#overall","p5_suite"],
  dstar:["D* Lite",
    "Người và lửa làm đường đang đi bị chặn. Có cần tìm lại từ đầu mỗi lần?",
    "Giữ cách chọn ngăn của A*. D* Lite lưu chi phí tới đích, cập nhật các ô bị ảnh hưởng trong cùng chặng và khởi tạo lại khi đổi đích.",
    "Công tìm kiếm giảm mạnh. Điểm ròng và số chuyến giao thành công đều giảm nhẹ. Hai đường ngắn bằng nhau có thể đi qua vùng lửa khác nhau.",
    "simulation.html?trap=5&policy=D%2A%20Lite"],
  utility:["Utility",
    "Món ở gần có thể ít giá trị hoặc quá sát lửa.",
    "Utility xếp hạng theo giá trị nhân hệ số an toàn, chia cho 1 cộng bước tới kệ và tick nâng. A* tránh thêm các ô sát lửa.",
    "Giảm số xe cháy giúp tăng điểm ròng dù số chuyến giao thành công giảm. Tránh cả vùng sát lửa đôi khi khiến xe bị kẹt.",
    "simulation.html?trap=1&policy=Utility"],
  q:["Double-DQN",
    "Có nên bỏ qua một món gần để dành chỗ cho món tốt hơn ở chặng sau?",
    "Mạng học giá trị dài hạn Q cho từng ngăn và phương án về cửa. Mạng trực tuyến chọn hành động, mạng đích định giá khi học. A* vẫn dẫn đường.",
    "So với chọn gần nhất bằng A*, xe giao thành công thêm 10 chuyến trên 100 ca. Điểm trung bình vẫn thấp hơn Utility vì hai cách chấp nhận rủi ro khác nhau.",
    "simulation.html?policy=Double-DQN"],
  "4b":["Đổi dẫn đường",
    "Khi giữ nguyên mạng chọn hàng, thay A* bằng D* Lite có giảm công tìm kiếm?",
    "Giữ trọng số Double-DQN đã học với A*. Chỉ đổi bộ dẫn đường sang D* Lite khi chạy thử.",
    "Số đỉnh mở giảm gần 90%, nhưng thêm bốn xe cháy trên 100 lượt. Mạng chưa học với các tuyến mới.",
    "simulation.html?study=hybrid&seed=15"],
  "4c":["Học lại",
    "Mạng từng học với đường đi của A* có thể đánh giá sai khi D* Lite dẫn đường.",
    "Huấn luyện lại Double-DQN trực tiếp với D* Lite, giữ bộ đặc trưng và cách chấm điểm. So với 4B trước khi thêm kiểm tra đường về.",
    "Thêm một chuyến giao thành công và bớt một xe cháy, nhưng điểm ròng vẫn giảm. Học lại riêng lẻ chưa giải quyết được rủi ro đường về.",
    suite+"&policy=DQN%204C"],
  guard:["Guard",
    "Món có Q cao vẫn có thể khiến xe mắc kẹt khi quay lại cửa.",
    "A* thử cả đường đi, thời gian nâng và đường về. Nếu biên dự báo không đủ, xe có hàng về ngay. Xe rỗng thử ngăn khác. D* Lite vẫn dẫn đường.",
    "So với 4C cùng trọng số, thêm 22 lượt giao thành công và giảm 9 xe cháy. Tính cả các lần kiểm tra, số đỉnh mở tăng. Lửa vẫn có thể lan ngoài dự báo.",
    suite+"&width=120&seed=46"],
  "5":["So 7 cấu hình",
    "Làm sao phân biệt tác động của thuật toán với chênh lệch do hàng, người hoặc lửa?",
    "Khởi tạo lại kho cho từng cấu hình trên cùng hai bản đồ và 50 seed mỗi bản đồ. Tách 126 lượt bẫy khỏi 700 lượt đánh giá.",
    "Đây là bước chuẩn hóa thí nghiệm. Trong bảy cấu hình, Utility dẫn đầu điểm ròng với 43,30 điểm/ca. 4C + Guard giao thành công nhiều nhất với 87/100 ca. DQN + D* mở ít đỉnh nhất, trung bình 171,35 đỉnh/ca.",
    suite+"#overall","p5_suite"],
  "5b":["Nhiều chuyến",
    "Ba xe có thể tranh cùng một ngăn hoặc đối đầu trong lối hẹp.",
    "Cho xe giao xong nhận chuyến mới trong 120 tick. Mỗi ngăn chỉ có một xe giữ chỗ. Bộ điều phối loại bước trùng ô và đổi chỗ trực diện.",
    "Tầng 5 chỉ chạy một chuyến nên không so điểm trực tiếp. Trong 5B, cùng dùng Utility, ba xe giao được nhiều hàng hơn một xe nhưng tổng số xe cháy cũng tăng."],
  "5c":["Ghép việc",
    "Xe tự chọn kệ thường dồn về một cụm. Khi lửa áp sát cửa, cả đội có thể cùng mất lối về.",
    "Mạng dùng chung xét vị trí đồng đội. Bản ghép chấm tổ hợp không trùng ngăn. Bản linh hoạt còn giảm số xe theo khoảng cách lửa tới cửa.",
    "Trên 40 ca, điểm từ 5C Q sang Ghép giảm từ 77,03 xuống 65,45. Thêm thu xe nâng lên 109,67, vượt mốc DQN 4C của 5B nhưng còn thấp hơn Utility của 5B (111,32)."],
  "5d":["Giới hạn xe",
    "Ngưỡng cố định chỉ nhìn khoảng cách tới lửa, bỏ qua giỏ hàng và mức pin.",
    "Mỗi 10 tick, mạng trung tâm chọn số xe được nhận việc. Khi giảm giới hạn, ưu tiên thu xe đang chở hàng giá trị cao.",
    "Ít xe cháy và ít hao pin hơn, nhưng cũng giao ít hàng hơn. Điểm ròng giảm 0,31 điểm/ca so với 5C linh hoạt."],
  "5e":["Trạm sạc",
    "Ca dài 360 tick vượt mức pin 200 mana. Gọi xe về muộn có thể khiến xe hết pin trước cửa.",
    "Thêm trạm một cổng và học lúc về sạc. Đối chứng là 5D dùng ngưỡng 5C, chạy lại cùng 360 tick và không sạc.",
    "Xe cạn pin giảm từ 89 xuống 2. Điểm ròng tăng, đồng thời tổng năng lượng dùng mỗi ca tăng vì xe có thể quay lại làm việc."],
  "5f":["Học phối hợp",
    "Ba quyết định phân công, giới hạn xe và sạc có thể mâu thuẫn khi xe còn phải đặt hàng nhập.",
    "Học tiếp cả ba mạng trong cùng ca. Bản 5F dự phòng kiểm tra pin từng tick. Ở chế độ hỗn hợp, so với 5E đã thêm cùng nhiệm vụ Fill.",
    "Dự phòng đưa số xe chạm 0 về 0 ở cả hai chế độ. So với 5E, điểm tổng tăng khi chỉ lấy và giảm khi có Fill."],
  "5g":["Dự phòng",
    "Điểm Q cao chưa cho biết xe có đủ giờ và pin để hoàn tất chuyến.",
    "Xét mặt kệ theo cả lượt đi và lượt về. Lọc chuyến thiếu thời gian, thiếu pin hoặc quá gần lửa. Ưu tiên nhường cửa cho xe đang về.",
    "So với 5F dự phòng, cả hai chế độ đều tăng điểm tổng và giảm tiêu hao. Không ghi nhận xe cháy trên nhóm ca ba xe này."],
  "5h":["Giao an toàn",
    "Một kệ an toàn vẫn có thể dẫn tới đoạn về sát lửa.",
    "Tính biên lửa nhỏ nhất dọc tuyến đi, đứng nâng và trở về. Tính thêm giá trị có thể gom tiếp rồi giao tại cửa.",
    "Giá trị giao tăng ở cả hai chế độ nhưng xe dùng thêm mana. Khi chỉ lấy, chi phí tăng đủ để điểm tổng giảm nhẹ."],
  "5i":["Gom hàng",
    "Đặt kiện nhập xong mới chọn món lấy có thể khiến xe phải quay lại lối vừa đi.",
    "Duyệt thứ tự tối đa ba điểm lấy, thử chèn một điểm Fill ở đầu và chỉ giữ chỗ cho điểm đầu tiên.",
    "Với Fill, đội đặt thêm bốn kiện và dùng ít mana hơn dù giá trị giao giảm nhẹ. Khi chỉ lấy, giá trị giao tăng."],
  "5j":["Cân bằng Fill",
    "Đi vòng để đặt một kiện có thể làm xe bỏ lỡ cả giỏ hàng xuất giá trị cao.",
    "So mỗi chuyến có Fill với giỏ chỉ lấy tốt nhất. Mạng xét phần giá trị bị mất, thời gian tăng thêm và pin còn dư.",
    "Trong ca hỗn hợp, giá trị giao và số kiện Fill cùng tăng. Khi chỉ lấy, giá trị giao và điểm tổng cùng giảm nhẹ."],
  "5k":["Hai lối về",
    "Hai lối ngắn bằng nhau có thể đi qua những vùng có nguy cơ cháy khác nhau.",
    "Tìm từ hai đầu rồi đảo một tuyến để so biên lửa trên đường đi và về. Hai ứng viên đôi khi trùng nhau.",
    "Đội giao được nhiều giá trị hơn ở cả hai chế độ và đặt thêm kiện trong ca hỗn hợp. Đổi lại, xe dùng nhiều năng lượng hơn."],
  "5l":["Pin cả giỏ",
    "Đủ pin tới kệ kế tiếp vẫn có thể thiếu pin để lấy cả giỏ và về cửa.",
    "Ước tính thời gian xếp hàng, sạc đầy và năng lượng cho toàn chuyến. Dùng dự báo này khi phân công và gọi xe về sạc.",
    "Ca hỗn hợp tăng số kiện Fill nhưng giảm giá trị giao. Khi chỉ lấy, giá trị giao tăng trong khi mức tiêu hao gần như giữ nguyên."],
  "5m":["Tách ba xe",
    "Ba xe cùng hướng đến một cụm kệ có thể cản nhau và để lỡ hàng ở xa.",
    "Xét độ gấp của món xa, khoảng cách giữa các đích và số kiện nhập đang chờ. Hạn chế đi sâu khi lửa tiến về cửa.",
    "Giá trị giao tăng ở cả hai chế độ. Trong ca hỗn hợp, xe cháy giảm từ một xuống không, nhưng đội dùng thêm mana."],
  "5n":["Phí xoay",
    "Cùng số bước, tuyến nhiều góc rẽ làm xe tốn thêm pin.",
    "Mỗi lần rẽ 90° tốn thêm 0,5 mana, quay đầu tốn thêm 1. Ưu tiên lối ngắn ít xoay khi đủ an toàn. Chạy lại 5M với cùng phí xoay.",
    "Giá trị giao tăng nhẹ trong cả hai chế độ. Trên 120 cặp gộp hai chế độ, tiết kiệm trung bình 66,05 mana/ca. Tổng số kiện Fill giữ ở 251."],
  "5o":["Lửa gần cửa",
    "Đường về có thể bị cắt ngay sát cửa dù đoạn đi tới kệ vẫn an toàn.",
    "Đo tốc độ lửa lan trong tám tick gần nhất, kiểm tra lại lối về mỗi tick và giới hạn việc đi sâu khi xe đã có hàng.",
    "Trong ca chỉ lấy, số xe cháy giảm từ một xuống không. Ca hỗn hợp tăng năm kiện Fill. Giá trị giao trên bộ độc lập giảm ở cả hai chế độ."],
  "5p":["Né người",
    "Xe có thể tránh trùng ô nhưng vẫn đi sát người trong nhiều tick liên tiếp.",
    "Trong bán kính Manhattan 3 ô, xe dự đoán chuyển động của người. A* xét bước đi, rẽ và chờ trong 5 tick. Xe chỉ thực hiện bước đầu rồi quan sát lại. Cả 5O và 5P đều chạy với năm người.",
    "Trên 400 cặp ca, số lượt sát người giảm từ 757 xuống 568. Cả hai chế độ đều dùng ít mana hơn và giao ít giá trị hơn."],
  "5q":["Ghé thêm kệ",
    "Một lần ghé thêm trên đường về có thể đẩy xe vào lối hẹp khi lửa tới gần.",
    "Xét cụm đơn gần nhau, chi phí ghé thêm và khả năng đi qua lối hẹp trước khi nhận việc.",
    "Khi chỉ lấy, xe tiết kiệm 9,875 mana/ca nhưng giao ít hơn 3,495 điểm/ca. Khi có Fill, giá trị giao tăng nhẹ nhưng đội đặt ít hơn ba kiện."],
  "5r":["Đổi mặt kệ",
    "Mặt kệ dự định có thể bị lửa chặn trong khi vẫn còn lối tiếp cận khác.",
    "Ước lượng thời gian qua làn có người và thử mặt kệ khác của cùng đơn. Kiểm tra lại thời gian đi, nâng và về trước khi bỏ đơn.",
    "So với 5Q, mức tiêu hao giảm ở cả hai chế độ nhưng giá trị giao cũng giảm. Trong ca hỗn hợp, số xe cháy giảm từ một xuống không trên 200 cặp ca."],
  "5s":["Ghép đơn",
    "Có thể bớt chuyến về tay không bằng cách kết hợp các việc trên lối về?",
    "Xét tối đa hai điểm lấy tiếp, thông báo ý định cho xe khác và kiểm tra lại sau mỗi điểm. Xe không giữ toàn bộ chuỗi kệ.",
    "Trên 200 cặp ca, 5S giảm 16 chuyến tay không và tiết kiệm 6,93% mana so với 5R. Đội đặt thêm ba kiện Fill, nhưng giá trị giao và điểm tổng đều giảm ở cả hai chế độ."],
  "5t":["Chọn lối về",
    "Nếu hai đường về dài bằng nhau, lối nào cho xe nhiều thời gian hơn để tránh lửa?",
    "Double-DQN dùng 118 biến để đánh giá chuỗi nhiệm vụ. Xe so sánh các đường ngắn nhất theo thời gian dự phòng trước khi lửa tới, rồi ưu tiên lối ít phải xoay.",
    "Trong 200 cặp ca, 5T tiết kiệm 3% mana so với 5S. Không xe nào cháy, cạn pin hay va chạm với người. Đội vẫn có 88 chuyến tay không, đặt ít hơn một kiện Fill và giao ít hàng hơn ở cả hai chế độ."],
  "5u":["Phí xoay cục bộ",
    "Nếu phải thoát khỏi vùng cháy, xe có nên đánh đổi thời gian để tiết kiệm một lần xoay?",
    "5U dùng f(n) = g(n) + h(n) + t(n). Chỉ cộng phí tại điểm xoay cách xe tối đa ba ô. Có lửa thì t bằng 0, nhưng mỗi góc 90° thực hiện vẫn trừ 0,5 mana. Double-DQN cân nhắc giá trị bổ sung và lối về của cả chuỗi việc.",
    "Trong 20 cặp ca không lửa, bật t(n) giảm phí xoay bình quân từ 28,30 xuống 18,30 mana/ca. Bảng dưới so 5T và 5U khi có lửa, lúc đó 5U tự tắt t(n)."],
  "5v":["Dự báo lửa chặn lối về",
    "Sau khi ghé thêm một kệ, xe còn đủ thời gian đi qua đoạn đường hẹp nhất không?",
    "Xe dùng tốc độ lan quan sát trong tám tick để ước tính lúc lửa tới từng ô. Trong các đường ngắn nhất, 5V chọn đường cho xe nhiều thời gian nhất tại điểm nguy hiểm nhất. Double-DQN chấm cả điểm dừng và các kiện có thể lấy thêm.",
    "Trong 200 ca độc lập, 5V giảm 10 chuyến tay không và 9,22% mana so với 5U. Không xe nào cháy hoặc cạn pin. Giá trị giao thấp hơn 5O và số kiện fill thấp hơn 5S 17 kiện."],
  "5w":["Kiểm tra trước khi thu xe",
    "Nếu xe đã gần kệ, có thể làm nốt việc rồi về mà vẫn đủ thời gian tránh lửa không?",
    "Khi biên ban đầu không đủ, xe kiểm tra lại lối về với giả định lửa lan nhanh hơn và phải chờ thêm hai tick. Mỗi bước đều được xét lại. Double-DQN cân nhắc giá trị hàng, quãng đường tăng thêm và rủi ro về tay không.",
    "5W giữ lại bốn việc và hoàn tất một việc. So với 5V, mức dùng mana giảm 2,03%, số chuyến tay không giữ nguyên ở 87 và điểm tổng giảm 1,628/ca."],
  "5x":["Nhận và ghép đơn",
    "Khi nào một đơn ở xa đáng để xuất xe, và khi nào xe nên về lấy kiện fill tiếp theo?",
    "5X thêm tám biến cho Double-DQN. Xe chấm việc đầu tiên và các điểm lấy thêm theo thời gian dự phòng, số tick có thể phải chờ và công sức đi thêm. Khi còn kiện fill gần cửa, xe có thể bỏ qua một điểm lấy ít giá trị để quay về sớm.",
    "Trong 200 ca độc lập, 5X dùng ít hơn 6,22% mana so với 5W. Cả hai có 85 chuyến tay không. 5X giao ít hơn 5O ở cả hai chế độ và fill ít hơn 5S sáu kiện."],
  "5y":["Xác suất hoàn thành đơn",
    "Một việc có đủ khả năng hoàn tất để giao cho xe, khi hai xe khác cũng cần lối đi và hàng trên kệ?",
    "Mạng dự báo học từ từng việc 5X đã nhận. Double-DQN dùng xác suất này để tính giá trị kỳ vọng, chi phí đi thêm và các việc còn lại cho đồng đội. Xe vẫn được kiểm tra pin và lối thoát mỗi tick.",
    "5Y hoàn thành 456/573 việc. So với 5X, số chuyến tay không giảm từ 78 xuống 43 và mana giảm 7,14%. Giá trị giao còn thấp hơn 5O, số kiện fill kém 5S sáu kiện."],
  "5z":["Xác suất hoàn thành chuỗi",
    "Chuỗi nhiều điểm có thể đứt sau khi thực hiện việc đầu. Khi đó điểm hàng dự kiến cao hơn giá trị xe thực giao.",
    "5Z học xác suất hoàn tất các việc còn lại sau việc đầu. Ba xe xem xét các chuỗi có kệ trùng nhau, chi phí đi thêm và nguy cơ đường về bị chặn.",
    "5Z xong 56 trong 144 chuỗi. So với 5Y, tổng mana giảm 3,45%, số chuyến tay không tăng từ 36 lên 39 và điểm tổng giảm 4,90%. Không ghi nhận xe cháy, cạn pin hay va chạm."],
  "5aa":["Hoàn thành từng phần và chuyển việc",
    "Khi lửa lan hoặc người chặn lối, xe có thể hoàn thành hai việc rồi bỏ việc cuối. Một xe khác có thể ở gần điểm lấy còn lại.",
    "5AA định giá từng phần của chuỗi, chuyển việc lấy chưa thực hiện và chỉ ghi điểm khi xe thực sự giao hàng tại cửa.",
    "Trên 200 ca, xe nhận giao đúng 72/91 lượt chuyển. So với 5Z, đội giảm 9 chuyến tay không nhưng tốn thêm 515 mana. Điểm tổng tăng 0,45%, chưa đủ để kết luận lợi thế ổn định."],
  "5ab":["Chuyển theo lợi ích ròng",
    "Một xe đi gần kệ chưa chắc nên nhận thêm việc. Xe đang phụ trách có thể hoàn thành, hoặc xe nhận có một đơn tốt hơn.",
    "Double-DQN chấm điểm cho ba xe. Đội loại đề nghị chuyển có lợi ích dự báo không dương sau khi trừ năng lượng, rủi ro và giá trị hai xe phải bỏ.",
    "Trên 200 ca, 5AB tiết kiệm 250 mana nhưng giao ít hơn 97 điểm và tăng hai chuyến tay không so với 5AA. 56 trong 76 lượt chuyển về đúng cửa. Không ghi nhận xe cháy, cạn pin hay va chạm."],
  "5ac":["Chạy nhanh và tránh lửa dây chuyền",
    "Lửa cách cửa 13–18 ô. Một cụm hàng dễ cháy có thể chặn nhiều lối về trong cùng tick.",
    "Ba mạng Double-DQN điều phối số xe, nhiệm vụ và sạc. Xe xét nguy cơ bùng cháy trên đường về và tăng tốc khi không vướng người hay xe khác.",
    "Cùng 200 ca, 5AC giảm 12 chuyến tay không, tiết kiệm 345,5 mana và tránh cả sáu xe cháy so với 5AB. Giao còn thấp hơn 5O, fill thấp hơn 5S."]
};
const codes = {root:"Gốc",search:"",astar:"",traps:"",dstar:"",utility:"",q:"",guard:"4C+"};
const metrics = {
  net:"Điểm ròng/ca",total:"Điểm tổng/ca",delivered:"Giá trị giao/ca",trips:"Chuyến/ca",
  success:"Ca giao được",expanded:"Đỉnh mở/ca",burned:"Tổng xe cháy",zero:"Xe chạm 0",
  depleted:"Xe cạn pin",mana_used:"Mana/ca",fills:"Tổng kiện Fill",close:"Sát người¹",empty_returns:"Chuyến tay không"
};
const lower = new Set(["burned","zero","depleted","expanded","mana_used","close","empty_returns"]);
const fmt = n => n.toLocaleString("vi-VN",{maximumFractionDigits:2});
const order = ["root",...groups.flatMap(([,keys])=>keys)];
let current, mode="mixed";
function element(parent,tag,text,cls){
  const el=document.createElement(tag);
  if(text!==undefined)el.textContent=text;
  if(cls)el.className=cls;
  parent.append(el);
  return el;
}
function node(parent,key){
  const a=element(parent,"a");
  a.href="#"+key;
  a.dataset.key=key;
  const code=codes[key]??key.toUpperCase();
  if(code)element(a,"b",code);
  element(a,"span",nodes[key][0]);
  if(key==="root")a.className="root";
}
node($("tree"),"root");
for(const [title,keys] of groups){
  const group=element($("tree"),"div",undefined,"group");
  element(group,"h3",title);
  const row=element(group,"div",undefined,"leaves");
  for(const key of keys)node(row,key);
}

function fleetLink(key){
  const q=new URLSearchParams({count:"3"});
  if(key!=="5b")q.set("stage",key);
  else q.set("policy","Utility");
  if(key>="5f"||["5aa","5ab","5ac"].includes(key))q.set("mode",mode);
  if(key>="5n"||["5aa","5ab","5ac"].includes(key))q.set("subset","holdout");
  return "fleet.html?"+q;
}
function scope(key){
  if(key==="5b")return "Utility · 120 tick · hai kho";
  if(key==="5c"||key==="5d")return "3 xe · 120 tick · hai kho";
  if(key==="5e"||key==="5f")return "3 xe · 360 tick · hai kho";
  if(key>="5g"&&key<="5m")return "3 xe · hai kho · bộ seed mới";
  if(key==="5n")return "3 xe · kho lớn · kiểm tra độc lập";
  if(/^5(?:[o-z]|aa|ab|ac)$/.test(key))return "3 xe · lửa gần cửa · kiểm tra độc lập";
  return "2 kho × 50 seed · một chuyến";
}
function renderTable(key,data){
  const box=$("evidence");
  element(box,"p",data.count+" cặp ca · "+scope(key),"sample");
  const table=element(box,"table");
  const head=table.createTHead().insertRow();
  for(const text of ["Chỉ số",...data.labels,"Chênh lệch"])element(head,"th",text).scope="col";
  const body=table.createTBody();
  for(const [field,pair] of Object.entries(data.values)){
    const row=body.insertRow();
    element(row,"th",metrics[field]).scope="row";
    const max=Math.max(...pair);
    for(const n of pair){
      const cell=element(row,"td",fmt(n));
      if(max>0)element(cell,"i").style.width=(100*n/max)+"%";
    }
    const delta=Number((pair[1]-pair[0]).toFixed(8));
    const change=delta===0?"":(delta<0)===lower.has(field)?"good":"bad";
    element(row,"td",(delta>0?"+":"")+fmt(delta),change);
  }
  for(const file of data.files){
    const link=element($("sources"),"a",file+".csv ↗");
    link.href=source+"results/"+file+".csv";
  }
}

function render(key){
  current=key;
  const [title,problem,change,finding,link,file]=nodes[key];
  const index=order.indexOf(key);
  const twoModes=!!comparisons[key]?.mixed;
  for(const a of $("tree").querySelectorAll("a")){
    if(a.dataset.key===key)a.setAttribute("aria-current","step");
    else a.removeAttribute("aria-current");
  }
  for(const [id,to] of [["prev",index-1],["next",index+1]]){
    if(order[to])$(id).href="#"+order[to];
    else $(id).removeAttribute("href");
  }
  const code=codes[key]??key.toUpperCase();
  $("branch").textContent=groups.find(([,keys])=>keys.includes(key))?.[0]||"Bài toán gốc";
  $("title").textContent=(code?code+" · ":"")+title;
  document.title="COSH · "+$("title").textContent;
  $("problem").textContent=problem;
  $("change").textContent=change;
  $("modes").hidden=!twoModes;
  for(const b of $("modes").children)b.setAttribute("aria-pressed",b.dataset.mode===mode);
  $("demo").href=link||fleetLink(key);
  $("demo").textContent=link?.startsWith("guide")?"Đọc phần giải thích →":key==="5"?"Xem bảng tổng thể →":"Mở mô phỏng →";
  $("sources").replaceChildren();
  const box=$("evidence");
  box.replaceChildren();

  const data=twoModes?comparisons[key][mode]:comparisons[key];
  if(data)renderTable(key,data);
  if(data?.values.close)element(box,"p","¹ Lượt xe–tick cách người tối đa một ô. Seed "+data.seeds.join("–")+".","sample");
  if(file)element($("sources"),"a",file+".csv ↗").href=source+"results/"+file+".csv";
  element(box,"p",finding,"finding");
}
function navigate(){
  const hash=location.hash.slice(1).toLowerCase();
  if(["tree","tong-hop","nen-tang","mot-chuyen","doi-xe"].includes(hash)){
    if(!current)render("5ac");
    return;
  }
  const key=order.includes(hash)?hash:"5ac";
  render(key);
  if(hash&&matchMedia("(max-width:850px)").matches){
    $("panel").focus({preventScroll:true});
    $("panel").scrollIntoView();
  }
}
for(const b of $("modes").children)b.onclick=()=>{mode=b.dataset.mode;render(current);};
$("tree").addEventListener("click",event=>{
  const a=event.target.closest("a");
  if(a&&a.hash===location.hash)navigate();
});
window.addEventListener("hashchange",navigate);
navigate();
