import base64
import json
from pathlib import Path
import anthropic
from app.config import settings
from app.services.storage import get_file_bytes

EXTRACT_PROMPT = """Analyze this receipt image and extract the following information in JSON format:
{
  "merchant_name": "string or null",
  "receipt_date": "YYYY-MM-DD or null",
  "total_amount": number or null,
  "currency": "3-letter currency code or USD",
  "line_items": [
    { "description": "string", "quantity": number, "unit_price": number, "total_price": number }
  ]
}
Return ONLY valid JSON. If a field cannot be determined, use null."""

MEDIA_TYPE_MAP = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "gif": "image/gif",
    "webp": "image/webp",
}


def extract_receipt_data(file_path: str) -> dict:
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    file_bytes = get_file_bytes(file_path)
    ext = Path(file_path).suffix.lower().lstrip(".")
    media_type = MEDIA_TYPE_MAP.get(ext, "image/jpeg")

    b64_image = base64.standard_b64encode(file_bytes).decode("utf-8")

    message = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=1024,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {"type": "base64", "media_type": media_type, "data": b64_image},
                    },
                    {"type": "text", "text": EXTRACT_PROMPT},
                ],
            }
        ],
    )

    text = message.content[0].text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:])
        if text.endswith("```"):
            text = text[: text.rfind("```")]

    return json.loads(text)
