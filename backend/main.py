from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os

load_dotenv()

from backend.database.db import create_tables
from backend.routes.auth import router as auth_router
from backend.routes.chat import router as chat_router
from backend.routes.recommendation import router as recommendation_router

app = FastAPI(
    title="Career AI Platform API",
    description="AI-powered career recommendation platform using Google Gemini",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# CORS — allow React dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(recommendation_router)


@app.on_event("startup")
def on_startup():
    create_tables()
    print("✅ Database tables created/verified")


@app.get("/api/health")
def health_check():
    return {"status": "ok", "message": "Career AI Platform is running"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=os.getenv("APP_HOST", "0.0.0.0"),
        port=int(os.getenv("APP_PORT", 8000)),
        reload=bool(os.getenv("DEBUG", True)),
    )
