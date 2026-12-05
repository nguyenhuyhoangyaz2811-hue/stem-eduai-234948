"""
Kho học liệu Coding Academy V6.0 — Phần A: Python, C và C++ (12 bài học, 26 bài tập thực hành).
Mỗi nhánh gồm đủ 4 chặng: Tiểu học (PRIMARY) -> THCS (MIDDLE) -> THPT (HIGH) -> Đại học (UNIVERSITY).
"""

from __future__ import annotations

TRACKS_A_LESSONS = [
    # =========================================================================
    # NHÁNH 1: PYTHON (4 BÀI: PRIMARY -> MIDDLE -> HIGH -> UNIVERSITY)
    # =========================================================================
    {
        "track_slug": "python",
        "slug": "py-01-print-va-bien",
        "level_code": "PRIMARY",
        "order_index": 1,
        "title": "Lệnh print và Biến — Chiếc hộp nhớ của máy tính",
        "duration_min": 15,
        "summary": "Hiểu máy tính thực thi lệnh theo thứ tự từ trên xuống, dùng biến để cất dữ liệu và in kết quả bằng print().",
        "diagram_type": "VARIABLE_BOX",
        "theory_md": (
            "### 1. Chương trình là chuỗi chỉ dẫn từng bước\n"
            "Máy tính không tự đoán ý người dùng — nó đọc và làm theo **từng dòng lệnh từ trên xuống dưới**.\n\n"
            "### 2. Biến (Variable) giống chiếc hộp có nhãn\n"
            "- Khi viết `tuoi = 10`, Python tạo một chiếc hộp gắn nhãn `tuoi` rồi đặt số `10` vào bên trong.\n"
            "- Dấu `=` trong lập trình **không phải so sánh bằng nhau**, mà là **lệnh gán** (đặt giá trị bên phải vào hộp bên trái).\n"
            "- Nếu sau đó viết `tuoi = tuoi + 1`, máy tính lấy giá trị cũ `10`, cộng thêm `1` thành `11` rồi cất lại vào chính hộp `tuoi`.\n\n"
            "### 3. Lệnh `print(...)` hiển thị ra màn hình\n"
            "Chữ viết phải đặt trong cặp dấu nháy `\"...\"` (gọi là **chuỗi — string**), còn tên biến viết trực tiếp không có dấu nháy."
        ),
        "example_code": (
            "ten = \"Minh\"\n"
            "diem = 8\n"
            "diem = diem + 2\n"
            "print(\"Xin chào\", ten)\n"
            "print(\"Điểm mới:\", diem)"
        ),
        "trace_steps": [
            {
                "line": 1,
                "explain": "Tạo biến tên `ten` và cất chuỗi \"Minh\" vào hộp nhớ.",
                "variables": {"ten": "\"Minh\""},
                "output": [],
            },
            {
                "line": 2,
                "explain": "Tạo biến `diem` mang kiểu số nguyên và lưu giá trị ban đầu là 8.",
                "variables": {"ten": "\"Minh\"", "diem": "8"},
                "output": [],
            },
            {
                "line": 3,
                "explain": "Tính vế phải trước: 8 + 2 = 10, sau đó ghi đè 10 vào lại biến `diem`.",
                "variables": {"ten": "\"Minh\"", "diem": "10"},
                "output": [],
            },
            {
                "line": 4,
                "explain": "In dòng thứ nhất; dấu phẩy trong print() tự chèn 1 dấu cách giữa hai phần.",
                "variables": {"ten": "\"Minh\"", "diem": "10"},
                "output": ["Xin chào Minh"],
            },
            {
                "line": 5,
                "explain": "Lấy giá trị mới nhất của `diem` (10) để in ra màn hình.",
                "variables": {"ten": "\"Minh\"", "diem": "10"},
                "output": ["Xin chào Minh", "Điểm mới: 10"],
            },
        ],
        "why_written": (
            "Ta đặt chữ `\"Minh\"` trong dấu nháy kép để Python biết đây là văn bản chứ không phải tên một biến. "
            "Ngược lại, `diem` không đặt trong nháy để Python mở chiếc hộp mang tên `diem` lấy con số bên trong."
        ),
        "why_output": (
            "Dòng 3 đã cập nhật `diem` từ 8 lên 10 trước khi chạy dòng 5. Vì máy tính chạy tuần tự từ trên xuống, "
            "lệnh `print` ở dòng 5 luôn đọc giá trị mới nhất đang nằm trong hộp `diem` là `10`."
        ),
        "common_pitfall": (
            "Hay gõ `print(\"diem\")` khiến màn hình in ra đúng chữ `diem` thay vì số `10`. "
            "Cách sửa: bỏ dấu nháy quanh tên biến → `print(diem)`."
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Đọc đoạn code Python sau và cho biết màn hình sẽ in ra **con số nào**?",
                "starter_code": "a = 5\nb = 3\na = a + b\nprint(a)",
                "expected_answers": ["8"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Chạy từng dòng: đầu tiên a = 5, b = 3. Tới dòng 3, tính a + b rồi cất lại vào a.",
                "solution_code": "8",
                "why_solution": "Ta theo dõi giá trị của từng biến qua mỗi bước gán thay vì đoán trực giác.",
                "why_result": "Dòng 1: a = 5. Dòng 2: b = 3. Dòng 3: a = 5 + 3 = 8. Do đó dòng 4 in ra đúng số 8.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền **1 dòng lệnh** vào chỗ trống để in ra dòng chữ `Chào STEM` (chú ý dấu nháy).",
                "starter_code": "loi_chao = \"Chào STEM\"\n___",
                "expected_answers": ["print(loi_chao)", "print(\"Chào STEM\")", "print('Chào STEM')"],
                "validation_rules": {"normalize": "code_compact"},
                "hint_text": "Dùng hàm `print(...)` và truyền tên biến `loi_chao` vào bên trong ngoặc tròn.",
                "solution_code": "print(loi_chao)",
                "why_solution": "Truyền trực tiếp tên biến `loi_chao` giúp tái sử dụng dữ liệu mà không phải gõ lại chuỗi nhiều lần.",
                "why_result": "Python đọc giá trị \"Chào STEM\" đang lưu trong biến `loi_chao` và xuất nguyên vẹn ra màn hình.",
            },
            {
                "order_index": 3,
                "exercise_type": "FIX_BUG",
                "prompt_md": "Đoạn code dưới muốn in số `12` nhưng lại in ra chữ `so_keo`. Hãy viết lại **dòng lệnh đúng**.",
                "starter_code": "so_keo = 12\nprint(\"so_keo\")",
                "expected_answers": ["print(so_keo)"],
                "validation_rules": {"normalize": "code_compact"},
                "hint_text": "Dấu nháy kép biến `so_keo` thành chuỗi ký tự thường. Hãy bỏ cặp dấu nháy đó đi.",
                "solution_code": "print(so_keo)",
                "why_solution": "Không đặt dấu nháy quanh tên biến để Python tra cứu giá trị trong bộ nhớ thay vì in văn bản cố định.",
                "why_result": "Khi bỏ dấu nháy, `print(so_keo)` truy xuất hộp `so_keo` và hiển thị chính xác `12`.",
            },
        ],
    },
    {
        "track_slug": "python",
        "slug": "py-02-re-nhanh-va-vong-lap",
        "level_code": "MIDDLE",
        "order_index": 2,
        "title": "Rẽ nhánh if/elif/else và Vòng lặp for trong Python",
        "duration_min": 20,
        "summary": "Điều khiển luồng chương trình bằng câu lệnh điều kiện và lặp tự động qua dãy số với range().",
        "diagram_type": "FLOWCHART_IF",
        "theory_md": (
            "### 1. Rẽ nhánh `if / elif / else`\n"
            "Giúp chương trình ra quyết định giống con người. Python dùng **dấu hai chấm `:`** và **thụt lề 4 khoảng trắng** "
            "để xác định khối lệnh nằm bên trong nhánh điều kiện.\n\n"
            "### 2. Vòng lặp `for` với `range(start, stop)`\n"
            "- `range(1, 5)` sinh các số `1, 2, 3, 4` (**lấy đầu, bỏ cuối** — không bao gồm `5`).\n"
            "- Kết hợp `for` và `if` cho phép lọc dữ liệu hoặc tính tổng có điều kiện rất gọn."
        ),
        "example_code": (
            "tong = 0\n"
            "for i in range(1, 5):\n"
            "    if i % 2 == 0:\n"
            "        tong = tong + i\n"
            "print(tong)"
        ),
        "trace_steps": [
            {
                "line": 1,
                "explain": "Khởi tạo biến tích lũy `tong = 0` trước khi vào vòng lặp.",
                "variables": {"tong": "0"},
                "output": [],
            },
            {
                "line": 2,
                "explain": "Vòng 1: `i = 1`. Kiểm tra `1 % 2 == 0` → Sai, bỏ qua dòng cộng.",
                "variables": {"tong": "0", "i": "1"},
                "output": [],
            },
            {
                "line": 4,
                "explain": "Vòng 2: `i = 2`. `2 % 2 == 0` → Đúng! Cập nhật `tong = 0 + 2 = 2`.",
                "variables": {"tong": "2", "i": "2"},
                "output": [],
            },
            {
                "line": 2,
                "explain": "Vòng 3: `i = 3`. `3 % 2 == 0` → Sai, giữ nguyên `tong = 2`.",
                "variables": {"tong": "2", "i": "3"},
                "output": [],
            },
            {
                "line": 4,
                "explain": "Vòng 4: `i = 4`. `4 % 2 == 0` → Đúng! Cập nhật `tong = 2 + 4 = 6`. Hết `range(1, 5)`.",
                "variables": {"tong": "6", "i": "4"},
                "output": [],
            },
            {
                "line": 5,
                "explain": "Thoát vòng lặp, in kết quả cuối cùng của `tong` là 6.",
                "variables": {"tong": "6", "i": "4"},
                "output": ["6"],
            },
        ],
        "why_written": (
            "Python chọn quy tắc thụt lề bắt buộc thay cho dấu ngoặc nhọn `{}` để mã nguồn luôn thẳng hàng, dễ đọc. "
            "Còn `range(1, 5)` dừng trước 5 giúp số phần tử đúng bằng `5 - 1 = 4`, thuận tiện khớp chỉ số bắt đầu từ 0."
        ),
        "why_output": (
            "Trong 4 số `{1, 2, 3, 4}`, chỉ có 2 số chẵn là `2` và `4` thỏa `i % 2 == 0`. "
            "Vì vậy `tong` lần lượt tăng `0 → 2 → 6` và in ra `6`."
        ),
        "common_pitfall": (
            "Viết nhầm `if i % 2 = 0:` (1 dấu `=`) thay vì `==` (2 dấu `=`), hoặc quên dấu `:` cuối dòng `for`/`if`."
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Đoạn code dưới đây in ra kết quả là gì?",
                "starter_code": "s = 0\nfor k in range(1, 4):\n    s += k\nprint(s)",
                "expected_answers": ["6"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "`range(1, 4)` chỉ chạy qua các số 1, 2, 3 (không có số 4).",
                "solution_code": "6",
                "why_solution": "Nhớ quy tắc nửa mở `[start, stop)` của `range()` để không đếm thừa phần tử cuối.",
                "why_result": "`k` nhận lần lượt 1, 2, 3 nên `s = 0 + 1 + 2 + 3 = 6`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền phần điều kiện vào chỗ trống để kiểm tra biến `n` là **số dương** (lớn hơn 0).",
                "starter_code": "if ___:\n    print(\"Dương\")",
                "expected_answers": ["n > 0", "0 < n"],
                "validation_rules": {"normalize": "code_compact"},
                "hint_text": "Dùng toán tử so sánh lớn hơn `>` giữa `n` và `0`.",
                "solution_code": "n > 0",
                "why_solution": "Biểu thức `n > 0` trả về `True` khi và chỉ khi `n` lớn hơn hẳn 0 (số 0 không phải số dương).",
                "why_result": "Khi `n > 0` đúng, Python bước vào khối thụt lề bên trong và in ra \"Dương\".",
            },
        ],
    },
    {
        "track_slug": "python",
        "slug": "py-03-ham-va-danh-sach",
        "level_code": "HIGH",
        "order_index": 3,
        "title": "Hàm (def), Danh sách (list) và Xử lý Chuỗi",
        "duration_min": 25,
        "summary": "Đóng gói thuật toán bằng hàm trả về giá trị, thao tác chỉ số list và duyệt dữ liệu sạch.",
        "diagram_type": "ARRAY_INDEX",
        "theory_md": (
            "### 1. Danh sách `list` đánh chỉ số từ `0`\n"
            "Với `ds = [7, 9, 6, 10]`, phần tử đầu tiên là `ds[0] = 7` và phần tử cuối cùng là `ds[-1] = 10`.\n\n"
            "### 2. Hàm `def` và từ khóa `return`\n"
            "- **Hàm** giúp chia bài toán lớn thành khối nhỏ tái sử dụng được nhiều lần.\n"
            "- `return` gửi kết quả về cho nơi gọi hàm và kết thúc hàm ngay lập tức (khác với `print` chỉ hiện lên màn hình)."
        ),
        "example_code": (
            "def dem_dat(diem_list):\n"
            "    dem = 0\n"
            "    for d in diem_list:\n"
            "        if d >= 8:\n"
            "            dem += 1\n"
            "    return dem\n\n"
            "kq = dem_dat([7, 9, 8, 6])\n"
            "print(kq)"
        ),
        "trace_steps": [
            {
                "line": 1,
                "explain": "Định nghĩa hàm `dem_dat(diem_list)` — chưa chạy thân hàm cho tới khi được gọi.",
                "variables": {"dem_dat": "<function>"},
                "output": [],
            },
            {
                "line": 8,
                "explain": "Gọi `dem_dat([7, 9, 8, 6])`, truyền danh sách 4 điểm vào tham số `diem_list`.",
                "variables": {"diem_list": "[7, 9, 8, 6]", "dem": "0"},
                "output": [],
            },
            {
                "line": 4,
                "explain": "Duyệt qua từng phần tử: 7 (<8), 9 (>=8 → dem=1), 8 (>=8 → dem=2), 6 (<8).",
                "variables": {"diem_list": "[7, 9, 8, 6]", "dem": "2"},
                "output": [],
            },
            {
                "line": 6,
                "explain": "`return 2` trả kết quả về biến `kq` tại dòng 8.",
                "variables": {"kq": "2"},
                "output": [],
            },
            {
                "line": 9,
                "explain": "In giá trị của `kq` là 2.",
                "variables": {"kq": "2"},
                "output": ["2"],
            },
        ],
        "why_written": (
            "Ta dùng `return dem` thay vì `print(dem)` bên trong hàm để giá trị `2` có thể lưu vào biến `kq`, "
            "cộng tiếp hoặc đưa vào tính toán khác. Tách tính toán khỏi hiển thị là nguyên tắc vàng trong kỹ thuật phần mềm."
        ),
        "why_output": (
            "Danh sách `[7, 9, 8, 6]` có hai phần tử thỏa điều kiện `d >= 8` là `9` và `8`. "
            "Hàm trả về `2`, gán vào `kq`, nên lệnh `print(kq)` in ra `2`."
        ),
        "common_pitfall": (
            "Quên `return` trong hàm khiến biến nhận về giá trị `None`, hoặc truy cập `ds[len(ds)]` gây lỗi `IndexError`."
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Cho danh sách `nums = [4, 7, 11, 15]`. Kết quả in ra là bao nhiêu?",
                "starter_code": "nums = [4, 7, 11, 15]\nprint(nums[1] + nums[-1])",
                "expected_answers": ["22"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "`nums[0]` là 4 nên `nums[1]` là 7; chỉ số âm `-1` lấy phần tử cuối cùng của danh sách.",
                "solution_code": "22",
                "why_solution": "Hiểu chỉ số bắt đầu từ 0 và chỉ số âm `-1` giúp truy cập hai đầu mảng không cần tính `len(nums) - 1`.",
                "why_result": "`nums[1] = 7` và `nums[-1] = 15`, tổng bằng `7 + 15 = 22`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FIX_BUG",
                "prompt_md": "Hàm `binh_phuong(x)` bị thiếu lệnh trả về nên `print(binh_phuong(5))` in `None`. Viết dòng lệnh cần thay vào dòng 2.",
                "starter_code": "def binh_phuong(x):\n    ket_qua = x * x  # Thiếu return!\nprint(binh_phuong(5))",
                "expected_answers": ["return x * x", "return x ** 2", "return x*x", "return x**2"],
                "validation_rules": {"normalize": "code_compact"},
                "hint_text": "Dùng từ khóa `return` để trả kết quả bình phương của `x`.",
                "solution_code": "return x * x",
                "why_solution": "Mọi hàm tính toán phải dùng `return` để trả giá trị ra ngoài phạm vi cục bộ của hàm.",
                "why_result": "Khi gọi `binh_phuong(5)`, hàm trả về `25` thay vì `None`, và `print` hiển thị `25`.",
            },
        ],
    },
    {
        "track_slug": "python",
        "slug": "py-04-oop-va-de-quy",
        "level_code": "UNIVERSITY",
        "order_index": 4,
        "title": "Lập trình Hướng đối tượng (Class) và Từ điển (dict)",
        "duration_min": 30,
        "summary": "Xây dựng lớp đối tượng với __init__, phương thức thao tác trạng thái và tra cứu O(1) với dict.",
        "diagram_type": "OOP_CLASS_OBJECT",
        "theory_md": (
            "### 1. Lớp `class` và đối tượng `object`\n"
            "- `class` là bản thiết kế quy định dữ liệu (**thuộc tính**) và hành vi (**phương thức**).\n"
            "- `__init__(self, ...)` tự động chạy mỗi khi tạo đối tượng mới; `self` trỏ tới **chính đối tượng đang được thao tác**.\n\n"
            "### 2. Từ điển `dict` tra cứu tức thời $O(1)$\n"
            "Lưu cặp `khóa: giá trị` bằng bảng băm (hash table), giúp tìm kiếm điểm theo tên học sinh nhanh vượt trội so với duyệt danh sách $O(n)$."
        ),
        "example_code": (
            "class HocSinh:\n"
            "    def __init__(self, ten, diem):\n"
            "        self.ten = ten\n"
            "        self.diem = diem\n"
            "    def cong_diem(self, bonus):\n"
            "        self.diem += bonus\n\n"
            "hs = HocSinh(\"An\", 7.5)\n"
            "hs.cong_diem(1.5)\n"
            "print(hs.ten, hs.diem)"
        ),
        "trace_steps": [
            {
                "line": 1,
                "explain": "Đăng ký khuôn mẫu `class HocSinh` gồm hàm khởi tạo `__init__` và phương thức `cong_diem`.",
                "variables": {"HocSinh": "<class>"},
                "output": [],
            },
            {
                "line": 8,
                "explain": "Khởi tạo đối tượng `hs`: gọi `__init__(hs, \"An\", 7.5)` gán thuộc tính riêng cho `hs`.",
                "variables": {"hs.ten": "\"An\"", "hs.diem": "7.5"},
                "output": [],
            },
            {
                "line": 9,
                "explain": "Gọi `hs.cong_diem(1.5)`: Python tự truyền `hs` vào `self`, cập nhật `hs.diem = 7.5 + 1.5 = 9.0`.",
                "variables": {"hs.ten": "\"An\"", "hs.diem": "9.0"},
                "output": [],
            },
            {
                "line": 10,
                "explain": "Đọc hai thuộc tính trên đối tượng `hs` và in ra màn hình.",
                "variables": {"hs.ten": "\"An\"", "hs.diem": "9.0"},
                "output": ["An 9.0"],
            },
        ],
        "why_written": (
            "Tham số `self` là bắt buộc trong mọi phương thức của lớp Python để phân biệt thuộc tính của đối tượng `hs1` "
            "với `hs2` cùng sinh ra từ một `class`. Gom dữ liệu và hàm xử lý vào cùng đối tượng giúp mã nguồn lớn dễ bảo trì."
        ),
        "why_output": (
            "Sau khi khởi tạo `hs.diem = 7.5`, phương thức `cong_diem(1.5)` thay đổi trực tiếp trạng thái bên trong `hs` "
            "lên `9.0` (kiểu số thực `float`), nên dòng cuối in `An 9.0`."
        ),
        "common_pitfall": (
            "Quên tham số `self` khi khai báo phương thức trong class gây lỗi `TypeError: takes 1 positional argument but 2 were given`."
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Cho từ điển điểm STEM bên dưới. Kết quả in ra là gì?",
                "starter_code": "bang = {\"Toan\": 9, \"Ly\": 8}\nbang[\"Ly\"] = 9\nprint(bang[\"Toan\"] + bang[\"Ly\"])",
                "expected_answers": ["18"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Khóa trong `dict` là duy nhất: gán lại `bang[\"Ly\"] = 9` sẽ ghi đè giá trị cũ `8`.",
                "solution_code": "18",
                "why_solution": "Từ điển lưu mỗi khóa đúng 1 giá trị mới nhất và tra cứu trực tiếp theo tên khóa.",
                "why_result": "`bang[\"Toan\"]` là 9 và `bang[\"Ly\"]` sau cập nhật là 9, nên `9 + 9 = 18`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Hoàn thiện dòng lệnh gán thuộc tính `ten` bên trong `__init__` của lớp `Robot`.",
                "starter_code": "class Robot:\n    def __init__(self, ten):\n        ___ = ten",
                "expected_answers": ["self.ten"],
                "validation_rules": {"normalize": "code_compact"},
                "hint_text": "Gắn thuộc tính lên chính đối tượng hiện tại thông qua `self.`.",
                "solution_code": "self.ten",
                "why_solution": "Nếu chỉ viết `ten = ten`, biến sẽ biến mất ngay khi kết thúc `__init__`; phải gắn vào `self.ten` để lưu lâu dài trên đối tượng.",
                "why_result": "Sau khi tạo `r = Robot(\"Arm-2D\")`, ta có thể truy cập `r.ten` ở bất kỳ đâu.",
            },
        ],
    },
    # =========================================================================
    # NHÁNH 2: NGÔN NGỮ C (4 BÀI: PRIMARY -> MIDDLE -> HIGH -> UNIVERSITY)
    # =========================================================================
    {
        "track_slug": "c",
        "slug": "c-01-main-va-printf",
        "level_code": "PRIMARY",
        "order_index": 1,
        "title": "Cấu trúc main(), Biến kiểu int và Lệnh printf đầu tiên",
        "duration_min": 15,
        "summary": "Nắm bộ khung chuẩn của chương trình C, khai báo kiểu dữ liệu trước khi dùng và in giá trị bằng printf.",
        "diagram_type": "VARIABLE_BOX",
        "theory_md": (
            "### 1. Điểm bắt đầu `int main()`\n"
            "Mọi chương trình C đều khởi chạy từ hàm `main()`. Dòng `#include <stdio.h>` nạp thư viện chuẩn để dùng lệnh in `printf`.\n\n"
            "### 2. Khai báo rõ kiểu dữ liệu và kết thúc bằng `;`\n"
            "- Trong C, trước khi dùng chiếc hộp `tuoi`, bạn phải nói rõ kích thước hộp (ví dụ `int` cho số nguyên).\n"
            "- Dấu chấm phẩy `;` báo cho trình biên dịch biết câu lệnh đã kết thúc.\n"
            "- Đặc tả `%d` trong `printf` là vị trí giữ chỗ cho một số nguyên."
        ),
        "example_code": (
            "#include <stdio.h>\n"
            "int main() {\n"
            "    int tuoi = 12;\n"
            "    int nam_sau = tuoi + 1;\n"
            "    printf(\"Nam sau: %d\\n\", nam_sau);\n"
            "    return 0;\n"
            "}"
        ),
        "trace_steps": [
            {
                "line": 2,
                "explain": "Hệ điều hành gọi vào hàm `main()` để bắt đầu chương trình.",
                "variables": {},
                "output": [],
            },
            {
                "line": 3,
                "explain": "Cấp phát ô nhớ 4 byte kiểu `int` mang tên `tuoi`, ghi số 12.",
                "variables": {"tuoi (int)": "12"},
                "output": [],
            },
            {
                "line": 4,
                "explain": "Tính `tuoi + 1 = 13` rồi lưu vào biến nguyên `nam_sau`.",
                "variables": {"tuoi (int)": "12", "nam_sau (int)": "13"},
                "output": [],
            },
            {
                "line": 5,
                "explain": "`printf` thay vị trí `%d` bằng giá trị `13` của `nam_sau`, sau đó xuống dòng (`\\n`).",
                "variables": {"tuoi (int)": "12", "nam_sau (int)": "13"},
                "output": ["Nam sau: 13"],
            },
            {
                "line": 6,
                "explain": "`return 0;` báo với hệ điều hành rằng chương trình kết thúc thành công, không lỗi.",
                "variables": {"tuoi (int)": "12", "nam_sau (int)": "13"},
                "output": ["Nam sau: 13"],
            },
        ],
        "why_written": (
            "C biên dịch thẳng sang mã máy nên cần biết trước kiểu `int` để cấp đúng số byte trong RAM (thường 4 byte) "
            "và cần `#include <stdio.h>` để biết khuôn mẫu của hàm `printf`. `return 0;` là quy ước mã thoát không lỗi."
        ),
        "why_output": (
            "Đặc tả `%d` (decimal integer) được thay thế theo đúng thứ tự bởi đối số thứ hai `nam_sau` (bằng `12 + 1 = 13`), "
            "nên màn hình hiển thị đúng `Nam sau: 13`."
        ),
        "common_pitfall": (
            "Quên dấu chấm phẩy `;` cuối câu lệnh hoặc dùng `%d` để in số thực `float` (phải dùng `%f`)."
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Đoạn chương trình C sau in ra kết quả gì?",
                "starter_code": "int x = 7, y = 4;\nprintf(\"%d\", x - y);",
                "expected_answers": ["3"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "`%d` sẽ được thay bằng giá trị của biểu thức `x - y`.",
                "solution_code": "3",
                "why_solution": "Biểu thức `x - y` được tính trước khi truyền kết quả vào `printf`.",
                "why_result": "`7 - 4 = 3`, hàm `printf` thay `%d` bằng `3`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền đặc tả định dạng số nguyên còn thiếu vào chuỗi `printf`.",
                "starter_code": "int diem = 10;\nprintf(\"Diem: ___\", diem);",
                "expected_answers": ["%d", "%i"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Trong C, đặc tả phổ biến nhất cho số nguyên `int` bắt đầu bằng `%` và chữ `d`.",
                "solution_code": "%d",
                "why_solution": "`printf` không tự biết kiểu của biến phía sau nếu thiếu chuỗi định dạng, nên `%d` báo cho hàm đọc dữ liệu như số nguyên thập phân.",
                "why_result": "Với `%d`, màn hình in `Diem: 10` chính xác.",
            },
        ],
    },
    {
        "track_slug": "c",
        "slug": "c-02-kieu-du-lieu-va-vong-lap",
        "level_code": "MIDDLE",
        "order_index": 2,
        "title": "Kiểu dữ liệu, Chia nguyên và Vòng lặp for/while trong C",
        "duration_min": 20,
        "summary": "Phân biệt chia nguyên và chia thực trong C, làm chủ cấu trúc 3 phần của vòng lặp for.",
        "diagram_type": "LOOP_CYCLE",
        "theory_md": (
            "### 1. Cẩn thận phép chia nguyên trong C\n"
            "Trong C, `5 / 2` cho kết quả là **`2`** (cắt bỏ phần thập phân) vì cả hai số đều là `int`. "
            "Muốn lấy `2.5`, cần ít nhất một số thực: `5.0 / 2` hoặc `(double)5 / 2`.\n\n"
            "### 2. Vòng lặp `for (khởi_tạo; điều_kiện; bước_nhảy)`\n"
            "Gồm 3 phần rõ ràng: khởi tạo biến đếm 1 lần duy nhất → kiểm tra điều kiện trước mỗi lượt → chạy thân vòng lặp → cập nhật bước nhảy."
        ),
        "example_code": (
            "int sum = 0;\n"
            "for (int i = 1; i <= 4; i++) {\n"
            "    sum += i;\n"
            "}\n"
            "printf(\"%d\", sum);"
        ),
        "trace_steps": [
            {
                "line": 1,
                "explain": "Khởi tạo `sum = 0`.",
                "variables": {"sum": "0"},
                "output": [],
            },
            {
                "line": 2,
                "explain": "Khởi tạo `i = 1`, kiểm tra `1 <= 4` (Đúng) → cộng vào `sum = 1`, tăng `i` lên 2.",
                "variables": {"sum": "1", "i": "1 → 2"},
                "output": [],
            },
            {
                "line": 3,
                "explain": "Lượt `i = 2` → `sum = 3`; lượt `i = 3` → `sum = 6`; lượt `i = 4` → `sum = 10`.",
                "variables": {"sum": "10", "i": "4 → 5"},
                "output": [],
            },
            {
                "line": 2,
                "explain": "Kiểm tra `5 <= 4` → Sai, dừng vòng lặp ngay.",
                "variables": {"sum": "10", "i": "5"},
                "output": [],
            },
            {
                "line": 5,
                "explain": "In ra tổng tích lũy `10`.",
                "variables": {"sum": "10"},
                "output": ["10"],
            },
        ],
        "why_written": (
            "Đặt khởi tạo, điều kiện dừng và bước nhảy trên cùng dòng `for (...)` giúp lập trình viên nhìn 1 giây là biết "
            "vòng lặp chạy bao nhiêu lượt, tránh quên tăng biến đếm gây lặp vô hạn như khi viết `while`."
        ),
        "why_output": (
            "Vì điều kiện là `i <= 4`, `i` đi qua đủ 4 giá trị `1, 2, 3, 4`. Tổng `1 + 2 + 3 + 4 = 10`."
        ),
        "common_pitfall": (
            "Đặt nhầm dấu chấm phẩy ngay sau `for (int i = 1; i <= 4; i++);` khiến thân `{ sum += i; }` chỉ chạy 1 lần sau khi lặp xong."
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Trong ngôn ngữ C, đoạn lệnh sau in ra số mấy?",
                "starter_code": "int a = 7, b = 2;\nprintf(\"%d\", a / b);",
                "expected_answers": ["3"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Cả `a` và `b` đều kiểu `int` nên phép `/` là phép chia lấy phần nguyên.",
                "solution_code": "3",
                "why_solution": "Trong C, kiểu của kết quả phép chia phụ thuộc vào kiểu của hai toán hạng.",
                "why_result": "`7 / 2 = 3.5`, nhưng chia hai số nguyên bỏ phần lẻ `.5` nên cho đúng `3`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FIX_BUG",
                "prompt_md": "Vòng lặp dưới muốn in các số từ `1` đến `5` nhưng lại bị lặp vô hạn vì sai điều kiện cập nhật. Viết lại dòng `for (...)` đúng.",
                "starter_code": "for (int i = 1; i <= 5; i--) {\n    printf(\"%d \", i);\n}",
                "expected_answers": [
                    "for (int i = 1; i <= 5; i++)",
                    "for(int i=1;i<=5;i++)",
                    "for (int i = 1; i <= 5; ++i)",
                    "for (int i = 1; i <= 5; i += 1)",
                ],
                "validation_rules": {"normalize": "code_compact"},
                "hint_text": "`i` đang đi từ 1 lên 5 nên mỗi vòng phải **tăng** (`i++`) thay vì giảm (`i--`).",
                "solution_code": "for (int i = 1; i <= 5; i++)",
                "why_solution": "Bước nhảy phải tiến về phía làm điều kiện dừng `i <= 5` trở thành sai để vòng lặp kết thúc.",
                "why_result": "Với `i++`, `i` đi `1 → 2 → 3 → 4 → 5 → 6` (dừng), in đúng `1 2 3 4 5`.",
            },
        ],
    },
    {
        "track_slug": "c",
        "slug": "c-03-ham-va-mang-1-chieu",
        "level_code": "HIGH",
        "order_index": 3,
        "title": "Hàm và Mảng 1 chiều liên tiếp trong bộ nhớ C",
        "duration_min": 25,
        "summary": "Tổ chức dãy dữ liệu trong mảng liên tiếp, truyền mảng kèm kích thước n vào hàm tìm kiếm/tìm cực đại.",
        "diagram_type": "ARRAY_INDEX",
        "theory_md": (
            "### 1. Mảng trong C là dãy ô nhớ nằm sát nhau\n"
            "`int a[4] = {3, 8, 5, 2};` cấp phát đúng `4 × 4 = 16 byte` liền kề nhau. Chỉ số hợp lệ từ `0` đến `n - 1`.\n\n"
            "### 2. Tại sao phải truyền thêm `n` khi truyền mảng vào hàm?\n"
            "Trong C, mảng không tự lưu kèm độ dài của nó. Vì vậy hàm xử lý mảng luôn nhận cặp tham số `(int a[], int n)`."
        ),
        "example_code": (
            "int tim_max(int a[], int n) {\n"
            "    int best = a[0];\n"
            "    for (int i = 1; i < n; i++) {\n"
            "        if (a[i] > best) best = a[i];\n"
            "    }\n"
            "    return best;\n"
            "}"
        ),
        "trace_steps": [
            {
                "line": 2,
                "explain": "Giả sử `a = {3, 8, 5, 2}`, `n = 4`. Đặt ứng viên lớn nhất ban đầu `best = a[0] = 3`.",
                "variables": {"best": "3", "n": "4"},
                "output": [],
            },
            {
                "line": 4,
                "explain": "`i = 1`: `a[1] = 8 > 3` → Đúng! Cập nhật `best = 8`.",
                "variables": {"i": "1", "a[i]": "8", "best": "8"},
                "output": [],
            },
            {
                "line": 4,
                "explain": "`i = 2`: `a[2] = 5 > 8` → Sai; `i = 3`: `a[3] = 2 > 8` → Sai.",
                "variables": {"i": "3", "a[i]": "2", "best": "8"},
                "output": [],
            },
            {
                "line": 6,
                "explain": "Trả về giá trị lớn nhất `best = 8`.",
                "variables": {"best": "8"},
                "output": ["return 8"],
            },
        ],
        "why_written": (
            "Ta khởi tạo `best = a[0]` thay vì `best = 0` để thuật toán vẫn đúng ngay cả khi mọi phần tử trong mảng đều là số âm "
            "(ví dụ `{-9, -3, -7}` sẽ cho `-3` thay vì `0` sai)."
        ),
        "why_output": (
            "Sau khi so sánh từng ô từ chỉ số `1` đến `n - 1` với `best`, chỉ có `a[1] = 8` vượt qua `3`, nên hàm trả về `8`."
        ),
        "common_pitfall": (
            "Viết `for (int i = 0; i <= n; i++)` đọc vượt biên mảng `a[n]` (Out-of-Bounds), gây đọc rác bộ nhớ hoặc sập chương trình."
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Cho mảng `int a[4] = {10, 20, 30, 40};`. Lệnh `printf(\"%d\", a[0] + a[3]);` in ra số nào?",
                "starter_code": "int a[4] = {10, 20, 30, 40};\nprintf(\"%d\", a[0] + a[3]);",
                "expected_answers": ["50"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Mảng 4 phần tử có chỉ số lần lượt là 0, 1, 2, 3.",
                "solution_code": "50",
                "why_solution": "Phần tử đầu luôn ở chỉ số `0` và phần tử cuối của mảng `n` phần tử luôn ở `n - 1`.",
                "why_result": "`a[0] = 10` và `a[3] = 40` nên tổng bằng `50`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền điều kiện dừng đúng vào vòng lặp duyệt hết mảng `n` phần tử để tránh vượt biên.",
                "starter_code": "for (int i = 0; ___; i++) {\n    tong += a[i];\n}",
                "expected_answers": ["i < n", "n > i"],
                "validation_rules": {"normalize": "code_compact"},
                "hint_text": "Chỉ số cuối cùng hợp lệ là `n - 1`, tức `i` phải nhỏ hơn hẳn `n`.",
                "solution_code": "i < n",
                "why_solution": "Dùng `i < n` đảm bảo `i` đi từ `0` đến `n - 1`, không bao giờ truy cập vùng nhớ ngoài mảng `a[n]`.",
                "why_result": "Vòng lặp cộng đúng đủ `n` phần tử của mảng `a`.",
            },
        ],
    },
    {
        "track_slug": "c",
        "slug": "c-04-con-tro-va-bo-nho",
        "level_code": "UNIVERSITY",
        "order_index": 4,
        "title": "Con trỏ (*p, &x), Địa chỉ RAM và Truyền tham chiếu trong C",
        "duration_min": 30,
        "summary": "Hiểu sâu bản chất địa chỉ bộ nhớ RAM, toán tử & và *, và cách hàm thay đổi biến gốc thông qua con trỏ.",
        "diagram_type": "POINTER_MEMORY",
        "theory_md": (
            "### 1. Mọi biến đều có 2 thứ: Giá trị và Địa chỉ RAM\n"
            "- Toán tử `&x` lấy **địa chỉ ô nhớ** của biến `x` (ví dụ `0x7ff0`).\n"
            "- Biến con trỏ `int *p = &x;` lưu chính **địa chỉ** đó.\n"
            "- Toán tử giải tham chiếu `*p` đi theo mũi tên tới ô nhớ tại địa chỉ mà `p` giữ để đọc/ghi giá trị gốc.\n\n"
            "### 2. Tại sao cần con trỏ khi viết hàm `swap`?\n"
            "C mặc định **truyền tham trị** (chép bản sao). Truyền địa chỉ `&a, &b` giúp hàm hoán đổi trực tiếp trên ô nhớ thật."
        ),
        "example_code": (
            "void tang_gap_doi(int *p) {\n"
            "    *p = (*p) * 2;\n"
            "}\n"
            "int x = 6;\n"
            "tang_gap_doi(&x);\n"
            "printf(\"%d\", x);"
        ),
        "trace_steps": [
            {
                "line": 4,
                "explain": "Tạo biến `x = 6` nằm tại địa chỉ giả định `0x7ff0` trong RAM.",
                "variables": {"x (@0x7ff0)": "6"},
                "output": [],
            },
            {
                "line": 5,
                "explain": "Gọi `tang_gap_doi(&x)`: truyền địa chỉ `0x7ff0` vào con trỏ `p`.",
                "variables": {"x (@0x7ff0)": "6", "p": "0x7ff0 → x"},
                "output": [],
            },
            {
                "line": 2,
                "explain": "`*p` truy cập thẳng ô `0x7ff0` (chính là `x`), nhân 2 rồi ghi đè `12` vào đó.",
                "variables": {"x (@0x7ff0)": "12", "p": "0x7ff0 → x"},
                "output": [],
            },
            {
                "line": 6,
                "explain": "Quay về `main`, biến `x` đã đổi thành `12` và in ra màn hình.",
                "variables": {"x (@0x7ff0)": "12"},
                "output": ["12"],
            },
        ],
        "why_written": (
            "Nếu hàm nhận `int x` (không có `*`), hàm chỉ nhân đôi bản sao cục bộ rồi hủy đi khi kết thúc; biến gốc bên ngoài giữ nguyên `6`. "
            "Nhận `int *p` và gọi bằng `&x` cho phép hàm tác động trực tiếp vào ô nhớ gốc."
        ),
        "why_output": (
            "`p` giữ địa chỉ của `x`, nên `*p = (*p) * 2` tương đương thay đổi thẳng giá trị ở địa chỉ của `x` từ `6` lên `12`."
        ),
        "common_pitfall": (
            "Khai báo `int *p;` chưa gán địa chỉ (con trỏ treo) rồi ghi `*p = 5;` gây lỗi truy cập bộ nhớ nghiêm trọng (Segmentation Fault)."
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Cho đoạn code C dùng con trỏ sau. Giá trị của `a` được in ra là bao nhiêu?",
                "starter_code": "int a = 10;\nint *p = &a;\n*p = 25;\nprintf(\"%d\", a);",
                "expected_answers": ["25"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "`p` đang trỏ thẳng tới địa chỉ của biến `a`, nên gán `*p = 25` làm thay đổi chính ô nhớ của `a`.",
                "solution_code": "25",
                "why_solution": "Con trỏ là bí danh gián tiếp tới cùng một vùng nhớ trong RAM.",
                "why_result": "Dòng 3 ghi `25` vào địa chỉ mà `p` trỏ tới (tức là biến `a`), nên dòng 4 in `25`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền biểu thức lấy địa chỉ của biến `score` để con trỏ `ptr` trỏ tới `score`.",
                "starter_code": "int score = 9;\nint *ptr = ___;",
                "expected_answers": ["&score"],
                "validation_rules": {"normalize": "code_compact"},
                "hint_text": "Toán tử lấy địa chỉ (address-of) trong C là ký tự `&`.",
                "solution_code": "&score",
                "why_solution": "Biến con trỏ `int *ptr` chỉ được chứa **địa chỉ**, không chứa trực tiếp số `9`; `&score` trả về địa chỉ RAM của `score`.",
                "why_result": "Sau câu lệnh này, `*ptr` đọc đúng giá trị `9` tại vị trí của `score`.",
            },
        ],
    },
    # =========================================================================
    # NHÁNH 3: NGÔN NGỮ C++ (4 BÀI: PRIMARY -> MIDDLE -> HIGH -> UNIVERSITY)
    # =========================================================================
    {
        "track_slug": "cpp",
        "slug": "cpp-01-cin-cout-va-bien",
        "level_code": "PRIMARY",
        "order_index": 1,
        "title": "Luồng nhập xuất cin / cout và Biến trong C++",
        "duration_min": 15,
        "summary": "Viết chương trình C++ đầu tiên với iostream, hiểu chiều mũi tên << của cout và >> của cin.",
        "diagram_type": "VARIABLE_BOX",
        "theory_md": (
            "### 1. Luồng xuất `cout <<` và luồng nhập `cin >>`\n"
            "- Hãy nhìn chiều mũi tên: `cout << \"Chao\"` đẩy dữ liệu **ra** màn hình (`console output`).\n"
            "- Ngược lại, `cin >> x` đưa dữ liệu từ bàn phím **vào** biến `x` (`console input`).\n\n"
            "### 2. Không cần nhớ `%d, %f` như C\n"
            "`cout` tự nhận biết kiểu dữ liệu của từng biến (`int`, `double`, `string`) và in đúng định dạng."
        ),
        "example_code": (
            "#include <iostream>\n"
            "using namespace std;\n"
            "int main() {\n"
            "    int dai = 6, rong = 4;\n"
            "    int dien_tich = dai * rong;\n"
            "    cout << \"Dien tich = \" << dien_tich << '\\n';\n"
            "    return 0;\n"
            "}"
        ),
        "trace_steps": [
            {
                "line": 4,
                "explain": "Khai báo hai biến nguyên `dai = 6` và `rong = 4`.",
                "variables": {"dai": "6", "rong": "4"},
                "output": [],
            },
            {
                "line": 5,
                "explain": "Tính tích `6 * 4 = 24` và lưu vào `dien_tich`.",
                "variables": {"dai": "6", "rong": "4", "dien_tich": "24"},
                "output": [],
            },
            {
                "line": 6,
                "explain": "Nối liên tiếp chuỗi và số vào luồng `cout`, cuối cùng xuống dòng bằng `'\\n'`.",
                "variables": {"dai": "6", "rong": "4", "dien_tich": "24"},
                "output": ["Dien tich = 24"],
            },
        ],
        "why_written": (
            "Dùng `'\\n'` thay cho `endl` khi không cần xả bộ đệm ngay giúp chương trình C++ xuất hàng vạn dòng nhanh gấp nhiều lần "
            "(thói quen quan trọng khi thi lập trình)."
        ),
        "why_output": (
            "Toán tử `<<` nối chuỗi `\"Dien tich = \"` với giá trị `24` của biến `dien_tich`, xuất đúng `Dien tich = 24`."
        ),
        "common_pitfall": (
            "Đảo ngược mũi tên thành `cout >> x;` gây lỗi biên dịch. Mẹo nhớ: dữ liệu chảy theo mũi tên ra `cout` (`<<`) và chảy từ `cin` vào biến (`>>`)."
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Đoạn code C++ sau in ra màn hình dòng gì?",
                "starter_code": "int a = 3, b = 5;\ncout << a + b << \"-\" << a * b;",
                "expected_answers": ["8-15"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "`cout` không tự thêm khoảng trắng giữa các toán tử `<<`.",
                "solution_code": "8-15",
                "why_solution": "Mỗi phần tử sau `<<` được nối sát vào nhau theo đúng thứ tự từ trái sang phải.",
                "why_result": "`a + b = 8`, tiếp đến dấu `-`, tiếp đến `a * b = 15` → `8-15`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FIX_BUG",
                "prompt_md": "Dòng lệnh in biến `diem` bị ngược toán tử luồng. Hãy sửa lại cho đúng.",
                "starter_code": "int diem = 9;\ncout >> diem;",
                "expected_answers": ["cout << diem;", "std::cout << diem;"],
                "validation_rules": {"normalize": "code_compact"},
                "hint_text": "Xuất dữ liệu ra màn hình dùng toán tử `<<` (chỉ về phía `cout`).",
                "solution_code": "cout << diem;",
                "why_solution": "Toán tử `<<` (insertion) chèn dữ liệu vào luồng xuất `cout`; còn `>>` chỉ dùng cho luồng nhập `cin`.",
                "why_result": "Trình biên dịch hiểu đúng ý định xuất giá trị `9` ra màn hình.",
            },
        ],
    },
    {
        "track_slug": "cpp",
        "slug": "cpp-02-dieu-kien-va-vong-lap-so-hoc",
        "level_code": "MIDDLE",
        "order_index": 2,
        "title": "Rẽ nhánh và Vòng lặp giải bài toán Số học trong C++",
        "duration_min": 20,
        "summary": "Vận dụng vòng lặp while/for, toán tử chia dư % để tách chữ số và kiểm tra tính chất số học.",
        "diagram_type": "LOOP_CYCLE",
        "theory_md": (
            "### 1. Bộ đôi `% 10` và `/ 10` để tách chữ số\n"
            "Với số nguyên dương `n = 247`:\n"
            "- `n % 10` lấy **chữ số tận cùng** (`7`).\n"
            "- `n = n / 10` bỏ chữ số tận cùng đi (`24`).\n"
            "- Lặp bằng `while (n > 0)` cho đến khi xử lý hết mọi chữ số."
        ),
        "example_code": (
            "int n = 247, tong = 0;\n"
            "while (n > 0) {\n"
            "    tong += n % 10;\n"
            "    n /= 10;\n"
            "}\n"
            "cout << tong;"
        ),
        "trace_steps": [
            {
                "line": 1,
                "explain": "Khởi tạo `n = 247`, `tong = 0`.",
                "variables": {"n": "247", "tong": "0"},
                "output": [],
            },
            {
                "line": 3,
                "explain": "Lượt 1: `247 % 10 = 7` → `tong = 7`; sau đó `n = 247 / 10 = 24`.",
                "variables": {"n": "24", "tong": "7"},
                "output": [],
            },
            {
                "line": 3,
                "explain": "Lượt 2: `24 % 10 = 4` → `tong = 11`; sau đó `n = 24 / 10 = 2`.",
                "variables": {"n": "2", "tong": "11"},
                "output": [],
            },
            {
                "line": 3,
                "explain": "Lượt 3: `2 % 10 = 2` → `tong = 13`; sau đó `n = 2 / 10 = 0` → dừng `while`.",
                "variables": {"n": "0", "tong": "13"},
                "output": [],
            },
            {
                "line": 6,
                "explain": "In ra tổng các chữ số: `13`.",
                "variables": {"n": "0", "tong": "13"},
                "output": ["13"],
            },
        ],
        "why_written": (
            "Ta dùng `while (n > 0)` thay vì `for` cố định số lần vì chưa biết trước số `n` có mấy chữ số. "
            "Mỗi lượt `n /= 10` giảm độ lớn 10 lần nên số vòng lặp chỉ bằng đúng số chữ số của `n`."
        ),
        "why_output": (
            "Các chữ số của `247` được bóc từ phải sang trái: `7`, `4`, `2`. Cộng dồn `7 + 4 + 2 = 13`."
        ),
        "common_pitfall": (
            "Quên dòng `n /= 10;` làm `n` mãi lớn hơn 0 và chương trình treo trong vòng lặp vô hạn."
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Đoạn code C++ dưới đếm số chữ số của `n = 5028`. Màn hình in ra bao nhiêu?",
                "starter_code": "int n = 5028, cnt = 0;\nwhile (n > 0) {\n    cnt++;\n    n /= 10;\n}\ncout << cnt;",
                "expected_answers": ["4"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Mỗi vòng chia nguyên cho 10 sẽ bỏ đi đúng 1 chữ số cuối của `5028`.",
                "solution_code": "4",
                "why_solution": "Chia nguyên cho 10 lặp lại cho tới 0 cho số bước đúng bằng số chữ số trong hệ thập phân.",
                "why_result": "`5028 → 502 → 50 → 5 → 0`: đúng 4 lượt, nên `cnt = 4`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền biểu thức lấy **chữ số tận cùng** của biến nguyên dương `n`.",
                "starter_code": "int cuoi = ___;",
                "expected_answers": ["n % 10"],
                "validation_rules": {"normalize": "code_compact"},
                "hint_text": "Chia số bất kỳ cho 10 thì số dư chính là chữ số hàng đơn vị.",
                "solution_code": "n % 10",
                "why_solution": "Trong hệ cơ số 10, mọi số có dạng `10*q + r` với `0 <= r <= 9`, nên phép chia dư `% 10` trích chính xác chữ số cuối.",
                "why_result": "Ví dụ với `n = 247`, `247 % 10` trả về `7`.",
            },
        ],
    },
    {
        "track_slug": "cpp",
        "slug": "cpp-03-stl-vector-va-sort",
        "level_code": "HIGH",
        "order_index": 3,
        "title": "Thư viện STL: vector, string và std::sort",
        "duration_min": 25,
        "summary": "Sử dụng mảng động std::vector linh hoạt và sắp xếp nhanh O(n log n) bằng std::sort cho thi HSG.",
        "diagram_type": "ARRAY_INDEX",
        "theory_md": (
            "### 1. `std::vector<int>` — Mảng động an toàn hơn mảng C\n"
            "- Tự mở rộng kích thước bằng `v.push_back(x)` và luôn biết số phần tử bằng `v.size()`.\n\n"
            "### 2. Sắp xếp chuẩn `std::sort(v.begin(), v.end())`\n"
            "- Chạy với độ phức tạp $O(n \\log n)$ (IntroSort), sắp xếp 100.000 phần tử chỉ trong vài mili-giây.\n"
            "- `v.begin()` trỏ vào phần tử đầu, `v.end()` trỏ ngay **sau** phần tử cuối cùng."
        ),
        "example_code": (
            "vector<int> v = {9, 3, 7};\n"
            "v.push_back(5);\n"
            "sort(v.begin(), v.end());\n"
            "cout << v[0] << \" \" << v.back();"
        ),
        "trace_steps": [
            {
                "line": 1,
                "explain": "Khởi tạo `vector` gồm 3 phần tử `{9, 3, 7}`.",
                "variables": {"v": "[9, 3, 7]", "v.size()": "3"},
                "output": [],
            },
            {
                "line": 2,
                "explain": "`push_back(5)` chèn thêm số `5` vào cuối mảng động.",
                "variables": {"v": "[9, 3, 7, 5]", "v.size()": "4"},
                "output": [],
            },
            {
                "line": 3,
                "explain": "`sort(v.begin(), v.end())` sắp xếp tăng dần toàn bộ 4 phần tử.",
                "variables": {"v": "[3, 5, 7, 9]", "v.size()": "4"},
                "output": [],
            },
            {
                "line": 4,
                "explain": "`v[0]` là phần tử nhỏ nhất (`3`), `v.back()` là phần tử lớn nhất (`9`).",
                "variables": {"v": "[3, 5, 7, 9]"},
                "output": ["3 9"],
            },
        ],
        "why_written": (
            "Dùng `vector` + `std::sort` tránh phải tự cài sắp xếp nổi bọt $O(n^2)$ chậm và dễ sai biên, đồng thời không lo tràn bộ nhớ khi không biết trước số phần tử."
        ),
        "why_output": (
            "Sau khi thêm `5` và sắp xếp tăng dần thành `[3, 5, 7, 9]`, phần tử đầu là `3` và phần tử cuối (`v.back()`) là `9` → in `3 9`."
        ),
        "common_pitfall": (
            "Quên `#include <algorithm>` khi gọi `sort(...)` hoặc gọi `v.back()` trên vector đang rỗng."
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Cho đoạn code C++ dùng `vector` và `sort`. Kết quả in ra là gì?",
                "starter_code": "vector<int> a = {12, 4, 8, 6};\nsort(a.begin(), a.end());\ncout << a[1];",
                "expected_answers": ["6"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Sắp xếp tăng dần `{12, 4, 8, 6}` rồi lấy phần tử ở chỉ số `1` (phần tử thứ hai).",
                "solution_code": "6",
                "why_solution": "Sau khi sắp xếp, ta có thể tìm nhanh giá trị nhỏ thứ `k` tại vị trí `a[k - 1]`.",
                "why_result": "Mảng sau khi `sort` là `[4, 6, 8, 12]`, nên `a[1] = 6`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền tên phương thức của `vector` để thêm số `10` vào cuối vector `ds`.",
                "starter_code": "vector<int> ds;\nds.___(10);",
                "expected_answers": ["push_back", "emplace_back"],
                "validation_rules": {"normalize": "code_compact"},
                "hint_text": "Tên phương thức nối phần tử vào cuối trong STL vector gồm hai từ nối bằng gạch dưới: `push_...`.",
                "solution_code": "push_back",
                "why_solution": "`push_back` tự động tăng kích thước vector (chi phí trung bình $O(1)$) khi cần thêm phần tử mới vào cuối.",
                "why_result": "Sau lệnh `ds.push_back(10);`, vector `ds` có 1 phần tử là `10` và `ds.size() == 1`.",
            },
        ],
    },
    {
        "track_slug": "cpp",
        "slug": "cpp-04-class-va-tham-chieu",
        "level_code": "UNIVERSITY",
        "order_index": 4,
        "title": "Lớp (class), Constructor và Tham chiếu (&) trong C++",
        "duration_min": 30,
        "summary": "Đóng gói dữ liệu private/public bằng class C++ và dùng tham chiếu (&) tránh sao chép bộ nhớ tốn kém.",
        "diagram_type": "OOP_CLASS_OBJECT",
        "theory_md": (
            "### 1. Đóng gói `private` / `public` và Constructor\n"
            "- Đặt biến trạng thái trong `private:` để bảo vệ dữ liệu không bị sửa tùy tiện từ bên ngoài.\n"
            "- Cung cấp hàm khởi tạo (`constructor`) và các phương thức `public:` để tương tác an toàn.\n\n"
            "### 2. Tham chiếu `int &x` trong C++\n"
            "An toàn và gọn hơn con trỏ C: tham chiếu phải gắn vào một biến tồn tại ngay khi khai báo và dùng trực tiếp tên biến không cần `*`."
        ),
        "example_code": (
            "class Pin {\n"
            "private:\n"
            "    int muc;\n"
            "public:\n"
            "    Pin(int m) : muc(m) {}\n"
            "    void sac(int them) { muc = min(100, muc + them); }\n"
            "    int xem() const { return muc; }\n"
            "};\n"
            "Pin p(80); p.sac(30); cout << p.xem();"
        ),
        "trace_steps": [
            {
                "line": 9,
                "explain": "Tạo đối tượng `p`: chạy constructor `Pin(80)` gán `p.muc = 80`.",
                "variables": {"p.muc (private)": "80"},
                "output": [],
            },
            {
                "line": 6,
                "explain": "Gọi `p.sac(30)`: `80 + 30 = 110`, nhưng `min(100, 110)` chặn mức trần còn `100`.",
                "variables": {"p.muc (private)": "100"},
                "output": [],
            },
            {
                "line": 7,
                "explain": "Gọi `p.xem()` (hàm `const` chỉ đọc) trả về `100` để in ra màn hình.",
                "variables": {"p.muc (private)": "100"},
                "output": ["100"],
            },
        ],
        "why_written": (
            "Đóng gói `muc` ở vùng `private` bắt buộc mọi thay đổi phải đi qua `sac()`, nhờ đó quy tắc \"pin không vượt quá 100%\" "
            "luôn được bảo vệ tuyệt đối. Từ khóa `const` ở `xem()` cam kết hàm không làm thay đổi trạng thái đối tượng."
        ),
        "why_output": (
            "Dù cộng thêm 30 vào 80 thành 110, hàm `min(100, 110)` giữ mức pin tối đa là `100`, nên `cout << p.xem()` in ra `100`."
        ),
        "common_pitfall": (
            "Quên dấu chấm phẩy `;` ngay sau ngoặc nhọn đóng `};` của `class` trong C++ gây hàng loạt lỗi biên dịch khó hiểu."
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Cho hàm truyền bằng **tham chiếu** `&` trong C++. Kết quả in ra là gì?",
                "starter_code": "void cong_ba(int &x) { x += 3; }\nint a = 7;\ncong_ba(a);\ncout << a;",
                "expected_answers": ["10"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Ký hiệu `&` ở `int &x` nghĩa là `x` trỏ trực tiếp vào biến `a` gốc, không phải bản sao.",
                "solution_code": "10",
                "why_solution": "Tham chiếu `&` giúp hàm sửa đổi trực tiếp biến truyền vào và tránh sao chép đối tượng lớn (như `vector`, `string`).",
                "why_result": "`x += 3` cộng thẳng 3 vào `a`, biến `7` thành `10`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền từ khóa chỉ phạm vi truy cập trong C++ để giấu thuộc tính `so_du` không cho code bên ngoài sửa trực tiếp.",
                "starter_code": "class TaiKhoan {\n___:\n    int so_du;\n};",
                "expected_answers": ["private"],
                "validation_rules": {"normalize": "trim_lower"},
                "hint_text": "Trong OOP C++, hai từ khóa truy cập cơ bản là `public` (công khai) và `...` (riêng tư).",
                "solution_code": "private",
                "why_solution": "Tính đóng gói (Encapsulation) dùng `private` để ngăn các phần mềm khác ghi giá trị bất hợp lệ (như số dư âm) trực tiếp vào biến.",
                "why_result": "Chỉ các phương thức hợp lệ bên trong `TaiKhoan` mới được phép đọc/ghi `so_du`.",
            },
        ],
    },
]
