"""
Restaurant WhatsApp AI - Main FastAPI Application
"""
import os
from dotenv import load_dotenv

# Load .env
env_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(dotenv_path=env_path)

# Debug prints (optional, remove after confirming it works)
print(f"🔍 META_PHONE_NUMBER_ID: '{os.getenv('META_PHONE_NUMBER_ID')}'")
print(f"🔍 META_ACCESS_TOKEN: {'SET' if os.getenv('META_ACCESS_TOKEN') else 'EMPTY'}")

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from database.models import db
from backend.routes import auth, restaurants, menu, orders, whatsapp
from fastapi.staticfiles import StaticFiles

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    db.create_tables()
    print("✅ Database tables created/verified")
    yield
    print("👋 Application shutting down")

app = FastAPI(
    title="Restaurant WhatsApp AI",
    description="Dynamic Multi-Tenant Restaurant AI System with WhatsApp Integration",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/dashboard", StaticFiles(directory="dashboard", html=True), name="dashboard")
app.include_router(auth.router)
app.include_router(restaurants.router)
app.include_router(menu.router)
app.include_router(orders.router)
app.include_router(whatsapp.router)

@app.get("/")
async def root():
    return {
        "message": "Restaurant WhatsApp AI API",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))  # ✅ Use Render's PORT env var
    uvicorn.run(app, host="0.0.0.0", port=port)
