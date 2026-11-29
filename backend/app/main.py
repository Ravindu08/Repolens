from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.settings import get_settings
from app.api import repositories

# Initialize language adapters
from app.analysis.language_adapters import python_adapter, javascript_typescript_adapter

settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0")

# Allow CORS for local frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(repositories.router)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
