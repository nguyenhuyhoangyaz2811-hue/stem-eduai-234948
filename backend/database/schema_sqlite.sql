-- =============================================================================
-- ĐỒ ÁN CƠ SỞ 2 — MÃ CÔNG VIỆC: G2.1 (THIẾT KẾ CƠ SỞ DỮ LIỆU CHUẨN 3NF)
-- ĐỀ TÀI 125: XÂY DỰNG HỆ THỐNG HỖ TRỢ VIỆC HỌC STEM CHO HỌC SINH (STEM-EduAI)
-- Sinh viên: Nguyễn Huy Hoàng | MSSV: 234948 | Lớp: DH23TIN05
-- Hệ quản trị CSDL: SQLite 3 (Tương thích DBeaver / DB Browser for SQLite)
-- =============================================================================

PRAGMA foreign_keys = ON;

-- Xóa bảng cũ theo thứ tự phụ thuộc khóa ngoại nếu chạy lại script
DROP TABLE IF EXISTS audit_logs;
DROP TABLE IF EXISTS ai_recommendations;
DROP TABLE IF EXISTS quiz_submissions;
DROP TABLE IF EXISTS sim_interactions;
DROP TABLE IF EXISTS questions;
DROP TABLE IF EXISTS quizzes;
DROP TABLE IF EXISTS simulations;
DROP TABLE IF EXISTS lessons;
DROP TABLE IF EXISTS topics;
DROP TABLE IF EXISTS stem_subjects;
DROP TABLE IF EXISTS users;

-- -----------------------------------------------------------------------------
-- 1. BẢNG USERS (Quản lý người dùng: Học sinh, Giáo viên, Quản trị viên)
-- -----------------------------------------------------------------------------
CREATE TABLE users (
    user_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    username       VARCHAR(50)  NOT NULL UNIQUE,
    email          VARCHAR(100) NOT NULL UNIQUE,
    password_hash  VARCHAR(255) NOT NULL,
    full_name      VARCHAR(100) NOT NULL,
    role           VARCHAR(20)  NOT NULL DEFAULT 'STUDENT'
                   CHECK (role IN ('STUDENT', 'TEACHER', 'ADMIN')),
    grade_level    INTEGER      NULL
                   CHECK (grade_level IS NULL OR (grade_level BETWEEN 6 AND 12)),
    status         VARCHAR(20)  NOT NULL DEFAULT 'ACTIVE'
                   CHECK (status IN ('ACTIVE', 'LOCKED')),
    created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- -----------------------------------------------------------------------------
-- 2. BẢNG STEM_SUBJECTS (Danh mục 4 phân môn STEM: S - T - E - M)
-- -----------------------------------------------------------------------------
CREATE TABLE stem_subjects (
    subject_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    code           VARCHAR(10)  NOT NULL UNIQUE
                   CHECK (code IN ('SCI', 'TECH', 'ENG', 'MATH')),
    name           VARCHAR(100) NOT NULL UNIQUE,
    description    TEXT         NULL,
    accent_color   VARCHAR(20)  NOT NULL DEFAULT '#1F4E79',
    created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- -----------------------------------------------------------------------------
-- 3. BẢNG TOPICS (Chủ đề học tập theo phân môn và khối lớp)
-- -----------------------------------------------------------------------------
CREATE TABLE topics (
    topic_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id     INTEGER      NOT NULL,
    title          VARCHAR(150) NOT NULL,
    grade_level    INTEGER      NOT NULL CHECK (grade_level BETWEEN 6 AND 12),
    difficulty     VARCHAR(20)  NOT NULL DEFAULT 'MEDIUM'
                   CHECK (difficulty IN ('EASY', 'MEDIUM', 'HARD')),
    learning_goal  TEXT         NULL,
    display_order  INTEGER      NOT NULL DEFAULT 1 CHECK (display_order >= 1),
    UNIQUE (subject_id, title),
    FOREIGN KEY (subject_id) REFERENCES stem_subjects(subject_id) ON DELETE RESTRICT
);

-- -----------------------------------------------------------------------------
-- 4. BẢNG LESSONS (Bài học lý thuyết STEM - Bảng Master)
-- -----------------------------------------------------------------------------
CREATE TABLE lessons (
    lesson_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    topic_id       INTEGER      NOT NULL,
    author_id      INTEGER      NOT NULL,
    title          VARCHAR(200) NOT NULL,
    content_md     TEXT         NOT NULL,
    duration_min   INTEGER      NOT NULL DEFAULT 20 CHECK (duration_min > 0),
    status         VARCHAR(20)  NOT NULL DEFAULT 'PUBLISHED'
                   CHECK (status IN ('DRAFT', 'PUBLISHED', 'ARCHIVED')),
    created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (topic_id)  REFERENCES topics(topic_id) ON DELETE RESTRICT,
    FOREIGN KEY (author_id) REFERENCES users(user_id)   ON DELETE RESTRICT
);

-- -----------------------------------------------------------------------------
-- 5. BẢNG SIMULATIONS (Cấu hình phòng mô phỏng HTML5 Canvas - Detail của Lessons)
-- -----------------------------------------------------------------------------
CREATE TABLE simulations (
    sim_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    lesson_id      INTEGER      NOT NULL,
    sim_type       VARCHAR(40)  NOT NULL
                   CHECK (sim_type IN ('PROJECTILE_MOTION', 'LOGIC_CIRCUIT', 'GRAPH_FUNCTION', 'CHEM_REACTION')),
    title          VARCHAR(150) NOT NULL,
    default_params TEXT         NOT NULL, -- JSON lưu giá trị mặc định & ngưỡng biên min/max
    guide_text     TEXT         NULL,
    created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (lesson_id) REFERENCES lessons(lesson_id) ON DELETE CASCADE
);

-- -----------------------------------------------------------------------------
-- 6. BẢNG QUIZZES (Đề kiểm tra tự động - Detail của Lessons & Master của Questions)
-- -----------------------------------------------------------------------------
CREATE TABLE quizzes (
    quiz_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    lesson_id      INTEGER      NOT NULL,
    title          VARCHAR(200) NOT NULL,
    time_limit_min INTEGER      NOT NULL DEFAULT 15 CHECK (time_limit_min > 0),
    pass_score     REAL         NOT NULL DEFAULT 5.0 CHECK (pass_score BETWEEN 0.0 AND 10.0),
    is_active      INTEGER      NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (lesson_id) REFERENCES lessons(lesson_id) ON DELETE CASCADE
);

-- -----------------------------------------------------------------------------
-- 7. BẢNG QUESTIONS (Ngân hàng câu hỏi trắc nghiệm - Detail của Quizzes)
-- -----------------------------------------------------------------------------
CREATE TABLE questions (
    question_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    quiz_id        INTEGER      NOT NULL,
    content        TEXT         NOT NULL,
    option_a       VARCHAR(255) NOT NULL,
    option_b       VARCHAR(255) NOT NULL,
    option_c       VARCHAR(255) NOT NULL,
    option_d       VARCHAR(255) NOT NULL,
    correct_option CHAR(1)      NOT NULL CHECK (correct_option IN ('A', 'B', 'C', 'D')),
    difficulty     VARCHAR(20)  NOT NULL DEFAULT 'MEDIUM'
                   CHECK (difficulty IN ('EASY', 'MEDIUM', 'HARD')),
    weight         REAL         NOT NULL DEFAULT 1.0 CHECK (weight > 0),
    explanation    TEXT         NOT NULL,
    FOREIGN KEY (quiz_id) REFERENCES quizzes(quiz_id) ON DELETE CASCADE
);

-- -----------------------------------------------------------------------------
-- 8. BẢNG SIM_INTERACTIONS (Nhật ký tương tác phòng mô phỏng của học sinh)
-- -----------------------------------------------------------------------------
CREATE TABLE sim_interactions (
    interaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id        INTEGER      NOT NULL,
    sim_id         INTEGER      NOT NULL,
    params_json    TEXT         NOT NULL, -- Tham số học sinh đã điều chỉnh (v0, góc alpha...)
    result_metrics TEXT         NOT NULL, -- Đại lượng đo được (tầm xa, độ cao cực đại...)
    duration_sec   INTEGER      NOT NULL CHECK (duration_sec >= 0),
    created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id)      ON DELETE CASCADE,
    FOREIGN KEY (sim_id)  REFERENCES simulations(sim_id) ON DELETE CASCADE
);

-- -----------------------------------------------------------------------------
-- 9. BẢNG QUIZ_SUBMISSIONS (Kết quả nộp bài kiểm tra tự động)
-- -----------------------------------------------------------------------------
CREATE TABLE quiz_submissions (
    submission_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id          INTEGER      NOT NULL,
    quiz_id          INTEGER      NOT NULL,
    score            REAL         NOT NULL CHECK (score BETWEEN 0.0 AND 10.0),
    correct_count    INTEGER      NOT NULL CHECK (correct_count >= 0),
    total_questions  INTEGER      NOT NULL CHECK (total_questions > 0),
    time_spent_sec   INTEGER      NOT NULL CHECK (time_spent_sec >= 0),
    answers_json     TEXT         NOT NULL, -- Chi tiết đáp án đã chọn từng câu
    submitted_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (correct_count <= total_questions),
    FOREIGN KEY (user_id) REFERENCES users(user_id)   ON DELETE CASCADE,
    FOREIGN KEY (quiz_id) REFERENCES quizzes(quiz_id) ON DELETE CASCADE
);

-- -----------------------------------------------------------------------------
-- 10. BẢNG AI_RECOMMENDATIONS (Đánh giá năng lực & Gợi ý bài tập từ AI Engine)
-- -----------------------------------------------------------------------------
CREATE TABLE ai_recommendations (
    rec_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id            INTEGER      NOT NULL,
    topic_id           INTEGER      NOT NULL,
    submission_id      INTEGER      NULL,
    competency_level   VARCHAR(20)  NOT NULL
                       CHECK (competency_level IN ('NEEDS_SUPPORT', 'AVERAGE', 'GOOD', 'EXCELLENT')),
    ai_source          VARCHAR(30)  NOT NULL DEFAULT 'GROQ_LLM'
                       CHECK (ai_source IN ('GROQ_LLM', 'SCIKIT_FALLBACK')),
    recommended_items  TEXT         NOT NULL, -- JSON danh sách bài học/mô phỏng/bài tập đề xuất
    ai_feedback        TEXT         NOT NULL, -- Nhận xét sư phạm tiếng Việt
    is_completed       INTEGER      NOT NULL DEFAULT 0 CHECK (is_completed IN (0, 1)),
    user_rating        INTEGER      NULL CHECK (user_rating IS NULL OR (user_rating BETWEEN 1 AND 5)),
    created_at         DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id)       REFERENCES users(user_id)                 ON DELETE CASCADE,
    FOREIGN KEY (topic_id)      REFERENCES topics(topic_id)               ON DELETE RESTRICT,
    FOREIGN KEY (submission_id) REFERENCES quiz_submissions(submission_id) ON DELETE SET NULL
);

-- -----------------------------------------------------------------------------
-- 11. BẢNG AUDIT_LOGS (Nhật ký truy vết hệ thống & bảo mật - FR-14)
-- -----------------------------------------------------------------------------
CREATE TABLE audit_logs (
    log_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id        INTEGER      NULL,
    action_type    VARCHAR(50)  NOT NULL,
    entity_name    VARCHAR(50)  NOT NULL,
    entity_id      INTEGER      NULL,
    details        TEXT         NOT NULL,
    ip_address     VARCHAR(45)  NOT NULL DEFAULT '127.0.0.1',
    created_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL
);

-- =============================================================================
-- CHỈ MỤC TỐI ƯU TRUY VẤN (INDEXES)
-- =============================================================================
CREATE INDEX idx_topics_subject_grade     ON topics(subject_id, grade_level);
CREATE INDEX idx_lessons_topic_status     ON lessons(topic_id, status);
CREATE INDEX idx_questions_quiz_diff      ON questions(quiz_id, difficulty);
CREATE INDEX idx_sim_inter_user_sim       ON sim_interactions(user_id, sim_id, created_at);
CREATE INDEX idx_submissions_user_quiz    ON quiz_submissions(user_id, quiz_id, submitted_at);
CREATE INDEX idx_ai_rec_user_completed    ON ai_recommendations(user_id, is_completed, created_at);
CREATE INDEX idx_audit_logs_created       ON audit_logs(created_at);

-- =============================================================================
-- DỮ LIỆU MẪU THỰC NGHIỆM TIẾNG VIỆT (SEED DATA)
-- =============================================================================
INSERT INTO users (username, email, password_hash, full_name, role, grade_level, status) VALUES
('admin_hoang', 'hoang.234948@dnc.edu.vn', '$2b$12$demoHashAdminBcrypt234948000001', 'Nguyễn Huy Hoàng', 'ADMIN', NULL, 'ACTIVE'),
('gv_phuc',     'vvphuc@dnc.edu.vn',       '$2b$12$demoHashTeacherBcrypt000000002', 'ThS. Võ Văn Phúc', 'TEACHER', NULL, 'ACTIVE'),
('gv_minhanh',  'minhanh.stem@dnc.edu.vn', '$2b$12$demoHashTeacherBcrypt000000003', 'Trần Thị Minh Anh', 'TEACHER', NULL, 'ACTIVE'),
('hs_nhu',      'huynhnhu.10a1@gmail.com', '$2b$12$demoHashStudentBcrypt000000004', 'Nguyễn Thị Huỳnh Như', 'STUDENT', 8, 'ACTIVE'),
('hs_khang',    'hoangkhang.11a2@gmail.com','$2b$12$demoHashStudentBcrypt000000005', 'Võ Hoàng Khang', 'STUDENT', 10, 'ACTIVE'),
('hs_khanh',    'quockhanh.12a1@gmail.com', '$2b$12$demoHashStudentBcrypt000000006', 'Lê Quốc Khánh', 'STUDENT', 11, 'ACTIVE');

INSERT INTO stem_subjects (code, name, description, accent_color) VALUES
('SCI',  'Khoa học (Science)',     'Vật lý cơ học, quang học và phản ứng Hóa học trực quan.', '#1F4E79'),
('TECH', 'Công nghệ (Technology)', 'Tư duy thuật toán, lập trình cơ bản và dữ liệu số.',       '#0F766E'),
('ENG',  'Kỹ thuật (Engineering)', 'Mạch điện số, cổng logic AND/OR/XOR và thiết kế kỹ thuật.','#B45309'),
('MATH', 'Toán học (Mathematics)', 'Đồ thị hàm số, lượng giác, xác suất và hình học trực quan.','#6D28D9');

INSERT INTO topics (subject_id, title, grade_level, difficulty, learning_goal, display_order) VALUES
(1, 'Chuyển động ném xiên & Bảo toàn cơ năng', 10, 'MEDIUM', 'Nắm vững phương trình quỹ đạo Parabol, tầm xa và độ cao cực đại.', 1),
(1, 'Cân bằng phương trình & Tốc độ phản ứng',  9, 'EASY',   'Hiểu ảnh hưởng của nồng độ và nhiệt độ đến tốc độ phản ứng hóa học.', 2),
(2, 'Thuật toán sắp xếp & Tìm kiếm nhị phân',  10, 'MEDIUM', 'Phân tích từng bước hoạt động và độ phức tạp thời gian của thuật toán.', 1),
(3, 'Mạch điện số & Các cổng logic cơ bản',    11, 'MEDIUM', 'Lập bảng chân trị và lắp ráp mạch tổ hợp AND, OR, NOT, XOR.', 1),
(4, 'Hàm số bậc hai & Biến thiên đồ thị',      10, 'EASY',   'Khảo sát sự thay đổi hình dạng Parabol theo các hệ số a, b, c.', 1),
(4, 'Hàm số lượng giác & Sóng điều hòa',       11, 'HARD',   'Liên hệ biên độ, tần số góc và pha ban đầu trên đồ thị hình sin.', 2);

INSERT INTO lessons (topic_id, author_id, title, content_md, duration_min, status) VALUES
(1, 2, 'Bài 1: Khảo sát quỹ đạo chuyển động ném xiên trong trọng trường', '# Chuyển động ném xiên
Phương trình tầm xa: L = (v0^2 * sin(2*alpha)) / g.', 25, 'PUBLISHED'),
(2, 3, 'Bài 2: Các yếu tố ảnh hưởng đến tốc độ phản ứng hóa học',          '# Tốc độ phản ứng
Khi tăng nhiệt độ hoặc diện tích tiếp xúc, số va chạm hiệu quả tăng.', 20, 'PUBLISHED'),
(4, 2, 'Bài 3: Thiết kế mạch tổ hợp với cổng logic AND, OR, NOT, XOR',     '# Đại số Boole
Cổng AND chỉ xuất mức 1 khi toàn bộ ngõ vào bằng 1.', 30, 'PUBLISHED'),
(5, 3, 'Bài 4: Trực quan hóa đồ thị hàm số bậc hai y = ax^2 + bx + c',     '# Parabol
Tọa độ đỉnh I(-b/2a, -delta/4a), bề lõm hướng lên khi a > 0.', 20, 'PUBLISHED');

INSERT INTO simulations (lesson_id, sim_type, title, default_params, guide_text) VALUES
(1, 'PROJECTILE_MOTION', 'Phòng thí nghiệm ảo: Ném xiên vật lý', '{"v0":{"min":5,"max":100,"default":30},"angle":{"min":0,"max":90,"default":45},"g":{"min":1.6,"max":24.8,"default":9.8}}', 'Kéo thanh trượt vận tốc v0 và góc ném alpha để quan sát điểm đạt tầm xa lớn nhất.'),
(2, 'CHEM_REACTION',     'Mô phỏng va chạm phân tử theo nhiệt độ','{"temp_c":{"min":10,"max":100,"default":25},"conc_m":{"min":0.1,"max":5.0,"default":1.0}}', 'Tăng nhiệt độ và nồng độ để theo dõi tốc độ tạo sản phẩm theo thời gian.'),
(3, 'LOGIC_CIRCUIT',     'Bảng mạch ảo: Lắp ráp cổng logic số',   '{"inputs":{"A":1,"B":0},"gates":["AND","OR","XOR","NOT"]}', 'Bật/tắt công tắc ngõ vào A, B và quan sát trạng thái đèn LED ngõ ra.'),
(4, 'GRAPH_FUNCTION',    'Trực quan biến thiên Parabol y=ax^2+bx+c','{"a":{"min":-5,"max":5,"default":1},"b":{"min":-10,"max":10,"default":-2},"c":{"min":-10,"max":10,"default":-3}}', 'Thay đổi hệ số a, b, c để quan sát trục đối xứng và giao điểm trục hoành.');

INSERT INTO quizzes (lesson_id, title, time_limit_min, pass_score, is_active) VALUES
(1, 'Kiểm tra 15 phút: Chuyển động ném xiên',           15, 5.0, 1),
(3, 'Kiểm tra thực hành: Mạch điện và Cổng logic số',   15, 5.0, 1),
(4, 'Kiểm tra nhanh: Hàm số bậc hai và Đồ thị Parabol', 10, 5.0, 1);

INSERT INTO questions (quiz_id, content, option_a, option_b, option_c, option_d, correct_option, difficulty, weight, explanation) VALUES
(1, 'Bỏ qua sức cản không khí, với cùng vận tốc đầu v0, góc ném nào cho tầm xa lớn nhất?', '30 độ', '45 độ', '60 độ', '90 độ', 'B', 'EASY', 1.0, 'Tầm xa L = (v0^2 * sin(2*alpha))/g đạt cực đại khi sin(2*alpha) = 1 => alpha = 45 độ.'),
(1, 'Quỹ đạo của vật bị ném xiên trong trọng trường đều có dạng hình gì?', 'Đường thẳng', 'Đường tròn', 'Đường Parabol', 'Đường Hypebol', 'C', 'EASY', 1.0, 'Khử t từ x = v0*cos(a)*t và y = v0*sin(a)*t - 0.5*g*t^2 thu được hàm bậc hai (Parabol).'),
(1, 'Ném vật với v0 = 20 m/s, góc 30 độ, lấy g = 10 m/s^2. Độ cao cực đại H bằng bao nhiêu?', '5 m', '10 m', '15 m', '20 m', 'A', 'MEDIUM', 1.5, 'H = (v0^2 * sin^2(30)) / (2*g) = (400 * 0.25) / 20 = 5 m.'),
(1, 'Hai góc ném phụ nhau (alpha và 90° - alpha) với cùng v0 sẽ cho đại lượng nào bằng nhau?', 'Độ cao cực đại', 'Thời gian bay', 'Tầm ném xa', 'Vận tốc chạm đất theo phương Oy', 'C', 'HARD', 2.0, 'Vì sin(2*(90° - alpha)) = sin(180° - 2*alpha) = sin(2*alpha) nên tầm xa L bằng nhau.'),
(2, 'Cổng logic AND 2 ngõ vào (A=1, B=0) cho ngõ ra bằng bao nhiêu?', '0', '1', 'Không xác định', '2', 'A', 'EASY', 1.0, 'Cổng AND chỉ xuất 1 khi cả A=1 và B=1.'),
(2, 'Cổng logic nào cho ngõ ra bằng 1 khi hai ngõ vào A và B KHÁC nhau?', 'AND', 'OR', 'NAND', 'XOR', 'D', 'MEDIUM', 1.5, 'XOR (Exclusive OR) xuất 1 khi A != B và xuất 0 khi A = B.'),
(3, 'Đồ thị hàm số y = -2x^2 + 4x - 1 có bề lõm quay về hướng nào?', 'Hướng lên trên', 'Hướng xuống dưới', 'Sang trái', 'Sang phải', 'B', 'EASY', 1.0, 'Hệ số a = -2 < 0 nên bề lõm Parabol quay xuống dưới.');

INSERT INTO sim_interactions (user_id, sim_id, params_json, result_metrics, duration_sec) VALUES
(4, 1, '{"v0":30,"angle":45,"g":9.8}', '{"range_m":91.84,"max_height_m":22.96,"flight_time_s":4.33}', 145),
(5, 1, '{"v0":20,"angle":30,"g":10.0}', '{"range_m":34.64,"max_height_m":5.0,"flight_time_s":2.0}', 210),
(5, 3, '{"A":1,"B":0,"gate":"XOR"}', '{"led_output":1}', 120),
(6, 4, '{"a":-2,"b":4,"c":-1}', '{"vertex":[1,1],"direction":"down"}', 95);

INSERT INTO quiz_submissions (user_id, quiz_id, score, correct_count, total_questions, time_spent_sec, answers_json) VALUES
(4, 1, 4.5, 2, 4, 420, '{"1":"B","2":"C","3":"B","4":"A"}'),
(5, 1, 8.5, 3, 4, 360, '{"1":"B","2":"C","3":"A","4":"A"}'),
(5, 2, 10.0, 2, 2, 180, '{"5":"A","6":"D"}'),
(6, 3, 10.0, 1, 1, 90,  '{"7":"B"}');

INSERT INTO ai_recommendations (user_id, topic_id, submission_id, competency_level, ai_source, recommended_items, ai_feedback, is_completed, user_rating) VALUES
(4, 1, 1, 'NEEDS_SUPPORT', 'GROQ_LLM', '["Mô phỏng Ném xiên góc 30° & 60°","Bài tập củng cố tính độ cao cực đại H"]', 'Em đã nắm chắc nhận biết quỹ đạo Parabol và góc tầm xa cực đại 45°, nhưng cần luyện thêm công thức tính độ cao H và mối liên hệ hai góc phụ nhau trên phòng mô phỏng ảo.', 0, 5),
(5, 1, 2, 'EXCELLENT', 'GROQ_LLM', '["Bài tập nâng cao ném xiên từ độ cao h0","Thử thách so sánh trọng trường Mặt Trăng g=1.6"]', 'Kết quả rất tốt (8.5/10). Em chỉ nhầm nhẹ ở câu vận dụng cao về góc phụ nhau; hãy thử kéo thanh góc 30° và 60° trên Canvas để kiểm chứng tầm xa trùng nhau.', 1, 5),
(6, 5, 4, 'EXCELLENT', 'SCIKIT_FALLBACK', '["Chuyên đề nâng cao: Hàm số lượng giác & Sóng điều hòa"]', 'Hoàn thành xuất sắc chủ đề Hàm số bậc hai. Hệ thống đề xuất chuyển sang chuyên đề nâng cao lớp 11.', 0, 4);

INSERT INTO audit_logs (user_id, action_type, entity_name, entity_id, details, ip_address) VALUES
(1, 'INIT_SCHEMA', 'SYSTEM', NULL, 'Khởi tạo thành công 11 bảng CSDL chuẩn 3NF và dữ liệu mẫu STEM.', '127.0.0.1'),
(2, 'CREATE_QUIZ', 'quizzes', 1, 'Giáo viên Võ Văn Phúc tạo đề kiểm tra Chuyển động ném xiên (4 câu hỏi).', '127.0.0.1'),
(4, 'SUBMIT_QUIZ', 'quiz_submissions', 1, 'Học sinh Nguyễn Thị Huỳnh Như nộp bài kiểm tra #1 đạt 4.5/10 và nhận gợi ý AI.', '127.0.0.1');
