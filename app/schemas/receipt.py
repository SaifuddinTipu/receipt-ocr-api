from datetime import datetime, date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict
from app.models.receipt import ReceiptStatus


class ReceiptUploadResponse(BaseModel):
    id: str
    filename: str
    status: str
    job_id: str | None
    message: str


class LineItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    description: str
    quantity: Decimal
    unit_price: Decimal
    total_price: Decimal


class ReceiptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    status: ReceiptStatus
    merchant_name: str | None
    receipt_date: date | None
    total_amount: Decimal | None
    currency: str
    error_message: str | None
    job_id: str | None
    created_at: datetime
    line_items: list[LineItemResponse] = []


class ReceiptStatusResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    status: ReceiptStatus
    job_id: str | None
    error_message: str | None
