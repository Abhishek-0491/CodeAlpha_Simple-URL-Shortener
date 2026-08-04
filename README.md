# Simple URL Shortener

Flask backend + SQLite database + a basic HTML/JS frontend.

## Setup

```bash
pip install -r requirements.txt
python app.py
```

The app runs at `http://localhost:5000`.

## How it works

- **Database**: SQLite file `shortener.db`, auto-created on first run with a single `urls` table (`short_code`, `original_url`, `created_at`, `clicks`).
- **Short code generation**: random 6-character alphanumeric code, checked for uniqueness before saving. Re-shortening the same URL returns the existing code instead of creating a duplicate.

## API

| Method | Route              | Description                                  |
|--------|---------------------|-----------------------------------------------|
| POST   | `/api/shorten`      | Body `{ "url": "https://..." }` → returns short code + short URL |
| GET    | `/<short_code>`     | Redirects (302) to the original long URL, increments click count |
| GET    | `/api/urls`         | Lists all shortened URLs (debug/admin view)  |
| GET    | `/`                 | Frontend to submit URLs and view recent short links |

### Example

```bash
curl -X POST http://localhost:5000/api/shorten \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/a/very/long/path"}'
# -> {"short_code": "aB3xY9", "short_url": "http://localhost:5000/aB3xY9", ...}

curl -i http://localhost:5000/aB3xY9
# -> HTTP/1.1 302 FOUND, Location: https://example.com/a/very/long/path
```

## Notes / possible extensions
- Add expiry dates for short links.
- Add per-user auth so users only see/manage their own links.
- Add rate limiting on `/api/shorten` to prevent abuse.
