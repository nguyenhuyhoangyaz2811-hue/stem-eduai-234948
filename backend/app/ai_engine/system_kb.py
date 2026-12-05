"""
Kho Tri thức Hướng dẫn Hệ thống Chuẩn xác cho Pando AI Tutor (STEM-EduAI V8.1).

Bao phủ toàn bộ 20 phân hệ & tiện ích của nền tảng theo 3 vai trò (STUDENT, TEACHER, ADMIN),
lập chỉ mục TF-IDF có dấu + không dấu để giải đáp chuẩn xác mọi câu hỏi "Trang này làm gì?" /
"Cách dùng chức năng X?" kèm các bước thao tác cụ thể và liên kết điều hướng trực tiếp.
"""

from __future__ import annotations

import threading
from typing import Any, Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.ai_engine.tutor_intent_trainer import normalize_vi_for_intent, strip_vi_accents

SYSTEM_KB_MODULES: list[dict[str, Any]] = [
    {
        "module_id": "student_home",
        "title": "Góc học tập STEM (Student Hub)",
        "route": "/student/home",
        "route_prefixes": ["/student/home"],
        "roles": ["STUDENT", "TEACHER", "ADMIN"],
        "summary_vi": "Trung tâm điều hành hàng ngày của học sinh: tổng hợp chuỗi ngày học, tiến độ cấp XP, Đấu trường 5 phút, 4 lối tắt nhanh, lưới 8 môn STEM, dự báo ML & Top 5 gợi ý cá nhân hóa.",
        "how_to_steps": [
            "Nhìn thẻ đầu trang để nắm số XP cần thêm để lên cấp và thẻ SM-2 đến hạn.",
            "Bấm nút pill Khối lớp • Bộ SGK trên thanh đầu trang để đổi giữa Lớp 6–12 và KNTT / CTST / CD.",
            "Chọn trực tiếp 1 trong 8 thẻ môn học STEM hoặc 1 trong 5 gợi ý ưu tiên AI phía dưới để học ngay.",
        ],
        "shortcuts_or_tips": "Dùng phím Ctrl+K để tìm xuyên suốt 6 phân hệ hoặc Alt+P để gọi Pando AI Tutor bất kỳ lúc nào.",
        "keywords": "goc hoc tap trang chu student hub xp streak cap do 8 mon stem doi khoi lop sgk",
    },
    {
        "module_id": "learning_path",
        "title": "Cây Lộ trình Kỹ năng STEM",
        "route": "/student/path",
        "route_prefixes": ["/student/path"],
        "roles": ["STUDENT", "TEACHER", "ADMIN"],
        "summary_vi": "Hiển thị trực quan tiến độ chinh phục từng chủ đề theo nhánh kỹ năng từ nền tảng đến nâng cao, chỉ rõ bài đã xong, đang học và bài mở khóa tiếp theo.",
        "how_to_steps": [
            "Mở mục Lộ trình Kỹ năng trên thanh điều hướng bên trái.",
            "Chọn môn học muốn xem lộ trình theo thứ tự từ dễ đến khó.",
            "Nhấn trực tiếp vào chặng đang mở để đi thẳng vào bài học 5E hoặc phòng thí nghiệm tương ứng.",
        ],
        "shortcuts_or_tips": "Hoàn thành bài học 5E và bài kiểm tra để tự động sáng huy hiệu trên Cây Lộ trình.",
        "keywords": "lo trinh ky nang cay ky nang roadmap ban do hoc tap",
    },
    {
        "module_id": "curriculum_5e",
        "title": "8 Môn học STEM 5E (GDPT 2018 & 3 Bộ SGK)",
        "route": "/curriculum",
        "route_prefixes": ["/curriculum", "/lessons/"],
        "roles": ["STUDENT", "TEACHER", "ADMIN"],
        "summary_vi": "Kho 50 bài học 5E chuẩn GDPT 2018 phủ đều 8 môn (6–7 bài/môn) cho cả THCS (6–9) và THPT (10–12), ánh xạ đủ 3 bộ SGK (KNTT, CTST, CD), mã YCCĐ và khung Ghi chú Cornell.",
        "how_to_steps": [
            "Lọc theo Cấp học (THCS/THPT), Khối lớp 6–12, Học kỳ và Bộ SGK đang dùng ở thanh bộ lọc.",
            "Mở bài học để thực hiện lần lượt 5 bước 5E: Khởi động → Khám phá Lab → Kiến thức nền → Ghi chú Cornell → Hiểu nhanh.",
            "Bấm 'Đánh dấu hoàn thành' sau khi làm xong câu hiểu nhanh để cộng +30 XP và lưu tiến độ.",
        ],
        "shortcuts_or_tips": "Bên trong trang bài học có thể bấm nút Trợ lý bài học để hỏi sâu công thức KaTeX của chính bài đang đọc.",
        "keywords": "8 mon hoc 5e kho bai hoc gdpt 2018 sgk kntt ctst cd yccd cornell ghi chu bai hoc doi sach giao khoa",
    },
    {
        "module_id": "simulations_lab",
        "title": "20 Phòng Thí nghiệm Ảo Canvas 60 FPS",
        "route": "/simulations",
        "route_prefixes": ["/simulations"],
        "roles": ["STUDENT", "TEACHER", "ADMIN"],
        "summary_vi": "20 phòng mô phỏng khoa học tương tác 60 FPS (ném xiên, con lắc, thấu kính, chuẩn độ pH, Mendel, Kepler, mạch cầu phân áp, robot 2-DOF, PID, BFS...) chạy trực tiếp trên trình duyệt.",
        "how_to_steps": [
            "Chọn môn học hoặc cấp THCS/THPT để mở 1 trong 20 phòng Lab ảo.",
            "Kéo các thanh trượt tham số vật lý/hóa học/toán học và quan sát đồ thị, đại lượng cập nhật theo thời gian thực.",
            "Bấm 'Lưu phiên thực nghiệm' để ghi vết vào SQLite, nhận +25 XP và cập nhật bản đồ nhiệt.",
        ],
        "shortcuts_or_tips": "Mỗi phòng Lab đều gắn liên kết quay về bài học 5E lý thuyết và bài tập kiểm tra tương ứng.",
        "keywords": "20 phong thi nghiem mo phong canvas lab ao nem xien con lac chuan do ph kepler robot pid",
    },
    {
        "module_id": "math_code_sandbox",
        "title": "Xưởng Đồ thị Giải tích & Mã giả",
        "route": "/sandbox",
        "route_prefixes": ["/sandbox"],
        "roles": ["STUDENT", "TEACHER", "ADMIN"],
        "summary_vi": "Không gian trực quan để vẽ đồ thị hàm số toán học an toàn (0 eval()) và mô phỏng từng bước chạy thuật toán sắp xếp/tìm kiếm.",
        "how_to_steps": [
            "Mở mục Xưởng Đồ thị & Mã giả trong nhóm Thực nghiệm & Công cụ.",
            "Chọn chế độ Đồ thị hàm số để nhập biểu thức toán hoặc chọn chế độ Mã giả thuật toán.",
            "Quan sát trực tiếp sự thay đổi hình học của đồ thị hoặc từng bước hoán đổi dữ liệu trên mảng.",
        ],
        "shortcuts_or_tips": "Phù hợp để giáo viên bật Chế độ Trình chiếu minh họa trực tiếp trên bảng lớp.",
        "keywords": "xuong do thi ma gia sandbox ve do thi ham so thuat toan sap xep tim kiem",
    },
    {
        "module_id": "coding_academy",
        "title": "Học Lập trình (Coding Academy — 5 ngôn ngữ)",
        "route": "/coding",
        "route_prefixes": ["/coding"],
        "roles": ["STUDENT", "TEACHER", "ADMIN"],
        "summary_vi": "Lộ trình 30 bài học & 66 bài tập từ Số 0 đến Thành thạo trên 5 nhánh Python, C, C++, Java và HTML/CSS với sơ đồ SVG bộ nhớ RAM, trình chạy từng bước và xem trước giao diện an toàn.",
        "how_to_steps": [
            "Chọn 1 trong 5 ngôn ngữ và lọc cấp độ (Tiểu học / THCS / THPT / Đại học).",
            "Trong từng bài, dùng Trình chạy từng bước để xem dòng lệnh tô sáng và giá trị biến thay đổi trong RAM.",
            "Làm 3 dạng bài thực hành (Dự đoán Output, Điền code, Sửa lỗi Fix Bug) hoặc xem trước HTML/CSS để nhận +15/+25 XP.",
        ],
        "shortcuts_or_tips": "Mọi bài tập chấm an toàn tuyệt đối phía máy chủ, không dùng eval() và có giải thích 'Tại sao đúng'.",
        "keywords": "hoc lap trinh coding academy python c cpp java html css trinh chay tung buoc ram so do svg fix bug",
    },
    {
        "module_id": "english_studio",
        "title": "English Studio (Lớp 1–12 · Giao tiếp · Chứng chỉ · Nói & Viết AI)",
        "route": "/english",
        "route_prefixes": ["/english"],
        "roles": ["STUDENT", "TEACHER", "ADMIN"],
        "summary_vi": "30 bài học & 90 bài tập Tiếng Anh đủ 3 lộ trình (Phổ thông 1–12, Mất gốc→Giao tiếp 4 cấp, IELTS/TOEIC/VSTEP/Cambridge), kèm Phòng Luyện Nói chấm từng từ và Phòng Luyện Viết AI 4 tiêu chí.",
        "how_to_steps": [
            "Chọn lộ trình (Phổ thông 1–12, Giao tiếp hay Chứng chỉ) hoặc làm Bài kiểm tra xếp trình độ 5 câu.",
            "Mở tab Phòng Luyện Nói để thu âm micro (hoặc nhập câu đọc) chấm từng từ Xanh/Vàng/Đỏ theo giọng US/UK.",
            "Mở tab Phòng Luyện Viết AI để chọn 1 trong 6 đề IELTS/VSTEP/THPT, viết bài và nhận điểm 4 tiêu chí + sửa lỗi ngữ pháp (+20 XP).",
        ],
        "shortcuts_or_tips": "Bấm trực tiếp vào các từ tô đỏ/vàng trong kết quả Luyện Nói để nghe hệ thống đọc chậm 0.75x.",
        "keywords": "tieng anh english studio luyen noi speaking luyen viet writing ielts vstep toeic phat am micro cham 4 tieu chi",
    },
    {
        "module_id": "document_studio",
        "title": "Trợ lý Tài liệu AI (PDF / Word / TXT / MD)",
        "route": "/documents",
        "route_prefixes": ["/documents"],
        "roles": ["STUDENT", "TEACHER", "ADMIN"],
        "summary_vi": "Tải lên tệp đề cương PDF/DOCX/TXT/MD (tối đa 5 MB) hoặc dán văn bản để AI tự động tóm tắt, rút khái niệm cốt lõi, tạo Flashcard đẩy thẳng sang SM-2 và sinh 5 câu trắc nghiệm ôn tập.",
        "how_to_steps": [
            "Vào mục Tài liệu AI, kéo thả tệp PDF/DOCX/TXT/MD (<= 5 MB) hoặc dán nội dung vào ô văn bản.",
            "Hệ thống xử lý an toàn trong RAM, kiểm tra Magic Bytes và hiển thị 3 tab: Tóm tắt | Flashcard | Quiz 5 câu.",
            "Bấm 'Đẩy sang thẻ ôn SM-2' (+15 XP) để ôn lại tự động theo chu kỳ trí nhớ dài hạn.",
        ],
        "shortcuts_or_tips": "Tài liệu cá nhân của bạn được bảo mật cô lập tuyệt đối theo tài khoản (IDOR) và tự động tích hợp vào RAG riêng của bạn.",
        "keywords": "tai lieu ai pdf word docx upload tai file tom tat flashcard magic bytes 5mb",
    },
    {
        "module_id": "quizzes_2025",
        "title": "Đề kiểm tra Chuẩn 2025 & Gia sư Socratic",
        "route": "/quizzes",
        "route_prefixes": ["/quizzes"],
        "roles": ["STUDENT", "TEACHER", "ADMIN"],
        "summary_vi": "21 đề kiểm tra / 126 câu hỏi chuẩn cấu trúc thi 2025 gồm 3 Phần (MCQ, Đúng/Sai chùm 4 ý lũy tiến 0.10–1.00, Trả lời ngắn), tích hợp gợi ý Socratic 3 tầng và in đề A4 kèm Ma trận.",
        "how_to_steps": [
            "Chọn đề kiểm tra phù hợp khối lớp, chọn chế độ 'Luyện tập' (chấm từng câu + mở Socratic) hoặc 'Thi thật'.",
            "Khi gặp câu khó, bấm 'Gợi ý Socratic' để mở dần từng tầng tư duy mà không lộ đáp án quá sớm.",
            "Sau khi nộp bài, xem giải chi tiết, gắn thẻ nguyên nhân lỗi sai và bấm 'In đề A4' nếu muốn xuất bản giấy.",
        ],
        "shortcuts_or_tips": "Phím tắt phòng thi: ← / → chuyển câu, 1–4 chọn đáp án A–D, F cắm cờ đánh dấu xem lại.",
        "keywords": "de kiem tra de thi 2025 dung sai 4 y socratic goi y 3 tang in de a4 luyen tap thi thu",
    },
    {
        "module_id": "sm2_review",
        "title": "Ôn tập Ngắt quãng SM-2 (Flashcards Công thức)",
        "route": "/student/review",
        "route_prefixes": ["/student/review"],
        "roles": ["STUDENT", "TEACHER", "ADMIN"],
        "summary_vi": "Hệ thống ghi nhớ công thức KaTeX và câu từng làm sai bằng thuật toán lặp lại ngắt quãng SuperMemo-2 (SM-2), tự động hẹn lại lịch ôn ngay trước lúc bạn sắp quên.",
        "how_to_steps": [
            "Mở mục Ôn công thức SM-2 và chọn bộ lọc 'Đến hạn hôm nay' (hoặc tạo thẻ mới bằng nút 'Tạo thẻ công thức').",
            "Đọc câu hỏi mặt trước, tự nhẩm công thức rồi bấm Space để lật mặt sau kiểm tra lời giải KaTeX.",
            "Chấm mức độ nhớ bằng phím 1 (Quên), 2 (Khó) hoặc 3 (Nhớ chắc) để nhận +10 XP và cập nhật ngày ôn tiếp theo.",
        ],
        "shortcuts_or_tips": "Phím tắt cực nhanh: Space để lật thẻ, phím 1 / 2 / 3 để chấm trí nhớ không cần rời bàn phím.",
        "keywords": "sm2 sm-2 on cong thuc flashcard the on tap ngat quang tri nho dai han tao the",
    },
    {
        "module_id": "mistake_notebook",
        "title": "Sổ tay Câu sai & Siêu nhận thức",
        "route": "/student/mistakes",
        "route_prefixes": ["/student/mistakes"],
        "roles": ["STUDENT", "TEACHER", "ADMIN"],
        "summary_vi": "Tự động gom toàn bộ câu hỏi bạn từng làm sai, phân loại nguyên nhân lỗi (siêu nhận thức) và tạo phiên luyện lại trực tiếp cho tới khi làm chủ hoàn toàn.",
        "how_to_steps": [
            "Mở Sổ tay câu sai và lọc trạng thái 'Chưa khắc phục' để xem danh sách câu sai tồn đọng.",
            "Bấm 'Bắt đầu phiên luyện lại' để giải trực tiếp các câu sai ngay trên trang.",
            "Trả lời đúng câu nào hệ thống tự động chuyển sang 'Đã nắm vững', giảm ngay rủi ro trên mô hình ML.",
        ],
        "shortcuts_or_tips": "Gỡ sạch câu sai là một trong 2 yếu tố giúp tăng điểm dự báo ML nhanh nhất theo phân tích SHAP.",
        "keywords": "so tay cau sai loi sai sieu nhan thuc go cau sai luyen lai cau sai",
    },
    {
        "module_id": "daily_arena",
        "title": "Đấu trường Thử thách 5 phút (Daily STEM Sprint)",
        "route": "/student/arena",
        "route_prefixes": ["/student/arena"],
        "roles": ["STUDENT", "TEACHER", "ADMIN"],
        "summary_vi": "Thử thách nhanh 5 câu hỏi liên môn trong 5 phút mỗi ngày giúp khởi động tư duy, nhận ngay +50 XP và duy trì chuỗi ngày học (streak).",
        "how_to_steps": [
            "Vào mục Thử thách 5 phút (hoặc bấm nút 'Bắt đầu 5 phút' ngay trên Góc học tập).",
            "Trả lời lần lượt 5 câu hỏi đa môn trước khi đồng hồ đếm ngược kết thúc.",
            "Nộp bài để xem kết quả, nhận +50 XP thưởng hằng ngày và thắp sáng Bản đồ nhiệt 12 tuần.",
        ],
        "shortcuts_or_tips": "Chỉ cần 5 phút mỗi ngày để giữ chuỗi streak không bị đứt kể cả ngày bận rộn.",
        "keywords": "dau truong thu thach 5 phut daily sprint 50 xp chuoi ngay streak",
    },
    {
        "module_id": "focus_pomodoro",
        "title": "Phòng Tập trung Tự học Pomodoro & Web Audio API",
        "route": "/student/focus",
        "route_prefixes": ["/student/focus"],
        "roles": ["STUDENT", "TEACHER", "ADMIN"],
        "summary_vi": "Không gian tự học sâu với đồng hồ Pomodoro 3 chế độ (25/5 Chuẩn, 50/10 Ôn sâu, 15/3 Nhanh), âm thanh nền tổng hợp thuần Web Audio API (Tiếng mưa nhẹ, Thư viện ấm) và Checklist đầu việc.",
        "how_to_steps": [
            "Chọn khung giờ (25/5, 50/10 hoặc 15/3), chọn môn học mục tiêu và thêm 2–3 đầu việc vào Checklist bên phải.",
            "Bật âm thanh nền Mưa nhẹ hoặc Thư viện ấm và kéo thanh âm lượng vừa tai, sau đó nhấn 'Bắt đầu tập trung'.",
            "Khi hết giờ (hoặc bấm 'Hoàn thành sớm' sau >= 10 phút), hệ thống phát chuông, cộng +20/+35 XP (tối đa 4 lượt/ngày) và ghi lên Bản đồ nhiệt 12 tuần.",
        ],
        "shortcuts_or_tips": "Âm thanh nền tự động tắt sạch khi bạn rời trang, không tốn dung lượng mạng tải file mp3.",
        "keywords": "phong tap trung pomodoro web audio tieng mua thu vien am dong ho tap trung checklist hoan thanh som",
    },
    {
        "module_id": "portfolio_tt22",
        "title": "Học bạ Điện tử Thông tư 22 & Chứng nhận A4",
        "route": "/student/portfolio",
        "route_prefixes": ["/student/portfolio"],
        "roles": ["STUDENT", "TEACHER", "ADMIN"],
        "summary_vi": "Tổng hợp điểm trung bình môn theo công thức Thông tư 22/2021, Bản đồ nhiệt chuyên cần 12 tuần (84 ngày), thành tích liên thông Coding/English/Docs và Chứng nhận hoàn thành môn học chuẩn A4.",
        "how_to_steps": [
            "Mở mục Học bạ & Chứng nhận trên nhóm Hồ sơ & Thi đua.",
            "Chuyển đổi giữa Học kỳ I, Học kỳ II hoặc Cả năm để xem ĐTB và xếp loại (Tốt / Khá / Đạt / Chưa đạt).",
            "Bấm 'In Học bạ A4' hoặc bấm vào từng Chứng nhận môn học để xuất bản in nền trắng chữ đen sắc nét.",
        ],
        "shortcuts_or_tips": "Cả bài học 5E, Lab, Quiz, Sprint và phiên Pomodoro hoàn thành đều đổ trực tiếp lên Bản đồ nhiệt 84 ngày.",
        "keywords": "hoc ba dien tu thong tu 22 chung nhan a4 in hoc ba ban do nhiet 12 tuan 84 ngay",
    },
    {
        "module_id": "classrooms_tt22",
        "title": "Lớp học STEM, Diễn đàn KaTeX & Sổ điểm Thông tư 22",
        "route": "/classrooms",
        "route_prefixes": ["/classrooms"],
        "roles": ["STUDENT", "TEACHER", "ADMIN"],
        "summary_vi": "Quản lý lớp học STEM trực tuyến theo mã mời (ví dụ NCT-10A1), giao và nộp nhiệm vụ có hạn nộp, diễn đàn thảo luận hỗ trợ công thức KaTeX và Sổ điểm Thông tư 22 xuất CSV an toàn.",
        "how_to_steps": [
            "Học sinh nhập mã lớp giáo viên cung cấp để tham gia; Giáo viên bấm 'Tạo lớp học mới' để sinh mã mời.",
            "Vào chi tiết lớp để xem 4 tab: Nhiệm vụ lớp | Diễn đàn KaTeX | Sổ điểm Thông tư 22 | Thành viên.",
            "Giáo viên nhập điểm thực hành TX/GK/CK và bấm 'Xuất CSV Thông tư 22' (đã chống CSV Formula Injection).",
        ],
        "shortcuts_or_tips": "Học sinh vào tab Sổ điểm chỉ xem được đúng dòng điểm của bản thân (bảo vệ IDOR tuyệt đối).",
        "keywords": "lop hoc stem ma lop tham gia lop nhiem vu dien dan katex so diem thong tu 22 xuat csv excel",
    },
    {
        "module_id": "teacher_quizzes_bloom",
        "title": "Soạn đề Master-Detail & Sinh đề Thích ứng Bloom",
        "route": "/teacher/quizzes-master-detail",
        "route_prefixes": ["/teacher/quizzes-master-detail"],
        "roles": ["TEACHER", "ADMIN"],
        "summary_vi": "Công cụ chuyên sâu cho Giáo viên soạn/nhân bản đề thi 3 Phần 2025, gắn mức tư duy Bloom, sinh đề thích ứng tự động theo Ma trận và xuất bản in Đề + Ma trận + Đáp án A4.",
        "how_to_steps": [
            "Chọn đề ở danh sách bên trái hoặc bấm tạo đề mới / sinh đề thích ứng theo tỉ lệ Bloom.",
            "Thêm câu hỏi thuộc đủ 4 định dạng (MCQ, Đúng/Sai 4 ý, Số học, Điền khuyết) kèm gợi ý Socratic.",
            "Bấm 'In đề thi & Ma trận A4' để xuất đề sẵn sàng phát tại lớp học.",
        ],
        "shortcuts_or_tips": "Có thể nhân bản nhanh một đề có sẵn rồi chỉnh sửa để tạo nhiều mã đề.",
        "keywords": "soan de master detail bloom sinh de thich ung ma tran dac ta giao vien tao de thi",
    },
    {
        "module_id": "teacher_dashboard",
        "title": "Dashboard Sư phạm & Báo cáo A4",
        "route": "/teacher/dashboard",
        "route_prefixes": ["/teacher/dashboard"],
        "roles": ["TEACHER", "ADMIN"],
        "summary_vi": "Bảng phân tích tổng thể kết quả học tập theo phân môn, khối lớp, phân bố xếp loại Thông tư 22, biểu đồ tương tác Recharts và xuất Báo cáo Sư phạm A4.",
        "how_to_steps": [
            "Lọc báo cáo theo phân môn STEM hoặc khối lớp 6–12 trên thanh điều khiển đầu trang.",
            "Theo dõi 4 KPI trọng tâm, biểu đồ điểm trung bình và tỷ lệ đạt chuẩn Thông tư 22.",
            "Bấm 'In Báo cáo A4' để xuất báo cáo phục vụ họp tổ chuyên môn.",
        ],
        "shortcuts_or_tips": "Kết hợp cùng Phòng Lab AI (/ai-lab) để xem cảnh báo sớm ML chi tiết từng học sinh.",
        "keywords": "dashboard su pham bao cao a4 bieu do thong ke giao vien phan tich lop",
    },
    {
        "module_id": "ai_ml_lab",
        "title": "Phòng Lab AI & ML (AutoML · SHAP · What-If · Local RAG · NLP)",
        "route": "/ai-lab",
        "route_prefixes": ["/ai-lab"],
        "roles": ["TEACHER", "ADMIN"],
        "summary_vi": "Trung tâm quan sát toàn bộ 3 lõi AI/ML tự huấn luyện (.joblib): AutoML 4 phân loại + 3 hồi quy, biểu đồ SHAP cá nhân hóa, bộ trượt What-If 8 yếu tố, thử nghiệm Local RAG 130 học liệu và Mô hình NLP Ý định Pando.",
        "how_to_steps": [
            "Xem bảng đối chứng AutoML (Accuracy, Macro-F1, ROC-AUC OvR, MAE, R²) và thẻ mô hình NLP Pando.",
            "Bấm vào bất kỳ học sinh nào trong bảng Cảnh báo sớm phía dưới để xem biểu đồ SHAP lý giải nguyên nhân điểm.",
            "Kéo 8 thanh trượt What-If để thử kịch bản cải thiện; Admin có thể bấm 'Huấn luyện lại' để cập nhật .joblib trực tiếp.",
        ],
        "shortcuts_or_tips": "Đây là màn hình trực quan nhất để trình diễn năng lực Machine Learning & Explainable AI thực chiến.",
        "keywords": "phong lab ai ml automl shap what if huan luyen lai retrain canh bao som rag nlp joblib",
    },
    {
        "module_id": "admin_system",
        "title": "Quản trị Hệ thống, RBAC & Sao lưu JSON",
        "route": "/admin/system",
        "route_prefixes": ["/admin/system"],
        "roles": ["ADMIN"],
        "summary_vi": "Bảng điều hành dành riêng cho Quản trị viên: quản lý tài khoản & phân quyền RBAC (Khóa/Mở/Đổi vai trò), theo dõi nhật ký bảo mật audit_logs và sao lưu toàn bộ 45 bảng CSDL JSON.",
        "how_to_steps": [
            "Mở mục Quản trị Hệ thống (chỉ hiển thị với tài khoản ADMIN).",
            "Dùng bảng người dùng để tạo tài khoản mới, đổi vai trò hoặc khóa tài khoản vi phạm.",
            "Kiểm tra nhật ký audit_logs (kể cả sự kiện BLOCK_403) và bấm 'Tải bản sao lưu JSON' định kỳ.",
        ],
        "shortcuts_or_tips": "Hệ thống tự chặn việc Admin tự khóa hoặc tự hạ quyền chính mình để tránh mất quyền quản trị.",
        "keywords": "quan tri he thong admin rbac sao luu backup json nhat ky audit logs khoa tai khoan",
    },
    {
        "module_id": "shortcuts_and_settings",
        "title": "Phím tắt Học tập, Giao diện Sáng/Tối & Bộ Công cụ STEM",
        "route": "/student/home",
        "route_prefixes": [],
        "roles": ["STUDENT", "TEACHER", "ADMIN"],
        "summary_vi": "Hệ thống tích hợp phím tắt tốc độ cao, chế độ Sáng (Playful Daylight) / Tối (Cozy Midnight) đạt WCAG AA và Bộ Công cụ STEM (Máy tính khoa học, Đổi đơn vị SI, Bảng Tuần hoàn).",
        "how_to_steps": [
            "Bấm Ctrl+K để tìm kiếm toàn cục 6 phân hệ; bấm Alt+P để mở/đóng nhanh Gia sư AI Pando.",
            "Bấm Alt+C để bật Bộ Công cụ STEM (máy tính, đổi đơn vị, bảng tuần hoàn); bấm Alt+T đổi Nền Sáng/Tối.",
            "Bấm phím [ để thu gọn Sidebar và phím ? để mở bảng tra cứu đầy đủ mọi phím tắt.",
        ],
        "shortcuts_or_tips": "Nhấp vào tên/ảnh đại diện góc trên phải để đổi Khối lớp, Bộ SGK, in báo cáo A4 hoặc đăng xuất.",
        "keywords": "phim tat ctrl k alt c alt t alt p dark mode nen toi nen sang may tinh khoa hoc bang tuan hoan doi don vi sidebar",
    },
]

_KB_LOCK = threading.Lock()
_KB_INDEX: dict[str, Any] = {"vectorizer": None, "matrix": None}


def _ensure_kb_index() -> dict[str, Any]:
    with _KB_LOCK:
        if _KB_INDEX["vectorizer"] is not None:
            return _KB_INDEX
        corpus = [
            normalize_vi_for_intent(
                f"{m['title']} {m['summary_vi']} {' '.join(m['how_to_steps'])} {m['shortcuts_or_tips']} {m['keywords']}"
            )
            for m in SYSTEM_KB_MODULES
        ]
        vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
        mat = vec.fit_transform(corpus)
        _KB_INDEX["vectorizer"] = vec
        _KB_INDEX["matrix"] = mat
        return _KB_INDEX


def find_module_by_route(current_route: str) -> Optional[dict[str, Any]]:
    """Nhận diện đúng phân hệ người dùng đang mở dựa vào current_route."""
    route = (current_route or "").strip().lower()
    if not route:
        return None
    if "/simulation" in route:
        return next((m for m in SYSTEM_KB_MODULES if m["module_id"] == "simulations_lab"), None)
    best: Optional[dict[str, Any]] = None
    best_len = -1
    for m in SYSTEM_KB_MODULES:
        for pref in m.get("route_prefixes", []):
            if route == pref or route.startswith(pref):
                if len(pref) > best_len:
                    best = m
                    best_len = len(pref)
    return best


def get_route_display_label(current_route: str) -> str:
    mod = find_module_by_route(current_route)
    if mod:
        return mod["title"]
    return "STEM-EduAI V8.1"


def search_system_kb(
    query: str,
    current_route: str = "",
    role: str = "STUDENT",
    top_k: int = 2,
) -> list[dict[str, Any]]:
    """Tìm kiếm phân hệ hệ thống khớp nhất câu hỏi hướng dẫn sử dụng."""
    plain = strip_vi_accents((query or "").lower())
    route_mod = find_module_by_route(current_route)

    # Nếu người dùng hỏi đích danh về màn hình đang mở ("trang này", "màn hình này", "ở đây")
    if route_mod and any(
        k in plain
        for k in ("trang nay", "man hinh nay", "o day", "chuc nang nay", "nut nay", "cai nay dung sao")
    ):
        return [route_mod]

    idx = _ensure_kb_index()
    q_norm = normalize_vi_for_intent(query)
    q_vec = idx["vectorizer"].transform([q_norm])
    sims = cosine_similarity(q_vec, idx["matrix"]).ravel()

    role_upper = (role or "STUDENT").upper()
    scored: list[tuple[float, dict[str, Any]]] = []
    for i, sim_val in enumerate(sims):
        mod = SYSTEM_KB_MODULES[i]
        score = float(sim_val)
        if role_upper in mod["roles"]:
            score += 0.03
        # Cộng điểm nhẹ nếu khớp từ khóa đặc thù
        kw_tokens = [w for w in strip_vi_accents(mod["keywords"]).split() if len(w) >= 3]
        hits = sum(1 for w in kw_tokens if w in plain)
        if hits > 0:
            score += min(0.35, hits * 0.08)
        scored.append((score, mod))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    results = [m for sc, m in scored[:top_k] if sc > 0.05]
    if not results and route_mod:
        return [route_mod]
    if not results:
        return [SYSTEM_KB_MODULES[0]]
    return results
