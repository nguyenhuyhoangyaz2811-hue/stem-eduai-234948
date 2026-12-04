"""
Học liệu mẫu mở rộng v2.0 theo chương trình GDPT 2018 Việt Nam.
Thiết kế idempotent và chỉ bổ sung nối tiếp (không thay đổi ID 1..4 của lessons, 1..3 của quizzes,
hay 1..7 của questions) để 70 Test Case G4.1 & G4.2 giữ nguyên 100% kết quả.
"""

from __future__ import annotations

import sqlite3


LESSON_MARKDOWN_UPGRADES = {
    1: (
        "# Chuyển động ném xiên trong trường trọng lực đều\n\n"
        "## 1. Phân tích chuyển động theo hai trục tọa độ\n"
        "Xét vật được ném xiên từ mặt đất với vận tốc đầu $v_0$ hợp với phương ngang góc $\\alpha$ "
        "(bỏ qua sức cản không khí, gia tốc trọng trường $g \\approx 9,8\\text{ m/s}^2$):\n\n"
        "- **Theo phương ngang $Ox$:** chuyển động thẳng đều với $v_x = v_0 \\cos\\alpha$ và $x(t) = (v_0 \\cos\\alpha)\\,t$.\n"
        "- **Theo phương thẳng đứng $Oy$:** chuyển động thẳng biến đổi đều với $v_y(t) = v_0 \\sin\\alpha - g t$.\n\n"
        "$$y(t) = (v_0 \\sin\\alpha)\\,t - \\frac{1}{2} g t^2$$\n\n"
        "## 2. Phương trình quỹ đạo & ba đại lượng đặc trưng\n"
        "Khử tham số thời gian $t$ thu được phương trình quỹ đạo dạng Parabol có bề lõm quay xuống:\n\n"
        "$$y = -\\frac{g}{2 v_0^2 \\cos^2\\alpha} x^2 + (\\tan\\alpha)\\,x$$\n\n"
        "| Đại lượng vật lý | Công thức giải tích | Điều kiện cực trị |\n"
        "| --- | --- | --- |\n"
        "| Thời gian bay toàn phần $T$ | $T = \\dfrac{2 v_0 \\sin\\alpha}{g}$ | Tăng theo $\\sin\\alpha$ |\n"
        "| Độ cao cực đại $H$ | $H = \\dfrac{v_0^2 \\sin^2\\alpha}{2g}$ | Cực đại khi $\\alpha = 90^\\circ$ |\n"
        "| Tầm ném xa $L$ | $L = \\dfrac{v_0^2 \\sin(2\\alpha)}{g}$ | Cực đại khi $\\alpha = 45^\\circ$ |\n\n"
        "> **Nhận xét thực nghiệm:** Hai góc ném phụ nhau ($\\alpha$ và $90^\\circ - \\alpha$) với cùng $v_0$ luôn cho cùng tầm xa $L$."
    ),
    2: (
        "# Tốc độ phản ứng và các yếu tố ảnh hưởng\n\n"
        "## 1. Khái niệm tốc độ trung bình của phản ứng\n"
        "Xét phản ứng tổng quát $aA + bB \\rightarrow cC + dD$. Tốc độ trung bình $\\bar{v}$ được xác định bởi độ biến thiên nồng độ mol trên một đơn vị thời gian:\n\n"
        "$$\\bar{v} = -\\frac{1}{a}\\frac{\\Delta C_A}{\\Delta t} = \\frac{1}{c}\\frac{\\Delta C_C}{\\Delta t}$$\n\n"
        "## 2. Thuyết va chạm hoạt động & Hệ số nhiệt độ Van't Hoff\n"
        "Khi tăng nhiệt độ hoặc tăng nồng độ chất phản ứng, tần suất **va chạm hiệu quả** (các hạt có năng lượng vượt ngưỡng hoạt hóa $E_a$) tăng mạnh.\n\n"
        "$$\\frac{v_{T_2}}{v_{T_1}} = \\gamma^{\\frac{T_2 - T_1}{10}}$$\n\n"
        "Trong đó $\\gamma \\in [2; 4]$ là hệ số nhiệt độ Van't Hoff: cứ tăng $10^\\circ\\text{C}$ thì tốc độ phản ứng tăng từ $2$ đến $4$ lần."
    ),
    3: (
        "# Đại số Boole và Thiết kế mạch tổ hợp cơ bản\n\n"
        "## 1. Bốn cổng logic nền tảng trong kỹ thuật số\n"
        "Mọi vi xử lý hiện đại đều được cấu thành từ các cổng logic thao tác trên bit nhị phân $A, B \\in \\{0, 1\\}$:\n\n"
        "- **Cổng AND:** $Y = A \\cdot B$ — Cổng AND chỉ xuất mức $1$ khi toàn bộ ngõ vào bằng $1$.\n"
        "- **Cổng OR:** $Y = A + B$ — Xuất mức $1$ khi có ít nhất một ngõ vào bằng $1$.\n"
        "- **Cổng NOT (Đảo):** $Y = \\overline{A}$ — Đảo trạng thái bit đầu vào.\n"
        "- **Cổng XOR (Hoặc loại trừ):** $Y = A \\oplus B = A\\overline{B} + \\overline{A}B$ — Xuất mức $1$ khi hai ngõ vào khác nhau.\n\n"
        "## 2. Ứng dụng trong bộ cộng nửa (Half Adder)\n"
        "Khi cộng hai bit $A$ và $B$, bit tổng $S$ và bit nhớ $C_{\\text{out}}$ được tính trực tiếp bằng:\n\n"
        "$$S = A \\oplus B, \\qquad C_{\\text{out}} = A \\cdot B$$"
    ),
    4: (
        "# Parabol và khảo sát biến thiên hàm số bậc hai\n\n"
        "## 1. Dạng chuẩn và tọa độ đỉnh\n"
        "Hàm số bậc hai có dạng $y = ax^2 + bx + c$ với $a \\neq 0$, biệt thức $\\Delta = b^2 - 4ac$.\n"
        "Tọa độ đỉnh I(-b/2a, -delta/4a), bề lõm hướng lên khi a > 0 và hướng xuống khi a < 0:\n\n"
        "$$I\\left(-\\frac{b}{2a};\\; -\\frac{\\Delta}{4a}\\right), \\qquad x_{\\text{đối xứng}} = -\\frac{b}{2a}$$\n\n"
        "## 2. Mối liên hệ giữa biệt thức $\\Delta$ và giao điểm trục hoành $Ox$\n"
        "- Khi $\\Delta > 0$: Parabol cắt trục $Ox$ tại 2 nghiệm phân biệt $x_{1,2} = \\dfrac{-b \\pm \\sqrt{\\Delta}}{2a}$.\n"
        "- Khi $\\Delta = 0$: Parabol tiếp xúc trục $Ox$ ngay tại đỉnh $x_0 = -\\dfrac{b}{2a}$.\n"
        "- Khi $\\Delta < 0$: Đồ thị không cắt trục $Ox$ và giữ nguyên dấu của hệ số $a$ trên toàn trục $\\mathbb{R}$."
    ),
}

QUESTION_HINTS_SEED = {
    1: "Viết công thức tầm xa $L = \\frac{v_0^2 \\sin(2\\alpha)}{g}$ và xét giá trị lớn nhất của $\\sin(2\\alpha)$.",
    2: "Rút $t = \\frac{x}{v_0 \\cos\\alpha}$ từ phương trình $Ox$ rồi thế vào $y(t)$ sẽ thấy bậc cao nhất của $x$.",
    3: "Áp dụng $H = \\frac{v_0^2 \\sin^2\\alpha}{2g}$ với $\\sin 30^\\circ = 0,5$.",
    4: "So sánh $\\sin(2\\alpha)$ và $\\sin(2(90^\\circ - \\alpha)) = \\sin(180^\\circ - 2\\alpha)$.",
    5: "Cổng AND tương ứng phép nhân logic $Y = A \\cdot B$.",
    6: "Nhớ lại cổng xuất mức 1 khi hai ngõ vào mang trạng thái trái ngược nhau.",
    7: "Xét dấu của hệ số bậc cao nhất $a = -2$.",
}


NEW_TOPICS_V2 = [
    (
        2,
        "Cấu trúc dữ liệu mảng & Đánh giá độ phức tạp O-lớn",
        11,
        "MEDIUM",
        "Đếm số phép so sánh cơ bản và xác định độ phức tạp tiệm cận O(n), O(log n), O(n^2).",
        2,
    ),
    (
        3,
        "Định luật Ohm & Mạch phân áp cảm biến tự động",
        9,
        "EASY",
        "Tính toán dòng điện, điện áp rơi trên cầu phân áp đọc cảm biến quang trở.",
        2,
    ),
]


NEW_LESSONS_V2 = [
    (
        "Thuật toán sắp xếp & Tìm kiếm nhị phân",
        2,
        "Bài 5: Tìm kiếm nhị phân (Binary Search) và độ phức tạp O(log n)",
        (
            "# Thuật toán Tìm kiếm nhị phân (Binary Search)\n\n"
            "## 1. Điều kiện tiên quyết và ý tưởng chia để trị\n"
            "Tìm kiếm nhị phân chỉ áp dụng trên **dãy đã được sắp xếp tăng dần** (hoặc giảm dần). "
            "Ở mỗi bước, thuật toán so sánh khóa cần tìm $K$ với phần tử đứng giữa tại chỉ số:\n\n"
            "$$\\text{mid} = \\left\\lfloor \\frac{\\text{left} + \\text{right}}{2} \\right\\rfloor$$\n\n"
            "- Nếu $A[\\text{mid}] == K$: tìm thấy ngay vị trí cần tìm.\n"
            "- Nếu $A[\\text{mid}] < K$: thu hẹp nửa phải $\\text{left} = \\text{mid} + 1$.\n"
            "- Nếu $A[\\text{mid}] > K$: thu hẹp nửa trái $\\text{right} = \\text{mid} - 1$.\n\n"
            "## 2. Đánh giá số phép so sánh tối đa\n"
            "Sau mỗi bước kích thước không gian tìm kiếm giảm đi một nửa, nên số lần lặp tối đa với mảng $n$ phần tử là:\n\n"
            "$$C_{\\max}(n) = \\lfloor \\log_2 n \\rfloor + 1 \\implies \\mathcal{O}(\\log_2 n)$$\n\n"
            "Ví dụ với $n = 1024 = 2^{10}$ phần tử, tìm kiếm tuần tự tốn tối đa $1024$ bước, trong khi tìm kiếm nhị phân chỉ cần tối đa $11$ phép so sánh."
        ),
        25,
        "PUBLISHED",
    ),
    (
        "Cấu trúc dữ liệu mảng & Đánh giá độ phức tạp O-lớn",
        2,
        "Bài 6: So sánh sắp xếp nổi bọt (Bubble Sort) và sắp xếp chọn (Selection Sort)",
        (
            "# Phân tích định lượng Bubble Sort và Selection Sort\n\n"
            "## 1. Tổng số phép so sánh trong trường hợp xấu nhất\n"
            "Với mảng gồm $n$ phần tử chưa có thứ tự, cả hai thuật toán cơ sở đều duyệt hai vòng lặp lồng nhau với tổng số phép so sánh:\n\n"
            "$$S(n) = (n - 1) + (n - 2) + \\dots + 1 = \\frac{n(n - 1)}{2} = \\mathcal{O}(n^2)$$\n\n"
            "## 2. Khác biệt quan trọng về số phép hoán vị (Swap)\n"
            "- **Bubble Sort:** Có thể đổi chỗ tới $\\dfrac{n(n-1)}{2}$ lần khi mảng ngược thứ tự, nhưng nếu gắn cờ kiểm tra (`swapped == False`) thì đạt $\\mathcal{O}(n)$ trên mảng đã sắp xếp.\n"
            "- **Selection Sort:** Mỗi lượt ngoài chỉ thực hiện tối đa $1$ phép hoán vị phần tử nhỏ nhất về đầu đoạn, nên tổng số phép hoán vị không vượt quá $n - 1$."
        ),
        30,
        "PUBLISHED",
    ),
    (
        "Định luật Ohm & Mạch phân áp cảm biến tự động",
        2,
        "Bài 7: Định luật Ohm và tính toán cầu phân áp cho cảm biến",
        (
            "# Định luật Ohm và Mạch cầu phân áp kỹ thuật\n\n"
            "## 1. Định luật Ohm cho đoạn mạch điện trở\n"
            "Cường độ dòng điện $I$ chạy qua vật dẫn tỉ lệ thuận với hiệu điện thế $U$ hai đầu đoạn mạch và tỉ lệ nghịch với điện trở $R$:\n\n"
            "$$I = \\frac{U}{R} \\quad (\\text{đơn vị: Ampe, A})$$\n\n"
            "## 2. Công thức cầu phân áp nối tiếp\n"
            "Khi mắc nối tiếp điện trở chuẩn $R_1$ với cảm biến điện trở $R_2$ vào nguồn một chiều $U_{\\text{in}}$, điện áp ngõ ra đo trên $R_2$ đưa vào chân ADC vi điều khiển là:\n\n"
            "$$U_{\\text{out}} = U_{\\text{in}} \\cdot \\frac{R_2}{R_1 + R_2}$$\n\n"
            "Công suất tỏa nhiệt trên mỗi điện trở cần kiểm tra để không vượt định mức linh kiện: $P = I^2 R = \\dfrac{U^2}{R}$."
        ),
        25,
        "PUBLISHED",
    ),
    (
        "Hàm số lượng giác & Sóng điều hòa",
        3,
        "Bài 8: Dao động điều hòa và các đặc trưng của hàm hình sin",
        (
            "# Mô hình toán học của dao động và sóng điều hòa\n\n"
            "## 1. Phương trình li độ theo thời gian\n"
            "Một vật dao động điều hòa quanh vị trí cân bằng có li độ được biểu diễn bởi hàm lượng giác:\n\n"
            "$$x(t) = A \\cos(\\omega t + \\varphi)$$\n\n"
            "Trong đó $A > 0$ là **biên độ**, $\\omega > 0$ (rad/s) là **tần số góc**, và $\\varphi$ (rad) là **pha ban đầu**.\n\n"
            "## 2. Chu kỳ, tần số và vận tốc cực đại\n"
            "$$T = \\frac{2\\pi}{\\omega}, \\qquad f = \\frac{1}{T} = \\frac{\\omega}{2\\pi}, \\qquad v_{\\max} = \\omega A$$\n\n"
            "Khi vật đi qua vị trí cân bằng ($x = 0$), tốc độ đạt giá trị cực đại $v_{\\max}$; tại hai biên ($x = \\pm A$), vận tốc tức thời bằng $0$ và độ lớn gia tốc đạt cực đại $a_{\\max} = \\omega^2 A$."
        ),
        30,
        "PUBLISHED",
    ),
    (
        "Chuyển động ném xiên & Bảo toàn cơ năng",
        2,
        "Bài 9: Định luật bảo toàn cơ năng trong trường trọng lực",
        (
            "# Cơ năng và định luật bảo toàn cơ năng\n\n"
            "## 1. Động năng và thế năng trọng trường\n"
            "Chọn gốc thế năng tại mặt đất ($h = 0$), vật khối lượng $m$ ở độ cao $h$ có tốc độ $v$ mang cơ năng toàn phần:\n\n"
            "$$W = W_{\\text{đ}} + W_{\\text{t}} = \\frac{1}{2} m v^2 + m g h$$\n\n"
            "## 2. Hệ quả tính nhanh vận tốc chạm đất\n"
            "Khi bỏ qua ma sát và lực cản không khí, cơ năng tại vị trí thả bằng cơ năng ngay trước khi chạm đất:\n\n"
            "$$m g h_0 + \\frac{1}{2} m v_0^2 = \\frac{1}{2} m v_{\\text{đất}}^2 \\implies v_{\\text{đất}} = \\sqrt{v_0^2 + 2 g h_0}$$\n\n"
            "Đáng chú ý: tốc độ chạm đất hoàn toàn **không phụ thuộc vào khối lượng $m$** cũng như góc ném ban đầu."
        ),
        25,
        "PUBLISHED",
    ),
]


NEW_QUIZZES_V2 = [
    (
        "Bài 5: Tìm kiếm nhị phân (Binary Search) và độ phức tạp O(log n)",
        "Bài tập Công nghệ: Thuật toán tìm kiếm & độ phức tạp tính toán",
        20,
        6.0,
        [
            {
                "question_type": "MCQ",
                "content": "Điều kiện bắt buộc để áp dụng thuật toán tìm kiếm nhị phân (Binary Search) trên mảng $A$ là gì?",
                "option_a": "Mảng có số lượng phần tử chẵn",
                "option_b": "Các phần tử trong mảng đã được sắp xếp theo thứ tự",
                "option_c": "Tất cả phần tử trong mảng đều là số nguyên dương",
                "option_d": "Kích thước mảng nhỏ hơn 1000 phần tử",
                "correct_option": "B",
                "expected_answer": None,
                "tolerance": 0.0,
                "unit": None,
                "difficulty": "EASY",
                "weight": 1.0,
                "hint": "Xem lại lý do ta có thể loại bỏ một nửa mảng sau mỗi phép so sánh với $A[\\text{mid}]$.",
                "explanation": "Chỉ khi mảng đã có thứ tự đơn điệu ta mới kết luận chắc chắn phần tử cần tìm nằm bên trái hay bên phải vị trí giữa.",
            },
            {
                "question_type": "NUMERIC",
                "content": "Cho mảng đã sắp xếp tăng dần gồm $n = 1024$ phần tử phân biệt. Tìm kiếm nhị phân cần tối đa bao nhiêu phép so sánh với phần tử giữa để kết luận một giá trị không tồn tại?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "11",
                "tolerance": 0.0,
                "unit": "phép so sánh",
                "difficulty": "MEDIUM",
                "weight": 1.5,
                "hint": "Áp dụng công thức $C_{\\max}(n) = \\lfloor \\log_2(1024) \\rfloor + 1$ với $1024 = 2^{10}$.",
                "explanation": "Vì $1024 = 2^{10}$ nên $\\lfloor \\log_2 1024 \\rfloor + 1 = 10 + 1 = 11$ phép so sánh.",
            },
            {
                "question_type": "NUMERIC",
                "content": "Sắp xếp mảng gồm $n = 10$ phần tử bằng Selection Sort cần thực hiện bao nhiêu phép so sánh giữa các phần tử theo công thức $\\frac{n(n-1)}{2}$?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "45",
                "tolerance": 0.0,
                "unit": "lần",
                "difficulty": "EASY",
                "weight": 1.0,
                "hint": "Thay $n = 10$ vào biểu thức $\\frac{10 \\times 9}{2}$.",
                "explanation": "Số phép so sánh là $S(10) = \\frac{10 \\times (10 - 1)}{2} = 45$ lần.",
            },
            {
                "question_type": "FILL_BLANK",
                "content": "Ký hiệu độ phức tạp thời gian trường hợp xấu nhất của thuật toán tìm kiếm nhị phân trên mảng $n$ phần tử là gì (viết dạng chuẩn như O(n))?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "O(log n)|O(log2 n)|O(log(n))",
                "tolerance": 0.0,
                "unit": None,
                "difficulty": "MEDIUM",
                "weight": 1.5,
                "hint": "Mỗi bước chia đôi không gian tìm kiếm nên bậc tăng trưởng theo hàm logarit.",
                "explanation": "Không gian tìm kiếm giảm một nửa sau mỗi vòng lặp nên độ phức tạp tiệm cận là $\\mathcal{O}(\\log n)$.",
            },
            {
                "question_type": "TRUE_FALSE",
                "content": "Nhận định sau Đúng hay Sai: Trên mảng đã sắp xếp sẵn tăng dần, Bubble Sort có gắn cờ kiểm tra hoán vị dừng sớm sau đúng 1 lượt duyệt với độ phức tạp $\\mathcal{O}(n)$.",
                "option_a": "Đúng",
                "option_b": "Sai",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "TRUE",
                "tolerance": 0.0,
                "unit": None,
                "difficulty": "MEDIUM",
                "weight": 1.0,
                "hint": "Nếu lượt đầu tiên không có cặp phần tử kề nhau nào nghịch thế thì cờ `swapped` mang giá trị gì?",
                "explanation": "Đúng. Khi mảng đã tăng dần, lượt duyệt đầu thực hiện $n-1$ phép so sánh, không xảy ra hoán vị nào nên cờ dừng sớm kết thúc thuật toán ngay.",
            },
            {
                "question_type": "MCQ",
                "content": "Cho mảng `A = [2, 5, 8, 12, 16, 23, 38]` (chỉ số từ 0 đến 6). Khi tìm khóa $K = 23$, giá trị phần tử ở bước kiểm tra đầu tiên và bước thứ hai lần lượt là:",
                "option_a": "12 rồi 23",
                "option_b": "8 rồi 16",
                "option_c": "12 rồi 16",
                "option_d": "16 rồi 23",
                "correct_option": "A",
                "expected_answer": None,
                "tolerance": 0.0,
                "unit": None,
                "difficulty": "HARD",
                "weight": 2.0,
                "hint": "Bước 1: `left=0, right=6 => mid=3`. Bước 2: `left=4, right=6 => mid=5`.",
                "explanation": "Bước 1: `mid = (0+6)//2 = 3`, `A[3] = 12 < 23` nên cập nhật `left = 4`. Bước 2: `mid = (4+6)//2 = 5`, `A[5] = 23` (tìm thấy).",
            },
        ],
    ),
    (
        "Bài 7: Định luật Ohm và tính toán cầu phân áp cho cảm biến",
        "Thực hành Kỹ thuật: Mạch phân áp cảm biến & Logic số",
        20,
        5.5,
        [
            {
                "question_type": "NUMERIC",
                "content": "Mạch cầu phân áp dùng nguồn $U_{\\text{in}} = 5\\text{ V}$ gồm $R_1 = 10\\text{ k}\\Omega$ mắc nối tiếp với quang trở $R_2 = 15\\text{ k}\\Omega$. Tính điện áp ngõ ra $U_{\\text{out}}$ trên hai đầu $R_2$.",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "3.0",
                "tolerance": 0.05,
                "unit": "V",
                "difficulty": "EASY",
                "weight": 1.5,
                "hint": "Áp dụng công thức $U_{\\text{out}} = U_{\\text{in}} \\cdot \\frac{R_2}{R_1 + R_2}$.",
                "explanation": "$U_{\\text{out}} = 5 \\times \\frac{15}{10 + 15} = 5 \\times 0,6 = 3,0\\text{ V}$.",
            },
            {
                "question_type": "NUMERIC",
                "content": "Đặt hiệu điện thế $U = 12\\text{ V}$ vào hai đầu điện trở $R = 48\\,\\Omega$. Cường độ dòng điện $I$ chạy qua điện trở bằng bao nhiêu?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "0.25",
                "tolerance": 0.01,
                "unit": "A",
                "difficulty": "EASY",
                "weight": 1.0,
                "hint": "Dùng định luật Ohm $I = \\frac{U}{R}$.",
                "explanation": "Theo định luật Ohm: $I = \\frac{12}{48} = 0,25\\text{ A}$.",
            },
            {
                "question_type": "FILL_BLANK",
                "content": "Trong bộ cộng nửa (Half Adder), bit nhớ ngõ ra $C_{\\text{out}}$ của hai ngõ vào $A, B$ được tạo bởi cổng logic cơ bản nào?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "AND|cổng AND|cong AND",
                "tolerance": 0.0,
                "unit": None,
                "difficulty": "MEDIUM",
                "weight": 1.5,
                "hint": "Bit nhớ chỉ bằng 1 khi cả $A = 1$ và $B = 1$.",
                "explanation": "Trong bộ cộng nửa, $S = A \\oplus B$ (cổng XOR) còn bit nhớ $C_{\\text{out}} = A \\cdot B$ dùng cổng AND.",
            },
            {
                "question_type": "TRUE_FALSE",
                "content": "Nhận định sau Đúng hay Sai: Khi hai điện trở $R_1$ và $R_2$ mắc nối tiếp, cường độ dòng điện chạy qua điện trở có giá trị nhỏ hơn sẽ lớn hơn.",
                "option_a": "Đúng",
                "option_b": "Sai",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "B",
                "expected_answer": "FALSE",
                "tolerance": 0.0,
                "unit": None,
                "difficulty": "EASY",
                "weight": 1.0,
                "hint": "Nhớ lại tính chất dòng điện trong đoạn mạch nối tiếp không phân nhánh.",
                "explanation": "Sai. Trong đoạn mạch mắc nối tiếp, cường độ dòng điện tại mọi vị trí là như nhau ($I = I_1 = I_2$).",
            },
            {
                "question_type": "MCQ",
                "content": "Với biểu thức Boole $Y = \\overline{A \\cdot B}$, khi $A = 1$ và $B = 1$ thì trạng thái ngõ ra $Y$ bằng:",
                "option_a": "0",
                "option_b": "1",
                "option_c": "Giữ nguyên trạng thái trước",
                "option_d": "Dao động tuần hoàn",
                "correct_option": "A",
                "expected_answer": None,
                "tolerance": 0.0,
                "unit": None,
                "difficulty": "MEDIUM",
                "weight": 1.0,
                "hint": "Tính $A \\cdot B$ trước rồi lấy phép đảo NOT.",
                "explanation": "Ta có $1 \\cdot 1 = 1$, lấy đảo thu được $Y = \\overline{1} = 0$ (đây chính là cổng NAND).",
            },
        ],
    ),
    (
        "Bài 9: Định luật bảo toàn cơ năng trong trường trọng lực",
        "Đề tổng hợp Khoa học & Toán ứng dụng: Ném xiên – Cơ năng – Dao động",
        25,
        6.0,
        [
            {
                "question_type": "NUMERIC",
                "content": "Ném xiên một vật từ mặt đất với vận tốc đầu $v_0 = 30\\text{ m/s}$ dưới góc $\\alpha = 45^\\circ$, lấy $g = 9,8\\text{ m/s}^2$. Tầm ném xa $L$ trên mặt phẳng ngang bằng bao nhiêu (làm tròn đến chữ số thập phân thứ hai)?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "91.84",
                "tolerance": 0.5,
                "unit": "m",
                "difficulty": "MEDIUM",
                "weight": 1.5,
                "hint": "Thay $v_0 = 30$, $\\sin(90^\\circ) = 1$, $g = 9,8$ vào $L = \\frac{v_0^2 \\sin(2\\alpha)}{g}$.",
                "explanation": "$L = \\frac{30^2 \\cdot \\sin 90^\\circ}{9,8} = \\frac{900}{9,8} \\approx 91,84\\text{ m}$.",
            },
            {
                "question_type": "NUMERIC",
                "content": "Thả rơi tự do ($v_0 = 0$) một vật từ độ cao $h_0 = 20\\text{ m}$ so với mặt đất tại nơi có $g = 10\\text{ m/s}^2$. Tốc độ của vật ngay trước khi chạm đất bằng bao nhiêu?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "20",
                "tolerance": 0.1,
                "unit": "m/s",
                "difficulty": "EASY",
                "weight": 1.0,
                "hint": "Áp dụng bảo toàn cơ năng $v = \\sqrt{2 g h_0}$.",
                "explanation": "Theo định luật bảo toàn cơ năng: $v = \\sqrt{2 \\cdot 10 \\cdot 20} = \\sqrt{400} = 20\\text{ m/s}$.",
            },
            {
                "question_type": "NUMERIC",
                "content": "Một vật dao động điều hòa theo phương trình $x = 5\\cos(4\\pi t)\\text{ (cm)}$. Tần số dao động $f$ của vật bằng bao nhiêu?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "2",
                "tolerance": 0.01,
                "unit": "Hz",
                "difficulty": "EASY",
                "weight": 1.0,
                "hint": "So sánh với $x = A\\cos(\\omega t + \\varphi)$ để tìm $\\omega = 4\\pi$, sau đó tính $f = \\frac{\\omega}{2\\pi}$.",
                "explanation": "Ta có $\\omega = 4\\pi\\text{ rad/s} \\implies f = \\frac{4\\pi}{2\\pi} = 2\\text{ Hz}$.",
            },
            {
                "question_type": "FILL_BLANK",
                "content": "Hoàn thiện tên định luật vật lý: Khi vật chỉ chịu tác dụng của trọng lực (lực thế), đại lượng tổng động năng và thế năng được bảo toàn gọi là gì?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "cơ năng|co nang|cơ năng toàn phần",
                "tolerance": 0.0,
                "unit": None,
                "difficulty": "EASY",
                "weight": 1.0,
                "hint": "Tổng $W_{\\text{đ}} + W_{\\text{t}}$ trong cơ học cổ điển.",
                "explanation": "Tổng động năng và thế năng của vật gọi là cơ năng ($W = W_{\\text{đ}} + W_{\\text{t}}$).",
            },
            {
                "question_type": "TRUE_FALSE",
                "content": "Nhận định sau Đúng hay Sai: Bỏ qua sức cản không khí, hai viên bi bằng sắt và bằng nhôm có khối lượng khác nhau được thả rơi tự do từ cùng độ cao $h_0$ sẽ chạm đất với cùng một tốc độ.",
                "option_a": "Đúng",
                "option_b": "Sai",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "TRUE",
                "tolerance": 0.0,
                "unit": None,
                "difficulty": "MEDIUM",
                "weight": 1.0,
                "hint": "Kiểm tra xem khối lượng $m$ có bị giản ước ở hai vế phương trình $mgh_0 = \\frac{1}{2}mv^2$ không.",
                "explanation": "Đúng. Từ $mgh_0 = \\frac{1}{2}mv^2$ suy ra $v = \\sqrt{2gh_0}$, hoàn toàn độc lập với khối lượng $m$.",
            },
            {
                "question_type": "NUMERIC",
                "content": "Cho Parabol $(P): y = x^2 - 6x + 5$. Hoành độ đỉnh $x_I$ của Parabol bằng bao nhiêu?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "3",
                "tolerance": 0.01,
                "unit": None,
                "difficulty": "EASY",
                "weight": 1.0,
                "hint": "Tính $x_I = -\\frac{b}{2a}$ với $a = 1, b = -6$.",
                "explanation": "Hoành độ đỉnh của Parabol là $x_I = -\\frac{-6}{2 \\cdot 1} = 3$.",
            },
            {
                "question_type": "MCQ",
                "content": "Hệ số nhiệt độ Van't Hoff của một phản ứng hóa học là $\\gamma = 3$. Nếu tăng nhiệt độ từ $20^\\circ\\text{C}$ lên $50^\\circ\\text{C}$ thì tốc độ phản ứng tăng lên bao nhiêu lần?",
                "option_a": "9 lần",
                "option_b": "18 lần",
                "option_c": "27 lần",
                "option_d": "81 lần",
                "correct_option": "C",
                "expected_answer": None,
                "tolerance": 0.0,
                "unit": None,
                "difficulty": "HARD",
                "weight": 2.0,
                "hint": "Áp dụng $\\frac{v_2}{v_1} = \\gamma^{\\frac{50 - 20}{10}}$.",
                "explanation": "Độ tăng nhiệt độ là $30^\\circ\\text{C}$, suy ra tốc độ tăng $\\gamma^{30/10} = 3^3 = 27$ lần.",
            },
        ],
    ),
]


def seed_v2_learning_content(conn: sqlite3.Connection) -> None:
    """Nâng cấp nội dung LaTeX cho 4 bài gốc và bổ sung chủ đề/bài học/đề thi đa định dạng v2."""
    # 1. Nâng cấp Markdown + LaTeX cho 4 bài gốc nếu vẫn còn ở bản tóm tắt 2 dòng ban đầu
    for lesson_id, rich_md in LESSON_MARKDOWN_UPGRADES.items():
        row = conn.execute(
            "SELECT content_md FROM lessons WHERE lesson_id = ?", (lesson_id,)
        ).fetchone()
        if row and len(row["content_md"] or "") < 180:
            conn.execute(
                "UPDATE lessons SET content_md = ? WHERE lesson_id = ?", (rich_md, lesson_id)
            )

    # 2. Gắn gợi ý (hint) cho 7 câu hỏi gốc nếu chưa có
    for qid, hint_text in QUESTION_HINTS_SEED.items():
        conn.execute(
            "UPDATE questions SET hint = ? WHERE question_id = ? AND (hint IS NULL OR hint = '')",
            (hint_text, qid),
        )

    # 3. Bổ sung chủ đề mới (idempotent nhờ kiểm tra subject_id + title)
    for subject_id, title, grade, diff, goal, order in NEW_TOPICS_V2:
        exists = conn.execute(
            "SELECT topic_id FROM topics WHERE subject_id = ? AND title = ?",
            (subject_id, title),
        ).fetchone()
        if not exists:
            conn.execute(
                """
                INSERT INTO topics (subject_id, title, grade_level, difficulty, learning_goal, display_order)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (subject_id, title, grade, diff, goal, order),
            )

    # 4. Bổ sung 5 bài học mới (phủ đầy phân môn TECH vốn chưa có bài học)
    for topic_title, author_id, lesson_title, content_md, duration, status in NEW_LESSONS_V2:
        topic_row = conn.execute(
            "SELECT topic_id FROM topics WHERE title = ?", (topic_title,)
        ).fetchone()
        if not topic_row:
            continue
        exists = conn.execute(
            "SELECT lesson_id FROM lessons WHERE title = ?", (lesson_title,)
        ).fetchone()
        if not exists:
            conn.execute(
                """
                INSERT INTO lessons (topic_id, author_id, title, content_md, duration_min, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (topic_row["topic_id"], author_id, lesson_title, content_md, duration, status),
            )

    # 5. Gắn phòng mô phỏng đồ thị độ phức tạp cho bài Công nghệ #5 nếu chưa có
    tech_lesson = conn.execute(
        "SELECT lesson_id FROM lessons WHERE title = ?",
        ("Bài 5: Tìm kiếm nhị phân (Binary Search) và độ phức tạp O(log n)",),
    ).fetchone()
    if tech_lesson:
        sim_exists = conn.execute(
            "SELECT sim_id FROM simulations WHERE lesson_id = ?", (tech_lesson["lesson_id"],)
        ).fetchone()
        if not sim_exists:
            conn.execute(
                """
                INSERT INTO simulations (lesson_id, sim_type, title, default_params, guide_text)
                VALUES (?, 'GRAPH_FUNCTION', ?, ?, ?)
                """,
                (
                    tech_lesson["lesson_id"],
                    "Khảo sát hàm chi phí bậc hai O(n^2) so với tuyến tính",
                    '{"a":{"min":-5,"max":5,"default":0.5},"b":{"min":-10,"max":10,"default":1},"c":{"min":-10,"max":10,"default":0}}',
                    "Thay đổi hệ số bậc hai a để quan sát tốc độ tăng chi phí tính toán khi kích thước dữ liệu x lớn dần.",
                ),
            )

    # 6. Bổ sung 3 bộ đề đa định dạng (MCQ + NUMERIC + FILL_BLANK + TRUE_FALSE)
    for lesson_title, quiz_title, time_limit, pass_score, question_items in NEW_QUIZZES_V2:
        lesson_row = conn.execute(
            "SELECT lesson_id FROM lessons WHERE title = ?", (lesson_title,)
        ).fetchone()
        if not lesson_row:
            continue
        existing_quiz = conn.execute(
            "SELECT quiz_id FROM quizzes WHERE title = ?", (quiz_title,)
        ).fetchone()
        if existing_quiz:
            continue
        cur = conn.execute(
            """
            INSERT INTO quizzes (lesson_id, title, time_limit_min, pass_score, is_active)
            VALUES (?, ?, ?, ?, 1)
            """,
            (lesson_row["lesson_id"], quiz_title, time_limit, pass_score),
        )
        new_quiz_id = cur.lastrowid
        for q in question_items:
            conn.execute(
                """
                INSERT INTO questions (
                    quiz_id, content, option_a, option_b, option_c, option_d,
                    correct_option, difficulty, weight, explanation,
                    question_type, expected_answer, tolerance, unit, hint
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_quiz_id,
                    q["content"],
                    q["option_a"],
                    q["option_b"],
                    q["option_c"],
                    q["option_d"],
                    q["correct_option"],
                    q["difficulty"],
                    q["weight"],
                    q["explanation"],
                    q["question_type"],
                    q["expected_answer"],
                    q["tolerance"],
                    q["unit"],
                    q["hint"],
                ),
            )

    conn.commit()
