import uuid
from pathlib import Path
from fastapi import HTTPException, UploadFile
from app.config import settings

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


async def save_upload(file: UploadFile, user_id: str) -> tuple[str, str]:
    ext = Path(file.filename or "").suffix.lstrip(".").lower()
    if ext not in settings.allowed_extensions_list:
        raise HTTPException(
            status_code=422,
            detail=f"File type '{ext}' not allowed. Allowed: {settings.allowed_extensions}",
        )

    user_dir = UPLOAD_DIR / user_id
    user_dir.mkdir(exist_ok=True)

    unique_filename = f"{uuid.uuid4()}.{ext}"
    filepath = user_dir / unique_filename
    relative_name = f"{user_id}/{unique_filename}"

    contents = await file.read()
    if len(contents) > settings.max_file_size_mb * 1024 * 1024:
        raise HTTPException(status_code=422, detail=f"File too large. Max size: {settings.max_file_size_mb}MB")

    filepath.write_bytes(contents)
    return relative_name, str(filepath)


async def delete_upload(file_path: str) -> None:
    Path(file_path).unlink(missing_ok=True)


def get_file_bytes(file_path: str) -> bytes:
    return Path(file_path).read_bytes()
