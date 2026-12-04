# STEM-EduAI V4.0 — Nền tảng Học tập STEM Editorial Daylight, 8 Môn học & 16 Phòng Lab (Đề tài 125)

> **Đồ án Cơ sở 2 — Ngành Công nghệ Thông tin**  
> **Trường Đại học Nam Cần Thơ — Khoa Công nghệ Thông tin**  
> - **Sinh viên thực hiện:** Nguyễn Huy Hoàng (MSSV: `234948` — Lớp: `DH23TIN05`)  
> - **Giảng viên hướng dẫn:** ThS. Võ Văn Phúc  
> - **Phiên bản hiện tại:** `4.0.0` (*Editorial Daylight Craft · 8 Môn học Chuyên sâu · 16 Phòng Mô phỏng Canvas 60 FPS · Cây Lộ trình Kỹ năng · Đấu trường 5 phút & XP · Trợ lý AI Ngữ cảnh · Bộ Công cụ STEM*)

---

## 1. Bước nhảy V4.0 — Giao diện Editorial Daylight & Hệ sinh thái Học tập Tương tác

1. **Giao diện Sáng trong (*Editorial Daylight Craft*):**
   - Nền giấy ngà ấm (`#F7F6F2`), bề mặt trắng tinh khôi (`#FFFFFF`), **Sidebar Sáng thanh thoát** phân nhóm rõ ràng (*Khám phá & Học tập* / *Luyện tập & Phòng Lab*), cặp màu thương hiệu **Cobalt (`#1D4ED8`)** & **Cam San hô (`#EA580C`)**, bo góc thống nhất `10px`, chuyển mượt sang **Warm Graphite Dark Mode** bằng 1 chạm hoặc phím tắt `Alt + T` (mặc định Sáng qua khóa `stem_eduai_theme_v4`).
2. **8 Môn học Chuyên sâu trực thuộc 4 Trụ cột S–T–E–M (`disciplines` FK $\rightarrow$ `stem_subjects`):**
   - **Vật lý (`PHYSICS`)**, **Hóa học (`CHEMISTRY`)**, **Sinh học (`BIOLOGY`)**, **Thiên văn & KHTĐ (`ASTRONOMY`)**, **Tin học & Thuật toán (`COMPUTER_SCIENCE`)**, **Kỹ thuật Điện – Điện tử (`ELECTRICAL_ENG`)**, **Cơ khí & Robotics (`MECHANICS_ROBOTICS`)**, **Toán học Ứng dụng (`APPLIED_MATH`)** — với **16 bài học 5E**, **10 đề kiểm tra đa định dạng** và **46 câu hỏi phân tầng Bloom**.
3. **16 Phòng Mô phỏng HTML5 Canvas 60 FPS (`/simulations` & `/simulations/:simId`):**
   - Bổ sung 4 động cơ mô phỏng khoa học mới bên cạnh 12 phòng V3.1:
     - **`MENDEL_GENETICS` (Sinh học):** Bảng Punnett 2×2, mô phỏng thụ phấn $N \in [20, 400]$ hạt đậu và kiểm định Chi-square $\chi^2$.
     - **`KEPLER_ORBIT` (Thiên văn):** Giải phương trình Kepler $M = E - e\sin E$, tô màu hai cung diện tích bằng nhau (Định luật II) và chu kỳ $T = a^{3/2}$.
     - **`PH_TITRATION` (Hóa học):** Buret nhỏ giọt vào bình tam giác đổi màu chỉ thị (*Phenolphtalein, Quỳ tím, Vạn năng*) đồng bộ đường cong chuẩn độ pH (chính xác `pH = 7.00` tại điểm tương đương).
     - **`ROBOT_ARM_IK` (Cơ khí & Robotics):** Động học thuận & **Click trực tiếp trên Canvas giải Động học ngược (IK)** cho cánh tay 2 bậc tự do kèm cảnh báo mềm ngoài vùng làm việc $|L_1 - L_2| \le r \le L_1 + L_2$.
4. **Cây Lộ trình Kỹ năng (`/student/path`):** Tuyến trạm kỹ năng SVG lọc theo 8 môn, liên kết Bài 5E $\rightarrow$ Lab $\rightarrow$ Quiz.
5. **Đấu trường 5 Phút Hàng ngày, XP, 10 Huy hiệu & Bảng Xếp hạng (`/student/arena`):** Rút tự động 5 câu hỏi đa môn mỗi ngày (+50 XP, chống nộp trùng), 6 cấp bậc học thuật (*Tập sự STEM* $\rightarrow$ *Tiến sĩ Tương lai*) và 10 huy hiệu mở khóa từ dữ liệu SQLite thực tế.
6. **Trợ lý AI Hỏi–Đáp Ngữ cảnh (`StudyCompanionDrawer`):** Ngăn kéo trượt 400px tự nhận bài học/mô phỏng đang mở, hỗ trợ công thức KaTeX (Groq LLM `< 4s` + Knowledge Base dự phòng ngoại tuyến).
7. **Bộ Công cụ Khoa học STEM (`Alt + C`):** Máy tính khoa học bằng bộ phân tích **Shunting-yard an toàn (0 `eval()`)**, bộ đổi đơn vị và Bảng Tuần hoàn 20 nguyên tố + hằng số vật lý 1 chạm sao chép.

---

## 2. Hướng dẫn Cài đặt & Khởi chạy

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

- Ứng dụng web: **http://localhost:5173** · Thư viện 16 Lab: **http://localhost:5173/simulations** · Cây Lộ trình: **http://localhost:5173/student/path** · Đấu trường 5 phút: **http://localhost:5173/student/arena**
- Deep Health Check: **http://localhost:8000/api/health/deep** · Swagger UI: **http://localhost:8000/docs**
- Tài khoản mẫu (mật khẩu chung `123456`): Học sinh `hs_nhu` (`hs_khang`, `hs_khanh`), Giáo viên `gv_phuc`, Quản trị `admin_hoang`.

---

## 3. Kiểm thử Tự động & Build Production

```powershell
# Chạy toàn bộ 6 bộ kiểm thử tự động (153 Test Case: G4.1 + G4.2 + V2.0 + V3.0 + V3.1 + V4.0)
.\backend\.venv\Scripts\python.exe -m pytest -v backend/tests/test_g4_1_suite.py backend/tests/test_g4_2_security.py backend/tests/test_v2_upgrade.py backend/tests/test_v3_pedagogy_architecture.py backend/tests/test_v3_1_simulations.py backend/tests/test_v4_0_platform.py

# Kiểm tra ESLint và đóng gói Production (Code Splitting)
cd frontend
npm run lint
npm run build
```

---

## 4. Hướng phát triển mở rộng tiếp theo
1. **Phòng học & Nhiệm vụ theo Lớp học thực tế:** Cho phép giáo viên lập danh sách lớp, giao trạm trong Cây Lộ trình Kỹ năng theo hạn nộp và chấm phiếu thực hành thí nghiệm trực tiếp.
2. **Mở rộng 24 Phòng Mô phỏng (Sóng cơ, Điện từ trường & Học máy trực quan):** Bổ sung mô phỏng giao thoa sóng 2 nguồn, cảm ứng điện từ Faraday và hồi quy tuyến tính tương tác cho học sinh THPT chuyên Tin/Toán.
3. **Ứng dụng Ngoại tuyến (PWA) & Đồng bộ Đa thiết bị:** Lưu đệm bài đọc 5E, 16 mô phỏng Canvas và hàng đợi ôn tập SM-2 trên trình duyệt để học sinh học bình thường khi mất kết nối mạng.
