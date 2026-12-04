# STEM-EduAI V3.1 — Hệ thống Hỗ trợ Học tập STEM & 12 Phòng Thí nghiệm Ảo (Đề tài 125)

> **Đồ án Cơ sở 2 — Ngành Công nghệ Thông tin**  
> **Trường Đại học Nam Cần Thơ — Khoa Công nghệ Thông tin**  
> - **Sinh viên thực hiện:** Nguyễn Huy Hoàng (MSSV: `234948` — Lớp: `DH23TIN05`)  
> - **Giảng viên hướng dẫn:** ThS. Võ Văn Phúc  
> - **Phiên bản hiện tại:** `V3.1` (*Giao diện Học thuật Tinh gọn · Hệ sinh thái 12 Phòng Mô phỏng HTML5 Canvas 60 FPS · Sư phạm 5E · Thang Bloom · Gia sư Socratic 3 tầng · Lặp lại ngắt quãng SM-2*)

---

## 1. Điểm nhấn Nâng cấp V3.1 — Tinh gọn Giao diện & 12 Phòng Thí nghiệm Ảo

1. **Giao diện Học thuật Tinh gọn (*Refined Academic Minimalism*):**
   - **Header 56px tối giản:** Tối đa 3 thành phần bên phải (`Ctrl K` Tìm nhanh, nút chuyển Sáng/Tối `Alt + T`, và Menu tài khoản gộp *Phím tắt `?`*, *In báo cáo A4*, *Đăng xuất*).
   - **Góc học tập Học sinh (`/student/home`):** Một dải KPI phẳng có vạch chia dọc mảnh, 1 khối hành động ưu tiên duy nhất, khu vực **3 Tab phân tách** (*4 Trụ cột STEM* · *Biểu đồ Năng lực* · *Bài học gần đây*) và cột phải chỉ 2 khối cô đọng (*Nhắc ôn & Câu sai* + *Nhận xét AI*).
   - **Loại bỏ triệt để hộp lồng hộp & viền cầu vồng:** Sử dụng chấm màu phân môn 8px tinh tế, đường viền 1px đồng nhất trên cả chế độ Sáng (`#F4F6F9`) và Tối (`#0B1017`).
2. **Thư viện & Studio 12 Phòng Mô phỏng HTML5 Canvas 60 FPS (`/simulations` & `/simulations/:simId`):**
   - Tách mô-đun sạch sẽ thành **12 Engine Canvas độc lập** (`frontend/src/components/Simulations/engines/`), đăng ký qua `simulationRegistry.js` cùng **12 minh họa Vector SVG** (`SimulationThumbnail.jsx`).
   - Hỗ trợ tương tác chuột trực tiếp (vẽ mê cung tường vật cản trên đồ thị lưới, kéo thả đầu mũi tên vectơ 2D, nhấp công tắc cổng logic), Chế độ Tập trung (*Lab Focus*), Ghi bảng số liệu nhiều lần đo + đồ thị Recharts, Phiếu Giả thuyết/Kết luận, xuất CSV UTF-8 BOM và In Phiếu A4.
   - Kiểm tra biên **BVA hai lớp** (Frontend + Backend HTTP 400 cho giá trị vượt biên, tập enum không hợp lệ và tiêu cự thấu kính `f = 0`).

---

## 2. Danh mục 12 Phòng Thí nghiệm Ảo Đa môn STEM (3 SCI · 3 TECH · 3 ENG · 3 MATH)

| Trụ cột | Mã `sim_type` | Tên phòng mô phỏng | Khối | Đặc điểm tương tác & BVA nổi bật |
| --- | --- | --- | :---: | --- |
| **SCI** | `PROJECTILE_MOTION` | Ném xiên 2D & Quỹ đạo Parabol | 10 | `v0 [5,100]`, `angle [0,90]`, `g [1.6,24.8]`, Ghost Trail so sánh hai góc phụ nhau |
| **SCI** | `CHEM_REACTION` | Động học Hóa học & Va chạm Phân tử | 10 | `temp_c [10,100]`, `conc_m [0.1,5]`, công tắc Xúc tác hạ năng lượng hoạt hóa `Ea` |
| **SCI** | `PENDULUM_ENERGY` | Con lắc đơn & Bảo toàn Cơ năng | 10 | Tích phân vi phân RK4, biểu đồ cột cơ năng `Wđ – Wt – W`, hệ số ma sát `damping [0,0.15]` |
| **TECH** | `BINARY_SEARCH` | Tìm kiếm Nhị phân O(log n) | 10 | Trực quan 3 con trỏ `Left – Mid – Right`, so sánh số bước thực tế với tìm tuần tự `O(n)` |
| **TECH** | `SORTING_ALGO` | Đấu trường Thuật toán Sắp xếp | 11 | So sánh `Bubble`, `Selection`, `Insertion Sort`, đếm phép so sánh/hoán vị, chạy từng bước |
| **TECH** | `PATHFINDING_GRID` | Tìm đường trên Đồ thị Lưới 2D | 11 | Kéo chuột vẽ/xóa tường vật cản trực tiếp, so sánh `BFS`, `DFS` và `Dijkstra` |
| **ENG** | `LOGIC_CIRCUIT` | Cổng Logic Số & Bảng Chân trị | 10 | Đầy đủ 6 cổng `AND, OR, XOR, NOT, NAND, NOR`, nhấp công tắc trên mạch & bảng chân trị sống |
| **ENG** | `OHM_CIRCUIT` | Mạch Định luật Ohm & Cầu phân áp | 9 | Hai chế độ `SERIES` / `PARALLEL`, dòng điện tích trôi tỉ lệ `I`, đèn tải theo công suất `P` |
| **ENG** | `OPTICS_LENS` | Quang hình học — Thấu kính Hội tụ & Phân kỳ | 9 | `focal_cm [-30,30]` (chặn `f = 0`), dựng 3 tia sáng đặc biệt, bảo vệ ảnh vô cực tại `d = f` |
| **MATH** | `GRAPH_FUNCTION` | Khảo sát Hàm bậc hai Parabol | 10 | Tọa độ đỉnh `I`, trục đối xứng, biệt thức `Δ`, nghiệm cắt `Ox` và Ghost Trail so sánh |
| **MATH** | `TRIG_UNIT_CIRCLE` | Vòng tròn Lượng giác & Sóng Hình Sin | 11 | Đồng bộ đường tròn đơn vị với đồ thị `sin(θ), cos(θ)`, bảo vệ tiệm cận `tan(90°/270°)` |
| **MATH** | `VECTOR_2D` | Vectơ 2D, Tổng hợp Lực & Tích vô hướng | 10 | Kéo thả trực tiếp đầu mũi tên `u, v` trên `Oxy`, hình bình hành `u ± v`, tích vô hướng & góc `θ` |

---

## 3. Cấu trúc Thư mục Dự án

```text
stem-eduai/
├── backend/
│   ├── app/
│   │   ├── main.py                      # FastAPI, CORS, Middlewares & /api/health/deep
│   │   ├── core/                        # migrations.py (v3.1.0 Table Recreation), middleware.py, database.py (WAL), security.py, sanitizer.py, grading.py
│   │   ├── ai_engine/                   # competency_classifier.py, socratic_tutor.py, spaced_repetition.py
│   │   ├── repositories/                # BaseRepository (100% Parameterized Query chống SQLi)
│   │   ├── schemas/                     # auth.py, curriculum.py, quiz.py (12 sim_types), learning.py, pedagogy.py
│   │   ├── services/                    # auth, curriculum, simulation (BVA 2 lớp), quiz_ai, learning, analytics, pedagogy
│   │   └── routers/                     # auth, subjects, lessons, simulations (/{sim_id} + filter), quizzes, ai, dashboard, admin, student, pedagogy
│   ├── database/                        # schema_sqlite.sql & schema_postgresql.sql (3NF)
│   ├── tests/                           # 127 Test Case tự động (G4.1 + G4.2 + V2.0 + V3.0 + V3.1)
│   └── requirements.txt
├── frontend/
│   ├── index.html                       # Google Fonts (Be Vietnam Pro + IBM Plex Sans) + Zero-FOUC theme script
│   ├── src/
│   │   ├── context/                     # AuthContext.jsx, ThemeContext.jsx
│   │   ├── constants/                   # stemConstants.js
│   │   ├── components/
│   │   │   ├── Simulations/             # simulationRegistry.js, SimulationThumbnail.jsx & engines/ (12 Canvas engines)
│   │   │   ├── Auth/                    # ProtectedRoute.jsx, LoginPreviewCanvas.jsx
│   │   │   ├── UI/                      # ErrorBoundary, ShortcutHelpModal, ThemeToggle, MathMarkdown, Skeleton, Toast, Modal, CommandSearchModal
│   │   │   ├── Quiz/                    # QuestionRenderer (Bloom + Socratic 3 tầng), QuestionNavigator
│   │   │   └── Layout/AppShell.jsx      # Header 56px tối giản (max 3 phần tử phải), Sidebar thu gọn ([), Lab Focus
│   │   └── pages/                       # 12 màn hình (SimulationCatalogPage mới + 6 trang Code Splitting)
│   └── package.json
├── .env.example
└── README.md
```

---

## 4. Hướng dẫn Cài đặt & Khởi chạy

```powershell
# 1. Tạo tệp môi trường
Copy-Item .env.example .env

# 2. Khởi chạy Backend FastAPI (Cổng 8000)
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# 3. Khởi chạy Frontend React + Vite (Cổng 5173)
cd frontend
npm install
npm run dev
```

- Ứng dụng web: **http://localhost:5173** · Thư viện 12 Lab: **http://localhost:5173/simulations**
- Deep Health Check: **http://localhost:8000/api/health/deep** · Swagger UI: **http://localhost:8000/docs**
- Tài khoản mẫu (mật khẩu chung `123456`): Học sinh `hs_nhu`, Giáo viên `gv_phuc`, Quản trị `admin_hoang`.

---

## 5. Kiểm thử Tự động & Đóng gói Production

```powershell
# Chạy toàn bộ 5 bộ kiểm thử tự động (127 Test Case: G4.1 + G4.2 + V2.0 + V3.0 + V3.1)
.\backend\.venv\Scripts\python.exe -m pytest -v backend/tests/test_g4_1_suite.py backend/tests/test_g4_2_security.py backend/tests/test_v2_upgrade.py backend/tests/test_v3_pedagogy_architecture.py backend/tests/test_v3_1_simulations.py

# Kiểm tra ESLint và build Production (Code Splitting)
cd frontend
npm run lint
npm run build
```

---

## 6. Hướng phát triển mở rộng tương lai
1. **Chia sẻ & So sánh Kịch bản Thí nghiệm theo Lớp học:** Cho phép giáo viên tạo liên kết preset tham số BVA (ví dụ bài toán ném xiên mục tiêu hoặc mê cung tùy chỉnh) giao trực tiếp cho học sinh nộp phiếu thực hành.
2. **Phòng Mô phỏng Vật lý Sóng & Mạch Tổ hợp Đa bit:** Mở rộng thêm mô phỏng giao thoa sóng cơ 2 nguồn kết hợp, mạch cộng toàn phần 4-bit (Ripple-Carry Adder) và hồi quy tuyến tính trực quan cho Khoa học Dữ liệu.
3. **Chế độ Ngoại tuyến (PWA) & Đồng bộ hàng đợi SM-2:** Cho phép học sinh thực hành 12 phòng Canvas và ôn tập thẻ công thức ngay cả khi mất mạng ở phòng tin học trường học, tự động đồng bộ kết quả khi có kết nối.
