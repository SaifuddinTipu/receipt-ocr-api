import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.receipt import Receipt, ReceiptStatus
from app.schemas.receipt import ReceiptUploadResponse, ReceiptResponse, ReceiptStatusResponse
from app.dependencies import get_current_user
from app.models.user import User
from app.services.storage import save_upload, delete_upload
from app.workers.tasks import process_receipt

router = APIRouter(tags=["receipts"])


@router.post("/upload", response_model=ReceiptUploadResponse, status_code=202)
async def upload_receipt(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    relative_name, filepath = await save_upload(file, str(current_user.id))

    receipt = Receipt(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        filename=file.filename or relative_name,
        file_path=filepath,
        status=ReceiptStatus.pending,
    )
    db.add(receipt)
    await db.commit()
    await db.refresh(receipt)

    task = process_receipt.delay(str(receipt.id), filepath)
    receipt.job_id = task.id
    await db.commit()

    return ReceiptUploadResponse(
        id=receipt.id,
        filename=receipt.filename,
        status=receipt.status.value,
        job_id=task.id,
        message="Receipt uploaded. Processing started.",
    )


@router.get("", response_model=list[ReceiptResponse])
async def list_receipts(
    status: ReceiptStatus | None = None,
    skip: int = 0,
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(Receipt).where(Receipt.user_id == current_user.id)
    if status:
        query = query.where(Receipt.status == status)
    query = query.order_by(Receipt.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{receipt_id}", response_model=ReceiptResponse)
async def get_receipt(
    receipt_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Receipt).where(Receipt.id == receipt_id))
    receipt = result.scalar_one_or_none()
    if not receipt:
        raise HTTPException(status_code=404, detail="Receipt not found")
    if receipt.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to access this receipt")
    return receipt


@router.get("/{receipt_id}/status", response_model=ReceiptStatusResponse)
async def get_receipt_status(
    receipt_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Receipt).where(Receipt.id == receipt_id))
    receipt = result.scalar_one_or_none()
    if not receipt:
        raise HTTPException(status_code=404, detail="Receipt not found")
    if receipt.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    return receipt


@router.delete("/{receipt_id}", status_code=204)
async def delete_receipt(
    receipt_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Receipt).where(Receipt.id == receipt_id))
    receipt = result.scalar_one_or_none()
    if not receipt:
        raise HTTPException(status_code=404, detail="Receipt not found")
    if receipt.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")

    await delete_upload(receipt.file_path)
    await db.delete(receipt)
    await db.commit()
