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

    # Luôn đảm bảo các câu hỏi/bài học mới nạp từ seed_v2 nhận đủ 5E, Bloom và 12 phòng mô phỏng
    _migration_v3_0_1_seed_pedagogy(conn)
    _ensure_twelve_simulations_seeded(conn)
    conn.commit()
    return newly_applied


def list_applied_migrations(conn: sqlite3.Connection) -> List[dict]:
    if not _table_exists(conn, "schema_migrations"):
        return []
    rows = conn.execute(
        "SELECT version, description, applied_at FROM schema_migrations ORDER BY version ASC"
    ).fetchall()
    return [dict(r) for r in rows]
