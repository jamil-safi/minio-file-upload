# FastAPI + MinIO File Storage Service

A simple FastAPI backend that uses [MinIO](https://min.io/) (an S3-compatible object storage server) for file upload, download, listing, deletion, and presigned URL generation.

---

## 📦 Project Structure

```
project/
├── main.py         # FastAPI app and routes
├── storage.py       # MinIO/S3 client setup and bucket helper
├── requirements.txt  # Python dependencies
└── README.md         # This file
```

---

## 🧠 How It Works

Web servers shouldn't store uploaded files on their own local disk in production — it doesn't scale across multiple servers, has no redundancy, and is hard to back up. Instead, files are offloaded to **MinIO**, an object storage server that speaks the same API as AWS S3.

Because MinIO mimics the S3 API, the official AWS SDK (`boto3`) can talk to it directly — you just point it at MinIO's address instead of Amazon's, and everything else (uploads, downloads, presigned URLs) works the same way it would with real S3.

---

## ⚙️ Requirements

```txt
fastapi
uvicorn
boto3
python-multipart
```

**Option 1**: Install with **requirements.txt**:

```bash
pip install -r requirements.txt
```

**Option 2**: Install dependencies directly:

```bash
pip install fastapi uvicorn boto3 python-multipart
```

---

## 🐳 Running MinIO

### Option 1: Docker CLI

```bash
docker run -d \
  --name minio \
  -p 9000:9000 \
  -p 9001:9001 \
  -e "MINIO_ROOT_USER=minioadmin" \
  -e "MINIO_ROOT_PASSWORD=minioadmin123" \
  -v minio_data:/data \
  quay.io/minio/minio server /data --console-address ":9001"
```

- Port **9000** → S3 API endpoint (what `boto3` talks to)
- Port **9001** → Web console UI (login with the root user/password above)

### Option 2: Docker Compose

```yaml
services:
  minio:
    image: quay.io/minio/minio
    ports:
      - "9000:9000"
      - "9001:9001"
    environment:
      MINIO_ROOT_USER: minioadmin
      MINIO_ROOT_PASSWORD: minioadmin123
    volumes:
      - minio_data:/data
    command: server /data --console-address ":9001"

volumes:
  minio_data:
```

Run with:

```bash
docker compose up -d
```

---

## 🗂️ `storage.py` — MinIO Client Setup

Sets up a `boto3` S3 client pointed at MinIO instead of real AWS, and a helper to ensure the bucket exists.

**Key points:**
- `endpoint_url` redirects `boto3` from real AWS to your local MinIO instance.
- `signature_version="s3v4"` is required by MinIO for request signing.
- `region_name` is a required dummy value — MinIO doesn't use AWS regions.
- `ensure_bucket()` is idempotent: it checks if the bucket exists (`head_bucket`) and creates it only if missing.


---

## 🚀 `main.py` — FastAPI Application

Defines the app and its routes for uploading, downloading, listing, deleting, and generating presigned URLs for files.

**Key points:**
- Uses a `lifespan` context manager (`ensure_bucket()` runs once on startup) instead of the deprecated `@app.on_event("startup")`.
- `/upload` generates a UUID-prefixed key and streams the file to MinIO via `upload_fileobj` (no full-file memory load).
- `/download/{key}` streams the file back via `StreamingResponse` + `iter_chunks()`, and returns a 404 if the key doesn't exist (`NoSuchKey`).
- `/files` lists all object keys in the bucket; `.get("Contents", [])` guards against an empty bucket.
- `/files/{key}` (`DELETE`) removes an object — note that S3/MinIO deletes are idempotent and won't error on a missing key.
- `/presigned-url/{key}` returns a signed, time-limited (1 hour) URL so clients can fetch the object directly from MinIO without going through the server or exposing real credentials.

---

## 🔌 API Reference

| Method   | Endpoint               | Description                                                        |
|----------|-------------------------|----------------------------------------------------------------------|
| `POST`   | `/upload`               | Upload a file. Returns a generated `key` and original `filename`.    |
| `GET`    | `/download/{key}`       | Stream a file's contents back through the server as an attachment.   |
| `GET`    | `/files`                | List all object keys currently stored in the bucket.                 |
| `DELETE` | `/files/{key}`          | Delete an object by key.                                              |
| `GET`    | `/presigned-url/{key}`  | Get a temporary (1 hour) direct URL to fetch the object from MinIO.  |


---

## 💡 Design Notes

- **UUID-prefixed keys** (`f"{uuid.uuid4()}_{file.filename}"`) prevent filename collisions between different uploads while keeping the original name for readability.
- **Streaming uploads/downloads** (`upload_fileobj`, `StreamingResponse` + `iter_chunks()`) avoid loading entire files into server memory — important for large files.
- **Presigned URLs** let clients upload/download directly to/from MinIO, bypassing your FastAPI server entirely for the actual file transfer — better for performance and scalability, while keeping your real credentials private (the URL is signed, scoped to one object, and time-limited).
- **`lifespan` context manager** replaces the deprecated `@app.on_event("startup")`/`("shutdown")` decorators, running `ensure_bucket()` once when the app starts.

---

## ▶️ Running the App

```bash
uvicorn main:app --reload
```

Visit interactive API docs at: [http://localhost:8000/docs](http://localhost:8000/docs)

---

