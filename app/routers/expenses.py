import csv
import io
import uuid
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.database import get_db
from app.models.expense import Expense, ExpenseCategory
from app.models.receipt import Receipt
from app.schemas.expense import ExpenseCreate, ExpenseUpdate, ExpenseResponse, ExpenseSummary
from app.dependencies import get_current_user
from app.models.user import User

router = APIRouter(tags=["expenses"])


@router.post("", response_model=ExpenseResponse, status_code=201)
async def create_expense(
    body: ExpenseCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if body.receipt_id:
        result = await db.execute(select(Receipt).where(Receipt.id == body.receipt_id))
        receipt = result.scalar_one_or_none()
        if not receipt or receipt.user_id != current_user.id:
            raise HTTPException(status_code=404, detail="Receipt not found")

    expense = Expense(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        receipt_id=body.receipt_id,
        title=body.title,
        amount=body.amount,
        currency=body.currency,
        category=body.category,
        expense_date=body.expense_date,
        notes=body.notes,
    )
    db.add(expense)
    await db.commit()
    await db.refresh(expense)
    return expense


@router.get("/summary", response_model=ExpenseSummary)
async def get_summary(
    month: str | None = Query(None, description="Format: YYYY-MM"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if month:
        try:
            year, mon = map(int, month.split("-"))
            start = date(year, mon, 1)
            if mon == 12:
                end = date(year + 1, 1, 1)
            else:
                end = date(year, mon + 1, 1)
        except ValueError:
            raise HTTPException(status_code=422, detail="Invalid month format. Use YYYY-MM")
    else:
        today = date.today()
        start = date(today.year, today.month, 1)
        if today.month == 12:
            end = date(today.year + 1, 1, 1)
        else:
            end = date(today.year, today.month + 1, 1)

    query = select(Expense).where(
        Expense.user_id == current_user.id,
        Expense.expense_date >= start,
        Expense.expense_date < end,
    )
    result = await db.execute(query)
    expenses = result.scalars().all()

    total = sum(float(e.amount) for e in expenses)
    by_category: dict[str, float] = {}
    for e in expenses:
        cat = e.category.value
        by_category[cat] = by_category.get(cat, 0.0) + float(e.amount)

    currency = expenses[0].currency if expenses else "USD"
    return ExpenseSummary(total_amount=total, currency=currency, count=len(expenses), by_category=by_category)


@router.get("/export")
async def export_expenses(
    month: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    format: str = "json",
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(Expense).where(Expense.user_id == current_user.id)

    if month:
        try:
            year, mon = map(int, month.split("-"))
            s = date(year, mon, 1)
            e = date(year + 1, 1, 1) if mon == 12 else date(year, mon + 1, 1)
            query = query.where(Expense.expense_date >= s, Expense.expense_date < e)
        except ValueError:
            raise HTTPException(status_code=422, detail="Invalid month format")
    elif start_date and end_date:
        query = query.where(Expense.expense_date >= start_date, Expense.expense_date <= end_date)

    query = query.order_by(Expense.expense_date.desc())
    result = await db.execute(query)
    expenses = result.scalars().all()

    if format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["date", "title", "category", "amount", "currency", "notes"])
        for e in expenses:
            writer.writerow([e.expense_date, e.title, e.category.value, e.amount, e.currency, e.notes or ""])
        output.seek(0)
        filename = f"expenses-{month or 'export'}.csv"
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )

    return [ExpenseResponse.model_validate(e) for e in expenses]


@router.get("", response_model=list[ExpenseResponse])
async def list_expenses(
    category: ExpenseCategory | None = None,
    month: str | None = None,
    receipt_id: str | None = None,
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(Expense).where(Expense.user_id == current_user.id)
    if category:
        query = query.where(Expense.category == category)
    if receipt_id:
        query = query.where(Expense.receipt_id == receipt_id)
    if month:
        try:
            year, mon = map(int, month.split("-"))
            s = date(year, mon, 1)
            e = date(year + 1, 1, 1) if mon == 12 else date(year, mon + 1, 1)
            query = query.where(Expense.expense_date >= s, Expense.expense_date < e)
        except ValueError:
            raise HTTPException(status_code=422, detail="Invalid month format")

    query = query.order_by(Expense.expense_date.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{expense_id}", response_model=ExpenseResponse)
async def get_expense(
    expense_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Expense).where(Expense.id == expense_id))
    expense = result.scalar_one_or_none()
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")
    if expense.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    return expense


@router.patch("/{expense_id}", response_model=ExpenseResponse)
async def update_expense(
    expense_id: str,
    body: ExpenseUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Expense).where(Expense.id == expense_id))
    expense = result.scalar_one_or_none()
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")
    if expense.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")

    for field, value in body.model_dump(exclude_none=True).items():
        setattr(expense, field, value)

    await db.commit()
    await db.refresh(expense)
    return expense


@router.delete("/{expense_id}", status_code=204)
async def delete_expense(
    expense_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Expense).where(Expense.id == expense_id))
    expense = result.scalar_one_or_none()
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")
    if expense.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    await db.delete(expense)
    await db.commit()
