"""
Mở rộng kho học liệu Coding Academy (+10 bài / +25 bài tập -> 30 bài / 66 bài tập)
và English Studio (+10 bài / +30 bài tập -> 30 bài / 90 bài tập) — STEM-EduAI V8.0-B.

Toàn bộ lệnh nạp hoàn toàn idempotent theo `slug` duy nhất, giữ nguyên 100% ID/slug cũ của V6.0 và V6.1.
"""

from __future__ import annotations

import json
import sqlite3
from typing import Any, Dict, List

# =============================================================================
# 10 BÀI LẬP TRÌNH THỰC CHIẾN MỚI (+2 BÀI/NHÁNH × 5 NHÁNH = 25 BÀI TẬP)
# =============================================================================
V8_0_B_CODING_LESSONS: List[Dict[str, Any]] = [
    # --- PYTHON (+2) ---
    {
        "track_slug": "python",
        "slug": "py-05-tap-tin-va-ngoai-le",
        "level_code": "HIGH",
        "order_index": 5,
        "title": "Xử lý Tập tin (with open) & Bắt Ngoại lệ try/except trong Python",
        "duration_min": 25,
        "summary": "Đọc ghi tệp văn bản an toàn bằng câu lệnh `with open()` và xử lý lỗi chia 0 / nhập sai kiểu bằng `try/except/finally`.",
        "diagram_type": "FLOWCHART_IF",
        "theory_md": (
            "### 1. Bắt lỗi chủ động bằng `try / except`\n"
            "Thay vì để chương trình dừng đột ngột khi gặp `ZeroDivisionError` hoặc `ValueError`, ta bọc đoạn lệnh rủi ro trong khối `try` và xử lý an toàn trong `except`.\n\n"
            "### 2. Đọc ghi tệp chuẩn bằng `with open(...)`\n"
            "Cú pháp `with open('diem.txt', 'r', encoding='utf-8') as f:` tự động đóng tệp ngay cả khi có lỗi xảy ra bên trong khối lệnh."
        ),
        "example_code": (
            "def chia_an_toan(a, b):\n"
            "    try:\n"
            "        return a / b\n"
            "    except ZeroDivisionError:\n"
            "        return 0\n"
            "print(chia_an_toan(10, 0))"
        ),
        "trace_steps": [
            {"line": 1, "explain": "Định nghĩa hàm `chia_an_toan(a, b)`.", "variables": {}, "output": []},
            {"line": 3, "explain": "Thử tính `10 / 0` gây ngoại lệ `ZeroDivisionError`.", "variables": {"a": "10", "b": "0"}, "output": []},
            {"line": 5, "explain": "Nhảy vào nhánh `except ZeroDivisionError` và trả về `0` an toàn.", "variables": {"return": "0"}, "output": ["0"]},
        ],
        "why_written": "Đặt phép chia trong khối `try` giúp chương trình tiếp tục vận hành mượt mà thay vì sập toàn bộ khi người dùng nhập mẫu số bằng 0.",
        "why_output": "Vì `b == 0`, Python bắt đúng `ZeroDivisionError` và trả về `0` nên dòng `print` in ra `0`.",
        "common_pitfall": "Dùng `except:` trần không ghi rõ loại lỗi dễ che giấu lỗi cú pháp hoặc lỗi tên biến khó gỡ bug.",
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Đoạn code Python sau in ra **giá trị nào**?",
                "starter_code": "try:\n    x = int('abc')\nexcept ValueError:\n    x = -1\nprint(x)",
                "expected_answers": ["-1"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "`int('abc')` không chuyển được chuỗi chữ sang số nguyên nên phát sinh `ValueError`.",
                "solution_code": "-1",
                "why_solution": "Nhánh `except ValueError` bắt đúng lỗi ép kiểu và gán `x = -1`.",
                "why_result": "Dòng `print(x)` in ra `-1` thay vì báo lỗi dừng chương trình.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền **từ khóa** thích hợp để mở tệp tự động đóng sau khi dùng xong:",
                "starter_code": "___ open('data.txt', 'r', encoding='utf-8') as f:\n    text = f.read()",
                "expected_answers": ["with"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Context manager trong Python bắt đầu bằng từ khóa 4 chữ cái `with`.",
                "solution_code": "with",
                "why_solution": "`with` đảm bảo gọi `f.close()` tự động kể cả khi có ngoại lệ.",
                "why_result": "Tệp được đọc xong và giải phóng tài nguyên hệ điều hành ngay lập tức.",
            },
            {
                "order_index": 3,
                "exercise_type": "FIX_BUG",
                "prompt_md": "Sửa tên ngoại lệ sai khi chia cho số 0 trong dòng `except`: (nhập đúng tên lớp ngoại lệ)",
                "starter_code": "try:\n    res = 8 / 0\nexcept DivideError:\n    res = 0",
                "expected_answers": ["ZeroDivisionError", "except ZeroDivisionError:"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Tên chuẩn của lỗi chia cho 0 trong Python là `ZeroDivisionError`.",
                "solution_code": "ZeroDivisionError",
                "why_solution": "Python đặt tên lớp lỗi chia cho 0 là `ZeroDivisionError`, không phải `DivideError`.",
                "why_result": "Sau khi sửa, phép chia `8 / 0` được bắt gọn và gán `res = 0`.",
            },
        ],
    },
    {
        "track_slug": "python",
        "slug": "py-06-tu-dien-comprehension",
        "level_code": "UNIVERSITY",
        "order_index": 6,
        "title": "Từ điển (dict), Sắp xếp với key=lambda & List Comprehension",
        "duration_min": 30,
        "summary": "Xử lý dữ liệu dạng ánh xạ khóa–giá trị O(1), tạo danh sách gọn gàng bằng List Comprehension và sắp xếp đa tiêu chí.",
        "diagram_type": "ARRAY_INDEX",
        "theory_md": (
            "### 1. Từ điển `dict` tra cứu tức thì $O(1)$\n"
            "Mỗi phần tử trong `dict` gồm cặp `key: value`, dùng phương thức `d.get(k, 0)` để tránh lỗi `KeyError`.\n\n"
            "### 2. List Comprehension & `sorted(..., key=lambda)`\n"
            "`[x * x for x in nums if x % 2 == 0]` vừa lọc vừa biến đổi danh sách trong 1 dòng rõ nghĩa."
        ),
        "example_code": (
            "nums = [1, 2, 3, 4]\n"
            "evens_sq = [x * x for x in nums if x % 2 == 0]\n"
            "print(evens_sq)"
        ),
        "trace_steps": [
            {"line": 1, "explain": "Khởi tạo danh sách `nums = [1, 2, 3, 4]`.", "variables": {"nums": "[1, 2, 3, 4]"}, "output": []},
            {"line": 2, "explain": "Lọc số chẵn (2, 4) rồi bình phương thành `[4, 16]`.", "variables": {"evens_sq": "[4, 16]"}, "output": []},
            {"line": 3, "explain": "In danh sách kết quả.", "variables": {"evens_sq": "[4, 16]"}, "output": ["[4, 16]"]},
        ],
        "why_written": "List Comprehension giúp mã xử lý dữ liệu ngắn gọn, nhanh hơn vòng `for` + `append` thông thường.",
        "why_output": "Chỉ 2 và 4 thỏa `x % 2 == 0`; bình phương chúng thu được `[4, 16]`.",
        "common_pitfall": "Truy cập `d['chua_co']` thay vì `d.get('chua_co', 0)` gây lỗi `KeyError`.",
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Đoạn code sau in ra **con số nào**?",
                "starter_code": "scores = {'An': 9, 'Binh': 8}\nprint(scores.get('Chi', 5))",
                "expected_answers": ["5"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Khóa `'Chi'` chưa tồn tại trong `scores`, nên `.get()` trả về giá trị mặc định.",
                "solution_code": "5",
                "why_solution": "`dict.get(key, default)` trả về `default` khi `key` không có trong từ điển.",
                "why_result": "Vì `'Chi'` không nằm trong `scores`, màn hình in ra `5`.",
            },
            {
                "order_index": 2,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Kết quả của `len([x for x in range(1, 7) if x % 2 == 1])` là **bao nhiêu**?",
                "starter_code": "odd_nums = [x for x in range(1, 7) if x % 2 == 1]\nprint(len(odd_nums))",
                "expected_answers": ["3"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Liệt kê các số lẻ trong 1, 2, 3, 4, 5, 6.",
                "solution_code": "3",
                "why_solution": "`range(1, 7)` sinh 1..6; các số lẻ gồm `[1, 3, 5]` gồm 3 phần tử.",
                "why_result": "`len([1, 3, 5])` trả về đúng `3`.",
            },
        ],
    },
    # --- C (+2) ---
    {
        "track_slug": "c",
        "slug": "c-05-chuoi-char-va-string-h",
        "level_code": "HIGH",
        "order_index": 5,
        "title": "Chuỗi ký tự char[] & Thư viện <string.h> trong Ngôn ngữ C",
        "duration_min": 25,
        "summary": "Hiểu ký tự kết thúc chuỗi `'\\0'`, cách dùng `strlen`, `strcpy`, `strcmp` và tránh tràn bộ đệm (Buffer Overflow).",
        "diagram_type": "ARRAY_INDEX",
        "theory_md": (
            "### 1. Chuỗi trong C là mảng `char[]` kết thúc bằng `'\\0'`\n"
            "Chuỗi `\"STEM\"` gồm 4 ký tự hiển thị cộng thêm 1 byte kết thúc null `'\\0'` ở cuối (tổng 5 byte bộ nhớ).\n\n"
            "### 2. Các hàm chuẩn trong `<string.h>`\n"
            "- `strlen(s)`: trả về độ dài chuỗi (không tính `'\\0'`).\n"
            "- `strcmp(a, b)`: trả về `0` khi hai chuỗi giống hệt nhau (không dùng `a == b` vì đó là so sánh địa chỉ!)."
        ),
        "example_code": (
            "#include <stdio.h>\n"
            "#include <string.h>\n"
            "int main() {\n"
            "    char s[10] = \"STEM\";\n"
            "    printf(\"%zu\", strlen(s));\n"
            "    return 0;\n"
            "}"
        ),
        "trace_steps": [
            {"line": 4, "explain": "Cấp mảng 10 byte lưu `'S','T','E','M','\\0'`.", "variables": {"s": "\"STEM\""}, "output": []},
            {"line": 5, "explain": "`strlen(s)` đếm đến trước `'\\0'` và in ra `4`.", "variables": {"strlen(s)": "4"}, "output": ["4"]},
        ],
        "why_written": "Hiểu byte `'\\0'` giúp lập trình viên C cấp đủ kích thước mảng `len + 1` để tránh ghi đè vùng nhớ kế cận.",
        "why_output": "`strlen(\"STEM\")` đếm 4 ký tự trước byte `'\\0'` nên in ra `4`.",
        "common_pitfall": "So sánh chuỗi bằng `if (s1 == s2)` chỉ so sánh địa chỉ con trỏ chứ không so sánh nội dung chữ; phải dùng `strcmp(s1, s2) == 0`.",
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "`strlen(\"EduAI\")` trong C trả về **con số nào**?",
                "starter_code": "char name[] = \"EduAI\";\nprintf(\"%zu\", strlen(name));",
                "expected_answers": ["5"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "`strlen` đếm số ký tự không tính byte `'\\0'`.",
                "solution_code": "5",
                "why_solution": "Chuỗi `\"EduAI\"` gồm đúng 5 ký tự E-d-u-A-I.",
                "why_result": "Hàm `strlen` dừng khi gặp `'\\0'` và trả về `5`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền tên **hàm trong `<string.h>`** dùng để so sánh nội dung hai chuỗi `a` và `b` bằng nhau:",
                "starter_code": "if (___(a, b) == 0) { printf(\"Giong nhau\"); }",
                "expected_answers": ["strcmp"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Viết tắt của string compare (6 ký tự).",
                "solution_code": "strcmp",
                "why_solution": "`strcmp(a, b)` so sánh từng mã ASCII và trả `0` khi hai chuỗi trùng khớp.",
                "why_result": "Điều kiện `strcmp(a, b) == 0` đúng khi và chỉ khi nội dung `a` và `b` y hệt nhau.",
            },
            {
                "order_index": 3,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Để lưu chuỗi `\"C2025\"` (5 chữ cái), mảng `char buf[?]` cần tối thiểu bao nhiêu byte để chứa đủ cả ký tự kết thúc `'\\0'`?",
                "starter_code": "char buf[___] = \"C2025\";",
                "expected_answers": ["6"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Độ dài chuỗi + 1 byte cho `'\\0'`.",
                "solution_code": "6",
                "why_solution": "5 ký tự + 1 ký tự null `'\\0'` = 6 byte tối thiểu.",
                "why_result": "Khai báo `char buf[6]` vừa khít không gây tràn bộ nhớ.",
            },
        ],
    },
    {
        "track_slug": "c",
        "slug": "c-06-struct-danh-sach-lien-ket",
        "level_code": "UNIVERSITY",
        "order_index": 6,
        "title": "Struct & Danh sách Liên kết Đơn (Linked List) cơ bản trong C",
        "duration_min": 30,
        "summary": "Gom nhóm nhiều trường dữ liệu thành kiểu `struct` và nối các nút động bằng con trỏ `next` cùng toán tử mũi tên `->`.",
        "diagram_type": "POINTER_MEMORY",
        "theory_md": (
            "### 1. Kiểu cấu trúc `struct`\n"
            "`struct Node { int data; struct Node *next; };` tạo khuôn mẫu một nút chứa giá trị và con trỏ trỏ tới nút tiếp theo.\n\n"
            "### 2. Truy cập trường qua con trỏ `p->data`\n"
            "Khi `p` là con trỏ trỏ tới `struct`, viết `p->data` tương đương `(*p).data`."
        ),
        "example_code": (
            "struct Node { int data; struct Node *next; };\n"
            "struct Node n2 = {20, NULL};\n"
            "struct Node n1 = {10, &n2};\n"
            "printf(\"%d\", n1.next->data);"
        ),
        "trace_steps": [
            {"line": 2, "explain": "Tạo nút `n2` có `data = 20`, `next = NULL`.", "variables": {"n2.data": "20"}, "output": []},
            {"line": 3, "explain": "Tạo nút `n1` có `data = 10`, trỏ `next` sang địa chỉ `&n2`.", "variables": {"n1.data": "10", "n1.next": "&n2"}, "output": []},
            {"line": 4, "explain": "Theo con trỏ `n1.next` tới `n2` và đọc `data` là `20`.", "variables": {"n1.next->data": "20"}, "output": ["20"]},
        ],
        "why_written": "Danh sách liên kết cho phép chèn hoặc xóa nút ở đầu trong $O(1)$ mà không phải dời cả mảng.",
        "why_output": "`n1.next` giữ địa chỉ của `n2`, nên `n1.next->data` đọc đúng trường `data = 20`.",
        "common_pitfall": "Quên kiểm tra `p != NULL` trước khi truy cập `p->data` sẽ gây lỗi Segmentation Fault.",
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Đoạn code C sau in ra **số mấy**?",
                "starter_code": "struct Point { int x; int y; };\nstruct Point a = {3, 7};\nstruct Point *p = &a;\nprintf(\"%d\", p->x + p->y);",
                "expected_answers": ["10"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "`p->x` bằng 3 và `p->y` bằng 7.",
                "solution_code": "10",
                "why_solution": "Con trỏ `p` trỏ tới `a`, cộng hai trường `3 + 7 = 10`.",
                "why_result": "`printf` in ra `10`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền **toán tử 2 ký tự** để truy cập trường `data` từ con trỏ `struct Node *head`:",
                "starter_code": "printf(\"%d\", head___data);",
                "expected_answers": ["->"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Toán tử mũi tên gồm dấu gạch ngang và dấu lớn hơn.",
                "solution_code": "->",
                "why_solution": "`head->data` là cú pháp rút gọn của `(*head).data` khi `head` là con trỏ struct.",
                "why_result": "Chương trình truy xuất đúng giá trị lưu tại nút `head`.",
            },
        ],
    },
    # --- C++ (+2) ---
    {
        "track_slug": "cpp",
        "slug": "cpp-05-map-set-lower-bound",
        "level_code": "HIGH",
        "order_index": 5,
        "title": "STL std::map, std::set & Tìm kiếm Nhị phân std::lower_bound trong C++",
        "duration_min": 25,
        "summary": "Lưu tập giá trị duy nhất có thứ tự với `std::set`, đếm tần suất bằng `std::map` và tìm phần tử >= x trong O(log n) bằng `lower_bound`.",
        "diagram_type": "ARRAY_INDEX",
        "theory_md": (
            "### 1. `std::set` và `std::map` cài đặt bằng Cây Đỏ-Đen ($O(\\log n)$)\n"
            "- `std::set<int>` tự động loại trùng và luôn giữ phần tử tăng dần.\n"
            "- `std::map<string, int>` đếm tần suất gọn trong 1 dòng: `cnt[word]++`.\n\n"
            "### 2. `std::lower_bound(a.begin(), a.end(), x)`\n"
            "Trả về iterator tới phần tử đầu tiên `>= x` trên mảng đã sắp xếp chỉ trong $O(\\log n)$."
        ),
        "example_code": (
            "set<int> s = {5, 2, 5, 1};\n"
            "cout << s.size(); // 3 phần tử duy nhất: 1, 2, 5"
        ),
        "trace_steps": [
            {"line": 1, "explain": "Chèn 5, 2, 5 (trùng nên bỏ qua), 1 vào `std::set`.", "variables": {"s": "{1, 2, 5}"}, "output": []},
            {"line": 2, "explain": "In kích thước `s.size()` bằng `3`.", "variables": {"s.size()": "3"}, "output": ["3"]},
        ],
        "why_written": "Trong thi HSG Tin học, dùng `set`/`map` và `lower_bound` giúp giảm thuật toán từ $O(n^2)$ xuống $O(n \\log n)$ cực nhanh.",
        "why_output": "`std::set` tự loại bỏ số 5 lặp lại nên kích thước còn đúng `3`.",
        "common_pitfall": "Gọi `lower_bound` trên vector CHƯA được sắp xếp `sort()` sẽ cho kết quả sai hoàn toàn.",
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Đoạn code C++ dùng `std::set` sau in ra **số mấy**?",
                "starter_code": "set<int> s = {4, 1, 4, 2, 1};\ncout << s.size();",
                "expected_answers": ["3"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "`std::set` chỉ giữ mỗi giá trị đúng 1 lần.",
                "solution_code": "3",
                "why_solution": "Các phần tử duy nhất là `{1, 2, 4}` nên `s.size() == 3`.",
                "why_result": "Màn hình in ra `3`.",
            },
            {
                "order_index": 2,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Với `vector<int> v = {2, 5, 8, 12};`, giá trị `*lower_bound(v.begin(), v.end(), 6)` là **bao nhiêu**?",
                "starter_code": "vector<int> v = {2, 5, 8, 12};\ncout << *lower_bound(v.begin(), v.end(), 6);",
                "expected_answers": ["8"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "`lower_bound` tìm phần tử đầu tiên `>= 6`.",
                "solution_code": "8",
                "why_solution": "Trong `{2, 5, 8, 12}`, phần tử đầu tiên lớn hơn hoặc bằng 6 là `8`.",
                "why_result": "Toán tử `*` đọc giá trị tại iterator và in ra `8`.",
            },
            {
                "order_index": 3,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền tên **thư viện chuẩn** chứa hàm `sort` và `lower_bound` trong C++:",
                "starter_code": "#include <___>",
                "expected_answers": ["algorithm"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Tên tiếng Anh của 'thuật toán' viết thường.",
                "solution_code": "algorithm",
                "why_solution": "Header `<algorithm>` cung cấp `std::sort`, `std::lower_bound`, `std::upper_bound`.",
                "why_result": "Chương trình biên dịch chuẩn các hàm tìm kiếm và sắp xếp STL.",
            },
        ],
    },
    {
        "track_slug": "cpp",
        "slug": "cpp-06-de-quy-co-nho-dp",
        "level_code": "UNIVERSITY",
        "order_index": 6,
        "title": "Đệ quy có nhớ (Memoization) & Quy hoạch động (DP) Nhập môn",
        "duration_min": 30,
        "summary": "Biến bài toán Fibonacci / Leo cầu thang từ $O(2^n)$ xuống $O(n)$ bằng mảng lưu trạng thái quy hoạch động `dp[i]`.",
        "diagram_type": "LOOP_CYCLE",
        "theory_md": (
            "### 1. Vì sao đệ quy ngây thơ chậm $O(2^n)$?\n"
            "Gọi `fib(n) = fib(n-1) + fib(n-2)` lặp đi lặp lại cùng bài toán con hàng triệu lần.\n\n"
            "### 2. Công thức Quy hoạch động (Bottom-Up DP)\n"
            "Lưu kết quả đã tính vào mảng `dp`: `dp[0] = 0; dp[1] = 1; dp[i] = dp[i-1] + dp[i-2];` chạy chỉ $O(n)$."
        ),
        "example_code": (
            "int dp[7] = {0, 1};\n"
            "for (int i = 2; i <= 6; i++) dp[i] = dp[i-1] + dp[i-2];\n"
            "cout << dp[6];"
        ),
        "trace_steps": [
            {"line": 1, "explain": "Khởi tạo cơ sở `dp[0]=0, dp[1]=1`.", "variables": {"dp": "[0, 1]"}, "output": []},
            {"line": 2, "explain": "Tính lần lượt dp[2]=1, dp[3]=2, dp[4]=3, dp[5]=5, dp[6]=8.", "variables": {"dp[6]": "8"}, "output": []},
            {"line": 3, "explain": "In `dp[6]` là `8`.", "variables": {"dp[6]": "8"}, "output": ["8"]},
        ],
        "why_written": "Quy hoạch động loại bỏ hoàn toàn tính toán trùng lặp bằng cách lưu kết quả bài toán con vào bảng nhớ.",
        "why_output": "Dãy Fibonacci: 0, 1, 1, 2, 3, 5, 8 → `dp[6] = 8`.",
        "common_pitfall": "Dùng kiểu `int` cho `dp[50]` sẽ bị tràn số nguyên 32-bit; cần dùng `long long`.",
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Bài toán leo cầu thang (mỗi bước đi 1 hoặc 2 bậc): `dp[1]=1, dp[2]=2, dp[i]=dp[i-1]+dp[i-2]`. Giá trị `dp[5]` là **bao nhiêu**?",
                "starter_code": "dp[1] = 1; dp[2] = 2;\nfor (int i = 3; i <= 5; i++) dp[i] = dp[i-1] + dp[i-2];\ncout << dp[5];",
                "expected_answers": ["8"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "dp[3]=3, dp[4]=5, dp[5]=3+5.",
                "solution_code": "8",
                "why_solution": "Số cách leo 5 bậc bằng tổng số cách leo 4 bậc (5) và 3 bậc (3).",
                "why_result": "`dp[5]` bằng `8` cách leo khác nhau.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Để lưu `dp[60]` không bị tràn số nguyên 32-bit trong C++, ta khai báo kiểu dữ liệu số nguyên 64-bit nào?",
                "starter_code": "___ dp[65];",
                "expected_answers": ["long long", "int64_t"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Hai từ giống nhau `long ...`.",
                "solution_code": "long long",
                "why_solution": "`long long` biểu diễn được số nguyên tới ~9×10^18.",
                "why_result": "Mảng `long long dp[65]` tính chính xác Fibonacci tới `n = 90` không tràn.",
            },
        ],
    },
    # --- JAVA (+2) ---
    {
        "track_slug": "java",
        "slug": "java-05-try-catch-va-hashmap",
        "level_code": "HIGH",
        "order_index": 5,
        "title": "Xử lý Ngoại lệ try/catch & Cấu trúc HashMap trong Java",
        "duration_min": 25,
        "summary": "Bắt ngoại lệ an toàn với `try/catch/finally` và quản lý ánh xạ khóa–giá trị tốc độ O(1) bằng `HashMap<K, V>`.",
        "diagram_type": "OOP_CLASS_OBJECT",
        "theory_md": (
            "### 1. Xử lý Ngoại lệ `try / catch / finally`\n"
            "Khối `finally` luôn chạy sau cùng (dù có lỗi hay không) để dọn dẹp tài nguyên.\n\n"
            "### 2. `HashMap<String, Integer>`\n"
            "Dùng `map.put(k, v)` để thêm/cập nhật và `map.getOrDefault(k, 0)` để đọc an toàn tránh `NullPointerException`."
        ),
        "example_code": (
            "HashMap<String, Integer> xp = new HashMap<>();\n"
            "xp.put(\"Python\", 120);\n"
            "System.out.println(xp.getOrDefault(\"Java\", 0));"
        ),
        "trace_steps": [
            {"line": 1, "explain": "Khởi tạo `HashMap` ánh xạ tên môn -> điểm XP.", "variables": {"xp": "{}"}, "output": []},
            {"line": 2, "explain": "Lưu cặp `\"Python\" -> 120`.", "variables": {"xp": "{Python=120}"}, "output": []},
            {"line": 3, "explain": "Không có khóa `\"Java\"` nên `getOrDefault` trả về `0`.", "variables": {"result": "0"}, "output": ["0"]},
        ],
        "why_written": "`getOrDefault` giúp tránh lỗi `NullPointerException` phổ biến nhất trong Java khi làm việc với Map.",
        "why_output": "Vì chưa put `\"Java\"`, `getOrDefault(\"Java\", 0)` in ra `0`.",
        "common_pitfall": "So sánh 2 đối tượng `String` bằng `==` thay vì `.equals()` trong Java dẫn đến sai logic.",
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Đoạn code Java sau in ra **số nào**?",
                "starter_code": "HashMap<String, Integer> m = new HashMap<>();\nm.put(\"A\", 4);\nm.put(\"A\", 9);\nSystem.out.println(m.get(\"A\"));",
                "expected_answers": ["9"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Gọi `put` cùng khóa `\"A\"` sẽ ghi đè giá trị cũ.",
                "solution_code": "9",
                "why_solution": "Mỗi khóa trong `HashMap` là duy nhất; lần `put` thứ 2 thay `4` bằng `9`.",
                "why_result": "`m.get(\"A\")` trả về `9`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền **tên khối lệnh** luôn được thực thi bất kể khối `try` có ném ra ngoại lệ hay không:",
                "starter_code": "try { run(); } catch (Exception e) { log(e); } ___ { cleanup(); }",
                "expected_answers": ["finally"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Từ tiếng Anh nghĩa là 'cuối cùng' (7 chữ cái).",
                "solution_code": "finally",
                "why_solution": "Khối `finally` đảm bảo lệnh dọn dẹp tài nguyên luôn chạy.",
                "why_result": "`cleanup()` luôn chạy an toàn sau cả nhánh `try` lẫn `catch`.",
            },
            {
                "order_index": 3,
                "exercise_type": "FIX_BUG",
                "prompt_md": "Thay toán tử sai khi so sánh nội dung hai chuỗi trong Java (nhập tên phương thức chuẩn):",
                "starter_code": "if (s1 == s2) { /* sai */ }\nif (s1.___(s2)) { /* dung */ }",
                "expected_answers": ["equals"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Phương thức so sánh giá trị chuỗi trong Java là `.equals(...)`.",
                "solution_code": "equals",
                "why_solution": "`==` so sánh tham chiếu vùng nhớ, còn `.equals()` so sánh từng ký tự.",
                "why_result": "Hai chuỗi cùng nội dung luôn trả về `true`.",
            },
        ],
    },
    {
        "track_slug": "java",
        "slug": "java-06-solid-va-stream-api",
        "level_code": "UNIVERSITY",
        "order_index": 6,
        "title": "Nguyên lý Thiết kế SOLID & Java Stream API Nhập môn",
        "duration_min": 30,
        "summary": "Áp dụng Đơn trách nhiệm (SRP), Mở–Đóng (OCP) và xử lý tập dữ liệu kiểu hàm bằng `.stream().filter().map()`.",
        "diagram_type": "OOP_CLASS_OBJECT",
        "theory_md": (
            "### 1. Năm chữ cái vàng SOLID\n"
            "- **S (Single Responsibility):** Mỗi lớp chỉ đảm nhận một trách nhiệm duy nhất.\n"
            "- **O (Open/Closed):** Mở cho mở rộng, đóng cho sửa đổi mã lõi.\n\n"
            "### 2. Java Stream API\n"
            "`list.stream().filter(x -> x > 5).count()` xử lý pipeline sạch sẽ không làm biến đổi danh sách gốc."
        ),
        "example_code": (
            "List<Integer> scores = List.of(4, 7, 9, 6);\n"
            "long passed = scores.stream().filter(s -> s >= 7).count();\n"
            "System.out.println(passed);"
        ),
        "trace_steps": [
            {"line": 1, "explain": "Tạo danh sách điểm `[4, 7, 9, 6]`.", "variables": {"scores": "[4, 7, 9, 6]"}, "output": []},
            {"line": 2, "explain": "Lọc các điểm `>= 7` gồm `7, 9` và đếm được `2`.", "variables": {"passed": "2"}, "output": []},
            {"line": 3, "explain": "In ra `2`.", "variables": {"passed": "2"}, "output": ["2"]},
        ],
        "why_written": "Stream API mô tả rõ 'muốn làm gì' (declarative) thay vì viết nhiều biến đếm vòng lặp thủ công.",
        "why_output": "Có đúng 2 giá trị thỏa `>= 7` (là 7 và 9) nên `count()` in ra `2`.",
        "common_pitfall": "Cố dùng lại một `Stream` đã kết thúc bằng `.count()` sẽ phát sinh `IllegalStateException`.",
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "PREDICT_OUTPUT",
                "prompt_md": "Đoạn Java Stream sau in ra **số mấy**?",
                "starter_code": "long c = List.of(2, 5, 8, 10).stream().filter(n -> n % 2 == 0).count();\nSystem.out.println(c);",
                "expected_answers": ["3"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Đếm các số chẵn trong `[2, 5, 8, 10]`.",
                "solution_code": "3",
                "why_solution": "Các số chẵn là 2, 8, 10 gồm 3 phần tử.",
                "why_result": "`count()` trả về `3`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Trong nguyên lý **SOLID**, chữ cái `S` viết tắt của *___ Responsibility Principle* (nhập 1 từ tiếng Anh):",
                "starter_code": "S = ___ Responsibility Principle",
                "expected_answers": ["Single"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Nghĩa là 'đơn / duy nhất'.",
                "solution_code": "Single",
                "why_solution": "Single Responsibility Principle yêu cầu mỗi class chỉ có một lý do duy nhất để thay đổi.",
                "why_result": "Mã nguồn dễ kiểm thử và bảo trì dài hạn.",
            },
        ],
    },
    # --- HTML & CSS (+2) ---
    {
        "track_slug": "html_css",
        "slug": "web-05-form-va-aria-a11y",
        "level_code": "HIGH",
        "order_index": 5,
        "title": "Biểu mẫu HTML Form & Thuộc tính Trợ năng (Accessibility / ARIA)",
        "duration_min": 25,
        "summary": "Xây dựng form đăng nhập/đăng ký chuẩn ngữ nghĩa gắn `<label for>`, kiểm tra `required` và hỗ trợ trình đọc màn hình với `aria-label`.",
        "diagram_type": "HTML_DOM_TREE",
        "theory_md": (
            "### 1. Liên kết `<label>` và `<input>`\n"
            "Thuộc tính `for=\"email\"` trên `<label>` khớp với `id=\"email\"` của `<input>` giúp bấm vào chữ nhãn cũng tự focus ô nhập.\n\n"
            "### 2. Trợ năng WCAG AA & `aria-label`\n"
            "Nút chỉ có biểu tượng (icon-only) bắt buộc có `aria-label=\"...\"` và trạng thái `:focus-visible` rõ nét."
        ),
        "example_code": (
            "<form>\n"
            "  <label for=\"email\">Email học sinh</label>\n"
            "  <input id=\"email\" type=\"email\" required />\n"
            "  <button type=\"submit\">Gửi đăng ký</button>\n"
            "</form>"
        ),
        "starter_html": "<form class=\"box\">\n  <label for=\"user\">Họ tên</label>\n  <input id=\"user\" type=\"text\" required />\n  <button type=\"submit\">Lưu</button>\n</form>",
        "starter_css": ".box { display: flex; flex-direction: column; gap: 8px; padding: 14px; border: 2px solid #cbd5e1; border-radius: 12px; }\nbutton { background: #1d4ed8; color: #fff; padding: 8px 12px; border: 0; border-radius: 8px; }",
        "trace_steps": [
            {"line": 2, "explain": "Thẻ `<label for=\"email\">` gắn ngữ nghĩa cho ô nhập `#email`.", "variables": {"for": "email"}, "output": []},
            {"line": 3, "explain": "`type=\"email\"` và `required` kích hoạt kiểm tra hợp lệ ngay trên trình duyệt.", "variables": {"valid": "true"}, "output": []},
        ],
        "why_written": "Form có `<label>` và `aria-label` giúp cả người dùng bàn phím lẫn trình đọc màn hình thao tác chính xác đạt chuẩn WCAG AA.",
        "why_output": "Trình duyệt hiển thị nhãn gắn chặt ô nhập email và chặn gửi nếu bỏ trống.",
        "common_pitfall": "Chỉ dùng `placeholder` thay cho `<label>` khiến người dùng quên tên trường ngay khi bắt đầu gõ.",
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền **tên thuộc tính** trên thẻ `<label>` để gắn khớp với `<input id=\"grade\">`:",
                "starter_code": "<label ___=\"grade\">Khối lớp</label>\n<input id=\"grade\" type=\"number\" />",
                "expected_answers": ["for"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Thuộc tính 3 chữ cái `for`.",
                "solution_code": "for",
                "why_solution": "`<label for=\"grade\">` liên kết trực tiếp với phần tử có `id=\"grade\"`.",
                "why_result": "Khi bấm vào chữ 'Khối lớp', con trỏ tự động nhảy vào ô nhập số.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền **thuộc tính ARIA** gán tên đọc cho nút chỉ chứa icon đóng `X`:",
                "starter_code": "<button type=\"button\" ___=\"Đóng hộp thoại\">X</button>",
                "expected_answers": ["aria-label"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Bắt đầu bằng `aria-...`.",
                "solution_code": "aria-label",
                "why_solution": "`aria-label` cung cấp nhãn văn bản rõ nghĩa cho trình đọc màn hình.",
                "why_result": "Nút icon đạt chuẩn trợ năng WCAG AA.",
            },
            {
                "order_index": 3,
                "exercise_type": "HTML_CSS_LIVE",
                "prompt_md": "Tạo một form HTML có thẻ `<label>`, thẻ `<input>` gắn `required` và nút `<button>` nộp bài.",
                "starter_code": "<form>\n  <label for=\"name\">Tên</label>\n  <input id=\"name\" required />\n  <button type=\"submit\">Gửi</button>\n</form>",
                "expected_answers": [],
                "validation_rules": {"required_tags": ["form", "label", "input", "button"], "required_substrings": ["required"]},
                "hint_text": "Giữ đủ 4 thẻ `<form>`, `<label>`, `<input required>`, `<button>`.",
                "solution_code": "<form><label for=\"name\">Tên</label><input id=\"name\" required /><button type=\"submit\">Gửi</button></form>",
                "why_solution": "Đủ cấu trúc Form ngữ nghĩa chuẩn HTML5 và kiểm tra dữ liệu bắt buộc.",
                "why_result": "Khung preview dựng biểu mẫu gọn đẹp và hợp lệ.",
            },
        ],
    },
    {
        "track_slug": "html_css",
        "slug": "web-06-animation-va-dark-mode",
        "level_code": "UNIVERSITY",
        "order_index": 6,
        "title": "CSS Animation mượt, Custom Properties & Dark Mode chuẩn WCAG",
        "duration_min": 30,
        "summary": "Tổ chức biến màu `--bg-surface` / `--text-ink` cho Light–Dark Mode, viết `@keyframes` 60 FPS và tôn trọng `prefers-reduced-motion`.",
        "diagram_type": "CSS_BOX_MODEL",
        "theory_md": (
            "### 1. Biến CSS (`:root` và `.dark`)\n"
            "Đặt token màu ngữ nghĩa ở `:root` và ghi đè trong `.dark` giúp toàn bộ trang đổi giao diện Sáng/Tối tức thì không trùng lặp mã.\n\n"
            "### 2. Chuyển động 60 FPS & `prefers-reduced-motion`\n"
            "Chỉ animate `transform` và `opacity` để dùng GPU, đồng thời tắt chuyển động trong `@media (prefers-reduced-motion: reduce)`."
        ),
        "example_code": (
            ":root { --surface: #FFFDF8; --ink: #1A1D26; }\n"
            ".dark { --surface: #1E2538; --ink: #F1F5F9; }\n"
            ".card { background: var(--surface); color: var(--ink); transition: transform 160ms ease; }"
        ),
        "starter_html": "<div class=\"card\">Thẻ Tactile Dark/Light dùng CSS Variables</div>",
        "starter_css": ":root { --surface: #FFFDF8; --ink: #1A1D26; }\n.card { background: var(--surface); color: var(--ink); padding: 16px; border: 2px solid #cbd5e1; border-radius: 14px; transition: transform 160ms ease; }\n.card:hover { transform: translateY(-2px); }",
        "trace_steps": [
            {"line": 1, "explain": "Khai báo token màu cho chế độ Sáng trong `:root`.", "variables": {"--surface": "#FFFDF8"}, "output": []},
            {"line": 2, "explain": "Ghi đè chính các biến đó trong lớp `.dark` cho chế độ Tối.", "variables": {"--surface": "#1E2538"}, "output": []},
        ],
        "why_written": "Kiến trúc CSS Custom Properties chính là cách STEM-EduAI chuyển mượt giữa Playful Daylight và Cozy Midnight.",
        "why_output": "Thẻ tự đổi màu nền/chữ khi bật `.dark` và nhấc nhẹ 2px khi di chuột.",
        "common_pitfall": "Animate thuộc tính `top`/`width` gây reflow toàn trang; hãy luôn ưu tiên `transform: translateY(...)`.",
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "FILL_CODE",
                "prompt_md": "Điền **hàm CSS** dùng để đọc giá trị biến `--color-primary`:",
                "starter_code": ".btn { background-color: ___(--color-primary); }",
                "expected_answers": ["var"],
                "validation_rules": {"normalize": "trim"},
                "hint_text": "Tên hàm 3 chữ cái `var`.",
                "solution_code": "var",
                "why_solution": "Cú pháp chuẩn CSS Custom Properties là `var(--ten-bien)`.",
                "why_result": "Nút tự động nhận đúng màu theo chế độ Sáng hoặc Tối đang bật.",
            },
            {
                "order_index": 2,
                "exercise_type": "HTML_CSS_LIVE",
                "prompt_md": "Viết đoạn CSS có định nghĩa `:root` chứa biến `--bg` và áp dụng `var(--bg)` kèm `transition` cho `.card`.",
                "starter_code": "<style>\n:root { --bg: #FFFDF8; }\n.card { background: var(--bg); transition: transform 150ms ease; }\n</style>\n<div class=\"card\">STEM V8.0</div>",
                "expected_answers": [],
                "validation_rules": {"required_substrings": [":root", "var(--bg)", "transition"]},
                "hint_text": "Đảm bảo giữ đủ `:root`, `var(--bg)` và `transition`.",
                "solution_code": "<style>:root { --bg: #FFFDF8; } .card { background: var(--bg); transition: transform 150ms ease; }</style><div class=\"card\">STEM V8.0</div>",
                "why_solution": "Kết hợp biến CSS ngữ nghĩa và chuyển động mượt đúng chuẩn thiết kế hiện đại.",
                "why_result": "Thẻ hiển thị đúng nền từ biến `--bg` và chuyển trạng thái êm ái.",
            },
        ],
    },
]


# =============================================================================
# 10 BÀI TIẾNG ANH MỚI (+30 BÀI TẬP ĐỦ 4 DẠNG -> TỔNG 30 BÀI / 90 BÀI TẬP)
# =============================================================================
V8_0_B_ENGLISH_LESSONS: List[Dict[str, Any]] = [
    # --- K12 (+2: Lớp 9 & Lớp 12) ---
    {
        "track_slug": "k12",
        "slug": "en-k12-grade-09-tenses-sva",
        "level_code": "GRADE_9",
        "grade_number": 9,
        "cert_code": None,
        "cefr_level": "A2+",
        "order_index": 13,
        "title": "Lớp 9 (Ôn thi vào 10): Tổng ôn Thì & Hòa hợp Chủ–Vị (Subject–Verb Agreement)",
        "duration_min": 25,
        "summary": "Nắm vững 6 thì cốt lõi thi tuyển sinh lớp 10 và các quy tắc hòa hợp chủ–vị dễ nhầm: `each/every`, `the number of` vs `a number of`.",
        "vocab": [
            {"word": "agreement", "pos": "n", "ipa": "/əˈɡriːmənt/", "meaning": "sự hòa hợp, đồng thuận", "example_en": "Subject-verb agreement is essential in writing.", "example_vi": "Sự hòa hợp chủ–vị rất quan trọng khi viết."},
            {"word": "majority", "pos": "n", "ipa": "/məˈdʒɒrəti/", "meaning": "đa số", "example_en": "A majority of students enjoy lab experiments.", "example_vi": "Đa số học sinh thích thí nghiệm phòng lab."},
            {"word": "accurately", "pos": "adv", "ipa": "/ˈækjərətli/", "meaning": "một cách chính xác", "example_en": "She solved the physics problem accurately.", "example_vi": "Bạn ấy giải bài vật lý rất chính xác."},
            {"word": "participate", "pos": "v", "ipa": "/pɑːrˈtɪsɪpeɪt/", "meaning": "tham gia", "example_en": "Every student participates in the STEM club.", "example_vi": "Mỗi học sinh đều tham gia CLB STEM."},
        ],
        "grammar_md": (
            "### 1. Quy tắc vàng Hòa hợp Chủ–Vị (SVA)\n"
            "- `Each / Every + N (số ít)` $\\rightarrow$ **Động từ số ít** (`Each student has a laptop`).\n"
            "- `The number of + N (số nhiều)` $\\rightarrow$ **V số ít**; `A number of + N (số nhiều)` $\\rightarrow$ **V số nhiều**.\n"
            "- `Neither A nor B` / `Either A or B` $\\rightarrow$ chia động từ theo chủ ngữ **gần nhất (`B`)**."
        ),
        "formula": [
            {"label": "The number of + N(s)", "value": "V số ít (is / has)", "tone": "primary"},
            {"label": "A number of + N(s)", "value": "V số nhiều (are / have)", "tone": "accent"},
            {"label": "Neither A nor B", "value": "V chia theo B", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Nam", "en": "Why is it 'The number of clubs is growing' instead of 'are'?", "vi": "Sao lại là 'The number of clubs is growing' mà không phải 'are'?"},
            {"speaker": "Lan", "en": "Because the main subject is 'the number' (singular), not 'clubs'!", "vi": "Vì chủ ngữ chính là 'the number' (số ít) chứ không phải 'clubs'!"},
        ],
        "common_mistakes": [
            {"wrong": "Every students have a book.", "right": "Every student has a book.", "reason": "Sau `Every` là danh từ số ít và động từ chia số ít (`has`)."},
            {"wrong": "The number of cars are increasing.", "right": "The number of cars is increasing.", "reason": "`The number of` nhấn mạnh 'con số' nên chia động từ số ít `is`."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Chọn đáp án đúng hoàn thành câu: `The number of STEM projects at our school ___ doubled this year.`",
                "audio_text": "",
                "options": ["has", "have", "are", "were"],
                "expected_answers": ["has"],
                "hint_text": "Chủ ngữ chính là `The number` (số ít).",
                "why_correct": "`The number of + N số nhiều` luôn đi với động từ chia số ít (`has doubled`).",
                "grammar_tip": "Nhớ nhanh: **THE** number = số ít (`is/has`); **A** number (= many) = số nhiều (`are/have`).",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Chia động từ `be` ở hiện tại đơn: `Neither Minh nor his friends ___ late for class.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["are"],
                "hint_text": "Chia theo chủ ngữ đứng gần động từ nhất (`his friends`).",
                "why_correct": "`his friends` là danh từ số nhiều nên chia `are`.",
                "grammar_tip": "Cấu trúc `Neither A nor B` luôn chia động từ theo `B`.",
            },
            {
                "order_index": 3,
                "exercise_type": "SENTENCE_ORDER",
                "prompt_text": "Sắp xếp thành câu đúng hòa hợp chủ–vị:",
                "audio_text": "",
                "options": ["student", "has", "Every", "a", "notebook"],
                "expected_answers": ["Every student has a notebook", "Every student has a notebook."],
                "hint_text": "Bắt đầu bằng `Every student ...`.",
                "why_correct": "`Every student` (số ít) + `has` + `a notebook`.",
                "grammar_tip": "Luôn dùng danh từ đếm được số ít ngay sau `Every` và `Each`.",
            },
        ],
    },
    {
        "track_slug": "k12",
        "slug": "en-k12-grade-12-exam2025-cloze",
        "level_code": "GRADE_12",
        "grade_number": 12,
        "cert_code": None,
        "cefr_level": "B1+",
        "order_index": 14,
        "title": "Lớp 12 (Đề TN 2025): Chiến thuật Đọc điền Thông báo & Sắp xếp Đoạn văn",
        "duration_min": 25,
        "summary": "Làm chủ dạng đề tốt nghiệp THPT 2025 mới: đọc điền tờ rơi/thông báo, mệnh đề quan hệ rút gọn và sắp xếp hội thoại/đoạn văn logic.",
        "vocab": [
            {"word": "cohesion", "pos": "n", "ipa": "/kəʊˈhiːʒn/", "meaning": "tính liên kết mạch lạc", "example_en": "Linking words improve paragraph cohesion.", "example_vi": "Từ nối giúp tăng tính liên kết đoạn văn."},
            {"word": "consequently", "pos": "adv", "ipa": "/ˈkɒnsɪkwəntli/", "meaning": "do đó, hệ quả là", "example_en": "He practiced daily; consequently, his score rose.", "example_vi": "Cậu ấy luyện mỗi ngày; do đó điểm số tăng cao."},
            {"word": "renewable", "pos": "adj", "ipa": "/rɪˈnjuːəbl/", "meaning": "có thể tái tạo", "example_en": "Solar power is a clean renewable energy source.", "example_vi": "Điện mặt trời là nguồn năng lượng tái tạo sạch."},
            {"word": "initiative", "pos": "n", "ipa": "/ɪˈnɪʃətɪv/", "meaning": "sáng kiến", "example_en": "Our school launched a green STEM initiative.", "example_vi": "Trường tôi phát động sáng kiến STEM xanh."},
        ],
        "grammar_md": (
            "### 1. Mệnh đề quan hệ rút gọn (Rất hay gặp trong Đề 2025)\n"
            "- Chủ động $\\rightarrow$ dùng **V-ing**: `Students participating in the contest...`\n"
            "- Bị động $\\rightarrow$ dùng **V3/ed**: `The robot designed by class 12A...`\n\n"
            "### 2. Mẹo sắp xếp đoạn văn 3 bước\n"
            "Tìm câu mở chủ đề (không chứa đại từ thay thế `This/They/However`) $\\rightarrow$ ghép cặp `First / Second / Finally` $\\rightarrow$ chốt câu kết `In conclusion / Therefore`."
        ),
        "formula": [
            {"label": "Rút gọn chủ động", "value": "N + V-ing", "tone": "primary"},
            {"label": "Rút gọn bị động", "value": "N + V3/ed", "tone": "accent"},
            {"label": "Trình tự đoạn", "value": "Topic → Linkers → Result", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Minh", "en": "How do you solve the paragraph ordering task so fast?", "vi": "Sao cậu làm câu sắp xếp đoạn văn nhanh thế?"},
            {"speaker": "Hoa", "en": "I look for pronoun clues like 'This initiative' and connect them back to the noun.", "vi": "Mình nhìn đại từ chỉ định như 'This initiative' rồi nối ngược về danh từ gốc."},
        ],
        "common_mistakes": [
            {"wrong": "The machine designing in 2024 works well.", "right": "The machine designed in 2024 works well.", "reason": "Cái máy 'được thiết kế' (bị động) nên rút gọn bằng phân từ 2 `designed`."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Hoàn thành câu rút gọn mệnh đề quan hệ: `The solar car ___ by students won first prize.`",
                "audio_text": "",
                "options": ["building", "built", "was built", "builds"],
                "expected_answers": ["built"],
                "hint_text": "Chiếc xe 'được chế tạo' bởi học sinh (nghĩa bị động) và câu đã có động từ chính `won`.",
                "why_correct": "Rút gọn mệnh đề quan hệ bị động `which was built` thành quá khứ phân từ `built`.",
                "grammar_tip": "Nếu câu đã có 1 động từ chính (`won`), chỗ trống sau danh từ thường là rút gọn `V-ing` hoặc `V3/ed`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Điền từ nối mang nghĩa 'Tuy nhiên' (1 từ, bắt đầu bằng `H`): `The experiment failed twice; ___, the team did not give up.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["however"],
                "hint_text": "Trạng từ nối tương phản đứng giữa `;` và `,`.",
                "why_correct": "`however` nối hai mệnh đề mang ý đối lập một cách trang trọng.",
                "grammar_tip": "Cấu trúc chuẩn: `Clause 1; however, Clause 2.`",
            },
            {
                "order_index": 3,
                "exercise_type": "LISTEN_PICK",
                "prompt_text": "Nghe thông báo và chọn đúng ngày diễn ra Ngày hội STEM:",
                "audio_text": "The annual STEM Science Fair will take place this Saturday morning in the main hall.",
                "options": ["Saturday morning in the main hall", "Monday evening in the library", "Friday afternoon online", "Sunday night at the stadium"],
                "expected_answers": ["Saturday morning in the main hall"],
                "hint_text": "Chú ý thời gian `Saturday morning` và địa điểm `main hall`.",
                "why_correct": "Thông báo nêu rõ `this Saturday morning in the main hall`.",
                "grammar_tip": "Khi nghe thông báo, tập trung bắt từ khóa Thời gian (When) và Địa điểm (Where).",
            },
        ],
    },
    # --- COMMUNICATION (+4: ZERO, BASIC, CONVERSATIONAL, CONFIDENT) ---
    {
        "track_slug": "communication",
        "slug": "en-comm-04-zero-linking-stress",
        "level_code": "ZERO",
        "grade_number": None,
        "cert_code": None,
        "cefr_level": "Pre-A1",
        "order_index": 5,
        "title": "Cấp 0 (Mở rộng): Nối âm Tự nhiên & Quy tắc Trọng âm Từ cốt lõi",
        "duration_min": 20,
        "summary": "Lý giải vì sao nghe người bản xứ bị 'nuốt âm' và thực hành nối phụ âm–nguyên âm (`check it out`, `an apple`) cùng trọng âm 2 âm tiết.",
        "vocab": [
            {"word": "stress", "pos": "n", "ipa": "/stres/", "meaning": "trọng âm của từ", "example_en": "Put the stress on the first syllable.", "example_vi": "Hãy nhấn trọng âm vào âm tiết đầu."},
            {"word": "syllable", "pos": "n", "ipa": "/ˈsɪləbl/", "meaning": "âm tiết", "example_en": "'Teacher' has two syllables.", "example_vi": "Từ 'Teacher' có hai âm tiết."},
            {"word": "connect", "pos": "v", "ipa": "/kəˈnekt/", "meaning": "nối lại, kết nối", "example_en": "Connect the final consonant to the next vowel.", "example_vi": "Nối phụ âm cuối với nguyên âm tiếp theo."},
            {"word": "record", "pos": "n/v", "ipa": "/ˈrekɔːrd/ – /rɪˈkɔːrd/", "meaning": "kỷ lục (n) / ghi âm (v)", "example_en": "Please record your voice clearly.", "example_vi": "Hãy ghi âm giọng nói của bạn rõ ràng."},
        ],
        "grammar_md": (
            "### 1. Quy tắc Nối âm (Linking Sounds)\n"
            "Khi từ trước kết thúc bằng **phụ âm** và từ sau bắt đầu bằng **nguyên âm** (`a, e, i, o, u`), ta nối liền hơi: `an_apple`, `turn_on`, `check_it_out`.\n\n"
            "### 2. Mẹo Trọng âm từ 2 âm tiết\n"
            "- Hầu hết **Danh từ & Tính từ 2 âm tiết** nhấn âm 1 (`TEACH-er`, `HAP-py`).\n"
            "- Hầu hết **Động từ 2 âm tiết** nhấn âm 2 (`be-GIN`, `re-LAX`)."
        ),
        "formula": [
            {"label": "Phụ âm + Nguyên âm", "value": "an_apple / turn_on", "tone": "primary"},
            {"label": "Danh từ 2 âm tiết", "value": "Nhấn âm 1 (ˈstudent)", "tone": "accent"},
            {"label": "Động từ 2 âm tiết", "value": "Nhấn âm 2 (reˈlax)", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Coach", "en": "Try saying 'turn it on' smoothly without stopping!", "vi": "Thử đọc mượt 'turn it on' không ngắt quãng nhé!"},
            {"speaker": "Learner", "en": "Tur-ni-ton! Oh, that sounds much more natural!", "vi": "Tur-ni-ton! Ồ, nghe tự nhiên hơn hẳn!"},
        ],
        "common_mistakes": [
            {"wrong": "Đọc đều ngang tất cả âm tiết không có trọng âm", "right": "Nhấn to, rõ và cao giọng hơn ở âm tiết có dấu `ˈ` trong IPA", "reason": "Trong Tiếng Anh, trọng âm sai dễ khiến người bản xứ không nhận ra từ quen thuộc."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Cụm từ nào sau đây có hiện tượng **nối phụ âm cuối với nguyên âm đầu** (`C + V`)?",
                "audio_text": "",
                "options": ["turn on", "big dog", "red car", "my book"],
                "expected_answers": ["turn on"],
                "hint_text": "Tìm từ đầu kết thúc bằng phụ âm và từ sau bắt đầu bằng nguyên âm (a, e, i, o, u).",
                "why_correct": "`turn` kết thúc bằng `/n/` và `on` bắt đầu bằng `/ɒ/` → nối liền thành `/tɜːr-nɒn/`.",
                "grammar_tip": "Nối âm giúp nói liền hơi và nghe hiểu người bản xứ nhanh gấp đôi.",
            },
            {
                "order_index": 2,
                "exercise_type": "SENTENCE_ORDER",
                "prompt_text": "Sắp xếp câu yêu cầu bật đèn gọn gàng:",
                "audio_text": "",
                "options": ["on", "Please", "the", "turn", "light"],
                "expected_answers": ["Please turn on the light", "Please turn on the light."],
                "hint_text": "`Please` + cụm động từ `turn on` + `the light`.",
                "why_correct": "Cụm động từ `turn on` đi liền tạo câu lịch sự tự nhiên.",
                "grammar_tip": "Cũng có thể nói `turn the light on`, nhưng `turn on the light` rất chuẩn cho người mới.",
            },
            {
                "order_index": 3,
                "exercise_type": "LISTEN_PICK",
                "prompt_text": "Nghe câu có nối âm và chọn đúng nội dung:",
                "audio_text": "I eat an apple every afternoon.",
                "options": ["I eat an apple every afternoon.", "I buy a banana every morning.", "I read a novel every night.", "I draw a map every week."],
                "expected_answers": ["I eat an apple every afternoon."],
                "hint_text": "Nghe cụm nối âm `an_apple`.",
                "why_correct": "Câu đọc nối `eat_an_apple` rõ ràng với mốc thời gian `every afternoon`.",
                "grammar_tip": "Luyện nói nối `an_apple` 5 lần để quen cơ miệng.",
            },
        ],
    },
    {
        "track_slug": "communication",
        "slug": "en-comm-05-basic-travel-airport",
        "level_code": "BASIC",
        "grade_number": None,
        "cert_code": None,
        "cefr_level": "A1",
        "order_index": 6,
        "title": "Cấp 1 (Mở rộng): Giao tiếp Du lịch, Sân bay & Đặt phòng Khách sạn",
        "duration_min": 20,
        "summary": "Tự tin làm thủ tục check-in sân bay, hỏi cửa khởi hành (boarding gate), nhận phòng khách sạn và hỏi đường khi đi du lịch.",
        "vocab": [
            {"word": "boarding pass", "pos": "n", "ipa": "/ˈbɔːrdɪŋ pæs/", "meaning": "thẻ lên máy bay", "example_en": "Here is my passport and boarding pass.", "example_vi": "Đây là hộ chiếu và thẻ lên máy bay của tôi."},
            {"word": "luggage", "pos": "n", "ipa": "/ˈlʌɡɪdʒ/", "meaning": "hành lý (không đếm được)", "example_en": "I have one piece of carry-on luggage.", "example_vi": "Tôi có một kiện hành lý xách tay."},
            {"word": "reservation", "pos": "n", "ipa": "/ˌrezərˈveɪʃn/", "meaning": "đặt chỗ trước", "example_en": "I have a reservation under the name Hoang.", "example_vi": "Tôi có đặt phòng trước dưới tên Hoàng."},
            {"word": "departure", "pos": "n", "ipa": "/dɪˈpɑːrtʃər/", "meaning": "giờ/cửa khởi hành", "example_en": "Check the departure board for Gate 12.", "example_vi": "Xem bảng khởi hành tìm Cửa số 12."},
        ],
        "grammar_md": (
            "### Mẫu câu sinh tồn tại Sân bay & Khách sạn\n"
            "- **Check-in:** `I'd like to check in for my flight to Singapore.`\n"
            "- **Chọn ghế:** `Could I have a window seat / an aisle seat, please?`\n"
            "- **Nhận phòng:** `I have a reservation under the name...`"
        ),
        "formula": [
            {"label": "Đề nghị lịch sự", "value": "Could I have + [N], please?", "tone": "primary"},
            {"label": "Hỏi vị trí", "value": "Excuse me, where is + [Gate]?", "tone": "accent"},
            {"label": "Check-in phòng", "value": "I have a reservation under...", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Staff", "en": "Good morning! May I see your passport and ticket?", "vi": "Chào buổi sáng! Tôi có thể xem hộ chiếu và vé của bạn không?"},
            {"speaker": "Traveler", "en": "Sure, here they are. Could I have a window seat, please?", "vi": "Vâng, đây ạ. Cho tôi xin một ghế cạnh cửa sổ được không?"},
        ],
        "common_mistakes": [
            {"wrong": "I have two luggages.", "right": "I have two pieces of luggage.", "reason": "`luggage` là danh từ không đếm được nên không thêm `s`."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Cách nói ĐÚNG ngữ pháp khi bạn có 2 kiện hành lý là:",
                "audio_text": "",
                "options": ["I have two luggages.", "I have two pieces of luggage.", "I have a luggages.", "I have many luggages."],
                "expected_answers": ["I have two pieces of luggage."],
                "hint_text": "`luggage` là danh từ không đếm được.",
                "why_correct": "Dùng đơn vị đếm `pieces of luggage` hoặc `bags`.",
                "grammar_tip": "Tương tự với `information` và `advice`: không bao giờ thêm `-s`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Điền 1 từ hoàn thành câu nhận phòng: `I have a ___ under the name Nguyen.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["reservation", "booking"],
                "hint_text": "Nghĩa là 'sự đặt chỗ trước' (bắt đầu bằng `r` hoặc `b`).",
                "why_correct": "`reservation` (hoặc `booking`) là từ chuẩn khi check-in khách sạn.",
                "grammar_tip": "Nhớ cụm `under the name [Tên bạn]`.",
            },
            {
                "order_index": 3,
                "exercise_type": "LISTEN_PICK",
                "prompt_text": "Nghe thông báo sân bay và chọn đúng số cửa ra máy bay:",
                "audio_text": "Passengers for flight VN123, please proceed to Boarding Gate 14.",
                "options": ["Boarding Gate 14", "Boarding Gate 40", "Check-in Desk 4", "Baggage Claim 12"],
                "expected_answers": ["Boarding Gate 14"],
                "hint_text": "Phân biệt `fourteen` (14) và `forty` (40).",
                "why_correct": "Thông báo gọi rõ `Boarding Gate 14` (four-TEEN).",
                "grammar_tip": "Số đuôi `-teen` nhấn âm 2, số đuôi `-ty` nhấn âm 1.",
            },
        ],
    },
    {
        "track_slug": "communication",
        "slug": "en-comm-06-conv-group-email",
        "level_code": "CONVERSATIONAL",
        "grade_number": None,
        "cert_code": None,
        "cefr_level": "A2",
        "order_index": 7,
        "title": "Cấp 2 (Mở rộng): Thảo luận Nhóm & Viết Email Học thuật Chuyên nghiệp",
        "duration_min": 25,
        "summary": "Nêu đề xuất lịch sự trong nhóm dự án STEM và viết email gửi giảng viên đúng bố cục: Subject, Salutation, Body, Sign-off.",
        "vocab": [
            {"word": "attached", "pos": "adj", "ipa": "/əˈtætʃt/", "meaning": "được đính kèm", "example_en": "Please find our project report attached.", "example_vi": "Xin gửi đính kèm báo cáo dự án của nhóm em."},
            {"word": "deadline", "pos": "n", "ipa": "/ˈdedlaɪn/", "meaning": "hạn chót", "example_en": "Let's finish the slides before the deadline.", "example_vi": "Hãy hoàn thành slide trước hạn chót."},
            {"word": "clarify", "pos": "v", "ipa": "/ˈklærəfaɪ/", "meaning": "làm rõ", "example_en": "Could you clarify the grading rubric?", "example_vi": "Thầy có thể làm rõ tiêu chí chấm điểm không ạ?"},
            {"word": "appreciate", "pos": "v", "ipa": "/əˈpriːʃieɪt/", "meaning": "trân trọng, cảm kích", "example_en": "I greatly appreciate your helpful feedback.", "example_vi": "Em rất trân trọng góp ý hữu ích của thầy."},
        ],
        "grammar_md": (
            "### Bố cục 4 phần của Email Học thuật Chuẩn\n"
            "1. **Subject:** Rõ mã môn + nội dung (`[STEM-125] Submission of Lab Report 3`).\n"
            "2. **Salutation:** `Dear Mr. Phuc,` / `Dear Professor,`\n"
            "3. **Body:** Ngắn gọn: `I am writing to...` / `Please find attached...`\n"
            "4. **Sign-off:** `Best regards,` / `Sincerely,` + Họ tên & MSSV."
        ),
        "formula": [
            {"label": "Mở mục đích", "value": "I am writing to + V...", "tone": "primary"},
            {"label": "Đính kèm tệp", "value": "Please find [file] attached.", "tone": "accent"},
            {"label": "Kết lịch sự", "value": "Best regards, / Sincerely,", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Khang", "en": "What if we divide the coding and testing tasks equally?", "vi": "Hay là chúng ta chia đều phần code và kiểm thử nhé?"},
            {"speaker": "Nhu", "en": "That sounds reasonable! I will email our plan to the teacher tonight.", "vi": "Nghe hợp lý đấy! Tối nay mình sẽ gửi email kế hoạch cho thầy."},
        ],
        "common_mistakes": [
            {"wrong": "Hi teacher, send me the slides!", "right": "Dear Mr. Phuc, could you please share the lecture slides?", "reason": "Tránh câu mệnh lệnh trực tiếp khi viết email cho giảng viên."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Câu mở đầu email gửi giảng viên nào trang trọng và tự nhiên nhất?",
                "audio_text": "",
                "options": [
                    "I am writing to submit our STEM project proposal.",
                    "Hey bro, look at my file.",
                    "I want you open this now.",
                    "Give me a good score please.",
                ],
                "expected_answers": ["I am writing to submit our STEM project proposal."],
                "hint_text": "Chọn mẫu câu `I am writing to...` lịch sự.",
                "why_correct": "`I am writing to + V` nêu mục đích trực diện, trang trọng và chuẩn quốc tế.",
                "grammar_tip": "Đừng bao giờ gửi email không có dòng tiêu đề (`Subject`)!",
            },
            {
                "order_index": 2,
                "exercise_type": "SENTENCE_ORDER",
                "prompt_text": "Sắp xếp câu thông báo đính kèm tệp chuẩn email công việc:",
                "audio_text": "",
                "options": ["attached", "report", "Please", "our", "find"],
                "expected_answers": ["Please find our report attached", "Please find our report attached."],
                "hint_text": "`Please find` + `our report` + `attached`.",
                "why_correct": "`Please find [tài liệu] attached.` là cụm chuẩn phổ biến nhất trong email chuyên nghiệp.",
                "grammar_tip": "Kiểm tra đã thực sự bấm đính kèm tệp trước khi bấm Send!",
            },
            {
                "order_index": 3,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Điền 1 động từ nghĩa là 'làm rõ' (bắt đầu bằng `c`): `Could you ___ the second requirement?`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["clarify"],
                "hint_text": "clari...",
                "why_correct": "`clarify` là động từ học thuật lịch sự khi muốn hỏi lại cho rõ yêu cầu.",
                "grammar_tip": "Sau `Could you` luôn dùng động từ nguyên mẫu không `to`.",
            },
        ],
    },
    {
        "track_slug": "communication",
        "slug": "en-comm-07-conf-debate-presentation",
        "level_code": "CONFIDENT",
        "grade_number": None,
        "cert_code": None,
        "cefr_level": "B1",
        "order_index": 8,
        "title": "Cấp 3 (Mở rộng): Tranh biện & Thuyết trình Đồ án bằng Tiếng Anh",
        "duration_min": 25,
        "summary": "Dẫn dắt bài thuyết trình đồ án mạch lạc bằng từ chuyển ý (Signposting) và phản biện lịch sự theo khung 'Acknowledge → Counter → Evidence'.",
        "vocab": [
            {"word": "demonstrate", "pos": "v", "ipa": "/ˈdemənstreɪt/", "meaning": "trình diễn, chứng minh", "example_en": "Next, let me demonstrate our live ML dashboard.", "example_vi": "Tiếp theo, tôi xin trình diễn bảng điều khiển ML thực tế."},
            {"word": "evidence", "pos": "n", "ipa": "/ˈevɪdəns/", "meaning": "bằng chứng, số liệu chứng minh", "example_en": "Our benchmark provides clear evidence of accuracy.", "example_vi": "Bảng đối chứng cung cấp bằng chứng rõ về độ chính xác."},
            {"word": "perspective", "pos": "n", "ipa": "/pərˈspektɪv/", "meaning": "góc nhìn, quan điểm", "example_en": "From a pedagogical perspective, feedback must be clear.", "example_vi": "Từ góc nhìn sư phạm, phản hồi phải rõ ràng."},
            {"word": "summarize", "pos": "v", "ipa": "/ˈsʌməraɪz/", "meaning": "tóm tắt lại", "example_en": "To summarize, our system passes all 340 tests.", "example_vi": "Tóm lại, hệ thống của chúng tôi vượt qua toàn bộ 340 bài test."},
        ],
        "grammar_md": (
            "### 1. Ngôn ngữ Dẫn dắt Thuyết trình (Signposting)\n"
            "- **Mở đầu:** `Good morning everyone. Today I would like to present...`\n"
            "- **Chuyển phần:** `Moving on to the next point...` / `Let's take a closer look at...`\n"
            "- **Phản biện lịch sự:** `I see your point; however, our data shows that...`"
        ),
        "formula": [
            {"label": "Chuyển slide", "value": "Moving on to + [Topic]...", "tone": "primary"},
            {"label": "Phản biện mềm", "value": "I see your point; however, ...", "tone": "accent"},
            {"label": "Kết thúc Q&A", "value": "Thank you. I welcome your questions.", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Judge", "en": "Does your AI still work without an Internet connection?", "vi": "AI của bạn có chạy được khi mất Internet không?"},
            {"speaker": "Presenter", "en": "That is a great question. Yes, our local RAG and joblib models run 100% offline.", "vi": "Câu hỏi rất hay ạ. Có, hệ thống Local RAG và mô hình joblib chạy ngoại tuyến 100%."},
        ],
        "common_mistakes": [
            {"wrong": "You are wrong! My model is better.", "right": "I understand your concern; however, the benchmark indicates higher F1.", "reason": "Trong phản biện học thuật, luôn thừa nhận góc nhìn đối phương trước khi đưa số liệu phản chứng."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Câu phản biện lịch sự nhất trước hội đồng khi bạn có số liệu khác ý kiến người hỏi là:",
                "audio_text": "",
                "options": [
                    "I see your point; however, our test results indicate otherwise.",
                    "No, you don't understand anything.",
                    "Whatever, I don't agree.",
                    "Because I say so.",
                ],
                "expected_answers": ["I see your point; however, our test results indicate otherwise."],
                "hint_text": "Tìm mẫu thừa nhận (`I see your point`) rồi dẫn số liệu (`however...`).",
                "why_correct": "Cấu trúc Acknowledge + Counter + Evidence thể hiện bản lĩnh học thuật chuyên nghiệp.",
                "grammar_tip": "Dùng `That is a great question` giúp bạn có thêm 2 giây suy nghĩ bình tĩnh.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Điền 1 động từ nghĩa là 'trình diễn / minh họa' (bắt đầu bằng `d`): `Now I will ___ how the simulation works.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["demonstrate"],
                "hint_text": "demon...",
                "why_correct": "`demonstrate` là động từ chuẩn khi giới thiệu demo trực tiếp.",
                "grammar_tip": "Sau `will` luôn là động từ nguyên mẫu.",
            },
            {
                "order_index": 3,
                "exercise_type": "LISTEN_PICK",
                "prompt_text": "Nghe đoạn chuyển ý thuyết trình và chọn đúng phần tiếp theo người nói sắp trình bày:",
                "audio_text": "Moving on to the third section, let us examine the security test results.",
                "options": ["The security test results", "The marketing budget", "The history of computers", "The lunch schedule"],
                "expected_answers": ["The security test results"],
                "hint_text": "Nghe cụm `examine the ...`.",
                "why_correct": "Người nói dùng `Moving on to the third section` để dẫn sang `security test results`.",
                "grammar_tip": "Từ nối dẫn dắt giúp khán giả luôn theo kịp mạch trình bày của bạn.",
            },
        ],
    },
    # --- CERTIFICATE (+4: IELTS, TOEIC, VSTEP, CAMBRIDGE) ---
    {
        "track_slug": "certificate",
        "slug": "en-cert-04-ielts-speaking-vocab",
        "level_code": "IELTS",
        "grade_number": None,
        "cert_code": "IELTS",
        "cefr_level": "B2",
        "order_index": 5,
        "title": "IELTS Speaking Part 2–3 & Bộ Từ vựng Học thuật (Band 6.5+)",
        "duration_min": 25,
        "summary": "Triển khai bài nói 2 phút theo khung PPF (Past – Present – Future) và thay thế từ phổ thông bằng collocation ghi điểm Lexical Resource.",
        "vocab": [
            {"word": "foster", "pos": "v", "ipa": "/ˈfɒstər/", "meaning": "nuôi dưỡng, thúc đẩy", "example_en": "STEM labs foster creativity among teenagers.", "example_vi": "Phòng lab STEM nuôi dưỡng sự sáng tạo ở thanh thiếu niên."},
            {"word": "indispensable", "pos": "adj", "ipa": "/ˌɪndɪˈspensəbl/", "meaning": "không thể thiếu", "example_en": "Digital literacy has become indispensable today.", "example_vi": "Năng lực số đã trở thành điều không thể thiếu ngày nay."},
            {"word": "drawback", "pos": "n", "ipa": "/ˈdrɔːbæk/", "meaning": "nhược điểm, mặt hạn chế", "example_en": "One major drawback is excessive screen time.", "example_vi": "Một nhược điểm lớn là thời gian nhìn màn hình quá nhiều."},
            {"word": "bridge the gap", "pos": "phrase", "ipa": "/brɪdʒ ðə ɡæp/", "meaning": "thu hẹp khoảng cách", "example_en": "Online platforms help bridge the educational gap.", "example_vi": "Nền tảng trực tuyến giúp thu hẹp khoảng cách giáo dục."},
        ],
        "grammar_md": (
            "### 1. Công thức kéo dài bài nói 2 phút (Part 2): PPF\n"
            "- **Past:** Hoàn cảnh bắt đầu (`When I first discovered...`)\n"
            "- **Present:** Mô tả chi tiết & cảm nhận (`Currently, it plays a vital role...`)\n"
            "- **Future:** Dự định tương lai (`In the foreseeable future, I plan to...`)\n\n"
            "### 2. Nâng cấp từ vựng (Lexical Resource)\n"
            "Thay `very important` $\\rightarrow$ `indispensable / pivotal`; thay `bad point` $\\rightarrow$ `drawback / limitation`."
        ),
        "formula": [
            {"label": "Mở rộng ý Part 3", "value": "Answer → Explain → Example", "tone": "primary"},
            {"label": "Nâng cấp từ vựng", "value": "bad point → major drawback", "tone": "accent"},
            {"label": "Tạo câu phức", "value": "While [A], [B]...", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Examiner", "en": "Do you think AI will replace human teachers?", "vi": "Bạn có nghĩ AI sẽ thay thế giáo viên con người không?"},
            {"speaker": "Candidate", "en": "While AI is indispensable for personalized practice, human teachers remain irreplaceable for empathy and mentorship.", "vi": "Dù AI không thể thiếu để luyện tập cá nhân hóa, giáo viên vẫn không thể thay thế ở sự thấu cảm và dẫn dắt."},
        ],
        "common_mistakes": [
            {"wrong": "Although AI is useful, but it has drawbacks.", "right": "Although AI is useful, it still has certain drawbacks.", "reason": "Trong tiếng Anh tuyệt đối KHÔNG dùng đồng thời cả `Although` và `but` trong cùng một câu."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Chọn câu ĐÚNG ngữ pháp IELTS (tránh lỗi dùng kép `Although... but`):",
                "audio_text": "",
                "options": [
                    "Although online study is flexible, it requires strong self-discipline.",
                    "Although online study is flexible, but it requires strong self-discipline.",
                    "Because online study is flexible, so students like it.",
                    "Despite online study is flexible, it requires discipline.",
                ],
                "expected_answers": ["Although online study is flexible, it requires strong self-discipline."],
                "hint_text": "Không dùng `although... but`, không dùng `because... so`, và sau `despite` là cụm danh từ/V-ing.",
                "why_correct": "`Although + S + V, S + V` là câu phức nhượng bộ chuẩn ghi điểm Grammar.",
                "grammar_tip": "Chỉ chọn MỘT liên từ nối 2 mệnh đề: hoặc `Although`, hoặc `but`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Điền từ vựng học thuật thay cho 'disadvantage / bad point' (bắt đầu bằng `d`): `One major ___ of smartphones is distraction.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["drawback"],
                "hint_text": "draw + back.",
                "why_correct": "`major drawback` là collocation tự nhiên rất được ưa chuộng trong IELTS Band 6.5–7.5.",
                "grammar_tip": "Học từ theo cụm (collocation) như `major drawback`, `foster creativity`.",
            },
            {
                "order_index": 3,
                "exercise_type": "LISTEN_PICK",
                "prompt_text": "Nghe câu trả lời IELTS Part 3 và chọn đúng thông điệp chính:",
                "audio_text": "Interactive labs foster deep understanding rather than rote memorization.",
                "options": [
                    "Labs promote deep understanding over rote learning",
                    "Students should only memorize textbooks",
                    "Labs are too expensive to build",
                    "Tests are more important than experiments",
                ],
                "expected_answers": ["Labs promote deep understanding over rote learning"],
                "hint_text": "`foster` = promote; `rote memorization` = học vẹt.",
                "why_correct": "Người nói khẳng định phòng lab thúc đẩy hiểu sâu thay vì học thuộc lòng máy móc.",
                "grammar_tip": "Kỹ năng nhận diện Paraphrase là chìa khóa đạt điểm cao cả Listening lẫn Reading.",
            },
        ],
    },
    {
        "track_slug": "certificate",
        "slug": "en-cert-05-toeic-homophones-prep",
        "level_code": "TOEIC",
        "grade_number": None,
        "cert_code": "TOEIC",
        "cefr_level": "B1",
        "order_index": 6,
        "title": "TOEIC Listening & Reading: Bẫy Đồng âm & Cụm Giới từ Công sở",
        "duration_min": 25,
        "summary": "Nhận diện nhanh các cặp từ dễ nghe nhầm trong TOEIC Part 1–2 và thuộc lòng cụm giới từ tần suất cao trong Part 5–6.",
        "vocab": [
            {"word": "compliance", "pos": "n", "ipa": "/kəmˈplaɪəns/", "meaning": "sự tuân thủ quy định", "example_en": "All labs operate in compliance with safety rules.", "example_vi": "Mọi phòng lab vận hành tuân thủ quy tắc an toàn."},
            {"word": "submit", "pos": "v", "ipa": "/səbˈmɪt/", "meaning": "nộp (báo cáo/đơn)", "example_en": "Submit the expense form by Friday.", "example_vi": "Nộp phiếu chi trước thứ Sáu."},
            {"word": "in charge of", "pos": "phrase", "ipa": "/ɪn tʃɑːrdʒ əv/", "meaning": "phụ trách, chịu trách nhiệm", "example_en": "Ms. Anh is in charge of the training schedule.", "example_vi": "Cô Anh phụ trách lịch đào tạo."},
            {"word": "prior to", "pos": "prep", "ipa": "/ˈpraɪər tuː/", "meaning": "trước khi (= before)", "example_en": "Review the manual prior to starting the machine.", "example_vi": "Xem hướng dẫn trước khi khởi động máy."},
        ],
        "grammar_md": (
            "### 1. Bộ Cụm Giới từ 'Tủ' TOEIC Part 5\n"
            "- `prior to + N/V-ing` (= before): trước khi\n"
            "- `in compliance with + N`: tuân thủ theo\n"
            "- `responsible for / in charge of + N/V-ing`: phụ trách\n"
            "- `by + mốc thời gian` (hạn chót hoàn thành) vs `until + mốc thời gian` (kéo dài liên tục tới lúc đó)."
        ),
        "formula": [
            {"label": "Hạn chót (Deadline)", "value": "submit BY Friday", "tone": "primary"},
            {"label": "Trạng thái kéo dài", "value": "stay open UNTIL 6 PM", "tone": "accent"},
            {"label": "Trước khi", "value": "prior to + N / V-ing", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Manager", "en": "Please complete the safety checklist prior to entering the lab.", "vi": "Vui lòng hoàn thành bảng kiểm an toàn trước khi vào phòng lab."},
            {"speaker": "Engineer", "en": "Understood. I will submit it by 4 PM today.", "vi": "Đã rõ. Tôi sẽ nộp trước 4 giờ chiều nay."},
        ],
        "common_mistakes": [
            {"wrong": "Please submit the report until Friday.", "right": "Please submit the report by Friday.", "reason": "Hành động nộp bài diễn ra tại một thời điểm trước hạn chót → dùng `by`, không dùng `until`."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "TOEIC Part 5: `All applicants must submit their resumes ___ 5:00 PM on Monday.`",
                "audio_text": "",
                "options": ["by", "until", "since", "between"],
                "expected_answers": ["by"],
                "hint_text": "`submit` là hành động hoàn thành trước hạn chót (deadline).",
                "why_correct": "Dùng `by + mốc thời gian` để chỉ hạn chót hoàn tất một hành động.",
                "grammar_tip": "Phân biệt: `submit BY 5 PM` (nộp trước 5h) ≠ `work UNTIL 5 PM` (làm liên tục đến 5h).",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Điền giới từ 2 chữ cái hoàn thành cụm `prior ___`: `Inspect the wires prior ___ turning on the power.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["to"],
                "hint_text": "`prior` luôn đi với giới từ nào?",
                "why_correct": "`prior to + N / V-ing` nghĩa là 'trước khi'.",
                "grammar_tip": "Lưu ý: `to` ở đây là giới từ nên sau nó dùng `V-ing`, không dùng `V-bare`.",
            },
            {
                "order_index": 3,
                "exercise_type": "LISTEN_PICK",
                "prompt_text": "TOEIC Part 2: Nghe câu hỏi và chọn câu trả lời hợp lý nhất (cẩn thận bẫy từ gần âm):",
                "audio_text": "Who is in charge of ordering the new lab sensors?",
                "options": [
                    "Mr. Phuc from the engineering department.",
                    "The battery is fully charged.",
                    "Yes, I ordered coffee already.",
                    "Next Tuesday morning.",
                ],
                "expected_answers": ["Mr. Phuc from the engineering department."],
                "hint_text": "Câu hỏi bắt đầu bằng `Who` (Ai phụ trách) → đáp án phải chỉ người; tránh bẫy từ `charged` / `ordered`.",
                "why_correct": "Câu hỏi `Who` đòi hỏi tên người/bộ phận phụ trách; các phương án kia là bẫy lặp âm kinh điển của TOEIC.",
                "grammar_tip": "Trong TOEIC Part 2, câu trả lời lặp lại đúng từ trong câu hỏi thường là BẪY!",
            },
        ],
    },
    {
        "track_slug": "certificate",
        "slug": "en-cert-06-vstep-b2-opinion-essay",
        "level_code": "VSTEP",
        "grade_number": None,
        "cert_code": "VSTEP",
        "cefr_level": "B2",
        "order_index": 7,
        "title": "VSTEP B2 (Task 2): Viết Luận Nêu Quan Điểm (Opinion Essay) 4 Đoạn Chuẩn",
        "duration_min": 30,
        "summary": "Cấu trúc bài luận 250 từ đạt Bậc 4 (B2) VSTEP: Mở bài Paraphrase + 2 Thân bài PEEL + Kết bài khẳng định quan điểm & bộ từ nối ăn điểm.",
        "vocab": [
            {"word": "furthermore", "pos": "adv", "ipa": "/ˌfɜːrðərˈmɔːr/", "meaning": "hơn nữa, thêm vào đó", "example_en": "Furthermore, online quizzes provide instant feedback.", "example_vi": "Hơn nữa, trắc nghiệm trực tuyến cung cấp phản hồi tức thì."},
            {"word": "beneficial", "pos": "adj", "ipa": "/ˌbenɪˈfɪʃl/", "meaning": "có lợi, hữu ích", "example_en": "Group projects are highly beneficial for students.", "example_vi": "Dự án nhóm rất có lợi cho học sinh."},
            {"word": "in contrast", "pos": "phrase", "ipa": "/ɪn ˈkɒntrɑːst/", "meaning": "ngược lại, trái lại", "example_en": "In contrast, passive reading leads to faster forgetting.", "example_vi": "Ngược lại, đọc thụ động khiến nhanh quên hơn."},
            {"word": "in conclusion", "pos": "phrase", "ipa": "/ɪn kənˈkluːʒn/", "meaning": "kết luận lại", "example_en": "In conclusion, balanced technology use enhances learning.", "example_vi": "Kết luận lại, dùng công nghệ cân bằng nâng cao hiệu quả học."},
        ],
        "grammar_md": (
            "### Khung 4 đoạn chuẩn VSTEP Task 2 (250+ từ)\n"
            "1. **Introduction (2–3 câu):** Paraphrase đề bài + Thesis Statement (`From my perspective, I firmly believe that...`).\n"
            "2. **Body 1 — Ý chính 1 (PEEL):** Point (`First and foremost, ...`) $\\rightarrow$ Explain $\\rightarrow$ Example (`For instance, ...`) $\\rightarrow$ Link.\n"
            "3. **Body 2 — Ý chính 2:** `In addition / Furthermore, ...` + phản biện nhẹ `Admittedly, ...; however, ...`.\n"
            "4. **Conclusion:** `In conclusion, ...` tóm gọn 2 luận điểm, không đưa ý mới."
        ),
        "formula": [
            {"label": "Mở luận điểm 1", "value": "First and foremost, ...", "tone": "primary"},
            {"label": "Bổ sung ý 2", "value": "Furthermore / In addition, ...", "tone": "accent"},
            {"label": "Đưa ví dụ", "value": "For instance, ...", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Tutor", "en": "Try opening Body 2 with 'Furthermore' and adding one real-life example.", "vi": "Hãy mở thân bài 2 bằng 'Furthermore' và thêm 1 ví dụ thực tế nhé."},
            {"speaker": "Student", "en": "Got it! Then I can test my essay in the AI Writing Coach tab.", "vi": "Em hiểu rồi! Sau đó em sẽ chấm thử ngay ở tab Luyện Viết AI."},
        ],
        "common_mistakes": [
            {"wrong": "Because technology is fast, so students learn better.", "right": "Because technology is fast, students can access knowledge more efficiently.", "reason": "Không dùng đồng thời `Because` và `so` trong cùng một câu."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Cụm từ nối nào phù hợp nhất để mở đầu **đoạn Kết bài** trong bài luận VSTEP B2?",
                "audio_text": "",
                "options": ["In conclusion,", "First and foremost,", "For instance,", "On the other hand,"],
                "expected_answers": ["In conclusion,"],
                "hint_text": "Tìm cụm mang nghĩa 'Tóm lại / Kết luận lại'.",
                "why_correct": "`In conclusion,` (hoặc `To sum up,`) báo hiệu rõ đoạn kết tổng hợp quan điểm.",
                "grammar_tip": "Đoạn kết không nên dài quá 2–3 câu và tuyệt đối không mở thêm luận điểm mới.",
            },
            {
                "order_index": 2,
                "exercise_type": "SENTENCE_ORDER",
                "prompt_text": "Sắp xếp câu luận điểm học thuật đúng cấu trúc:",
                "audio_text": "",
                "options": ["beneficial", "is", "learning", "highly", "Interactive"],
                "expected_answers": ["Interactive learning is highly beneficial", "Interactive learning is highly beneficial."],
                "hint_text": "`Interactive learning` + `is` + `highly beneficial`.",
                "why_correct": "Cụm tính từ `highly beneficial` nâng điểm từ vựng cao hơn hẳn `very good`.",
                "grammar_tip": "Thay `very good` bằng `highly beneficial / remarkably effective`.",
            },
            {
                "order_index": 3,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Điền 1 trạng từ nối nghĩa là 'Hơn nữa' (bắt đầu bằng `F`): `___, digital simulations save lab materials.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["Furthermore"],
                "hint_text": "Further + more.",
                "why_correct": "`Furthermore,` là từ nối học thuật chuẩn giúp tăng điểm Coherence & Cohesion.",
                "grammar_tip": "Luôn đặt dấu phẩy ngay sau `Furthermore,` hoặc `Moreover,` ở đầu câu.",
            },
        ],
    },
    {
        "track_slug": "certificate",
        "slug": "en-cert-07-cambridge-pet-rewriting",
        "level_code": "CAMBRIDGE",
        "grade_number": None,
        "cert_code": "CAMBRIDGE",
        "cefr_level": "B1",
        "order_index": 8,
        "title": "Cambridge PET (B1): Đọc hiểu Ngữ cảnh & Viết lại Câu Tương đương",
        "duration_min": 25,
        "summary": "Luyện 4 mẫu viết lại câu kinh điển của Cambridge PET: `too...to ↔ not...enough`, `used to`, `so...that ↔ such...that` và câu bị động.",
        "vocab": [
            {"word": "equivalent", "pos": "adj", "ipa": "/ɪˈkwɪvələnt/", "meaning": "tương đương về nghĩa", "example_en": "These two sentences have equivalent meanings.", "example_vi": "Hai câu này có ý nghĩa tương đương nhau."},
            {"word": "avoid", "pos": "v", "ipa": "/əˈvɔɪd/", "meaning": "tránh (+ V-ing)", "example_en": "Avoid making careless grammar errors.", "example_vi": "Hãy tránh mắc các lỗi ngữ pháp bất cẩn."},
            {"word": "suggest", "pos": "v", "ipa": "/səˈdʒest/", "meaning": "đề xuất (+ V-ing)", "example_en": "She suggested reviewing the vocabulary cards.", "example_vi": "Bạn ấy đề xuất ôn lại thẻ từ vựng."},
            {"word": "notice", "pos": "n", "ipa": "/ˈnəʊtɪs/", "meaning": "biển báo, thông báo", "example_en": "Read the safety notice before entering.", "example_vi": "Đọc thông báo an toàn trước khi bước vào."},
        ],
        "grammar_md": (
            "### 3 Cặp chuyển đổi câu tương đương trọng tâm Cambridge B1\n"
            "1. `too + adj + to V` $\\leftrightarrow$ `not + adj (trái nghĩa) + enough + to V`\n"
            "   - *The box is too heavy to lift.* $\\leftrightarrow$ *The box is not light enough to lift.*\n"
            "2. `suggest + V-ing` = `Why don't we + V?`\n"
            "3. `started + V-ing + ... ago` $\\leftrightarrow$ `have/has + V3/ed + for/since ...`"
        ),
        "formula": [
            {"label": "Quá... đến nỗi không", "value": "too + adj + to V", "tone": "primary"},
            {"label": "Không đủ... để", "value": "not + adj + enough + to V", "tone": "accent"},
            {"label": "Đề nghị", "value": "suggest + V-ing", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Mai", "en": "Why don't we test our circuit again?", "vi": "Sao chúng ta không kiểm tra lại mạch điện nhỉ?"},
            {"speaker": "Huy", "en": "In reported speech, that becomes: Mai suggested testing our circuit again!", "vi": "Chuyển sang tường thuật sẽ thành: Mai suggested testing our circuit again!"},
        ],
        "common_mistakes": [
            {"wrong": "She suggested to go to the lab.", "right": "She suggested going to the lab.", "reason": "Sau `suggest` dùng trực tiếp `V-ing` (hoặc `that + S + (should) V`), KHÔNG dùng `to V`."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Chọn câu có nghĩa tương đương với: `The problem is too difficult for him to solve.`",
                "audio_text": "",
                "options": [
                    "The problem is not easy enough for him to solve.",
                    "The problem is enough easy for him to solve.",
                    "The problem is very easy for him to solve.",
                    "He solved the problem easily.",
                ],
                "expected_answers": ["The problem is not easy enough for him to solve."],
                "hint_text": "`enough` đứng SAU tính từ (`adj + enough`).",
                "why_correct": "`too difficult` chuyển thành `not easy enough` giữ nguyên nghĩa gốc.",
                "grammar_tip": "Vị trí chuẩn: `adj + enough` (easy enough) nhưng `enough + N` (enough time).",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Chia đúng dạng động từ `review`: `My teacher suggested ___ the flashcards every evening.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["reviewing"],
                "hint_text": "Sau `suggest` dùng danh động từ `V-ing`.",
                "why_correct": "`suggest + V-ing` là cấu trúc bắt buộc trong bài thi Cambridge PET.",
                "grammar_tip": "Ghi nhớ nhóm `V + V-ing`: `enjoy, avoid, suggest, finish, practice`.",
            },
            {
                "order_index": 3,
                "exercise_type": "LISTEN_PICK",
                "prompt_text": "Nghe thông báo ngắn và chọn đúng ý nghĩa biển báo:",
                "audio_text": "Please keep all food and drinks outside the computer room.",
                "options": [
                    "Do not bring food or drinks into the computer room",
                    "Free drinks are served inside the computer room",
                    "The computer room is closed for lunch",
                    "Students must buy snacks before class",
                ],
                "expected_answers": ["Do not bring food or drinks into the computer room"],
                "hint_text": "`keep ... outside` = không mang vào bên trong.",
                "why_correct": "Biển báo yêu cầu giữ đồ ăn, thức uống ở bên ngoài phòng máy tính.",
                "grammar_tip": "Dạng đọc biển báo PET Part 1 luôn diễn đạt lại lệnh cấm bằng từ đồng nghĩa.",
            },
        ],
    },
]


def seed_v8_0_b_coding_english(conn: sqlite3.Connection) -> None:
    """Nạp idempotent +10 bài Coding (+25 bài tập) và +10 bài English (+30 bài tập) của V8.0-B."""
    # 1. Nạp +10 bài Coding Academy
    coding_tracks = {
        r["slug"]: int(r["track_id"])
        for r in conn.execute("SELECT track_id, slug FROM coding_tracks").fetchall()
    }
    new_coding_lesson_ids: List[int] = []

    for item in V8_0_B_CODING_LESSONS:
        track_id = coding_tracks.get(item["track_slug"])
        if not track_id:
            continue

        row = conn.execute(
            "SELECT lesson_id FROM coding_lessons WHERE slug = ?",
            (item["slug"],),
        ).fetchone()
        if row:
            lesson_id = int(row["lesson_id"])
        else:
            cur = conn.execute(
                """
                INSERT INTO coding_lessons (
                    track_id, slug, level_code, order_index, title, duration_min,
                    summary, diagram_type, theory_md, example_code, trace_steps_json,
                    why_written, why_output, common_pitfall, starter_html, starter_css
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    track_id,
                    item["slug"],
                    item["level_code"],
                    item["order_index"],
                    item["title"],
                    item["duration_min"],
                    item["summary"],
                    item["diagram_type"],
                    item["theory_md"],
                    item["example_code"],
                    json.dumps(item.get("trace_steps", []), ensure_ascii=False),
                    item["why_written"],
                    item["why_output"],
                    item["common_pitfall"],
                    item.get("starter_html", ""),
                    item.get("starter_css", ""),
                ),
            )
            lesson_id = int(cur.lastrowid)
        new_coding_lesson_ids.append(lesson_id)

        for ex in item["exercises"]:
            if conn.execute(
                "SELECT 1 FROM coding_exercises WHERE lesson_id = ? AND order_index = ?",
                (lesson_id, ex["order_index"]),
            ).fetchone():
                continue
            conn.execute(
                """
                INSERT INTO coding_exercises (
                    lesson_id, order_index, exercise_type, prompt_md, starter_code,
                    expected_answers_json, validation_rules_json, hint_text,
                    solution_code, why_solution, why_result
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    lesson_id,
                    ex["order_index"],
                    ex["exercise_type"],
                    ex["prompt_md"],
                    ex.get("starter_code", ""),
                    json.dumps(ex.get("expected_answers", []), ensure_ascii=False),
                    json.dumps(ex.get("validation_rules", {}), ensure_ascii=False),
                    ex.get("hint_text", ""),
                    ex["solution_code"],
                    ex["why_solution"],
                    ex["why_result"],
                ),
            )

    # Bảo toàn hồ sơ demo hs_chuyencode (>= 70% tiến độ Coding sau khi mở rộng lên 30 bài: 15 + 7 = 22/30 = 73.3%)
    code_user = conn.execute("SELECT user_id FROM users WHERE username = 'hs_chuyencode'").fetchone()
    if code_user and new_coding_lesson_ids:
        uid = int(code_user["user_id"])
        for lid in new_coding_lesson_ids[:7]:
            ex_ids = [
                int(r["exercise_id"])
                for r in conn.execute("SELECT exercise_id FROM coding_exercises WHERE lesson_id = ?", (lid,)).fetchall()
            ]
            conn.execute(
                """
                INSERT OR IGNORE INTO coding_progress (user_id, lesson_id, is_completed, solved_exercises_json)
                VALUES (?, ?, 1, ?)
                """,
                (uid, lid, json.dumps(ex_ids)),
            )

    # 2. Nạp +10 bài English Studio (+30 bài tập)
    eng_tracks = {
        r["slug"]: int(r["track_id"])
        for r in conn.execute("SELECT track_id, slug FROM english_tracks").fetchall()
    }

    for item in V8_0_B_ENGLISH_LESSONS:
        track_id = eng_tracks.get(item["track_slug"])
        if not track_id:
            continue

        row = conn.execute(
            "SELECT lesson_id FROM english_lessons WHERE slug = ?",
            (item["slug"],),
        ).fetchone()
        if row:
            lesson_id = int(row["lesson_id"])
        else:
            cur = conn.execute(
                """
                INSERT INTO english_lessons (
                    track_id, slug, level_code, grade_number, cert_code, cefr_level,
                    order_index, title, duration_min, summary, vocab_json, grammar_md,
                    formula_json, dialogue_json, common_mistakes_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    track_id,
                    item["slug"],
                    item["level_code"],
                    item["grade_number"],
                    item["cert_code"],
                    item["cefr_level"],
                    item["order_index"],
                    item["title"],
                    item["duration_min"],
                    item["summary"],
                    json.dumps(item.get("vocab", []), ensure_ascii=False),
                    item["grammar_md"],
                    json.dumps(item.get("formula", []), ensure_ascii=False),
                    json.dumps(item.get("dialogue", []), ensure_ascii=False),
                    json.dumps(item.get("common_mistakes", []), ensure_ascii=False),
                ),
            )
            lesson_id = int(cur.lastrowid)

        for ex in item["exercises"]:
            if conn.execute(
                "SELECT 1 FROM english_exercises WHERE lesson_id = ? AND order_index = ?",
                (lesson_id, ex["order_index"]),
            ).fetchone():
                continue
            conn.execute(
                """
                INSERT INTO english_exercises (
                    lesson_id, order_index, exercise_type, prompt_text, audio_text,
                    options_json, expected_answers_json, hint_text, why_correct, grammar_tip
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    lesson_id,
                    ex["order_index"],
                    ex["exercise_type"],
                    ex["prompt_text"],
                    ex.get("audio_text", ""),
                    json.dumps(ex.get("options", []), ensure_ascii=False),
                    json.dumps(ex.get("expected_answers", []), ensure_ascii=False),
                    ex.get("hint_text", ""),
                    ex["why_correct"],
                    ex["grammar_tip"],
                ),
            )
