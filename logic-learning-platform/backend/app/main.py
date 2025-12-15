from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from .config import settings
from .database import init_db
from .routers import auth, proof, chat, translator, forum, learning


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    yield
    # Shutdown


app = FastAPI(
    title=settings.app_name,
    description="AI-powered logic learning platform for TFL, FOL, and formal logic education",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(proof.router, prefix="/api/proof", tags=["Proof Checker"])
app.include_router(chat.router, prefix="/api/chat", tags=["AI Chat"])
app.include_router(translator.router, prefix="/api/translator", tags=["Logic Translator"])
app.include_router(forum.router, prefix="/api/forum", tags=["Q&A Forum"])
app.include_router(learning.router, prefix="/api/learning", tags=["Learning Modules"])


@app.get("/")
async def root():
    return {
        "message": "Logic Learning Platform API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
