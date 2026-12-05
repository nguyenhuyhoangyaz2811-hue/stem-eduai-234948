"""
Kho học liệu English Studio V6.1 — Phần 1: Tiếng Anh Phổ thông Lớp 1 đến Lớp 6 (6 bài, 18 bài tập).
Bám sát khung GDPT 2018 (Global Success / i-Learn Smart World / Friends Global) & chuẩn CEFR Pre-A1 -> A1+.
"""

from __future__ import annotations

K12_LESSONS_PART_A = [
    # =========================================================================
    # LỚP 1 (Pre-A1): Chào hỏi, Tên & Số đếm 1-10
    # =========================================================================
    {
        "track_slug": "k12",
        "slug": "en-k12-grade-01-greetings",
        "level_code": "GRADE_1",
        "grade_number": 1,
        "cert_code": None,
        "cefr_level": "Pre-A1",
        "order_index": 1,
        "title": "Lớp 1: Chào hỏi, Giới thiệu tên & Số đếm 1–10",
        "duration_min": 12,
        "summary": "Làm quen câu chào Hello/Hi, giới thiệu tên bằng I'm... và đếm số từ 1 đến 10.",
        "vocab": [
            {"word": "hello", "pos": "excl", "ipa": "/həˈloʊ/", "meaning": "xin chào", "example_en": "Hello! I'm Minh.", "example_vi": "Xin chào! Mình là Minh."},
            {"word": "name", "pos": "n", "ipa": "/neɪm/", "meaning": "tên", "example_en": "My name is Lan.", "example_vi": "Tên mình là Lan."},
            {"word": "five", "pos": "num", "ipa": "/faɪv/", "meaning": "số năm (5)", "example_en": "I have five books.", "example_vi": "Mình có năm quyển sách."},
            {"word": "goodbye", "pos": "excl", "ipa": "/ˌɡʊdˈbaɪ/", "meaning": "tạm biệt", "example_en": "Goodbye, teacher!", "example_vi": "Em chào tạm biệt cô ạ!"},
        ],
        "grammar_md": (
            "### Cách chào hỏi và nói tên đơn giản nhất\n"
            "- Khi gặp bạn mới, ta nói **`Hello!`** hoặc **`Hi!`**.\n"
            "- Để giới thiệu tên mình, dùng mẫu **`I'm + [Tên]`** (viết tắt của `I am`).\n"
            "- Khi tạm biệt, nói **`Goodbye!`** hoặc **`Bye!`**."
        ),
        "formula": [
            {"label": "Chủ ngữ", "value": "I", "tone": "primary"},
            {"label": "Động từ to be", "value": "am ('m)", "tone": "accent"},
            {"label": "Tên của em", "value": "Minh / Lan", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Minh", "en": "Hello! I'm Minh.", "vi": "Xin chào! Mình là Minh."},
            {"speaker": "Lan", "en": "Hi, Minh! My name is Lan.", "vi": "Chào Minh! Tên mình là Lan."},
            {"speaker": "Minh", "en": "Nice to meet you, Lan!", "vi": "Rất vui được gặp bạn, Lan!"},
            {"speaker": "Lan", "en": "Goodbye! See you tomorrow.", "vi": "Tạm biệt! Hẹn gặp lại ngày mai."},
        ],
        "common_mistakes": [
            {"wrong": "I Minh.", "right": "I'm Minh. (hoặc I am Minh.)", "reason": "Câu tiếng Anh bắt buộc phải có động từ `am` nối giữa `I` và tên."},
            {"wrong": "My name Minh.", "right": "My name is Minh.", "reason": "Sau `My name` cần động từ `is` nghĩa là 'là'."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Chọn câu giới thiệu tên **đúng ngữ pháp** khi em tên là Nam:",
                "audio_text": "",
                "options": ["I Nam.", "I'm Nam.", "My Nam is.", "Hello is Nam."],
                "expected_answers": ["I'm Nam."],
                "hint_text": "Dùng mẫu `I'm + Tên` (viết tắt của `I am`).",
                "why_correct": "`I'm Nam.` là dạng rút gọn chuẩn của `I am Nam.`, có đầy đủ chủ ngữ `I` và động từ `am`.",
                "grammar_tip": "Nhớ luôn đi kèm `am` sau `I` khi giới thiệu tên hoặc tuổi.",
            },
            {
                "order_index": 2,
                "exercise_type": "SENTENCE_ORDER",
                "prompt_text": "Sắp xếp các từ sau thành câu giới thiệu tên hoàn chỉnh:",
                "audio_text": "",
                "options": ["is", "My", "Lan", "name"],
                "expected_answers": ["My name is Lan", "My name is Lan."],
                "hint_text": "Bắt đầu bằng `My name` (Tên của mình).",
                "why_correct": "Trật tự câu chuẩn là `My name` (Chủ ngữ) + `is` (Động từ) + `Lan` (Tên).",
                "grammar_tip": "`My + danh từ` luôn đứng trước `is`.",
            },
            {
                "order_index": 3,
                "exercise_type": "LISTEN_PICK",
                "prompt_text": "Bấm nút nghe và chọn đúng câu em vừa nghe thấy:",
                "audio_text": "Hello! My name is Hoa. I have five pencils.",
                "options": [
                    "Hello! My name is Hoa. I have five pencils.",
                    "Goodbye! My name is Hoa. I have ten books.",
                    "Hello! My name is Nam. I have five pens.",
                    "Hi! My name is Hoa. I have two rulers.",
                ],
                "expected_answers": ["Hello! My name is Hoa. I have five pencils."],
                "hint_text": "Chú ý tên `Hoa` và con số `five` (5) trong đoạn nghe.",
                "why_correct": "Âm thanh đọc rõ từ chào `Hello`, tên `Hoa` và cụm `five pencils` (5 cây bút chì).",
                "grammar_tip": "Luyện bắt từ khóa (tên riêng + số đếm) khi nghe câu ngắn.",
            },
        ],
    },
    # =========================================================================
    # LỚP 2 (Pre-A1): Đồ dùng học tập & Màu sắc
    # =========================================================================
    {
        "track_slug": "k12",
        "slug": "en-k12-grade-02-school-colors",
        "level_code": "GRADE_2",
        "grade_number": 2,
        "cert_code": None,
        "cefr_level": "Pre-A1",
        "order_index": 2,
        "title": "Lớp 2: Đồ dùng học tập & Màu sắc (This is my...)",
        "duration_min": 14,
        "summary": "Gọi tên đồ dùng học tập, màu sắc cơ bản và giới thiệu đồ vật ở gần bằng This is my...",
        "vocab": [
            {"word": "pencil", "pos": "n", "ipa": "/ˈpensl/", "meaning": "bút chì", "example_en": "This is my yellow pencil.", "example_vi": "Đây là bút chì màu vàng của mình."},
            {"word": "ruler", "pos": "n", "ipa": "/ˈruːlər/", "meaning": "thước kẻ", "example_en": "It is a blue ruler.", "example_vi": "Nó là một cây thước kẻ màu xanh dương."},
            {"word": "notebook", "pos": "n", "ipa": "/ˈnoʊtbʊk/", "meaning": "quyển vở", "example_en": "My notebook is green.", "example_vi": "Quyển vở của mình màu xanh lá."},
            {"word": "schoolbag", "pos": "n", "ipa": "/ˈskuːlbæɡ/", "meaning": "cặp đi học", "example_en": "This is my red schoolbag.", "example_vi": "Đây là chiếc cặp màu đỏ của mình."},
        ],
        "grammar_md": (
            "### 1. Giới thiệu đồ vật ở gần: `This is my + [đồ vật]`\n"
            "- Dùng **`This is`** cho **1 đồ vật** ở ngay cạnh mình.\n"
            "### 2. Vị trí của màu sắc (Tính từ đứng TRƯỚC danh từ)\n"
            "- Tiếng Việt nói *bút chì vàng*, nhưng Tiếng Anh luôn đặt màu sắc trước: **`a yellow pencil`**."
        ),
        "formula": [
            {"label": "Chỉ định gần", "value": "This is", "tone": "primary"},
            {"label": "Sở hữu / Mạo từ", "value": "my / a", "tone": "accent"},
            {"label": "Màu sắc + Đồ vật", "value": "blue ruler", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "An", "en": "What is this?", "vi": "Đây là cái gì thế?"},
            {"speaker": "Bình", "en": "This is my new schoolbag.", "vi": "Đây là chiếc cặp mới của mình."},
            {"speaker": "An", "en": "What color is your ruler?", "vi": "Thước kẻ của bạn màu gì?"},
            {"speaker": "Bình", "en": "It is blue.", "vi": "Nó màu xanh dương."},
        ],
        "common_mistakes": [
            {"wrong": "This is a pencil red.", "right": "This is a red pencil.", "reason": "Trong Tiếng Anh, tính từ màu sắc (`red`) phải đứng **trước** danh từ (`pencil`)."},
            {"wrong": "This are my book.", "right": "This is my book.", "reason": "`This` luôn đi với động từ số ít `is`, không dùng `are`."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Điền 1 từ còn thiếu để nói 'Đây là quyển vở của mình': `___ is my notebook.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["This"],
                "hint_text": "Từ chỉ định 1 đồ vật ở gần bắt đầu bằng chữ `Th...`.",
                "why_correct": "`This` dùng để chỉ 1 vật ở gần và đi kèm động từ `is`.",
                "grammar_tip": "`This is` = Đây là (1 vật gần); `That is` = Kia là (1 vật xa).",
            },
            {
                "order_index": 2,
                "exercise_type": "SENTENCE_ORDER",
                "prompt_text": "Ghép các từ thành câu: 'Nó là một cây thước màu xanh dương'",
                "audio_text": "",
                "options": ["ruler", "is", "blue", "a", "It"],
                "expected_answers": ["It is a blue ruler", "It is a blue ruler."],
                "hint_text": "Nhớ đặt màu `blue` đứng trước đồ vật `ruler`.",
                "why_correct": "Cụm danh từ chuẩn Tiếng Anh là `a + [màu sắc] + [đồ vật]` → `a blue ruler`.",
                "grammar_tip": "Luôn đảo ngược thứ tự 'danh từ + màu' của Tiếng Việt sang 'màu + danh từ'.",
            },
            {
                "order_index": 3,
                "exercise_type": "LISTEN_PICK",
                "prompt_text": "Nghe và chọn đúng màu sắc chiếc cặp được nhắc tới:",
                "audio_text": "This is my red schoolbag and my green notebook.",
                "options": ["Màu đỏ (red)", "Màu xanh lá (green)", "Màu vàng (yellow)", "Màu xanh dương (blue)"],
                "expected_answers": ["Màu đỏ (red)"],
                "hint_text": "Nghe từ đứng ngay trước chữ `schoolbag`.",
                "why_correct": "Câu đọc rõ `red schoolbag` (cặp màu đỏ), còn `green` là màu của `notebook` (quyển vở).",
                "grammar_tip": "Chú ý cặp [màu + đồ vật] đi liền nhau để không nhầm sang đồ vật thứ hai.",
            },
        ],
    },
    # =========================================================================
    # LỚP 3 (A1): Gia đình & Sở thích hằng ngày
    # =========================================================================
    {
        "track_slug": "k12",
        "slug": "en-k12-grade-03-family-hobbies",
        "level_code": "GRADE_3",
        "grade_number": 3,
        "cert_code": None,
        "cefr_level": "A1",
        "order_index": 3,
        "title": "Lớp 3: Gia đình & Hoạt động yêu thích (I like + V-ing)",
        "duration_min": 15,
        "summary": "Giới thiệu thành viên gia đình bằng Who is this? và nói sở thích với I like + V-ing.",
        "vocab": [
            {"word": "mother", "pos": "n", "ipa": "/ˈmʌðər/", "meaning": "mẹ", "example_en": "This is my mother.", "example_vi": "Đây là mẹ của mình."},
            {"word": "brother", "pos": "n", "ipa": "/ˈbrʌðər/", "meaning": "anh / em trai", "example_en": "My brother is ten years old.", "example_vi": "Anh trai mình 10 tuổi."},
            {"word": "drawing", "pos": "n", "ipa": "/ˈdrɔːɪŋ/", "meaning": "việc vẽ tranh", "example_en": "I like drawing robots.", "example_vi": "Mình thích vẽ rô-bốt."},
            {"word": "swimming", "pos": "n", "ipa": "/ˈswɪmɪŋ/", "meaning": "bơi lội", "example_en": "We like swimming on Sunday.", "example_vi": "Chúng mình thích bơi vào Chủ nhật."},
        ],
        "grammar_md": (
            "### 1. Hỏi về thành viên gia đình: `Who is this?`\n"
            "- Trả lời: **`That is my father / mother / sister.`**\n"
            "### 2. Nói về sở thích: `I like + V-ing`\n"
            "- Sau `like` khi nói thích một hoạt động, ta thêm đuôi **`-ing`** vào động từ: `read → reading`, `draw → drawing`."
        ),
        "formula": [
            {"label": "Chủ ngữ", "value": "I / We / They", "tone": "primary"},
            {"label": "Động từ thích", "value": "like", "tone": "accent"},
            {"label": "Hoạt động", "value": "V-ing (reading, drawing)", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Mai", "en": "Who is this in the photo?", "vi": "Ai đây trong bức ảnh thế?"},
            {"speaker": "Khôi", "en": "That is my brother. He is nine.", "vi": "Đó là anh trai mình. Anh ấy 9 tuổi."},
            {"speaker": "Mai", "en": "What is your hobby?", "vi": "Sở thích của bạn là gì?"},
            {"speaker": "Khôi", "en": "I like reading science books.", "vi": "Mình thích đọc sách khoa học."},
        ],
        "common_mistakes": [
            {"wrong": "I like read books.", "right": "I like reading books.", "reason": "Không đặt 2 động từ nguyên mẫu liền nhau; sau `like` dùng `V-ing` (hoặc `to V`)."},
            {"wrong": "She like singing.", "right": "She likes singing.", "reason": "Với chủ ngữ số ít `He / She`, động từ `like` phải thêm `-s` thành `likes`."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Chọn đáp án đúng để hoàn thành câu: `I like ___ comic books.`",
                "audio_text": "",
                "options": ["read", "reading", "reads", "am reading"],
                "expected_answers": ["reading"],
                "hint_text": "Sau `like` diễn tả sở thích, động từ thêm đuôi `-ing`.",
                "why_correct": "Cấu trúc nói sở thích là `like + V-ing`, nên `read` đổi thành `reading`.",
                "grammar_tip": "`like / love / enjoy + V-ing` dùng cho mọi hoạt động yêu thích.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Điền từ để hỏi 'Ai' vào chỗ trống: `___ is that? — That is my sister.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["Who"],
                "hint_text": "Từ để hỏi người trong Tiếng Anh gồm 3 chữ cái: `W...`.",
                "why_correct": "`Who` dùng để hỏi về người (Ai?), khác với `What` dùng để hỏi đồ vật.",
                "grammar_tip": "`Who` = Ai • `What` = Cái gì • `Where` = Ở đâu.",
            },
            {
                "order_index": 3,
                "exercise_type": "SENTENCE_ORDER",
                "prompt_text": "Sắp xếp các từ thành câu hoàn chỉnh: 'Mình thích vẽ tranh'",
                "audio_text": "",
                "options": ["pictures", "I", "drawing", "like"],
                "expected_answers": ["I like drawing pictures", "I like drawing pictures."],
                "hint_text": "Theo đúng khung `Chủ ngữ + like + V-ing + tân ngữ`.",
                "why_correct": "`I` + `like` + `drawing` + `pictures` tuân thủ đúng trật tự S + V + O.",
                "grammar_tip": "Luôn đặt tân ngữ (`pictures`) ngay sau hoạt động `drawing`.",
            },
        ],
    },
    # =========================================================================
    # LỚP 4 (A1): Thời gian & Thứ trong tuần
    # =========================================================================
    {
        "track_slug": "k12",
        "slug": "en-k12-grade-04-time-days",
        "level_code": "GRADE_4",
        "grade_number": 4,
        "cert_code": None,
        "cefr_level": "A1",
        "order_index": 4,
        "title": "Lớp 4: Giờ giấc, Thứ trong tuần & Lịch sinh hoạt hằng ngày",
        "duration_min": 15,
        "summary": "Hỏi và nói giờ bằng What time do you...?, dùng chuẩn giới từ at (giờ) và on (thứ).",
        "vocab": [
            {"word": "get up", "pos": "phr", "ipa": "/ɡet ʌp/", "meaning": "thức dậy", "example_en": "I get up at six o'clock.", "example_vi": "Mình thức dậy lúc 6 giờ đúng."},
            {"word": "Monday", "pos": "n", "ipa": "/ˈmʌndeɪ/", "meaning": "Thứ Hai", "example_en": "I have Math on Monday.", "example_vi": "Mình có môn Toán vào Thứ Hai."},
            {"word": "breakfast", "pos": "n", "ipa": "/ˈbrekfəst/", "meaning": "bữa sáng", "example_en": "She has breakfast at 6:30.", "example_vi": "Cô ấy ăn sáng lúc 6 giờ 30."},
            {"word": "homework", "pos": "n", "ipa": "/ˈhoʊmwɜːrk/", "meaning": "bài tập về nhà", "example_en": "I do my homework in the evening.", "example_vi": "Mình làm bài tập về nhà vào buổi tối."},
        ],
        "grammar_md": (
            "### Bộ 3 giới từ thời gian `AT – ON – IN` cực dễ nhớ\n"
            "- **`at`** + giờ cụ thể (`at 6:30`, `at noon`).\n"
            "- **`on`** + thứ / ngày (`on Monday`, `on Sunday`).\n"
            "- **`in`** + buổi trong ngày / tháng / năm (`in the morning`, `in May`)."
        ),
        "formula": [
            {"label": "Hỏi giờ", "value": "What time do you", "tone": "primary"},
            {"label": "Động từ", "value": "get up / go to school", "tone": "accent"},
            {"label": "Trả lời", "value": "at 6:30 / on Monday", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Tâm", "en": "What time do you get up?", "vi": "Bạn thức dậy lúc mấy giờ?"},
            {"speaker": "Vy", "en": "I get up at six fifteen.", "vi": "Mình thức dậy lúc 6 giờ 15."},
            {"speaker": "Tâm", "en": "When do you have English?", "vi": "Khi nào bạn có tiết Tiếng Anh?"},
            {"speaker": "Vy", "en": "I have English on Tuesday and Friday.", "vi": "Mình có Tiếng Anh vào Thứ Ba và Thứ Sáu."},
        ],
        "common_mistakes": [
            {"wrong": "I go to school in Monday.", "right": "I go to school on Monday.", "reason": "Trước các thứ trong tuần luôn dùng giới từ `on`, không dùng `in`."},
            {"wrong": "I get up on 6 o'clock.", "right": "I get up at 6 o'clock.", "reason": "Trước giờ cụ thể luôn dùng `at`."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Chọn giới từ đúng: `I go to school ___ 7 o'clock.`",
                "audio_text": "",
                "options": ["in", "on", "at", "to"],
                "expected_answers": ["at"],
                "hint_text": "Quy tắc AT – ON – IN: đi trước giờ cụ thể dùng giới từ nào?",
                "why_correct": "`at` luôn đứng trước mốc giờ cụ thể (`at 7 o'clock`, `at 6:30`).",
                "grammar_tip": "Ghi nhớ kim tự tháp ngược: `at` (giờ nhỏ nhất) → `on` (ngày/thứ) → `in` (tháng/năm).",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Điền giới từ đúng trước thứ trong tuần: `We play football ___ Sunday.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["on"],
                "hint_text": "Trước tên 7 ngày trong tuần (`Monday..Sunday`) luôn dùng cùng một giới từ 2 chữ cái.",
                "why_correct": "Trước thứ trong tuần luôn dùng `on` → `on Sunday`.",
                "grammar_tip": "Tên các thứ trong tuần luôn viết hoa chữ cái đầu (`Sunday`, `Monday`).",
            },
            {
                "order_index": 3,
                "exercise_type": "LISTEN_PICK",
                "prompt_text": "Nghe câu trả lời và chọn đúng giờ bạn Vy ăn sáng:",
                "audio_text": "I get up at six o'clock and I have breakfast at six thirty.",
                "options": ["6:00", "6:30", "7:00", "7:30"],
                "expected_answers": ["6:30"],
                "hint_text": "Chú ý phân biệt giờ `get up` (thức dậy) và giờ `have breakfast` (ăn sáng).",
                "why_correct": "Đoạn nghe nêu rõ `have breakfast at six thirty` (6 giờ 30).",
                "grammar_tip": "Luôn đọc kỹ đề hỏi hoạt động nào để không bị đánh lừa bởi mốc giờ đầu tiên.",
            },
        ],
    },
    # =========================================================================
    # LỚP 5 (A1): Kế hoạch tương lai (be going to) & Sức khỏe
    # =========================================================================
    {
        "track_slug": "k12",
        "slug": "en-k12-grade-05-weekend-plans",
        "level_code": "GRADE_5",
        "grade_number": 5,
        "cert_code": None,
        "cefr_level": "A1",
        "order_index": 5,
        "title": "Lớp 5: Quê hương, Sức khỏe & Kế hoạch cuối tuần (be going to)",
        "duration_min": 16,
        "summary": "Diễn tả dự định đã lên kế hoạch bằng be going to + V và khuyên giữ gìn sức khỏe với should.",
        "vocab": [
            {"word": "visit", "pos": "v", "ipa": "/ˈvɪzɪt/", "meaning": "thăm", "example_en": "I am going to visit my grandparents.", "example_vi": "Mình dự định đi thăm ông bà."},
            {"word": "countryside", "pos": "n", "ipa": "/ˈkʌntrisaɪd/", "meaning": "vùng quê", "example_en": "My hometown is in the countryside.", "example_vi": "Quê mình ở vùng nông thôn."},
            {"word": "headache", "pos": "n", "ipa": "/ˈhedeɪk/", "meaning": "đau đầu", "example_en": "He has a headache today.", "example_vi": "Hôm nay cậu ấy bị đau đầu."},
            {"word": "should", "pos": "modal", "ipa": "/ʃʊd/", "meaning": "nên (lời khuyên)", "example_en": "You should drink warm water.", "example_vi": "Bạn nên uống nước ấm."},
        ],
        "grammar_md": (
            "### 1. Kế hoạch tương lai gần: `S + am/is/are + going to + V (nguyên mẫu)`\n"
            "Dùng khi bạn **đã có dự định từ trước** (cuối tuần này, kỳ nghỉ hè tới).\n\n"
            "### 2. Đưa lời khuyên sức khỏe: `You should / shouldn't + V (nguyên mẫu)`\n"
            "Động từ ngay sau `should` luôn giữ nguyên dạng, không thêm `-s` hay `-ing`."
        ),
        "formula": [
            {"label": "Chủ ngữ + to be", "value": "I am / She is / We are", "tone": "primary"},
            {"label": "Dự định", "value": "going to", "tone": "accent"},
            {"label": "Động từ gốc", "value": "visit / explore (V0)", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Huy", "en": "What are you going to do this weekend?", "vi": "Cuối tuần này bạn dự định làm gì?"},
            {"speaker": "Nhi", "en": "I'm going to visit my grandparents in Can Tho.", "vi": "Mình sẽ về thăm ông bà ở Cần Thơ."},
            {"speaker": "Huy", "en": "That sounds great! Remember to bring a hat.", "vi": "Nghe thích quá! Nhớ mang theo mũ nhé."},
        ],
        "common_mistakes": [
            {"wrong": "I going to visit Da Nang.", "right": "I am going to visit Da Nang.", "reason": "Thiếu động từ `to be` (`am/is/are`) trước `going to`."},
            {"wrong": "You should to take a rest.", "right": "You should take a rest.", "reason": "Sau động từ khuyết thiếu `should` không dùng `to`."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "MCQ",
                "prompt_text": "Chọn câu đúng diễn tả dự định cuối tuần của nhóm bạn:",
                "audio_text": "",
                "options": [
                    "We going to camp by the river.",
                    "We are going to camp by the river.",
                    "We is going to camping by the river.",
                    "We are go to camp by the river.",
                ],
                "expected_answers": ["We are going to camp by the river."],
                "hint_text": "`We` đi với `are`, sau `going to` là động từ nguyên mẫu `camp`.",
                "why_correct": "Đúng trọn công thức `We + are + going to + V0 (camp)`.",
                "grammar_tip": "Kiểm tra đủ 3 mắt xích: `am/is/are` + `going to` + `V nguyên mẫu`.",
            },
            {
                "order_index": 2,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Hoàn thiện lời khuyên sức khỏe: `You have a toothache. You ___ see a dentist.`",
                "audio_text": "",
                "options": [],
                "expected_answers": ["should"],
                "hint_text": "Động từ khuyết thiếu mang nghĩa 'nên'.",
                "why_correct": "`should + V0` là mẫu câu chuẩn để khuyên ai đó nên làm gì.",
                "grammar_tip": "Phủ định lời khuyên là `shouldn't` (không nên), ví dụ `You shouldn't eat too many sweets.`",
            },
            {
                "order_index": 3,
                "exercise_type": "SENTENCE_ORDER",
                "prompt_text": "Sắp xếp thành câu: 'Cô ấy dự định thăm bảo tàng khoa học'",
                "audio_text": "",
                "options": ["to", "She", "visit", "is", "going", "the", "museum"],
                "expected_answers": ["She is going to visit the museum", "She is going to visit the museum."],
                "hint_text": "Cụm cốt lõi là `She is going to visit...`.",
                "why_correct": "Đúng trật tự `She` + `is` + `going to` + `visit` + `the museum`.",
                "grammar_tip": "Nhớ `going to` luôn dính liền nhau và đứng trước động từ chính.",
            },
        ],
    },
    # =========================================================================
    # LỚP 6 (A1+): Trường học mới & Thì Hiện tại đơn (Present Simple)
    # =========================================================================
    {
        "track_slug": "k12",
        "slug": "en-k12-grade-06-present-simple",
        "level_code": "GRADE_6",
        "grade_number": 6,
        "cert_code": None,
        "cefr_level": "A1+",
        "order_index": 6,
        "title": "Lớp 6: Trường học mới & Thì Hiện tại đơn (Present Simple)",
        "duration_min": 18,
        "summary": "Nắm chắc chia động từ -s/-es và trợ động từ do/does cho thói quen hằng ngày, sự thật hiển nhiên.",
        "vocab": [
            {"word": "subject", "pos": "n", "ipa": "/ˈsʌbdʒɪkt/", "meaning": "môn học", "example_en": "Science is my favorite subject.", "example_vi": "Khoa học là môn học yêu thích của mình."},
            {"word": "uniform", "pos": "n", "ipa": "/ˈjuːnɪfɔːrm/", "meaning": "đồng phục", "example_en": "Students wear uniforms on Monday.", "example_vi": "Học sinh mặc đồng phục vào Thứ Hai."},
            {"word": "usually", "pos": "adv", "ipa": "/ˈjuːʒuəli/", "meaning": "thường xuyên", "example_en": "He usually walks to school.", "example_vi": "Cậu ấy thường đi bộ tới trường."},
            {"word": "laboratory", "pos": "n", "ipa": "/ˈlæbrətɔːri/", "meaning": "phòng thí nghiệm", "example_en": "We do experiments in the laboratory.", "example_vi": "Chúng mình làm thí nghiệm trong phòng Lab."},
        ],
        "grammar_md": (
            "### Thì Hiện tại đơn với động từ thường\n"
            "- **Khẳng định:** `I/You/We/They + V0` • `He/She/It + V-s/es` (vd: `goes`, `watches`, `studies`).\n"
            "- **Phủ định:** Dùng trợ động từ **`don't`** (`do not`) hoặc **`doesn't`** (`does not`) + **`V0`**.\n"
            "- **Dấu hiệu nhận biết:** `always`, `usually`, `often`, `every day`."
        ),
        "formula": [
            {"label": "Ngôi 3 số ít", "value": "He / She / It", "tone": "primary"},
            {"label": "Khẳng định / Phủ định", "value": "V-s/es  |  doesn't + V0", "tone": "accent"},
            {"label": "Trạng từ", "value": "usually / every day", "tone": "success"},
        ],
        "dialogue": [
            {"speaker": "Khang", "en": "Does your school have a STEM club?", "vi": "Trường bạn có câu lạc bộ STEM không?"},
            {"speaker": "Như", "en": "Yes, it does! We meet every Friday afternoon.", "vi": "Có chứ! Chúng mình sinh hoạt mỗi chiều Thứ Sáu."},
            {"speaker": "Khang", "en": "Do you go to school by bike?", "vi": "Bạn đi học bằng xe đạp à?"},
            {"speaker": "Như", "en": "No, I don't. I usually walk to school.", "vi": "Không, mình thường đi bộ tới trường."},
        ],
        "common_mistakes": [
            {"wrong": "He doesn't likes Math.", "right": "He doesn't like Math.", "reason": "Khi đã mượn `doesn't`, động từ chính phải trở về nguyên mẫu `like` (bỏ `-s`)."},
            {"wrong": "I am go to school every day.", "right": "I go to school every day.", "reason": "Không ghép `am/is/are` trước động từ thường nguyên mẫu ở thì Hiện tại đơn."},
        ],
        "exercises": [
            {
                "order_index": 1,
                "exercise_type": "FILL_BLANK",
                "prompt_text": "Điền dạng phủ định đúng vào chỗ trống: `I ___ go to school on Sunday.` (chấp nhận dạng viết tắt hoặc đầy đủ)",
                "audio_text": "",
                "options": [],
                "expected_answers": ["don't", "do not"],
                "hint_text": "Chủ ngữ `I` mượn trợ động từ `do` thêm `not`.",
                "why_correct": "Với động từ thường `go` và chủ ngữ `I`, câu phủ định ở Hiện tại đơn dùng `don't` (`do not`) + `V0`.",
                "grammar_tip": "`I/You/We/They → don't` • `He/She/It → doesn't`.",
            },
            {
                "order_index": 2,
                "exercise_type": "MCQ",
                "prompt_text": "Chọn đáp án đúng: `She ___ her homework every evening.`",
                "audio_text": "",
                "options": ["do", "does", "doing", "is do"],
                "expected_answers": ["does"],
                "hint_text": "Chủ ngữ `She` là ngôi thứ 3 số ít, dấu hiệu `every evening` là Hiện tại đơn.",
                "why_correct": "Động từ kết thúc bằng `-o` (`do`, `go`) khi đi với `She` thêm `-es` → `does`.",
                "grammar_tip": "Ghi nhớ đuôi thêm `-es`: `o, s, ch, x, sh, z` (Ông Sáu Chạy Xe SH Zỏm).",
            },
            {
                "order_index": 3,
                "exercise_type": "LISTEN_PICK",
                "prompt_text": "Nghe đoạn hội thoại và chọn đúng ngày câu lạc bộ STEM hoạt động:",
                "audio_text": "Our school has a STEM club. We usually meet every Friday afternoon.",
                "options": ["Thứ Hai (Monday)", "Thứ Tư (Wednesday)", "Thứ Sáu (Friday)", "Chủ nhật (Sunday)"],
                "expected_answers": ["Thứ Sáu (Friday)"],
                "hint_text": "Nghe từ đứng ngay sau chữ `every`.",
                "why_correct": "Câu đọc rõ `every Friday afternoon` (mỗi chiều Thứ Sáu).",
                "grammar_tip": "`every + [thứ]` luôn báo hiệu lịch trình lặp lại dùng thì Hiện tại đơn.",
            },
        ],
    },
]
