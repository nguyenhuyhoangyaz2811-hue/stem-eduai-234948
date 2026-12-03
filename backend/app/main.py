from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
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
    version="1.3.1-secpatch",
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


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    """Gắn đầy đủ Security HTTP Headers phòng chống XSS, Clickjacking & MIME-Sniffing (G4.2)."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    return response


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
