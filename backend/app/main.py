from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import init_sqlite_db
from app.routers import admin, ai, auth, dashboard, lessons, quizzes, simulations, subjects


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_sqlite_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.2.0-sprint2",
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

app.include_router(auth.router)
app.include_router(subjects.router)
app.include_router(lessons.router)
app.include_router(simulations.router)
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
