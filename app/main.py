"""Servicio de ejemplo para el pipeline de despliegue.

Expone el SHA del commit desplegado para que el pipeline pueda verificar
que la versión en producción es exactamente la del commit que la disparó.
El mismo código corre en Docker (uvicorn) y en Vercel (Python runtime).
"""

import os
import time
from pathlib import Path

from fastapi import FastAPI, Request

START_TIME = time.time()
_BUILD_INFO = Path(__file__).with_name("build_info.txt")  # lo escribe CI antes de construir


def _read_build_info() -> dict[str, str]:
    if not _BUILD_INFO.exists():
        return {}
    pairs = (line.split("=", 1) for line in _BUILD_INFO.read_text().splitlines() if "=" in line)
    return {k.strip(): v.strip() for k, v in pairs}


_info = _read_build_info()
GIT_SHA = os.getenv("GIT_SHA") or _info.get("GIT_SHA") or os.getenv("VERCEL_GIT_COMMIT_SHA") or "dev"
BUILD_TIME = os.getenv("BUILD_TIME") or _info.get("BUILD_TIME") or "unknown"
APP_ENV = os.getenv("APP_ENV") or os.getenv("VERCEL_ENV") or "local"
PLATFORM = "vercel" if os.getenv("VERCEL") else "container"

app = FastAPI(
    title="deploy-pipeline demo",
    version=GIT_SHA[:7],
    description="Servicio de ejemplo: cada commit a main llega a producción por el pipeline de CI/CD.",
)


@app.middleware("http")
async def no_cache_for_probes(request: Request, call_next):
    """/health y /version nunca se cachean: el pipeline necesita la respuesta real."""
    response = await call_next(request)
    if request.url.path in ("/health", "/version"):
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-App-Version"] = GIT_SHA[:7]
    return response


@app.get("/")
def root():
    return {
        "service": "deploy-pipeline",
        "env": APP_ENV,
        "platform": PLATFORM,
        "version": GIT_SHA[:7],
        "links": {"health": "/health", "version": "/version", "docs": "/docs"},
        "source": "https://github.com/ErickPadilla20/deploy-pipeline",
    }


@app.get("/health")
def health():
    return {"status": "ok", "version": GIT_SHA[:7], "uptime_s": round(time.time() - START_TIME, 1)}


@app.get("/version")
def version():
    return {"git_sha": GIT_SHA, "build_time": BUILD_TIME, "env": APP_ENV, "platform": PLATFORM}
