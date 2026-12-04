# STEM-EduAI V5.0 — Hệ sinh thái Học tập STEM Toàn diện (Đề tài 125)

> **Đồ án Cơ sở 2 — Ngành Công nghệ Thông tin**  
> **Trường Đại học Nam Cần Thơ — Khoa Công nghệ Thông tin**  
> - **Sinh viên thực hiện:** Nguyễn Huy Hoàng (MSSV: `234948` — Lớp: `DH23TIN05`)  
> - **Giảng viên hướng dẫn:** ThS. Võ Văn Phúc  
> - **Phiên bản hiện tại:** `5.0.0` (*Editorial Studio · Lớp học STEM & Hỏi–Đáp KaTeX · Xưởng Đồ thị Giải tích & Bước Thuật toán · 8 Môn học Chuyên sâu · 20 Phòng Mô phỏng 60 FPS · Học bạ STEM & Chứng nhận Chuẩn A4*)

---

## 1. Kiến trúc & Các Trụ cột Tính năng V5.0

1. **Lớp học STEM Thực tế, Giao Nhiệm vụ & Diễn đàn Hỏi–Đáp KaTeX (`/classrooms`, `/classrooms/:classId`):**
   - Giáo viên/Quản trị khởi tạo lớp học tự động sinh mã tham gia duy nhất (`join_code`, kèm lớp mẫu `10A1 — Câu lạc bộ STEM Thực nghiệm` mã `NCT-10A1`).
   - Học sinh tham gia lớp bằng mã (xác thực `404` mã sai, `409` trùng thành viên), bảo vệ chống IDOR nghiêm ngặt (`403` + ghi `BLOCK_403` vào `audit_logs` khi người ngoài truy cập).
   - Giao gói nhiệm vụ gắn Bài học 5E / Phòng Lab / Đề thi kèm hạn nộp (`due_at`), tự động đồng bộ tiến độ thật, thưởng `+20 XP`, phân biệt `COMPLETED` / `LATE` / `OVERDUE` và xuất báo cáo lớp **CSV UTF-8 BOM**.
   - Diễn đàn học thuật hỗ trợ soạn thảo & xem trước công thức LaTeX (`$...$`, `$$...$$`), lọc XSS bảo toàn ký hiệu toán học, và nút **"Xác nhận Lời giải chuẩn"** của Giáo viên (`+15 XP` cho tác giả).
2. **Xưởng Đồ thị Giải tích & Bước Thuật toán An toàn (`/sandbox`):**
   - **Tab 1 — Đồ thị Giải tích kiểu Desmos:** Vẽ đồng thời tối đa 3 hàm số $f(x), g(x), h(x)$ với thanh trượt tham số `a, b`, phóng to/kéo trục, dò tọa độ trực tiếp, tự ngắt nét tại tiệm cận (`1/x`, `tan(x)`), tính & vẽ **Tiếp tuyến đạo hàm $f'(x_0)$** và **Tích phân tổng Riemann $\int_{x_1}^{x_2} f(x)\,dx$**. Toàn bộ chạy bằng bộ phân tích **Shunting-yard thuần JavaScript (0 `eval()`)**.
   - **Tab 2 — Bước Thuật toán & Call Stack:** Chạy từng bước (*Lùi / Tiến / Tự chạy*) 4 thuật toán kinh điển (*Tìm kiếm Nhị phân, Đệ quy Giai thừa, ƯCLN Euclid, Sàng Eratosthenes*) với Highlight dòng mã giả, **Bảng theo dõi biến** và **Ngăn xếp Call Stack** trực quan.
3. **Hệ sinh thái 8 Môn học Chuyên sâu & 20 Phòng Thí nghiệm Ảo HTML5 Canvas 60 FPS (`/simulations`):**
   - Bổ sung 4 động cơ mô phỏng kinh điển nâng tổng số lên **20 phòng Lab** & **20 chuyên đề 5E**:
     - **`WAVE_INTERFERENCE` (Vật lý):** Giao thoa sóng cơ 2 nguồn kết hợp, kéo điểm đo $M$ đọc hiệu đường đi $\Delta d = |d_2 - d_1|$ và biên độ tổng hợp.
     - **`DNA_TRANSCRIPTION` (Sinh học):** Phiên mã mạch khuôn DNA $3'\to 5'$ (kiểm tra biên BVA nghiêm ngặt 12–24 nu chỉ gồm `A/T/G/C`), dịch mã đủ **64 bộ ba Codon**, phân loại đột biến *Đồng nghĩa / Sai nghĩa / Vô nghĩa (STOP)*.
     - **`PROBABILITY_GALTON` (Toán Ứng dụng):** Bảng Galton thả hàng trăm viên bi nảy qua lưới chốt kèm đường cong Nhị thức $B(n, p)$ kiểm chứng Định luật Số lớn.
     - **`PID_CONTROLLER` (Cơ khí & Robotics):** Điều khiển vòng kín Drone giữ độ cao $u(t) = K_p e + K_i \int e\,dt + K_d \frac{de}{dt}$, nút tạo nhiễu gió đột ngột và đo trực tiếp *Overshoot %* & *Thời gian ổn định*.
4. **Học bạ Năng lực Số STEM, Biểu đồ Nhiệt 12 Tuần & Chứng nhận Chuẩn A4 (`/student/portfolio`):**
   - Tổng hợp **Biểu đồ nhiệt chuyên cần 84 ngày (12 tuần)** từ 6 nguồn hoạt động thực tế trong SQLite.
   - Bảng điểm 8 môn học, phân tích 4 tầng tư duy Bloom, kho Huy hiệu, nhật ký phiếu Lab và **Chứng nhận Hoàn thành Môn học chuẩn in A4** khung viền kép Navy – Vàng Đồng kèm mã xác thực ổn định `STEM-V5-...`.
5. **Giao diện Editorial Studio & Chế độ Trình chiếu Lớp học:**
   - Sidebar Sáng 3 phân nhóm rõ ràng (*Học tập & Lớp học*, *Thực nghiệm & Công cụ*, *Hồ sơ & Thi đua*), tiêu đề bản vẽ kỹ thuật tinh tế, chuyển Sáng/Tối (`Alt + T`), Bộ công cụ STEM (`Alt + C`) và **Chế độ Trình chiếu Lớp học** phóng lớn Canvas & số đo trên `SimulationLabPage`, `InteractiveMathCodeLabPage`, `LessonDetailPage`.

---

## 2. Hướng dẫn Cài đặt & Khởi chạy

```powershell
# 1. Tạo tệp môi trường (tùy chọn gắn GROQ_API_KEY cho AI LLM trực tuyến)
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

- Ứng dụng web: **http://localhost:5173**
- Các tuyến chức năng chính: `/student/home` · `/classrooms` · `/simulations` (20 Lab) · `/sandbox` · `/student/portfolio` · `/student/path` · `/student/arena` · `/curriculum`
- Deep Health Check: **http://localhost:8000/api/health/deep** (`version: "5.0.0"`) · Swagger UI: **http://localhost:8000/docs**
- Tài khoản mẫu (mật khẩu chung `123456`): Học sinh `hs_nhu` (`hs_khang`, `hs_khanh`), Giáo viên `gv_phuc`, Quản trị `admin_hoang`. Mã lớp mẫu: `NCT-10A1`.

---

## 3. Kiểm thử Tự động & Build Production

```powershell
# Chạy toàn bộ 7 bộ kiểm thử tự động (181 Test Case: G4.1 + G4.2 + V2.0 + V3.0 + V3.1 + V4.0 + V5.0)
.\backend\.venv\Scripts\python.exe -m pytest -v backend/tests/test_g4_1_suite.py backend/tests/test_g4_2_security.py backend/tests/test_v2_upgrade.py backend/tests/test_v3_pedagogy_architecture.py backend/tests/test_v3_1_simulations.py backend/tests/test_v4_0_platform.py backend/tests/test_v5_0_ecosystem.py

# Kiểm tra ESLint và đóng gói Production (Code Splitting)
cd frontend
npm run lint
npm run build
```

---

## 4. Hướng phát triển mở rộng tiếp theo
1. **Chấm phiếu Thực hành Lab bằng Rubric & Phản hồi Trực tiếp theo Lớp:** Mở rộng `assignment_submissions` cho phép giáo viên chấm điểm theo tiêu chí *Giả thuyết – Thu thập số liệu – Kết luận* ngay trong chi tiết lớp học.
2. **Đồng bộ Thời gian Thực (WebSocket) cho Đấu trường & Trình chiếu Lớp học:** Cho phép giáo viên đồng bộ tham số phòng thí nghiệm trực tiếp tới màn hình học sinh trong tiết học trực tuyến.
3. **Hỗ trợ Ngoại tuyến (PWA) & Xuất Học bạ Ký số QR:** Đóng gói Service Worker lưu đệm 20 phòng Lab Canvas cùng mã QR xác thực chứng nhận hoàn thành môn học.
