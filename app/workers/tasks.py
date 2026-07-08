import uuid
from celery import Celery
from app.config import settings

celery_app = Celery(
    "receipt_ocr",
    broker=settings.redis_url,
    backend=settings.redis_url,
)
celery_app.conf.task_serializer = "json"
celery_app.conf.result_serializer = "json"
celery_app.conf.accept_content = ["json"]


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def process_receipt(self, receipt_id: str, file_path: str):
    from app.database import SyncSessionLocal
    from app.models.receipt import Receipt, ReceiptStatus
    from app.models.expense import LineItem
    from app.services.ocr import extract_receipt_data
    from datetime import date as date_type

    with SyncSessionLocal() as db:
        receipt = db.query(Receipt).filter(Receipt.id == receipt_id).first()
        if not receipt:
            return {"error": "Receipt not found"}

        receipt.status = ReceiptStatus.processing
        db.commit()

        try:
            data = extract_receipt_data(file_path)

            receipt.merchant_name = data.get("merchant_name")
            receipt.total_amount = data.get("total_amount")
            receipt.currency = data.get("currency") or "USD"
            receipt.status = ReceiptStatus.completed

            raw_date = data.get("receipt_date")
            if raw_date:
                receipt.receipt_date = date_type.fromisoformat(raw_date)

            for item in data.get("line_items") or []:
                line = LineItem(
                    id=str(uuid.uuid4()),
                    receipt_id=receipt_id,
                    description=item.get("description", ""),
                    quantity=item.get("quantity", 1),
                    unit_price=item.get("unit_price", 0),
                    total_price=item.get("total_price", 0),
                )
                db.add(line)

            db.commit()
            return {"status": "completed", "receipt_id": receipt_id}

        except Exception as exc:
            receipt.status = ReceiptStatus.failed
            receipt.error_message = str(exc)[:1000]
            db.commit()
            raise self.retry(exc=exc)
