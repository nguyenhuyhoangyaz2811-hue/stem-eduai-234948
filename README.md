# STEM-EduAI V5.1 — Hệ thống Học tập STEM Chuẩn Chương trình GDPT 2018, Đề thi 2025 & Thông tư 22 (Đề tài 125)

> **Đồ án Cơ sở 2 — Ngành Công nghệ Thông tin**  
> **Trường Đại học Nam Cần Thơ — Khoa Công nghệ Thông tin**  
> - **Sinh viên thực hiện:** Nguyễn Huy Hoàng (MSSV: `234948` — Lớp: `DH23TIN05`)  
> - **Giảng viên hướng dẫn:** ThS. Võ Văn Phúc  
> - **Phiên bản hiện tại:** `5.1.0` (*Chuẩn hóa Chương trình GDPT 2018 2 cấp THCS/THPT · Ánh xạ 3 bộ SGK KNTT/CTST/CD · Khung 5 hoạt động Công văn 3089 · Cấu trúc Đề thi 3 Phần 2025 · Sổ điểm & Học bạ Điện tử Thông tư 22/2021/TT-BGDĐT*)

---

## 1. Mức độ Tuân thủ Văn bản Pháp quy Bộ GD&ĐT (Phiên bản V5.1)

1. **Chương trình GDPT 2018 (2 cấp THCS 6–9 & THPT 10–12) & Công văn 3089/BGDĐT-GDTrH (`/curriculum`, `/lessons/:id`):**
   - **Phân cấp tự động theo khối lớp:** Khi lọc **THCS (Khối 6–9)**, hệ thống tự động gom các chủ đề Lý – Hóa – Sinh thành môn tích hợp **Khoa học Tự nhiên (KHTN)** kèm nhãn phân mạch (*Năng lượng & Biến đổi*, *Chất & Biến đổi*, *Vật sống*), song hành với *Toán học*, *Tin học*, *Công nghệ*. Khi lọc **THPT (Khối 10–12)**, hệ thống tách rõ các môn chuyên sâu và phân định bằng huy hiệu giữa **Chính khóa SGK**, **Chuyên đề học tập** (*Định luật Kepler, Thuật toán đồ thị, Phân phối Nhị thức*) và **CLB STEM theo Công văn 3089** (*Cánh tay Robot 2-DOF, Bộ điều khiển PID*).
   - **Ánh xạ 3 bộ Sách giáo khoa & Yêu cầu cần đạt (YCCĐ):** Cho phép học sinh chọn và lưu bộ SGK đang dùng trên trường (*Kết nối tri thức với cuộc sống* `KNTT`, *Chân trời sáng tạo* `CTST`, *Cánh diều* `CD`), đối chiếu trực tiếp tên chương/bài SGK, số tiết dự kiến, Học kỳ I/II và mã YCCĐ.
   - **Khung 5 hoạt động Công văn 3089 / Mô hình 5E:** *1. Xác định vấn đề (Engage)* $\rightarrow$ *2. Khám phá thực nghiệm (Explore)* $\rightarrow$ *3. Nghiên cứu kiến thức nền (Explain)* $\rightarrow$ *4. Vận dụng & Ghi chú Cornell (Elaborate)* $\rightarrow$ *5. Kiểm tra đánh giá (Evaluate)*.
   - Bổ sung 6 chuyên đề 5E chuẩn **KHTN 8–9 & Toán 9** gắn trực tiếp tới các phòng thí nghiệm ảo sẵn có (giữ trọn vẹn 20 phòng Lab Canvas 60 FPS).
2. **Cấu trúc Đề thi 2025 của Bộ GD&ĐT (`/quizzes`, `/master-detail`):**
   - Hỗ trợ đủ **3 Phần đề thi** chuẩn định dạng thi 2025:
     - **Phần I:** Trắc nghiệm nhiều phương án lựa chọn (`MCQ`).
     - **Phần II:** **Trắc nghiệm Đúng/Sai chùm 4 ý `a, b, c, d`** (`TRUE_FALSE_GROUP`), tính điểm lũy tiến chính xác tại Backend theo số ý đúng $k \in \{0,1,2,3,4\}$: `0.00 → 0.10 → 0.25 → 0.50 → 1.00` ($\times$ trọng số câu), bảo mật tuyệt đối đáp án (`is_true`, `explanation` bị loại sạch ở `GET /api/quizzes/{id}/take`).
     - **Phần III:** Trắc nghiệm Trả lời ngắn (`NUMERIC` / `FILL_BLANK`).
   - Chuẩn hóa **4 mức độ nhận thức Bộ GD&ĐT** (**Biết – Hiểu – Vận dụng – Vận dụng cao**), tích hợp sẵn **3 đề kiểm tra chuẩn 3 Phần 2025** (*Giữa kỳ I KHTN 8/9*, *Giữa kỳ I Vật lý 10*, *Cuối kỳ I Toán & Tin học 10*).
   - **Bản in Đề kiểm tra + Ma trận Đặc tả + Đáp án chuẩn A4 (`ExamPrintModal.jsx`):** Xuất bản in sạch bằng CSS `@media print` (quốc hiệu/tiêu ngữ trường học, đề thi 3 Phần hiển thị công thức KaTeX, bảng Ma trận 3 Phần $\times$ 4 mức độ, và bảng Đáp án & Hướng dẫn chấm).
3. **Thông tư 22/2021/TT-BGDĐT — Sổ điểm Lớp học & Học bạ Điện tử A4 (`/classrooms/:classId`, `/student/portfolio`, `/dashboard`):**
   - Tính điểm trung bình môn học kỳ theo đúng công thức Thông tư 22 (làm tròn 1 chữ số thập phân):
     $$ĐTB_{mhk} = \frac{\sum ĐĐG_{tx} + 2 \times \sum ĐĐG_{gk} + 3 \times \sum ĐĐG_{ck}}{\text{Số ĐĐG}_{tx} + 2 \times \text{Số GK} + 3 \times \text{Số CK}}$$
     Tự động gắn cờ *ĐTB tạm tính* khi chưa đủ cột GK/CK và xếp loại chuẩn 4 mức: **Tốt** ($\ge 8.0$), **Khá** ($6.5–7.9$), **Đạt** ($5.0–6.4$), **Chưa đạt** ($< 5.0$).
   - **Tab Sổ điểm Thông tư 22** ngay trong Lớp học (chống IDOR tuyệt đối — học sinh chỉ xem được dòng điểm của chính mình), hỗ trợ giáo viên nhập nhanh cột điểm thực hành/sản phẩm STEM (`TX`/`GK`/`CK`) và xuất **CSV UTF-8 BOM** chống CSV Formula Injection.
   - **Học bạ Điện tử Thông tư 22** trên `/student/portfolio` chuyển đổi linh hoạt *Học kỳ I / Học kỳ II / Cả năm* và in Phiếu Học bạ A4.
4. **Kế thừa trọn vẹn Hệ sinh thái V5.0:** Lớp học STEM & Diễn đàn Hỏi–Đáp KaTeX, Xưởng Đồ thị Giải tích & Bước Thuật toán (0 `eval()`), 20 Phòng Thí nghiệm Ảo Canvas 60 FPS (bổ sung lọc cấp THCS/THPT), Gia sư Socratic 3 tầng, Ôn tập ngắt quãng SM-2 và Chứng nhận STEM A4.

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
- Deep Health Check: **http://localhost:8000/api/health/deep** (`version: "5.1.0"`, `migrations_applied: 7`, `db_integrity: "ok"`, `foreign_key_issues: 0`)
- Swagger UI: **http://localhost:8000/docs**
- Tài khoản mẫu (mật khẩu chung `123456`): Học sinh THCS `hs_nhu` (Khối 8), Học sinh THPT `hs_khang` (Khối 10), `hs_khanh` (Khối 11), Giáo viên `gv_phuc`, Quản trị `admin_hoang`. Mã lớp mẫu: `NCT-10A1`.

---

## 3. Kiểm thử Tự động & Build Production

```powershell
# Chạy toàn bộ 8 bộ kiểm thử tự động (209 Test Case: G4.1 + G4.2 + V2.0 + V3.0 + V3.1 + V4.0 + V5.0 + V5.1)
.\backend\.venv\Scripts\python.exe -m pytest -v backend/tests/test_g4_1_suite.py backend/tests/test_g4_2_security.py backend/tests/test_v2_upgrade.py backend/tests/test_v3_pedagogy_architecture.py backend/tests/test_v3_1_simulations.py backend/tests/test_v4_0_platform.py backend/tests/test_v5_0_ecosystem.py backend/tests/test_v5_1_gdpt2018.py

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
