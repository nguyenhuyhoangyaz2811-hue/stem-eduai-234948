"""
Kho học liệu Coding Academy V6.0 — Phần B: Java và HTML & CSS (8 bài học, 18 bài tập thực hành).
Mỗi nhánh gồm đủ 4 chặng: Tiểu học (PRIMARY) -> THCS (MIDDLE) -> THPT (HIGH) -> Đại học (UNIVERSITY).
"""

from __future__ import annotations

TRACKS_B_LESSONS = [
    # =========================================================================
    # NHÁNH 4: JAVA (4 BÀI: PRIMARY -> MIDDLE -> HIGH -> UNIVERSITY)
    # =========================================================================
    {
        "track_slug": "java",
        "slug": "java-01-println-va-kieu-bien",
        "level_code": "PRIMARY",
        "order_index": 1,
        "title": "Chương trình System.out.println và Biến có kiểu trong Java",
        "duration_min": 15,
        "summary": "Hiểu vì sao mọi dòng code Java đều nằm trong class, cách khai báo biến int/String và in bằng println.",
        "diagram_type": "VARIABLE_BOX",
        "theory_md": (
            "### 1. Mọi chương trình Java đều sống trong một `class`\n"
            "Java là ngôn ngữ hướng đối tượng thuần túy: mã thực thi luôn đặt bên trong một lớp (ví dụ `public class Main`) "
            "và bắt đầu chạy từ `public static void main(String[] args)`.\n\n"
            "### 2. Kiểu dữ liệu chặt chẽ\n"
            "- Số nguyên: `int diem = 9;` • Chuỗi văn bản: `String ten = \"Lan\";` (chú ý chữ `S` viết hoa).\n"
            "- Lệnh `System.out.println(...)` in nội dung rồi tự xuống dòng."
        ),
        "example_code": (
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        String ten = \"Lan\";\n"
            "        int tuoi = 11;\n"
            "        System.out.println(ten + \" - \" + tuoi);\n"
            "    }\n"
            "}"
        ),
        "trace_steps": [
            {
                "line": 2,
                "explain": "Máy ảo Java (JVM) tìm đúng hàm `main` để khởi động chương trình.",
                "variables": {},
                "output": [],
            },
            {
                "line": 3,
                "explain": "Tạo biến chuỗi `ten` lưu giá trị \"Lan\".",
                "variables": {"ten (String)": "\"Lan\""},
                "output": [],
            },
            {
                "line": 4,
                "explain": "Tạo biến số nguyên `tuoi` lưu số 11.",
                "variables": {"ten (String)": "\"Lan\"", "tuoi (int)": "11"},
                "output": [],
            },
            {
                "line": 5,
                "explain": "Dấu `+` nối chuỗi `\"Lan\"` với `\" - \"` và tự đổi số `11` sang chuỗi để ghép thành `Lan - 11`.",
                "variables": {"ten (String)": "\"Lan\"", "tuoi (int)": "11"},
                "output": ["Lan - 11"],
            },
        ],
        "why_written": (
            "Java yêu cầu khai báo tường minh kiểu `int`, `String` và đặt trong `class` để trình biên dịch phát hiện sớm lỗi sai kiểu "
            "trước khi chương trình chạy trên hàng triệu máy khác nhau qua JVM."
        ),
        "why_output": (
            "Khi toán tử `+` có một vế là `String`, Java thực hiện nối chuỗi từ trái sang phải: `\"Lan\" + \" - \" + 11` → `Lan - 11`."
        ),
        "common_pitfall": (
            "Viết thường `string` thay vì `String`, hoặc viết `System.out.println(\"A\" + 2 + 3)` cho ra `A23` (nối chuỗi) thay vì `A5` (cần ngoặc `(2 + 3)`)."
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Kết quả của dòng lệnh Java dưới đây là gì? (Chú ý thứ tự nối chuỗi từ trái sang phải!)",
                "starter_code": "System.out.println(\"K\" + (4 + 5));",
                "expected_answers": ["K9"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Biểu thức trong ngoặc tròn `(4 + 5)` được cộng thành số trước khi nối vào chữ `\"K\"`.",
                "solution_code": "K9",
                "why_solution": "Dấu ngoặc tròn ép Java thực hiện phép cộng số học trước khi chuyển sang phép nối chuỗi.",
                "why_result": "`4 + 5 = 9`, sau đó `\"K\" + 9` tạo thành chuỗi `K9`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền tên kiểu dữ liệu chuỗi chuẩn của Java (chú ý chữ hoa/thường).",
                "starter_code": "___ monHoc = \"Tin học\";",
                "expected_answers": ["String"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Trong Java, `String` là một lớp (class) nên chữ cái đầu tiên bắt buộc viết hoa.",
                "solution_code": "String",
                "why_solution": "Java phân biệt chữ hoa–thường: kiểu nguyên thủy viết thường (`int`, `double`), còn tên lớp chuẩn như `String` viết hoa chữ đầu.",
                "why_result": "Trình biên dịch nhận diện đúng biến `monHoc` thuộc lớp `java.lang.String`.",
            },
        ],
    },
    {
        "track_slug": "java",
        "slug": "java-02-dieu-kien-switch-vong-lap",
        "level_code": "MIDDLE",
        "order_index": 2,
        "title": "Rẽ nhánh if/switch và Vòng lặp trong Java",
        "duration_min": 20,
        "summary": "Chọn nhánh gọn bằng if/else và switch-case (kèm break), lặp có kiểm soát bằng for và while.",
        "diagram_type": "FLOWCHART_IF",
        "theory_md": (
            "### 1. Khi nào dùng `switch` thay cho nhiều `if / else if`?\n"
            "Khi cần so sánh **1 biến duy nhất** với nhiều giá trị rời rạc (ví dụ xếp loại `'A'`, `'B'`, `'C'`, ngày trong tuần `1..7`), `switch` rõ ràng hơn hẳn.\n\n"
            "### 2. Vai trò bắt buộc của `break;`\n"
            "Nếu thiếu `break;`, Java sẽ **trượt xuống (fall-through)** chạy luôn cả các nhánh `case` bên dưới!"
        ),
        "example_code": (
            "int diem = 8;\n"
            "String xepLoai;\n"
            "if (diem >= 8) {\n"
            "    xepLoai = \"Tot\";\n"
            "} else if (diem >= 5) {\n"
            "    xepLoai = \"Dat\";\n"
            "} else {\n"
            "    xepLoai = \"Chua dat\";\n"
            "}\n"
            "System.out.println(xepLoai);"
        ),
        "trace_steps": [
            {
                "line": 1,
                "explain": "Gán `diem = 8`.",
                "variables": {"diem": "8"},
                "output": [],
            },
            {
                "line": 3,
                "explain": "Kiểm tra điều kiện đầu tiên `8 >= 8` → Đúng!",
                "variables": {"diem": "8"},
                "output": [],
            },
            {
                "line": 4,
                "explain": "Gán `xepLoai = \"Tot\"` và bỏ qua toàn bộ các nhánh `else if` / `else` phía sau.",
                "variables": {"diem": "8", "xepLoai": "\"Tot\""},
                "output": [],
            },
            {
                "line": 10,
                "explain": "In ra màn hình giá trị của `xepLoai` là `Tot`.",
                "variables": {"diem": "8", "xepLoai": "\"Tot\""},
                "output": ["Tot"],
            },
        ],
        "why_written": (
            "Dùng chuỗi `if / else if / else` đảm bảo **chỉ duy nhất 1 nhánh** được thực thi. "
            "Nếu tách thành 2 câu `if` độc lập (`diem >= 8` và `diem >= 5`), số `8` sẽ khớp cả hai và bị ghi đè sai thành `Dat`."
        ),
        "why_output": (
            "Vì `8 >= 8` đúng ngay nhánh đầu, biến `xepLoai` nhận `\"Tot\"` và nhảy thẳng tới dòng 10 in `Tot`."
        ),
        "common_pitfall": (
            "So sánh hai chuỗi bằng `s1 == s2` trong Java (so sánh địa chỉ bộ nhớ) thay vì `s1.equals(s2)` (so sánh nội dung)."
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Đoạn vòng lặp Java sau in ra tổng bằng bao nhiêu?",
                "starter_code": "int t = 1;\nfor (int i = 1; i <= 3; i++) {\n    t = t * i;\n}\nSystem.out.println(t);",
                "expected_answers": ["6"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Biến `t` khởi tạo bằng `1` và nhân dồn lần lượt với `1`, `2`, `3` (tính giai thừa 3!).",
                "solution_code": "6",
                "why_solution": "Với phép nhân tích lũy, luôn khởi tạo bằng `1` (phần tử trung hòa của phép nhân), không khởi tạo bằng `0`.",
                "why_result": "`t` đổi lần lượt: `1 × 1 = 1 → 1 × 2 = 2 → 2 × 3 = 6`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền từ khóa còn thiếu ở cuối nhánh `case 1` để Java **không trượt xuống** chạy tiếp `case 2`.",
                "starter_code": "switch (bac) {\n    case 1:\n        System.out.println(\"Nhat\");\n        ___;\n    case 2:\n        System.out.println(\"Nhi\");\n}",
                "expected_answers": ["break"],
                "validation_rules": {"normalize": "trim_lower"},
                "hint_text": "Từ khóa tiếng Anh nghĩa là 'ngắt / thoát khỏi khối switch'.",
                "solution_code": "break",
                "why_solution": "`break` dừng khối `switch` ngay khi hoàn thành nhánh khớp, tránh lỗi fall-through in thừa `Nhi`.",
                "why_result": "Khi `bac == 1`, chương trình chỉ in duy nhất `Nhat`.",
            },
        ],
    },
    {
        "track_slug": "java",
        "slug": "java-03-phuong-thuc-mang-arraylist",
        "level_code": "HIGH",
        "order_index": 3,
        "title": "Phương thức (Method), Mảng và ArrayList trong Java",
        "duration_min": 25,
        "summary": "Viết phương thức có kiểu trả về rõ ràng, duyệt mảng bằng for-each và dùng danh sách động ArrayList.",
        "diagram_type": "ARRAY_INDEX",
        "theory_md": (
            "### 1. Mảng cố định `int[]` vs `ArrayList<Integer>`\n"
            "- Mảng `int[] a = {4, 6, 8};` có kích thước cố định (`a.length`).\n"
            "- `ArrayList<Integer>` linh hoạt như `list` Python / `vector` C++: thêm phần tử bằng `.add(x)`, lấy bằng `.get(i)`, xem độ dài bằng `.size()`.\n\n"
            "### 2. Vòng lặp `for-each` gọn sạch\n"
            "`for (int x : a)` duyệt tuần tự từng phần tử mà không lo sai chỉ số `i`."
        ),
        "example_code": (
            "int[] diem = {7, 8, 10};\n"
            "int tong = 0;\n"
            "for (int d : diem) {\n"
            "    tong += d;\n"
            "}\n"
            "System.out.println(tong / diem.length);"
        ),
        "trace_steps": [
            {
                "line": 1,
                "explain": "Khởi tạo mảng 3 phần tử `{7, 8, 10}` (`diem.length == 3`).",
                "variables": {"diem": "[7, 8, 10]", "tong": "0"},
                "output": [],
            },
            {
                "line": 4,
                "explain": "Vòng `for-each` cộng lần lượt `d = 7` → `7`, `d = 8` → `15`, `d = 10` → `25`.",
                "variables": {"diem": "[7, 8, 10]", "tong": "25"},
                "output": [],
            },
            {
                "line": 6,
                "explain": "Chia nguyên `25 / 3 = 8` và in ra màn hình.",
                "variables": {"tong": "25", "diem.length": "3"},
                "output": ["8"],
            },
        ],
        "why_written": (
            "Dùng `diem.length` thay vì viết cứng số `3` giúp khi thêm phần tử vào mảng, công thức trung bình vẫn tự động đúng. "
            "Vòng `for-each` loại bỏ nguy cơ gõ nhầm `i <= diem.length`."
        ),
        "why_output": (
            "Tổng 3 phần tử là `7 + 8 + 10 = 25`. Do cả `tong` và `diem.length` đều là `int`, phép `25 / 3` lấy phần nguyên ra `8`."
        ),
        "common_pitfall": (
            "Nhầm lẫn giữa `arr.length` (thuộc tính của mảng, không có ngoặc) với `list.size()` (phương thức của `ArrayList`, có ngoặc)."
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Cho `ArrayList` trong Java sau. Kết quả in ra là bao nhiêu?",
                "starter_code": "ArrayList<Integer> ds = new ArrayList<>();\nds.add(10);\nds.add(25);\nds.add(15);\nSystem.out.println(ds.get(1) + ds.size());",
                "expected_answers": ["28"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "`ds.get(1)` là phần tử ở chỉ số 1 (`25`), còn `ds.size()` là tổng số phần tử (`3`).",
                "solution_code": "28",
                "why_solution": "`ArrayList` dùng chỉ số từ 0 qua `.get(i)` và trả số lượng phần tử qua `.size()`.",
                "why_result": "`ds.get(1) = 25`, `ds.size() = 3`, tổng bằng `25 + 3 = 28`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền tên phương thức của `ArrayList` để thêm phần tử `\"Vật lý\"` vào danh sách `mon`.",
                "starter_code": "ArrayList<String> mon = new ArrayList<>();\nmon.___(\"Vật lý\");",
                "expected_answers": ["add"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Tên phương thức thêm phần tử vào `ArrayList` chỉ có 3 chữ cái.",
                "solution_code": "add",
                "why_solution": "Trong Java Collections Framework, mọi danh sách (`List`, `Set`) đều thống nhất dùng `.add(...)` để thêm phần tử mới.",
                "why_result": "Chuỗi `\"Vật lý\"` được lưu vào vị trí `0` của `mon`.",
            },
        ],
    },
    {
        "track_slug": "java",
        "slug": "java-04-oop-ke-thua-da-hinh",
        "level_code": "UNIVERSITY",
        "order_index": 4,
        "title": "OOP Java: Đóng gói, Kế thừa (extends), Đa hình (@Override) & Interface",
        "duration_min": 30,
        "summary": "Thiết kế kiến trúc hướng đối tượng mở rộng được nhờ kế thừa, ghi đè phương thức và giao diện Interface.",
        "diagram_type": "OOP_CLASS_OBJECT",
        "theory_md": (
            "### 1. Kế thừa (`extends`) & Đa hình (`@Override`)\n"
            "- Lớp con kế thừa lại thuộc tính/phương thức chung từ lớp cha bằng `extends`.\n"
            "- Lớp con có thể cài đặt hành vi riêng bằng `@Override`: cùng một lời gọi `h.dienTich()`, hình tròn và hình vuông sẽ tự thực thi công thức tương ứng tại thời điểm chạy (**Dynamic Dispatch**).\n\n"
            "### 2. Giao diện `interface`\n"
            "Quy định bản hợp đồng hành vi mà nhiều lớp khác nhau cùng cam kết thực hiện (`implements`)."
        ),
        "example_code": (
            "interface Hinh { double dienTich(); }\n"
            "class HinhVuong implements Hinh {\n"
            "    private double canh;\n"
            "    HinhVuong(double c) { this.canh = c; }\n"
            "    @Override public double dienTich() { return canh * canh; }\n"
            "}\n"
            "Hinh h = new HinhVuong(4);\n"
            "System.out.println((int) h.dienTich());"
        ),
        "trace_steps": [
            {
                "line": 1,
                "explain": "Định nghĩa bản hợp đồng `interface Hinh` yêu cầu mọi hình đều có `dienTich()`.",
                "variables": {"Hinh": "<interface>"},
                "output": [],
            },
            {
                "line": 7,
                "explain": "Khai báo biến kiểu giao diện `Hinh h` nhưng khởi tạo đối tượng thật là `HinhVuong(4)`.",
                "variables": {"h": "HinhVuong(canh=4.0)"},
                "output": [],
            },
            {
                "line": 5,
                "explain": "Đa hình: JVM gọi đúng phiên bản `dienTich()` của `HinhVuong` → `4.0 * 4.0 = 16.0`.",
                "variables": {"h": "HinhVuong(canh=4.0)", "dienTich()": "16.0"},
                "output": [],
            },
            {
                "line": 8,
                "explain": "Ép kiểu sang `int` và in ra `16`.",
                "variables": {"h": "HinhVuong(canh=4.0)"},
                "output": ["16"],
            },
        ],
        "why_written": (
            "Khai báo `Hinh h = new HinhVuong(4);` (lập trình theo Interface thay vì lớp cụ thể) giúp sau này khi thêm `HinhTron` hay `HinhTamGiac`, "
            "đoạn code tính tổng diện tích `for (Hinh x : danhSach) tong += x.dienTich();` không phải sửa một dòng nào."
        ),
        "why_output": (
            "Dù kiểu khai báo của `h` là `Hinh`, đối tượng thực trong bộ nhớ là `HinhVuong(4)`, nên lời gọi đa hình `h.dienTich()` trả về `16.0` và ép kiểu `(int)` in `16`."
        ),
        "common_pitfall": (
            "Quên gắn `@Override` khi ghi đè phương thức khiến nếu gõ sai tên phương thức (vd `dientich()` chữ thường), trình biên dịch không cảnh báo mà tạo nhầm hàm mới."
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền từ khóa Java để lớp `HinhTron` kế thừa từ lớp cha `HinhHoc`.",
                "starter_code": "class HinhTron ___ HinhHoc {\n    // ...\n}",
                "expected_answers": ["extends"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Lớp kế thừa lớp dùng `extends`; lớp thực thi interface dùng `implements`.",
                "solution_code": "extends",
                "why_solution": "Java phân tách rõ kế thừa cài đặt (`extends`) và thực thi hợp đồng giao diện (`implements`) để tránh đa kế thừa phức tạp.",
                "why_result": "`HinhTron` thừa hưởng mọi thành phần `public`/`protected` của `HinhHoc` và có thể ghi đè hành vi riêng.",
            },
            {
                "order_index": 2,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Tính đa hình Java: đoạn code dưới đây in ra từ nào?",
                "starter_code": "class DongVat { String keu() { return \"...\"; } }\nclass Meo extends DongVat {\n    @Override String keu() { return \"Meo\"; }\n}\nDongVat dv = new Meo();\nSystem.out.println(dv.keu());",
                "expected_answers": ["Meo"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Java quyết định phiên bản hàm `keu()` dựa trên **đối tượng thực** (`new Meo()`) lúc chạy.",
                "solution_code": "Meo",
                "why_solution": "Cơ chế đa hình lúc chạy (Runtime Polymorphism) gọi phương thức đã `@Override` của lớp con thực sự.",
                "why_result": "Đối tượng thực trong bộ nhớ là `Meo`, nên `dv.keu()` trả về `\"Meo\"` thay vì `\"...\"`.",
            },
        ],
    },
    # =========================================================================
    # NHÁNH 5: HTML & CSS THIẾT KẾ GIAO DIỆN (4 BÀI: PRIMARY -> MIDDLE -> HIGH -> UNIVERSITY)
    # =========================================================================
    {
        "track_slug": "html_css",
        "slug": "html-01-cau-truc-trang-dau-tien",
        "level_code": "PRIMARY",
        "order_index": 1,
        "title": "Cấu trúc trang HTML đầu tiên: Tiêu đề, Đoạn văn và Danh sách",
        "duration_min": 15,
        "summary": "Hiểu cây thẻ DOM, viết thẻ mở–thẻ đóng đúng ngữ nghĩa với h1, p, ul, li và xem kết quả trực tiếp.",
        "diagram_type": "HTML_DOM_TREE",
        "theory_md": (
            "### 1. HTML là bộ khung xương của trang web\n"
            "Trình duyệt đọc các **thẻ (tag)** lồng nhau như một cây gia phả gọi là **DOM Tree**.\n\n"
            "### 2. Các thẻ cơ bản hay dùng nhất\n"
            "- `<h1>...</h1>`: Tiêu đề lớn nhất của trang.\n"
            "- `<p>...</p>`: Một đoạn văn bản hoàn chỉnh.\n"
            "- `<ul>` bọc các `<li>`: Danh sách gạch đầu dòng (Unordered List)."
        ),
        "example_code": (
            "<article class=\"card\">\n"
            "  <h1>Góc STEM của Minh</h1>\n"
            "  <p>Hôm nay mình học cấu trúc thẻ HTML.</p>\n"
            "  <ul>\n"
            "    <li>Vật lý</li>\n"
            "    <li>Tin học</li>\n"
            "  </ul>\n"
            "</article>"
        ),
        "trace_steps": [
            {
                "line": 1,
                "explain": "Tạo nút cha `<article class=\"card\">` làm khung chứa toàn bộ nội dung bài giới thiệu.",
                "variables": {"DOM root": "<article.card>"},
                "output": ["[Khung bài viết]"],
            },
            {
                "line": 2,
                "explain": "Thêm thẻ tiêu đề chính `<h1>` — trình duyệt tự in đậm, cỡ chữ lớn nhất.",
                "variables": {"child[0]": "<h1>Góc STEM của Minh</h1>"},
                "output": ["Góc STEM của Minh"],
            },
            {
                "line": 3,
                "explain": "Thêm đoạn văn `<p>` tách dòng rõ ràng bên dưới tiêu đề.",
                "variables": {"child[1]": "<p>...</p>"},
                "output": ["Góc STEM của Minh", "Hôm nay mình học cấu trúc thẻ HTML."],
            },
            {
                "line": 4,
                "explain": "Tạo danh sách `<ul>` chứa 2 mục con `<li>` hiển thị dấu chấm đầu dòng gọn gàng.",
                "variables": {"child[2]": "<ul> (2 mục <li>)"},
                "output": ["Góc STEM của Minh", "Hôm nay mình học cấu trúc thẻ HTML.", "• Vật lý", "• Tin học"],
            },
        ],
        "why_written": (
            "Dùng đúng thẻ ngữ nghĩa (`<h1>` cho tiêu đề, `<ul>/<li>` cho danh sách thay vì gõ toàn bộ trong `<div>`) giúp trình đọc màn hình cho người khiếm thị và máy tìm kiếm hiểu chính xác cấu trúc nội dung."
        ),
        "why_output": (
            "Các thẻ `<h1>`, `<p>`, `<ul>` đều là phần tử khối (`block`), nên trình duyệt tự xếp chúng thành từng hàng dọc rõ ràng từ trên xuống dưới."
        ),
        "common_pitfall": (
            "Mở thẻ `<h1>` nhưng quên thẻ đóng `</h1>` làm toàn bộ văn bản bên dưới bị phình to thành tiêu đề."
        ),
        "starter_html": (
            "<div class=\"intro\">\n"
            "  <h1>Xin chào STEM-EduAI</h1>\n"
            "  <p>Đây là trang web đầu tiên của em.</p>\n"
            "  <ul>\n"
            "    <li>Python</li>\n"
            "    <li>HTML &amp; CSS</li>\n"
            "  </ul>\n"
            "</div>"
        ),
        "starter_css": (
            "body { font-family: system-ui, sans-serif; padding: 16px; color: #14151A; }\n"
            ".intro { background: #FFFFFF; border: 1px solid #E2DED4; border-radius: 10px; padding: 16px; }\n"
            "h1 { color: #1D4ED8; margin: 0 0 8px; font-size: 20px; }"
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "HTML_CSS_LIVE",
                "prompt_md": "Tạo một thẻ giới thiệu bản thân có: **1 tiêu đề `<h1>`**, **1 đoạn văn `<p>`** và **1 danh sách `<ul>` chứa ít nhất 2 mục `<li>`**.",
                "starter_code": "<section class=\"intro\">\n  <h1>Tên của em</h1>\n  <p>Em thích học STEM.</p>\n  <!-- Thêm danh sách ul gồm 2 thẻ li bên dưới -->\n</section>",
                "expected_answers": [],
                "validation_rules": {
                    "checks": [
                        {"label": "Có thẻ tiêu đề chính <h1>...</h1>", "target": "html", "regex": "<h1\\b[^>]*>[\\s\\S]+?</h1>"},
                        {"label": "Có thẻ đoạn văn <p>...</p>", "target": "html", "regex": "<p\\b[^>]*>[\\s\\S]+?</p>"},
                        {"label": "Có danh sách <ul> và ít nhất 2 thẻ <li>", "target": "html", "regex": "<ul\\b[^>]*>[\\s\\S]*?<li\\b[^>]*>[\\s\\S]+?</li>[\\s\\S]*?<li\\b[^>]*>[\\s\\S]+?</li>[\\s\\S]*?</ul>"},
                    ]
                },
                "hint_text": "Bên trong `<section>`, viết `<ul><li>Mục 1</li><li>Mục 2</li></ul>`.",
                "solution_code": "<section class=\"intro\">\n  <h1>Nguyễn Minh Anh</h1>\n  <p>Em đang học lập trình web cơ bản.</p>\n  <ul>\n    <li>Vật lý</li>\n    <li>Tin học</li>\n  </ul>\n</section>",
                "why_solution": "Đặt các thẻ `<li>` lồng bên trong `<ul>` tuân thủ chuẩn cây DOM của HTML5, giúp trình duyệt tự thụt lề và gắn dấu chấm đầu dòng.",
                "why_result": "Trình duyệt dựng cây DOM gồm tiêu đề lớn ở trên, đoạn giới thiệu ở giữa và danh sách 2 dòng rõ ràng bên dưới.",
            },
            {
                "order_index": 2,
                "exercise_type": "HTML_CSS_LIVE",
                "prompt_md": "Bổ sung thêm **1 liên kết `<a href=\"...\">`** hoặc **1 tiêu đề phụ `<h2>`** bên trong trang HTML và giữ nguyên `<h1>`.",
                "starter_code": "<div class=\"intro\">\n  <h1>Nhật ký học tập</h1>\n  <p>Bài học đầu tiên về thẻ HTML.</p>\n</div>",
                "expected_answers": [],
                "validation_rules": {
                    "checks": [
                        {"label": "Giữ thẻ tiêu đề chính <h1>", "target": "html", "regex": "<h1\\b[^>]*>[\\s\\S]+?</h1>"},
                        {"label": "Có thẻ tiêu đề phụ <h2> hoặc liên kết <a href=...>", "target": "html", "regex": "(<h2\\b[^>]*>[\\s\\S]+?</h2>|<a\\b[^>]*href\\s*=\\s*[\"'][^\"']+[\"'][^>]*>[\\s\\S]+?</a>)"},
                    ]
                },
                "hint_text": "Thêm dòng `<h2>Mục tiêu tuần này</h2>` hoặc `<a href=\"#muc-tieu\">Xem mục tiêu</a>` vào bên trong `<div>`.",
                "solution_code": "<div class=\"intro\">\n  <h1>Nhật ký học tập</h1>\n  <h2>Mục tiêu tuần này</h2>\n  <p>Hoàn thành 4 bài HTML &amp; CSS cơ bản.</p>\n</div>",
                "why_solution": "Phân cấp tiêu đề từ `<h1>` → `<h2>` tạo dàn ý rõ ràng cho người đọc lướt nhanh nội dung chính.",
                "why_result": "Trình duyệt hiển thị `<h2>` nhỏ hơn `<h1>` một bậc nhưng vẫn đậm hơn đoạn `<p>` thường.",
            },
        ],
    },
    {
        "track_slug": "html_css",
        "slug": "html-02-mau-sac-va-box-model",
        "level_code": "MIDDLE",
        "order_index": 2,
        "title": "Màu sắc, Typography và Mô hình Hộp CSS (Box Model)",
        "duration_min": 20,
        "summary": "Làm chủ 4 lớp Content – Padding – Border – Margin và lý do cần box-sizing: border-box.",
        "diagram_type": "CSS_BOX_MODEL",
        "theory_md": (
            "### 1. Mọi phần tử HTML đều là một chiếc hộp 4 lớp\n"
            "Từ trong ra ngoài: **Content** (chữ/ảnh) → **Padding** (đệm bên trong viền) → **Border** (đường viền) → **Margin** (khoảng cách đẩy các hộp xung quanh ra xa).\n\n"
            "### 2. Tại sao chuyên gia luôn đặt `box-sizing: border-box`?\n"
            "Mặc định (`content-box`), khi bạn đặt `width: 200px; padding: 20px;`, hộp sẽ phình thành `240px` gây vỡ bố cục! "
            "Đặt `box-sizing: border-box` giữ tổng chiều rộng **đúng chính xác `200px`**."
        ),
        "example_code": (
            ".the-mon {\n"
            "  box-sizing: border-box;\n"
            "  background: #FFFFFF;\n"
            "  border: 1px solid #E2DED4;\n"
            "  border-radius: 10px;\n"
            "  padding: 16px;\n"
            "  margin-bottom: 12px;\n"
            "}"
        ),
        "trace_steps": [
            {
                "line": 2,
                "explain": "Khóa quy tắc tính kích thước `border-box` để padding và border nằm gọn trong width.",
                "variables": {"box-sizing": "border-box"},
                "output": ["Kích thước hộp ổn định"],
            },
            {
                "line": 4,
                "explain": "Vẽ viền mảnh 1px màu trung tính `#E2DED4` và bo góc `10px` tạo cảm giác thẻ giấy sắc nét.",
                "variables": {"border": "1px solid #E2DED4", "border-radius": "10px"},
                "output": ["Khung thẻ hiện rõ trên nền trang"],
            },
            {
                "line": 6,
                "explain": "Tạo khoảng thở bên trong `padding: 16px` để chữ không dính sát đường viền.",
                "variables": {"padding": "16px", "margin-bottom": "12px"},
                "output": ["Chữ thoáng mắt, cách thẻ kế tiếp 12px"],
            },
        ],
        "why_written": (
            "Phân biệt rạch ròi `padding` (khoảng thở bên trong thẻ, ăn màu nền của thẻ) và `margin` (khoảng trống trong suốt bên ngoài thẻ) "
            "giúp bạn kiểm soát khoảng cách chính xác tới từng pixel."
        ),
        "why_output": (
            "Nhờ có `padding: 16px`, nền trắng `#FFFFFF` mở rộng bao quanh nội dung chữ, viền `1px` ôm gọn ở ngoài và `margin-bottom: 12px` tách thẻ tiếp theo xuống dưới."
        ),
        "common_pitfall": (
            "Nhầm dùng `margin` thay cho `padding` làm chữ vẫn dính sát đường viền khung thẻ."
        ),
        "starter_html": (
            "<div class=\"box\">\n"
            "  <h2>Thẻ kiến thức Vật lý</h2>\n"
            "  <p>Định luật II Newton: F = m × a.</p>\n"
            "</div>"
        ),
        "starter_css": (
            "body { font-family: system-ui, sans-serif; background: #F7F6F2; padding: 16px; }\n"
            ".box {\n"
            "  background: #FFFFFF;\n"
            "  /* Thêm padding, border và border-radius ở đây */\n"
            "}"
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "HTML_CSS_LIVE",
                "prompt_md": "Hoàn thiện CSS cho `.box`: thêm **`padding`** (ví dụ `16px`), **`border`** (ví dụ `1px solid #1D4ED8`) và **`border-radius`** (`10px`).",
                "starter_code": ".box {\n  background: #FFFFFF;\n  padding: 16px;\n}",
                "expected_answers": [],
                "validation_rules": {
                    "checks": [
                        {"label": "Đặt khoảng đệm bên trong (padding)", "target": "css", "regex": "padding\\s*:"},
                        {"label": "Đặt đường viền khung (border)", "target": "css", "regex": "border\\s*:"},
                        {"label": "Bo góc thẻ (border-radius)", "target": "css", "regex": "border-radius\\s*:"},
                    ]
                },
                "hint_text": "Thêm 3 dòng trong `.box { ... }`: `padding: 16px;`, `border: 1px solid #1D4ED8;`, `border-radius: 10px;`.",
                "solution_code": ".box {\n  box-sizing: border-box;\n  background: #FFFFFF;\n  padding: 16px;\n  border: 1px solid #1D4ED8;\n  border-radius: 10px;\n}",
                "why_solution": "Kết hợp `padding` + `border` + `border-radius` tạo ra cấu trúc thẻ rõ ràng mà không cần đổ bóng nặng nề.",
                "why_result": "Trên khung xem trước, thẻ trắng tách biệt hẳn khỏi nền giấy `#F7F6F2`, chữ cách viền đều 16px và 4 góc bo tròn mượt.",
            },
            {
                "order_index": 2,
                "exercise_type": "HTML_CSS_LIVE",
                "prompt_md": "Bổ sung **`box-sizing: border-box;`** và đổi màu chữ tiêu đề **`color`** trong CSS để hoàn chỉnh Box Model chuẩn.",
                "starter_code": ".box {\n  background: #FFFFFF;\n  padding: 16px;\n  border: 1px solid #E2DED4;\n  border-radius: 10px;\n}",
                "expected_answers": [],
                "validation_rules": {
                    "checks": [
                        {"label": "Có box-sizing: border-box", "target": "css", "regex": "box-sizing\\s*:\\s*border-box"},
                        {"label": "Có thiết lập màu chữ (color)", "target": "css", "regex": "(?:^|[;{}\\s])color\\s*:"},
                    ]
                },
                "hint_text": "Thêm `box-sizing: border-box;` vào `.box` và thêm `h2 { color: #1D4ED8; }`.",
                "solution_code": ".box {\n  box-sizing: border-box;\n  background: #FFFFFF;\n  padding: 16px;\n  border: 1px solid #E2DED4;\n  border-radius: 10px;\n}\nh2 { color: #1D4ED8; margin-top: 0; }",
                "why_solution": "`border-box` đảm bảo chiều rộng thẻ không bị cộng dồn thêm padding và border khi chia lưới nhiều cột.",
                "why_result": "Tiêu đề chuyển sang màu xanh Cobalt nổi bật và kích thước khung thẻ giữ đúng tỷ lệ thiết kế.",
            },
        ],
    },
    {
        "track_slug": "html_css",
        "slug": "html-03-flexbox-va-css-grid",
        "level_code": "HIGH",
        "order_index": 3,
        "title": "Bố cục hiện đại với Flexbox và CSS Grid",
        "duration_min": 25,
        "summary": "Sắp xếp thẻ thành hàng ngang/lưới nhiều cột đều tăm tắp bằng display: flex, grid và gap.",
        "diagram_type": "CSS_BOX_MODEL",
        "theory_md": (
            "### 1. Khi nào dùng Flexbox, khi nào dùng Grid?\n"
            "- **Flexbox (`display: flex`)** cho bố cục **1 chiều** (1 hàng nút, thanh điều hướng Header, căn giữa ngang–dọc).\n"
            "- **CSS Grid (`display: grid`)** cho bố cục **2 chiều** nhiều hàng × nhiều cột (như lưới thẻ môn học `grid-template-columns: repeat(2, 1fr)`).\n\n"
            "### 2. Dùng `gap` thay cho `margin` lẻ tẻ\n"
            "`gap: 12px;` tự tạo khoảng cách đều giữa các thẻ con mà không bị thừa khoảng trống ở rìa ngoài."
        ),
        "example_code": (
            ".grid-mon {\n"
            "  display: grid;\n"
            "  grid-template-columns: repeat(2, 1fr);\n"
            "  gap: 12px;\n"
            "}"
        ),
        "trace_steps": [
            {
                "line": 2,
                "explain": "Bật chế độ lưới 2 chiều cho phần tử cha `.grid-mon`.",
                "variables": {"display": "grid"},
                "output": ["Kích hoạt hệ lưới CSS Grid"],
            },
            {
                "line": 3,
                "explain": "`repeat(2, 1fr)` chia chiều rộng làm 2 cột bằng nhau tuyệt đối (mỗi cột 1 phần bằng nhau).",
                "variables": {"columns": "1fr | 1fr"},
                "output": ["[Cột 1] [Cột 2]"],
            },
            {
                "line": 4,
                "explain": "`gap: 12px` tạo rãnh thoáng đều 12px giữa cả hàng và cột.",
                "variables": {"gap": "12px"},
                "output": ["Lưới 2 cột căn thẳng mép trái và phải"],
            },
        ],
        "why_written": (
            "Đơn vị `1fr` (1 fraction — 1 phần của không gian còn lại sau khi trừ `gap`) giúp trình duyệt tự tính chiều rộng chính xác "
            "mà không cần tự trừ `calc(50% - 6px)` dễ sai số."
        ),
        "why_output": (
            "4 thẻ con tự động xếp gọn thành 2 hàng × 2 cột cân đối, mép ngoài thẳng tắp và khe hở giữa mọi thẻ đều nhau `12px`."
        ),
        "common_pitfall": (
            "Đặt `display: flex` lên thẻ con thay vì **thẻ cha** bọc ngoài, làm các thẻ con không hề xếp ngang."
        ),
        "starter_html": (
            "<div class=\"board\">\n"
            "  <div class=\"item\">Toán học</div>\n"
            "  <div class=\"item\">Vật lý</div>\n"
            "  <div class=\"item\">Hóa học</div>\n"
            "  <div class=\"item\">Tin học</div>\n"
            "</div>"
        ),
        "starter_css": (
            "body { font-family: system-ui, sans-serif; background: #F7F6F2; padding: 16px; }\n"
            ".board {\n"
            "  /* Đặt display: flex hoặc display: grid và gap tại đây */\n"
            "}\n"
            ".item { background: #FFFFFF; border: 1px solid #E2DED4; border-radius: 10px; padding: 12px; font-weight: 600; }"
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "HTML_CSS_LIVE",
                "prompt_md": "Biến `.board` thành **lưới 2 cột** bằng CSS Grid (`display: grid`, `grid-template-columns`, `gap`).",
                "starter_code": ".board {\n  display: grid;\n}",
                "expected_answers": [],
                "validation_rules": {
                    "checks": [
                        {"label": "Bật display: grid trên khung cha", "target": "css", "regex": "display\\s*:\\s*grid"},
                        {"label": "Khai báo số cột bằng grid-template-columns", "target": "css", "regex": "grid-template-columns\\s*:"},
                        {"label": "Có khoảng cách đều giữa các ô (gap)", "target": "css", "regex": "gap\\s*:"},
                    ]
                },
                "hint_text": "Trong `.board`, viết: `display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px;`.",
                "solution_code": ".board {\n  display: grid;\n  grid-template-columns: repeat(2, 1fr);\n  gap: 12px;\n}",
                "why_solution": "CSS Grid kiểm soát trực tiếp cấu trúc cột từ thẻ cha nên mọi thẻ con luôn đồng đều chiều rộng và chiều cao theo hàng.",
                "why_result": "4 thẻ môn học tự động xếp thành lưới 2×2 gọn gàng với khe hở 12px.",
            },
            {
                "order_index": 2,
                "exercise_type": "HTML_CSS_LIVE",
                "prompt_md": "Tạo một thanh tiêu đề nằm ngang bằng **Flexbox**: đặt `display: flex`, `justify-content: space-between` và `align-items: center`.",
                "starter_code": ".board {\n  display: flex;\n}",
                "expected_answers": [],
                "validation_rules": {
                    "checks": [
                        {"label": "Dùng display: flex", "target": "css", "regex": "display\\s*:\\s*flex"},
                        {"label": "Đẩy 2 đầu bằng justify-content", "target": "css", "regex": "justify-content\\s*:"},
                        {"label": "Căn giữa dọc bằng align-items: center", "target": "css", "regex": "align-items\\s*:\\s*center"},
                    ]
                },
                "hint_text": "Thêm `display: flex; justify-content: space-between; align-items: center; gap: 10px;` vào `.board`.",
                "solution_code": ".board {\n  display: flex;\n  justify-content: space-between;\n  align-items: center;\n  gap: 10px;\n  flex-wrap: wrap;\n}",
                "why_solution": "`justify-content` căn chỉnh dọc theo trục chính (ngang), còn `align-items: center` căn giữa theo trục phụ (dọc).",
                "why_result": "Các thẻ con xếp thẳng một hàng ngang, căn tâm dọc đều nhau và tự giãn đều không gian.",
            },
        ],
    },
    {
        "track_slug": "html_css",
        "slug": "html-04-responsive-va-css-variables",
        "level_code": "UNIVERSITY",
        "order_index": 4,
        "title": "Thiết kế Responsive (@media), Biến CSS (--var) & Hệ thống Component",
        "duration_min": 30,
        "summary": "Xây dựng Design Tokens bằng CSS Variables và thích ứng bố cục đa màn hình bằng @media query.",
        "diagram_type": "HTML_DOM_TREE",
        "theory_md": (
            "### 1. Biến CSS (`:root` và `var(--...)`)\n"
            "Khai báo màu thương hiệu, nền và viền tập trung một chỗ ở `:root`. Khi cần đổi chủ đề Sáng ↔ Tối, chỉ cần đổi giá trị biến mà **không phải sửa hàng trăm dòng CSS**.\n\n"
            "### 2. Responsive Mobile-First với `@media`\n"
            "Mặc định xếp 1 cột gọn cho điện thoại (`360px`), sau đó dùng `@media (min-width: 640px)` để mở rộng lên 2–3 cột trên máy tính bảng và laptop."
        ),
        "example_code": (
            ":root {\n"
            "  --brand: #1D4ED8;\n"
            "  --surface: #FFFFFF;\n"
            "}\n"
            ".panel { display: grid; grid-template-columns: 1fr; gap: 12px; }\n"
            "@media (min-width: 480px) {\n"
            "  .panel { grid-template-columns: repeat(2, 1fr); }\n"
            "}"
        ),
        "trace_steps": [
            {
                "line": 1,
                "explain": "Định nghĩa Design Tokens `--brand` và `--surface` tại nút gốc `:root`.",
                "variables": {"--brand": "#1D4ED8", "--surface": "#FFFFFF"},
                "output": ["Mọi component dùng chung 1 bảng màu"],
            },
            {
                "line": 5,
                "explain": "Mobile-first: màn hình nhỏ (<480px) hiển thị 1 cột rộng rãi, dễ bấm bằng ngón tay.",
                "variables": {"width < 480px": "1 cột (1fr)"},
                "output": ["Bố cục dọc gọn trên điện thoại"],
            },
            {
                "line": 6,
                "explain": "Khi khung rộng từ `480px` trở lên, luật `@media` kích hoạt chuyển sang lưới 2 cột.",
                "variables": {"width >= 480px": "2 cột (1fr 1fr)"},
                "output": ["Tự thích ứng sang 2 cột trên màn hình rộng"],
            },
        ],
        "why_written": (
            "Design Tokens (`--var`) tách rời ý nghĩa màu sắc khỏi mã hex cứng, giúp đồng bộ hệ thống thiết kế lớn. "
            "Viết Mobile-First (`min-width`) giúp mã gọn hơn và tải nhẹ trên điện thoại."
        ),
        "why_output": (
            "Trình duyệt liên tục đánh giá điều kiện chiều rộng viewport trong `@media` và thay thế `var(--brand)` bằng `#1D4ED8` ngay khi vẽ giao diện."
        ),
        "common_pitfall": (
            "Quên hai dấu gạch ngang `--` trước tên biến CSS (phải là `--brand`, không phải `brand`) hoặc viết thiếu dấu ngoặc quanh điều kiện `@media (min-width: ...)`."
        ),
        "starter_html": (
            "<div class=\"panel\">\n"
            "  <article class=\"card\"><h3>Khối 1</h3><p>Dùng biến CSS và Responsive.</p></article>\n"
            "  <article class=\"card\"><h3>Khối 2</h3><p>Tự đổi số cột theo chiều rộng.</p></article>\n"
            "</div>"
        ),
        "starter_css": (
            ":root {\n"
            "  --brand: #1D4ED8;\n"
            "}\n"
            "body { font-family: system-ui, sans-serif; background: #F7F6F2; padding: 14px; }\n"
            ".panel { display: grid; grid-template-columns: 1fr; gap: 10px; }\n"
            ".card { background: #FFFFFF; border: 1px solid #E2DED4; border-radius: 10px; padding: 12px; }\n"
            "h3 { margin: 0 0 6px; color: var(--brand); }"
        ),
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "HTML_CSS_LIVE",
                "prompt_md": "Khai báo ít nhất 1 biến CSS trong `:root` (dạng `--...`), sử dụng nó bằng `var(--...)` và bổ sung 1 quy tắc `@media` Responsive.",
                "starter_code": ":root {\n  --brand: #1D4ED8;\n}\n.panel { display: grid; grid-template-columns: 1fr; gap: 10px; }\n/* Thêm @media (min-width: 420px) ở đây */",
                "expected_answers": [],
                "validation_rules": {
                    "checks": [
                        {"label": "Khai báo biến CSS (--tên-biến)", "target": "css", "regex": "--[a-zA-Z0-9_-]+\\s*:"},
                        {"label": "Gọi biến bằng hàm var(--...)", "target": "css", "regex": "var\\(\\s*--[a-zA-Z0-9_-]+"},
                        {"label": "Có quy tắc thích ứng @media (...)", "target": "css", "regex": "@media\\s*\\([^)]+\\)"},
                    ]
                },
                "hint_text": "Thêm đoạn `@media (min-width: 420px) { .panel { grid-template-columns: repeat(2, 1fr); } }` vào cuối CSS.",
                "solution_code": ":root {\n  --brand: #1D4ED8;\n  --card-bg: #FFFFFF;\n}\n.panel { display: grid; grid-template-columns: 1fr; gap: 10px; }\n.card { background: var(--card-bg); border: 1px solid #E2DED4; border-radius: 10px; padding: 12px; }\nh3 { color: var(--brand); }\n@media (min-width: 420px) {\n  .panel { grid-template-columns: repeat(2, 1fr); }\n}",
                "why_solution": "Kết hợp biến CSS với `@media` là nền tảng của mọi hệ thống giao diện hiện đại: dễ đổi theme và không bị vỡ khung trên mọi kích cỡ màn hình.",
                "why_result": "Khung xem trước đổi màu tiêu đề theo biến `--brand` và tự tách thành 2 cột khi khung rộng hơn 420px.",
            },
            {
                "order_index": 2,
                "exercise_type": "HTML_CSS_LIVE",
                "prompt_md": "Thêm hiệu ứng chuyển trạng thái nhẹ `:hover` cho `.card` kèm `transition` (150ms–200ms) và giữ biến `var(--...)`.",
                "starter_code": ":root { --brand: #1D4ED8; }\n.card { background: #FFFFFF; border: 1px solid #E2DED4; border-radius: 10px; padding: 12px; }",
                "expected_answers": [],
                "validation_rules": {
                    "checks": [
                        {"label": "Sử dụng biến CSS var(--...)", "target": "css", "regex": "var\\(\\s*--[a-zA-Z0-9_-]+"},
                        {"label": "Có trạng thái tương tác :hover", "target": "css", "regex": ":hover\\s*\\{"},
                        {"label": "Có chuyển động có kiểm soát (transition)", "target": "css", "regex": "transition\\s*:"},
                    ]
                },
                "hint_text": "Thêm `transition: border-color 180ms ease-out;` vào `.card` và `.card:hover { border-color: var(--brand); }`.",
                "solution_code": ":root { --brand: #1D4ED8; }\n.card {\n  background: #FFFFFF;\n  border: 1px solid #E2DED4;\n  border-radius: 10px;\n  padding: 12px;\n  transition: border-color 180ms ease-out, transform 180ms ease-out;\n}\n.card:hover {\n  border-color: var(--brand);\n  transform: translateY(-2px);\n}",
                "why_solution": "Phản hồi `:hover` kết hợp `transition` 180ms `ease-out` báo cho người dùng biết thẻ có thể tương tác mà không gây giật mắt.",
                "why_result": "Khi di chuột lên thẻ trong khung xem trước, viền thẻ đổi sang màu `--brand` và nhấc nhẹ 2px.",
            },
        ],
    },
]
