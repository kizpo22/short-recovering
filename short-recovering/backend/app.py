"""Main FastAPI application for Short Recovering Scanner."""
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any, Optional
import asyncio
import os

# Configure CORS
app = FastAPI(
    title="Short Recovering - Smart Money Intelligence Scanner",
    version="1.0.0",
    description="Cryptocurrency market microstructure scanner for short covering, short squeeze, and early reversal detection"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoint
@app.get("/health", tags=["root"])
async def health_check():
    return {"status": "ok", "service": "short-recovering-backend"}

# Root endpoint
@app.get("/", tags=["root"])
async def root():
    return {"message": "Short Recovering Scanner API", "version": "1.0.0"}

# Include API routes
from backend.api import v1

app.include_router(v1.router, prefix="/api/v1", tags=["api v1"])