# Receipt OCR & Expense Tracker API

![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat&logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-DC382D?style=flat&logo=redis&logoColor=white)
![Celery](https://img.shields.io/badge/Celery-37814A?style=flat)
![Claude AI](https://img.shields.io/badge/Claude_Vision_AI-D97757?style=flat)
![Pytest](https://img.shields.io/badge/Pytest-0A9EDC?style=flat&logo=pytest&logoColor=white)

> Upload a receipt image → Claude Vision AI extracts merchant, date, line items, and total → track and export your expenses by category.

🚀 **Live:** _DEPLOYED_URL_PLACEHOLDER_
📖 **Swagger Docs:** _DEPLOYED_URL_PLACEHOLDER/docs_

---

## Features

- **JWT Authentication** — register, login, refresh tokens
- **Receipt Upload** — JPEG, PNG, PDF up to 10 MB
- **Async OCR Processing** — Celery + Redis queue; poll `/receipts/{id}/status` for result
- **Claude Vision AI** — extracts merchant name, date, line items, total, currency
- **Expense Tracking** — create, filter, update, delete expenses by category
- **Monthly Summary** — totals and breakdown by category (`food`, `transport`, `accommodation`, `entertainment`, `office`, `health`, `other`)
- **CSV/JSON Export** — download expenses filtered by month or date range
- **Swagger UI** — interactive API docs at `/docs`

---

## Tech Stack

| Layer       | Technology                    |
|-------------|-------------------------------|
| Framework   | FastAPI 0.115                 |
| Database    | PostgreSQL 15 + SQLAlchemy 2  |
| Migrations  | Alembic                       |
| Auth        | JWT (python-jose + passlib)   |
| Queue       | Celery 5 + Redis 7            |
| AI/OCR      | Anthropic Claude Vision API   |
| Testing     | Pytest + pytest-asyncio       |
| Containers  | Docker Compose                |

---

## Architecture

```
Client
  │
  ▼
FastAPI App (uvicorn)
  ├── POST /receipts/upload ──► Celery Task Queue (Redis)
  │                                      │
  │                                      ▼
  │                             Worker: Claude Vision API
  │                                      │
  │                                      ▼
  ├── GET /receipts/{id}/status ◄── PostgreSQL (Receipt updated)
  │
  ├── GET  /expenses/summary
  ├── GET  /expenses/export (CSV or JSON)
  └── POST /expenses
```

---

## Quick Start

**1. Clone and install**
```bash
git clone https://github.com/SaifuddinTipu/receipt-ocr-api.git
cd receipt-ocr-api
pip install -r requirements.txt
```

**2. Configure environment**
```bash
cp .env.example .env
# Edit .env — fill in ANTHROPIC_API_KEY
```

**3. Start Postgres + Redis**
```bash
docker compose up -d
```

**4. Run migrations**
```bash
python -m alembic upgrade head
```

**5. Start the API server**
```bash
uvicorn app.main:app --reload
```

**6. Start the Celery worker** (separate terminal)
```bash
celery -A app.workers.tasks.celery_app worker --loglevel=info
```

Open **http://localhost:8000/docs** for Swagger UI.

---

## API Endpoints

### Auth
| Method | Path             | Auth | Description              |
|--------|------------------|------|--------------------------|
| POST   | /auth/register   | No   | Register new user        |
| POST   | /auth/login      | No   | Login (form data)        |
| POST   | /auth/refresh    | No   | Refresh access token     |
| GET    | /auth/me         | JWT  | Get current user         |

### Receipts
| Method | Path                       | Auth | Description                     |
|--------|----------------------------|------|---------------------------------|
| POST   | /receipts/upload           | JWT  | Upload receipt → async OCR      |
| GET    | /receipts                  | JWT  | List receipts (filter by status)|
| GET    | /receipts/{id}             | JWT  | Get receipt with line items     |
| GET    | /receipts/{id}/status      | JWT  | Poll processing status          |
| DELETE | /receipts/{id}             | JWT  | Delete receipt + file           |

### Expenses
| Method | Path                       | Auth | Description                        |
|--------|----------------------------|------|------------------------------------|
| POST   | /expenses                  | JWT  | Create expense                     |
| GET    | /expenses                  | JWT  | List (filter: category, month)     |
| GET    | /expenses/summary          | JWT  | Monthly totals by category         |
| GET    | /expenses/export           | JWT  | Export CSV or JSON                 |
| GET    | /expenses/{id}             | JWT  | Get single expense                 |
| PATCH  | /expenses/{id}             | JWT  | Update expense                     |
| DELETE | /expenses/{id}             | JWT  | Delete expense                     |

---

## Environment Variables

| Variable                   | Description                              | Default      |
|----------------------------|------------------------------------------|--------------|
| `DATABASE_URL`             | Async PostgreSQL URL                     | localhost    |
| `SYNC_DATABASE_URL`        | Sync PostgreSQL URL (Alembic + Celery)   | localhost    |
| `REDIS_URL`                | Redis connection URL                     | localhost    |
| `SECRET_KEY`               | JWT signing secret (32+ chars)           | —            |
| `ANTHROPIC_API_KEY`        | Claude API key from console.anthropic.com| —            |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token TTL                      | 30           |
| `REFRESH_TOKEN_EXPIRE_DAYS`| Refresh token TTL                        | 7            |
| `MAX_FILE_SIZE_MB`         | Upload size limit                        | 10           |
| `ALLOWED_EXTENSIONS`       | Comma-separated allowed file types       | jpg,jpeg,png,pdf |

---

## Running Tests

```bash
# All tests with coverage
pytest --cov=app --cov-report=term-missing

# Specific test file
pytest tests/test_auth.py -v
```

Tests use SQLite in-memory DB (no Postgres needed) and mock Celery tasks — no external services required.

---

## Receipt Processing Flow

1. `POST /receipts/upload` — file saved to `uploads/{user_id}/{uuid}.ext`, DB record created with `status=pending`
2. Celery task dispatched — receipt ID and file path queued to Redis
3. Worker picks up task, sets `status=processing`, calls Claude Vision API with base64-encoded image
4. Claude returns JSON: merchant name, date, line items, total amount, currency
5. DB updated with extracted data, line items saved, `status=completed`
6. Client polls `GET /receipts/{id}/status` or fetches full receipt with `GET /receipts/{id}`

---

## License

MIT
