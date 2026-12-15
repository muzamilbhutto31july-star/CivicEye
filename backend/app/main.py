import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api import admin, analytics, auth, complaints, meta, notifications, organizations
from app.core.config import get_settings
from app.core.db import Base, SessionLocal, engine
from app.core.paths import IMAGE_STORAGE_DIR
from app.core.seed import seed_demo_data, seed_reference_data
from app.models import *  # noqa: F401,F403  (register all tables on Base)

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="CivicEye backend API - intelligent public problem reporting platform.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(meta.router)
app.include_router(complaints.router)
app.include_router(organizations.router)
app.include_router(analytics.router)
app.include_router(notifications.router)
app.include_router(admin.router)


def init_db() -> None:
    if os.environ.get("CIVICEYE_AUTO_CREATE", "1") == "1":
        Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_reference_data(db)
        if os.environ.get("CIVICEYE_SEED_DEMO", "1") == "1":
            seed_demo_data(db)
    finally:
        db.close()


init_db()


@app.get("/api/health", tags=["meta"])
def health():
    return {"status": "ok", "app": settings.app_name, "version": settings.app_version}


IMAGE_STORAGE_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=str(IMAGE_STORAGE_DIR)), name="media")
