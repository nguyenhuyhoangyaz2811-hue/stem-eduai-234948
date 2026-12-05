# STEM-EduAI V7.0 — Hệ thống Học tập STEM, Lập trình, Tiếng Anh & AI Machine Learning (Đề tài 125)

> **Đồ án Cơ sở 2 — Ngành Công nghệ Thông tin**  
> **Trường Đại học Nam Cần Thơ — Khoa Công nghệ Thông tin**  
> - **Sinh viên thực hiện:** Nguyễn Huy Hoàng (MSSV: `234948` — Lớp: `DH23TIN05`)  
> - **Giảng viên hướng dẫn:** ThS. Võ Văn Phúc  
> - **Phiên bản hiện tại:** `7.0.0` (*Lõi ML Scikit-learn `.joblib` · Trợ lý Tài liệu PDF/Word Hybrid Groq + TF-IDF · Luyện Nói Tiếng Anh chấm phát âm từng từ · English Studio Lớp 1–12 · Coding Academy 5 nhánh · GDPT 2018 · Đề thi 2025 · Thông tư 22*)

---

## 1. Các Năng lực Cốt lõi & Tuân thủ Chuẩn Bộ GD&ĐT (Phiên bản V7.0)

1. **Lõi AI Machine Learning Tự Huấn Luyện Thật (Scikit-learn `.joblib`) & Phòng Lab AI (`/ai-lab`):**
   - **Pipeline huấn luyện thực (`backend/app/ai_engine/ml_trainer.py`):** Sinh và chuẩn hóa tập dữ liệu học tập 1.200 mẫu (8 đặc trưng thực trích trực tiếp từ SQLite: điểm kiểm tra TB, số lượt làm bài, tỷ lệ hoàn thành bài 5E, số phiên Lab mô phỏng, số câu sai chưa khắc phục, tỷ lệ ghi nhớ SM-2, chuỗi ngày học, độ chính xác câu Vận dụng), chia Train/Test 80/20 có phân tầng kèm 5-fold Cross-Validation.
   - **Hai mô hình học máy xuất trọng số thật (`stem_ml_bundle.joblib`, `stem_ml_metrics.json`, `stem_learning_dataset.csv`):**
     - `RandomForestClassifier` dự báo 3 mức nguy cơ hổng kiến thức (`LOW_RISK` / `MEDIUM_RISK` / `HIGH_RISK`) đạt **Accuracy = 91.25%**, **Macro-F1 = 89.48%**, đầy đủ Precision/Recall & Ma trận nhầm lẫn 3×3.
     - `GradientBoostingRegressor` dự báo điểm cuối kỳ Thông tư 22 đạt **MAE = 0.31 điểm**, **$R^2$ = 97.16%**.
   - **Phòng Lab AI & ML (`/ai-lab` cho Giáo viên/Admin) + Thẻ Dự báo ML trên Góc học tập:** Hiển thị KPI mô hình thật, biểu đồ độ quan trọng đặc trưng (*Feature Importances*), Ma trận nhầm lẫn 3×3, **Trình mô phỏng kịch bản What-If 8 thanh trượt** (`/api/ml/simulate`), bảng Cảnh báo sớm toàn lớp (`/api/ml/predict/students`) và nút **Huấn luyện lại trực tiếp** dành riêng cho Admin (`/api/ml/retrain`, ghi vết `ml_training_runs` & `audit_logs`).
2. **Trợ lý Học qua Tài liệu PDF / Word / TXT / MD (`/documents`):**
   - **Xử lý tệp an toàn tuyệt đối trong RAM (`pypdf` + `python-docx`):** Giới hạn cứng **5 MB** (`413`), kiểm tra **Magic Bytes** thực (`%PDF-`, `PK\x03\x04` → `400` nếu giả đuôi tệp), không ghi tệp người dùng xuống ổ đĩa, khử mã độc HTML/XSS (`sanitize_text()`) và giới hạn 40.000 ký tự.
   - **Động cơ Phân tích Hybrid (Groq LLM + Scikit-learn TF-IDF Extractive Fallback):** Tự động sinh tóm tắt gạch đầu dòng, khái niệm trọng tâm, bộ Flashcard (đẩy 1 chạm sang **SM-2 `review_cards`** chống trùng lặp, `+15 XP`) và **5 câu trắc nghiệm ôn tập** ngay cả khi mất mạng hoặc không có `GROQ_API_KEY`. Cô lập quyền sở hữu tuyệt đối (`403` + ghi `BLOCK_403`).
3. **Luyện Nói Tiếng Anh Chấm Phát Âm Từng Từ (`SpeakingCoachPanel` trên `/english` & `/english/lessons/:slug`):**
   - Tích hợp **Web Speech Recognition API** (`en-US` / `en-GB`) kèm ô nhập/chỉnh transcript dự phòng cho mọi trình duyệt.
   - Chấm căn chỉnh từng từ bằng quy hoạch động **Levenshtein / DP Word Alignment** tại Backend (`POST /api/english/speaking/evaluate`), phân loại màu **Đúng (`CORRECT`) · Gần đúng (`CLOSE`) · Thiếu/Sai (`MISSED`)**, hỗ trợ tương đương dạng viết tắt (`don't` $\leftrightarrow$ `do not`, `I'm` $\leftrightarrow$ `I am`), bấm vào từ sai để nghe phát âm chậm `0.75x`, lưu lịch sử vào `english_speaking_attempts` và cộng `+15 XP` chống trùng lặp khi đạt $\ge 75\%$.
4. **Phân hệ Học Tiếng Anh Toàn diện — English Studio V6.1 (`/english`, `/english/lessons/:slug`):**
   - **3 Lộ trình chuẩn Việt Nam (20 bài học & 60 bài tập):**
     - **Phổ thông Lớp 1–12 (`K12`):** Đủ 12 bài từ Lớp 1 đến Lớp 12 (`Pre-A1 → B1+`), nhóm rõ Tiểu học (1–5) · THCS (6–9) · THPT (10–12), lưu cấu hình lớp vào `english_user_prefs`.
     - **Mất gốc → Giao tiếp (`COMMUNICATION`):** Thanh điều chỉnh 4 nấc (`ZERO` Pre-A1 → `BASIC` A1 → `CONVERSATIONAL` A2 → `CONFIDENT` B1) từ phát âm IPA & ghép câu `S–V–O` đến phỏng vấn/học thuật STEM.
     - **Chứng chỉ & Bằng cấp (`CERTIFICATE`):** 4 chứng chỉ **IELTS**, **TOEIC**, **VSTEP B1–B2**, **Cambridge (KET/PET)** kèm chọn mục tiêu điểm/bậc và **Bài kiểm tra xếp trình độ nhanh 5 câu** (`PlacementCheckModal`).
   - **Phát âm US/UK miễn phí & 4 dạng bài tập tương tác:** Web Speech API (`en-US` / `en-GB`, tốc độ `0.75x / 1.0x`, fallback an toàn), bảng từ vựng kèm IPA, công thức ngữ pháp khối màu, cột **Lỗi người Việt hay mắc (Sai ✗ vs Đúng ✓)**, hội thoại song ngữ có ẩn/hiện dịch và 4 dạng chấm tự động (`MCQ`, `FILL_BLANK` chấp nhận `don't`/`do not`, `SENTENCE_ORDER`, `LISTEN_PICK` ẩn transcript trước khi chấm) + giải thích chi tiết (`why_correct`, `grammar_tip`) và `+15 XP` / `+25 XP` chống trùng lặp.
5. **Phân hệ Học Lập trình Từ Số 0 Đến Thành Thạo — Coding Academy V6.0 (`/coding`, `/coding/lessons/:slug`):**
   - **5 nhánh lập trình × 4 cấp độ (Tiểu học → THCS → THPT → Đại học):** Gồm **Python**, **Ngôn ngữ C**, **Ngôn ngữ C++**, **Java** và **HTML & CSS Thiết kế Giao diện** với **20 bài học có lộ trình 4 chặng** và **41 bài tập thực hành** (migration `v6.0.0_coding_academy` tạo 4 bảng 3NF độc lập `coding_tracks`, `coding_lessons`, `coding_exercises`, `coding_progress`).
   - **Sơ đồ SVG trực quan & Trình chạy từng bước (`CodingDiagramSvg`, `CodeStepperPanel`):** 8 dạng sơ đồ SVG riêng biệt (hộp biến, lưu đồ `if/else`, chu trình vòng lặp, mảng chỉ số, địa chỉ RAM & con trỏ, OOP Class–Object, cây DOM HTML, CSS Box Model), tô sáng từng dòng lệnh, cập nhật bảng biến trong RAM và Console Output từng bước, kèm 3 khối giải thích bản chất (*Tại sao phải viết như vậy?*, *Tại sao chạy ra kết quả như thế?*, *Lỗi người mới hay mắc*).
   - **Thực hành an toàn tuyệt đối (0 `eval()`, 0 `new Function()`, 0 `subprocess`):** Nhánh **HTML & CSS** xem trước trực tiếp qua `<iframe sandbox="" srcDoc={...} />` chặn 100% `<script>` và sự kiện XSS; nhánh **Python/C/C++/Java** hỗ trợ đủ 3 dạng `PREDICT_OUTPUT`, `FILL_CODE`, `FIX_BUG`, ẩn đáp án trước khi chấm, trả đầy đủ `why_solution` & `why_result` và cộng XP chống trùng lặp (`+15 XP`/bài tập, `+25 XP`/bài học).
6. **Học sinh Tự chọn & Lưu Khối lớp (6–12) + Bộ SGK & Nâng cấp Giao diện Design Craft (V5.2):**
   - **Cập nhật hồ sơ học tập 1 chạm (`PATCH /api/auth/me/profile`, `GradeProfileModal.jsx`):** Học sinh bấm nút pill `Lớp X • THCS/THPT` trên Header, chân Sidebar, menu Avatar hoặc đầu Góc học tập để chuyển giữa bất kỳ khối nào từ **Lớp 6 đến Lớp 12** (chia rõ nhóm **THCS 6–9** & **THPT 10–12**) và chọn 1 trong 3 bộ SGK (*Kết nối tri thức* `KNTT`, *Chân trời sáng tạo* `CTST`, *Cánh diều* `CD`). Lưu bền vững qua migration `v5.2.0_student_grade_profile` (`users.preferred_textbook`), chống IDOR tuyệt đối (`user_id` lấy từ JWT), khử XSS trên họ tên và ghi vết `UPDATE_PROFILE` vào `audit_logs`.
   - **Đồng bộ tức thì không cần tải lại trang:** Ngay khi lưu, `AuthContext` đồng bộ lập tức trên `StudentHubPage`, `CurriculumPage`, `LessonDetailPage`, `LearningPathPage`, `SimulationCatalogPage`, `QuizAIPage` và `PortfolioPage` (tự chuyển đổi giữa KHTN THCS và Lý–Hóa–Sinh THPT trên Học bạ TT22).
   - **Chuẩn thẩm mỹ Editorial Daylight (Sáng) & Obsidian Precision (Tối):** Tách lưới 8 môn học sang **4 cột × 2 hàng** thoáng rõ, bổ sung dải 5 ô liên môn trong thẻ Đấu trường 5 phút, phân tầng màu nền–thẻ–viền sắc nét trên Dark Mode (`#0D1017 → #141923 → #1B2230`) và mở rộng lề biểu đồ Recharts (`height=240`, `barSize=22–28`, `radius=[6,6,0,0]`) đảm bảo hiển thị trọn nhãn trục.
7. **Chương trình GDPT 2018 (2 cấp THCS 6–9 & THPT 10–12) & Công văn 3089/BGDĐT-GDTrH (`/curriculum`, `/lessons/:id`):**
   - **Phân cấp tự động theo khối lớp:** Khi lọc **THCS (Khối 6–9)**, hệ thống tự động gom các chủ đề Lý – Hóa – Sinh thành môn tích hợp **Khoa học Tự nhiên (KHTN)** kèm nhãn phân mạch (*Năng lượng & Biến đổi*, *Chất & Biến đổi*, *Vật sống*), song hành với *Toán học*, *Tin học*, *Công nghệ*. Khi lọc **THPT (Khối 10–12)**, hệ thống tách rõ các môn chuyên sâu và phân định bằng huy hiệu giữa **Chính khóa SGK**, **Chuyên đề học tập** (*Định luật Kepler, Thuật toán đồ thị, Phân phối Nhị thức*) và **CLB STEM theo Công văn 3089** (*Cánh tay Robot 2-DOF, Bộ điều khiển PID*).
   - **Ánh xạ 3 bộ Sách giáo khoa & Yêu cầu cần đạt (YCCĐ):** Cho phép học sinh chọn và lưu bộ SGK đang dùng trên trường (*Kết nối tri thức với cuộc sống* `KNTT`, *Chân trời sáng tạo* `CTST`, *Cánh diều* `CD`), đối chiếu trực tiếp tên chương/bài SGK, số tiết dự kiến, Học kỳ I/II và mã YCCĐ.
   - **Khung 5 hoạt động Công văn 3089 / Mô hình 5E:** *1. Xác định vấn đề (Engage)* $\rightarrow$ *2. Khám phá thực nghiệm (Explore)* $\rightarrow$ *3. Nghiên cứu kiến thức nền (Explain)* $\rightarrow$ *4. Vận dụng & Ghi chú Cornell (Elaborate)* $\rightarrow$ *5. Kiểm tra đánh giá (Evaluate)*.
   - Bổ sung 6 chuyên đề 5E chuẩn **KHTN 8–9 & Toán 9** gắn trực tiếp tới các phòng thí nghiệm ảo sẵn có (giữ trọn vẹn 20 phòng Lab Canvas 60 FPS).
8. **Cấu trúc Đề thi 2025 của Bộ GD&ĐT (`/quizzes`, `/master-detail`):**
   - Hỗ trợ đủ **3 Phần đề thi** chuẩn định dạng thi 2025:
     - **Phần I:** Trắc nghiệm nhiều phương án lựa chọn (`MCQ`).
     - **Phần II:** **Trắc nghiệm Đúng/Sai chùm 4 ý `a, b, c, d`** (`TRUE_FALSE_GROUP`), tính điểm lũy tiến chính xác tại Backend theo số ý đúng $k \in \{0,1,2,3,4\}$: `0.00 → 0.10 → 0.25 → 0.50 → 1.00` ($\times$ trọng số câu), bảo mật tuyệt đối đáp án (`is_true`, `explanation` bị loại sạch ở `GET /api/quizzes/{id}/take`).
     - **Phần III:** Trắc nghiệm Trả lời ngắn (`NUMERIC` / `FILL_BLANK`).
   - Chuẩn hóa **4 mức độ nhận thức Bộ GD&ĐT** (**Biết – Hiểu – Vận dụng – Vận dụng cao**), tích hợp sẵn **3 đề kiểm tra chuẩn 3 Phần 2025** (*Giữa kỳ I KHTN 8/9*, *Giữa kỳ I Vật lý 10*, *Cuối kỳ I Toán & Tin học 10*).
   - **Bản in Đề kiểm tra + Ma trận Đặc tả + Đáp án chuẩn A4 (`ExamPrintModal.jsx`):** Xuất bản in sạch bằng CSS `@media print` (quốc hiệu/tiêu ngữ trường học, đề thi 3 Phần hiển thị công thức KaTeX, bảng Ma trận 3 Phần $\times$ 4 mức độ, và bảng Đáp án & Hướng dẫn chấm).
9. **Thông tư 22/2021/TT-BGDĐT — Sổ điểm Lớp học & Học bạ Điện tử A4 (`/classrooms/:classId`, `/student/portfolio`, `/dashboard`):**
   - Tính điểm trung bình môn học kỳ theo đúng công thức Thông tư 22 (làm tròn 1 chữ số thập phân):
     $$ĐTB_{mhk} = \frac{\sum ĐĐG_{tx} + 2 \times \sum ĐĐG_{gk} + 3 \times \sum ĐĐG_{ck}}{\text{Số ĐĐG}_{tx} + 2 \times \text{Số GK} + 3 \times \text{Số CK}}$$
     Tự động gắn cờ *ĐTB tạm tính* khi chưa đủ cột GK/CK và xếp loại chuẩn 4 mức: **Tốt** ($\ge 8.0$), **Khá** ($6.5–7.9$), **Đạt** ($5.0–6.4$), **Chưa đạt** ($< 5.0$).
   - **Tab Sổ điểm Thông tư 22** ngay trong Lớp học (chống IDOR tuyệt đối — học sinh chỉ xem được dòng điểm của chính mình), hỗ trợ giáo viên nhập nhanh cột điểm thực hành/sản phẩm STEM (`TX`/`GK`/`CK`) và xuất **CSV UTF-8 BOM** chống CSV Formula Injection.
   - **Học bạ Điện tử Thông tư 22** trên `/student/portfolio` chuyển đổi linh hoạt *Học kỳ I / Học kỳ II / Cả năm* và in Phiếu Học bạ A4.
10. **Kế thừa trọn vẹn Hệ sinh thái V5.0:** Lớp học STEM & Diễn đàn Hỏi–Đáp KaTeX, Xưởng Đồ thị Giải tích & Bước Thuật toán (0 `eval()`), 20 Phòng Thí nghiệm Ảo Canvas 60 FPS (bổ sung lọc cấp THCS/THPT), Gia sư Socratic 3 tầng, Ôn tập ngắt quãng SM-2 và Chứng nhận STEM A4.

---

## 2. Hướng dẫn Cài đặt & Khởi chạy

```powershell
# 1. Tạo tệp môi trường (tùy chọn gắn GROQ_API_KEY cho AI LLM trực tuyến)
Copy-Item .env.example .env

# 2. Khởi chạy Backend FastAPI (Cổng 8000 — tự nạp hoặc huấn luyện mô hình ML .joblib)
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
# (Tùy chọn) Huấn luyện lại thủ công bộ mô hình Scikit-learn .joblib:
python -m app.ai_engine.ml_trainer
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# 3. Khởi chạy Frontend React + Vite (Cổng 5173)
cd frontend
npm install
npm run dev
```

- Ứng dụng web: **http://localhost:5173**
- Deep Health Check: **http://localhost:8000/api/health/deep** (`version: "7.0.0"`, `migrations_applied: 11`, `db_integrity: "ok"`, `foreign_key_issues: 0`, `ml_model_loaded: true`, `ml_accuracy: 0.9125`)
- Swagger UI: **http://localhost:8000/docs**
- Tài khoản mẫu (mật khẩu chung `123456`, lớp mẫu `NCT-10A1` của `gv_phuc`):

| Tài khoản | Họ tên | Vai trò / Khối & SGK | Nhãn hồ sơ Demo (TT22 & ML `.joblib`) |
| :--- | :--- | :--- | :--- |
| `hs_xuatsac` | Trần Minh Khôi | Học sinh • Lớp 12 (`KNTT`) | **Xuất sắc** • TT22: **Tốt** • ML: `LOW_RISK` (~9.3đ), chuỗi 18 ngày, 1.520 XP |
| `hs_kha` | Lê Ngọc Bảo Trâm | Học sinh • Lớp 10 (`CTST`) | **Khá** • TT22: **Khá** • ML: `MEDIUM_RISK` (~7.8đ), mạnh Sinh/Hóa/Tiếng Anh |
| `hs_trungbinh` | Phạm Gia Huy | Học sinh • Lớp 9 (`CD`) | **Trung bình** • TT22: **Đạt** • ML: `MEDIUM_RISK` (~6.5đ), 5 câu sai & 6 thẻ SM-2 đến hạn |
| `hs_yeu` | Đặng Quốc Bảo | Học sinh • Lớp 11 (`KNTT`) | **Yếu — Cảnh báo ML** • TT22: **Chưa đạt** • ML: `HIGH_RISK` (~2.6đ), 9 câu sai tồn đọng |
| `hs_chuyencode` | Võ Thanh Tùng | Học sinh • Lớp 12 (`CTST`) | **Lệch môn (Chuyên Code)** • 75% Coding Academy, giỏi Tin/Toán/Robotics, yếu Hóa/Sinh & TA mất gốc |
| `hs_lop6` | Nguyễn Minh Anh | Học sinh • Lớp 6 (`KNTT`) | **Đầu cấp Khá** • TT22: **Khá** • Lập trình `PRIMARY`/`MIDDLE`, Tiếng Anh Lớp 6 + Cambridge |
| `hs_nhu` | Nguyễn Thị Huỳnh Như | Học sinh • Lớp 8 (`KNTT`) | Tài khoản học sinh THCS mặc định gốc |
| `hs_khang` / `hs_khanh` | Võ Hoàng Khang / Lê Quốc Khánh | Học sinh • Lớp 10 / 11 (`KNTT`) | Tài khoản học sinh THPT gốc |
| `gv_phuc` | ThS. Võ Văn Phúc | Giáo viên STEM | Chủ nhiệm lớp `NCT-10A1`, Sổ điểm Thông tư 22 & Cảnh báo sớm ML |
| `admin_hoang` | Nguyễn Huy Hoàng | Quản trị viên | Quản trị Hệ thống & Phòng Lab AI/ML (`/ai-lab`) |

---

## 3. Kiểm thử Tự động & Build Production

```powershell
# Chạy toàn bộ 12 bộ kiểm thử tự động (302 Test Case: G4.1 + G4.2 + V2.0 → V7.0)
.\backend\.venv\Scripts\python.exe -m pytest -v backend/tests

# Kiểm tra ESLint và đóng gói Production
cd frontend
npm run lint
npm run build
```

---

## 4. Ba Hướng Mở rộng Thực tế cho Nhà trường Trung học
1. **Đồng bộ Sổ điểm & Học bạ với Hệ thống Quản lý Trường học (VNEDU / SMAS):** Xuất mẫu bảng điểm Thông tư 22 đúng thứ tự cột Excel của VNEDU/SMAS và nhập danh sách học sinh theo lớp bằng tệp CSV đầu năm học.
2. **Ngân hàng Đề thi 2025 Trộn Mã đề Tự động (01–04) Kèm Phiếu Tô Trắc nghiệm A4:** Tự động hoán vị thứ tự câu Phần I, tráo vị trí 4 ý `a–d` Phần II và sinh đồng thời 4 mã đề + bảng đáp án chấm chung trên một lần in cho phòng thi thật.
3. **Phiếu Đánh giá Năng lực Chủ đề STEM theo Rubric Công văn 3089 & Chữ ký số Tổ chuyên môn:** Gắn bảng kiểm tiêu chí (*Xác định vấn đề – Thiết kế giải pháp – Chế tạo/Thử nghiệm – Báo cáo*) trực tiếp vào từng nhiệm vụ lớp học để tự động quy đổi sang cột điểm ĐĐG thường xuyên (×1).
