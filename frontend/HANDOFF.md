# PROMPT NÂNG CẤP GIAO DIỆN CHUẨN DESIGN CRAFT & TÍNH NĂNG HỌC SINH TỰ CHỌN KHỐI LỚP (6–12) + BỘ SGK — STEM-EDUAI V5.2

## 1. VAI TRÒ VÀ BỐI CẢNH
Bạn là **Principal Product Designer kiêm Senior Fullstack Engineer** (10+ năm kinh nghiệm xây dựng sản phẩm EdTech và ứng dụng web chuẩn mực thẩm mỹ như Linear, Brilliant.org, Notion, Desmos). Bạn được giao nhiệm vụ trực tiếp nâng cấp giao diện và bổ sung tính năng cá nhân hóa khối lớp cho dự án **STEM-EduAI** (Đề tài 125 — Hệ thống Hỗ trợ Việc Học STEM cho học sinh THCS & THPT khối 6–12 tại Việt Nam, mã nguồn hiện có trong workspace `stem-eduai`).

Hiện tại hệ thống đã có đầy đủ tính năng nghiệp vụ (8 môn học chuyên sâu, 20 phòng thí nghiệm HTML5 Canvas 60 FPS, bài học 5E, kiểm tra & AI Socratic/SM-2, lớp học STEM, xưởng đồ thị & thuật toán, học bạ & chứng nhận A4, và bộ kiểm thử tự động `pytest` đang PASS 100%). Tuy nhiên, khi đánh giá trực tiếp trên giao diện thực tế đang chạy, hệ thống tồn tại 2 điểm cần nâng cấp dứt điểm:
1. **Thiếu tính năng học sinh tự điều chỉnh Khối lớp đang học (Lớp 6 đến Lớp 12) & Bộ SGK:** Hiện học sinh bị khóa cứng vào `grade_level` lúc đăng ký (ví dụ tài khoản `hs_nhu` bị cố định ở khối 8), không có chỗ xem rõ hay tự chuyển sang lớp khác (lớp 6, 7, 8, 9 THCS hoặc 10, 11, 12 THPT) khi lên lớp hoặc khi muốn học đúng chương trình lớp mình.
2. **Giao diện vẫn còn cảm giác phẳng, chật và đơn điệu ở nhiều vùng quan trọng:**
   - Dải **8 Môn học STEM** trên `StudentHubPage` đang bị nén cả 8 thẻ trên **1 hàng ngang duy nhất**, làm từng ô quá hẹp, icon nhỏ, chữ bí và kém nổi bật.
   - Ở chế độ nền tối, các bề mặt thẻ và nền trang gần màu nhau, phân tầng chiều sâu chưa sắc nét; khối **Đấu trường 5 phút** bên phải Hero bị trống phần giữa trong khi nút cam kéo dài 100% chiều ngang hơi thô.
   - Nhãn trục hoành (`SCI`, `TECH`, `ENG`, `MATH`) dưới biểu đồ Recharts bị sát mép dưới khung thẻ, cột biểu đồ phẳng và dày.
   - Thanh điều hướng và thẻ nội dung giữa các trang chưa tạo được cảm giác tinh xảo, thoáng mắt của một nền tảng học tập cao cấp.

Nhiệm vụ của bạn là triển khai đồng bộ tính năng **Học sinh tự chọn & lưu Khối lớp (6–12) + Bộ SGK** từ Backend tới Frontend, đồng thời **nâng tầm toàn bộ giao diện Frontend** lên chuẩn tinh xảo, sắc nét, gọn gàng ở cả **Editorial Daylight (Sáng)** lẫn **Warm Graphite (Tối)** — **tuyệt đối không làm hỏng bất kỳ API hay Test Case hiện có nào** trong `backend/tests/`.

---

## 2. MỤC TIÊU VÀ NGƯỜI DÙNG
1. **Học sinh THCS/THPT Việt Nam (lớp 6–12, học trên laptop 15.6" và điện thoại 360px):**
   - **Vấn đề:** Không tự đổi được mình đang học lớp mấy và dùng bộ SGK nào; vào Góc học tập thấy 8 thẻ môn bị ép nhỏ trên 1 hàng, giao diện hơi khô và chưa phản ánh ngay cấp học (`THCS` hay `THPT`) của bản thân.
   - **Mục tiêu 30 giây đầu:** Nhìn thấy ngay huy hiệu khối lớp của mình trên thanh Header và đầu Góc học tập (ví dụ `Khối 8 • THCS`), bấm vào là đổi sang bất kỳ lớp nào từ **Lớp 6 đến Lớp 12** + chọn bộ SGK (*Kết nối tri thức*, *Chân trời sáng tạo*, *Cánh diều*) trong 2 cú click — lập tức toàn bộ Góc học tập, Kho bài học 5E, Lộ trình kỹ năng và Phòng thí nghiệm đồng bộ theo đúng khối lớp mới mà **không cần đăng xuất hay tải lại trang**.
2. **Giáo viên STEM & Quản trị viên (sử dụng trên máy tính lớp học/phòng máy):**
   - **Vấn đề:** Giao diện các trang quản trị và trình chiếu cần sắc nét, phân cấp chữ–nền–viền rõ ràng hơn ở cả chế độ Sáng lẫn Tối.
   - **Mục tiêu 30 giây đầu:** Thao tác nhanh trên không gian làm việc thoáng sạch, bảng biểu và biểu đồ dễ đọc ngay cả khi chiếu máy chiếu.

---

## 3. CÔNG NGHỆ VÀ MÔI TRƯỜNG
Giữ nguyên nền tảng kỹ thuật hiện có của `stem-eduai`, **không tự ý cài thêm thư viện mới**:

- **Backend:** Python 3.11+ (tương thích 3.14), FastAPI, Uvicorn, SQLite 3 (`PRAGMA foreign_keys = ON`, `PRAGMA journal_mode = WAL`), Pydantic v2, PyJWT, Bcrypt, Scikit-learn, HTTPX, Pytest. Không dùng ORM nặng; 100% SQL Parameterized Query (`?`).
- **Frontend:** React 18, Vite 6, React Router DOM v6, TailwindCSS v3 (`darkMode: 'class'`), Axios, Recharts, Lucide React (`lucide-react`), `react-markdown`, `remark-math`, `rehype-katex`, `katex`.
- **Cấm tự ý cài thêm:** Không cài MUI, Ant Design, Chakra UI, Framer Motion, GSAP, Redux hay gói icon khác.
- **Quy ước ngôn ngữ:** Toàn bộ giao diện, nhãn, thông báo, modal, tooltip 100% **Tiếng Việt** tự nhiên, chuẩn giáo dục Việt Nam. Tên file, biến, hàm, schema, cột CSDL, endpoint bằng **Tiếng Anh**. Comment code bằng **Tiếng Việt**, ngắn gọn giải thích lý do kỹ thuật.

---

## 4. CHỨC NĂNG

### A. Chức năng Bắt buộc

#### 1. Tính năng Học sinh Tự chọn & Cập nhật Khối lớp (6–12) + Bộ SGK (Fullstack End-to-End)
- **Backend — API cập nhật hồ sơ học tập cá nhân (`PATCH /api/auth/me/profile`):**
  - Cho phép người dùng đã đăng nhập tự cập nhật:
    - `grade_level` (tùy chọn, số nguyên từ `6` đến `12`; ngoài biên trả `HTTP 422`).
    - `preferred_textbook` (tùy chọn, 1 trong 3 bộ SGK: `'KNTT'` — *Kết nối tri thức*, `'CTST'` — *Chân trời sáng tạo*, `'CD'` — *Cánh diều*; sai giá trị trả `HTTP 422`).
    - `full_name` (tùy chọn, chuỗi 2–80 ký tự, bắt buộc đi qua `sanitize_text()` chống Stored XSS).
  - Bảo mật tuyệt đối: Chỉ cập nhật đúng `current_user.user_id` lấy từ JWT (không nhận `user_id` từ body $\rightarrow$ loại bỏ hoàn toàn rủi ro IDOR), tự động ghi vết `UPDATE_PROFILE` vào bảng `audit_logs`, và trả về đối tượng người dùng mới nhất (`user_id`, `username`, `email`, `full_name`, `role`, `grade_level`, `education_level`: `'THCS'` nếu `6..9` / `'THPT'` nếu `10..12`, `preferred_textbook`).
  - Cập nhật `POST /api/auth/login` và `GET /api/auth/me` cùng trả thêm `preferred_textbook` và `education_level` (giữ nguyên toàn bộ trường cũ để 100% test hồi quy PASS).
  - Mở rộng `GET /api/student/overview` trả thêm thông tin ngữ cảnh theo đúng khối lớp hiện tại của học sinh (`current_grade`, `education_level`, `preferred_textbook`, danh sách bài học ưu tiên sát khối lớp nhất).
- **Frontend — Bộ chọn Khối lớp Trực quan 1 Chạm (`GradeProfileModal.jsx` + Nút kích hoạt trên Header & Góc học tập):**
  - **Điểm truy cập dễ thấy nhất (2 nơi đồng bộ):**
    1. **Nút viên thuốc gọn trên thanh Header của `AppShell.jsx`** (hiển thị cho vai trò `STUDENT`, đặt gọn cạnh ô tìm kiếm/theme): hiện rõ `Lớp {grade_level} • {THCS/THPT}` kèm icon `GraduationCap` + mũi tên nhỏ.
    2. **Huy hiệu đổi lớp ngay đầu khối Chào mừng trên `StudentHubPage.jsx`:** cạnh dòng cấp bậc XP, cho phép bấm đổi ngay với nhãn `Đang học: Lớp {grade_level} • {tên bộ SGK} — Đổi lớp`.
  - **Giao diện `GradeProfileModal.jsx` tinh tế, dễ chọn trong 3 giây:**
    - Chia rõ 2 nhóm cấp học theo chuẩn GDPT 2018:
      - **Cấp THCS (Khối 6 – 9):** 4 nút chọn to rõ `Lớp 6`, `Lớp 7`, `Lớp 8`, `Lớp 9` kèm dòng mô tả ngắn *"Học môn tích hợp KHTN (Lý – Hóa – Sinh), Toán, Tin học, Công nghệ"*.
      - **Cấp THPT (Khối 10 – 12):** 3 nút chọn to rõ `Lớp 10`, `Lớp 11`, `Lớp 12` kèm dòng mô tả ngắn *"Tách chuyên sâu Vật lý, Hóa học, Sinh học, Toán, Tin học, Công nghệ & Đề chuẩn 2025"*.
    - Bên dưới là thanh chọn **Bộ sách giáo khoa** (3 thẻ gọn: `Kết nối tri thức`, `Chân trời sáng tạo`, `Cánh diều`).
    - Có khung xem trước nhỏ cho biết ngay sau khi lưu hệ thống sẽ tự ưu tiên học liệu, bài tập và phòng mô phỏng của cấp/lớp nào.
    - Nút **Lưu thay đổi** có trạng thái loading spinner, gọi `PATCH /api/auth/me/profile`, cập nhật ngay state trong `AuthContext` + `localStorage` (`stem_user` và bộ SGK mặc định), phát sự kiện/state đồng bộ để trang hiện tại (`StudentHubPage`, `CurriculumPage`, `LearningPathPage`, `SimulationCatalogPage`, `PortfolioPage`) **tự làm mới dữ liệu theo khối lớp mới ngay lập tức** và hiện Toast xác nhận thân thiện.
- **Edge cases:** Nếu học sinh bấm Lưu khi chưa thay đổi gì thì đóng modal gọn không gọi API thừa; nếu mất kết nối API hiển thị thông báo lỗi ngay trong modal và giữ nguyên lớp cũ (không cập nhật sai state client); người dùng `TEACHER`/`ADMIN` vẫn có thể dùng bộ lọc khối lớp trên Kho học liệu nhưng không bị hiện nút "Đổi lớp của em" gây nhầm lẫn trên Header.

#### 2. Đại tu Nâng tầm Chất lượng Giao diện Toàn Hệ thống (Visual Craft Polish)
Tập trung sửa triệt để toàn bộ điểm yếu thị giác hiện tại mà vẫn giữ bố cục gọn gàng, sạch sẽ, không rối mắt:
- **1. Làm lại khối "Khám phá 8 Môn học STEM" trên `StudentHubPage.jsx`:**
  - **Bỏ hoàn toàn kiểu ép 8 thẻ nhỏ trên 1 hàng ngang (`grid-cols-8`).** Chuyển sang lưới thoáng chuẩn tỷ lệ **`grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5`** (4 cột $\times$ 2 hàng trên desktop, 2 cột trên tablet, 1–2 cột gọn trên mobile).
  - Mỗi thẻ môn học thiết kế chuẩn **Editorial Subject Card**:
    - Góc trên trái: Icon môn học nằm trong khung nền pastel sắc nét riêng của môn (`36px × 36px`, `rounded-lg`), góc trên phải: badge nhỏ hiện số bài đã hoàn thành (`0/3 bài`) hoặc phần trăm rõ nét (`tabular-nums`).
    - Giữa: Tên môn học đậm rõ (`15px`, `Be Vietnam Pro` weight `600`) + 1 dòng mô tả ngắn đúng chuyên ngành (ví dụ: *Cơ học, Quang học, Sóng* hoặc nhãn nhỏ *Thuộc KHTN* nếu học sinh đang chọn khối THCS 6–9).
    - Đáy: Thanh tiến độ mảnh `4px` gọn sắc nét + hiệu ứng hover nâng nhẹ `translateY(-2px)` và đổi màu viền tinh tế theo màu môn (`180ms ease-out`).
- **2. Cân chỉnh lại khối Hero 2 cột trên `StudentHubPage.jsx`:**
  - **Cột trái (Hero Cá nhân — `xl:col-span-8`):** Phân cấp chữ sắc nét hơn: dòng meta gọn ở trên (`Cấp 2 • Nhà Quan sát` | `Chuỗi 2 ngày` | `140 XP` | nút pill `Lớp 8 • Đổi lớp`), tiêu đề chào `26px` tracking `-0.02em`, dòng mục tiêu ưu tiên ngắn gọn, thanh tiến độ XP có nhãn rõ ràng không bị thô, và cụm 2 nút (`Ôn tập ngay` primary + `Xem Bản đồ Kỹ năng` secondary) căn chỉnh cân đối không bị thừa khoảng trống phía dưới.
  - **Cột phải (Thẻ Đấu trường 5 phút — `xl:col-span-4`):** Khắc phục khoảng trống lơ lửng giữa mô tả và nút cam bằng cách bổ sung **dải 5 ô chỉ báo mini 5 câu liên môn** (hiển thị 5 chấm/nhãn môn gọn gàng như `Lý • Hóa • Sinh • Tin • Toán` hoặc trạng thái đã hoàn thành hôm nay + điểm đạt được), và thu gọn tỷ lệ nút hành động cam san hô (`#EA580C`) thanh lịch, chắc chắn hơn.
- **3. Sửa lỗi cắt chữ & nâng độ sắc nét của Biểu đồ Recharts (`StudentHubPage.jsx`, `DashboardPage.jsx`):**
  - Cấp `margin={{ top: 12, right: 12, left: -14, bottom: 16 }}` và chiều cao chuẩn `height={240}` để nhãn trục `SCI / TECH / ENG / MATH` và `Biết / Hiểu / Vận dụng / Vận dụng cao` luôn hiển thị trọn vẹn, tuyệt đối không bị cắt sát đáy thẻ.
  - Tinh chỉnh `barSize={28}`, `radius={[6, 6, 0, 0]}`, đường lưới ngang mảnh nét đứt thấp độ tương phản (`strokeDasharray="3 3"`), và Tooltip tùy biến nền nổi sắc nét ở cả Sáng và Tối.
- **4. Nâng chiều sâu & độ tinh xảo cho Cả 2 Chế độ Sáng (Editorial Daylight) & Tối (Warm Graphite):**
  - Tinh chỉnh độ phân tầng bề mặt ở Dark Mode (`#0D1017` canvas $\rightarrow$ `#141923` surface $\rightarrow$ `#1B2230` elevated $\rightarrow$ viền `#252E3F`) để từng khối tách bạch sang trọng như Linear, không bị bệt xám tối đồng màu.
  - Tinh chỉnh Light Mode (`#F7F6F2` giấy ngà ấm $\rightarrow$ `#FFFFFF` surface $\rightarrow$ `#EFECE4` elevated $\rightarrow$ viền `#E2DED4` + bóng vi điểm `0 1px 2px rgba(24,24,27,0.04)`) để sáng bừng, sắc sảo và cực kỳ bắt mắt.
  - Tinh chỉnh thanh Sidebar (`AppShell.jsx`): khoảng cách mục điều hướng đều tay hơn, trạng thái active có thanh nhấn dọc `3px` sắc nét, phần chân Sidebar hiển thị thẻ hồ sơ nhỏ gọn có thể bấm đổi Khối lớp nhanh (cho `STUDENT`).
  - Rà soát đồng bộ độ thoáng, cỡ chữ, căn lề bảng/thẻ và trạng thái lọc mặc định theo `user.grade_level` trên các trang: `CurriculumPage.jsx`, `SimulationCatalogPage.jsx`, `LearningPathPage.jsx`, `QuizAIPage.jsx`, `PortfolioPage.jsx`, `LoginPage.jsx`.

### B. Chức năng Nên có
- **Chuyển nhanh phạm vi học liệu 1 chạm:** Trên `CurriculumPage` và `SimulationCatalogPage`, hiển thị dải lọc nhanh `Phù hợp Lớp {grade_level}` (được bật hoặc chọn nhanh chỉ với 1 click) bên cạnh `Tất cả khối 6–12` để học sinh đổi lớp xong thấy ngay tác động rõ rệt trên kho bài học và phòng thí nghiệm.
- **Hồ sơ học sinh trong Dropdown tài khoản:** Hiển thị gọn `Lớp {grade_level} • {bộ SGK}` cùng nút *"Đổi khối lớp & Bộ SGK"* ngay trong menu Avatar góc trên bên phải.

---

## 5. DỮ LIỆU VÀ LUỒNG XỬ LÝ

### 5.1. Migration SQLite 3NF An toàn (`v5.2.0_student_grade_profile` trong `backend/app/core/migrations.py`)
Kiểm tra trước lịch sử migration hiện có trong `migrations.py` và bổ sung migration idempotent kế tiếp (không phá vỡ bảng hay dữ liệu cũ):
1. Kiểm tra cột `preferred_textbook` trên bảng `users` qua `PRAGMA table_info(users)`. Nếu chưa tồn tại:
   ```sql
   ALTER TABLE users ADD COLUMN preferred_textbook TEXT NOT NULL DEFAULT 'KNTT'
   CHECK(preferred_textbook IN ('KNTT', 'CTST', 'CD'));Kiểm tra PRAGMA foreign_key_check rỗng 0 lỗi. Bảo toàn 100% 11 bảng gốc và dữ liệu seed hiện tại (giữ nguyên hs_nhu mặc định khối 8 khi khởi tạo DB sạch để mọi test cũ kiểm tra dữ liệu gốc không bị ảnh hưởng).

5.2. Hợp đồng API
Method	Endpoint	Quyền	Request / Response mẫu
PATCH	/api/auth/me/profile	Đã đăng nhập (STUDENT, TEACHER, ADMIN)	
Request: { "grade_level": 10, "preferred_textbook": "CTST" } (các trường đều optional, ít nhất 1 trường).


Response (200 OK): { "user_id": 3, "username": "hs_nhu", "email": "...", "full_name": "Nguyễn Thị Huỳnh Như", "role": "STUDENT", "grade_level": 10, "education_level": "THPT", "preferred_textbook": "CTST" }.


Lỗi biên: grade_level = 5 hoặc 13 → 422; preferred_textbook = "INVALID" → 422; thiếu token → 401.

GET	/api/auth/me	Đã đăng nhập	Bổ sung trường preferred_textbook và education_level vào payload trả về hiện tại.
GET	/api/student/overview	Đã đăng nhập	Bổ sung profile_context: { grade_level, education_level, preferred_textbook } và ưu tiên gợi ý bài học gần nhất sát với grade_level hiện tại.
6. THIẾT KẾ GIAO DIỆN
Áp dụng hướng thẩm mỹ Editorial Daylight & Obsidian Precision (Sắc sảo, Phân tầng Rõ ràng, Hiện đại không kiểu AI):

Bảng màu (Khai báo nhất quán bằng CSS variables trong frontend/src/index.css):

CSS
:root {
  /* Editorial Daylight — Sáng ấm tinh khiết */
  --bg-canvas: #F7F6F2;
  --bg-surface: #FFFFFF;
  --bg-elevated: #EFECE5;
  --bg-sidebar: #FFFFFF;
  --border-default: #E2DED4;
  --border-subtle: #EEECE6;
  --text-primary: #14151A;
  --text-secondary: #525560;
  --text-muted: #767A86;

  --color-primary: #1D4ED8;
  --color-primary-hover: #1E40AF;
  --color-primary-soft: #EFF6FF;
  --color-accent: #EA580C;
  --color-accent-hover: #C2410C;
  --color-accent-soft: #FFF7ED;
  --color-success: #059669;
  --color-danger: #DC2626;
  --color-amber: #D97706;

  --shadow-card: 0 1px 2px rgba(20, 21, 26, 0.04), 0 1px 1px rgba(20, 21, 26, 0.02);
  --shadow-card-hover: 0 6px 16px -4px rgba(20, 21, 26, 0.08);
  --radius-base: 10px;
}

.dark {
  /* Obsidian Precision — Phân tầng độ sâu rõ ràng, không bệt xám */
  --bg-canvas: #0D1017;
  --bg-surface: #141923;
  --bg-elevated: #1B2230;
  --bg-sidebar: #10141D;
  --border-default: #252E3F;
  --border-subtle: #1D2432;
  --text-primary: #F3F4F6;
  --text-secondary: #9CA3AF;
  --text-muted: #6B7280;

  --color-primary: #3B82F6;
  --color-primary-hover: #60A5FA;
  --color-primary-soft: rgba(59, 130, 246, 0.14);
  --color-accent: #F97316;
  --color-accent-hover: #FB923C;
  --color-accent-soft: rgba(249, 115, 22, 0.14);
  --color-success: #10B981;
  --color-danger: #F87171;
  --color-amber: #F59E0B;

  --shadow-card: 0 1px 2px rgba(0, 0, 0, 0.25);
  --shadow-card-hover: 0 8px 20px -4px rgba(0, 0, 0, 0.45);
}
Chữ (Typography — đúng 2 Google Fonts):

Tiêu đề: Be Vietnam Pro (600, 700, 800, letter-spacing: -0.02em cho tiêu đề lớn).

Nội dung & số liệu: IBM Plex Sans (400, 500, 600).

Thang cỡ chữ cố định: Greeting/Display: 26px / 1.25, H1: 22px / 1.3, H2: 17px / 1.35, H3: 15px / 1.4, Body: 14px / 1.6, Meta: 12px / 1.45. Mọi số điểm, XP, % tiến độ, trục biểu đồ dùng tabular-nums.

Khoảng cách và khung: Thang spacing 4px / 8px (gap-3.5, gap-5, p-5, p-6). Bo góc thống nhất 10px (rounded-[10px]). Phân tách rõ bằng chênh lệch màu tầng nền + viền 1px sắc nét + bóng vi điểm nhẹ (--shadow-card); chỉ dùng bóng lớn (shadow-xl) cho Modal Chọn Lớp, Dropdown và Toast.

Bố cục: Giữ khung làm việc tối đa max-w-[1520px] mx-auto; lưới 8 môn học bố trí 4 cột × 2 hàng thoáng rộng có trọng tâm thị giác; không lồng hộp nhiều tầng; không căn giữa toàn bộ trang.

Icon: Duy nhất Lucide React (lucide-react) (strokeWidth={1.75}). Tuyệt đối không dùng emoji làm icon.

Chuyển động: 150ms–200ms, ease-out cho mở Modal chọn lớp, hover thẻ môn học, chuyển tab và chuyển Sáng/Tối. Không dùng hiệu ứng bounce hay phát sáng trang trí.

Trạng thái giao diện đầy đủ: Đủ hover, focus-visible, active, disabled, loading (Skeleton mượt khi đổi lớp), empty state, error banner và toast thông báo thành công.

Responsive: Kiểm tra chặt ở 360px (mobile: nút đổi lớp hiện dạng pill gọn Lớp 8, lưới môn 1–2 cột dễ chạm, Modal chọn lớp vừa khít không tràn ngang), 768px (tablet: 2 cột môn học) và 1280px / 1920px (desktop: 4 cột môn học × 2 hàng, biểu đồ không bị cắt trục).

Nội dung mẫu thực tế Việt Nam: Đúng hệ thống lớp 6–12 và 3 bộ SGK Kết nối tri thức / Chân trời sáng tạo / Cánh diều, tên học sinh/giáo viên Việt Nam, định dạng ngày dd/mm/yyyy. Cấm Lorem Ipsum.

DANH SÁCH CẤM (0 vi phạm):

Cấm gradient tím–xanh, cấm màu #6366f1, cấm neon glow, cấm lạm dụng glassmorphism (backdrop-blur), cấm quầng sáng mờ sau tiêu đề.

Cấm nén 8 thẻ môn vào 1 hàng ngang duy nhất; cấm hộp lồng trong hộp; cấm hàng 3 thẻ tính năng icon tròn đều tăm tắp kèm hero căn giữa 2 nút; cấm dùng font Inter/Poppins mặc định.

Cấm từ ngữ quảng cáo sáo rỗng ("nâng tầm trải nghiệm", "giải pháp toàn diện", "khám phá tương lai", "mượt mà", "cách mạng hóa", "seamless", "elevate", "unlock", "empower").

7. CHẤT LƯỢNG CODE & BẢO MẬT
Quản lý State sạch trong AuthContext.jsx: Bổ sung hàm updateUserProfile(patchPayload) gọi PATCH /api/auth/me/profile, cập nhật đồng bộ user state, localStorage.setItem('stem_user', ...) và đồng bộ khóa bộ SGK ưa thích để mọi component đang mount nhận ngay user.grade_level mới qua Context (không cần window.location.reload()).

Tách component rõ ràng, không lặp code: Tạo GradeProfileModal.jsx độc lập, tái sử dụng được từ cả AppShell.jsx lẫn StudentHubPage.jsx; kiểm tra không để lại console.log, code chết hay magic number (đưa hằng số MIN_GRADE = 6, MAX_GRADE = 12, danh sách 3 bộ SGK vào constants/stemConstants.js).

Bảo mật & Tương thích ngược:

Giữ nguyên 100% cơ chế phòng vệ G4.2 (sanitizer.py, Parameterized Query ?, Security Headers, chống IDOR, 0 eval(), 0 dangerouslySetInnerHTML).

Xác thực chặt Pydantic cho ProfileUpdateRequest (grade_level trong [6, 12], preferred_textbook chỉ nhận KNTT | CTST | CD, full_name đi qua sanitize_text()).

Kiểm thử tự động bắt buộc: Viết mới backend/tests/test_v5_2_profile_grade.py (tối thiểu 12 Test Case: học sinh tự đổi lớp từ 8 lên 10 (THCS -> THPT) và đổi bộ SGK thành công 200, kiểm tra GET /api/auth/me & GET /api/student/overview phản ánh ngay khối lớp mới, kiểm thử biên grade_level = 5 (422), grade_level = 6 (200), grade_level = 12 (200), grade_level = 13 (422), preferred_textbook sai (422), chặn chưa đăng nhập (401), kiểm tra XSS trong full_name bị khử sạch, xác nhận có ghi log UPDATE_PROFILE trong audit_logs, xác nhận migration v5.2.0 idempotent). Chạy toàn bộ các bộ test hiện có trong backend/tests/ đạt 100% PASS, 0 warnings.

8. CẤU TRÚC THƯ MỤC
Trước khi viết code, hãy kiểm tra nhanh git status của workspace hiện tại và xuất cây thư mục đầy đủ các file mới/cập nhật kèm 1 dòng mô tả vai trò:

backend/:

app/core/migrations.py: Bổ sung migration v5.2.0_student_grade_profile thêm cột users.preferred_textbook an toàn (idempotent).

app/schemas/auth.py: Thêm ProfileUpdateRequest (validation biên grade_level 6..12, preferred_textbook) và bổ sung preferred_textbook, education_level vào UserResponse.

app/services/auth_service.py: Thêm phương thức update_my_profile(current_user, payload) dùng Parameterized Query, sanitize XSS và ghi audit_logs.

app/routers/auth.py: Đăng ký endpoint PATCH /api/auth/me/profile và đồng bộ GET /api/auth/me.

app/services/learning_service.py: Cập nhật get_student_overview() trả thêm profile_context và ưu tiên bài học sát grade_level hiện tại.

tests/test_v5_2_profile_grade.py (mới): Bộ kiểm thử tự động đầy đủ cho tính năng đổi khối lớp, biên BVA và bảo mật XSS/Auth.

frontend/src/:

index.css: Tinh chỉnh bảng màu phân tầng Editorial Daylight & Obsidian Precision, biến --shadow-card / --shadow-card-hover.

constants/stemConstants.js: Bổ sung hằng số danh sách Khối 6–12 (nhóm THCS/THPT), 3 bộ SGK và mô tả chuyên ngành ngắn cho 8 môn học.

context/AuthContext.jsx: Bổ sung updateProfile() đồng bộ tức thì user + localStorage trên toàn ứng dụng.

services/api.js: Thêm hàm updateMyProfile(payload) gọi PATCH /api/auth/me/profile.

components/UI/GradeProfileModal.jsx (mới): Modal chọn Khối lớp (6–12 chia THCS/THPT) & Bộ SGK trực quan, mượt, hỗ trợ Light/Dark và bàn phím Esc.

components/Layout/AppShell.jsx: Thêm nút pill chọn lớp gọn trên Header (cho STUDENT), mục "Đổi khối lớp & Bộ SGK" trong Avatar Dropdown, nâng độ sắc nét cho Sidebar.

pages/StudentHubPage.jsx: Nâng cấp toàn diện bố cục — lưới 8 môn 4×2 thoáng bắt mắt, cân chỉnh Hero 2 cột (thêm dải 5 môn mini trong thẻ Đấu trường & pill đổi lớp nhanh), sửa triệt để cắt nhãn trục Recharts, tự động refetch khi user.grade_level thay đổi.

pages/: Đồng bộ user.grade_level & user.preferred_textbook (tự động phản ứng khi đổi lớp) và đồng bộ độ sắc nét thẻ/bảng trên CurriculumPage.jsx, SimulationCatalogPage.jsx, LearningPathPage.jsx, PortfolioPage.jsx.

9. CÁCH LÀM VÀ ĐỊNH DẠNG ĐẦU RA
Bước 1 (Khảo sát ngắn & Lập kế hoạch — triển khai ngay, không dừng hỏi xác nhận): Kiểm tra nhanh trạng thái hiện tại của backend/app/core/migrations.py, backend/app/routers/auth.py và frontend/src/pages/StudentHubPage.jsx, in cây thư mục cập nhật rồi bắt tay sửa/tạo code trực tiếp trong workspace stem-eduai.

Bước 2 (Triển khai cuốn chiếu 4 chặng):

Chặng 1 — Backend Profile & Grade API: Migration v5.2.0, schemas, auth_service.py, routers/auth.py, learning_service.py.

Chặng 2 — State & Modal Chọn Khối lớp Frontend: api.js, AuthContext.jsx, stemConstants.js, GradeProfileModal.jsx, tích hợp vào AppShell.jsx.

Chặng 3 — Nâng cấp Thị giác Toàn hệ thống: Tinh chỉnh index.css (Light/Dark surface precision), đại tu StudentHubPage.jsx (lưới 8 môn 4×2, cân bằng Hero, sửa trục Recharts), đồng bộ phản ứng theo khối lớp trên CurriculumPage, SimulationCatalogPage, LearningPathPage, PortfolioPage.

Chặng 4 — Kiểm thử, Build & Xác minh thực tế: Viết backend/tests/test_v5_2_profile_grade.py, chạy pytest -v toàn bộ bộ test trong backend/tests/ đạt 100% PASS, 0 warnings; chạy npm run lint và npm run build đạt 0 lỗi; khởi động lại Backend (8000) & Frontend (5173) kiểm chứng trực tiếp.

Quy tắc viết mã: Mọi file tạo mới hoặc chỉnh sửa phải hoàn chỉnh 100%, tuyệt đối không dùng ..., // phần còn lại giữ nguyên hay placeholder.

Cập nhật cuối cùng: Cập nhật ngắn gọn tính năng tự chọn Khối lớp (6–12) & Bộ SGK trong README.md và báo cáo rõ kết quả test, build và danh sách cải thiện giao diện đã hoàn thành.

10. TIÊU CHÍ NGHIỆM THU
Trước khi kết thúc, tự chạy kiểm tra và xác nhận đạt 100% các tiêu chí sau:

[ ] PATCH /api/auth/me/profile hoạt động chính xác cho mọi giá trị grade_level từ 6 đến 12 và 3 bộ SGK (KNTT, CTST, CD), trả 422 cho giá trị ngoài biên (5, 13, bộ sách lạ), khử XSS trên full_name và ghi log UPDATE_PROFILE.

[ ] Chạy pytest -v trên toàn bộ backend/tests/ đạt 100% PASS (0 FAIL, 0 warnings) — không làm hỏng bất kỳ test cũ nào.

[ ] Trên trình duyệt (tài khoản hs_nhu), bấm nút pill Lớp 8 trên Header hoặc nút Đổi lớp trên Góc học tập 
→
→ chọn Lớp 10 (THPT) + Chân trời sáng tạo 
→
→ bấm Lưu 
→
→ toàn bộ giao diện cập nhật tức thì sang Lớp 10 • THPT (không cần F5), và bấm F5 tải lại trang vẫn giữ nguyên Lớp 10 từ SQLite.

[ ] Trên StudentHubPage.jsx: 8 môn học hiển thị thoáng đẹp dạng lưới 4 cột × 2 hàng trên desktop (không còn bị ép 8 ô trên 1 hàng); thẻ Đấu trường 5 phút cân đối không còn khoảng trống thừa và nút cam gọn hài hòa; trục hoành biểu đồ Recharts (SCI / TECH / ENG / MATH và 4 bậc tư duy) hiển thị trọn vẹn không bị cắt sát mép.

[ ] Cả Nền Sáng (Editorial Daylight) và Nền Tối (Obsidian Precision) đều có độ tương phản rõ, phân tầng bề mặt sắc nét, không lỗi hiển thị ở 360px, 768px, 1280px, 1920px.

[ ] npm run lint và npm run build đạt 0 lỗi, không có lỗi đỏ Console trình duyệt và không vi phạm bất kỳ mục nào trong Danh sách cấm.

11. GIẢ ĐỊNH
Các chi tiết sau được chủ động xác định để triển khai mượt mà mà không cần hỏi lại:

Phạm vi quyền đổi khối lớp: Mọi tài khoản đã đăng nhập đều gọi được PATCH /api/auth/me/profile cho chính mình, nhưng nút pill Lớp X • Đổi lớp trên thanh Header chỉ hiển thị cho vai trò STUDENT để giao diện của TEACHER và ADMIN luôn gọn sạch, đúng ngữ cảnh vai trò.

Giữ nguyên dữ liệu seed gốc của hs_nhu trong DB sạch: Tài khoản mẫu hs_nhu vẫn khởi tạo mặc định ở grade_level = 8, preferred_textbook = 'KNTT' trong schema_sqlite.sql để 100% bài kiểm thử cũ không bị lệch dữ liệu kỳ vọng; học sinh có thể tự đổi sang lớp 6..12 bất cứ lúc nào sau khi đăng nhập.

Đồng bộ với nâng cấp GDPT 2018 (nếu V5.1 đã có trong workspace): Tự động kiểm tra xem lessons đã có các cột semester / textbook_map_json của V5.1 chưa; nếu đã có thì tận dụng trực tiếp user.preferred_textbook làm bộ sách mặc định trên CurriculumPage và LessonDetailPage, còn nếu chưa có thì lưu bền vững trong users.preferred_textbook và dùng cho nhãn hiển thị + bộ lọc sẵn sàng mở rộng.

Tác động của đổi lớp lên Kho Học liệu (CurriculumPage): Khi học sinh đổi khối lớp, CurriculumPage cung cấp nút bật/tắt lọc nhanh "Đúng khối Lớp {grade_level}" vs "Tất cả 6–12" để học sinh vừa tập trung đúng lớp mình vừa không bị khóa mất quyền xem trước bài học/mô phỏng của các khối khác.