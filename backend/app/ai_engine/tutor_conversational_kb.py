"""
Kho Tri thức Tư vấn Hội thoại Ngữ nghĩa & Phân tích Ý hỏi phụ (STEM-EduAI V8.4).

- Xây dựng Semantic Coaching QA Matcher thuần scikit-learn:
  FeatureUnion(Word TfidfVectorizer 1–3g + Char-wb TfidfVectorizer 3–5g)
  kết hợp `normalize_vietnamese_slang` + biểu diễn kép có dấu/không dấu.
- Phủ 48 kịch bản tư vấn chuyên sâu có cấu trúc trên 3 miền chính + cân bằng liên miền:
  1. Miền Lập trình (`CODING` — 16 kịch bản, tuyệt đối không trộn English Studio).
  2. Miền Tiếng Anh (`ENGLISH` — 16 kịch bản, tuyệt đối không trộn Coding Academy).
  3. Miền Phương pháp học STEM, Thi cử 2025 & Liên miền (`STEM_METHOD` — 15 kịch bản + `BOTH` — 1 kịch bản).
- 100% cục bộ (Offline-First), khởi tạo lười (< 30ms), suy luận < 2ms/câu, 0 emoji UI.
"""

from __future__ import annotations

import re
import threading
from typing import Any, Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion

from app.ai_engine.vn_text_normalizer import (
    normalize_vietnamese_slang,
    strip_vietnamese_accents,
)

# =============================================================================
# 48 KỊCH BẢN TƯ VẤN CHUYÊN SÂU CÓ CẤU TRÚC (CODING · ENGLISH · BOTH · STEM)
# =============================================================================
COACHING_SCENARIOS: tuple[dict[str, Any], ...] = (
    # -------------------------------------------------------------------------
    # MIỀN 1: LẬP TRÌNH (CODING — 16 KỊCH BẢN, TUYỆT ĐỐI KHÔNG NHẮC ENGLISH)
    # -------------------------------------------------------------------------
    {
        "id": "coding_beginner_easiest_lang",
        "domain": "CODING",
        "sub_track": "beginner_compare",
        "title": "Người mới bắt đầu chưa biết gì về code nên học ngôn ngữ nào dễ nhất?",
        "queries": [
            "chưa biết gì về code thì học ngôn ngữ nào dễ nhất",
            "người mới bắt đầu chưa biết gì về lập trình nên chọn ngôn ngữ nào dễ dàng",
            "mình chưa biết gì về code hết thì học cái ngôn ngữ nào dễ dàng vậy",
            "mới học code từ con số 0 nên học ngôn ngữ gì trước cho dễ hiểu",
            "ngôn ngữ lập trình nào dễ học nhất cho người mới tinh",
            "không biết gì về lập trình thì nên bắt đầu bằng python hay html css",
            "nên học ngôn ngữ code nào đầu tiên để đỡ bị nản",
        ],
        "keywords": ["chua biet gi", "ngon ngu nao de", "de nhat", "de dang", "nguoi moi", "tu so 0", "moi tinh"],
        "body_md": (
            "Nếu bạn **chưa biết gì về code**, chọn đúng ngôn ngữ đầu tiên là yếu tố quan trọng nhất để hiểu nhanh và không bị nản. "
            "Hai lựa chọn dễ tiếp cận nhất hiện nay là:\n\n"
            "**#1. Python — Dễ đọc nhất, gần giống ngôn ngữ tự nhiên:**\n"
            "Bạn không phải nhớ nhiều dấu ngoặc nhọn hay dấu chấm phẩy phức tạp. Chỉ cần 2 dòng là máy tính đã chạy ngay:\n"
            "```python\n"
            'ten = "{name}"\n'
            'print("Xin chào", ten)\n'
            "```\n"
            "- Rất hợp để rèn tư duy logic, giải toán tự động, làm khoa học dữ liệu và AI.\n\n"
            "**#2. HTML & CSS — Thấy giao diện web trực quan ngay lập tức:**\n"
            "- Gõ thẻ tiêu đề, nút bấm, màu sắc là thấy ngay kết quả hiển thị trên màn hình nên cực kỳ có hứng thú.\n\n"
            "**Khi nào mới cần học C, C++ hoặc Java?**\n"
            "- Chỉ nên chuyển sang **C/C++** khi bạn đã quen biến/vòng lặp và muốn ôn thi Học sinh giỏi Tin học hoặc hiểu sâu bộ nhớ RAM; chọn **Java** khi muốn học Lập trình Hướng đối tượng bài bản."
        ),
        "followup_prompt": "Bạn thích gõ vài dòng là máy chạy logic ngay (**Python**) hay thích tự tay tạo giao diện trang web nhìn thấy ngay (**HTML & CSS**)? Nhắn Pando mở thẳng bài đầu tiên nhé!",
    },
    {
        "id": "coding_general_want_to_learn",
        "domain": "CODING",
        "sub_track": "general",
        "title": "Lộ trình khởi động Học Lập trình cho bạn",
        "queries": [
            "mình muốn học lập trình",
            "tui muốn học lập trình",
            "mình muốn học code",
            "bắt đầu học lập trình từ đâu",
            "lộ trình học lập trình cho học sinh phổ thông",
            "cho mình bắt đầu học coding ngay",
            "tư vấn định hướng học lập trình",
        ],
        "keywords": ["muon hoc lap trinh", "muon hoc code", "bat dau hoc lap trinh", "lo trinh lap trinh", "coding"],
        "body_md": (
            "Rất hoan nghênh tinh thần bắt đầu học code của **{name}**! Hiện tại bạn đã hoàn thành **{coding_done}/{coding_total} bài** trong **Coding Academy**.\n\n"
            "Để đi nhanh và không bị lan man, bạn hãy chọn **1 trong 3 hướng đi rõ ràng** sau:\n"
            "1. **Tư duy nhanh hiểu / AI / Tự động hóa → Python:** Cú pháp siêu gọn, làm chủ biến, điều kiện và vòng lặp chỉ sau 2–3 bài đầu.\n"
            "2. **Thiết kế giao diện Web trực quan → HTML & CSS:** Thấy ngay bố cục, màu sắc và sản phẩm trang web chạy trực tiếp trên trình duyệt.\n"
            "3. **Ôn thi Tin học / Nền tảng máy tính → C / C++:** Nắm vững kiểu dữ liệu, mảng, STL và tư duy thuật toán tốc độ cao."
        ),
        "followup_prompt": "Bạn muốn Pando mở ngay bài đầu tiên của **Python** hay **HTML & CSS** để thử viết dòng code đầu tiên?",
    },
    {
        "id": "coding_python_roadmap",
        "domain": "CODING",
        "sub_track": "python",
        "title": "Lộ trình Học Python từ cơ bản đến ứng dụng STEM & AI",
        "queries": [
            "mình muốn học python",
            "dạy mình lập trình python từ đầu",
            "lộ trình học python cho người mới bắt đầu",
            "python dùng để làm gì trong thực tế và STEM",
            "bắt đầu học ngôn ngữ python từ bài nào",
            "xem bài học lập trình python",
        ],
        "keywords": ["python", "print", "list", "dict", "comprehension", "def"],
        "body_md": (
            "**Python** là lựa chọn số 1 cho học sinh muốn làm chủ lập trình nhanh và ứng dụng thẳng vào **STEM, Tự động hóa, Khoa học dữ liệu & AI**.\n\n"
            "**Lộ trình 4 chặng thực chiến trong Coding Academy:**\n"
            "1. **Chặng 1 (Khởi động):** Lệnh `print()`, biến và nhập xuất dữ liệu.\n"
            "2. **Chặng 2 (Điều khiển luồng):** Rẽ nhánh `if/elif/else` và vòng lặp `for/while`.\n"
            "3. **Chặng 3 (Cấu trúc dữ liệu):** Hàm `def`, danh sách `list`, xử lý chuỗi và tập tin.\n"
            "4. **Chặng 4 (Chuyên sâu):** Từ điển `dict`, List Comprehension và Lập trình Hướng đối tượng (`class`).\n\n"
            "- **Mẹo thực hành:** Sau mỗi bài lý thuyết, hãy làm đủ bài tập *Dự đoán Output* và *Tìm lỗi Fix Bug* để hiểu cách máy tính chạy từng dòng."
        ),
        "followup_prompt": "Bạn muốn Pando mở thẳng **Bài 1 Python (`print` và Biến)** hay muốn xem thử một ví dụ vòng lặp `for` ngắn gọn ngay tại đây?",
    },
    {
        "id": "coding_html_css_web",
        "domain": "CODING",
        "sub_track": "html_css",
        "title": "Lộ trình Thiết kế Giao diện Web với HTML & CSS",
        "queries": [
            "học html và css thiết kế giao diện web bắt đầu từ bước nào",
            "mình muốn học làm trang web cơ bản",
            "cho mình học lập trình web html css",
            "tự học thiết kế web từ html css cơ bản đến nâng cao",
            "học box model flexbox css grid như thế nào",
        ],
        "keywords": ["html", "css", "giao dien web", "trang web", "flexbox", "box model", "responsive"],
        "body_md": (
            "**HTML & CSS** là bộ đôi nền tảng của mọi trang web: **HTML** dựng bộ khung nội dung (tiêu đề, đoạn văn, nút bấm, biểu mẫu), còn **CSS** khoác lên màu sắc, phông chữ và bố cục hiện đại.\n\n"
            "**3 bước học Web hiệu quả nhất:**\n"
            "1. **Khung HTML chuẩn ngữ nghĩa:** Nắm chắc thẻ `h1`, `p`, `ul/li`, `a`, `form`.\n"
            "2. **Mô hình Hộp (Box Model) & Bố cục:** Làm chủ `margin`, `padding`, `border`, rồi lên **Flexbox** và **CSS Grid** để căn chỉnh mọi giao diện không bị vỡ.\n"
            "3. **Responsive & Dark Mode:** Dùng `@media` và biến CSS (`--var`) để web hiển thị đẹp cả trên điện thoại lẫn máy tính."
        ),
        "followup_prompt": "Bạn muốn mở thẳng bài **Cấu trúc trang HTML đầu tiên** để tự tay gõ mã xem giao diện chạy live luôn không?",
    },
    {
        "id": "coding_cpp_algorithms",
        "domain": "CODING",
        "sub_track": "cpp",
        "title": "Lộ trình Lập trình C++ & Thuật toán Thi Tin học",
        "queries": [
            "học lập trình c++ đi",
            "mình muốn học c++ để làm thuật toán và thi học sinh giỏi tin học",
            "lộ trình học c++ cơ bản đến nâng cao stl vector sort",
            "dạy mình lập trình c++",
            "tìm bài học lập trình c++",
        ],
        "keywords": ["c++", "cpp", "stl", "vector", "thuat toan", "cin", "cout"],
        "body_md": (
            "**C++** là ngôn ngữ tiêu chuẩn trong các kỳ thi **Học sinh giỏi Tin học** và giải thuật nhờ tốc độ thực thi cực nhanh và thư viện chuẩn **STL** cực mạnh.\n\n"
            "**Thứ tự học C++ chuẩn nhất:**\n"
            "1. **Nhập xuất & Biến:** Thành thạo `cin`/`cout`, phân biệt `int`, `long long` (tránh tràn số) và `double`.\n"
            "2. **Cấu trúc điều khiển & Số học:** Rẽ nhánh, vòng lặp, số nguyên tố, ước chung lớn nhất.\n"
            "3. **Thư viện STL cốt lõi:** `std::vector`, `std::string`, `std::sort`, `std::map` — giúp rút ngắn code thuật toán gấp 3 lần so với tự cài đặt mảng tĩnh."
        ),
        "followup_prompt": "Bạn đang học C++ để nắm nền tảng từ Bài 1 hay muốn nhảy thẳng sang phần **STL `vector` & `std::sort`**?",
    },
    {
        "id": "coding_c_foundation",
        "domain": "CODING",
        "sub_track": "c",
        "title": "Lộ trình Ngôn ngữ C: Hiểu sâu Bộ nhớ, Mảng & Con trỏ",
        "queries": [
            "mình muốn học ngôn ngữ c",
            "học lập trình c phần con trỏ và bộ nhớ",
            "phương pháp học ngôn ngữ c cho người mới",
            "học ngôn ngữ c trước rồi sang c++ có tốt hơn không",
            "tìm hiểu cấu trúc main printf và mảng trong c",
        ],
        "keywords": ["ngon ngu c", "lap trinh c", "con tro", "printf", "scanf", "struct", "char"],
        "body_md": (
            "**Ngôn ngữ C** giúp bạn nhìn thấu cách máy tính quản lý bộ nhớ RAM, địa chỉ ô nhớ và là nền móng tuyệt vời trước khi học C++ hoặc lập trình nhúng/Robotics.\n\n"
            "**4 mốc kiến thức cốt lõi của C:**\n"
            "1. **Hàm `main()` & `printf`/`scanf`:** Hiểu đúng đặc tả định dạng `%d`, `%f`, `%s`.\n"
            "2. **Kiểu dữ liệu & Chia nguyên:** Tránh bẫy kinh điển `5 / 2 == 2` trong C.\n"
            "3. **Hàm & Mảng 1 chiều:** Hiểu mảng lưu liên tiếp trên RAM.\n"
            "4. **Con trỏ (`*p`, `&x`) & `struct`:** Nắm chắc địa chỉ biến, truyền tham chiếu và danh sách liên kết."
        ),
        "followup_prompt": "Bạn muốn bắt đầu từ bài **`main()` và `printf()`** hay đi thẳng vào phần **Con trỏ (`*p, &x`)**?",
    },
    {
        "id": "coding_java_oop",
        "domain": "CODING",
        "sub_track": "java",
        "title": "Lộ trình Lập trình Java & Tư duy Hướng đối tượng (OOP)",
        "queries": [
            "muốn học java cơ bản",
            "định hướng học lập trình java từ cơ bản đến nâng cao",
            "dạy mình viết code java hướng đối tượng oop",
            "học ngôn ngữ lập trình java đi",
            "java arraylist hashmap oop học thế nào",
        ],
        "keywords": ["java", "oop", "println", "arraylist", "hashmap", "interface", "solid"],
        "body_md": (
            "**Java** nổi tiếng với tính chặt chẽ, đa nền tảng và là ngôn ngữ hàng đầu để rèn **Lập trình Hướng đối tượng (OOP)**, phát triển ứng dụng Android và hệ thống doanh nghiệp.\n\n"
            "**Lộ trình học Java bài bản:**\n"
            "1. **Cú pháp & Kiểu dữ liệu chặt:** `System.out.println`, biến nguyên thủy, `if/switch` và vòng lặp.\n"
            "2. **Phương thức & Cấu trúc Collection:** `Method`, Mảng, `ArrayList`, `HashMap` và xử lý ngoại lệ `try/catch`.\n"
            "3. **4 trụ cột OOP:** Đóng gói, Kế thừa (`extends`), Đa hình (`@Override`) và `Interface`."
        ),
        "followup_prompt": "Bạn muốn mở ngay bài nhập môn **`System.out.println` & Biến Java** hay xem trước bài **4 trụ cột OOP Java**?",
    },
    {
        "id": "coding_need_english",
        "domain": "CODING",
        "sub_track": "beginner_compare",
        "title": "Học lập trình (code) có cần giỏi Tiếng Anh không?",
        "queries": [
            "học code có cần giỏi tiếng anh không",
            "dốt tiếng anh có học lập trình được không",
            "yếu tiếng anh có học được lập trình không",
            "không giỏi tiếng anh có theo ngành lập trình code nổi không",
            "học lập trình cần bao nhiêu từ vựng tiếng anh",
        ],
        "keywords": ["can gioi tieng anh", "dot tieng anh", "yeu tieng anh", "khong gioi tieng anh", "hoc code co can"],
        "body_md": (
            "Câu trả lời thẳng thắn là: **KHÔNG cần giỏi Tiếng Anh mới bắt đầu học code được!** Rất nhiều lập trình viên giỏi khởi đầu chỉ với vốn từ cơ bản.\n\n"
            "**Vì sao bạn hoàn toàn có thể bắt đầu ngay hôm nay?**\n"
            "1. **Chỉ khoảng 40–60 từ khóa cốt lõi:** Mọi ngôn ngữ lập trình đều xoay quanh các từ siêu ngắn quen thuộc như `if` (nếu), `else` (ngược lại), `for`/`while` (lặp), `print` (in ra), `return` (trả về), `True/False`.\n"
            "2. **Học liệu 100% tiếng Việt rõ ràng:** Toàn bộ bài giảng, sơ đồ chạy từng dòng và giải thích lỗi trong **Coding Academy** đều bằng tiếng Việt dễ hiểu.\n"
            "3. **Đọc lỗi sẽ tự quen dần:** Khi gặp thông báo như `SyntaxError` (lỗi cú pháp) hay `NameError` (chưa khai báo biến), làm vài lần là bạn nhớ tự nhiên mà không cần học vẹt.\n\n"
            "Khi đã code vững và muốn đọc tài liệu quốc tế nâng cao sau này, vốn từ kỹ thuật của bạn cũng đã tăng lên song song rất nhanh."
        ),
        "followup_prompt": "Bạn muốn kiểm chứng ngay bằng cách thử **Bài 1 Python** (chỉ dùng đúng 1 từ khóa `print`) để thấy code dễ hơn bạn nghĩ không?",
    },
    {
        "id": "coding_weak_math",
        "domain": "CODING",
        "sub_track": "beginner_compare",
        "title": "Mất gốc Toán / Học chưa giỏi Toán có học lập trình được không?",
        "queries": [
            "mất gốc toán có học lập trình được không",
            "học dở toán có học code nổi không",
            "yếu toán có theo lập trình được không",
            "học lập trình có cần giỏi toán lắm không",
        ],
        "keywords": ["mat goc toan", "do toan", "yeu toan", "can gioi toan", "hoc code"],
        "body_md": (
            "**Hoàn toàn học được!** Đây là hiểu lầm rất phổ biến của học sinh.\n\n"
            "**Sự thật về mối liên hệ giữa Toán và Lập trình:**\n"
            "- **Lập trình ứng dụng (Web HTML/CSS, Python cơ bản, phần mềm quản lý):** 90% công việc chỉ cần **tư duy logic chia nhỏ vấn đề** và các phép cộng trừ nhân chia, so sánh lớn hơn/nhỏ hơn cơ bản — không cần tích phân hay hình học không gian phức tạp.\n"
            "- **Ngược lại, học code giúp bạn học Toán dễ hơn:** Khi tự viết 5 dòng Python tính bảng giá trị hay kiểm tra số nguyên tố, tư duy suy luận của bạn trở nên cực kỳ rõ ràng.\n"
            "- **Khi nào mới cần Toán sâu?** Chỉ khi bạn đi chuyên sâu vào **AI nghiên cứu, Đồ họa 3D hoặc Thi lập trình thuật toán cấp quốc gia**."
        ),
        "followup_prompt": "Bạn muốn bắt đầu bằng nhánh ít toán nhất là **HTML & CSS làm Web** hay thử **Python cơ bản**?",
    },
    {
        "id": "coding_web_vs_ai",
        "domain": "CODING",
        "sub_track": "beginner_compare",
        "title": "Nên chọn hướng học làm Web hay Trí tuệ nhân tạo (AI)?",
        "queries": [
            "nên học web hay ai",
            "chọn lập trình web hay trí tuệ nhân tạo ai tốt hơn",
            "muốn làm ai thì học ngôn ngữ lập trình nào",
            "phân vân giữa thiết kế web và khoa học dữ liệu ai",
        ],
        "keywords": ["web hay ai", "lam web", "tri tue nhan tao", "ai"],
        "body_md": (
            "Hai hướng đi này đều rất hấp dẫn, bạn có thể chọn dựa trên **sở thích học tập hiện tại**:\n\n"
            "| Tiêu chí | Lập trình Web (`HTML & CSS`) | Trí tuệ nhân tạo & Dữ liệu (`Python`) |\n"
            "| :--- | :--- | :--- |\n"
            "| **Điểm mạnh lớn nhất** | Thấy sản phẩm trực quan ngay, sáng tạo giao diện đẹp | Giải bài toán thông minh, phân tích dữ liệu, tự động hóa |\n"
            "| **Ngôn ngữ khởi đầu** | HTML, CSS (sau đó JavaScript) | Python (nền tảng số 1 của AI/ML) |\n"
            "| **Phù hợp với bạn nếu** | Thích thẩm mỹ, thiết kế trang web/ứng dụng tương tác | Thích tư duy logic, số liệu, Toán/Khoa học |\n\n"
            "**Lời khuyên thực tế:** Ở bậc phổ thông, bạn hoàn toàn có thể học nền tảng **Python** để chắc tư duy lập trình rồi học thêm **HTML/CSS** để tự dựng giao diện trưng bày dự án STEM của chính mình."
        ),
        "followup_prompt": "Bạn nghiêng về **Python (hướng AI/Tư duy)** hay **HTML & CSS (hướng Web trực quan)** hơn?",
    },
    {
        "id": "coding_fix_bug_predict_output",
        "domain": "CODING",
        "sub_track": "python",
        "title": "Cách rèn kỹ năng đọc code, Dự đoán Output và sửa lỗi Fix Bug",
        "queries": [
            "mình hay sai dạng bài tập tìm lỗi fix bug và dự đoán output code",
            "kinh nghiệm rèn kỹ năng đọc hiểu code và sửa lỗi nhanh hơn",
            "tại sao chạy code hay bị lỗi không biết sửa từ đâu",
            "cách debug tìm lỗi chương trình cho người mới",
        ],
        "keywords": ["fix bug", "du doan output", "doc code", "debug", "tim loi"],
        "body_md": (
            "Đọc hiểu code và tự bắt lỗi (**Debugging**) chính là kỹ năng phân biệt người mới với người lập trình vững. Hãy áp dụng **quy trình 3 bước chạy nháp (Dry-Run)** sau:\n\n"
            "1. **Kẻ bảng theo dõi giá trị biến:** Ghi tên các biến trên đầu cột và cập nhật giá trị của chúng qua từng vòng lặp — đừng chỉ nhẩm trong đầu.\n"
            "2. **Kiểm tra 4 lỗi kinh điển trước tiên:** Thiếu dấu hai chấm `:` / chấm phẩy `;`, thụt lề sai (Python), nhầm dấu gán `=` với so sánh `==`, và lệch biên vòng lặp (`< n` hay `<= n`).\n"
            "3. **Đọc thông báo lỗi từ dòng cuối ngược lên:** Dòng cuối luôn chỉ rõ *loại lỗi* và *số dòng* nơi trình thông dịch dừng lại."
        ),
        "followup_prompt": "Bạn đang hay gặp lỗi ở ngôn ngữ nào nhất (**Python**, **C/C++** hay **Java**) để Pando mở đúng bài có phần luyện Fix Bug?",
    },
    {
        "id": "coding_python_vs_cpp_java",
        "domain": "CODING",
        "sub_track": "beginner_compare",
        "title": "Chọn ngôn ngữ nào trong 5 nhánh Coding Academy: Python, C, C++, Java hay HTML/CSS?",
        "queries": [
            "nên học python hay c++ trước cho người mới bắt đầu lập trình",
            "nên chọn học ngôn ngữ c hay java nếu muốn thi học sinh giỏi tin học",
            "nên chọn nhánh nào trong 5 nhánh lập trình python c c++ java html css",
            "so sánh chọn python hay c++ hay java cho học sinh",
        ],
        "keywords": ["python hay c++", "c hay java", "5 nhanh", "chon nhanh nao", "thi hoc sinh gioi tin"],
        "body_md": (
            "Mỗi ngôn ngữ trong **Coding Academy** phục vụ một mục tiêu rõ ràng:\n\n"
            "- **Python:** Dễ học nhất cho người mới hoàn toàn, nhanh ra sản phẩm, mạnh nhất về AI/STEM.\n"
            "- **HTML & CSS:** Dành cho người muốn tạo trang web và nhìn thấy giao diện ngay.\n"
            "- **C++:** Mạnh nhất để **thi Học sinh giỏi Tin học** và luyện thuật toán tốc độ cao.\n"
            "- **Ngôn ngữ C:** Tốt nhất để hiểu sâu bộ nhớ RAM, con trỏ và lập trình vi điều khiển.\n"
            "- **Java:** Chuẩn mực nhất để học kiến trúc **Hướng đối tượng (OOP)** bài bản.\n\n"
            "**Tóm tắt 1 câu:** Mới tinh → chọn **Python**; mê làm giao diện → **HTML/CSS**; mục tiêu thi giải thuật Tin học → **C++**."
        ),
        "followup_prompt": "Mục tiêu trước mắt của bạn là **tự học dễ hiểu**, **làm web** hay **ôn thi Tin học**?",
    },
    {
        "id": "coding_after_python_basics",
        "domain": "CODING",
        "sub_track": "cpp",
        "title": "Học xong Python cơ bản thì bước tiếp theo nên học gì?",
        "queries": [
            "học xong các bài python cơ bản thì nên học tiếp ngôn ngữ hay bài nào",
            "kinh nghiệm chuyển từ python sang học java hoặc c++ nhanh nhất",
            "biết python rồi thì nên học gì tiếp theo",
        ],
        "keywords": ["hoc xong python", "chuyen tu python", "hoc tiep gi", "sang c++", "sang java"],
        "body_md": (
            "Khi bạn đã viết trôi chảy biến, `if/else`, vòng lặp `for/while` và hàm `def` trong Python, bạn đã nắm được **70% tư duy cốt lõi của mọi ngôn ngữ lập trình**!\n\n"
            "**3 hướng nâng cấp tiếp theo tùy mục tiêu:**\n"
            "1. **Đào sâu Python lên cấp THPT/Đại học:** Học tiếp Xử lý tập tin (`with open`), Từ điển `dict`, List Comprehension và OOP (`class`).\n"
            "2. **Chuyển sang C++ (nếu muốn tăng tốc thuật toán):** Giữ nguyên tư duy logic cũ, chỉ bổ sung khai báo kiểu dữ liệu (`int`, `long long`) và thư viện STL (`vector`, `sort`).\n"
            "3. **Học thêm HTML & CSS:** Để tự xây dựng giao diện web hoàn chỉnh cho dự án học tập."
        ),
        "followup_prompt": "Bạn muốn nâng cấp sâu hơn ở **Python (Hàm/OOP/Tập tin)** hay thử bước sang **C++ STL**?",
    },
    {
        "id": "coding_self_study_habit",
        "domain": "CODING",
        "sub_track": "python",
        "title": "Cách tự học lập trình hiệu quả, không bị học trước quên sau cú pháp",
        "queries": [
            "phương pháp tự học lập trình tại nhà hiệu quả cho học sinh",
            "học code hay quên cú pháp thì phải làm sao",
            "xem video hướng dẫn code hiểu mà tự viết lại không được",
            "bí quyết rèn tư duy lập trình thuật toán cho người mới",
        ],
        "keywords": ["tu hoc lap trinh", "hay quen cu phap", "tu viet khong duoc", "tu duy lap trinh"],
        "body_md": (
            "Cảm giác *\"đọc/xem thì hiểu nhưng đóng lại không tự gõ được\"* là hiện tượng cực kỳ bình thường — nguyên nhân là não đang tiếp thu thụ động.\n\n"
            "**Quy tắc 3-7 giúp bạn nhớ code bền vững:**\n"
            "1. **30% đọc lý thuyết — 70% tự gõ & sửa thử:** Đừng chép thụ động; hãy đổi thử tên biến, đổi điều kiện `>` thành `<` và đoán trước máy sẽ in gì.\n"
            "2. **Không cần thuộc lòng 100% cú pháp:** Lập trình viên chuyên nghiệp vẫn tra tài liệu; điều cần nhớ là *khi nào dùng vòng lặp*, *khi nào dùng rẽ nhánh*.\n"
            "3. **Mỗi ngày 20 phút đều đặn:** Học 1 bài nhỏ + làm trọn 3 bài tập thực hành tốt hơn nhiều so với dồn 3 tiếng cuối tuần."
        ),
        "followup_prompt": "Bạn muốn Pando mở ngay 1 bài ngắn 20 phút có sẵn bài tập *Dự đoán Output* để thực hành luôn không?",
    },
    {
        "id": "coding_level_selection",
        "domain": "CODING",
        "sub_track": "general",
        "title": "Chọn cấp độ học Lập trình phù hợp theo độ tuổi & khối lớp",
        "queries": [
            "nên chọn cấp độ tiểu học thcs thpt hay đại học trong coding academy",
            "mình mới học lớp 6 lớp 7 lớp 8 thì nên bắt đầu học ngôn ngữ lập trình nào trước",
            "học sinh cấp 2 cấp 3 học lập trình từ mức nào là hợp lý",
        ],
        "keywords": ["cap do", "tieu hoc", "thcs", "thpt", "lop 6", "lop 7", "lop 8", "cap 2"],
        "body_md": (
            "Trong **Coding Academy**, mỗi ngôn ngữ đều được phân 4 cấp độ tăng dần nên bạn không sợ học quá sức:\n\n"
            "- **Cấp `PRIMARY` (Nhập môn dễ nhất):** Dành cho người chưa biết gì về code (kể cả học sinh cấp 2/cấp 3 mới bắt đầu) — nắm `print`, biến, cấu trúc cơ bản.\n"
            "- **Cấp `MIDDLE` (THCS):** Thành thạo rẽ nhánh `if/else`, vòng lặp `for/while` và Box Model CSS.\n"
            "- **Cấp `HIGH` (THPT):** Hàm, mảng/danh sách, tập tin, STL C++ và Flexbox/Grid.\n"
            "- **Cấp `UNIVERSITY` (Nâng cao):** OOP chuyên sâu, con trỏ, cấu trúc dữ liệu và thiết kế Responsive.\n\n"
            "Dù bạn đang ở lớp {grade_level}, nếu mới bắt đầu hoàn toàn hãy cứ khởi động từ **Bài 1 (`PRIMARY`)** — chỉ mất 15–20 phút để xây gốc cực chắc!"
        ),
        "followup_prompt": "Bạn muốn mở thẳng **Bài 1 cấp nhập môn** của Python hay HTML & CSS ngay bây giờ?",
    },
    {
        "id": "coding_web_parallel_python",
        "domain": "CODING",
        "sub_track": "beginner_compare",
        "title": "Có nên học HTML/CSS song song với Python không?",
        "queries": [
            "có nên học html css song song với lập trình python không",
            "học cùng lúc python và html css có bị loạn không",
            "kết hợp học lập trình web và python như thế nào",
        ],
        "keywords": ["song song", "cung luc", "html css", "python", "bi loan"],
        "body_md": (
            "**Hoàn toàn được và hầu như KHÔNG bị loạn!** Vì **HTML/CSS** là ngôn ngữ đánh dấu giao diện, còn **Python** là ngôn ngữ lập trình tư duy logic — hai cấu trúc khác nhau rõ ràng nên não bộ tách biệt rất dễ.\n\n"
            "**Cách sắp xếp lịch song song thông minh:**\n"
            "- **Thứ 2 – 4 – 6 (20 phút):** Học 1 bài **Python** để rèn tư duy biến, vòng lặp, hàm.\n"
            "- **Thứ 3 – 5 (20 phút):** Thực hành **HTML/CSS** tạo giao diện cho đỡ khô khan.\n"
            "- **Mẹo tránh quá tải:** Trong tuần đầu tiên, hãy ưu tiên xong Bài 1 của **1 ngôn ngữ chính** trước rồi mới ghép thêm nhánh thứ hai."
        ),
        "followup_prompt": "Bạn muốn chọn **Python** hay **HTML & CSS** làm bài khởi đầu cho buổi hôm nay?",
    },

    # -------------------------------------------------------------------------
    # MIỀN 2: TIẾNG ANH (ENGLISH — 16 KỊCH BẢN, TUYỆT ĐỐI KHÔNG NHẮC CODING)
    # -------------------------------------------------------------------------
    {
        "id": "english_zero_beginner",
        "domain": "ENGLISH",
        "sub_track": "zero",
        "title": "Lộ trình Lấy lại Gốc Tiếng Anh từ ZERO (Pre-A1)",
        "queries": [
            "mất gốc tiếng anh thì bắt đầu học từ đâu",
            "mình mất gốc tiếng anh thì học sao",
            "tui mất gốc tiếng anh bắt đầu từ đâu",
            "em bị mất gốc cả từ vựng lẫn phát âm tiếng anh nên đi từ đâu",
            "lộ trình học tiếng anh giao tiếp cơ bản cho người hoàn toàn mất gốc",
            "tư vấn cách học ghép câu s v o chuẩn cho người mất gốc tiếng anh",
            "không biết gì về tiếng anh thì học từ đâu",
        ],
        "keywords": ["mat goc", "tu dau", "zero", "pre-a1", "bat dau tu dau", "s v o", "khong biet gi"],
        "body_md": (
            "Đừng lo lắng nếu bạn đang **mất gốc Tiếng Anh** — chỉ cần đi đúng thứ tự là bạn sẽ đọc đúng và ghép được câu chuẩn ngay trong tuần đầu! "
            "(Tiến độ hiện tại trong **English Studio**: **{english_done}/{english_total} bài**, mức giao tiếp: `{comm_level}`).\n\n"
            "**Lộ trình 3 bước khôi phục gốc từ `ZERO (Pre-A1)`:**\n"
            "1. **Bước 1 — Chuẩn hóa phát âm IPA & âm cuối:** Nắm cặp nguyên âm ngắn/dài (như `/ɪ/` vs `/iː/` trong *ship* – *sheep*) và giữ âm cuối `-s/-t/-d` để nói rõ, nghe ra từ.\n"
            "2. **Bước 2 — Khung ghép câu xương sống `S + V + O`:** Nắm chắc cấu trúc *Chủ ngữ + Động từ + Tân ngữ* (VD: *I study English every morning*) thay vì dịch ghép từng từ tiếng Việt.\n"
            "3. **Bước 3 — Bật phản xạ mỗi ngày 10 phút:** Tập đọc 5 câu mẫu trên **Phòng Luyện Nói (Speaking Coach)** trong English Studio để chấm phát âm từng từ và ôn từ vựng bằng thẻ SM-2."
        ),
        "followup_prompt": "Bạn muốn Pando mở ngay bài **Cấp 0 (Mất gốc): Phiên âm IPA & Ghép câu S–V–O** hay muốn thử tập đọc 5 câu đầu tiên trên Phòng Luyện Nói?",
    },
    {
        "id": "english_general_want_to_learn",
        "domain": "ENGLISH",
        "sub_track": "general",
        "title": "Lộ trình Học Tiếng Anh cá nhân hóa trong English Studio",
        "queries": [
            "mình muốn học tiếng anh",
            "tui muốn học tiếng anh",
            "gợi ý lộ trình học tiếng anh đúng năng lực hiện tại",
            "vào học tiếng anh ngay",
            "dạy mình tiếng anh cơ bản đi",
        ],
        "keywords": ["muon hoc tieng anh", "hoc tieng anh", "english studio", "lo trinh tieng anh"],
        "body_md": (
            "Chào **{name}**! Hiện bạn đã hoàn thành **{english_done}/{english_total} bài** trong **English Studio** (mức giao tiếp hiện tại: `{comm_level}`, khối lớp: **Lớp {grade_level}**).\n\n"
            "Bạn có thể chọn **1 trong 3 lộ trình chuyên biệt** phù hợp nhất với mục tiêu lúc này:\n"
            "1. **Mất gốc → Giao tiếp (`ZERO → B1`):** Xây lại phát âm IPA, ghép câu `S–V–O`, giao tiếp đời sống và thuyết trình tự tin.\n"
            "2. **Phổ thông K12 (Lớp 1–12 & Ôn thi THPT):** Bám sát ngữ pháp, từ vựng trọng tâm từng lớp và đề TN 2025.\n"
            "3. **Chứng chỉ Quốc tế & Đầu ra:** Luyện chuyên sâu **IELTS**, **TOEIC**, **VSTEP B1–B2** và **Cambridge KET/PET** kết hợp Phòng Luyện Nói & Phòng Luyện Viết AI 4 tiêu chí."
        ),
        "followup_prompt": "Mục tiêu ưu tiên của bạn lúc này là **lấy lại gốc giao tiếp**, **học bám sát lớp {grade_level}** hay **ôn thi chứng chỉ (IELTS/TOEIC/VSTEP)**?",
    },
    {
        "id": "english_speaking_pronunciation",
        "domain": "ENGLISH",
        "sub_track": "speaking",
        "title": "Chiến thuật Luyện Nói & Chuẩn hóa Phát âm IPA cho người Việt",
        "queries": [
            "luyện nói tiếng anh như thế nào cho hiệu quả",
            "phương pháp luyện phát âm tiếng anh từng từ cho người việt",
            "mình ngại nói tiếng anh vì sợ sai phát âm",
            "lộ trình luyện phát âm chuẩn âm cuối s ed và trọng âm",
            "cách cải thiện phát âm những từ bị chấm đỏ khi luyện nói",
            "làm sao tăng độ trôi chảy khi luyện speaking tiếng anh",
        ],
        "keywords": ["luyen noi", "speaking", "phat am", "ipa", "am cuoi", "trong am", "giong anh my"],
        "body_md": (
            "Rào cản lớn nhất khiến người Việt ngại nói Tiếng Anh không phải là thiếu từ vựng, mà là **sợ sai âm cuối và trọng âm**.\n\n"
            "**Quy trình 3 bước Luyện Nói hiệu quả ngay trong English Studio:**\n"
            "1. **Chốt đúng âm cuối (Ending Sounds) & Trọng âm:** Đọc chậm, bật rõ đuôi `-s/-z`, `-t/-d`, `-k` (VD: *like* `/laɪk/`, *friends* `/frendz/`). Đừng cố nói nhanh khi chưa rõ âm.\n"
            "2. **Kỹ thuật Shadowing (Nhại theo nhịp):** Bấm nghe mẫu giọng `en-US` hoặc `en-GB`, đọc đuổi theo ngay sau 0.5 giây để bắt chước ngữ điệu lên xuống tự nhiên.\n"
            "3. **Sửa điểm đỏ từng từ:** Dùng **Phòng Luyện Nói (Speaking Coach)** đọc 5 câu mỗi ngày; từ nào bị tô đỏ/vàng thì đọc lặp riêng từ đó 3 lần rồi ghép lại cả câu."
        ),
        "followup_prompt": "Bạn muốn mở thẳng bài **Phiên âm IPA & Nối âm tự nhiên** hay vào ngay **Phòng Luyện Nói** thực hành 5 câu giao tiếp?",
    },
    {
        "id": "english_writing_4_criteria",
        "domain": "ENGLISH",
        "sub_track": "writing",
        "title": "Chiến thuật Luyện Viết Tiếng Anh & Tối ưu 4 Tiêu chí Writing Coach",
        "queries": [
            "luyện viết tiếng anh như thế nào cho hay",
            "làm sao cải thiện 4 tiêu chí chấm viết task coherence lexical grammar",
            "làm sao nâng điểm bài viết luận tiếng anh từ 5.5 lên 7.5",
            "mẹo tránh các lỗi dịch từng chữ từ tiếng việt sang tiếng anh khi viết",
            "tư vấn luyện viết đoạn văn tiếng anh và tận dụng writing coach",
        ],
        "keywords": ["luyen viet", "writing", "4 tieu chi", "viet luan", "coherence", "lexical", "dich tung chu"],
        "body_md": (
            "Để bài viết Tiếng Anh tăng điểm nhanh và hết kiểu *\"dịch từng từ từ tiếng Việt\"*, hãy tối ưu đồng đều **4 tiêu chí chuẩn của Writing Coach**:\n\n"
            "1. **Task Response (Đúng trọng tâm):** Mỗi đoạn thân bài chỉ triển khai **1 luận điểm chính** theo khung `Topic Sentence → Giải thích → Ví dụ cụ thể`.\n"
            "2. **Coherence & Cohesion (Mạch lạc):** Dùng từ nối tự nhiên (`Furthermore`, `However`, `As a result`, `For instance`) thay vì chỉ lặp `And / But / So`.\n"
            "3. **Lexical Resource (Từ vựng):** Dùng cụm từ đi liền nhau (*collocations* như *make a decision*, *play a vital role*) thay vì cố nhồi từ hiếm khó dùng.\n"
            "4. **Grammar Range & Accuracy (Ngữ pháp):** Kết hợp câu đơn với 2–3 câu phức (mệnh đề quan hệ `which/who`, câu điều kiện, `Although...`) và tuyệt đối không viết *although... but*."
        ),
        "followup_prompt": "Bạn đang muốn luyện viết dạng **Đoạn văn THPT**, **IELTS Task 2** hay **Thư/Luận VSTEP** để Pando gợi ý đúng khung bài?",
    },
    {
        "id": "english_ielts_prep",
        "domain": "ENGLISH",
        "sub_track": "ielts",
        "title": "Lộ trình Ôn thi IELTS (Target 5.5 – 6.5+) thực chiến",
        "queries": [
            "học ielts từ đầu đi",
            "muốn đạt mục tiêu ielts 6.5 thì nên luyện những phần nào",
            "chiến lược luyện viết bài luận ielts task 2 đạt band cao",
            "tư vấn lộ trình luyện thi ielts trong english studio",
            "mẹo mở rộng vốn từ vựng học thuật lexical resource và paraphrasing ielts",
        ],
        "keywords": ["ielts", "band", "task 2", "paraphrasing", "speaking part 2"],
        "body_md": (
            "Để chinh phục mốc **IELTS 5.5 – 6.5+**, bạn cần tập trung vào kỹ năng học thuật cốt lõi thay vì chỉ làm đề tràn lan:\n\n"
            "- **Reading (Kỹ năng Paraphrasing):** Đáp án đúng hầu như luôn viết lại bằng từ đồng nghĩa/cấu trúc tương đương — hãy lập bảng *Keyword đề bài ↔ Cụm từ đồng nghĩa trong bài đọc*.\n"
            "- **Writing Task 2 (4 đoạn chuẩn):** Mở bài (Paraphrase + Thesis) → 2 Thân bài (mỗi đoạn 1 ý lớn + ví dụ thực tế) → Kết bài tóm gọn. Chấm thử trực tiếp bằng **Writing Coach 4 tiêu chí**.\n"
            "- **Speaking Part 2–3:** Trả lời theo khung **P–R–E** (*Point → Reason → Example*) để kéo dài câu trả lời mạch lạc, tự nhiên."
        ),
        "followup_prompt": "Bạn muốn mở thẳng bài **IELTS Paraphrasing & Writing Task 2** hay bài **IELTS Speaking Part 2–3 & Từ vựng Band 6.5+**?",
    },
    {
        "id": "english_toeic_prep",
        "domain": "ENGLISH",
        "sub_track": "toeic",
        "title": "Chiến thuật Luyện thi TOEIC (Target 600 – 750+)",
        "queries": [
            "muốn luyện thi toeic",
            "lộ trình ôn thi toeic cho học sinh thpt và sinh viên",
            "cách tránh bẫy từ loại part 5 và đọc nhanh email part 7 toeic",
            "ôn thi toeic nghe đọc công sở bắt đầu từ đâu",
        ],
        "keywords": ["toeic", "part 5", "part 7", "tu loai", "dong am"],
        "body_md": (
            "**TOEIC** đánh mạnh vào tốc độ xử lý tiếng Anh công sở và độ nhạy nhận diện bẫy. Bạn hãy tập trung 3 mũi nhọn ăn điểm nhanh nhất:\n\n"
            "1. **Part 5 (Tránh bẫy từ loại trong 15 giây/câu):** Nhìn trước–sau chỗ trống để chốt ngay cần *Danh từ / Động từ / Tính từ / Trạng từ* qua đuôi từ (`-tion`, `-ment`, `-ive`, `-ly`) trước khi dịch cả câu.\n"
            "2. **Part 7 (Đọc nhanh Email & Thông báo):** Đọc câu hỏi trước để khoanh tên riêng, ngày tháng, mục đích thư rồi quét ngược vào đoạn văn.\n"
            "3. **Listening (Tránh bẫy đồng âm):** Cẩn thận các phương án lặp lại âm giống từ trong câu hỏi nhưng sai nghĩa (*homophones*)."
        ),
        "followup_prompt": "Bạn muốn mở ngay bài **TOEIC Part 5 & Part 7** hay bài **Bẫy Đồng âm & Giới từ Công sở**?",
    },
    {
        "id": "english_vstep_prep",
        "domain": "ENGLISH",
        "sub_track": "vstep",
        "title": "Lộ trình Ôn thi VSTEP B1 – B2 chuẩn Bộ GD&ĐT",
        "queries": [
            "mình muốn ôn thi chứng chỉ vstep b1 b2 thì nên theo lộ trình nào",
            "bí quyết viết thư vstep letter đúng giọng văn và cấu trúc chuẩn",
            "tư vấn cách luyện viết bài luận vstep essay đạt bậc b2",
            "em muốn học viết thư vstep và luận vstep",
        ],
        "keywords": ["vstep", "b1", "b2", "viet thu", "letter", "opinion essay"],
        "body_md": (
            "Kỳ thi **VSTEP B1–B2** đánh giá 4 kỹ năng đồng đều, trong đó **Viết (Writing)** là phần dễ kéo điểm nhất nếu bạn nắm chắc khung chuẩn:\n\n"
            "- **Task 1 — Viết Thư (120+ từ, chiếm 1/3 điểm Writing):** Phân biệt rõ **Thư thân mật** (*Dear Nam, I'm writing to...*) và **Thư trang trọng** (*Dear Sir/Madam, I am writing to inquire about...*), trả lời đủ 100% các ý đề hỏi.\n"
            "- **Task 2 — Opinion Essay 4 đoạn (250+ từ, chiếm 2/3 điểm):** Trình bày rõ quan điểm ở Mở bài, phát triển 2 đoạn thân bài có ví dụ thực tế và kiểm tra lỗi bằng **Writing Coach** trong English Studio."
        ),
        "followup_prompt": "Bạn muốn mở bài **Khung Viết Thư & Bài luận VSTEP B1–B2** hay bài **VSTEP B2 Opinion Essay 4 đoạn**?",
    },
    {
        "id": "english_cambridge_prep",
        "domain": "ENGLISH",
        "sub_track": "cambridge",
        "title": "Lộ trình Ôn thi Cambridge (Starters → Flyers → KET / PET)",
        "queries": [
            "tư vấn chọn ôn chứng chỉ cambridge ket pet cho học sinh",
            "học tiếng anh cambridge pet và ket bắt đầu từ đâu",
            "cách làm dạng viết lại câu tương đương và đọc biển báo cambridge",
        ],
        "keywords": ["cambridge", "ket", "pet", "starters", "flyers", "bien bao"],
        "body_md": (
            "Hệ chứng chỉ **Cambridge (Starters → Flyers → KET A2 → PET B1)** xây nền tảng 4 kỹ năng rất tự nhiên và sát thực tế cho học sinh.\n\n"
            "**Trọng tâm luyện tập đạt điểm cao KET / PET:**\n"
            "- **Reading biển báo & thông báo ngắn:** Tìm từ khóa giới hạn (*only*, *must*, *before*, *free*) để loại ngay đáp án suy diễn.\n"
            "- **Sentence Rewriting (Viết lại câu tương đương):** Nắm chắc các cặp biến đổi hay ra nhất như `too...to ↔ not...enough`, `used to`, câu bị động và câu gián tiếp.\n"
            "- **Speaking tương tác:** Tập trả lời mở rộng thêm 1 lý do (`because...`) thay vì chỉ đáp *Yes/No*."
        ),
        "followup_prompt": "Bạn muốn mở ngay bài **Cambridge KET/PET** hay bài **Cambridge PET Đọc hiểu & Viết lại câu**?",
    },
    {
        "id": "english_thpt_k12_exam",
        "domain": "ENGLISH",
        "sub_track": "k12",
        "title": "Chiến thuật Học Tiếng Anh Phổ thông K12 & Đề TN THPT 2025",
        "queries": [
            "tư vấn lộ trình học tiếng anh phổ thông từ lớp 1 đến lớp 12",
            "tư vấn lộ trình ôn thi tiếng anh chuyển cấp lớp 9 lên lớp 10",
            "học tiếng anh lớp 10 lớp 11 lớp 12 ôn thi tốt nghiệp thpt 2025",
            "xem bài học tiếng anh lớp 9 lớp 12",
            "chiến thuật đọc điền thông báo và sắp xếp đoạn văn đề tiếng anh 2025",
        ],
        "keywords": ["lop 6", "lop 7", "lop 8", "lop 9", "lop 10", "lop 11", "lop 12", "thpt", "chuyen cap", "pho thong", "vao 10"],
        "body_md": (
            "Với **Tiếng Anh Phổ thông K12** (đặc biệt ôn thi vào Lớp 10 và TN THPT 2025), bạn nên tập trung vào 3 trụ cột ra đề nhiều nhất:\n\n"
            "1. **Hệ thống Thì & Hòa hợp Chủ–Vị:** Nắm chắc dấu hiệu nhận biết Hiện tại đơn, Quá khứ đơn, Hiện tại hoàn thành, Câu bị động và Câu điều kiện loại 1–2.\n"
            "2. **Dạng mới Đề TN 2025 — Đọc điền Thông báo & Tờ rơi:** Chú ý mạo từ (`a/an/the`), giới từ cố định, cụm động từ và rút gọn mệnh đề quan hệ.\n"
            "3. **Dạng Sắp xếp Hội thoại / Đoạn văn:** Tìm câu mở đầu giới thiệu chủ đề trước, sau đó bám vào đại từ thay thế (`this`, `they`, `however`, `finally`) để ghép mạch logic."
        ),
        "followup_prompt": "Bạn muốn mở ngay bài **Tiếng Anh Lớp {grade_level}** phù hợp nhất hay bài **Chiến thuật Đề TN 2025**?",
    },
    {
        "id": "english_vocab_memory",
        "domain": "ENGLISH",
        "sub_track": "zero",
        "title": "Phương pháp Nhớ Từ vựng Tiếng Anh lâu gấp 3 lần với IPA + SM-2",
        "queries": [
            "mẹo nhớ từ vựng tiếng anh lâu không bị quên",
            "phương pháp học từ vựng tiếng anh kèm phiên âm ipa dễ nhớ",
            "mình học từ vựng tiếng anh trước quên sau thì làm sao",
            "mình muốn mở rộng từ vựng tiếng anh theo chủ đề",
        ],
        "keywords": ["tu vung", "nho tu", "hay quen tu", "vocab", "mo rong tu vung"],
        "body_md": (
            "Chép 1 từ 20 lần rất nhanh quên vì não thiếu ngữ cảnh. Hãy chuyển sang **công thức 3 lớp ghi nhớ từ vựng bền vững**:\n\n"
            '1. **Học theo cụm & câu ngắn thay vì từ rời:** Ví dụ thay vì chỉ học *decision*, hãy học nguyên cụm *make a decision* trong câu *"I need to make a decision today."*.\n'
            "2. **Gắn ngay âm thanh & phiên âm IPA:** Nghe đọc mẫu và tự phát âm to 3 lần — nhớ bằng tai giúp bạn vừa đọc đúng vừa nghe hiểu khi giao tiếp.\n"
            "3. **Ôn ngắt quãng bằng SM-2:** Mỗi ngày chỉ nạp **5–8 từ mới** nhưng ôn đều thẻ đến hạn theo chu kỳ 1 ngày → 3 ngày → 7 ngày."
        ),
        "followup_prompt": "Bạn muốn mở 1 bài học có sẵn bảng từ vựng + phiên âm IPA để luyện ngay hay mở hàng đợi ôn thẻ SM-2?",
    },
    {
        "id": "english_listening_shadowing",
        "domain": "ENGLISH",
        "sub_track": "speaking",
        "title": "Gỡ rối khi Học mãi không nghe được Tiếng Anh (Shadowing + Nối âm)",
        "queries": [
            "học mãi không nghe được tiếng anh thì làm sao",
            "kinh nghiệm luyện nghe tiếng anh chọn đáp án chính xác hơn",
            "tại sao nhìn chữ hiểu mà nghe người bản xứ nói không ra",
            "cách luyện nghe tiếng anh cho người mất gốc",
        ],
        "keywords": ["nghe tieng anh", "khong nghe duoc", "listening", "noi am", "shadowing"],
        "body_md": (
            "Lý do lớn nhất khiến *\"đọc chữ thì hiểu nhưng nghe lại không ra\"* là vì **âm bạn tự đọc trong đầu khác với cách người bản xứ nối âm và nhấn trọng âm**.\n\n"
            "**Cách phá vỡ điểm nghẽn Nghe trong 14 ngày:**\n"
            "1. **Hiểu quy tắc Nối âm (Linking) & Âm lướt:** Ví dụ *check it out* nghe liền thành `/tʃe-kɪ-taʊt/`, *not at all* thành `/nɒ-tə-tɔːl/`.\n"
            "2. **Nghe 3 lượt trên bài ngắn 1–2 phút:** Lượt 1 nghe chay bắt ý chính → Lượt 2 vừa nghe vừa nhìn phụ đề đánh dấu chỗ nghe hụt → Lượt 3 **Shadowing** đọc đuổi theo audio.\n"
            "3. **Nghe từ khóa mang nghĩa (Content Words):** Tập trung vào Danh từ, Động từ chính và Tính từ (những từ được nhấn mạnh), đừng cố dịch từng giới từ lướt qua."
        ),
        "followup_prompt": "Bạn muốn mở ngay bài **Nối âm Tự nhiên & Trọng âm Từ cốt lõi** trong English Studio để thấy rõ vì sao nghe hay bị hụt không?",
    },
    {
        "id": "english_grammar_fear",
        "domain": "ENGLISH",
        "sub_track": "k12",
        "title": "Xây gốc Ngữ pháp Tiếng Anh gọn gàng — Hết sợ sai Thì & Cấu trúc",
        "queries": [
            "mình sợ sai ngữ pháp tiếng anh lắm",
            "những lỗi ngữ pháp tiếng anh người việt hay mắc nhất",
            "mẹo sửa lỗi dùng thừa although kèm but khi viết tiếng anh",
            "mình muốn ôn ngữ pháp tiếng anh và câu điều kiện",
            "làm sao xây nền tảng ngữ pháp tiếng anh vững từ đầu",
        ],
        "keywords": ["ngu phap", "so sai ngu phap", "although", "cau dieu kien", "chia thi", "grammar"],
        "body_md": (
            "Ngữ pháp Tiếng Anh không hề rắc rối nếu bạn học theo **3 vòng tròn trọng tâm** thay vì ôm toàn bộ sách dày:\n\n"
            "1. **Vòng 1 (5 thì dùng nhiều nhất 85% thời gian):** Hiện tại đơn, Hiện tại tiếp diễn, Quá khứ đơn, Hiện tại hoàn thành và Tương lai đơn (`will` / `be going to`).\n"
            "2. **Vòng 2 (Khung câu chuẩn & Sửa 3 lỗi Việt hóa kinh điển):**\n"
            "   - Không dùng cả `Although` lẫn `but` trong cùng 1 câu (chọn 1 trong 2).\n"
            "   - Không dùng `Because` kèm `so`.\n"
            "   - Luôn nhớ chia động từ `s/es` với ngôi thứ 3 số ít (`He/She/It`).\n"
            "3. **Vòng 3 (Cấu trúc nâng điểm):** Câu bị động, Câu điều kiện loại 1–2 và Mệnh đề quan hệ."
        ),
        "followup_prompt": "Bạn muốn ôn trước phần **Tổng ôn các Thì & Hòa hợp Chủ–Vị** hay phần **Câu Điều kiện & Câu Bị động**?",
    },
    {
        "id": "english_daily_15min_comm",
        "domain": "ENGLISH",
        "sub_track": "basic",
        "title": "Kế hoạch Tự luyện Giao tiếp Tiếng Anh 15 phút mỗi ngày",
        "queries": [
            "phương pháp tự luyện giao tiếp tiếng anh mỗi ngày 15 phút hiệu quả",
            "học giao tiếp tiếng anh hàng ngày gọi món hỏi đường du lịch",
            "tư vấn kết hợp luyện speaking và writing tiếng anh đều đặn",
        ],
        "keywords": ["15 phut", "giao tiep hang ngay", "doi song", "du lich", "goi mon"],
        "body_md": (
            "Bí quyết giỏi giao tiếp là **tần suất hằng ngày**, không phải học dồn cuối tuần. Khung **15 phút/ngày** dễ duy trì nhất:\n\n"
            "- **5 phút đầu (Nạp mẫu câu tình huống):** Học đúng 3–4 mẫu câu thực tế (gọi món, hỏi đường, hẹn lịch, du lịch sân bay).\n"
            "- **5 phút giữa (Bật mic Luyện Nói):** Nói to từng mẫu câu trên **Phòng Luyện Nói** và sửa ngay các từ bị cảnh báo phát âm.\n"
            "- **5 phút cuối (Tự đặt 2 câu của riêng bạn):** Thay tên món ăn, địa điểm hoặc lịch học thật của bạn vào mẫu câu vừa học để não chuyển thành phản xạ chủ động."
        ),
        "followup_prompt": "Bạn muốn mở ngay bài **Giao tiếp Đời sống (Gọi món, Hỏi giá, Hỏi đường)** hay bài **Giao tiếp Du lịch & Sân bay**?",
    },
    {
        "id": "english_placement_direction",
        "domain": "ENGLISH",
        "sub_track": "general",
        "title": "Định hướng chọn lộ trình & Chứng chỉ Tiếng Anh phù hợp",
        "queries": [
            "định hướng chọn lộ trình sau khi làm bài xếp trình độ tiếng anh",
            "cách chọn chứng chỉ tiếng anh phù hợp giữa ielts toeic vstep cambridge",
            "nên học ielts hay toeic hay vstep thì tốt hơn",
        ],
        "keywords": ["xep trinh do", "chon chung chi", "ielts hay toeic", "vstep hay ielts"],
        "body_md": (
            "Chọn đúng chứng chỉ giúp bạn tiết kiệm hàng tháng ôn tập:\n\n"
            "- **IELTS Academic:** Hợp nếu bạn dự định xét tuyển đại học, săn học bổng, du học hoặc muốn nâng toàn diện cả 4 kỹ năng học thuật.\n"
            "- **TOEIC:** Nhanh gọn, thiên về Nghe – Đọc công sở; rất hợp nếu bạn cần chứng chỉ thực dụng để ra trường và đi làm.\n"
            "- **VSTEP (B1–B2):** Chuẩn khung 6 bậc của Bộ GD&ĐT Việt Nam, chi phí hợp lý, rất phổ biến để đạt chuẩn đầu ra đại học trong nước.\n"
            "- **Cambridge (KET/PET):** Phù hợp nhất cho học sinh THCS/THPT muốn xây nền 4 kỹ năng nhẹ nhàng trước khi lên IELTS.\n\n"
            "Nếu chưa chắc trình độ hiện tại, hãy bấm làm nhanh **Bài Xếp Trình Độ (Placement Check)** ngay trong **English Studio** nhé!"
        ),
        "followup_prompt": "Bạn đang hướng tới **xét tuyển/học bổng (IELTS)**, **đầu ra đại học (VSTEP/TOEIC)** hay **xây gốc giao tiếp trước**?",
    },
    {
        "id": "english_reading_speed",
        "domain": "ENGLISH",
        "sub_track": "k12",
        "title": "Kỹ thuật Đọc hiểu Tiếng Anh nhanh (Skimming & Scanning)",
        "queries": [
            "đọc hiểu tiếng anh chậm và hay hết giờ thì làm sao",
            "cách làm bài đọc hiểu và đọc điền từ tiếng anh chính xác",
            "mẹo đọc lướt nắm ý chính bài đọc tiếng anh",
        ],
        "keywords": ["doc hieu", "skimming", "scanning", "doc dien", "het gio"],
        "body_md": (
            "Sai lầm lớn nhất khi làm bài Đọc hiểu là **cố dịch từng chữ từ đầu đến cuối**. Hãy đổi sang kỹ thuật **Skim – Scan – Verify**:\n\n"
            "1. **Đọc câu hỏi & gạch chân từ khóa trước:** Tên riêng, con số, năm, từ phủ định (`NOT`, `EXCEPT`) luôn dễ định vị nhất.\n"
            "2. **Skimming (Đọc lướt ý chính):** Chỉ đọc câu đầu và câu cuối mỗi đoạn để nắm bản đồ nội dung trong 30 giây.\n"
            "3. **Scanning (Quét định vị) & Đối chiếu đồng nghĩa:** Quét tìm đoạn chứa từ khóa, đọc kỹ 2 câu liền kề và kiểm tra xem đề bài có paraphrase từ vựng hay không."
        ),
        "followup_prompt": "Bạn muốn mở bài **Đọc điền Thông báo & Sắp xếp Đoạn văn (TN 2025)** hay bài **IELTS Reading Paraphrasing**?",
    },
    {
        "id": "english_communication_intermediate",
        "domain": "ENGLISH",
        "sub_track": "confident",
        "title": "Nâng cấp từ Giao tiếp Cơ bản lên Tự tin B1 & Thuyết trình STEM",
        "queries": [
            "tư vấn lộ trình chuyển từ tiếng anh mất gốc lên giao tiếp tự tin b1",
            "cách trình bày quan điểm phỏng vấn và thuyết trình bằng tiếng anh",
            "nâng cao khả năng giao tiếp học thuật và thuật ngữ stem",
        ],
        "keywords": ["tu tin b1", "trinh bay quan diem", "phong van", "thuyet trinh", "confident"],
        "body_md": (
            "Khi bạn đã giao tiếp được câu đơn giản và muốn bứt lên mức **Tự tin (`CONFIDENT` B1)** để thuyết trình hay phỏng vấn, hãy áp dụng **khung trả lời 3 tầng P–R–E**:\n\n"
            "- **P — Point (Nêu quan điểm trực diện):** *In my opinion, ... / I strongly believe that ...*\n"
            "- **R — Reason (Đưa 1–2 lý do rõ ràng):** *The main reason is that ... / First of all, ...*\n"
            "- **E — Example (Chốt bằng ví dụ thật):** *For example, in my school project, ...*\n\n"
            "Kết hợp luyện các cụm câu hỏi lại lịch sự (*Could you clarify that?*, *What I mean is...*) sẽ giúp cuộc hội thoại trôi chảy ngay cả khi bạn quên tạm 1 từ."
        ),
        "followup_prompt": "Bạn muốn mở ngay bài **Cấp 3 (Tự tin & Học thuật): Trình bày Quan điểm & Thuật ngữ STEM** để luyện khung P–R–E không?",
    },

    # -------------------------------------------------------------------------
    # MIỀN 3: LIÊN MIỀN (BOTH — 1 KỊCH BẢN) & PHƯƠNG PHÁP HỌC STEM (15 KỊCH BẢN)
    # -------------------------------------------------------------------------
    {
        "id": "both_coding_and_english_balance",
        "domain": "BOTH",
        "sub_track": "both",
        "title": "Lộ trình Cân bằng Học Lập trình & Tiếng Anh song song",
        "queries": [
            "mất gốc tiếng anh bắt đầu từ đâu và nên học python hay c++",
            "mình mạnh lập trình nhưng yếu tiếng anh tư vấn lộ trình cân bằng đi",
            "nên phân bổ thời gian học lập trình và tiếng anh mỗi tuần bao nhiêu",
            "mình học chuyên code rồi thì nên bổ sung tiếng anh giao tiếp thế nào",
            "vừa muốn học code vừa muốn cải thiện tiếng anh thì xếp lịch sao",
        ],
        "keywords": ["can bang", "song song", "manh lap trinh", "yeu tieng anh", "phan bo thoi gian"],
        "body_md": (
            "Kết hợp **Lập trình + Tiếng Anh** là bộ kỹ năng cực mạnh cho học sinh STEM! Tiến độ hiện tại của **{name}**: "
            "**Coding Academy {coding_done}/{coding_total} bài** · **English Studio {english_done}/{english_total} bài** (mức giao tiếp `{comm_level}`).\n\n"
            "**Lịch phân bổ 35 phút/ngày cực dễ theo:**\n"
            "- **20 phút Coding Academy:** Nếu mới bắt đầu hãy đi từ **Python** (hoặc **HTML/CSS**); nếu đã vững cơ bản và muốn thi thuật toán hãy chuyển sang **C++**.\n"
            "- **15 phút English Studio:** Học theo lộ trình **Mất gốc → Giao tiếp (`ZERO` Pre-A1)** để nắm IPA + khung `S–V–O`, kết hợp đọc 5 câu trên **Phòng Luyện Nói** và viết 1 đoạn ngắn trên **Writing Coach 4 tiêu chí**."
        ),
        "followup_prompt": "Hôm nay bạn muốn khởi động với **Bài 1 Coding** hay **Bài 1 Tiếng Anh** trước?",
    },
    {
        "id": "stem_math_method",
        "domain": "STEM_METHOD",
        "sub_track": "APPLIED_MATH",
        "title": "Phương pháp Học giỏi Toán Ứng dụng — Chắc gốc, ít sai dấu",
        "queries": [
            "cách học giỏi môn toán hiệu quả cho học sinh phổ thông",
            "làm sao học toán không bị sai dấu và nhớ công thức lượng giác đạo hàm",
            "bí quyết làm bài tập toán parabol hàm số xác suất nhanh hơn",
        ],
        "keywords": ["hoc gioi toan", "cach hoc toan", "mon toan", "sai dau", "luong giac", "dao ham"],
        "body_md": (
            "Học Toán hiệu quả không phải là chép lại lời giải mẫu, mà là **nhận diện dạng bài & kiểm chứng kết quả**:\n\n"
            "1. **Hiểu bản chất hình ảnh:** Khi học Parabol, hàm bậc hai hay đạo hàm, luôn vẽ phác đồ thị để thấy trực quan đỉnh, chiều biến thiên và giao điểm.\n"
            "2. **Nhóm công thức theo cặp đối xứng:** Gộp công thức đạo hàm – nguyên hàm, hoặc công thức lượng giác cùng họ vào 1 thẻ SM-2.\n"
            "3. **Tự kiểm tra 10 giây cuối:** Thay thử 1 giá trị đặc biệt ($x=0$, $x=1$) vào kết quả biến đổi để bắt ngay lỗi nhầm dấu."
        ),
        "followup_prompt": "Bạn muốn Pando mở ngay bài học **Toán Ứng dụng** phù hợp lớp {grade_level} hay đố nhanh 1 câu Toán để thử phản xạ?",
    },
    {
        "id": "stem_physics_method",
        "domain": "STEM_METHOD",
        "sub_track": "PHYSICS",
        "title": "Phương pháp Học giỏi Vật lý — Nhớ bản chất & Đổi đơn vị SI chuẩn",
        "queries": [
            "cách học giỏi môn vật lý hiệu quả",
            "học vật lý hay quên công thức và nhầm đơn vị thì làm sao",
            "bí quyết học vật lý cơ học điện học quang học dễ hiểu",
        ],
        "keywords": ["hoc gioi ly", "cach hoc vat ly", "don vi si", "mon vat ly", "hay nham don vi"],
        "body_md": (
            "Môn **Vật lý** trở nên cực kỳ dễ khi bạn nhìn ra **mối quan hệ nhân – quả** thay vì học thuộc công thức rời rạc:\n\n"
            "1. **Đổi toàn bộ dữ kiện về hệ SI ngay bước tóm tắt:** `cm -> m`, `g -> kg`, `km/h -> m/s` (chia 3,6), `mA -> A`, `phút -> giây`.\n"
            "2. **Gắn công thức với thí nghiệm trực quan:** Mở **Phòng Thí nghiệm Ảo Canvas 60 FPS**, tự kéo thanh trượt biến đổi 1 đại lượng (ví dụ điện trở $R$ hoặc góc ném) và quan sát đại lượng kia thay đổi ra sao.\n"
            "3. **Kiểm tra thứ nguyên:** Ví dụ vận tốc luôn có đơn vị $\\text{m/s}$, công suất luôn là $\\text{J/s} = \\text{W}$ — giúp phát hiện ngay nếu đảo nhầm tử/mẫu."
        ),
        "followup_prompt": "Bạn muốn Pando mở một **Phòng Thí nghiệm Vật lý ảo** hay đố nhanh 1 câu Vật lý để luyện đổi đơn vị SI?",
    },
    {
        "id": "stem_chemistry_method",
        "domain": "STEM_METHOD",
        "sub_track": "CHEMISTRY",
        "title": "Phương pháp Học giỏi Hóa học — Nắm quy luật thay vì học vẹt PTHH",
        "queries": [
            "cách học giỏi môn hóa học không bị quên phương trình",
            "bí quyết học hóa học cân bằng phản ứng và tính mol nhanh",
            "mất gốc hóa học thì học lại từ phần nào",
        ],
        "keywords": ["hoc gioi hoa", "cach hoc hoa", "can bang phuong trinh", "tinh mol", "mat goc hoa"],
        "body_md": (
            "Đừng học thuộc từng phương trình hóa học đơn lẻ — hãy nắm **4 chiếc chìa khóa quy luật** của Hóa học:\n\n"
            "1. **Chắc bảng hóa trị & công thức tính mol:** $n = m/M = V/24{,}79$ (đkc) $= C_M \\cdot V$. Mọi bài toán Hóa đều quy về số mol trước tiên.\n"
            "2. **Học theo họ tính chất:** Axit + Bazơ → Muối + Nước; Kim loại đứng trước H đẩy được $H_2$ khỏi axit loãng — nhớ 1 quy tắc viết được hàng chục phản ứng.\n"
            "3. **Dùng định luật Bảo toàn:** Bảo toàn khối lượng, bảo toàn nguyên tố và bảo toàn electron giúp rút ngắn bài toán 10 dòng xuống còn 2 dòng."
        ),
        "followup_prompt": "Bạn muốn mở ngay bài học **Hóa học** trọng tâm hay thử sức với 1 câu Mini-Quiz Hóa học ngay trong chat?",
    },
    {
        "id": "stem_biology_method",
        "domain": "STEM_METHOD",
        "sub_track": "BIOLOGY",
        "title": "Phương pháp Học giỏi Sinh học — Sơ đồ hóa Cơ chế & Di truyền",
        "queries": [
            "cách học giỏi môn sinh học dễ nhớ lâu",
            "bí quyết học sinh học quang hợp di truyền mendel bảng punnett",
            "học sinh học nhiều chữ quá hay quên thì học sao",
        ],
        "keywords": ["hoc gioi sinh", "cach hoc sinh", "mon sinh hoc", "punnett", "di truyen"],
        "body_md": (
            "**Sinh học** có nhiều thuật ngữ nên đọc chay rất dễ quên. Cách học thông minh nhất là **biến chữ thành sơ đồ quá trình**:\n\n"
            "1. **Tách rõ 3 ô: Đầu vào → Cơ chế/Nơi xảy ra → Sản phẩm:** Áp dụng cực hiệu quả cho Quang hợp, Hô hấp tế bào, Nguyên phân/Giảm phân.\n"
            "2. **Lập bảng so sánh đối lập:** Đặt cạnh nhau *Nguyên phân vs Giảm phân*, *ADN vs ARN*, *Pha sáng vs Pha tối* để không bao giờ bị lẫn.\n"
            "3. **Kẻ bảng Punnett trực quan cho bài Di truyền:** Ghi rõ giao tử bố/mẹ ở hàng và cột trước khi đếm tỷ lệ kiểu gen – kiểu hình."
        ),
        "followup_prompt": "Bạn muốn Pando lập **Bảng so sánh nhanh** 2 quá trình Sinh học hay mở ngay bài học Sinh học lớp {grade_level}?",
    },
    {
        "id": "stem_astronomy_method",
        "domain": "STEM_METHOD",
        "sub_track": "ASTRONOMY",
        "title": "Cách học Thiên văn & Khoa học Trái Đất sinh động, dễ hình dung",
        "queries": [
            "cách học môn thiên văn và khoa học trái đất dễ hiểu",
            "bí quyết nhớ định luật kepler quỹ đạo hành tinh và hệ mặt trời",
        ],
        "keywords": ["cach hoc thien van", "kepler", "quy dao", "he mat troi"],
        "body_md": (
            "**Thiên văn học** hấp dẫn nhất khi bạn gắn công thức với **mô hình chuyển động không gian**:\n\n"
            "1. **Hình dung 3 định luật Kepler bằng trực giác:** Hành tinh đi theo elip; càng gần Mặt Trời đi càng nhanh (bảo toàn mô-men động lượng); chu kỳ quỹ đạo càng xa càng dài ($T^2 \\propto a^3$).\n"
            "2. **Dùng tỷ lệ so sánh với Trái Đất (đơn vị AU):** Quy đổi khoảng cách về đơn vị thiên văn giúp so sánh trực quan các hành tinh mà không bị rối bởi số mũ lớn."
        ),
        "followup_prompt": "Bạn muốn mở bài học **Thiên văn & KHTĐ** hay trải nghiệm **Phòng Thí nghiệm Quỹ đạo** ngay?",
    },
    {
        "id": "stem_electrical_method",
        "domain": "STEM_METHOD",
        "sub_track": "ELECTRICAL_ENG",
        "title": "Cách học Kỹ thuật Điện – Điện tử: Mạch điện & Cổng Logic",
        "queries": [
            "cách học môn kỹ thuật điện điện tử dễ hiểu",
            "làm sao nhớ mạch nối tiếp song song cổng logic và đại số boole",
        ],
        "keywords": ["cach hoc dien", "cong logic", "dai so boole", "cau phan ap", "mach dien"],
        "body_md": (
            "Để học vững **Kỹ thuật Điện – Điện tử**, hãy kết hợp phân tích sơ đồ với kiểm chứng bảng chân trị:\n\n"
            "1. **Mạch điện tương tự:** Nắm chắc 2 quy tắc lõi — nối tiếp chung cường độ dòng điện $I$, song song chung hiệu điện thế $U$, rồi áp dụng Định luật Ôm $I = U/R$ cho từng nhánh.\n"
            "2. **Mạch số & Cổng Logic:** Chỉ cần nhớ quy tắc ngắn: `AND` chỉ bằng 1 khi **tất cả** bằng 1; `OR` bằng 1 khi **ít nhất một** bằng 1; `XOR` bằng 1 khi **khác nhau**."
        ),
        "followup_prompt": "Bạn muốn mở bài **Kỹ thuật Điện – Điện tử** hay thử 1 câu hỏi nhanh về mạch điện / cổng logic?",
    },
    {
        "id": "stem_robotics_method",
        "domain": "STEM_METHOD",
        "sub_track": "MECHANICS_ROBOTICS",
        "title": "Cách học Cơ khí & Robotics từ mô hình trực quan",
        "queries": [
            "cách học cơ khí và robotics cho học sinh phổ thông",
            "làm sao hiểu dễ dàng bộ điều khiển pid và động học robot",
        ],
        "keywords": ["cach hoc robotics", "robot", "co khi", "pid", "dong hoc"],
        "body_md": (
            "**Cơ khí & Robotics** kết hợp Toán, Vật lý và Lập trình điều khiển:\n\n"
            "1. **Hiểu PID bằng hình ảnh lái xe:** **P** (tỷ lệ) quyết định đạp ga mạnh hay nhẹ theo độ lệch hiện tại; **I** (tích phân) khử sai số nhỏ kéo dài; **D** (vi phân) đóng vai trò phanh hãm chống vọt lố (*overshoot*).\n"
            "2. **Tách riêng Động học thuận vs Động học ngược:** Thuận là biết góc khớp → tìm vị trí đầu tay máy; Ngược là biết đích cần gắp → tính ngược góc khớp."
        ),
        "followup_prompt": "Bạn muốn mở bài học **Cơ khí & Robotics** kèm mô phỏng tương tác ngay không?",
    },
    {
        "id": "stem_cs_algorithm_method",
        "domain": "STEM_METHOD",
        "sub_track": "COMPUTER_SCIENCE",
        "title": "Cách rèn Tư duy Tin học & Thuật toán sắc bén",
        "queries": [
            "cách học giỏi môn tin học và thuật toán",
            "làm sao hiểu dễ dàng tìm kiếm nhị phân bfs dfs và độ phức tạp big o",
        ],
        "keywords": ["cach hoc tin hoc", "thuat toan", "tim kiem nhi phan", "bfs", "dfs", "big o"],
        "body_md": (
            "Học **Thuật toán** hiệu quả nhất là vẽ tay trên bộ dữ liệu siêu nhỏ (4–6 phần tử) trước khi viết dòng code đầu tiên:\n\n"
            "1. **Mô phỏng bằng giấy:** Với Tìm kiếm nhị phân, luôn đánh dấu 3 mũi tên `left`, `mid`, `right`; với BFS vẽ hàng đợi `Queue`, với DFS vẽ ngăn xếp `Stack`.\n"
            "2. **Ước lượng độ phức tạp Big-O trước khi code:** Nếu $N \\le 10^5$, thuật toán $O(N^2)$ sẽ bị quá thời gian — bắt buộc tìm hướng $O(N \\log N)$ hoặc $O(N)$."
        ),
        "followup_prompt": "Bạn muốn Pando mở bài **Tin học & Thuật toán** hay lập bảng so sánh **BFS vs DFS** ngay tại đây?",
    },
    {
        "id": "stem_formula_retention",
        "domain": "STEM_METHOD",
        "sub_track": "sm2",
        "title": "Cách ghi nhớ Công thức STEM lâu dài không bị quên trước giờ thi",
        "queries": [
            "học công thức hay quên thì làm sao để nhớ lâu",
            "bí quyết nhớ công thức toán lý hóa sinh không bị lẫn",
            "cách dùng lặp lại ngắt quãng sm2 để thuộc công thức",
        ],
        "keywords": ["cong thuc hay quen", "nho cong thuc", "thuoc cong thuc", "hay quen", "ngat quang"],
        "body_md": (
            "Não bộ tự xóa 70% thông tin sau 24 giờ nếu chỉ đọc lướt. Để nhớ công thức STEM bền vững đến tận ngày thi, hãy áp dụng **3 kỹ thuật khoa học**:\n\n"
            "1. **Gợi nhớ Chủ động (Active Recall):** Che đáp án và tự viết lại công thức kèm ý nghĩa từng đại lượng + đơn vị SI ra nháp.\n"
            "2. **Lặp lại Ngắt quãng (SM-2):** Lưu các công thức hay nhầm thành **thẻ ôn SM-2** — hệ thống sẽ tự nhắc đúng thời điểm bạn sắp quên (1 → 3 → 7 → 15 ngày).\n"
            "3. **Gắn ngay 1 bài thế số siêu ngắn:** Tự thay 1 bộ số đơn giản vào công thức ngay khi mới học giúp tăng khả năng nhớ gấp 2 lần."
        ),
        "followup_prompt": "Bạn muốn nêu ngay tên 1 công thức hay quên để Pando tạo **thẻ ôn SM-2 1 chạm** cho bạn không?",
    },
    {
        "id": "stem_exam2025_true_false",
        "domain": "STEM_METHOD",
        "sub_track": "exam2025",
        "title": "Chiến thuật Chinh phục Phần II Đúng/Sai chùm 4 ý chuẩn 2025",
        "queries": [
            "sợ câu đúng sai 4 ý chuẩn 2025 hay bị mất điểm oan",
            "chiến thuật làm phần ii đúng sai 4 mệnh đề đề thi 2025",
            "cách tính điểm câu đúng sai 4 ý và tránh bẫy 2025",
        ],
        "keywords": ["dung sai", "4 y", "phan ii", "2025", "menh de"],
        "body_md": (
            "**Phần II Đúng/Sai chùm 4 ý (chuẩn 2025)** có thang điểm lũy tiến rất gắt: `1 ý = 0.10` · `2 ý = 0.25` · `3 ý = 0.50` · `4 ý = 1.00`. "
            "Chỉ cần sai 1 ý nhỏ là bạn mất ngay **0.50 điểm**!\n\n"
            "**Quy trình 4 bước khóa chắc điểm tuyệt đối:**\n"
            "1. **Đọc kỹ bối cảnh gốc & đơn vị đo** trước khi nhìn vào 4 ý `a, b, c, d`.\n"
            "2. **Kiểm tra độc lập từng mệnh đề:** Ý `a, b` thường kiểm tra Nhận biết/Thông hiểu (định nghĩa, chiều biến thiên); ý `c, d` thường yêu cầu tính toán hoặc điều kiện biên.\n"
            "3. **Cảnh giác từ tuyệt đối hóa:** Các từ như *\"luôn luôn\"*, *\"mọi trường hợp\"*, *\"tỉ lệ thuận với bình phương\"* rất hay là bẫy.\n"
            "4. **Dùng phản ví dụ nhanh:** Chỉ cần tìm được 1 trường hợp sai điều kiện áp dụng là chốt ngay **Sai**."
        ),
        "followup_prompt": "Bạn muốn vào ngay **Kho đề chuẩn 2025** thực hành 1 đề hay mở **Sổ tay câu sai** rà lại các câu đã mất điểm?",
    },
    {
        "id": "stem_exam2025_short_answer",
        "domain": "STEM_METHOD",
        "sub_track": "exam2025",
        "title": "Chiến thuật Phần III Trả lời ngắn (Đề chuẩn 2025) tránh mất điểm đáng tiếc",
        "queries": [
            "cách làm phần iii trả lời ngắn không bị sai làm tròn số",
            "mẹo tránh mất điểm ở dạng câu hỏi điền số trả lời ngắn 2025",
        ],
        "keywords": ["tra loi ngan", "phan iii", "lam tron", "dien so"],
        "body_md": (
            "**Phần III Trả lời ngắn** không có 4 đáp án A/B/C/D để loại trừ, nên sai 1 chữ số thập phân là mất trọn điểm câu đó.\n\n"
            "**Checklist 3 điểm bắt buộc kiểm tra trước khi điền đáp án:**\n"
            "1. **Đơn vị câu hỏi yêu cầu:** Đề hỏi `cm` hay `m`, `%` hay số thập phân, `kJ` hay `J`?\n"
            "2. **Quy tắc làm tròn:** Chỉ làm tròn ở **bước cuối cùng** (giữ ít nhất 4 chữ số có nghĩa ở bước trung gian) và đọc rõ đề yêu cầu làm tròn đến *hàng phần mười* hay *hàng phần trăm*.\n"
            "3. **Dấu âm/dương:** Kiểm tra lại chiều dương chọn trước với bài tọa độ, vận tốc, nhiệt phản ứng $\\Delta H$."
        ),
        "followup_prompt": "Bạn muốn luyện ngay 1 đề kiểm tra 3 Phần chuẩn 2025 để áp dụng checklist này không?",
    },
    {
        "id": "stem_sprint_revision",
        "domain": "STEM_METHOD",
        "sub_track": "sprint",
        "title": "Quản lý Thời gian Ôn thi Nước rút thông minh (7 ngày cuối)",
        "queries": [
            "quản lý thời gian ôn thi nước rút giữa kỳ cuối kỳ thế nào cho kịp",
            "sắp thi rồi bị ngợp nhiều môn quá nên ôn từ đâu trước",
            "chiến lược ôn thi nước rút trong 1 tuần đạt điểm cao",
        ],
        "keywords": ["nuoc rut", "sap thi", "giua ky", "cuoi ky", "ngop", "khong kip"],
        "body_md": (
            "Khi chỉ còn **3–7 ngày trước kỳ thi**, học lại toàn bộ từ đầu sẽ bị quá tải. Hãy ôn theo chiến thuật **80/20 Nước rút**:\n\n"
            "1. **Ngày 1–2 (Gỡ lỗ hổng nhanh nhất):** Giải quyết sạch **Sổ tay câu sai** — sửa lỗi cũ giúp tăng điểm nhanh gấp đôi học kiến thức quá mới.\n"
            "2. **Ngày 3–5 (Luyện đề bấm giờ thật):** Mỗi ngày 1 đề chuẩn 2025 bấm đúng thời gian, chấm ngay và ghi thẻ SM-2 cho mọi câu nhầm.\n"
            "3. **Ngày 6–7 (Khóa công thức & Giữ sức):** Chỉ ôn thẻ SM-2 đến hạn và đọc lại bảng tóm tắt; ngủ đủ giấc trước ngày thi để não truy xuất kiến thức mượt nhất."
        ),
        "followup_prompt": "Bạn muốn Pando tạo ngay **Kế hoạch Ôn thi 3 ngày hoặc 7 ngày** tự động lưu thành checklist trong tab Kế hoạch không?",
    },
    {
        "id": "stem_mistake_review_method",
        "domain": "STEM_METHOD",
        "sub_track": "mistakes",
        "title": "Cách dùng Sổ tay Câu sai để không bao giờ lặp lại lỗi cũ",
        "queries": [
            "cách học từ sổ tay câu sai để không lặp lại lỗi cũ nữa",
            "tại sao mình cứ hay sai đi sai lại cùng một dạng bài",
            "phương pháp phân loại và sửa lỗi sai sau khi làm đề",
        ],
        "keywords": ["so tay cau sai", "sai di sai lai", "lap lai loi", "phan loai loi"],
        "body_md": (
            "Rất nhiều học sinh chỉ xem đáp án đúng rồi lướt qua — đó là lý do câu sai lặp lại ở đề sau. Hãy gắn nhãn mỗi câu sai vào **1 trong 3 nhóm**:\n\n"
            "- **Nhóm A — Sai do đọc lướt / đổi đơn vị:** Ghi 1 dòng cảnh báo ngắn (VD: *luôn đổi cm → m trước*).\n"
            "- **Nhóm B — Quên công thức / điều kiện:** Đẩy ngay thành **thẻ ôn SM-2** để ôn lặp ngắt quãng.\n"
            "- **Nhóm C — Hổng bản chất:** Mở lại đúng bài học 5E gắn với câu sai đó, xem lại ví dụ gốc rồi tự giải lại từ đầu sau 48 giờ."
        ),
        "followup_prompt": "Bạn muốn mở thẳng **Sổ tay câu sai** để gỡ dứt điểm 3 câu đầu tiên ngay bây giờ không?",
    },
    {
        "id": "stem_tt22_grade_strategy",
        "domain": "STEM_METHOD",
        "sub_track": "tt22",
        "title": "Chiến thuật tối ưu Điểm Trung bình Học kỳ theo Thông tư 22",
        "queries": [
            "cách tính điểm trung bình học kỳ thông tư 22 và chiến thuật lên loại tốt",
            "làm sao nâng điểm tổng kết cuối kỳ lên loại khá và tốt",
        ],
        "keywords": ["thong tu 22", "tt22", "dtb", "loai tot", "diem tong ket", "he so"],
        "body_md": (
            "Theo **Thông tư 22**, điểm trung bình môn học kỳ được tính theo công thức trọng số:\n"
            "$$ĐTB_{mhk} = \\frac{\\sum TX + 2\\sum GK + 3\\sum CK}{n_{TX} + 2n_{GK} + 3n_{CK}}$$\n\n"
            "- **Điểm Cuối kỳ (`CK ×3`) và Giữa kỳ (`GK ×2`)** có sức nặng rất lớn — chỉ cần cải thiện **+1.5 điểm CK** có thể kéo ĐTB cả kỳ tăng tới **0.5–0.6 điểm**.\n"
            "- **Giữ chắc cột Thường xuyên (`TX ×1`):** Hoàn thành đều các nhiệm vụ lớp học và đề luyện ngắn để tạo đệm điểm an toàn trước kỳ thi chính."
        ),
        "followup_prompt": "Bạn muốn Pando lập ngay **Kế hoạch tăng tốc 7 ngày** ưu tiên môn đang kéo giảm điểm của bạn không?",
    },
    {
        "id": "stem_procrastination_microstep",
        "domain": "STEM_METHOD",
        "sub_track": "focus",
        "title": "Phá vỡ sự trì hoãn bằng Quy tắc 2 phút & Phiên ngắn 15 phút",
        "queries": [
            "mình hay trì hoãn không chịu ngồi vào bàn học thì sửa sao",
            "bị ngợp bài tập quá không biết bắt đầu từ việc nào",
            "làm sao lấy lại nhịp tập trung sau thời gian bỏ bê học tập",
        ],
        "keywords": ["tri hoan", "khong chiu ngoi", "bi ngop", "lay lai nhip", "quy tac 2 phut"],
        "body_md": (
            "Trì hoãn không phải do bạn lười — mà vì não thấy nhiệm vụ *quá lớn và mơ hồ* nên sinh phản xạ né tránh.\n\n"
            "**Cách đánh lừa não để bắt đầu ngay trong 2 phút:**\n"
            "1. **Chia nhỏ đến mức không thể từ chối:** Đừng đặt mục tiêu *\"học hết chương Lý\"* — hãy đặt *\"mở đúng 1 bài và ôn 3 thẻ SM-2 trong 15 phút\"*.\n"
            "2. **Bật Phòng Tập trung Pomodoro 15/3:** Bật tiếng mưa nhẹ, cất điện thoại ra xa tầm tay và hoàn thành đúng 1 phiên ngắn.\n"
            "3. **Ghi nhận ngay chiến thắng nhỏ:** Xong 15 phút là đà tập trung tự bật lên, bạn sẽ dễ dàng học tiếp mà không còn cảm giác nặng nề."
        ),
        "followup_prompt": "Bạn muốn bấm mở ngay **1 phiên Pomodoro ngắn 15 phút** cùng Pando ngay bây giờ không?",
    },
)


def _norm_kb_text(text: str) -> str:
    """Biểu diễn kép có dấu + không dấu sau chuẩn hóa văn nói VN."""
    s = normalize_vietnamese_slang(text or "").lower()
    s = s.replace("c++", " cpp ").replace("c#", " csharp ").replace("sm-2", " sm2 ")
    s = re.sub(r"[^\w\sÀ-ỹ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    plain = strip_vietnamese_accents(s)
    return f"{s} {plain}" if plain != s else s


_KB_LOCK = threading.Lock()
_KB_INDEX: dict[str, Any] = {
    "ready": False,
    "vectorizer": None,
    "matrix": None,
    "scenarios": COACHING_SCENARIOS,
}


def _ensure_kb_index() -> None:
    with _KB_LOCK:
        if _KB_INDEX["ready"]:
            return
        docs: list[str] = []
        for sc in COACHING_SCENARIOS:
            joined = " . ".join(
                [sc["title"]]
                + list(sc.get("queries") or [])
                + list(sc.get("keywords") or [])
            )
            docs.append(_norm_kb_text(joined))

        vec = FeatureUnion(
            transformer_list=[
                (
                    "word_tfidf",
                    TfidfVectorizer(
                        analyzer="word",
                        ngram_range=(1, 3),
                        min_df=1,
                        sublinear_tf=True,
                    ),
                ),
                (
                    "char_tfidf",
                    TfidfVectorizer(
                        analyzer="char_wb",
                        ngram_range=(3, 5),
                        min_df=1,
                        sublinear_tf=True,
                    ),
                ),
            ],
            transformer_weights={"word_tfidf": 1.35, "char_tfidf": 0.90},
        )
        mat = vec.fit_transform(docs)
        # Chuẩn hóa L2 từng hàng để tích vô hướng là Cosine Similarity chuẩn [0, 1]
        norms = np.asarray(np.sqrt(mat.multiply(mat).sum(axis=1))).ravel()
        norms[norms == 0] = 1.0
        _KB_INDEX["vectorizer"] = vec
        _KB_INDEX["matrix"] = mat
        _KB_INDEX["row_norms"] = norms
        _KB_INDEX["ready"] = True


def get_scenario_count() -> int:
    return len(COACHING_SCENARIOS)


def get_scenario_by_id(scenario_id: str) -> Optional[dict[str, Any]]:
    for sc in COACHING_SCENARIOS:
        if sc["id"] == scenario_id:
            return sc
    return None


def match_coaching_scenario(
    normalized_msg: str,
    domain: Optional[str] = None,
    min_score: float = 0.24,
) -> Optional[dict[str, Any]]:
    """
    Khớp ngữ nghĩa câu hỏi đã chuẩn hóa vào Kho 48 Kịch bản Tư vấn.

    Tham số `domain`:
      - "CODING" hoặc "CODING_ONLY" -> chỉ tìm trong kịch bản miền CODING
      - "ENGLISH" hoặc "ENGLISH_ONLY" -> chỉ tìm trong kịch bản miền ENGLISH
      - "BOTH" -> ưu tiên kịch bản miền BOTH
      - "STEM_METHOD" -> chỉ tìm trong kịch bản miền STEM_METHOD
      - None -> tìm trên toàn bộ 48 kịch bản
    """
    if not normalized_msg or not normalized_msg.strip():
        return None
    _ensure_kb_index()

    domain_norm: Optional[str] = None
    if domain:
        d_up = domain.upper().strip()
        if d_up in ("CODING", "CODING_ONLY"):
            domain_norm = "CODING"
        elif d_up in ("ENGLISH", "ENGLISH_ONLY"):
            domain_norm = "ENGLISH"
        elif d_up == "BOTH":
            domain_norm = "BOTH"
        elif d_up == "STEM_METHOD":
            domain_norm = "STEM_METHOD"

    q_norm = _norm_kb_text(normalized_msg)
    q_plain = strip_vietnamese_accents(normalize_vietnamese_slang(normalized_msg).lower())
    vec: FeatureUnion = _KB_INDEX["vectorizer"]
    mat = _KB_INDEX["matrix"]
    row_norms: np.ndarray = _KB_INDEX["row_norms"]

    q_vec = vec.transform([q_norm])
    q_norm_val = float(np.sqrt(q_vec.multiply(q_vec).sum()))
    if q_norm_val == 0.0:
        return None

    dots = np.asarray((mat @ q_vec.T).toarray()).ravel()
    cos_scores = dots / (row_norms * q_norm_val)

    best_idx = -1
    best_score = -1.0
    best_cos = 0.0

    for idx, sc in enumerate(COACHING_SCENARIOS):
        if domain_norm and sc["domain"] != domain_norm:
            continue
        cos_val = float(cos_scores[idx])
        kw_hits = sum(1 for kw in sc.get("keywords") or () if kw in q_plain)
        # Cộng nhẹ điểm khớp từ khóa trọng tâm giúp tách cực sắc các ý hỏi phụ gần nhau
        boosted = min(0.99, cos_val + min(0.28, kw_hits * 0.11))
        if boosted > best_score:
            best_score = boosted
            best_cos = cos_val
            best_idx = idx

    if best_idx < 0 or best_score < min_score:
        return None

    chosen = COACHING_SCENARIOS[best_idx]
    return {
        "scenario": chosen,
        "scenario_id": chosen["id"],
        "domain": chosen["domain"],
        "sub_track": chosen.get("sub_track"),
        "score": round(best_score, 4),
        "cosine_score": round(best_cos, 4),
    }
