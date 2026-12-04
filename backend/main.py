import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.generator import router as generator_router
from api.localization import router as localization_router
from api.reports import router as reports_router
from api.health import router as health_router


app = FastAPI(
    title="TwinLoc API",
    description="Digital Twin Platform for WSN Localization",
    version="1.0.0"
)


# CORS configuration
frontend_url = os.getenv("FRONTEND_URL")

allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://twin-loc.vercel.app",
]

if frontend_url:
    frontend_url = frontend_url.rstrip("/")
    if frontend_url not in allowed_origins:
        allowed_origins.append(frontend_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register API routers
app.include_router(health_router)
app.include_router(generator_router)
app.include_router(localization_router)
app.include_router(reports_router)