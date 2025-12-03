from fastapi import FastAPI
from pydantic import BaseModel
from typing import List

app = FastAPI(title="FastAPI Backend", version="1.0.0")


class HealthResponse(BaseModel):
    status: str


class MessageResponse(BaseModel):
    message: str


class DataResponse(BaseModel):
    data: List[str]
    count: int


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint for ALB health checks"""
    return {"status": "healthy"}


@app.get("/", response_model=MessageResponse)
async def root():
    """Root endpoint returning a welcome message"""
    return {"message": "Hello from FastAPI!"}


@app.get("/api/data", response_model=DataResponse)
async def get_data():
    """Data endpoint returning sample data for the Streamlit frontend"""
    data_items = ["item1", "item2", "item3"]
    return {"data": data_items, "count": len(data_items)}
