from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import init_sqlite_db
from app.routers import auth, subjects, lessons, quizzes, ai, dashboard, admin


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Tự động khởi tạo CSDL SQLite chuẩn 3NF (11 bảng) khi chạy lần đầu
    init_sqlite_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Hệ thống Hỗ trợ Việc Học STEM cho Học sinh (Đề tài 125 — Đồ án Cơ sở 2, Khoa CNTT, ĐH Nam Cần Thơ)",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Đăng ký 7 cụm Router RESTful API
app.include_router(auth.router)
app.include_router(subjects.router)
app.include_router(lessons.router)
app.include_router(quizzes.router)
app.include_router(ai.router)
app.include_router(dashboard.router)
app.include_router(admin.router)


@app.get("/api/health", tags=["0. System Health"])
def health_check():
    return {
        "status": "ok",
        "project": "STEM-EduAI (Topic 125)",
        "architecture": "3-Tier / 3-Layer FastAPI + ReactJS",
        "docs_url": "/docs",
    }
