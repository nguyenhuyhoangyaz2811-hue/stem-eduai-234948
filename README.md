# STEM-EduAI V8.3 (Mastery + Pando AI Tutor & Teacher Copilot Edition) — Hệ thống Học tập STEM, Lập trình, Tiếng Anh & AI Machine Learning (Đề tài 125)

> **Đồ án Cơ sở 2 — Ngành Công nghệ Thông tin**  
> **Trường Đại học Nam Cần Thơ — Khoa Công nghệ Thông tin**  
> - **Sinh viên thực hiện:** Nguyễn Huy Hoàng (MSSV: `234948` — Lớp: `DH23TIN05`)  
> - **Giảng viên hướng dẫn:** ThS. Võ Văn Phúc  
> - **Phiên bản hoàn thiện:** **`V8.3`** (*Trợ lý AI Nhận diện Vai trò "Pando AI Tutor & Teacher Copilot" (`pando_intent_bundle.joblib`, 16 ý định VN = 12 Học sinh + 4 Giáo viên · 3.279 mẫu · đối chứng 4 thuật toán NLP · Accuracy 94.81% · Macro-F1 94.82%, AI RBAC Guard chống rò rỉ dữ liệu lớp học, Phân tích lớp TT22/ML, Kèm cặp 1-1 SHAP, Soạn Giáo án 5E & Ma trận Đề 2025, Kho Bản nháp Sư phạm, Giao bài 1 chạm, Multi-Turn Memory 5 lượt, Mini-Quiz & Active Learning) · Hybrid Dense-Sparse Chunked RAG (130 học liệu → 426 chunks · 96-dim TruncatedSVD LSA + TF-IDF · RRF < 25ms) · AutoML 4 Phân loại + 3 Hồi quy `.joblib` · Explainable AI SHAP · 50 Bài học 5E cân bằng 8 môn · 20 Lab Canvas 60 FPS · 21 Đề thi 2025 / 126 câu · 30 Bài Coding / 66 bài tập · 30 Bài English / 90 bài tập + AI Speaking & Writing Coach · Tài liệu AI PDF/DOCX · Phòng Tập trung Pomodoro + Web Audio API*)

---

## 1. Kiến trúc Tổng thể & Quy mô Hệ thống V8.3

```text
React 18 + Vite 6 + Tailwind CSS (Tactile Playful Craft · Pando Dual-Role Copilot 420↔680px + Voice vi-VN · Web Audio API · Canvas 60 FPS)
        │  JWT Bearer Token · REST JSON · AI RBAC Guard · 0 eval() · 0 dangerouslySetInnerHTML
        ▼
FastAPI 3-Layer Architecture (Routers → Services → BaseRepository, 100% SQL Parameterized Query '?')
        ├── SQLite WAL 3NF (48 bảng · 18 migrations idempotent v2.0.0 → v8.3.0_teacher_ai_copilot · 0 lỗi FK)
        ├── AutoML & Explainable AI (Scikit-learn .joblib · 3.000 mẫu · 4 Classifiers + 3 Regressors · SHAP-style)
        ├── Pando NLP 16-Intent + Slot Extractor (pando_intent_bundle.joblib · 3.279 mẫu · 4 thuật toán · Acc 94.81% · Active Learning)
        ├── Hybrid Dense-Sparse Chunked RAG (426 chunks · Sparse TF-IDF + Dense 96-dim LSA · RRF < 25ms) & System KB (20 phân hệ)
        └── Dual-Role Agentic Engine (Học sinh: Memory/Mini-Quiz/SM-2 · Giáo viên: TT22/ML Class Analytics, Kèm cặp 1-1, 5E/Đề 2025, Giao bài 1 chạm)
```

| Hạng mục | Quy mô thực tế V8.3 | Ghi chú kiểm chứng |
| :--- | :--- | :--- |
| **Cơ sở dữ liệu SQLite 3NF** | **48 bảng** · **18 migrations** | 11 bảng lõi + 37 bảng mở rộng (`tutor_messages`, `tutor_study_plans`, `tutor_plan_items`, `tutor_feedback`, `tutor_active_samples`, `tutor_teacher_drafts`) · `PRAGMA foreign_key_check = 0` |
| **Pando Dual-Role Copilot (`Alt+P`)** | **16 ý định NLP `.joblib`** (12 HS + 4 GV) · **AI RBAC Guard** · **Active Learning** | **Accuracy 94.81% · Macro-F1 94.82% · GroupKFold CV 91.82%** (3.279 mẫu); HS: Multi-Turn Memory, Mini-Quiz (+10 XP), 1-Tap SM-2/Pomodoro · GV/Admin: Phân tích lớp TT22/ML, Kèm cặp 1-1 SHAP, Giáo án 5E/Đề 2025, Kho Bản nháp & Giao bài 1 chạm |
| **Hybrid Dense-Sparse Chunked RAG** | **130 học liệu → 426 semantic chunks** · **96-dim LSA + TF-IDF · RRF** | Lưu `rag_semantic_bundle.joblib`, bảo toàn khối KaTeX `$$...$$`, truy xuất < 25ms ngoại tuyến + tài liệu cá nhân bảo vệ IDOR |
| **Kho bài học STEM 5E (GDPT 2018)** | **50 bài học** (8 môn cân bằng `6–7` bài/môn) | Phủ đủ THCS (Lớp 6–9) & THPT (Lớp 10–12), YCCĐ, 3 bộ SGK (`KNTT` / `CTST` / `CD`), CV 3089 |
| **Phòng Thí nghiệm Ảo** | **20 Phòng Lab Canvas 2D (60 FPS)** | Bao phủ đủ 8 môn STEM, lưu vết thực nghiệm `sim_interactions` |
| **Ngân hàng Đề thi chuẩn 2025** | **21 đề thi** · **126 câu hỏi** | Đủ 3 Phần (`MCQ`, `TRUE_FALSE_GROUP` lũy tiến 0.10–1.00, `NUMERIC`/`FILL_BLANK`) & 4 bậc Bloom + In A4 |
| **Coding Academy (5 nhánh × 4 cấp)** | **30 bài học** · **66 bài tập** | Python, C, C++, Java, HTML/CSS (`<iframe sandbox="">`), sơ đồ SVG & chạy từng bước RAM |
| **English Studio Toàn diện** | **30 bài học** · **90 bài tập** + **Speaking & Writing AI** | Phổ thông 1–12, Giao tiếp 4 cấp, IELTS/TOEIC/VSTEP/Cambridge; chấm phát âm từng từ & viết luận 4 tiêu chí |
| **Tài liệu AI (PDF/DOCX/TXT/MD)** | **Upload trong RAM (≤ 5 MB)** + kiểm Magic Bytes | Tóm tắt + Flashcard SM-2 1 chạm + sinh 5 câu trắc nghiệm, cô lập chặt theo `user_id` |
| **Phòng Tập trung Pomodoro** | **Web Audio API** (`Im lặng` / `Mưa nhẹ` / `Thư viện ấm`) | Hỗ trợ deep-link từ Pando (`?minutes=&subject=`), trần chống spam 4 lượt XP/ngày, liên thông Bản đồ nhiệt 12 tuần |
| **Trải nghiệm UI/UX & Trạng thái** | **Pando SVG cử động** · `PageSkeleton` · `EmptyStateCard` · `ErrorBoundary` | 0 ellipsis Sidebar (`1280–1920px`), `prefers-reduced-motion`, bản in A4 chuẩn nền trắng chữ đen |

---

## 2. Kết quả AutoML Benchmark & Explainable AI (Thực nghiệm V8.0)

Pipeline `backend/app/ai_engine/ml_trainer.py` huấn luyện đối chứng trên **3.000 mẫu phân tầng** (2.400 Train / 600 Test, 5-Fold Stratified Cross-Validation, 8 đặc trưng thực từ SQLite) và tự động chọn mô hình xuất sắc nhất đóng gói vào `stem_ml_bundle.joblib`:

### A. Đối chứng 4 Thuật toán Phân loại Nguy cơ Hổng kiến thức (`LOW_RISK` / `MEDIUM_RISK` / `HIGH_RISK`)

| Thuật toán | Accuracy | Macro-F1 | Weighted-F1 | ROC-AUC (OvR) | 5-Fold CV F1 | Trạng thái |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`LogisticRegression`** | **95.17%** | **95.09%** | **95.13%** | **0.9956** | **94.50%** | **Được AutoML chọn** |
| `RandomForestClassifier` | 92.83% | 92.58% | 92.84% | 0.9921 | 92.29% | Đối chứng |
| `HistGradientBoostingClassifier` | 92.00% | 91.43% | 91.93% | 0.9897 | 92.45% | Đối chứng |
| `ExtraTreesClassifier` | 91.67% | 91.47% | 91.71% | 0.9911 | 92.63% | Đối chứng |

### B. Đối chứng 3 Thuật toán Hồi quy Dự báo Điểm Cuối kỳ (Thông tư 22)

| Thuật toán | MAE (điểm) | RMSE (điểm) | $R^2$ | Trạng thái |
| :--- | :---: | :---: | :---: | :---: |
| **`Ridge`** | **0.1637** | **0.2088** | **99.08%** | **Được AutoML chọn** |
| `GradientBoostingRegressor` | 0.1964 | 0.2475 | 98.71% | Đối chứng |
| `RandomForestRegressor` | 0.2279 | 0.2843 | 98.30% | Đối chứng |

### C. Đối chứng 4 Thuật toán NLP 16 Ý định (12 Học sinh + 4 Giáo viên Copilot) (`pando_intent_bundle.joblib` — V8.3)

Huấn luyện trên **3.279 mẫu câu tiếng Việt có dấu, không dấu & văn nói học sinh/giáo viên** (`2.604` Train / `675` Test chia nghiêm ngặt theo nhóm bằng `GroupShuffleSplit` 80/20 + `5-Fold GroupKFold` không rò rỉ dữ liệu, 16 nhóm ý định), đặc trưng lai `FeatureUnion(Word TF-IDF 1–2g + Char-wb TF-IDF 3–5g)` tích hợp **Active Learning**:

| Thuật toán NLP | Accuracy (Test) | Macro-F1 (Test) | 5-Fold GroupKFold CV | Thời gian train | Trạng thái |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`CalibratedLinearSVC`** | **94.81%** | **94.82%** | **91.82%** | **5.89s** | **Được chọn (`.joblib`)** |
| `LogisticRegression` | 94.07% | 94.02% | 92.40% | 9.04s | Đối chứng |
| `SGDClassifier` | 93.78% | 93.80% | 91.41% | 2.77s | Đối chứng |
| `ComplementNB` | 86.37% | 85.95% | 84.51% | 1.92s | Đối chứng |

- **16 nhóm ý định + Slot Extractor Dual-Role:**
  - *12 ý định Học sinh (V8.1–V8.2):* `SYSTEM_HOWTO`, `LESSON_CONCEPT_QA`, `STUDY_PLAN_CREATE`, `DAILY_REMINDER_NEXT`, `MISTAKE_EXAM_COACH`, `CODING_ENGLISH_COACH`, `FOCUS_MOTIVATION`, `GREETING_META`, `QUIZ_ME_PRACTICE`, `COMPARE_DEEP_DIVE`, `FOLLOWUP_ELABORATE`, `QUICK_ACTION_TOOL`.
  - *4 ý định Giáo viên Copilot (V8.3):* `TEACHER_CLASS_ANALYTICS` (phổ điểm TT22, `HIGH_RISK`, nhóm lỗi Bloom), `TEACHER_INTERVENTION_PLAN` (khớp tên HS trong lớp, chẩn đoán SHAP & lộ trình kèm 1-1 3 bước), `TEACHER_LESSON_EXAM_DRAFT` (soạn khung Giáo án 5E CV 3089 & Ma trận Đề thi 2025 qua Hybrid RAG 426 chunks), `TEACHER_ASSIGNMENT_TOOL` (giao bài 1 chạm vào `class_assignments`, rà soát diễn đàn & Active Learning).
- **AI RBAC Guard & Dual-Role UI (`Alt + P`, `420px ↔ 680px`):** Tự chuyển giao diện giữa **Gia sư AI Pando Pro** (Học sinh) và **Trợ lý Sư phạm / Quản trị Pando** (Giáo viên/Admin với tab **Bản nháp & Giáo án** + nút **Lưu bản nháp** / **Sao chép Markdown** / **Giao ngay cho lớp**); chặn tuyệt đối `STUDENT` truy vấn dữ liệu lớp hoặc điểm học sinh khác (`rbac_guarded=true` trong chat & `403` + `BLOCK_403` trên REST API).

- **Explainable AI cá nhân hóa (SHAP-style Waterfall):** Phân tích đóng góp dương/âm của từng đặc trưng trong 8 yếu tố học tập và ước lượng mức tăng điểm khả thi (*Actionable Gain*) khi cải thiện từng thói quen.
- **Lộ trình Gợi ý Cá nhân hóa Đa lĩnh vực (`/api/ml/recommendations/me`):** Top 5 hành động ưu tiên liên thông STEM 5E, SM-2, Sổ tay câu sai, Coding, English và Phòng Tập trung.

---

## 3. Các Phân hệ Chức năng Chính

1. **Học tập STEM 5E & Phòng Thí nghiệm Ảo (`/curriculum`, `/lessons/:id`, `/simulations`):** 50 bài học 5E (8 môn cân bằng), ghi chú Cornell, ánh xạ 3 bộ SGK & YCCĐ, 20 phòng Lab Canvas 60 FPS.
2. **Đề kiểm tra Chuẩn 2025 & Sổ tay Câu sai / SM-2 (`/quizzes`, `/student/mistakes`, `/student/review`):** 21 đề / 126 câu đủ 3 Phần thi 2025, chấm lũy tiến Đúng/Sai chùm 4 ý, in Đề + Ma trận + Đáp án A4, lặp lại ngắt quãng SM-2.
3. **Coding Academy (`/coding`) & Xưởng Đồ thị – Mã giả (`/sandbox`):** 30 bài / 66 bài tập (Python, C, C++, Java, HTML/CSS), sơ đồ SVG trực quan, mô phỏng từng bước RAM & Console (0 `eval()`, 0 RCE).
4. **English Studio + AI Speaking & Writing Coach (`/english`):** 30 bài / 90 bài tập (K12 1–12, Giao tiếp, Chứng chỉ IELTS/TOEIC/VSTEP/Cambridge), chấm phát âm từng từ bằng DP/Levenshtein và chấm viết luận 4 tiêu chí IELTS/VSTEP/THPT (`+20 XP`, tối đa 3 lần/ngày).
5. **Trợ lý Tài liệu AI (`/documents`) & Gia sư RAG (`StudyCompanionDrawer`):** Phân tích PDF/DOCX/TXT/MD trong RAM (giới hạn 5 MB + kiểm Magic Bytes), tóm tắt + Flashcard SM-2 + 5 câu trắc nghiệm; tìm kiếm toàn cục `Ctrl+K` xuyên suốt 6 phân hệ.
6. **Phòng Tập trung Tự học Pomodoro (`/student/focus`):** 3 chế độ (`25/5 Chuẩn`, `50/10 Ôn sâu`, `15/3 Nhanh`), âm thanh nền tổng hợp 100% bằng **Web Audio API** (`Im lặng` / `Mưa nhẹ` / `Thư viện ấm` + chuông kết thúc), Checklist công việc, trần chống spam 4 lượt XP/ngày và liên thông trực tiếp Bản đồ nhiệt 12 tuần.
7. **Lớp học STEM, Sổ điểm Thông tư 22, Học bạ A4 & Phòng Lab AI (`/classrooms`, `/student/portfolio`, `/teacher/dashboard`, `/ai-lab`, `/admin/system`):** Nhiệm vụ lớp, Diễn đàn KaTeX, công thức $ĐTB_{mhk}$ Thông tư 22, xuất CSV chống Formula Injection, bảng Cảnh báo sớm ML, What-If 8 thanh trượt, đối chứng 4 mô hình NLP 16 ý định + hàng đợi Active Learning duyệt nhãn & huấn luyện lại `.joblib`, Kho Bản nháp Sư phạm Giáo viên và sao lưu 48 bảng JSON.

---

## 4. Hướng dẫn Cài đặt & Khởi chạy Nhanh

### Cách 1: Chạy 1 lệnh trên PowerShell (sau khi đã cài dependencies)

```powershell
# Khởi chạy đồng thời Backend (8000) và Frontend (5173) từ thư mục gốc stem-eduai
Start-Process powershell -ArgumentList "-NoExit","-Command","cd backend; .\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000"
cd frontend; npm run dev
```

### Cách 2: Cài đặt từ đầu

```powershell
# 1. Tạo tệp môi trường (tùy chọn gắn GROQ_API_KEY cho AI LLM trực tuyến; chạy offline vẫn hoạt động 100%)
Copy-Item .env.example .env

# 2. Cài đặt & khởi chạy Backend FastAPI (Cổng 8000)
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
# (Tùy chọn) Huấn luyện lại bộ AutoML Benchmark .joblib:
python -m app.ai_engine.ml_trainer
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# 3. Cài đặt & khởi chạy Frontend React + Vite (Cổng 5173)
cd frontend
npm install
npm run dev
```

- **Ứng dụng web:** `http://localhost:5173`
- **Deep Health Check:** `http://localhost:8000/api/health/deep` (`db_integrity: "ok"`, `foreign_key_issues: 0`, `tables_count: 48`, `migrations_applied: 18`, `ml_model_loaded: true`, `ml_accuracy: 0.9517`, `ml_roc_auc_ovr: 0.9956`, `rag_indexed_docs: 130`, `rag_indexed_chunks: 426`, `tutor_intent_loaded: true`, `tutor_intent_accuracy: 0.9481`)
- **Swagger API Docs:** `http://localhost:8000/docs`

---

## 5. Bộ 12 Tài khoản Demo Trình diễn (Mật khẩu chung: `123456`)

| STT | Tài khoản | Họ tên | Vai trò / Khối & SGK | Hồ sơ Trình diễn (TT22 · ML `.joblib` · Pomodoro) |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `hs_xuatsac` | Trần Minh Khôi | Học sinh • Lớp 12 (`KNTT`) | **Xuất sắc** • TT22: **Tốt** • ML: `LOW_RISK` (~9.7đ), chuỗi 18 ngày, 4 phiên Pomodoro |
| 2 | `hs_kha` | Lê Ngọc Bảo Trâm | Học sinh • Lớp 10 (`CTST`) | **Khá** • TT22: **Khá** • ML: `MEDIUM_RISK` (~7.0đ), mạnh Sinh/Hóa/Tiếng Anh, 3 phiên Pomodoro |
| 3 | `hs_trungbinh` | Phạm Gia Huy | Học sinh • Lớp 9 (`CD`) | **Trung bình** • TT22: **Đạt** • ML: `MEDIUM_RISK` (~5.8đ), 5 câu sai & 6 thẻ SM-2 đến hạn |
| 4 | `hs_yeu` | Đặng Quốc Bảo | Học sinh • Lớp 11 (`KNTT`) | **Yếu — Cảnh báo ML** • TT22: **Chưa đạt** • ML: `HIGH_RISK` (~2.2đ), 9 câu sai tồn đọng |
| 5 | `hs_chuyencode` | Võ Thanh Tùng | Học sinh • Lớp 12 (`CTST`) | **Chuyên Code** • 22/30 bài Coding (~73%), giỏi Tin/Toán/Robotics, 3 phiên Pomodoro |
| 6 | `hs_lop6` | Nguyễn Minh Anh | Học sinh • Lớp 6 (`KNTT`) | **Đầu cấp Khá** • TT22: **Khá** • ML: `MEDIUM_RISK` (~7.1đ), Coding cơ bản & TA Lớp 6 |
| 7 | `hs_nhu` | Nguyễn Thị Huỳnh Như | Học sinh • Lớp 8 (`KNTT`) | Tài khoản học sinh THCS mặc định gốc |
| 8 | `hs_khang` | Võ Hoàng Khang | Học sinh • Lớp 10 (`KNTT`) | Tài khoản học sinh THPT gốc |
| 9 | `hs_khanh` | Lê Quốc Khánh | Học sinh • Lớp 11 (`KNTT`) | Tài khoản học sinh THPT gốc |
| 10 | `gv_phuc` | ThS. Võ Văn Phúc | Giáo viên STEM | Chủ nhiệm lớp `NCT-10A1`, Sổ điểm Thông tư 22, Cảnh báo sớm ML & Phòng Lab AI |
| 11 | `gv_minhanh` | Cô Trần Minh Anh | Giáo viên STEM | Giáo viên phụ trách học liệu & soạn đề 3 Phần 2025 |
| 12 | `admin_hoang` | Nguyễn Huy Hoàng | Quản trị viên (`ADMIN`) | Toàn quyền Quản trị Hệ thống, Sao lưu 48 bảng, Duyệt Active Learning & Huấn luyện lại AutoML/NLP (`/ai-lab`) |

---

## 6. Kiểm thử Tự động & Build Production

```powershell
# Chạy toàn bộ 19 bộ kiểm thử tự động (470 Test Case: G4.1 → V8.3, 100% PASS, 0 warnings)
.\backend\.venv\Scripts\pytest.exe -v backend\tests

# Kiểm tra ESLint (0 lỗi, 0 cảnh báo) và đóng gói Production
cd frontend
npm run lint
npm run build
```
