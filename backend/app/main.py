from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.ai_engine import competency_classifier, ml_predictor, rag_engine, tutor_intent_trainer
from app.core.config import settings
from app.core.database import get_db_connection, init_sqlite_db
from app.core.middleware import register_system_middlewares
from app.core.migrations import list_applied_migrations
from app.routers import (
    admin,
    ai,
    auth,
    classrooms,
    coding,
    dashboard,
    documents,
    english,
    focus,
    lessons,
    ml_analytics,
    pedagogy,
    platform,
    quizzes,
    simulations,
    student,
    subjects,
    tutor,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_sqlite_db()
    ml_predictor.ensure_model_loaded()
    rag_engine.ensure_index_ready()
    tutor_intent_trainer.ensure_intent_model_loaded()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="7.0.0",
    description="Hệ thống Hỗ trợ Việc Học STEM, Lõi ML Tự Huấn Luyện, Tài liệu AI & Tiếng Anh (Đề tài 125 — V7.0)",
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
app.include_router(coding.router)
app.include_router(english.router)
app.include_router(ml_analytics.router)
app.include_router(documents.router)
app.include_router(focus.router)
app.include_router(tutor.router)


@app.get("/api/health", tags=["0. System Health"])
def health_check():
    return {
        "status": "ok",
        "project": "STEM-EduAI (Topic 125)",
        "version": "7.0.0",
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
    ml_model_loaded, ml_accuracy = ml_predictor.is_ml_model_ready()
    loaded_metrics = ml_predictor.get_loaded_metrics() if ml_model_loaded else {}
    rag_info = rag_engine.get_rag_status()
    tutor_intent_loaded, tutor_intent_accuracy = tutor_intent_trainer.is_intent_model_ready()

    return {
        "status": "ok" if (db_integrity == "ok" and fk_issues == 0) else "degraded",
        "version": "7.0.0",
        "release_edition": "V8.0-A",
        "db_integrity": db_integrity,
        "foreign_key_issues": fk_issues,
        "journal_mode": journal_mode,
        "tables_count": tables_count,
        "migrations_applied": len(migrations),
        "migration_versions": [m["version"] for m in migrations],
        "ai_groq_configured": groq_configured,
        "sklearn_ready": sklearn_ready,
        "ml_model_loaded": ml_model_loaded,
        "ml_accuracy": ml_accuracy,
        "ml_roc_auc_ovr": float(loaded_metrics.get("roc_auc_ovr") or 0.0),
        "rag_indexed_docs": int(rag_info.get("total_documents") or 0),
        "tutor_intent_loaded": tutor_intent_loaded,
        "tutor_intent_accuracy": tutor_intent_accuracy,
    }
