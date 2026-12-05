"""
Hệ thống quản trị Migration SQLite có phiên bản (schema_migrations) cho STEM-EduAI V3.0.
Bảo đảm:
- Mọi bước nâng cấp cột/bảng/chỉ mục đều idempotent, ghi nhận phiên bản vào bảng schema_migrations.
- Không thay đổi ID các bản ghi gốc (lessons 1..4, quizzes 1..3, questions 1..7) để tương thích ngược 100%.
- Nạp dữ liệu sư phạm 5E (Engage + Inline Concept Check) và Thang tư duy Bloom + Gợi ý Socratic 3 tầng.
"""

from __future__ import annotations

import json
import sqlite3
from typing import Callable, List, Tuple

QUESTION_V2_COLUMNS = [
    (
        "question_type",
        "TEXT NOT NULL DEFAULT 'MCQ' CHECK (question_type IN ('MCQ', 'NUMERIC', 'FILL_BLANK', 'TRUE_FALSE'))",
    ),
    ("expected_answer", "TEXT"),
    ("tolerance", "REAL DEFAULT 0.01 CHECK (tolerance IS NULL OR tolerance >= 0)"),
    ("unit", "TEXT"),
    ("hint", "TEXT"),
]

QUESTION_V3_COLUMNS = [
    (
        "bloom_level",
        "TEXT NOT NULL DEFAULT 'UNDERSTAND' CHECK (bloom_level IN ('REMEMBER', 'UNDERSTAND', 'APPLY', 'ANALYZE'))",
    ),
    ("socratic_hints_json", "TEXT"),
]

LESSON_V3_COLUMNS = [
    ("engage_prompt", "TEXT"),
    ("concept_check_json", "TEXT"),
]

SIM_INTERACTION_V3_COLUMNS = [
    ("hypothesis", "TEXT"),
    ("conclusion", "TEXT"),
]

LESSON_NOTE_V3_COLUMNS = [
    ("key_formulas", "TEXT"),
]

V2_TABLES_DDL = """
CREATE TABLE IF NOT EXISTS lesson_progress (
    progress_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id           INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    lesson_id         INTEGER NOT NULL REFERENCES lessons(lesson_id) ON DELETE CASCADE,
    is_completed      INTEGER NOT NULL DEFAULT 0 CHECK (is_completed IN (0, 1)),
    last_accessed_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    completed_at      DATETIME,
    UNIQUE (user_id, lesson_id)
);

CREATE TABLE IF NOT EXISTS lesson_notes (
    note_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    lesson_id     INTEGER NOT NULL REFERENCES lessons(lesson_id) ON DELETE CASCADE,
    content       TEXT NOT NULL,
    key_formulas  TEXT,
    updated_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, lesson_id)
);

CREATE TABLE IF NOT EXISTS mistake_resolutions (
    resolution_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id        INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    question_id    INTEGER NOT NULL REFERENCES questions(question_id) ON DELETE CASCADE,
    is_mastered    INTEGER NOT NULL DEFAULT 0 CHECK (is_mastered IN (0, 1)),
    resolved_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, question_id)
);

CREATE INDEX IF NOT EXISTS idx_lesson_progress_user ON lesson_progress(user_id, last_accessed_at);
CREATE INDEX IF NOT EXISTS idx_lesson_notes_user ON lesson_notes(user_id, lesson_id);
CREATE INDEX IF NOT EXISTS idx_mistake_res_user ON mistake_resolutions(user_id, is_mastered);
"""

V3_TABLES_AND_INDEXES_DDL = """
CREATE TABLE IF NOT EXISTS error_reflections (
    reflection_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    submission_id   INTEGER NOT NULL REFERENCES quiz_submissions(submission_id) ON DELETE CASCADE,
    question_id     INTEGER NOT NULL REFERENCES questions(question_id) ON DELETE CASCADE,
    error_category  TEXT NOT NULL CHECK (error_category IN ('CONCEPT_GAP', 'FORMULA_ERROR', 'UNIT_CALC_ERROR', 'MISREAD_PROMPT')),
    note            TEXT,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, submission_id, question_id)
);

CREATE TABLE IF NOT EXISTS review_cards (
    card_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id             INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    subject_id          INTEGER REFERENCES stem_subjects(subject_id) ON DELETE SET NULL,
    source_type         TEXT NOT NULL DEFAULT 'FLASHCARD' CHECK (source_type IN ('FLASHCARD', 'MISTAKE')),
    source_question_id  INTEGER REFERENCES questions(question_id) ON DELETE CASCADE,
    front_md            TEXT NOT NULL,
    back_md             TEXT NOT NULL,
    ease_factor         REAL NOT NULL DEFAULT 2.5 CHECK (ease_factor >= 1.3),
    interval_days       INTEGER NOT NULL DEFAULT 0 CHECK (interval_days >= 0),
    repetitions         INTEGER NOT NULL DEFAULT 0 CHECK (repetitions >= 0),
    next_review_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_reviewed_at    DATETIME
);

CREATE INDEX IF NOT EXISTS idx_quiz_submissions_user_quiz ON quiz_submissions(user_id, quiz_id);
CREATE INDEX IF NOT EXISTS idx_sim_interactions_user_sim ON sim_interactions(user_id, sim_id);
CREATE INDEX IF NOT EXISTS idx_ai_recommendations_user_topic ON ai_recommendations(user_id, topic_id);
CREATE INDEX IF NOT EXISTS idx_review_cards_user_due ON review_cards(user_id, next_review_at);
CREATE INDEX IF NOT EXISTS idx_error_reflections_user ON error_reflections(user_id, error_category);
"""

# Dữ liệu 5E (Tình huống Khơi gợi gắn đời sống Việt Nam + Kiểm tra hiểu nhanh) cho 9 bài học GDPT 2018
LESSON_5E_SEED = {
    1: {
        "engage_prompt": (
            "Tại các vườn cây ăn trái vùng Đồng bằng sông Cửu Long, bác nông dân lắp béc tưới xoay "
            "cố định áp lực nước ($v_0$ không đổi). Theo em, cần chỉnh góc nghiêng béc phun bao nhiêu độ "
            "so với mặt đất để tia nước bắn xa nhất phủ đều tán cây?"
        ),
        "concept_check": {
            "question": "Nếu giữ nguyên vận tốc đầu $v_0$ và đổi góc ném từ $30^\\circ$ sang $60^\\circ$ (bỏ qua lực cản không khí), tầm ném xa $L$ sẽ thay đổi thế nào?",
            "options": [
                "Tăng gấp đôi vì góc lớn hơn gấp đôi",
                "Giữ nguyên không đổi vì $\\sin 60^\\circ = \\sin 120^\\circ$",
                "Giảm đi một nửa vì vật bay cao hơn",
            ],
            "correct_index": 1,
            "explanation": "Vì $30^\\circ$ và $60^\\circ$ là hai góc phụ nhau ($30^\\circ + 60^\\circ = 90^\\circ$) nên $\\sin(2\\cdot 30^\\circ) = \\sin(2\\cdot 60^\\circ)$, cho cùng tầm xa $L$.",
        },
    },
    2: {
        "engage_prompt": (
            "Khi nấu nước luộc rau hoặc bảo quản thực phẩm trong tủ lạnh ở $4^\\circ\\text{C}$ thay vì nhiệt độ phòng $34^\\circ\\text{C}$, "
            "tại sao tốc độ ôi thiu giảm đi hàng chục lần dù thành phần hóa học vẫn y hệt?"
        ),
        "concept_check": {
            "question": "Một phản ứng có hệ số nhiệt độ Van't Hoff $\\gamma = 2$. Khi tăng nhiệt độ thêm $20^\\circ\\text{C}$, tốc độ phản ứng thay đổi ra sao?",
            "options": [
                "Tăng $2$ lần",
                "Tăng $4$ lần ($2^2$)",
                "Tăng $20$ lần",
            ],
            "correct_index": 1,
            "explanation": "Áp dụng công thức $\\frac{v_2}{v_1} = \\gamma^{(T_2 - T_1)/10} = 2^{20/10} = 4$ lần.",
        },
    },
    3: {
        "engage_prompt": (
            "Một hệ thống cảnh báo tràn bồn nước thông minh ở hộ gia đình chỉ hú còi khi cảm biến mực nước cao ($A = 1$) "
            "**VÀ** công tắc chế độ tự động đang bật ($B = 1$). Ta cần dùng cổng logic nào để đóng ngắt còi chuẩn xác?"
        ),
        "concept_check": {
            "question": "Trong mạch cộng nửa (Half Adder), khi cộng hai bit $A = 1$ và $B = 1$, cặp giá trị Tổng $S$ và Nhớ $C_{\\text{out}}$ lần lượt là bao nhiêu?",
            "options": [
                "$S = 1,\\; C_{\\text{out}} = 0$",
                "$S = 0,\\; C_{\\text{out}} = 1$",
                "$S = 1,\\; C_{\\text{out}} = 1$",
            ],
            "correct_index": 1,
            "explanation": "Vì $S = A \\oplus B = 1 \\oplus 1 = 0$ và $C_{\\text{out}} = A \\cdot B = 1 \\cdot 1 = 1$ (ứng với số nhị phân $10_2 = 2$).",
        },
    },
    4: {
        "engage_prompt": (
            "Quan sát dây cáp chính của cầu dây võng hoặc cổng chào hình vòm Parabol $y = ax^2 + bx + c$: "
            "chỉ cần nhìn dấu của hệ số $a$ và biệt thức $\\Delta$, kỹ sư kết cấu biết ngay điều gì về đỉnh vòm và chân trụ?"
        ),
        "concept_check": {
            "question": "Đồ thị hàm số $y = -x^2 + 4x - 3$ có bề lõm quay về hướng nào và hoành độ đỉnh $x_I$ bằng bao nhiêu?",
            "options": [
                "Quay xuống dưới, $x_I = 2$",
                "Quay lên trên, $x_I = 2$",
                "Quay xuống dưới, $x_I = -2$",
            ],
            "correct_index": 0,
            "explanation": "Vì $a = -1 < 0$ nên bề lõm quay xuống dưới; hoành độ đỉnh $x_I = -\\frac{b}{2a} = -\\frac{4}{-2} = 2$.",
        },
    },
    5: {
        "engage_prompt": (
            "Danh sách tuyển sinh lớp 10 toàn thành phố Cần Thơ gồm $32\\,000$ thí sinh đã được sắp tăng dần theo số báo danh. "
            "Làm sao máy tính tìm đúng số báo danh của em chỉ trong tối đa $15$ lần so sánh thay vì dò từng dòng?"
        ),
        "concept_check": {
            "question": "Vì sao không thể dùng tìm kiếm nhị phân trực tiếp trên một danh sách điểm thi chưa được sắp xếp?",
            "options": [
                "Vì Python không hỗ trợ chia đôi mảng chưa sắp xếp",
                "Vì không thể kết luận phần tử cần tìm nằm ở nửa trái hay nửa phải sau khi so với phần tử giữa",
                "Vì tìm kiếm nhị phân chỉ chạy với số chẵn phần tử",
            ],
            "correct_index": 1,
            "explanation": "Thuật toán chia đôi không gian tìm kiếm dựa hoàn toàn vào tính đơn điệu (đã sắp xếp) của dãy dữ liệu.",
        },
    },
    6: {
        "engage_prompt": (
            "Khi xếp lại xấp bài kiểm tra đã gần đúng thứ tự theo mã số học sinh, thuật toán sắp xếp nào dừng sớm nhanh nhất "
            "và thuật toán nào tiết kiệm thao tác đổi chỗ (hoán vị) nhất?"
        ),
        "concept_check": {
            "question": "Với mảng $n = 6$ phần tử, Selection Sort thực hiện tối đa bao nhiêu phép hoán vị (swap)?",
            "options": [
                "$5$ phép hoán vị ($n - 1$)",
                "$15$ phép hoán vị ($\\frac{n(n-1)}{2}$)",
                "$36$ phép hoán vị ($n^2$)",
            ],
            "correct_index": 0,
            "explanation": "Mỗi lượt duyệt ngoài của Selection Sort chỉ chọn phần tử nhỏ nhất và hoán vị tối đa 1 lần, nên tổng số swap $\\le n - 1 = 5$.",
        },
    },
    7: {
        "engage_prompt": (
            "Đèn đường tự động bật sáng khi trời tối dùng một quang trở (LDR) mắc nối tiếp với điện trở cố định tạo thành cầu phân áp "
            "nối vào chân đọc tín hiệu ADC của bo mạch. Khi trời tối điện trở quang trở tăng mạnh, điện áp trên nó tăng hay giảm?"
        ),
        "concept_check": {
            "question": "Trong cầu phân áp $U_{\\text{out}} = U_{\\text{in}} \\cdot \\frac{R_2}{R_1 + R_2}$, nếu $R_1 = R_2 = 10\\text{ k}\\Omega$ và $U_{\\text{in}} = 5\\text{ V}$ thì $U_{\\text{out}}$ bằng bao nhiêu?",
            "options": [
                "$5,0\\text{ V}$",
                "$2,5\\text{ V}$",
                "$1,0\\text{ V}$",
            ],
            "correct_index": 1,
            "explanation": "Hai điện trở bằng nhau chia đôi điện áp nguồn: $U_{\\text{out}} = 5 \\cdot \\frac{10}{10 + 10} = 2,5\\text{ V}$.",
        },
    },
    8: {
        "engage_prompt": (
            "Âm thoa chuẩn trong phòng thí nghiệm Vật lý rung tạo ra nốt La ở tần số $f = 440\\text{ Hz}$. "
            "Dao động đó lặp lại chu kỳ nhanh cỡ nào và liên hệ thế nào với hàm số $x(t) = A\\cos(\\omega t + \\varphi)$?"
        ),
        "concept_check": {
            "question": "Vật dao động điều hòa $x(t) = A\\cos(\\omega t + \\varphi)$ đạt vận tốc có độ lớn cực đại ở vị trí nào?",
            "options": [
                "Tại hai vị trí biên $x = \\pm A$",
                "Khi đi qua vị trí cân bằng $x = 0$",
                "Tại vị trí $x = A/2$",
            ],
            "correct_index": 1,
            "explanation": "Tại vị trí cân bằng $x = 0$, toàn bộ cơ năng chuyển thành động năng nên tốc độ đạt cực đại $v_{\\max} = \\omega A$.",
        },
    },
    9: {
        "engage_prompt": (
            "Trên tàu lượn siêu tốc không gắn động cơ dọc đường ray, toa tàu chỉ được kéo lên đỉnh dốc đầu tiên rồi tự trượt xuống "
            "vượt qua các vòng lượn. Đại lượng vật lý nào giúp dự đoán tốc độ toa tàu ở đáy dốc mà không cần biết độ cong đường ray?"
        ),
        "concept_check": {
            "question": "Bỏ qua ma sát, một vật thả rơi từ độ cao $h_0$ chạm đất với vận tốc $v$. Nếu tăng khối lượng vật lên gấp đôi và thả từ cùng độ cao $h_0$ thì vận tốc chạm đất là:",
            "options": [
                "Vẫn bằng $v$",
                "Tăng thành $2v$",
                "Tăng thành $\\sqrt{2}\\,v$",
            ],
            "correct_index": 0,
            "explanation": "Theo bảo toàn cơ năng $mgh_0 = \\frac{1}{2}mv^2 \\implies v = \\sqrt{2gh_0}$, không phụ thuộc vào khối lượng $m$.",
        },
    },
}

# Ánh xạ Bloom & gợi ý Socratic 3 tầng cho 7 câu hỏi gốc (1..7)
BASE_QUESTION_PEDAGOGY = {
    1: (
        "REMEMBER",
        [
            "Tầm xa phụ thuộc vào góc ném $\\alpha$ thông qua hàm lượng giác nào của góc nhân đôi?",
            "Xét công thức $L = \\dfrac{v_0^2 \\sin(2\\alpha)}{g}$ với $v_0, g$ không đổi.",
            "Để $L$ lớn nhất cần $\\sin(2\\alpha) = 1 \\implies 2\\alpha = 90^\\circ$. Từ đó rút ra giá trị $\\alpha$.",
        ],
    ),
    2: (
        "UNDERSTAND",
        [
            "Hãy liên hệ chuyển động đều theo $Ox$ và chuyển động biến đổi đều theo $Oy$.",
            "Rút $t = \\dfrac{x}{v_0 \\cos\\alpha}$ rồi thế vào $y(t) = (v_0 \\sin\\alpha)t - \\dfrac{1}{2}gt^2$.",
            "Phương trình $y(x)$ có dạng hàm bậc hai $y = ax^2 + bx$ với $a < 0$, ứng với đường cong hình học quen thuộc nào?",
        ],
    ),
    3: (
        "APPLY",
        [
            "Xác định đại lượng cần tính là độ cao cực đại $H$ khi vật lên đỉnh quỹ đạo ($v_y = 0$).",
            "Áp dụng công thức $H = \\dfrac{v_0^2 \\sin^2\\alpha}{2g}$ với $v_0 = 20\\text{ m/s}$, $\\alpha = 30^\\circ$, $g = 10\\text{ m/s}^2$.",
            "Thay $\\sin 30^\\circ = 0{,}5 \\implies \\sin^2 30^\\circ = 0{,}25$, rồi tính $\\dfrac{400 \\times 0{,}25}{20}$.",
        ],
    ),
    4: (
        "ANALYZE",
        [
            "Hãy so sánh biểu thức tầm xa $L$ của hai góc có tổng bằng $90^\\circ$.",
            "Đặt $\\alpha_2 = 90^\\circ - \\alpha_1$, tính $\\sin(2\\alpha_2) = \\sin(180^\\circ - 2\\alpha_1)$.",
            "Nhớ hệ thức lượng giác $\\sin(180^\\circ - \\theta) = \\sin\\theta$ để kết luận về $L_1$ và $L_2$.",
        ],
    ),
    5: (
        "REMEMBER",
        [
            "Cổng AND mô tả điều kiện đồng thời (phép nhân logic trong đại số Boole).",
            "Viết bảng chân trị của $Y = A \\cdot B$ với hai bit đầu vào $A, B \\in \\{0, 1\\}$.",
            "Tích hai bit $A \\cdot B$ chỉ bằng $1$ trong duy nhất trường hợp nào?",
        ],
    ),
    6: (
        "UNDERSTAND",
        [
            "Nhớ lại bốn cổng logic cơ bản: AND, OR, NOT, XOR và ý nghĩa từ khóa 'khác nhau'.",
            "Kiểm tra ngõ ra của từng cổng khi $(A, B) = (0, 1), (1, 0)$ so với $(1, 1)$.",
            "Cổng 'Hoặc loại trừ' (Exclusive OR) xuất $1$ khi hai ngõ vào khác bit và xuất $0$ khi giống bit.",
        ],
    ),
    7: (
        "UNDERSTAND",
        [
            "Hướng bề lõm của đồ thị hàm bậc hai $y = ax^2 + bx + c$ được quyết định bởi hệ số nào?",
            "Đọc hệ số bậc hai $a$ đứng trước $x^2$ trong hàm số đã cho.",
            "So sánh dấu của $a$ với $0$: $a > 0$ quay lên trên, $a < 0$ quay xuống dưới.",
        ],
    ),
}

# Bộ 12 thẻ công thức chuẩn GDPT 2018 (3 SCI, 3 TECH, 3 ENG, 3 MATH) seed cho tài khoản lần đầu ôn SM-2
DEFAULT_STEM_FLASHCARDS = [
    (
        "SCI",
        "Công thức **Tầm ném xa $L$** và **Độ cao cực đại $H$** của chuyển động ném xiên (bỏ qua sức cản)?",
        "$$L = \\frac{v_0^2 \\sin(2\\alpha)}{g}, \\qquad H = \\frac{v_0^2 \\sin^2\\alpha}{2g}$$\n\n- Tầm xa cực đại khi $\\alpha = 45^\\circ$.\n- Hai góc phụ nhau ($\\alpha$ và $90^\\circ - \\alpha$) cho cùng tầm xa $L$.",
    ),
    (
        "SCI",
        "Hệ thức **Định luật bảo toàn cơ năng** trong trường trọng lực và vận tốc chạm đất $v_{\\text{đất}}$?",
        "$$W = \\frac{1}{2}mv^2 + mgh = \\text{hằng số} \\implies v_{\\text{đất}} = \\sqrt{v_0^2 + 2gh_0}$$\n\nTốc độ chạm đất không phụ thuộc khối lượng $m$ của vật.",
    ),
    (
        "SCI",
        "Quy tắc **Van't Hoff** liên hệ tốc độ phản ứng hóa học với nhiệt độ?",
        "$$\\frac{v_{T_2}}{v_{T_1}} = \\gamma^{\\frac{T_2 - T_1}{10}}$$\n\nTrong đó $\\gamma \\in [2; 4]$ là hệ số nhiệt độ; tăng $10^\\circ\\text{C}$ tốc độ tăng $\\gamma$ lần.",
    ),
    (
        "TECH",
        "Số phép so sánh tối đa và độ phức tạp của **Tìm kiếm nhị phân (Binary Search)** trên mảng $n$ phần tử đã sắp xếp?",
        "$$C_{\\max}(n) = \\lfloor \\log_2 n \\rfloor + 1 \\implies \\mathcal{O}(\\log_2 n)$$\n\nVí dụ: $n = 1024 = 2^{10}$ chỉ cần tối đa $11$ bước so sánh.",
    ),
    (
        "TECH",
        "Tổng số phép so sánh của **Bubble Sort** và **Selection Sort** trên mảng $n$ phần tử chưa có thứ tự?",
        "$$S(n) = \\frac{n(n - 1)}{2} = \\mathcal{O}(n^2)$$\n\n- Selection Sort đổi chỗ tối đa $n - 1$ lần.\n- Bubble Sort có cờ dừng sớm đạt $\\mathcal{O}(n)$ trên mảng đã sắp xếp.",
    ),
    (
        "TECH",
        "Công thức tính chỉ số phần tử giữa **mid** trong Tìm kiếm nhị phân tránh tràn số nguyên?",
        "$$\\text{mid} = \\text{left} + \\left\\lfloor \\frac{\\text{right} - \\text{left}}{2} \\right\\rfloor$$\n\nĐiều kiện tiên quyết: mảng phải được sắp xếp đơn điệu tăng hoặc giảm.",
    ),
    (
        "ENG",
        "Công thức **Cầu phân áp nối tiếp** đo điện áp cảm biến $R_2$ khi nối nguồn $U_{\\text{in}}$ qua điện trở $R_1$?",
        "$$U_{\\text{out}} = U_{\\text{in}} \\cdot \\frac{R_2}{R_1 + R_2}, \\qquad I = \\frac{U_{\\text{in}}}{R_1 + R_2}$$\n\nỨng dụng: đọc quang trở LDR, nhiệt điện trở NTC bằng chân ADC vi điều khiển.",
    ),
    (
        "ENG",
        "Biểu thức đại số Boole của **Bộ cộng nửa (Half Adder)** tạo bit tổng $S$ và bit nhớ $C_{\\text{out}}$?",
        "$$S = A \\oplus B \\; (\\text{XOR}), \\qquad C_{\\text{out}} = A \\cdot B \\; (\\text{AND})$$\n\nKhi $A = 1, B = 1$ thì $S = 0$ và nhớ $C_{\\text{out}} = 1$.",
    ),
    (
        "ENG",
        "Công suất tỏa nhiệt $P$ trên điện trở $R$ theo **Định luật Joule–Lenz** & Định luật Ohm?",
        "$$P = U \\cdot I = I^2 R = \\frac{U^2}{R} \\; (\\text{W})$$\n\nCần chọn công suất định mức điện trở lớn hơn $P$ thực tế để tránh cháy linh kiện.",
    ),
    (
        "MATH",
        "Tọa độ đỉnh $I$ và trục đối xứng của **Parabol** $y = ax^2 + bx + c\\;(a \\neq 0)$?",
        "$$I\\left(-\\frac{b}{2a};\\; -\\frac{\\Delta}{4a}\\right), \\qquad \\Delta = b^2 - 4ac, \\qquad x = -\\frac{b}{2a}$$\n\n$a > 0$: bề lõm hướng lên; $a < 0$: bề lõm hướng xuống.",
    ),
    (
        "MATH",
        "Liên hệ **Chu kỳ $T$, Tần số $f$, Tần số góc $\\omega$** và **Vận tốc cực đại** trong dao động điều hòa $x = A\\cos(\\omega t + \\varphi)$?",
        "$$T = \\frac{2\\pi}{\\omega}, \\qquad f = \\frac{1}{T} = \\frac{\\omega}{2\\pi}, \\qquad v_{\\max} = \\omega A, \\qquad a_{\\max} = \\omega^2 A$$",
    ),
    (
        "MATH",
        "Công thức nghiệm phương trình bậc hai $ax^2 + bx + c = 0$ và **Định lý Viète** khi $\\Delta \\ge 0$?",
        "$$x_{1,2} = \\frac{-b \\pm \\sqrt{\\Delta}}{2a}, \\qquad x_1 + x_2 = -\\frac{b}{a}, \\qquad x_1 x_2 = \\frac{c}{a}$$",
    ),
]

TWELVE_SIM_TYPES = (
    "PROJECTILE_MOTION",
    "CHEM_REACTION",
    "PENDULUM_ENERGY",
    "BINARY_SEARCH",
    "SORTING_ALGO",
    "PATHFINDING_GRID",
    "LOGIC_CIRCUIT",
    "OHM_CIRCUIT",
    "OPTICS_LENS",
    "GRAPH_FUNCTION",
    "TRIG_UNIT_CIRCLE",
    "VECTOR_2D",
)

NEW_TOPICS_V3_1 = [
    (
        2,
        "Đồ thị & Thuật toán tìm đường ngắn nhất",
        11,
        "HARD",
        "Mô hình hóa bản đồ lưới thành đồ thị không trọng số/có trọng số và so sánh BFS, DFS, Dijkstra.",
        3,
    ),
    (
        3,
        "Quang học ứng dụng & Thiết kế hệ thấu kính",
        9,
        "MEDIUM",
        "Dựng ảnh qua thấu kính hội tụ/phân kỳ bằng 3 tia sáng đặc biệt và tính độ phóng đại k.",
        3,
    ),
    (
        4,
        "Vectơ 2D & Hình học tọa độ phẳng",
        10,
        "MEDIUM",
        "Biểu diễn tổng/hiệu vectơ theo quy tắc hình bình hành, tính tích vô hướng và góc kẹp giữa hai vectơ.",
        3,
    ),
]

NEW_LESSONS_V3_1 = [
    {
        "topic_title": "Đồ thị & Thuật toán tìm đường ngắn nhất",
        "author_id": 2,
        "title": "Bài 10: Thuật toán tìm đường trên đồ thị lưới (BFS, DFS & Dijkstra)",
        "duration_min": 30,
        "content_md": (
            "# Thuật toán tìm đường trên đồ thị lưới 2D\n\n"
            "## 1. Biểu diễn bản đồ lưới dưới dạng đồ thị\n"
            "Mỗi ô trống $(r, c)$ trên lưới 2D là một đỉnh $v \\in V$, nối với tối đa $4$ ô lân cận không phải tường. "
            "Khi mọi cạnh có trọng số bằng $1$, bài toán tìm đường đi ngắn nhất từ điểm xuất phát $S$ đến đích $E$ "
            "có thể giải chính xác bằng **Tìm kiếm theo chiều rộng (BFS)** hoặc **Dijkstra**.\n\n"
            "## 2. So sánh BFS, DFS và Dijkstra\n"
            "- **BFS (Hàng đợi Queue):** Loang đồng tâm từng lớp khoảng cách $d = 0, 1, 2, \\dots$, luôn bảo đảm đường đi ít bước nhất với độ phức tạp $\\mathcal{O}(|V| + |E|)$.\n"
            "- **DFS (Ngăn xếp Stack):** Đi sâu một nhánh tới ngõ cụt rồi quay lui, nhanh về bộ nhớ nhưng **không bảo đảm** đường ngắn nhất.\n"
            "- **Dijkstra (Hàng đợi ưu tiên):** Luôn chọn đỉnh có tổng chi phí tích lũy $g(u)$ nhỏ nhất; mở rộng trực tiếp cho bản đồ có trọng số đường đi không âm."
        ),
        "engage_prompt": (
            "Robot giao hàng tự hành trong nhà kho cần di chuyển từ trạm sạc $S$ đến kệ hàng $E$ "
            "trong khi tránh các dãy kệ chắn đường. Tại sao thuật toán đi sâu thử từng ngõ (DFS) thường chọn đường vòng xa hơn "
            "so với thuật toán loang theo từng lớp (BFS)?"
        ),
        "concept_check": {
            "question": "Trên đồ thị lưới không trọng số (mọi bước đi đều tốn chi phí 1), thuật toán nào LUÔN đảm bảo tìm được đường đi ngắn nhất từ $S$ đến $E$?",
            "options": [
                "BFS (Tìm kiếm theo chiều rộng)",
                "DFS (Tìm kiếm theo chiều sâu)",
                "Cả hai luôn cho cùng độ dài đường đi",
            ],
            "correct_index": 0,
            "explanation": "BFS duyệt đỉnh theo thứ tự tăng dần số bước từ S nên lần đầu chạm đích E luôn là đường ngắn nhất.",
        },
    },
    {
        "topic_title": "Quang học ứng dụng & Thiết kế hệ thấu kính",
        "author_id": 2,
        "title": "Bài 11: Quang hình học — Thấu kính hội tụ và thấu kính phân kỳ",
        "duration_min": 25,
        "content_md": (
            "# Thấu kính mỏng và Công thức tạo ảnh quang hình\n\n"
            "## 1. Quy ước dấu và công thức thấu kính\n"
            "Với thấu kính hội tụ ($f > 0$) và thấu kính phân kỳ ($f < 0$, $f \\neq 0$), khoảng cách vật $d > 0$ "
            "và khoảng cách ảnh $d'$ liên hệ qua công thức:\n\n"
            "$$\\frac{1}{f} = \\frac{1}{d} + \\frac{1}{d'} \\implies d' = \\frac{d \\cdot f}{d - f}$$\n\n"
            "## 2. Độ phóng đại và tính chất ảnh\n"
            "$$k = -\\frac{d'}{d} = \\frac{h'}{h}$$\n\n"
            "- Nếu $d' > 0$: **Ảnh thật**, ngược chiều với vật ($k < 0$), hứng được trên màn chắn.\n"
            "- Nếu $d' < 0$: **Ảnh ảo**, cùng chiều với vật ($k > 0$), nhìn thấy qua thấu kính.\n"
            "- Khi $d = f$ (thấu kính hội tụ): các tia ló song song nhau, ảnh ở vô cực ($d' \\to \\infty$)."
        ),
        "engage_prompt": (
            "Khi dùng kính lúp (thấu kính hội tụ tiêu cự $f = 10\\text{ cm}$) soi chi tiết mạch điện tử, "
            "tại sao em phải đặt mạch điện **gần kính hơn $10\\text{ cm}$** mới thấy hình phóng to cùng chiều, "
            "còn đưa ra xa hơn thì hình bị lộn ngược?"
        ),
        "concept_check": {
            "question": "Đặt vật sáng trước thấu kính hội tụ có tiêu cự $f = 12\\text{ cm}$ tại khoảng cách $d = 24\\text{ cm}$ ($d = 2f$). Ảnh thu được có đặc điểm gì?",
            "options": [
                "Ảnh thật, ngược chiều và có chiều cao bằng vật ($d' = 24\\text{ cm},\\; k = -1$)",
                "Ảnh ảo, cùng chiều và lớn gấp đôi vật",
                "Ảnh hiện ở vô cực vì các tia ló song song",
            ],
            "correct_index": 0,
            "explanation": "Áp dụng $d' = \\frac{24 \\times 12}{24 - 12} = 24\\text{ cm} > 0$ và $k = -\\frac{24}{24} = -1$.",
        },
    },
    {
        "topic_title": "Vectơ 2D & Hình học tọa độ phẳng",
        "author_id": 2,
        "title": "Bài 12: Vectơ trong mặt phẳng tọa độ Oxy và tích vô hướng",
        "duration_min": 25,
        "content_md": (
            "# Vectơ 2D, Tổng hợp Lực và Tích vô hướng\n\n"
            "## 1. Phép cộng, trừ và độ lớn vectơ trong mặt phẳng $Oxy$\n"
            "Cho hai vectơ $\\vec{u} = (a_x; a_y)$ và $\\vec{v} = (b_x; b_y)$:\n\n"
            "$$\\vec{u} \\pm \\vec{v} = (a_x \\pm b_x;\\; a_y \\pm b_y), \\qquad |\\vec{u}| = \\sqrt{a_x^2 + a_y^2}$$\n\n"
            "## 2. Tích vô hướng và góc kẹp $\\theta$ giữa hai vectơ khác $\\vec{0}$\n"
            "$$\\vec{u} \\cdot \\vec{v} = a_x b_x + a_y b_y = |\\vec{u}|\\,|\\vec{v}|\\cos\\theta \\implies \\cos\\theta = \\frac{\\vec{u} \\cdot \\vec{v}}{|\\vec{u}|\\,|\\vec{v}|}$$\n\n"
            "- Hai vectơ **vuông góc** ($\\theta = 90^\\circ$) khi và chỉ khi $\\vec{u} \\cdot \\vec{v} = 0$.\n"
            "- Tích vô hướng dương tương ứng góc nhọn ($\\theta < 90^\\circ$), âm tương ứng góc tù ($\\theta > 90^\\circ$)."
        ),
        "engage_prompt": (
            "Hai tàu kéo cùng lai dắt một sà lan chở lúa trên sông Hậu bằng hai dây cáp tạo với nhau góc $\\theta$. "
            "Làm sao tính nhanh lực kéo tổng hợp $\\vec{F} = \\vec{F}_1 + \\vec{F}_2$ và xác định khi nào hai lực vuông góc nhau?"
        ),
        "concept_check": {
            "question": "Cho hai vectơ $\\vec{u} = (3; 4)$ và $\\vec{v} = (-4; 3)$. Tích vô hướng $\\vec{u} \\cdot \\vec{v}$ và góc giữa hai vectơ bằng bao nhiêu?",
            "options": [
                "$\\vec{u} \\cdot \\vec{v} = 0$, hai vectơ vuông góc ($90^\\circ$)",
                "$\\vec{u} \\cdot \\vec{v} = 25$, hai vectơ cùng hướng ($0^\\circ$)",
                "$\\vec{u} \\cdot \\vec{v} = -24$, góc tù",
            ],
            "correct_index": 0,
            "explanation": "Ta có $\\vec{u} \\cdot \\vec{v} = 3(-4) + 4(3) = 0$, suy ra $\\vec{u} \\perp \\vec{v}$ ($\\theta = 90^\\circ$).",
        },
    },
]

# Cấu hình chuẩn hóa 12 phòng mô phỏng (3 SCI, 3 TECH, 3 ENG, 3 MATH) — giữ nguyên sim_id 1..4
SIMULATION_SPECS_V3_1 = [
    (
        "Bài 5: Tìm kiếm nhị phân (Binary Search) và độ phức tạp O(log n)",
        "BINARY_SEARCH",
        "Trực quan hóa Tìm kiếm Nhị phân O(log n)",
        {
            "array_size": {"min": 7, "max": 31, "default": 15},
            "target": {"min": 1, "max": 99, "default": 42},
        },
        "Quan sát ba con trỏ Left – Mid – Right thu hẹp một nửa mảng sau mỗi bước so sánh và đối chiếu với tìm kiếm tuần tự O(n).",
    ),
    (
        "Bài 9: Định luật bảo toàn cơ năng trong trường trọng lực",
        "PENDULUM_ENERGY",
        "Con lắc đơn & Bảo toàn Cơ năng",
        {
            "length_m": {"min": 0.5, "max": 4.0, "default": 2.0},
            "angle_deg": {"min": 5, "max": 75, "default": 35},
            "gravity": {"min": 1.6, "max": 24.8, "default": 9.8},
            "mass_kg": {"min": 0.5, "max": 5.0, "default": 1.0},
            "damping": {"min": 0.0, "max": 0.15, "default": 0.0},
        },
        "Thay đổi chiều dài dây L, góc lệch ban đầu, gia tốc trọng trường g và ma sát để quan sát chuyển hóa động năng – thế năng.",
    ),
    (
        "Bài 6: So sánh sắp xếp nổi bọt (Bubble Sort) và sắp xếp chọn (Selection Sort)",
        "SORTING_ALGO",
        "Đấu trường Thuật toán Sắp xếp",
        {
            "array_size": {"min": 6, "max": 28, "default": 14},
            "speed": {"min": 1, "max": 10, "default": 5},
            "algorithm": "BUBBLE",
            "algorithms": ["BUBBLE", "SELECTION", "INSERTION"],
        },
        "Chạy trực quan Bubble Sort, Selection Sort và Insertion Sort để đếm số phép so sánh và số lần hoán vị (Swap) thực tế.",
    ),
    (
        "Bài 10: Thuật toán tìm đường trên đồ thị lưới (BFS, DFS & Dijkstra)",
        "PATHFINDING_GRID",
        "Tìm đường trên Đồ thị Lưới (BFS / DFS / Dijkstra)",
        {
            "grid_cols": {"min": 10, "max": 24, "default": 16},
            "grid_rows": {"min": 8, "max": 14, "default": 10},
            "algorithm": "BFS",
            "algorithms": ["BFS", "DFS", "DIJKSTRA"],
        },
        "Kéo chuột trực tiếp lên lưới để vẽ tường vật cản và so sánh số ô duyệt cùng độ dài đường đi ngắn nhất giữa BFS, DFS, Dijkstra.",
    ),
    (
        "Bài 7: Định luật Ohm và tính toán cầu phân áp cho cảm biến",
        "OHM_CIRCUIT",
        "Mạch điện Định luật Ohm & Cầu phân áp",
        {
            "voltage_v": {"min": 1, "max": 24, "default": 12},
            "r1_ohm": {"min": 10, "max": 1000, "default": 100},
            "r2_ohm": {"min": 10, "max": 1000, "default": 200},
            "circuit_mode": "SERIES",
            "circuit_modes": ["SERIES", "PARALLEL"],
        },
        "Điều chỉnh điện áp nguồn U, hai điện trở R1, R2 ở chế độ nối tiếp hoặc song song để kiểm chứng cường độ dòng điện và cầu phân áp.",
    ),
    (
        "Bài 11: Quang hình học — Thấu kính hội tụ và thấu kính phân kỳ",
        "OPTICS_LENS",
        "Quang hình học — Thấu kính Hội tụ & Phân kỳ",
        {
            "focal_cm": {"min": -30, "max": 30, "default": 12},
            "object_dist_cm": {"min": 5, "max": 50, "default": 24},
            "object_height_cm": {"min": 1, "max": 10, "default": 5},
        },
        "Điều chỉnh tiêu cự f (f > 0 hội tụ, f < 0 phân kỳ, f ≠ 0) và vị trí vật d để dựng 3 tia sáng đặc biệt và đọc độ phóng đại k.",
    ),
    (
        "Bài 8: Dao động điều hòa và các đặc trưng của hàm hình sin",
        "TRIG_UNIT_CIRCLE",
        "Vòng tròn Lượng giác & Sóng Hình Sin",
        {
            "angle_deg": {"min": 0, "max": 360, "default": 45},
            "amplitude": {"min": 0.5, "max": 3.0, "default": 1.0},
            "omega": {"min": 0.5, "max": 4.0, "default": 1.0},
        },
        "Liên kết điểm quay trên đường tròn lượng giác đơn vị với đường cong sin(θ), cos(θ) và khảo sát điểm gián đoạn của tan(θ).",
    ),
    (
        "Bài 12: Vectơ trong mặt phẳng tọa độ Oxy và tích vô hướng",
        "VECTOR_2D",
        "Vectơ 2D, Tổng hợp Lực & Tích vô hướng",
        {
            "ax": {"min": -8, "max": 8, "default": 4},
            "ay": {"min": -8, "max": 8, "default": 2},
            "bx": {"min": -8, "max": 8, "default": 1},
            "by": {"min": -8, "max": 8, "default": 5},
            "op_mode": "ADD",
            "op_modes": ["ADD", "SUB"],
        },
        "Kéo trực tiếp đầu mũi tên hai vectơ u, v trên mặt phẳng Oxy để kiểm chứng quy tắc hình bình hành, tích vô hướng và góc kẹp θ.",
    ),
]


def _table_exists(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)
    ).fetchone()
    return row is not None


def _ensure_columns(
    conn: sqlite3.Connection, table: str, columns: List[Tuple[str, str]]
) -> None:
    if not _table_exists(conn, table):
        return
    existing = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    for col_name, col_ddl in columns:
        if col_name not in existing:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_ddl}")


def _infer_bloom_level(question_type: str, difficulty: str) -> str:
    """Suy luận mức tư duy Bloom chuẩn sư phạm cho câu hỏi dựa trên định dạng và độ khó."""
    diff = (difficulty or "MEDIUM").upper()
    qtype = (question_type or "MCQ").upper()
    if diff == "HARD":
        return "ANALYZE"
    if qtype == "NUMERIC":
        return "APPLY"
    if diff == "EASY" and qtype in ("MCQ", "FILL_BLANK"):
        return "REMEMBER"
    return "UNDERSTAND"


def _migration_v2_0_0(conn: sqlite3.Connection) -> None:
    _ensure_columns(conn, "questions", QUESTION_V2_COLUMNS)
    conn.executescript(V2_TABLES_DDL)


def _migration_v3_0_0(conn: sqlite3.Connection) -> None:
    _ensure_columns(conn, "questions", QUESTION_V3_COLUMNS)
    _ensure_columns(conn, "lessons", LESSON_V3_COLUMNS)
    _ensure_columns(conn, "sim_interactions", SIM_INTERACTION_V3_COLUMNS)
    _ensure_columns(conn, "lesson_notes", LESSON_NOTE_V3_COLUMNS)
    conn.executescript(V3_TABLES_AND_INDEXES_DDL)


def _migration_v3_0_1_seed_pedagogy(conn: sqlite3.Connection) -> None:
    if _table_exists(conn, "lessons"):
        for lesson_id, data in LESSON_5E_SEED.items():
            conn.execute(
                """
                UPDATE lessons
                SET engage_prompt = COALESCE(NULLIF(engage_prompt, ''), ?),
                    concept_check_json = COALESCE(NULLIF(concept_check_json, ''), ?)
                WHERE lesson_id = ?
                """,
                (
                    data["engage_prompt"],
                    json.dumps(data["concept_check"], ensure_ascii=False),
                    lesson_id,
                ),
            )

    if _table_exists(conn, "questions"):
        for qid, (bloom, hints) in BASE_QUESTION_PEDAGOGY.items():
            conn.execute(
                """
                UPDATE questions
                SET bloom_level = ?,
                    socratic_hints_json = COALESCE(NULLIF(socratic_hints_json, ''), ?)
                WHERE question_id = ?
                """,
                (bloom, json.dumps(hints, ensure_ascii=False), qid),
            )

        # Gắn bloom_level phù hợp cho toàn bộ câu hỏi mở rộng (ID > 7) đang ở giá trị mặc định
        rows = conn.execute(
            "SELECT question_id, question_type, difficulty, bloom_level FROM questions WHERE question_id > 7"
        ).fetchall()
        for row in rows:
            inferred = _infer_bloom_level(row["question_type"], row["difficulty"])
            conn.execute(
                "UPDATE questions SET bloom_level = ? WHERE question_id = ?",
                (inferred, row["question_id"]),
            )


def _recreate_simulations_table_12_types(conn: sqlite3.Connection) -> None:
    """Mở rộng ràng buộc CHECK(sim_type IN (...)) lên 12 phòng mô phỏng bằng SQLite Table Recreation an toàn."""
    if not _table_exists(conn, "simulations"):
        return
    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'simulations'"
    ).fetchone()
    if row and row["sql"] and "VECTOR_2D" in row["sql"]:
        return

    allowed_sql = ", ".join(f"'{s}'" for s in TWELVE_SIM_TYPES)
    # PRAGMA foreign_keys chỉ có hiệu lực khi nằm ngoài giao dịch đang mở
    conn.commit()
    conn.execute("PRAGMA foreign_keys = OFF;")
    try:
        conn.execute("BEGIN IMMEDIATE;")
        conn.execute(
            f"""
            CREATE TABLE simulations_new (
                sim_id         INTEGER PRIMARY KEY AUTOINCREMENT,
                lesson_id      INTEGER NOT NULL UNIQUE REFERENCES lessons(lesson_id) ON DELETE CASCADE,
                sim_type       TEXT NOT NULL CHECK (sim_type IN ({allowed_sql})),
                title          TEXT NOT NULL,
                default_params TEXT NOT NULL,
                guide_text     TEXT
            )
            """
        )
        conn.execute(
            """
            INSERT INTO simulations_new (sim_id, lesson_id, sim_type, title, default_params, guide_text)
            SELECT sim_id, lesson_id, sim_type, title, default_params, guide_text
            FROM simulations
            """
        )
        conn.execute("DROP TABLE simulations;")
        conn.execute("ALTER TABLE simulations_new RENAME TO simulations;")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.execute("PRAGMA foreign_keys = ON;")

    fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
    if fk_issues:
        raise RuntimeError(f"Vi phạm khóa ngoại sau migration v3.1.0: {[dict(r) for r in fk_issues]}")


def _ensure_twelve_simulations_seeded(conn: sqlite3.Connection) -> None:
    """Nạp idempotent 3 bài học 5E mới và chuẩn hóa đủ 12 phòng mô phỏng (3 SCI, 3 TECH, 3 ENG, 3 MATH)."""
    if not (_table_exists(conn, "simulations") and _table_exists(conn, "lessons") and _table_exists(conn, "topics")):
        return

    # Đợi seed_v2 tạo xong các bài 5..9 trên CSDL khởi tạo mới để giữ nguyên thứ tự lesson_id 5..9
    lesson5 = conn.execute(
        "SELECT lesson_id FROM lessons WHERE title = ?",
        ("Bài 5: Tìm kiếm nhị phân (Binary Search) và độ phức tạp O(log n)",),
    ).fetchone()
    if not lesson5:
        return

    # 1. Nâng cấp cấu hình tham số cho 2 mô phỏng gốc #2 (CHEM_REACTION thêm catalyst) và #3 (LOGIC_CIRCUIT thêm NAND/NOR)
    chem_row = conn.execute(
        "SELECT sim_id, default_params FROM simulations WHERE sim_type = 'CHEM_REACTION' ORDER BY sim_id ASC LIMIT 1"
    ).fetchone()
    if chem_row:
        try:
            chem_cfg = json.loads(chem_row["default_params"])
        except Exception:
            chem_cfg = {}
        if "catalyst" not in chem_cfg:
            chem_cfg["catalyst"] = {"min": 0, "max": 1, "default": 0}
            conn.execute(
                "UPDATE simulations SET default_params = ? WHERE sim_id = ?",
                (json.dumps(chem_cfg, ensure_ascii=False), chem_row["sim_id"]),
            )

    logic_row = conn.execute(
        "SELECT sim_id, default_params FROM simulations WHERE sim_type = 'LOGIC_CIRCUIT' ORDER BY sim_id ASC LIMIT 1"
    ).fetchone()
    if logic_row:
        try:
            logic_cfg = json.loads(logic_row["default_params"])
        except Exception:
            logic_cfg = {}
        gates = logic_cfg.get("gates") or []
        if "NAND" not in gates or "NOR" not in gates:
            logic_cfg["gates"] = ["AND", "OR", "XOR", "NOT", "NAND", "NOR"]
            logic_cfg.setdefault("input_a", 1)
            logic_cfg.setdefault("input_b", 0)
            logic_cfg.setdefault("gate", "AND")
            conn.execute(
                "UPDATE simulations SET default_params = ? WHERE sim_id = ?",
                (json.dumps(logic_cfg, ensure_ascii=False), logic_row["sim_id"]),
            )

    # 2. Bổ sung 3 chủ đề mở rộng cho TECH, ENG, MATH (idempotent)
    for subject_id, title, grade, diff, goal, order in NEW_TOPICS_V3_1:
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

    # 3. Bổ sung 3 bài học 5E mới (Bài 10, 11, 12) gắn với 3 phòng mô phỏng mới
    for item in NEW_LESSONS_V3_1:
        topic_row = conn.execute(
            "SELECT topic_id FROM topics WHERE title = ?", (item["topic_title"],)
        ).fetchone()
        if not topic_row:
            continue
        exists = conn.execute(
            "SELECT lesson_id FROM lessons WHERE title = ?", (item["title"],)
        ).fetchone()
        if not exists:
            conn.execute(
                """
                INSERT INTO lessons (
                    topic_id, author_id, title, content_md, duration_min, status,
                    engage_prompt, concept_check_json
                )
                VALUES (?, ?, ?, ?, ?, 'PUBLISHED', ?, ?)
                """,
                (
                    topic_row["topic_id"],
                    item["author_id"],
                    item["title"],
                    item["content_md"],
                    item["duration_min"],
                    item["engage_prompt"],
                    json.dumps(item["concept_check"], ensure_ascii=False),
                ),
            )

    # 4. Nạp đủ 8 mô phỏng còn lại (nâng cấp Bài 5 từ placeholder GRAPH_FUNCTION -> BINARY_SEARCH; thêm 7 phòng mới)
    for lesson_title, sim_type, sim_title, params_obj, guide_text in SIMULATION_SPECS_V3_1:
        lrow = conn.execute(
            "SELECT lesson_id FROM lessons WHERE title = ?", (lesson_title,)
        ).fetchone()
        if not lrow:
            continue
        lid = lrow["lesson_id"]
        params_json = json.dumps(params_obj, ensure_ascii=False)
        existing_sim = conn.execute(
            "SELECT sim_id, sim_type FROM simulations WHERE lesson_id = ?", (lid,)
        ).fetchone()
        if not existing_sim:
            conn.execute(
                """
                INSERT INTO simulations (lesson_id, sim_type, title, default_params, guide_text)
                VALUES (?, ?, ?, ?, ?)
                """,
                (lid, sim_type, sim_title, params_json, guide_text),
            )
        elif sim_type == "BINARY_SEARCH" and existing_sim["sim_type"] == "GRAPH_FUNCTION":
            # Nâng cấp bản placeholder của Bài 5 trong V2 thành phòng mô phỏng BINARY_SEARCH chuyên biệt
            conn.execute(
                """
                UPDATE simulations
                SET sim_type = ?, title = ?, default_params = ?, guide_text = ?
                WHERE sim_id = ?
                """,
                (sim_type, sim_title, params_json, guide_text, existing_sim["sim_id"]),
            )


def _migration_v3_1_0_twelve_simulations(conn: sqlite3.Connection) -> None:
    _recreate_simulations_table_12_types(conn)
    _ensure_twelve_simulations_seeded(conn)


# =========================================================================
# MIGRATION V4.0.0: 8 MÔN HỌC CHUYÊN SÂU, 16 PHÒNG MÔ PHỎNG, XP, DAILY SPRINT & AI COMPANION
# =========================================================================
SIXTEEN_SIM_TYPES = TWELVE_SIM_TYPES + (
    "MENDEL_GENETICS",
    "KEPLER_ORBIT",
    "PH_TITRATION",
    "ROBOT_ARM_IK",
)

V4_TABLES_DDL = """
CREATE TABLE IF NOT EXISTS disciplines (
    discipline_id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id    INTEGER NOT NULL REFERENCES stem_subjects(subject_id) ON DELETE RESTRICT,
    code          TEXT NOT NULL UNIQUE,
    name          TEXT NOT NULL,
    short_desc    TEXT,
    accent_color  TEXT NOT NULL,
    grade_range   TEXT DEFAULT '6–12'
);

CREATE TABLE IF NOT EXISTS xp_events (
    event_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    event_type    TEXT NOT NULL,
    xp_amount     INTEGER NOT NULL CHECK (xp_amount > 0),
    reference_key TEXT,
    description   TEXT,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS daily_sprints (
    sprint_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id           INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    sprint_date       TEXT NOT NULL,
    question_ids_json TEXT NOT NULL,
    score             INTEGER NOT NULL CHECK (score >= 0),
    total_questions   INTEGER NOT NULL CHECK (total_questions > 0),
    time_spent_sec    INTEGER NOT NULL DEFAULT 0 CHECK (time_spent_sec >= 0),
    xp_earned         INTEGER NOT NULL DEFAULT 50 CHECK (xp_earned >= 0),
    completed_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, sprint_date)
);

CREATE TABLE IF NOT EXISTS ai_chat_messages (
    message_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    context_type TEXT NOT NULL CHECK (context_type IN ('GENERAL', 'LESSON', 'SIMULATION')),
    context_id   INTEGER,
    role         TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content      TEXT NOT NULL,
    source       TEXT,
    created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_xp_events_user ON xp_events(user_id, event_type);
CREATE INDEX IF NOT EXISTS idx_daily_sprints_user_date ON daily_sprints(user_id, sprint_date);
CREATE INDEX IF NOT EXISTS idx_ai_chat_user_ctx ON ai_chat_messages(user_id, context_type, context_id);
"""

EIGHT_DISCIPLINES_SEED = [
    (1, "PHYSICS", "Vật lý", "Cơ học ném xiên, dao động con lắc đơn và quang hình học thấu kính.", "#0284C7", "8–12"),
    (1, "CHEMISTRY", "Hóa học", "Động học tốc độ phản ứng, chất xúc tác và chuẩn độ Axit – Bazơ pH.", "#059669", "8–12"),
    (1, "BIOLOGY", "Sinh học", "Quy luật di truyền Mendel, bảng Punnett và biến dị sinh học.", "#16A34A", "9–12"),
    (1, "ASTRONOMY", "Thiên văn & KHTĐ", "Định luật Kepler, quỹ đạo hành tinh elip và cơ học thiên thể.", "#1E3A8A", "6–12"),
    (2, "COMPUTER_SCIENCE", "Tin học & Thuật toán", "Tìm kiếm nhị phân O(log n), sắp xếp và tìm đường trên đồ thị lưới.", "#0F766E", "8–12"),
    (3, "ELECTRICAL_ENG", "Kỹ thuật Điện – Điện tử", "Đại số Boole, cổng logic số, định luật Ôm và mạch cầu phân áp.", "#D97706", "9–12"),
    (3, "MECHANICS_ROBOTICS", "Cơ khí & Robotics", "Động học thuận/ngược cánh tay robot 2 bậc tự do và mômen cơ học.", "#EA580C", "9–12"),
    (4, "APPLIED_MATH", "Toán học Ứng dụng", "Khảo sát hàm bậc hai Parabol, vòng tròn lượng giác và vectơ 2D.", "#BE123C", "9–12"),
]

NEW_TOPICS_V4 = [
    (
        1,
        "BIOLOGY",
        "Di truyền học Mendel & Xác suất sinh học",
        9,
        "MEDIUM",
        "Lập sơ đồ lai một cặp tính trạng, đọc bảng Punnett và kiểm chứng tỷ lệ phân ly 3:1, 1:1.",
        4,
    ),
    (
        1,
        "ASTRONOMY",
        "Cơ học thiên thể & Định luật Kepler",
        10,
        "MEDIUM",
        "Mô tả quỹ đạo elip hành tinh quanh Mặt Trời, định luật diện tích và hệ thức chu kỳ T² = a³.",
        5,
    ),
    (
        1,
        "CHEMISTRY",
        "Axit – Bazơ, Thang pH & Phản ứng Chuẩn độ",
        11,
        "HARD",
        "Tính toán pH dung dịch mạnh, xác định điểm tương đương chuẩn độ và chọn chất chỉ thị màu phù hợp.",
        6,
    ),
    (
        3,
        "MECHANICS_ROBOTICS",
        "Động học Cánh tay Robot & Cơ cấu 2 bậc tự do",
        11,
        "HARD",
        "Tính tọa độ đầu gắp bằng động học thuận và xác định góc khớp (θ₁, θ₂) qua động học ngược 2-DOF.",
        4,
    ),
]

NEW_LESSONS_V4 = [
    {
        "topic_title": "Di truyền học Mendel & Xác suất sinh học",
        "author_id": 2,
        "title": "Bài 13: Quy luật phân ly Mendel và Sơ đồ bảng Punnett",
        "duration_min": 25,
        "content_md": (
            "# Quy luật Phân ly của Mendel & Bảng Punnett\n\n"
            "## 1. Nội dung quy luật phân ly\n"
            "Mỗi tính trạng do một cặp nhân tố di truyền (alen $A, a$) quy định. Khi giảm phân tạo giao tử, "
            "các alen phân ly đồng đều về mỗi giao tử (mỗi giao tử chỉ mang $1$ alen).\n\n"
            "## 2. Phép lai dị hợp tử $Aa \\times Aa$\n"
            "Lập bảng Punnett cho đời con $F_2$ thu được:\n\n"
            "- **Tỷ lệ kiểu gen:** $1\\,AA : 2\\,Aa : 1\\,aa$ ($25\\% : 50\\% : 25\\%$).\n"
            "- **Tỷ lệ kiểu hình (trội hoàn toàn):** $3$ trội (hạt vàng) : $1$ lặn (hạt xanh), tức $75\\% : 25\\%$.\n\n"
            "## 3. Kiểm định thực nghiệm Chi-square\n"
            "$$\\chi^2 = \\sum \\frac{(O_i - E_i)^2}{E_i}$$\n\n"
            "Khi cỡ mẫu $N$ càng lớn, tỷ lệ kiểu hình thực nghiệm càng tiến sát về tỷ lệ lý thuyết $3:1$ (hoặc $1:1$ trong phép lai phân tích $Aa \\times aa$)."
        ),
        "engage_prompt": (
            "Ở vùng nông nghiệp ĐBSCL, khi lai hai giống đậu Hà Lan dị hợp hạt vàng ($Aa \\times Aa$) thu được $400$ hạt, "
            "vì sao số hạt xanh lặn hiếm khi đúng tròn $100$ hạt mà thường dao động quanh $95$–$105$ hạt?"
        ),
        "concept_check": {
            "question": "Trong phép lai phân tích giữa cơ thể dị hợp tử $Aa$ và đồng hợp lặn $aa$, tỷ lệ kiểu hình đời con lý thuyết là bao nhiêu?",
            "options": [
                "100% kiểu hình trội",
                "50% trội : 50% lặn (tỷ lệ 1 : 1)",
                "75% trội : 25% lặn (tỷ lệ 3 : 1)",
            ],
            "correct_index": 1,
            "explanation": "Cơ thể Aa cho hai loại giao tử A và a ngang nhau (50% mỗi loại), kết hợp giao tử a từ aa tạo 1 Aa (trội) : 1 aa (lặn).",
        },
    },
    {
        "topic_title": "Cơ học thiên thể & Định luật Kepler",
        "author_id": 2,
        "title": "Bài 14: Ba định luật Kepler và Quỹ đạo Elip của Hành tinh",
        "duration_min": 30,
        "content_md": (
            "# Chuyển động Hành tinh theo Ba Định luật Kepler\n\n"
            "## 1. Quỹ đạo Elip & Điểm cận nhật – viễn nhật\n"
            "Mọi hành tinh đều chuyển động theo quỹ đạo hình **elip** nhận Mặt Trời là một trong hai tiêu điểm:\n\n"
            "$$r_{\\min} = a(1 - e), \\qquad r_{\\max} = a(1 + e)$$\n\n"
            "Trong đó $a$ (đơn vị thiên văn AU) là bán trục lớn và $e \\in [0; 1)$ là độ lệch tâm ($e = 0$ là đường tròn).\n\n"
            "## 2. Định luật II (Diện tích) & Định luật III (Chu kỳ)\n"
            "- **Định luật II:** Đoạn nối Mặt Trời và hành tinh quét những diện tích bằng nhau trong những khoảng thời gian bằng nhau $\\implies$ hành tinh chạy **nhanh nhất ở cận nhật** và chậm nhất ở viễn nhật.\n"
            "- **Định luật III:** Bình phương chu kỳ quỹ đạo (tính theo năm Trái Đất) tỉ lệ với lập phương bán trục lớn (tính theo AU):\n\n"
            "$$T^2 = a^3 \\implies T = a^{3/2}$$"
        ),
        "engage_prompt": (
            "Sao Hỏa có bán trục lớn quỹ đạo khoảng $a = 1{,}52\\text{ AU}$ và Sao Mộc là $a = 5{,}2\\text{ AU}$. "
            "Theo em, một năm trên Sao Mộc dài khoảng bao nhiêu năm Trái Đất và tại sao tàu vũ trụ tăng tốc mạnh nhất khi bay sát Mặt Trời?"
        ),
        "concept_check": {
            "question": "Theo Định luật III Kepler ($T^2 = a^3$), nếu một hành tinh giả định có bán trục lớn $a = 4\\text{ AU}$ thì chu kỳ quay quanh Mặt Trời bằng bao nhiêu năm Trái Đất?",
            "options": [
                "$4$ năm",
                "$8$ năm",
                "$16$ năm",
            ],
            "correct_index": 1,
            "explanation": "Áp dụng $T = a^{3/2} = \\sqrt{4^3} = \\sqrt{64} = 8$ năm Trái Đất.",
        },
    },
    {
        "topic_title": "Axit – Bazơ, Thang pH & Phản ứng Chuẩn độ",
        "author_id": 2,
        "title": "Bài 15: Chuẩn độ Axit – Bazơ mạnh và Đường cong pH",
        "duration_min": 30,
        "content_md": (
            "# Thang đo pH và Kỹ thuật Chuẩn độ Axit – Bazơ\n\n"
            "## 1. Định nghĩa pH dung dịch nước ở $25^\\circ\\text{C}$\n"
            "$$\\text{pH} = -\\log_{10}[\\text{H}^+], \\qquad \\text{pH} + \\text{pOH} = 14$$\n\n"
            "- $\\text{pH} < 7$: môi trường axit; $\\text{pH} = 7$: trung tính; $\\text{pH} > 7$: môi trường bazơ.\n\n"
            "## 2. Điểm tương đương chuẩn độ $\\text{HCl} + \\text{NaOH}$\n"
            "Khi nhỏ từ từ dung dịch $\\text{NaOH}$ nồng độ $C_b = 0{,}1\\text{ M}$ từ buret vào $V_a = 25\\text{ mL}$ dung dịch $\\text{HCl}$ nồng độ $C_a$:\n\n"
            "$$V_{\\text{eq}} = \\frac{C_a \\cdot V_a}{C_b}$$\n\n"
            "Ngay tại điểm tương đương ($V_{\\text{NaOH}} = V_{\\text{eq}}$), phản ứng trung hòa hoàn toàn cho $\\text{pH} = 7{,}00$ và bước nhảy pH dựng đứng từ $\\sim 3$ lên $\\sim 11$, khiến phenolphtalein chuyển từ không màu sang hồng nhạt."
        ),
        "engage_prompt": (
            "Để kiểm tra độ chua của đất phèn hay chất lượng nước ao nuôi tôm ở Cần Thơ, kỹ sư hóa học dùng kỹ thuật chuẩn độ "
            "nhỏ từng giọt kiềm vào mẫu axit. Vì sao chỉ cần thêm đúng 1 giọt dư quanh điểm tương đương là dung dịch đột ngột chuyển sang màu hồng?"
        ),
        "concept_check": {
            "question": "Chuẩn độ $25\\text{ mL}$ dung dịch $\\text{HCl}\\;0{,}1\\text{ M}$ bằng dung dịch $\\text{NaOH}\\;0{,}1\\text{ M}$. Tại điểm tương đương, thể tích $\\text{NaOH}$ đã dùng và giá trị $\\text{pH}$ lần lượt là:",
            "options": [
                "$V = 12{,}5\\text{ mL},\\; \\text{pH} = 7{,}0$",
                "$V = 25{,}0\\text{ mL},\\; \\text{pH} = 7{,}0$",
                "$V = 50{,}0\\text{ mL},\\; \\text{pH} = 12{,}0$",
            ],
            "correct_index": 1,
            "explanation": "Vì $C_a = C_b = 0{,}1\\text{ M}$ nên $V_{\\text{eq}} = 25\\text{ mL}$; muối NaCl tạo thành trung hòa nên $\\text{pH} = 7{,}00$.",
        },
    },
    {
        "topic_title": "Động học Cánh tay Robot & Cơ cấu 2 bậc tự do",
        "author_id": 2,
        "title": "Bài 16: Động học Thuận & Ngược Cánh tay Robot 2 Bậc tự do (2-DOF)",
        "duration_min": 30,
        "content_md": (
            "# Động học Cánh tay Robot Phẳng 2 Bậc Tự Do\n\n"
            "## 1. Động học thuận (Forward Kinematics)\n"
            "Xét cánh tay robot gồm hai thanh cứng dài $L_1, L_2$ gắn tại gốc tọa độ $O(0; 0)$ với góc khớp $\\theta_1$ (so với $Ox$) và góc tương đối $\\theta_2$. Tọa độ đầu gắp $(x; y)$ được xác định bởi:\n\n"
            "$$x = L_1 \\cos\\theta_1 + L_2 \\cos(\\theta_1 + \\theta_2), \\qquad y = L_1 \\sin\\theta_1 + L_2 \\sin(\\theta_1 + \\theta_2)$$\n\n"
            "## 2. Không gian làm việc & Động học ngược (Inverse Kinematics)\n"
            "Cánh tay chỉ với tới mục tiêu $P(x; y)$ khi khoảng cách $r = \\sqrt{x^2 + y^2}$ nằm trong hình vành khăn:\n\n"
            "$$|L_1 - L_2| \\le r \\le L_1 + L_2$$\n\n"
            "Áp dụng định lý hàm số Cosin cho tam giác tạo bởi hai thanh tay:\n\n"
            "$$\\cos\\theta_2 = \\frac{x^2 + y^2 - L_1^2 - L_2^2}{2 L_1 L_2}$$"
        ),
        "engage_prompt": (
            "Trong dây chuyền phân loại trái cây tự động bằng cánh tay robot 2 khớp, camera nhận diện vị trí quả cam tại tọa độ $(x; y)$. "
            "Vi điều khiển phải tính toán hai góc quay động cơ $(\\theta_1, \\theta_2)$ như thế nào và khi nào mục tiêu nằm ngoài tầm với?"
        ),
        "concept_check": {
            "question": "Một cánh tay robot 2 bậc tự do có chiều dài $L_1 = 80\\text{ cm}$ và $L_2 = 60\\text{ cm}$. Tầm với xa nhất và gần nhất tính từ tâm đế xoay lần lượt là:",
            "options": [
                "Gần nhất $0\\text{ cm}$, xa nhất $140\\text{ cm}$",
                "Gần nhất $20\\text{ cm}$, xa nhất $140\\text{ cm}$",
                "Gần nhất $60\\text{ cm}$, xa nhất $80\\text{ cm}$",
            ],
            "correct_index": 1,
            "explanation": "Vùng làm việc thỏa $|L_1 - L_2| = 20\\text{ cm} \\le r \\le L_1 + L_2 = 140\\text{ cm}$.",
        },
    },
]

SIMULATION_SPECS_V4 = [
    (
        "Bài 13: Quy luật phân ly Mendel và Sơ đồ bảng Punnett",
        "MENDEL_GENETICS",
        "Thí nghiệm Di truyền Mendel & Bảng Punnett",
        {
            "parent1_geno": "Aa",
            "parent2_geno": "Aa",
            "genotypes": ["AA", "Aa", "aa"],
            "sample_size": {"min": 20, "max": 400, "default": 120},
        },
        "Chọn kiểu gen bố/mẹ (AA, Aa, aa) và cỡ mẫu đời con để quan sát bảng Punnett, phân bố hạt đậu vàng/xanh và kiểm định Chi-square.",
    ),
    (
        "Bài 14: Ba định luật Kepler và Quỹ đạo Elip của Hành tinh",
        "KEPLER_ORBIT",
        "Quỹ đạo Hành tinh & Định luật II Kepler",
        {
            "semi_major_au": {"min": 0.4, "max": 5.2, "default": 1.5},
            "eccentricity": {"min": 0.0, "max": 0.75, "default": 0.45},
            "time_scale": {"min": 0.5, "max": 4.0, "default": 1.5},
        },
        "Thay đổi bán trục lớn a (AU) và độ lệch tâm e để quan sát hành tinh tăng tốc ở cận nhật, quét diện tích bằng nhau và chu kỳ T = a^(3/2).",
    ),
    (
        "Bài 15: Chuẩn độ Axit – Bazơ mạnh và Đường cong pH",
        "PH_TITRATION",
        "Chuẩn độ Axit – Bazơ & Đường cong pH",
        {
            "naoh_ml": {"min": 0.0, "max": 50.0, "default": 0.0},
            "acid_molarity": {"min": 0.05, "max": 0.5, "default": 0.1},
            "indicator": "PHENOLPHTHALEIN",
            "indicators": ["PHENOLPHTHALEIN", "LITMUS", "UNIVERSAL"],
        },
        "Nhỏ từng mL NaOH 0.1M từ buret vào 25 mL HCl để quan sát đổi màu chất chỉ thị và bước nhảy dựng đứng tại điểm tương đương pH = 7.00.",
    ),
    (
        "Bài 16: Động học Thuận & Ngược Cánh tay Robot 2 Bậc tự do (2-DOF)",
        "ROBOT_ARM_IK",
        "Động học Cánh tay Robot 2 Bậc tự do (IK)",
        {
            "l1_cm": {"min": 40, "max": 120, "default": 90},
            "l2_cm": {"min": 30, "max": 100, "default": 70},
            "theta1_deg": {"min": -150, "max": 150, "default": 35},
            "theta2_deg": {"min": -150, "max": 150, "default": 45},
        },
        "Điều chỉnh hai góc khớp θ₁, θ₂ hoặc nhấp trực tiếp một điểm mục tiêu trên vùng làm việc để cánh tay giải Động học ngược tự gắp tới mục tiêu.",
    ),
]

NEW_QUIZZES_V4 = [
    (
        "Bài 13: Quy luật phân ly Mendel và Sơ đồ bảng Punnett",
        "Bài tập Sinh học: Di truyền Mendel & Sơ đồ lai",
        15,
        6.0,
        [
            {
                "question_type": "MCQ",
                "bloom_level": "REMEMBER",
                "content": "Trong phép lai một cặp tính trạng trội hoàn toàn $Aa \\times Aa$, tỷ lệ kiểu hình ở đời con $F_2$ theo lý thuyết là:",
                "option_a": "1 trội : 1 lặn",
                "option_b": "3 trội : 1 lặn",
                "option_c": "100% kiểu hình trội",
                "option_d": "1 trội : 2 trung gian : 1 lặn",
                "correct_option": "B",
                "expected_answer": None,
                "tolerance": 0.0,
                "unit": None,
                "difficulty": "EASY",
                "weight": 1.0,
                "hint": "Lập bảng Punnett 2×2 cho giao tử (A, a) × (A, a).",
                "explanation": "Đời con có kiểu gen 1 AA : 2 Aa : 1 aa, vì A trội hoàn toàn nên cho tỷ lệ kiểu hình 3 trội : 1 lặn.",
            },
            {
                "question_type": "NUMERIC",
                "bloom_level": "APPLY",
                "content": "Lai hai cây đậu dị hợp $Aa \\times Aa$ thu được tổng cộng $400$ hạt. Theo lý thuyết xác suất, số hạt mang kiểu hình lặn ($aa$) kỳ vọng là bao nhiêu hạt?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "100",
                "tolerance": 0.5,
                "unit": "hạt",
                "difficulty": "MEDIUM",
                "weight": 1.5,
                "hint": "Xác suất xuất hiện kiểu gen đồng hợp lặn aa trong phép lai Aa × Aa là 1/4 = 25%.",
                "explanation": "Số hạt kiểu hình lặn kỳ vọng là $400 \\times 25\\% = 100$ hạt.",
            },
            {
                "question_type": "TRUE_FALSE",
                "bloom_level": "UNDERSTAND",
                "content": "Nhận định sau Đúng hay Sai: Phép lai phân tích giữa cơ thể dị hợp $Aa$ và đồng hợp lặn $aa$ cho đời con có tỷ lệ kiểu hình $1 : 1$.",
                "option_a": "Đúng",
                "option_b": "Sai",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "TRUE",
                "tolerance": 0.0,
                "unit": None,
                "difficulty": "EASY",
                "weight": 1.0,
                "hint": "Cơ thể aa chỉ tạo duy nhất một loại giao tử là a.",
                "explanation": "Đúng. Giao tử (1A : 1a) kết hợp với a tạo 1 Aa (trội) : 1 aa (lặn).",
            },
            {
                "question_type": "FILL_BLANK",
                "bloom_level": "ANALYZE",
                "content": "Tên gọi của bảng ô vuông dùng để tổ hợp các loại giao tử đực và cái nhằm dự đoán xác suất kiểu gen đời con trong di truyền học Mendel là bảng gì?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "Punnett|bảng Punnett|punnett",
                "tolerance": 0.0,
                "unit": None,
                "difficulty": "MEDIUM",
                "weight": 1.5,
                "hint": "Đặt theo tên nhà di truyền học người Anh Reginald Punnett.",
                "explanation": "Đó là bảng Punnett (Punnett square).",
            },
            {
                "question_type": "MCQ",
                "bloom_level": "UNDERSTAND",
                "content": "Trong phép lai $AA \\times aa$ (trội hoàn toàn), tỷ lệ kiểu hình ở đời con $F_1$ là bao nhiêu?",
                "option_a": "100% kiểu hình trội (đều có kiểu gen Aa)",
                "option_b": "75% trội : 25% lặn",
                "option_c": "50% trội : 50% lặn",
                "option_d": "100% kiểu hình lặn",
                "correct_option": "A",
                "expected_answer": None,
                "tolerance": 0.0,
                "unit": None,
                "difficulty": "EASY",
                "weight": 1.0,
                "hint": "Cơ thể AA chỉ cho giao tử A, cơ thể aa chỉ cho giao tử a.",
                "explanation": "100% đời con $F_1$ có kiểu gen dị hợp $Aa$ biểu hiện kiểu hình trội.",
            },
            {
                "question_type": "NUMERIC",
                "bloom_level": "ANALYZE",
                "content": "Trong kiểm định Chi-square ($\\chi^2 = \\sum \\frac{(O - E)^2}{E}$), nếu kỳ vọng $E = 100$ hạt xanh nhưng thực tế đếm được $O = 90$ hạt xanh, thì thành phần $\\frac{(O - E)^2}{E}$ của nhóm hạt xanh bằng bao nhiêu?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "1",
                "tolerance": 0.02,
                "unit": None,
                "difficulty": "HARD",
                "weight": 2.0,
                "hint": "Tính $(90 - 100)^2 / 100$.",
                "explanation": "Thành phần Chi-square là $\\frac{(-10)^2}{100} = \\frac{100}{100} = 1$.",
            },
        ],
    ),
    (
        "Bài 14: Ba định luật Kepler và Quỹ đạo Elip của Hành tinh",
        "Bài tập Thiên văn: Định luật Kepler & Cơ học Quỹ đạo",
        15,
        6.0,
        [
            {
                "question_type": "NUMERIC",
                "bloom_level": "APPLY",
                "content": "Áp dụng Định luật III Kepler ($T^2 = a^3$), một tiểu hành tinh quay quanh Mặt Trời với bán trục lớn $a = 4\\text{ AU}$ có chu kỳ $T$ bằng bao nhiêu năm Trái Đất?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "8",
                "tolerance": 0.05,
                "unit": "năm",
                "difficulty": "MEDIUM",
                "weight": 1.5,
                "hint": "Tính $T = \\sqrt{a^3} = \\sqrt{4^3}$.",
                "explanation": "Ta có $T = \\sqrt{4^3} = \\sqrt{64} = 8$ năm Trái Đất.",
            },
            {
                "question_type": "MCQ",
                "bloom_level": "UNDERSTAND",
                "content": "Theo Định luật II Kepler về diện tích, vận tốc chuyển động của hành tinh trên quỹ đạo elip đạt giá trị lớn nhất tại vị trí nào?",
                "option_a": "Tại điểm cận nhật (gần Mặt Trời nhất)",
                "option_b": "Tại điểm viễn nhật (xa Mặt Trời nhất)",
                "option_c": "Không đổi trên toàn bộ quỹ đạo elip",
                "option_d": "Tại giao điểm với trục phụ của elip",
                "correct_option": "A",
                "expected_answer": None,
                "tolerance": 0.0,
                "unit": None,
                "difficulty": "EASY",
                "weight": 1.0,
                "hint": "Khi bán kính r nhỏ nhất, cung quét phải dài hơn để giữ diện tích quét không đổi.",
                "explanation": "Ở cận nhật khoảng cách r nhỏ nhất nên hành tinh chuyển động nhanh nhất theo bảo toàn mômen động lượng.",
            },
            {
                "question_type": "TRUE_FALSE",
                "bloom_level": "REMEMBER",
                "content": "Nhận định sau Đúng hay Sai: Khi độ lệch tâm $e = 0$, quỹ đạo hành tinh trở thành một đường tròn hoàn hảo có tâm trùng với Mặt Trời.",
                "option_a": "Đúng",
                "option_b": "Sai",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "TRUE",
                "tolerance": 0.0,
                "unit": None,
                "difficulty": "EASY",
                "weight": 1.0,
                "hint": "Thay $e = 0$ vào $r_{\\min} = a(1-e)$ và $r_{\\max} = a(1+e)$.",
                "explanation": "Đúng. Khi $e = 0$ thì $r_{\\min} = r_{\\max} = a$, quỹ đạo là đường tròn.",
            },
            {
                "question_type": "NUMERIC",
                "bloom_level": "APPLY",
                "content": "Một hành tinh có bán trục lớn $a = 2\\text{ AU}$ và độ lệch tâm $e = 0{,}5$. Khoảng cách cận nhật $r_{\\min} = a(1 - e)$ bằng bao nhiêu AU?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "1",
                "tolerance": 0.02,
                "unit": "AU",
                "difficulty": "MEDIUM",
                "weight": 1.5,
                "hint": "Thay $a = 2$ và $e = 0,5$ vào $r_{\\min} = a(1 - e)$.",
                "explanation": "$r_{\\min} = 2 \\times (1 - 0{,}5) = 1\\text{ AU}$.",
            },
            {
                "question_type": "FILL_BLANK",
                "bloom_level": "REMEMBER",
                "content": "Đơn vị khoảng cách trung bình từ Trái Đất tới Mặt Trời (xấp xỉ $149{,}6$ triệu km) dùng trong Định luật III Kepler viết tắt quốc tế là gì?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "AU|au|đơn vị thiên văn",
                "tolerance": 0.0,
                "unit": None,
                "difficulty": "EASY",
                "weight": 1.0,
                "hint": "Viết tắt của Astronomical Unit (2 chữ cái).",
                "explanation": "Đơn vị thiên văn ký hiệu quốc tế là AU (Astronomical Unit).",
            },
        ],
    ),
    (
        "Bài 15: Chuẩn độ Axit – Bazơ mạnh và Đường cong pH",
        "Bài tập Hóa học: Thang pH & Phản ứng Chuẩn độ",
        15,
        6.0,
        [
            {
                "question_type": "NUMERIC",
                "bloom_level": "APPLY",
                "content": "Chuẩn độ $25\\text{ mL}$ dung dịch $\\text{HCl}\\;0{,}2\\text{ M}$ bằng dung dịch $\\text{NaOH}\\;0{,}1\\text{ M}$. Thể tích $\\text{NaOH}$ cần dùng để đạt đúng điểm tương đương là bao nhiêu mL?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "50",
                "tolerance": 0.1,
                "unit": "mL",
                "difficulty": "MEDIUM",
                "weight": 1.5,
                "hint": "Áp dụng $C_a V_a = C_b V_b$.",
                "explanation": "Ta có $V_b = \\frac{0{,}2 \\times 25}{0{,}1} = 50\\text{ mL}$.",
            },
            {
                "question_type": "NUMERIC",
                "bloom_level": "UNDERSTAND",
                "content": "Dung dịch axit mạnh $\\text{HCl}$ có nồng độ $[\\text{H}^+] = 0{,}01\\text{ M}$ ($10^{-2}\\text{ M}$) có giá trị $\\text{pH}$ bằng bao nhiêu?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "2",
                "tolerance": 0.01,
                "unit": None,
                "difficulty": "EASY",
                "weight": 1.0,
                "hint": "Tính $\\text{pH} = -\\log_{10}(10^{-2})$.",
                "explanation": "$\\text{pH} = -\\log_{10}(10^{-2}) = 2$.",
            },
            {
                "question_type": "MCQ",
                "bloom_level": "ANALYZE",
                "content": "Tại đúng điểm tương đương của phép chuẩn độ axit mạnh HCl bằng bazơ mạnh NaOH ở $25^\\circ\\text{C}$, giá trị pH dung dịch và màu của chất chỉ thị phenolphtalein chuyển biến như thế nào?",
                "option_a": "pH = 7,00 và đổi sang hồng nhạt ngay khi dư 1 giọt kiềm",
                "option_b": "pH = 4,00 và dung dịch chuyển sang màu xanh lam",
                "option_c": "pH = 12,00 và không đổi màu",
                "option_d": "pH = 0,00 và tạo kết tủa trắng",
                "correct_option": "A",
                "expected_answer": None,
                "tolerance": 0.0,
                "unit": None,
                "difficulty": "HARD",
                "weight": 2.0,
                "hint": "Axit mạnh + bazơ mạnh tạo muối trung tính NaCl có bước nhảy pH qua mốc 8,2 của phenolphtalein.",
                "explanation": "Ở điểm tương đương dung dịch trung tính pH = 7,00; thêm rất ít NaOH đẩy pH vượt 8,2 làm phenolphtalein hóa hồng.",
            },
            {
                "question_type": "NUMERIC",
                "bloom_level": "UNDERSTAND",
                "content": "Ở $25^\\circ\\text{C}$, một dung dịch có $\\text{pOH} = 3$. Giá trị $\\text{pH}$ của dung dịch đó bằng bao nhiêu?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "11",
                "tolerance": 0.01,
                "unit": None,
                "difficulty": "EASY",
                "weight": 1.0,
                "hint": "Sử dụng hệ thức $\\text{pH} + \\text{pOH} = 14$.",
                "explanation": "$\\text{pH} = 14 - 3 = 11$ (môi trường bazơ).",
            },
            {
                "question_type": "TRUE_FALSE",
                "bloom_level": "REMEMBER",
                "content": "Nhận định sau Đúng hay Sai: Dung dịch có $\\text{pH} = 3$ mang tính axit mạnh hơn (nồng độ $[\\text{H}^+]$ cao gấp 10 lần) so với dung dịch có $\\text{pH} = 4$.",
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
                "hint": "Thang pH là thang logarit cơ số 10: giảm 1 đơn vị pH tăng 10 lần $[\\text{H}^+]$.",
                "explanation": "Đúng. $[\\text{H}^+]$ ở pH = 3 là $10^{-3}\\text{ M}$, gấp 10 lần $10^{-4}\\text{ M}$ ở pH = 4.",
            },
        ],
    ),
    (
        "Bài 16: Động học Thuận & Ngược Cánh tay Robot 2 Bậc tự do (2-DOF)",
        "Bài tập Cơ khí & Robotics: Động học Cánh tay 2-DOF",
        15,
        6.0,
        [
            {
                "question_type": "NUMERIC",
                "bloom_level": "APPLY",
                "content": "Cánh tay robot 2 bậc tự do có $L_1 = 90\\text{ cm}$ và $L_2 = 70\\text{ cm}$. Khi duỗi thẳng hoàn toàn ($\\theta_2 = 0^\\circ$), tầm với tối đa từ tâm đế đến đầu gắp là bao nhiêu cm?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "160",
                "tolerance": 0.1,
                "unit": "cm",
                "difficulty": "EASY",
                "weight": 1.0,
                "hint": "Tầm với cực đại bằng tổng chiều dài hai khớp $L_1 + L_2$.",
                "explanation": "Tầm với cực đại $r_{\\max} = L_1 + L_2 = 90 + 70 = 160\\text{ cm}$.",
            },
            {
                "question_type": "NUMERIC",
                "bloom_level": "APPLY",
                "content": "Với cánh tay robot $L_1 = 90\\text{ cm}, L_2 = 70\\text{ cm}$, bán kính vùng chết bên trong (khoảng cách gần nhất mà đầu gắp chạm tới tâm) bằng bao nhiêu cm?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "20",
                "tolerance": 0.1,
                "unit": "cm",
                "difficulty": "MEDIUM",
                "weight": 1.5,
                "hint": "Tính hiệu tuyệt đối $|L_1 - L_2|$.",
                "explanation": "Khoảng cách gần nhất $r_{\\min} = |90 - 70| = 20\\text{ cm}$.",
            },
            {
                "question_type": "MCQ",
                "bloom_level": "ANALYZE",
                "content": "Trong điều khiển cánh tay robot 2 bậc tự do, bài toán **Động học ngược (Inverse Kinematics)** giải quyết yêu cầu nào?",
                "option_a": "Biết tọa độ mục tiêu (x, y) cần gắp, tính ra cặp góc khớp (θ₁, θ₂)",
                "option_b": "Biết hai góc khớp (θ₁, θ₂), tính ra tọa độ đầu gắp (x, y)",
                "option_c": "Đo khối lượng động cơ servo ở đế robot",
                "option_d": "Chỉ dùng để vẽ đường thẳng song song trục hoành",
                "correct_option": "A",
                "expected_answer": None,
                "tolerance": 0.0,
                "unit": None,
                "difficulty": "HARD",
                "weight": 2.0,
                "hint": "Phân biệt Động học thuận (góc → tọa độ) và Động học ngược (tọa độ → góc).",
                "explanation": "Động học ngược tìm cặp góc quay động cơ (θ₁, θ₂) sao cho đầu gắp chạm chính xác vị trí mục tiêu (x, y).",
            },
            {
                "question_type": "TRUE_FALSE",
                "bloom_level": "UNDERSTAND",
                "content": "Nhận định sau Đúng hay Sai: Nếu mục tiêu $P(x; y)$ cách gốc đế xoay khoảng $r = 180\\text{ cm}$ trong khi $L_1 = 90\\text{ cm}, L_2 = 70\\text{ cm}$ thì cánh tay robot vẫn có thể vươn tới được.",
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
                "hint": "So sánh $r = 180$ với tầm với cực đại $L_1 + L_2 = 160\\text{ cm}$.",
                "explanation": "Sai. Vì $180 > 90 + 70 = 160\\text{ cm}$, mục tiêu nằm ngoài vùng làm việc.",
            },
            {
                "question_type": "NUMERIC",
                "bloom_level": "APPLY",
                "content": "Với cánh tay robot 2-DOF có $L_1 = 60\\text{ cm}, L_2 = 80\\text{ cm}$, khi đặt $\\theta_1 = 0^\\circ$ và $\\theta_2 = 90^\\circ$, khoảng cách từ gốc đế đến đầu gắp bằng bao nhiêu cm?",
                "option_a": "-",
                "option_b": "-",
                "option_c": "-",
                "option_d": "-",
                "correct_option": "A",
                "expected_answer": "100",
                "tolerance": 0.2,
                "unit": "cm",
                "difficulty": "MEDIUM",
                "weight": 1.5,
                "hint": "Hai đoạn tạo thành tam giác vuông cạnh 60 và 80, áp dụng định lý Pythagore.",
                "explanation": "$r = \\sqrt{60^2 + 80^2} = \\sqrt{10000} = 100\\text{ cm}$.",
            },
        ],
    ),
]


def _recreate_simulations_table_16_types(conn: sqlite3.Connection) -> None:
    """Mở rộng ràng buộc CHECK(sim_type IN (...)) lên đủ 16 phòng mô phỏng bằng SQLite Table Recreation an toàn."""
    if not _table_exists(conn, "simulations"):
        return
    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'simulations'"
    ).fetchone()
    if row and row["sql"] and "ROBOT_ARM_IK" in row["sql"]:
        return

    allowed_sql = ", ".join(f"'{s}'" for s in SIXTEEN_SIM_TYPES)
    conn.commit()
    conn.execute("PRAGMA foreign_keys = OFF;")
    try:
        conn.execute("BEGIN IMMEDIATE;")
        conn.execute(
            f"""
            CREATE TABLE simulations_new (
                sim_id         INTEGER PRIMARY KEY AUTOINCREMENT,
                lesson_id      INTEGER NOT NULL UNIQUE REFERENCES lessons(lesson_id) ON DELETE CASCADE,
                sim_type       TEXT NOT NULL CHECK (sim_type IN ({allowed_sql})),
                title          TEXT NOT NULL,
                default_params TEXT NOT NULL,
                guide_text     TEXT
            )
            """
        )
        conn.execute(
            """
            INSERT INTO simulations_new (sim_id, lesson_id, sim_type, title, default_params, guide_text)
            SELECT sim_id, lesson_id, sim_type, title, default_params, guide_text
            FROM simulations
            """
        )
        conn.execute("DROP TABLE simulations;")
        conn.execute("ALTER TABLE simulations_new RENAME TO simulations;")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.execute("PRAGMA foreign_keys = ON;")

    fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
    if fk_issues:
        raise RuntimeError(f"Vi phạm khóa ngoại sau migration v4.0.0: {[dict(r) for r in fk_issues]}")


def _backfill_topic_disciplines(conn: sqlite3.Connection) -> None:
    """Ánh xạ chuẩn xác mọi chủ đề hiện có sang 1 trong 8 môn học chuyên sâu (disciplines)."""
    if not (_table_exists(conn, "topics") and _table_exists(conn, "disciplines")):
        return
    disc_map = {
        r["code"]: r["discipline_id"]
        for r in conn.execute("SELECT discipline_id, code FROM disciplines").fetchall()
    }
    if not disc_map:
        return

    topics = conn.execute(
        "SELECT topic_id, subject_id, title, discipline_id FROM topics"
    ).fetchall()
    for t in topics:
        if t["discipline_id"] is not None:
            continue
        title_low = (t["title"] or "").lower()
        sid = int(t["subject_id"])
        code = "PHYSICS"
        if any(k in title_low for k in ("di truyền", "mendel", "sinh học")):
            code = "BIOLOGY"
        elif any(k in title_low for k in ("kepler", "thiên thể", "hành tinh", "thiên văn")):
            code = "ASTRONOMY"
        elif any(k in title_low for k in ("hóa học", "phản ứng", "axit", "chuẩn độ", "ph")):
            code = "CHEMISTRY"
        elif any(k in title_low for k in ("robot", "cơ khí", "đòn bẩy", "ròng rọc")):
            code = "MECHANICS_ROBOTICS"
        elif any(k in title_low for k in ("quang học", "thấu kính", "ném xiên", "cơ năng")):
            code = "PHYSICS"
        elif sid == 2:
            code = "COMPUTER_SCIENCE"
        elif sid == 3:
            code = "ELECTRICAL_ENG"
        elif sid == 4:
            code = "APPLIED_MATH"

        did = disc_map.get(code)
        if did:
            conn.execute(
                "UPDATE topics SET discipline_id = ? WHERE topic_id = ?",
                (did, t["topic_id"]),
            )


def _ensure_v4_platform_seeded(conn: sqlite3.Connection) -> None:
    """Nạp idempotent 8 môn học, 4 bài 5E mới, 4 phòng mô phỏng mới (tổng 16), 4 đề thi & XP nền."""
    if not (_table_exists(conn, "disciplines") and _table_exists(conn, "simulations")):
        return

    # 1. Seed 8 môn học chuyên sâu (idempotent)
    for subject_id, code, name, short_desc, accent_color, grade_range in EIGHT_DISCIPLINES_SEED:
        exists = conn.execute(
            "SELECT discipline_id FROM disciplines WHERE code = ?", (code,)
        ).fetchone()
        if not exists:
            conn.execute(
                """
                INSERT INTO disciplines (subject_id, code, name, short_desc, accent_color, grade_range)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (subject_id, code, name, short_desc, accent_color, grade_range),
            )

    _backfill_topic_disciplines(conn)

    # Đợi 12 bài đầu tồn tại trên CSDL khởi tạo mới để giữ nguyên thứ tự lesson_id 1..12
    lesson12 = conn.execute(
        "SELECT lesson_id FROM lessons WHERE title = ?",
        ("Bài 12: Vectơ trong mặt phẳng tọa độ Oxy và tích vô hướng",),
    ).fetchone()
    if not lesson12:
        return

    disc_map = {
        r["code"]: r["discipline_id"]
        for r in conn.execute("SELECT discipline_id, code FROM disciplines").fetchall()
    }

    # 2. Seed 4 chủ đề mới cho Sinh học, Thiên văn, Hóa học pH & Cơ khí–Robotics
    for subject_id, disc_code, title, grade, diff, goal, order in NEW_TOPICS_V4:
        exists = conn.execute(
            "SELECT topic_id FROM topics WHERE subject_id = ? AND title = ?",
            (subject_id, title),
        ).fetchone()
        if not exists:
            conn.execute(
                """
                INSERT INTO topics (subject_id, title, grade_level, difficulty, learning_goal, display_order, discipline_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (subject_id, title, grade, diff, goal, order, disc_map.get(disc_code)),
            )

    _backfill_topic_disciplines(conn)

    # 3. Seed 4 bài học 5E mới (Bài 13..16)
    for item in NEW_LESSONS_V4:
        topic_row = conn.execute(
            "SELECT topic_id FROM topics WHERE title = ?", (item["topic_title"],)
        ).fetchone()
        if not topic_row:
            continue
        exists = conn.execute(
            "SELECT lesson_id FROM lessons WHERE title = ?", (item["title"],)
        ).fetchone()
        if not exists:
            conn.execute(
                """
                INSERT INTO lessons (
                    topic_id, author_id, title, content_md, duration_min, status,
                    engage_prompt, concept_check_json
                )
                VALUES (?, ?, ?, ?, ?, 'PUBLISHED', ?, ?)
                """,
                (
                    topic_row["topic_id"],
                    item["author_id"],
                    item["title"],
                    item["content_md"],
                    item["duration_min"],
                    item["engage_prompt"],
                    json.dumps(item["concept_check"], ensure_ascii=False),
                ),
            )

    # 4. Seed 4 phòng mô phỏng mới nâng tổng số lên 16
    for lesson_title, sim_type, sim_title, params_obj, guide_text in SIMULATION_SPECS_V4:
        lrow = conn.execute(
            "SELECT lesson_id FROM lessons WHERE title = ?", (lesson_title,)
        ).fetchone()
        if not lrow:
            continue
        lid = lrow["lesson_id"]
        existing_sim = conn.execute(
            "SELECT sim_id FROM simulations WHERE lesson_id = ?", (lid,)
        ).fetchone()
        if not existing_sim:
            conn.execute(
                """
                INSERT INTO simulations (lesson_id, sim_type, title, default_params, guide_text)
                VALUES (?, ?, ?, ?, ?)
                """,
                (lid, sim_type, sim_title, json.dumps(params_obj, ensure_ascii=False), guide_text),
            )

    # 5. Seed 4 bộ đề đa định dạng có sẵn bloom_level cho 4 môn mới
    for lesson_title, quiz_title, time_limit, pass_score, question_items in NEW_QUIZZES_V4:
        lesson_row = conn.execute(
            "SELECT lesson_id FROM lessons WHERE title = ?", (lesson_title,)
        ).fetchone()
        if not lesson_row:
            continue
        existing_quiz = conn.execute(
            "SELECT quiz_id FROM quizzes WHERE title = ?", (quiz_title,)
        ).fetchone()
        if existing_quiz:
            new_quiz_id = existing_quiz["quiz_id"]
        else:
            cur = conn.execute(
                """
                INSERT INTO quizzes (lesson_id, title, time_limit_min, pass_score, is_active)
                VALUES (?, ?, ?, ?, 1)
                """,
                (lesson_row["lesson_id"], quiz_title, time_limit, pass_score),
            )
            new_quiz_id = cur.lastrowid
        for q in question_items:
            q_exists = conn.execute(
                "SELECT 1 FROM questions WHERE quiz_id = ? AND content = ?",
                (new_quiz_id, q["content"]),
            ).fetchone()
            if q_exists:
                continue
            conn.execute(
                """
                INSERT INTO questions (
                    quiz_id, content, option_a, option_b, option_c, option_d,
                    correct_option, difficulty, weight, explanation,
                    question_type, expected_answer, tolerance, unit, hint, bloom_level
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                    q["bloom_level"],
                ),
            )

    # 6. Khởi tạo XP nền dựa trên dữ liệu thực tế cho học sinh mẫu (idempotent)
    if _table_exists(conn, "xp_events"):
        students = conn.execute(
            "SELECT user_id, username FROM users WHERE role = 'STUDENT'"
        ).fetchall()
        for stu in students:
            uid = stu["user_id"]
            has_xp = conn.execute(
                "SELECT 1 FROM xp_events WHERE user_id = ? LIMIT 1", (uid,)
            ).fetchone()
            if has_xp:
                continue
            subs = conn.execute(
                "SELECT submission_id, score FROM quiz_submissions WHERE user_id = ?", (uid,)
            ).fetchall()
            for s in subs:
                pts = 40 if float(s["score"]) >= 8.0 else 20
                conn.execute(
                    """
                    INSERT INTO xp_events (user_id, event_type, xp_amount, reference_key, description)
                    VALUES (?, 'QUIZ_SEED', ?, ?, ?)
                    """,
                    (uid, pts, f"seed_sub:{s['submission_id']}", f"Nộp bài kiểm tra #{s['submission_id']} ({s['score']}/10)"),
                )
            sims = conn.execute(
                "SELECT interaction_id, sim_id FROM sim_interactions WHERE user_id = ?", (uid,)
            ).fetchall()
            for sm in sims:
                conn.execute(
                    """
                    INSERT INTO xp_events (user_id, event_type, xp_amount, reference_key, description)
                    VALUES (?, 'SIM_LAB', 25, ?, ?)
                    """,
                    (uid, f"seed_sim:{sm['interaction_id']}", f"Thực hành phòng thí nghiệm #{sm['sim_id']}"),
                )
            # Cấp mốc khởi đầu thực tế cho tài khoản mẫu có hoạt động sẵn để Bảng xếp hạng sinh động
            if stu["username"] in ("hs_nhu", "hs_khang", "hs_khanh"):
                starter_pts = {"hs_nhu": 95, "hs_khang": 160, "hs_khanh": 135}[stu["username"]]
                conn.execute(
                    """
                    INSERT INTO xp_events (user_id, event_type, xp_amount, reference_key, description)
                    VALUES (?, 'STARTER_MILESTONE', ?, ?, ?)
                    """,
                    (uid, starter_pts, f"starter:{uid}", "Ghi nhận tích lũy học kỳ STEM nền tảng"),
                )


def _migration_v4_0_0_platform(conn: sqlite3.Connection) -> None:
    conn.executescript(V4_TABLES_DDL)
    _ensure_columns(
        conn,
        "topics",
        [("discipline_id", "INTEGER REFERENCES disciplines(discipline_id) ON DELETE SET NULL")],
    )
    _recreate_simulations_table_16_types(conn)
    _ensure_v4_platform_seeded(conn)


# =========================================================================
# MIGRATION V5.0.0: LỚP HỌC STEM, NHIỆM VỤ, DIỄN ĐÀN KATEX & 20 PHÒNG MÔ PHỎNG
# =========================================================================
TWENTY_SIM_TYPES = SIXTEEN_SIM_TYPES + (
    "WAVE_INTERFERENCE",
    "DNA_TRANSCRIPTION",
    "PROBABILITY_GALTON",
    "PID_CONTROLLER",
)

V5_TABLES_DDL = """
CREATE TABLE IF NOT EXISTS classrooms (
    class_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    teacher_id    INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    discipline_id INTEGER REFERENCES disciplines(discipline_id) ON DELETE SET NULL,
    name          TEXT NOT NULL,
    join_code     TEXT NOT NULL UNIQUE,
    grade_level   INTEGER CHECK (grade_level BETWEEN 6 AND 12),
    academic_year TEXT DEFAULT '2026-2027',
    description   TEXT,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS classroom_members (
    member_id INTEGER PRIMARY KEY AUTOINCREMENT,
    class_id  INTEGER NOT NULL REFERENCES classrooms(class_id) ON DELETE CASCADE,
    user_id   INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    joined_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (class_id, user_id)
);

CREATE TABLE IF NOT EXISTS class_assignments (
    assignment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    class_id      INTEGER NOT NULL REFERENCES classrooms(class_id) ON DELETE CASCADE,
    title         TEXT NOT NULL,
    instructions  TEXT,
    lesson_id     INTEGER REFERENCES lessons(lesson_id) ON DELETE SET NULL,
    sim_id        INTEGER REFERENCES simulations(sim_id) ON DELETE SET NULL,
    quiz_id       INTEGER REFERENCES quizzes(quiz_id) ON DELETE SET NULL,
    due_at        DATETIME NOT NULL,
    created_by    INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS assignment_submissions (
    record_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    assignment_id INTEGER NOT NULL REFERENCES class_assignments(assignment_id) ON DELETE CASCADE,
    user_id       INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    status        TEXT NOT NULL DEFAULT 'COMPLETED' CHECK (status IN ('COMPLETED', 'LATE')),
    note          TEXT,
    submitted_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (assignment_id, user_id)
);

CREATE TABLE IF NOT EXISTS class_discussions (
    post_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    class_id    INTEGER NOT NULL REFERENCES classrooms(class_id) ON DELETE CASCADE,
    user_id     INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    title       TEXT NOT NULL,
    content_md  TEXT NOT NULL,
    is_resolved INTEGER NOT NULL DEFAULT 0 CHECK (is_resolved IN (0, 1)),
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS class_discussion_replies (
    reply_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id            INTEGER NOT NULL REFERENCES class_discussions(post_id) ON DELETE CASCADE,
    user_id            INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    content_md         TEXT NOT NULL,
    is_verified_answer INTEGER NOT NULL DEFAULT 0 CHECK (is_verified_answer IN (0, 1)),
    created_at         DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_classrooms_teacher ON classrooms(teacher_id);
CREATE INDEX IF NOT EXISTS idx_class_members_user ON classroom_members(user_id, class_id);
CREATE INDEX IF NOT EXISTS idx_class_assignments_class ON class_assignments(class_id, due_at);
CREATE INDEX IF NOT EXISTS idx_class_discussions_class ON class_discussions(class_id, is_resolved);
"""

NEW_TOPICS_V5 = [
    (
        1,
        "PHYSICS",
        "Sóng cơ & Hiện tượng Giao thoa Sóng 2 Nguồn",
        11,
        "HARD",
        "Xác định điều kiện cực đại và cực tiểu giao thoa dựa trên hiệu đường đi d₂ - d₁ và bước sóng λ.",
        7,
    ),
    (
        1,
        "BIOLOGY",
        "Sinh học Phân tử: Phiên mã DNA & Dịch mã Protein",
        12,
        "HARD",
        "Thực hiện nguyên tắc bổ sung A-U, T-A, G-C để phiên mã mRNA, đọc bộ ba Codon và phân tích đột biến điểm.",
        8,
    ),
    (
        4,
        "APPLIED_MATH",
        "Xác suất Thống kê & Phân phối Chuẩn Gauss",
        12,
        "MEDIUM",
        "Kiểm chứng Định luật Số lớn và sự hội tụ của phân phối Nhị thức B(n, p) sang phân phối Chuẩn.",
        4,
    ),
    (
        3,
        "MECHANICS_ROBOTICS",
        "Điều khiển Tự động & Bộ điều khiển PID",
        12,
        "HARD",
        "Điều chỉnh hệ số Kp, Ki, Kd để ổn định độ cao drone, giảm độ vọt lố và triệt tiêu sai số xác lập.",
        5,
    ),
]

NEW_LESSONS_V5 = [
    {
        "topic_title": "Sóng cơ & Hiện tượng Giao thoa Sóng 2 Nguồn",
        "author_id": 2,
        "title": "Bài 17: Giao thoa sóng cơ hai nguồn kết hợp",
        "duration_min": 30,
        "content_md": (
            "# Giao thoa Sóng cơ từ Hai Nguồn Kết hợp\n\n"
            "## 1. Điều kiện giao thoa cực đại và cực tiểu (hai nguồn cùng pha)\n"
            "Xét hai nguồn sóng kết hợp $S_1, S_2$ dao động cùng tần số và cùng pha, phát sóng có bước sóng $\\lambda$. "
            "Tại điểm $M$ cách hai nguồn lần lượt $d_1$ và $d_2$:\n\n"
            "- **Cực đại giao thoa** (hai sóng tăng cường nhau): $d_2 - d_1 = k\\lambda \\quad (k \\in \\mathbb{Z})$.\n"
            "- **Cực tiểu giao thoa** (hai sóng triệt tiêu nhau): $d_2 - d_1 = \\left(k + \\frac{1}{2}\\right)\\lambda \\quad (k \\in \\mathbb{Z})$.\n\n"
            "## 2. Biên độ sóng tổng hợp\n"
            "$$A_M = 2A\\left|\\cos\\left(\\frac{\\pi(d_2 - d_1)}{\\lambda} + \\frac{\\Delta\\varphi}{2}\\right)\\right|$$"
        ),
        "engage_prompt": (
            "Khi thả đồng thời hai đầu cần rung chạm nhẹ mặt nước hồ yên lặng, tại sao trên mặt nước lại xuất hiện "
            "những dãy gợn sóng nhấp nhô cực mạnh xen kẽ với những dãy đường cong mặt nước gần như đứng yên?"
        ),
        "concept_check": {
            "question": "Hai nguồn sóng kết hợp cùng pha phát sóng có bước sóng $\\lambda = 4\\text{ cm}$. Điểm $M$ có hiệu đường đi $d_2 - d_1 = 8\\text{ cm}$ là:",
            "options": [
                "Cực đại giao thoa bậc $k = 2$",
                "Cực tiểu giao thoa thứ nhất",
                "Đứng yên hoàn toàn không dao động",
            ],
            "correct_index": 0,
            "explanation": "Vì $d_2 - d_1 = 8 = 2\\lambda$ (số nguyên lần bước sóng) nên $M$ dao động với biên độ cực đại bậc 2.",
        },
    },
    {
        "topic_title": "Sinh học Phân tử: Phiên mã DNA & Dịch mã Protein",
        "author_id": 2,
        "title": "Bài 18: Phiên mã DNA sang mRNA, Dịch mã & Đột biến điểm",
        "duration_min": 30,
        "content_md": (
            "# Từ Gen (DNA) đến Chuỗi Polypeptide (Protein)\n\n"
            "## 1. Nguyên tắc bổ sung trong phiên mã ($3' \\to 5'$ DNA $\\Rightarrow$ $5' \\to 3'$ mRNA)\n"
            "Enzyme RNA polymerase trượt dọc mạch gốc DNA và lắp ghép ribonucleotide tự do theo quy tắc:\n\n"
            "$$A_{\\text{gốc}} \\to U_{\\text{mRNA}}, \\quad T_{\\text{gốc}} \\to A_{\\text{mRNA}}, \\quad G_{\\text{gốc}} \\to C_{\\text{mRNA}}, \\quad C_{\\text{gốc}} \\to G_{\\text{mRNA}}$$\n\n"
            "## 2. Dịch mã bộ ba Codon & Hậu quả đột biến điểm\n"
            "- Bộ ba mở đầu chuẩn là **AUG** (mã hóa Methionine — Met); ba bộ ba kết thúc là **UAA, UAG, UGA**.\n"
            "- Thay đổi 1 cặp bazơ nitơ có thể gây **đột biến đồng nghĩa** (không đổi axit amin), **đột biến sai nghĩa** (đổi sang axit amin khác) hoặc **đột biến vô nghĩa** (tạo mã kết thúc sớm)."
        ),
        "engage_prompt": (
            "Chỉ một lỗi thay thế duy nhất một bazơ trên gen tổng hợp chuỗi $\\beta$-globin đã khiến hồng cầu biến thành hình liềm. "
            "Làm sao thay đổi 1 ký tự trong chuỗi DNA lại làm đổi hẳn cấu trúc protein được dịch mã?"
        ),
        "concept_check": {
            "question": "Nếu đoạn mạch gốc DNA ($3' \\to 5'$) có trình tự là `TAC`, thì bộ ba Codon tương ứng trên phân tử mRNA ($5' \\to 3'$) là gì?",
            "options": [
                "`ATG`",
                "`AUG` (mã mở đầu Met)",
                "`UAC`",
            ],
            "correct_index": 1,
            "explanation": "Theo nguyên tắc bổ sung phiên mã: T → A, A → U, C → G, tạo bộ ba mở đầu AUG.",
        },
    },
    {
        "topic_title": "Xác suất Thống kê & Phân phối Chuẩn Gauss",
        "author_id": 2,
        "title": "Bài 19: Bảng Galton, Phân phối Nhị thức và Đường cong Chuẩn Gauss",
        "duration_min": 25,
        "content_md": (
            "# Từ Phép thử Bernoulli đến Phân phối Chuẩn Gauss\n\n"
            "## 1. Phân phối Nhị thức trên Bảng Galton\n"
            "Mỗi viên bi thả qua $n$ hàng chốt có xác suất rẽ phải $p$ và rẽ trái $1 - p$. "
            "Xác suất rơi vào ống nghiệm thứ $k$ ($0 \\le k \\le n$) tuân theo phân phối Nhị thức $B(n, p)$:\n\n"
            "$$P(X = k) = \\binom{n}{k} p^k (1 - p)^{n - k}$$\n\n"
            "## 2. Kỳ vọng, Phương sai & Định lý Giới hạn Trung tâm\n"
            "$$\\mu = n p, \\qquad \\sigma = \\sqrt{n p (1 - p)}$$\n\n"
            "Khi số hàng chốt $n$ và số bi thả đủ lớn, phân bố cột thực nghiệm hội tụ về **đường cong hình chuông chuẩn Gauss** đối xứng quanh $\\mu$ (khi $p = 0{,}5$)."
        ),
        "engage_prompt": (
            "Khi thả hàng trăm viên bi ngẫu nhiên qua lưới đinh hình tam giác trên Bảng Galton, "
            "vì sao mỗi viên bi đi hoàn toàn ngẫu nhiên nhưng tập hợp tất cả các viên bi lại luôn xếp thành một hình chuông đối xứng hoàn mỹ?"
        ),
        "concept_check": {
            "question": "Trên Bảng Galton gồm $n = 10$ hàng chốt cân bằng ($p = 0{,}5$), ống nghiệm nào nhận được nhiều bi nhất theo kỳ vọng toán học $\\mu = np$?",
            "options": [
                "Ống số $0$ ở sát mép trái",
                "Ống số $5$ ở chính giữa",
                "Tất cả 11 ống đều có số bi bằng nhau",
            ],
            "correct_index": 1,
            "explanation": "Kỳ vọng $\\mu = 10 \\times 0{,}5 = 5$ và số đường đi $\\binom{10}{5} = 252$ lớn nhất tại ống chính giữa.",
        },
    },
    {
        "topic_title": "Điều khiển Tự động & Bộ điều khiển PID",
        "author_id": 2,
        "title": "Bài 20: Nguyên lý Bộ điều khiển Tự động PID trong Robotics",
        "duration_min": 30,
        "content_md": (
            "# Bộ Điều khiển Phản hồi Vòng kín PID\n\n"
            "## 1. Sai số điều khiển và ba thành phần P – I – D\n"
            "Gọi $e(t) = r - y(t)$ là sai số giữa giá trị mục tiêu (*Setpoint*) $r$ và độ cao đo được $y(t)$. "
            "Tín hiệu điều khiển $u(t)$ cấp cho động cơ Drone là tổng của 3 khâu:\n\n"
            "$$u(t) = K_p\\, e(t) + K_i \\int_0^t e(\\tau)\\,d\\tau + K_d \\frac{de(t)}{dt}$$\n\n"
            "## 2. Vai trò từng hệ số tinh chỉnh\n"
            "- **$K_p$ (Tỷ lệ):** Tăng phản ứng nhanh nhưng quá lớn sẽ gây dao động mạnh và **độ vọt lố (Overshoot)** cao.\n"
            "- **$K_i$ (Tích phân):** Tích lũy sai số theo thời gian giúp triệt tiêu hoàn toàn sai số xác lập (chống trọng lực / gió đều).\n"
            "- **$K_d$ (Vi phân):** Dự đoán xu hướng thay đổi sai số để hãm phanh kịp thời, giảm vọt lố và giúp hệ nhanh ổn định."
        ),
        "engage_prompt": (
            "Chiếc drone nông nghiệp đang bay phun thuốc ở độ cao mục tiêu $50\\text{ m}$ thì gặp cơn gió thổi mạnh từ trên xuống. "
            "Bộ điều khiển PID phải kết hợp 3 khâu P, I, D ra sao để drone nhanh chóng trở lại đúng $50\\text{ m}$ mà không giật lắc lên xuống?"
        ),
        "concept_check": {
            "question": "Trong bộ điều khiển PID giữ độ cao cho drone, thành phần nào đóng vai trò chính như 'bộ giảm xóc / phanh dự đoán' giúp hạn chế độ vọt lố (Overshoot)?",
            "options": [
                "Khâu Tỷ lệ ($K_p$)",
                "Khâu Vi phân ($K_d$)",
                "Chỉ cần tắt hoàn toàn cảm biến độ cao",
            ],
            "correct_index": 1,
            "explanation": "Khâu vi phân $K_d \\frac{de}{dt}$ phản ứng ngược lại tốc độ tiến gần đích, giúp hãm đà và giảm vọt lố hiệu quả.",
        },
    },
]

SIMULATION_SPECS_V5 = [
    (
        "Bài 17: Giao thoa sóng cơ hai nguồn kết hợp",
        "WAVE_INTERFERENCE",
        "Giao thoa Sóng cơ 2 Nguồn Kết hợp",
        {
            "wavelength_cm": {"min": 1.5, "max": 6.0, "default": 3.0},
            "source_dist_cm": {"min": 6.0, "max": 24.0, "default": 14.0},
            "phase_diff_deg": {"min": 0, "max": 180, "default": 0},
        },
        "Thay đổi bước sóng λ, khoảng cách hai nguồn và kéo trực tiếp điểm đo M bằng chuột để kiểm tra điều kiện cực đại và cực tiểu giao thoa.",
    ),
    (
        "Bài 18: Phiên mã DNA sang mRNA, Dịch mã & Đột biến điểm",
        "DNA_TRANSCRIPTION",
        "Phiên mã DNA → mRNA & Dịch mã Protein",
        {
            "dna_template": "TACGGCATGTTAACT",
            "mutation_pos": {"min": 0, "max": 24, "default": 0},
            "mutation_base": "NONE",
            "mutation_bases": ["NONE", "A", "T", "G", "C"],
        },
        "Nhập trình tự mạch gốc DNA (12–24 bazơ A, T, G, C) và thử gây đột biến điểm để quan sát sự biến đổi Codon và chuỗi Axit Amin.",
    ),
    (
        "Bài 19: Bảng Galton, Phân phối Nhị thức và Đường cong Chuẩn Gauss",
        "PROBABILITY_GALTON",
        "Bảng Galton & Phân phối Chuẩn Gauss",
        {
            "rows": {"min": 6, "max": 14, "default": 10},
            "prob_right": {"min": 0.2, "max": 0.8, "default": 0.5},
            "drop_rate": {"min": 1, "max": 10, "default": 6},
        },
        "Thả hàng trăm viên bi qua lưới chốt hình tam giác và đối chiếu thực nghiệm với đường cong phân phối lý thuyết Nhị thức / Chuẩn Gauss.",
    ),
    (
        "Bài 20: Nguyên lý Bộ điều khiển Tự động PID trong Robotics",
        "PID_CONTROLLER",
        "Bộ điều khiển Tự động PID (Drone Giữ độ cao)",
        {
            "kp": {"min": 0.0, "max": 10.0, "default": 3.2},
            "ki": {"min": 0.0, "max": 5.0, "default": 0.9},
            "kd": {"min": 0.0, "max": 5.0, "default": 1.6},
            "setpoint": {"min": 20, "max": 80, "default": 55},
        },
        "Tinh chỉnh hệ số Kp, Ki, Kd và tạo nhiễu gió đột ngột để tối ưu độ vọt lố (Overshoot %) và thời gian xác lập của drone giữ độ cao.",
    ),
]


def _recreate_simulations_table_20_types(conn: sqlite3.Connection) -> None:
    """Mở rộng CHECK(sim_type IN (...)) lên đủ 20 phòng mô phỏng bằng Table Recreation an toàn."""
    if not _table_exists(conn, "simulations"):
        return
    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'simulations'"
    ).fetchone()
    if row and row["sql"] and "PID_CONTROLLER" in row["sql"]:
        return

    allowed_sql = ", ".join(f"'{s}'" for s in TWENTY_SIM_TYPES)
    conn.commit()
    conn.execute("PRAGMA foreign_keys = OFF;")
    try:
        conn.execute("BEGIN IMMEDIATE;")
        conn.execute(
            f"""
            CREATE TABLE simulations_new (
                sim_id         INTEGER PRIMARY KEY AUTOINCREMENT,
                lesson_id      INTEGER NOT NULL UNIQUE REFERENCES lessons(lesson_id) ON DELETE CASCADE,
                sim_type       TEXT NOT NULL CHECK (sim_type IN ({allowed_sql})),
                title          TEXT NOT NULL,
                default_params TEXT NOT NULL,
                guide_text     TEXT
            )
            """
        )
        conn.execute(
            """
            INSERT INTO simulations_new (sim_id, lesson_id, sim_type, title, default_params, guide_text)
            SELECT sim_id, lesson_id, sim_type, title, default_params, guide_text
            FROM simulations
            """
        )
        conn.execute("DROP TABLE simulations;")
        conn.execute("ALTER TABLE simulations_new RENAME TO simulations;")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.execute("PRAGMA foreign_keys = ON;")

    fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
    if fk_issues:
        raise RuntimeError(f"Vi phạm khóa ngoại sau migration v5.0.0: {[dict(r) for r in fk_issues]}")


def _ensure_v5_ecosystem_seeded(conn: sqlite3.Connection) -> None:
    """Nạp idempotent 4 bài học 5E mới, 4 mô phỏng mới (đủ 20 Lab) và lớp học mẫu NCT-10A1."""
    if not (_table_exists(conn, "classrooms") and _table_exists(conn, "simulations")):
        return

    # Đợi đủ 16 bài học của V4.0 trước khi thêm Bài 17..20 để giữ nguyên thứ tự ID
    lesson16 = conn.execute(
        "SELECT lesson_id FROM lessons WHERE title = ?",
        ("Bài 16: Động học Thuận & Ngược Cánh tay Robot 2 Bậc tự do (2-DOF)",),
    ).fetchone()
    if not lesson16:
        return

    disc_map = {
        r["code"]: r["discipline_id"]
        for r in conn.execute("SELECT discipline_id, code FROM disciplines").fetchall()
    }

    # 1. Seed 4 chủ đề mới
    for subject_id, disc_code, title, grade, diff, goal, order in NEW_TOPICS_V5:
        exists = conn.execute(
            "SELECT topic_id FROM topics WHERE subject_id = ? AND title = ?",
            (subject_id, title),
        ).fetchone()
        if not exists:
            conn.execute(
                """
                INSERT INTO topics (subject_id, title, grade_level, difficulty, learning_goal, display_order, discipline_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (subject_id, title, grade, diff, goal, order, disc_map.get(disc_code)),
            )

    # 2. Seed 4 bài học 5E mới (Bài 17..20)
    for item in NEW_LESSONS_V5:
        topic_row = conn.execute(
            "SELECT topic_id FROM topics WHERE title = ?", (item["topic_title"],)
        ).fetchone()
        if not topic_row:
            continue
        exists = conn.execute(
            "SELECT lesson_id FROM lessons WHERE title = ?", (item["title"],)
        ).fetchone()
        if not exists:
            conn.execute(
                """
                INSERT INTO lessons (
                    topic_id, author_id, title, content_md, duration_min, status,
                    engage_prompt, concept_check_json
                )
                VALUES (?, ?, ?, ?, ?, 'PUBLISHED', ?, ?)
                """,
                (
                    topic_row["topic_id"],
                    item["author_id"],
                    item["title"],
                    item["content_md"],
                    item["duration_min"],
                    item["engage_prompt"],
                    json.dumps(item["concept_check"], ensure_ascii=False),
                ),
            )

    # 3. Seed 4 phòng mô phỏng mới nâng tổng số lên 20
    for lesson_title, sim_type, sim_title, params_obj, guide_text in SIMULATION_SPECS_V5:
        lrow = conn.execute(
            "SELECT lesson_id FROM lessons WHERE title = ?", (lesson_title,)
        ).fetchone()
        if not lrow:
            continue
        lid = lrow["lesson_id"]
        existing_sim = conn.execute(
            "SELECT sim_id FROM simulations WHERE lesson_id = ?", (lid,)
        ).fetchone()
        if not existing_sim:
            conn.execute(
                """
                INSERT INTO simulations (lesson_id, sim_type, title, default_params, guide_text)
                VALUES (?, ?, ?, ?, ?)
                """,
                (lid, sim_type, sim_title, json.dumps(params_obj, ensure_ascii=False), guide_text),
            )

    # 4. Seed lớp học mẫu NCT-10A1 kèm 3 học sinh mẫu, 2 nhiệm vụ & 1 chủ đề Q&A KaTeX
    teacher = conn.execute("SELECT user_id FROM users WHERE username = 'gv_phuc'").fetchone()
    if teacher:
        cls_row = conn.execute(
            "SELECT class_id FROM classrooms WHERE join_code = 'NCT-10A1'"
        ).fetchone()
        if not cls_row:
            cur = conn.execute(
                """
                INSERT INTO classrooms (teacher_id, discipline_id, name, join_code, grade_level, academic_year, description)
                VALUES (?, ?, ?, 'NCT-10A1', 10, '2026-2027', ?)
                """,
                (
                    teacher["user_id"],
                    disc_map.get("PHYSICS"),
                    "10A1 — Câu lạc bộ STEM Thực nghiệm",
                    "Lớp thực hành chuyên sâu Vật lý, Sinh học phân tử, Thuật toán và Robotics theo chương trình GDPT 2018.",
                ),
            )
            class_id = cur.lastrowid
        else:
            class_id = cls_row["class_id"]

        for uname in ("hs_nhu", "hs_khang", "hs_khanh"):
            u = conn.execute("SELECT user_id FROM users WHERE username = ?", (uname,)).fetchone()
            if u:
                conn.execute(
                    "INSERT OR IGNORE INTO classroom_members (class_id, user_id) VALUES (?, ?)",
                    (class_id, u["user_id"]),
                )

        # 2 nhiệm vụ mẫu của lớp NCT-10A1
        existing_a = conn.execute(
            "SELECT COUNT(*) AS c FROM class_assignments WHERE class_id = ?", (class_id,)
        ).fetchone()["c"]
        if existing_a == 0:
            wave_sim = conn.execute(
                "SELECT sim_id, lesson_id FROM simulations WHERE sim_type = 'WAVE_INTERFERENCE' LIMIT 1"
            ).fetchone()
            conn.execute(
                """
                INSERT INTO class_assignments (class_id, title, instructions, lesson_id, sim_id, quiz_id, due_at, created_by)
                VALUES (?, ?, ?, 1, 1, 1, '2026-12-20 23:59:00', ?)
                """,
                (
                    class_id,
                    "Nhiệm vụ 1: Kiểm chứng hai góc phụ nhau trên Phòng Lab Ném xiên",
                    "Đọc bài 5E Chuyển động ném xiên, đo tối thiểu 3 điểm trên Canvas (30°, 45°, 60°) và hoàn thành bài kiểm tra.",
                    teacher["user_id"],
                ),
            )
            conn.execute(
                """
                INSERT INTO class_assignments (class_id, title, instructions, lesson_id, sim_id, quiz_id, due_at, created_by)
                VALUES (?, ?, ?, ?, ?, NULL, '2026-12-28 23:59:00', ?)
                """,
                (
                    class_id,
                    "Nhiệm vụ 2: Khảo sát cực đại giao thoa sóng 2 nguồn kết hợp",
                    "Mở mô phỏng Giao thoa sóng cơ, kéo điểm đo M tìm vị trí cực đại bậc k = 2 và nộp ghi chú kết luận.",
                    wave_sim["lesson_id"] if wave_sim else 17,
                    wave_sim["sim_id"] if wave_sim else 17,
                    teacher["user_id"],
                ),
            )

        # 1 chủ đề hỏi đáp KaTeX mẫu kèm câu trả lời đã được giáo viên xác nhận chuẩn
        existing_d = conn.execute(
            "SELECT COUNT(*) AS c FROM class_discussions WHERE class_id = ?", (class_id,)
        ).fetchone()["c"]
        nhu = conn.execute("SELECT user_id FROM users WHERE username = 'hs_nhu'").fetchone()
        khang = conn.execute("SELECT user_id FROM users WHERE username = 'hs_khang'").fetchone()
        if existing_d == 0 and nhu:
            cur_p = conn.execute(
                """
                INSERT INTO class_discussions (class_id, user_id, title, content_md, is_resolved)
                VALUES (?, ?, ?, ?, 1)
                """,
                (
                    class_id,
                    nhu["user_id"],
                    "Vì sao góc $30^\\circ$ và $60^\\circ$ lại cho cùng tầm ném xa $L$?",
                    "Em thử chạy mô phỏng Ném xiên với $v_0 = 30\\text{ m/s}$ ở hai góc $30^\\circ$ và $60^\\circ$ thì thấy đều rơi trúng cùng một vị trí $L$, dù độ cao cực đại $H$ khác hẳn nhau. Các bạn và thầy giải thích giúp em bằng công thức với ạ!",
                ),
            )
            post_id = cur_p.lastrowid
            if khang:
                conn.execute(
                    """
                    INSERT INTO class_discussion_replies (post_id, user_id, content_md, is_verified_answer)
                    VALUES (?, ?, ?, 1)
                    """,
                    (
                        post_id,
                        khang["user_id"],
                        "Vì tầm ném xa được tính bằng $$L = \\frac{v_0^2 \\sin(2\\alpha)}{g}$$ nên khi $\\alpha_1 = 30^\\circ$ và $\\alpha_2 = 60^\\circ$, ta có $\\sin(60^\\circ) = \\sin(120^\\circ) = \\frac{\\sqrt{3}}{2}$, dẫn tới tầm xa $L$ hoàn toàn bằng nhau!",
                    ),
                )


def _migration_v5_0_0_ecosystem(conn: sqlite3.Connection) -> None:
    conn.executescript(V5_TABLES_DDL)
    _recreate_simulations_table_20_types(conn)
    _ensure_v5_ecosystem_seeded(conn)


# =========================================================================
# MIGRATION V5.1.0: CHUẨN HÓA GDPT 2018, CẤU TRÚC ĐỀ THI 2025 & THÔNG TƯ 22
# =========================================================================
LESSON_V5_1_COLUMNS = [
    ("semester", "INTEGER NOT NULL DEFAULT 1 CHECK (semester IN (1, 2))"),
    (
        "curriculum_track",
        "TEXT NOT NULL DEFAULT 'CORE' CHECK (curriculum_track IN ('CORE', 'ELECTIVE_TOPIC', 'STEM_CLUB'))",
    ),
    ("yccd_code", "TEXT"),
    ("yccd_text", "TEXT"),
    ("textbook_map_json", "TEXT"),
    ("periods_count", "INTEGER NOT NULL DEFAULT 2 CHECK (periods_count BETWEEN 1 AND 10)"),
    ("linked_sim_id", "INTEGER REFERENCES simulations(sim_id) ON DELETE SET NULL"),
]

QUIZ_V5_1_COLUMNS = [
    ("grade_level", "INTEGER NOT NULL DEFAULT 10 CHECK (grade_level BETWEEN 6 AND 12)"),
    ("semester", "INTEGER NOT NULL DEFAULT 1 CHECK (semester IN (1, 2))"),
    (
        "assessment_type",
        "TEXT NOT NULL DEFAULT 'TX' CHECK (assessment_type IN ('TX', 'GK', 'CK', 'PRACTICE'))",
    ),
    (
        "exam_format",
        "TEXT NOT NULL DEFAULT 'STANDARD_2025' CHECK (exam_format IN ('STANDARD_2025', 'CLASSIC'))",
    ),
]

CLASS_ASSIGNMENT_V5_1_COLUMNS = [
    ("semester", "INTEGER NOT NULL DEFAULT 1 CHECK (semester IN (1, 2))"),
    (
        "assessment_type",
        "TEXT NOT NULL DEFAULT 'TX' CHECK (assessment_type IN ('TX', 'GK', 'CK', 'PRACTICE'))",
    ),
]

V5_1_TABLES_DDL = """
CREATE TABLE IF NOT EXISTS classroom_manual_grades (
    grade_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    class_id        INTEGER NOT NULL REFERENCES classrooms(class_id) ON DELETE CASCADE,
    user_id         INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    semester        INTEGER NOT NULL DEFAULT 1 CHECK (semester IN (1, 2)),
    assessment_type TEXT NOT NULL DEFAULT 'TX' CHECK (assessment_type IN ('TX', 'GK', 'CK')),
    score           REAL NOT NULL CHECK (score BETWEEN 0.0 AND 10.0),
    title           TEXT NOT NULL,
    note            TEXT,
    graded_by       INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_manual_grades_class_sem ON classroom_manual_grades(class_id, semester, user_id);
CREATE INDEX IF NOT EXISTS idx_lessons_sem_track ON lessons(semester, curriculum_track);
CREATE INDEX IF NOT EXISTS idx_quizzes_grade_sem ON quizzes(grade_level, semester, assessment_type);
"""


def _recreate_questions_table_v5_1(conn: sqlite3.Connection) -> None:
    """Mở rộng bảng questions hỗ trợ TRUE_FALSE_GROUP, exam_part và sub_items_json bằng Table Recreation an toàn."""
    if not _table_exists(conn, "questions"):
        return
    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'questions'"
    ).fetchone()
    if row and row["sql"] and "TRUE_FALSE_GROUP" in row["sql"]:
        _ensure_columns(
            conn,
            "questions",
            [
                ("exam_part", "INTEGER NOT NULL DEFAULT 1 CHECK (exam_part IN (1, 2, 3))"),
                ("sub_items_json", "TEXT"),
            ],
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_questions_quiz_id ON questions(quiz_id);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_questions_quiz_diff ON questions(quiz_id, difficulty);")
        return

    # Đảm bảo các cột v2/v3 tồn tại trước khi sao chép sang questions_new
    _ensure_columns(conn, "questions", QUESTION_V2_COLUMNS)
    _ensure_columns(conn, "questions", QUESTION_V3_COLUMNS)

    # PRAGMA foreign_keys chỉ có hiệu lực khi chạy ngoài giao dịch đang mở
    conn.commit()
    conn.execute("PRAGMA foreign_keys = OFF;")
    try:
        conn.execute("BEGIN IMMEDIATE;")
        conn.execute(
            """
            CREATE TABLE questions_new (
                question_id         INTEGER PRIMARY KEY AUTOINCREMENT,
                quiz_id             INTEGER      NOT NULL REFERENCES quizzes(quiz_id) ON DELETE CASCADE,
                content             TEXT         NOT NULL,
                option_a            VARCHAR(255) NOT NULL,
                option_b            VARCHAR(255) NOT NULL,
                option_c            VARCHAR(255) NOT NULL,
                option_d            VARCHAR(255) NOT NULL,
                correct_option      CHAR(1)      NOT NULL CHECK (correct_option IN ('A', 'B', 'C', 'D')),
                difficulty          VARCHAR(20)  NOT NULL DEFAULT 'MEDIUM'
                                    CHECK (difficulty IN ('EASY', 'MEDIUM', 'HARD')),
                weight              REAL         NOT NULL DEFAULT 1.0 CHECK (weight > 0),
                explanation         TEXT         NOT NULL,
                question_type       TEXT         NOT NULL DEFAULT 'MCQ'
                                    CHECK (question_type IN ('MCQ', 'NUMERIC', 'FILL_BLANK', 'TRUE_FALSE', 'TRUE_FALSE_GROUP')),
                expected_answer     TEXT,
                tolerance           REAL         DEFAULT 0.01 CHECK (tolerance IS NULL OR tolerance >= 0),
                unit                TEXT,
                hint                TEXT,
                bloom_level         TEXT         NOT NULL DEFAULT 'UNDERSTAND'
                                    CHECK (bloom_level IN ('REMEMBER', 'UNDERSTAND', 'APPLY', 'ANALYZE')),
                socratic_hints_json TEXT,
                exam_part           INTEGER      NOT NULL DEFAULT 1 CHECK (exam_part IN (1, 2, 3)),
                sub_items_json      TEXT
            )
            """
        )
        conn.execute(
            """
            INSERT INTO questions_new (
                question_id, quiz_id, content, option_a, option_b, option_c, option_d,
                correct_option, difficulty, weight, explanation,
                question_type, expected_answer, tolerance, unit, hint,
                bloom_level, socratic_hints_json, exam_part, sub_items_json
            )
            SELECT
                question_id, quiz_id, content, option_a, option_b, option_c, option_d,
                correct_option, difficulty, weight, explanation,
                COALESCE(question_type, 'MCQ'), expected_answer, tolerance, unit, hint,
                COALESCE(bloom_level, 'UNDERSTAND'), socratic_hints_json,
                CASE
                    WHEN COALESCE(question_type, 'MCQ') = 'MCQ' THEN 1
                    WHEN question_type IN ('TRUE_FALSE', 'TRUE_FALSE_GROUP') THEN 2
                    ELSE 3
                END,
                NULL
            FROM questions
            """
        )
        conn.execute("DROP TABLE questions;")
        conn.execute("ALTER TABLE questions_new RENAME TO questions;")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_questions_quiz_diff ON questions(quiz_id, difficulty);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_questions_quiz_id ON questions(quiz_id);")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.execute("PRAGMA foreign_keys = ON;")

    fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
    if fk_issues:
        raise RuntimeError(f"Vi phạm khóa ngoại sau migration v5.1.0: {[dict(r) for r in fk_issues]}")


def _ensure_v5_1_gdpt2018_seeded(conn: sqlite3.Connection) -> None:
    if not (_table_exists(conn, "classroom_manual_grades") and _table_exists(conn, "questions")):
        return
    from app.core.seed_v5_1_gdpt2018 import seed_v5_1_gdpt2018_content

    seed_v5_1_gdpt2018_content(conn)


def _migration_v5_1_0_gdpt2018_tt22_exam2025(conn: sqlite3.Connection) -> None:
    _ensure_columns(conn, "lessons", LESSON_V5_1_COLUMNS)
    _ensure_columns(conn, "quizzes", QUIZ_V5_1_COLUMNS)
    _ensure_columns(conn, "class_assignments", CLASS_ASSIGNMENT_V5_1_COLUMNS)
    _recreate_questions_table_v5_1(conn)
    conn.executescript(V5_1_TABLES_DDL)
    _ensure_v5_1_gdpt2018_seeded(conn)


def _migration_v5_2_0_student_grade_profile(conn: sqlite3.Connection) -> None:
    """Thêm users.preferred_textbook (idempotent) để học sinh tự lưu bộ SGK đang dùng."""
    _ensure_columns(
        conn,
        "users",
        [
            (
                "preferred_textbook",
                "TEXT NOT NULL DEFAULT 'KNTT' CHECK(preferred_textbook IN ('KNTT', 'CTST', 'CD'))",
            )
        ],
    )
    fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
    if fk_issues:
        raise RuntimeError(f"Vi phạm khóa ngoại sau migration v5.2.0: {[dict(r) for r in fk_issues]}")


V6_0_CODING_TABLES_DDL = """
CREATE TABLE IF NOT EXISTS coding_tracks (
    track_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    slug         TEXT NOT NULL UNIQUE,
    name         TEXT NOT NULL,
    category     TEXT NOT NULL CHECK(category IN ('LANGUAGE', 'WEB_UI')),
    tagline      TEXT NOT NULL,
    accent_color TEXT NOT NULL,
    sort_order   INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS coding_lessons (
    lesson_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    track_id         INTEGER NOT NULL REFERENCES coding_tracks(track_id) ON DELETE CASCADE,
    slug             TEXT NOT NULL UNIQUE,
    level_code       TEXT NOT NULL CHECK(level_code IN ('PRIMARY', 'MIDDLE', 'HIGH', 'UNIVERSITY')),
    order_index      INTEGER NOT NULL DEFAULT 1,
    title            TEXT NOT NULL,
    duration_min     INTEGER NOT NULL DEFAULT 20,
    summary          TEXT NOT NULL,
    diagram_type     TEXT NOT NULL,
    theory_md        TEXT NOT NULL,
    example_code     TEXT NOT NULL,
    trace_steps_json TEXT NOT NULL DEFAULT '[]',
    why_written      TEXT NOT NULL,
    why_output       TEXT NOT NULL,
    common_pitfall   TEXT NOT NULL,
    starter_html     TEXT NOT NULL DEFAULT '',
    starter_css      TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS coding_exercises (
    exercise_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    lesson_id             INTEGER NOT NULL REFERENCES coding_lessons(lesson_id) ON DELETE CASCADE,
    order_index           INTEGER NOT NULL DEFAULT 1,
    exercise_type         TEXT NOT NULL CHECK(exercise_type IN ('PREDICT_OUTPUT', 'FILL_CODE', 'FIX_BUG', 'HTML_CSS_LIVE')),
    prompt_md             TEXT NOT NULL,
    starter_code          TEXT NOT NULL DEFAULT '',
    expected_answers_json TEXT NOT NULL DEFAULT '[]',
    validation_rules_json TEXT NOT NULL DEFAULT '{}',
    hint_text             TEXT NOT NULL DEFAULT '',
    solution_code         TEXT NOT NULL,
    why_solution          TEXT NOT NULL,
    why_result            TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS coding_progress (
    progress_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id               INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    lesson_id             INTEGER NOT NULL REFERENCES coding_lessons(lesson_id) ON DELETE CASCADE,
    is_completed          INTEGER NOT NULL DEFAULT 0 CHECK(is_completed IN (0, 1)),
    solved_exercises_json TEXT NOT NULL DEFAULT '[]',
    updated_at            DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, lesson_id)
);

CREATE INDEX IF NOT EXISTS idx_coding_lessons_track_level
    ON coding_lessons(track_id, level_code, order_index);
CREATE INDEX IF NOT EXISTS idx_coding_exercises_lesson
    ON coding_exercises(lesson_id, order_index);
CREATE INDEX IF NOT EXISTS idx_coding_progress_user
    ON coding_progress(user_id, lesson_id);
"""


def _ensure_v6_0_coding_seeded(conn: sqlite3.Connection) -> None:
    if not (_table_exists(conn, "coding_tracks") and _table_exists(conn, "coding_lessons")):
        return
    from app.core.seed_v6_0_coding_academy import seed_v6_0_coding_academy

    seed_v6_0_coding_academy(conn)


def _migration_v6_0_0_coding_academy(conn: sqlite3.Connection) -> None:
    """Tạo 4 bảng 3NF độc lập cho Phân hệ Học Lập trình V6.0 và nạp 5 nhánh / 20 bài học."""
    conn.executescript(V6_0_CODING_TABLES_DDL)
    _ensure_v6_0_coding_seeded(conn)
    fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
    if fk_issues:
        raise RuntimeError(f"Vi phạm khóa ngoại sau migration v6.0.0: {[dict(r) for r in fk_issues]}")


V6_1_ENGLISH_TABLES_DDL = """
CREATE TABLE IF NOT EXISTS english_tracks (
    track_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    slug         TEXT NOT NULL UNIQUE,
    name         TEXT NOT NULL,
    category     TEXT NOT NULL CHECK(category IN ('K12', 'COMMUNICATION', 'CERTIFICATE')),
    tagline      TEXT NOT NULL,
    accent_color TEXT NOT NULL,
    sort_order   INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS english_lessons (
    lesson_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    track_id             INTEGER NOT NULL REFERENCES english_tracks(track_id) ON DELETE CASCADE,
    slug                 TEXT NOT NULL UNIQUE,
    level_code           TEXT NOT NULL,
    grade_number         INTEGER NULL CHECK(grade_number IS NULL OR grade_number BETWEEN 1 AND 12),
    cert_code            TEXT NULL CHECK(cert_code IS NULL OR cert_code IN ('IELTS', 'TOEIC', 'VSTEP', 'CAMBRIDGE')),
    cefr_level           TEXT NOT NULL,
    order_index          INTEGER NOT NULL DEFAULT 1,
    title                TEXT NOT NULL,
    duration_min         INTEGER NOT NULL DEFAULT 20,
    summary              TEXT NOT NULL,
    vocab_json           TEXT NOT NULL DEFAULT '[]',
    grammar_md           TEXT NOT NULL,
    formula_json         TEXT NOT NULL DEFAULT '[]',
    dialogue_json        TEXT NOT NULL DEFAULT '[]',
    common_mistakes_json TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS english_exercises (
    exercise_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    lesson_id             INTEGER NOT NULL REFERENCES english_lessons(lesson_id) ON DELETE CASCADE,
    order_index           INTEGER NOT NULL DEFAULT 1,
    exercise_type         TEXT NOT NULL CHECK(exercise_type IN ('MCQ', 'FILL_BLANK', 'SENTENCE_ORDER', 'LISTEN_PICK')),
    prompt_text           TEXT NOT NULL,
    audio_text            TEXT NOT NULL DEFAULT '',
    options_json          TEXT NOT NULL DEFAULT '[]',
    expected_answers_json TEXT NOT NULL DEFAULT '[]',
    hint_text             TEXT NOT NULL DEFAULT '',
    why_correct           TEXT NOT NULL,
    grammar_tip           TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS english_progress (
    progress_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id               INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    lesson_id             INTEGER NOT NULL REFERENCES english_lessons(lesson_id) ON DELETE CASCADE,
    is_completed          INTEGER NOT NULL DEFAULT 0 CHECK(is_completed IN (0, 1)),
    solved_exercises_json TEXT NOT NULL DEFAULT '[]',
    updated_at            DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, lesson_id)
);

CREATE TABLE IF NOT EXISTS english_user_prefs (
    user_id           INTEGER PRIMARY KEY REFERENCES users(user_id) ON DELETE CASCADE,
    selected_category TEXT NOT NULL DEFAULT 'K12' CHECK(selected_category IN ('K12', 'COMMUNICATION', 'CERTIFICATE')),
    k12_grade         INTEGER NOT NULL DEFAULT 8 CHECK(k12_grade BETWEEN 1 AND 12),
    comm_level        TEXT NOT NULL DEFAULT 'ZERO' CHECK(comm_level IN ('ZERO', 'BASIC', 'CONVERSATIONAL', 'CONFIDENT')),
    target_cert       TEXT NOT NULL DEFAULT 'IELTS' CHECK(target_cert IN ('IELTS', 'TOEIC', 'VSTEP', 'CAMBRIDGE')),
    accent            TEXT NOT NULL DEFAULT 'en-US' CHECK(accent IN ('en-US', 'en-GB')),
    updated_at        DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_english_lessons_filter
    ON english_lessons(track_id, grade_number, cert_code, level_code, order_index);
CREATE INDEX IF NOT EXISTS idx_english_exercises_lesson
    ON english_exercises(lesson_id, order_index);
CREATE INDEX IF NOT EXISTS idx_english_progress_user
    ON english_progress(user_id, lesson_id);
"""


def _ensure_v6_1_english_seeded(conn: sqlite3.Connection) -> None:
    if not (_table_exists(conn, "english_tracks") and _table_exists(conn, "english_lessons")):
        return
    from app.core.seed_v6_1_english_studio import seed_v6_1_english_studio

    seed_v6_1_english_studio(conn)


def _migration_v6_1_0_english_studio(conn: sqlite3.Connection) -> None:
    """Tạo 5 bảng 3NF độc lập cho English Studio V6.1 và nạp 20 bài học / 60 bài tập Tiếng Anh."""
    conn.executescript(V6_1_ENGLISH_TABLES_DDL)
    _ensure_v6_1_english_seeded(conn)
    fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
    if fk_issues:
        raise RuntimeError(f"Vi phạm khóa ngoại sau migration v6.1.0: {[dict(r) for r in fk_issues]}")


V7_0_ML_DOCS_SPEAKING_DDL = """
CREATE TABLE IF NOT EXISTS ml_training_runs (
    run_id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    model_version            TEXT NOT NULL,
    algorithm_summary        TEXT NOT NULL,
    dataset_size             INTEGER NOT NULL,
    train_size               INTEGER NOT NULL,
    test_size                INTEGER NOT NULL,
    accuracy                 REAL NOT NULL,
    macro_f1                 REAL NOT NULL,
    precision_macro          REAL NOT NULL,
    recall_macro             REAL NOT NULL,
    cv_f1_mean               REAL NOT NULL,
    score_mae                REAL NOT NULL,
    score_rmse               REAL NOT NULL,
    score_r2                 REAL NOT NULL,
    confusion_matrix_json    TEXT NOT NULL,
    feature_importances_json TEXT NOT NULL,
    trained_by               INTEGER NULL REFERENCES users(user_id) ON DELETE SET NULL,
    created_at               DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS study_documents (
    doc_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    filename        TEXT NOT NULL,
    file_type       TEXT NOT NULL CHECK(file_type IN ('PDF', 'DOCX', 'TXT', 'MD', 'TEXT')),
    word_count      INTEGER NOT NULL DEFAULT 0,
    subject_tag     TEXT NULL,
    raw_excerpt     TEXT NULL,
    summary_json    TEXT NOT NULL,
    flashcards_json TEXT NOT NULL,
    quiz_json       TEXT NOT NULL,
    ai_source       TEXT NOT NULL,
    sm2_imported    INTEGER NOT NULL DEFAULT 0 CHECK(sm2_imported IN (0, 1)),
    created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS english_speaking_attempts (
    attempt_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id            INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    lesson_id          INTEGER NULL REFERENCES english_lessons(lesson_id) ON DELETE SET NULL,
    target_sentence    TEXT NOT NULL,
    spoken_text        TEXT NOT NULL,
    accuracy_pct       REAL NOT NULL CHECK(accuracy_pct BETWEEN 0 AND 100),
    completeness_pct   REAL NOT NULL CHECK(completeness_pct BETWEEN 0 AND 100),
    word_analysis_json TEXT NOT NULL,
    accent             TEXT NOT NULL DEFAULT 'en-US',
    created_at         DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_study_documents_user ON study_documents(user_id, doc_id DESC);
CREATE INDEX IF NOT EXISTS idx_speaking_attempts_user ON english_speaking_attempts(user_id, attempt_id DESC);
"""


def _migration_v7_0_0_ml_docs_speaking(conn: sqlite3.Connection) -> None:
    """Tạo 3 bảng 3NF độc lập cho Lõi ML tự huấn luyện, Tài liệu AI và Luyện nói Tiếng Anh V7.0."""
    conn.executescript(V7_0_ML_DOCS_SPEAKING_DDL)
    fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
    if fk_issues:
        raise RuntimeError(f"Vi phạm khóa ngoại sau migration v7.0.0: {[dict(r) for r in fk_issues]}")


def _ensure_v7_3_demo_personas_seeded(conn: sqlite3.Connection) -> None:
    """Nạp idempotent 6 hồ sơ học sinh demo đa học lực V7.3 sau khi đủ học liệu và lớp học NCT-10A1."""
    from app.core.seed_v7_3_demo_personas import seed_demo_personas

    seed_demo_personas(conn)


def _migration_v7_3_0_demo_personas(conn: sqlite3.Connection) -> None:
    """Migration V7.3: Bổ sung 6 tài khoản học sinh đa học lực gắn lớp NCT-10A1 và kiểm tra toàn vẹn FK."""
    _ensure_v7_3_demo_personas_seeded(conn)
    fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
    if fk_issues:
        raise RuntimeError(f"Vi phạm khóa ngoại sau migration v7.3.0: {[dict(r) for r in fk_issues]}")


ML_TRAINING_RUNS_V8_COLUMNS = [
    ("roc_auc_ovr", "REAL"),
    ("benchmarks_json", "TEXT"),
    ("per_class_json", "TEXT"),
    ("selected_classifier", "TEXT"),
    ("selected_regressor", "TEXT"),
]


def _migration_v8_0_0_ml_benchmark_rag(conn: sqlite3.Connection) -> None:
    """Migration V8.0-A: Mở rộng ml_training_runs lưu AutoML Benchmark, ROC-AUC OvR & Per-Class metrics."""
    _ensure_columns(conn, "ml_training_runs", ML_TRAINING_RUNS_V8_COLUMNS)
    fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
    if fk_issues:
        raise RuntimeError(f"Vi phạm khóa ngoại sau migration v8.0.0: {[dict(r) for r in fk_issues]}")


V8_0_1_WRITING_TABLE_DDL = """
CREATE TABLE IF NOT EXISTS english_writing_submissions (
    submission_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    exam_type       TEXT NOT NULL CHECK(exam_type IN ('IELTS_TASK2', 'VSTEP_LETTER', 'VSTEP_ESSAY', 'THPT_PARAGRAPH', 'CUSTOM')),
    prompt_title    TEXT NOT NULL,
    essay_text      TEXT NOT NULL,
    word_count      INTEGER NOT NULL CHECK(word_count > 0),
    overall_score   REAL NOT NULL CHECK(overall_score BETWEEN 0 AND 10),
    criteria_json   TEXT NOT NULL,
    feedback_json   TEXT NOT NULL,
    ai_source       TEXT NOT NULL,
    created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_writing_submissions_user
    ON english_writing_submissions(user_id, submission_id DESC);
"""


def _ensure_v8_0_b_content_seeded(conn: sqlite3.Connection) -> bool:
    """Nạp idempotent kho học liệu mở rộng V8.0-B (50 bài 5E, 21 đề 2025, 30 bài Coding, 30 bài English)."""
    if not (_table_exists(conn, "disciplines") and _table_exists(conn, "lessons") and _table_exists(conn, "quizzes")):
        return False
    from app.core.seed_v8_0_b_stem_expansion import seed_v8_0_b_stem_expansion

    changed = bool(seed_v8_0_b_stem_expansion(conn))

    if _table_exists(conn, "coding_lessons") and _table_exists(conn, "english_lessons"):
        from app.core.seed_v8_0_b_coding_english import seed_v8_0_b_coding_english

        seed_v8_0_b_coding_english(conn)
    return changed


def _migration_v8_0_1_content_writing_integration(conn: sqlite3.Connection) -> None:
    """Migration V8.0-B: Tạo bảng english_writing_submissions, bơm kho học liệu đa môn, chuẩn hóa hs_nhu lớp 8 & làm mới RAG."""
    conn.executescript(V8_0_1_WRITING_TABLE_DDL)
    _ensure_v8_0_b_content_seeded(conn)
    # Đồng bộ lại khối lớp mặc định cho hs_nhu đúng 1 lần trong migration để khớp nhãn "Mặc định • Lớp 8"
    if _table_exists(conn, "users"):
        conn.execute(
            "UPDATE users SET grade_level = 8, preferred_textbook = 'KNTT' WHERE username = 'hs_nhu'"
        )
    fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
    if fk_issues:
        raise RuntimeError(f"Vi phạm khóa ngoại sau migration v8.0.1: {[dict(r) for r in fk_issues]}")


V8_0_2_FOCUS_TABLE_DDL = """
CREATE TABLE IF NOT EXISTS focus_sessions (
    session_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    mode_label      TEXT NOT NULL CHECK(mode_label IN ('POMODORO_25','DEEP_50','SPRINT_15','CUSTOM')),
    focus_minutes   INTEGER NOT NULL CHECK(focus_minutes BETWEEN 5 AND 180),
    subject_tag     TEXT,
    goal_text       TEXT,
    tasks_completed INTEGER NOT NULL DEFAULT 0,
    status          TEXT NOT NULL DEFAULT 'COMPLETED' CHECK(status IN ('COMPLETED','ABANDONED')),
    xp_awarded      INTEGER NOT NULL DEFAULT 0,
    completed_at    DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_focus_sessions_user_completed
    ON focus_sessions(user_id, completed_at DESC);
"""


def _ensure_v8_0_c_focus_seeded(conn: sqlite3.Connection) -> bool:
    """Seed idempotent 2–4 phiên Pomodoro mẫu trong 14 ngày gần nhất cho hs_xuatsac, hs_kha, hs_chuyencode."""
    if not (_table_exists(conn, "focus_sessions") and _table_exists(conn, "users")):
        return False

    from datetime import datetime, timedelta

    now = datetime.now()
    demo_seeds = {
        "hs_xuatsac": [
            ("DEEP_50", 50, "Vật lý", "Giải trọn bộ 3 bài toán Dao động điều hòa & Con lắc đơn", 3, 35, 1),
            ("POMODORO_25", 25, "Toán học Ứng dụng", "Ôn tập tích phân & ứng dụng tính diện tích hình phẳng", 2, 20, 3),
            ("DEEP_50", 50, "Tin học & Thuật toán", "Luyện đồ thị BFS/DFS và tối ưu độ phức tạp", 4, 35, 5),
            ("POMODORO_25", 25, "Tiếng Anh", "Viết bài IELTS Task 2 chủ đề AI trong giáo dục", 2, 20, 8),
        ],
        "hs_kha": [
            ("POMODORO_25", 25, "Sinh học", "Ôn sơ đồ lai Mendel và kiểm định tỷ lệ phân ly 3:1", 2, 20, 2),
            ("POMODORO_25", 25, "Hóa học", "Thực hành bài tập chuẩn độ Axit–Bazơ và thang pH", 3, 20, 4),
            ("SPRINT_15", 15, "Tiếng Anh", "Luyện phát âm 10 câu giao tiếp học thuật STEM", 2, 20, 9),
        ],
        "hs_chuyencode": [
            ("DEEP_50", 50, "Học Lập trình", "Hoàn thiện chuỗi bài tập con trỏ C++ và đệ quy Python", 4, 35, 1),
            ("POMODORO_25", 25, "Cơ khí & Robotics", "Kiểm chứng bài toán động học ngược cánh tay robot 2-DOF", 2, 20, 4),
            ("POMODORO_25", 25, "Toán học Ứng dụng", "Ôn tập tổ hợp và xác suất phân phối nhị thức", 2, 20, 7),
        ],
    }

    inserted = False
    for username, sessions in demo_seeds.items():
        u_row = conn.execute(
            "SELECT user_id FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        if not u_row:
            continue
        uid = int(u_row["user_id"])
        existing_cnt = int(
            conn.execute(
                "SELECT COUNT(*) AS c FROM focus_sessions WHERE user_id = ?",
                (uid,),
            ).fetchone()["c"]
        )
        if existing_cnt > 0:
            continue
        for mode_label, mins, subj, goal, tasks_done, xp_val, days_ago in sessions:
            ts = (now - timedelta(days=days_ago)).replace(hour=19, minute=30, second=0, microsecond=0)
            conn.execute(
                """
                INSERT INTO focus_sessions (
                    user_id, mode_label, focus_minutes, subject_tag,
                    goal_text, tasks_completed, status, xp_awarded, completed_at
                )
                VALUES (?, ?, ?, ?, ?, ?, 'COMPLETED', ?, ?)
                """,
                (uid, mode_label, mins, subj, goal, tasks_done, xp_val, ts.strftime("%Y-%m-%d %H:%M:%S")),
            )
            inserted = True
    return inserted


def _migration_v8_0_2_focus_studio(conn: sqlite3.Connection) -> None:
    """Migration V8.0-C: Tạo bảng 3NF focus_sessions cho Phòng Tập trung Pomodoro và seed dữ liệu mẫu demo."""
    conn.executescript(V8_0_2_FOCUS_TABLE_DDL)
    _ensure_v8_0_c_focus_seeded(conn)
    fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
    if fk_issues:
        raise RuntimeError(f"Vi phạm khóa ngoại sau migration v8.0.2: {[dict(r) for r in fk_issues]}")


V8_1_0_PANDO_TUTOR_DDL = """
CREATE TABLE IF NOT EXISTS tutor_messages (
    msg_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id           INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    role              TEXT NOT NULL CHECK(role IN ('user','assistant')),
    content           TEXT NOT NULL,
    intent            TEXT,
    confidence        REAL,
    pando_mood        TEXT DEFAULT 'wave',
    action_links_json TEXT,
    citations_json    TEXT,
    current_route     TEXT,
    ai_source         TEXT,
    created_at        DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS tutor_study_plans (
    plan_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    title         TEXT NOT NULL,
    duration_days INTEGER NOT NULL CHECK(duration_days BETWEEN 1 AND 30),
    goal_focus    TEXT,
    summary_vi    TEXT,
    is_active     INTEGER NOT NULL DEFAULT 1,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS tutor_plan_items (
    item_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    plan_id           INTEGER NOT NULL REFERENCES tutor_study_plans(plan_id) ON DELETE CASCADE,
    day_number        INTEGER NOT NULL CHECK(day_number BETWEEN 1 AND 30),
    task_title        TEXT NOT NULL,
    task_detail       TEXT,
    estimated_minutes INTEGER NOT NULL DEFAULT 15,
    target_route      TEXT,
    is_completed      INTEGER NOT NULL DEFAULT 0,
    completed_at      DATETIME
);

CREATE INDEX IF NOT EXISTS idx_tutor_messages_user ON tutor_messages(user_id, msg_id DESC);
CREATE INDEX IF NOT EXISTS idx_tutor_plans_user_active ON tutor_study_plans(user_id, is_active, plan_id DESC);
CREATE INDEX IF NOT EXISTS idx_tutor_plan_items_plan ON tutor_plan_items(plan_id, day_number, item_id);
"""


def _migration_v8_1_0_pando_ai_tutor(conn: sqlite3.Connection) -> None:
    """Migration V8.1: Tạo 3 bảng 3NF cho Gia sư AI Toàn năng Pando (tutor_messages, tutor_study_plans, tutor_plan_items)."""
    conn.executescript(V8_1_0_PANDO_TUTOR_DDL)
    fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
    if fk_issues:
        raise RuntimeError(f"Vi phạm khóa ngoại sau migration v8.1.0: {[dict(r) for r in fk_issues]}")


V8_2_0_PANDO_AGENTIC_ACTIVE_LEARNING_DDL = """
CREATE TABLE IF NOT EXISTS tutor_feedback (
    feedback_id INTEGER PRIMARY KEY AUTOINCREMENT,
    msg_id      INTEGER NOT NULL REFERENCES tutor_messages(msg_id) ON DELETE CASCADE,
    user_id     INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    rating      INTEGER NOT NULL CHECK(rating IN (-1, 1)),
    comment     TEXT,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(msg_id, user_id)
);

CREATE TABLE IF NOT EXISTS tutor_active_samples (
    sample_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    msg_id           INTEGER REFERENCES tutor_messages(msg_id) ON DELETE SET NULL,
    utterance_text   TEXT NOT NULL,
    predicted_intent TEXT NOT NULL,
    confidence       REAL NOT NULL,
    corrected_intent TEXT,
    status           TEXT NOT NULL DEFAULT 'PENDING' CHECK(status IN ('PENDING','APPROVED','IGNORED')),
    reviewed_by      INTEGER REFERENCES users(user_id) ON DELETE SET NULL,
    created_at       DATETIME DEFAULT CURRENT_TIMESTAMP,
    reviewed_at      DATETIME
);

CREATE INDEX IF NOT EXISTS idx_tutor_feedback_user ON tutor_feedback(user_id, msg_id);
CREATE INDEX IF NOT EXISTS idx_tutor_active_samples_status ON tutor_active_samples(status, sample_id DESC);
"""

TUTOR_MESSAGES_V8_2_COLUMNS = [
    ("reasoning_json", "TEXT"),
    ("interactive_quiz_json", "TEXT"),
    ("tool_cards_json", "TEXT"),
]


def _migration_v8_2_0_pando_agentic_active_learning(conn: sqlite3.Connection) -> None:
    """Migration V8.2: Tạo 2 bảng 3NF tutor_feedback & tutor_active_samples và mở rộng siêu dữ liệu Agentic trên tutor_messages."""
    conn.executescript(V8_2_0_PANDO_AGENTIC_ACTIVE_LEARNING_DDL)
    _ensure_columns(conn, "tutor_messages", TUTOR_MESSAGES_V8_2_COLUMNS)
    fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
    if fk_issues:
        raise RuntimeError(f"Vi phạm khóa ngoại sau migration v8.2.0: {[dict(r) for r in fk_issues]}")


V8_3_0_TEACHER_AI_COPILOT_DDL = """
CREATE TABLE IF NOT EXISTS tutor_teacher_drafts (
    draft_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    teacher_id          INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    draft_type          TEXT NOT NULL CHECK(draft_type IN ('LESSON_5E','EXAM_2025_MATRIX','INTERVENTION_PLAN','CLASS_REPORT')),
    title               TEXT NOT NULL,
    subject_tag         TEXT,
    grade_level         INTEGER,
    target_student_name TEXT,
    content_markdown    TEXT NOT NULL,
    created_at          DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_tutor_teacher_drafts_teacher
    ON tutor_teacher_drafts(teacher_id, created_at DESC);
"""

TUTOR_MESSAGES_V8_3_COLUMNS = [
    ("teacher_draft_json", "TEXT"),
    ("quick_assignment_json", "TEXT"),
    ("rbac_guarded", "INTEGER DEFAULT 0"),
]


def _migration_v8_3_0_teacher_ai_copilot(conn: sqlite3.Connection) -> None:
    """Migration V8.3: Tạo bảng 3NF tutor_teacher_drafts (48 bảng) và bổ sung metadata Pando Teacher Copilot."""
    conn.executescript(V8_3_0_TEACHER_AI_COPILOT_DDL)
    _ensure_columns(conn, "tutor_messages", TUTOR_MESSAGES_V8_3_COLUMNS)
    fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
    if fk_issues:
        raise RuntimeError(f"Vi phạm khóa ngoại sau migration v8.3.0: {[dict(r) for r in fk_issues]}")


MIGRATIONS: List[Tuple[str, str, Callable[[sqlite3.Connection], None]]] = [
    (
        "v2.0.0_multi_format_and_learning",
        "Mở rộng câu hỏi đa định dạng (4 loại) và 3 bảng học tập cá nhân V2",
        _migration_v2_0_0,
    ),
    (
        "v3.0.0_pedagogy_5e_bloom_sm2",
        "Bổ sung 5E, Thang tư duy Bloom, Socratic, Siêu nhận thức lỗi sai, SM-2 và chỉ mục tối ưu",
        _migration_v3_0_0,
    ),
    (
        "v3.0.1_seed_5e_bloom_content",
        "Nạp tình huống 5E, câu hỏi hiểu nhanh và phân loại Bloom/Socratic cho học liệu GDPT 2018",
        _migration_v3_0_1_seed_pedagogy,
    ),
    (
        "v3.1.0_twelve_simulations",
        "Mở rộng hệ sinh thái 12 phòng mô phỏng Canvas 2D (3 SCI, 3 TECH, 3 ENG, 3 MATH) bằng Table Recreation an toàn",
        _migration_v3_1_0_twelve_simulations,
    ),
    (
        "v4.0.0_disciplines_gamification_companion",
        "Mở rộng 8 môn học chuyên sâu, 16 phòng mô phỏng, Cây lộ trình, Daily Sprint, XP/Huy hiệu & Trợ lý AI",
        _migration_v4_0_0_platform,
    ),
    (
        "v5.0.0_classrooms_sandbox_portfolio_20sims",
        "Bổ sung Lớp học STEM, Nhiệm vụ, Diễn đàn KaTeX, Học bạ STEM và mở rộng đủ 20 Phòng Mô phỏng",
        _migration_v5_0_0_ecosystem,
    ),
    (
        "v5.1.0_gdpt2018_tt22_exam2025",
        "Chuẩn hóa Chương trình GDPT 2018 (2 cấp, 3 bộ SGK, YCCĐ), Cấu trúc Đề thi 2025 (TRUE_FALSE_GROUP) và Sổ điểm Thông tư 22",
        _migration_v5_1_0_gdpt2018_tt22_exam2025,
    ),
    (
        "v5.2.0_student_grade_profile",
        "Học sinh tự chọn Khối lớp 6–12 và Bộ SGK (users.preferred_textbook)",
        _migration_v5_2_0_student_grade_profile,
    ),
    (
        "v6.0.0_coding_academy",
        "Phân hệ Học Lập trình từ Số 0 đến Thành thạo (5 nhánh, 4 cấp độ, 20 bài học, 41 bài tập)",
        _migration_v6_0_0_coding_academy,
    ),
    (
        "v6.1.0_english_studio",
        "Phân hệ Học Tiếng Anh toàn diện (Lớp 1–12 VN, Mất gốc → Giao tiếp 4 cấp, IELTS/TOEIC/VSTEP/Cambridge)",
        _migration_v6_1_0_english_studio,
    ),
    (
        "v7.0.0_ml_docs_speaking",
        "Lõi Machine Learning tự huấn luyện (.joblib), Trợ lý đọc tài liệu PDF/DOCX và Luyện nói Tiếng Anh",
        _migration_v7_0_0_ml_docs_speaking,
    ),
    (
        "v7.3.0_demo_personas",
        "Bổ sung 6 hồ sơ học sinh demo đa học lực (Xuất sắc, Khá, Trung bình, Yếu cảnh báo ML, Chuyên Code, Đầu cấp)",
        _migration_v7_3_0_demo_personas,
    ),
    (
        "v8.0.0_ml_benchmark_rag",
        "Mở rộng ml_training_runs lưu AutoML Benchmark (4 phân loại + 3 hồi quy), ROC-AUC OvR, Per-Class metrics & Local Vector RAG V8.0-A",
        _migration_v8_0_0_ml_benchmark_rag,
    ),
    (
        "v8.0.1_content_writing_integration",
        "Mở rộng 50 bài 5E cân bằng 8 môn, 21 đề 2025, 30 bài Coding, 30 bài English, bảng AI Writing Coach & làm mới Local Vector RAG V8.0-B",
        _migration_v8_0_1_content_writing_integration,
    ),
    (
        "v8.0.2_focus_studio",
        "Tạo bảng 3NF focus_sessions cho Phòng Tập trung Tự học Pomodoro + Web Audio & seed dữ liệu mẫu demo V8.0-C",
        _migration_v8_0_2_focus_studio,
    ),
    (
        "v8.1.0_pando_ai_tutor",
        "Tạo 3 bảng 3NF cho Chatbox Gia sư AI Toàn năng Pando (tutor_messages, tutor_study_plans, tutor_plan_items) V8.1",
        _migration_v8_1_0_pando_ai_tutor,
    ),
    (
        "v8.2.0_pando_agentic_active_learning",
        "Tạo 2 bảng 3NF tutor_feedback & tutor_active_samples cho vòng lặp Active Learning và siêu dữ liệu Agentic V8.2",
        _migration_v8_2_0_pando_agentic_active_learning,
    ),
    (
        "v8.3.0_teacher_ai_copilot",
        "Tạo bảng 3NF tutor_teacher_drafts (Kho giáo án 5E, Ma trận đề 2025, Kế hoạch kèm cặp) & Pando Teacher Copilot V8.3",
        _migration_v8_3_0_teacher_ai_copilot,
    ),
]


def run_migrations(conn: sqlite3.Connection) -> List[str]:
    """Thực thi lần lượt các phiên bản migration chưa được áp dụng (idempotent)."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version     TEXT PRIMARY KEY,
            description TEXT NOT NULL,
            applied_at  DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()

    applied_versions = {
        row["version"] for row in conn.execute("SELECT version FROM schema_migrations").fetchall()
    }
    newly_applied: List[str] = []

    for version, description, fn in MIGRATIONS:
        if version in applied_versions:
            continue
        fn(conn)
        conn.execute(
            "INSERT INTO schema_migrations (version, description) VALUES (?, ?)",
            (version, description),
        )
        conn.commit()
        newly_applied.append(version)

    # Luôn đảm bảo các bài học/mô phỏng/lớp học/học liệu GDPT 2018 được nạp đầy đủ sau seed_v2
    _migration_v3_0_1_seed_pedagogy(conn)
    _ensure_twelve_simulations_seeded(conn)
    _ensure_v4_platform_seeded(conn)
    _ensure_v5_ecosystem_seeded(conn)
    _ensure_v5_1_gdpt2018_seeded(conn)
    _ensure_v6_0_coding_seeded(conn)
    _ensure_v6_1_english_seeded(conn)
    _ensure_v7_3_demo_personas_seeded(conn)
    v8b_changed = _ensure_v8_0_b_content_seeded(conn)
    _ensure_v8_0_c_focus_seeded(conn)
    conn.commit()
    if newly_applied or v8b_changed:
        try:
            from app.ai_engine import rag_engine

            rag_engine.refresh_index(conn)
        except Exception:
            pass
    return newly_applied


def list_applied_migrations(conn: sqlite3.Connection) -> List[dict]:
    if not _table_exists(conn, "schema_migrations"):
        return []
    rows = conn.execute(
        "SELECT version, description, applied_at FROM schema_migrations ORDER BY version ASC"
    ).fetchall()
    return [dict(r) for r in rows]
