# STEM-EduAI — Hệ thống Hỗ trợ Việc Học STEM cho Học sinh (Đề tài 125)

> **Đồ án Cơ sở 2 — Ngành Công nghệ Thông tin**  
> **Trường Đại học Nam Cần Thơ — Khoa Công nghệ Thông tin**  
> - **Sinh viên thực hiện:** Nguyễn Huy Hoàng (MSSV: `234948` — Lớp: `DH23TIN05`)  
> - **Giảng viên hướng dẫn:** ThS. Võ Văn Phúc  
> - **Thời gian thực hiện:** 20/11/2026 – 15/01/2027 (8 tuần)

---

## 1. Giới thiệu & Kiến trúc hệ thống

**STEM-EduAI** là nền tảng học tập trực tuyến tích hợp 4 lĩnh vực **Khoa học (S) – Công nghệ (T) – Kỹ thuật (E) – Toán học (M)**, xây dựng theo mô hình **3-Tier Architecture** (Frontend SPA – Backend RESTful API 3-Layer – Database 3NF):

| Tầng kiến trúc | Công nghệ sử dụng | Vai trò chính |
| :--- | :--- | :--- |
| **Presentation Tier (Frontend)** | ReactJS 18, Vite 5, TailwindCSS, HTML5 Canvas, Recharts | 06 màn hình UI/UX chuẩn RBAC, phòng mô phỏng 60 FPS, form Master–Detail & Dashboard. |
| **Application Tier (Backend)** | Python 3.11, FastAPI, Pydantic, PyJWT, bcrypt, Scikit-learn, Groq API | Kiến trúc 3-Layer (`Routers -> Services -> Repositories`), chấm điểm tự động & AI gợi ý học tập. |
| **Data Tier (Database)** | PostgreSQL 15+ / SQLite 3 (11 bảng chuẩn 3NF, 14 FK, 7 Index) | Lưu trữ học liệu, lịch sử mô phỏng, bài nộp, đánh giá AI và nhật ký truy vết bảo mật. |

---

## 2. Cấu trúc thư mục dự án (Monorepo)

```text
stem-eduai/
├── backend/                     # Tầng Backend (Python FastAPI - 3 Layer)
│   ├── app/
│   │   ├── main.py              # Khởi tạo FastAPI, CORS, Swagger UI (/docs)
│   │   ├── core/                # Config (.env), Database connection, JWT & bcrypt
│   │   ├── routers/             # Layer 1: 8 cụm RESTful API Endpoints
│   │   ├── services/            # Layer 2: Nghiệp vụ lõi, chấm điểm & điều phối AI
│   │   ├── repositories/        # Layer 3: Truy vấn SQL Parameterized chống SQLi
│   │   ├── schemas/             # Pydantic validation (Input / Output)
│   │   └── ai_engine/           # Scikit-learn Classifier + Groq LLM Fallback
│   ├── database/                # Script SQL 3NF (SQLite & PostgreSQL)
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                    # Tầng Frontend (ReactJS + Vite + TailwindCSS)
│   ├── src/
│   │   ├── components/Layout/   # AppShell (Sidebar RBAC + Header)
│   │   ├── pages/               # 06 màn hình UI-01 -> UI-06 (khớp thiết kế G2.2)
│   │   ├── services/            # Axios API client tích hợp JWT interceptor
│   │   └── App.jsx              # Điều hướng React Router
│   ├── package.json
│   └── Dockerfile
├── docs/architecture/           # Sơ đồ Component 3-Tier & Deployment Diagram
├── .env.example                 # Mẫu biến môi trường
├── docker-compose.yml           # Đóng gói chạy toàn bộ hệ thống
└── README.md
```

---

## 3. Hướng dẫn cài đặt và chạy cục bộ (Local)

### Bước 1: Chuẩn bị biến môi trường
```bash
cp .env.example .env
```

### Bước 2: Chạy Backend (FastAPI + Swagger UI)
```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Mở tài liệu API tương tác (Swagger UI) tại: **http://localhost:8000/docs**

### Bước 3: Chạy Frontend (ReactJS + Vite)
```bash
cd frontend
npm install
npm run dev
```
Truy cập ứng dụng tại: **http://localhost:5173**

### Hoặc chạy nhanh bằng Docker Compose
```bash
docker-compose up --build
```

---

## 4. Lộ trình Commit theo Sprint (Giai đoạn 3)
- `chore: init 3-tier project scaffold and 3nf schema (G2.3)` — Khởi tạo khung source & cấu trúc API.
- `feat(G3.1): auth jwt rbac and crud subjects topics lessons` — Sprint 1: Xác thực, phân quyền & danh mục CRUD.
- `feat(G3.2): html5 canvas simulation master-detail quiz grading and ai engine` — Sprint 2: Mô phỏng, Master–Detail & AI.
- `feat(G3.3): recharts dashboard csv export a4 print and admin backup` — Bản Beta: Thống kê, báo cáo & hoàn thiện UI.
