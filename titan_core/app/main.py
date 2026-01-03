from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
import os

from titan_core.app.core.config import settings
from titan_core.app.api.v1 import endpoints, auth
from titan_core.app.db.session import engine
from titan_core.app.db.base import Base

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json"
)

# Set all CORS enabled origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Routes
app.include_router(endpoints.router, prefix=settings.API_V1_STR, tags=["General"])
app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["Auth"])

# Static & Templates
# Ensure directories exist to avoid startup error if they were just created empty
static_dir = os.path.join(os.path.dirname(__file__), "static")
templates_dir = os.path.join(os.path.dirname(__file__), "templates")

if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

templates = Jinja2Templates(directory=templates_dir)

# UI Routes
@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    """
    Root lands on the Black Ops Console (Login).
    """
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/blackops", response_class=HTMLResponse)
async def read_blackops(request: Request):
    """
    Alias for login/blackops console.
    """
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/login", response_class=HTMLResponse)
async def read_login(request: Request):
    """
    Standard Login Route.
    """
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/dashboard", response_class=HTMLResponse)
async def read_dashboard(request: Request):
    """
    The Command Center.
    """
    return templates.TemplateResponse("dashboard.html", {"request": request})

@app.on_event("startup")
async def startup_event():
    # In production, we'd use Alembic.
    # For this standalone V1 core, we create tables on startup if they don't exist.
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
