from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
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

app.include_router(endpoints.router, prefix=settings.API_V1_STR, tags=["General"])
app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["Auth"])

@app.on_event("startup")
async def startup_event():
    # In production, we'd use Alembic.
    # For this standalone V1 core, we create tables on startup if they don't exist.
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

@app.get("/")
def root():
    return {"message": "Titan OS Core is Online. The Singularity is Near."}
