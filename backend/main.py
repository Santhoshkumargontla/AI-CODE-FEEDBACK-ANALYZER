from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from config import get_settings
from database import close_client


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: nothing needed (Motor client is lazy)
    yield
    # Shutdown: close Motor client
    await close_client()


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="Hackathon Project Evaluator",
        version="1.0.0",
        description="AI-powered hackathon project evaluation API",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register routers (imported here to avoid circular imports)
    from auth.router import router as auth_router
    from upload.router import router as upload_router

    app.include_router(auth_router, prefix="/auth", tags=["auth"])
    app.include_router(upload_router, tags=["projects"])

    @app.get("/health", tags=["health"])
    async def health_check():
        return {"status": "ok"}

    return app


app = create_app()
