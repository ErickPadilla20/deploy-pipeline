"""Servicio de ejemplo para el pipeline de despliegue.

Expone el SHA del commit desplegado para que el pipeline pueda verificar
que la versión en producción es exactamente la del commit que la disparó.
"""
import os
import time

from fastapi import FastAPI

START_TIME = time.time()
GIT_SHA = os.getenv("GIT_SHA", "dev")
BUILD_TIME = os.getenv("BUILD_TIME", "unknown")
APP_ENV = os.getenv("APP_ENV", "local")

app = FastAPI(title="deploy-pipeline demo", version=GIT_SHA[:7])


@app.get("/")
def root():
    return {"service": "deploy-pipeline", "env": APP_ENV, "version": GIT_SHA[:7]}


@app.get("/health")
def health():
    return {"status": "ok", "uptime_s": round(time.time() - START_TIME, 1)}


@app.get("/version")
def version():
    return {"git_sha": GIT_SHA, "build_time": BUILD_TIME, "env": APP_ENV}
