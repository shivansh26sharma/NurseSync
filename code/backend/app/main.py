"""NurseSync AI backend: FastAPI application entry point.

Run from code/backend:   uvicorn app.main:app
The same process serves the web frontend (code/frontend) at "/".
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import init_db
from .routers import admin, auth, handoffs, patients

@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(title="NurseSync AI", version="1.0.0", lifespan=lifespan,
              description="Voice-driven nurse shift handoff: transcription, SBAR structuring and risk flagging.")

if settings.cors_origins:
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"])


app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(patients.router)
app.include_router(handoffs.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "version": app.version}


if settings.frontend_dir.is_dir():
    app.mount("/", StaticFiles(directory=str(settings.frontend_dir), html=True), name="frontend")
