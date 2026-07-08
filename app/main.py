from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, receipts, expenses

app = FastAPI(
    title="Receipt OCR & Expense Tracker API",
    description=(
        "Upload receipt images, extract structured data with Claude Vision AI, "
        "and track your expenses by category. Powered by FastAPI + Celery + PostgreSQL."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/auth")
app.include_router(receipts.router, prefix="/receipts")
app.include_router(expenses.router, prefix="/expenses")


@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok", "version": "1.0.0"}
