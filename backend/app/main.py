from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.ai_engine import competency_classifier
from app.core.config import settings
from app.core.database import get_db_connection, init_sqlite_db
from app.core.middleware import register_system_middlewares
from app.core.migrations import list_applied_migrations
from app.routers import (
    admin,
    ai,
    auth,
    classrooms,
    dashboard,
    lessons,
    pedagogy,
    platform,
    quizzes,
    simulations,
    student,
    subjects,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_sqlite_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="5.2.0",
    description="Hệ thống Hỗ trợ Việc Học STEM Chuẩn GDPT 2018, Đề thi 2025 & Thông tư 22 (Đề tài 125 — V5.1)",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_system_middlewares(app)

app.include_router(auth.router)
app.include_router(subjects.router)
app.include_router(lessons.router)
app.include_router(simulations.router)
app.include_router(quizzes.router)
app.include_router(ai.router)
app.include_router(dashboard.router)
app.include_router(admin.router)
app.include_router(student.router)
app.include_router(pedagogy.router)
app.include_router(platform.router)
app.include_router(classrooms.router)


@app.get("/api/health", tags=["0. System Health"])
def health_check():
    return {
        "status": "ok",
        "project": "STEM-EduAI (Topic 125)",
        "version": "5.2.0",
        "architecture": "3-Tier / 3-Layer FastAPI + ReactJS",
        "docs_url": "/docs",
    }


@app.get("/api/health/deep", tags=["0. System Health"])
def deep_health_check():
    """Kiểm tra chiều sâu kết nối SQLite WAL, toàn vẹn CSDL, phiên bản migration và trạng thái AI Engine."""
    db_integrity = "error"
    journal_mode = "unknown"
    tables_count = 0
    migrations: list[dict] = []

    conn = get_db_connection()
    try:
        qc = conn.execute("PRAGMA quick_check;").fetchone()
        db_integrity = str(qc[0]) if qc else "error"
        jm = conn.execute("PRAGMA journal_mode;").fetchone()
        journal_mode = str(jm[0]) if jm else "unknown"
        tables_count = int(
            conn.execute(
                "SELECT COUNT(*) AS cnt FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
            ).fetchone()["cnt"]
        )
        migrations = list_applied_migrations(conn)
        fk_issues = len(conn.execute("PRAGMA foreign_key_check;").fetchall())
    finally:
        conn.close()

    api_key = (settings.GROQ_API_KEY or "").strip()
    groq_configured = bool(api_key and api_key != "your_groq_api_key_here")
    sklearn_ready = competency_classifier._SKLEARN_MODEL is not None

    return {
        "status": "ok" if (db_integrity == "ok" and fk_issues == 0) else "degraded",
        "version": "5.2.0",
        "db_integrity": db_integrity,
        "foreign_key_issues": fk_issues,
        "journal_mode": journal_mode,
        "tables_count": tables_count,
        "migrations_applied": len(migrations),
        "migration_versions": [m["version"] for m in migrations],
        "ai_groq_configured": groq_configured,
        "sklearn_ready": sklearn_ready,
    }
