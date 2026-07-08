from datetime import datetime, date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict
from app.models.expense import ExpenseCategory


class ExpenseCreate(BaseModel):
    title: str
    amount: float
    currency: str = "USD"
    category: ExpenseCategory = ExpenseCategory.other
    expense_date: date
    notes: str | None = None
    receipt_id: str | None = None


class ExpenseUpdate(BaseModel):
    title: str | None = None
    amount: float | None = None
    currency: str | None = None
    category: ExpenseCategory | None = None
    expense_date: date | None = None
    notes: str | None = None


class ExpenseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    receipt_id: str | None
    title: str
    amount: Decimal
    currency: str
    category: ExpenseCategory
    expense_date: date
    notes: str | None
    created_at: datetime


class ExpenseSummary(BaseModel):
    total_amount: float
    currency: str
    count: int
    by_category: dict[str, float]
