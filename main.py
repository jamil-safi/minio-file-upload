from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse
from starlette import status
from contextlib import asynccontextmanager
import uuid
from storage import s3_client, ensure_bucket, BUCKET_NAME


@asynccontextmanager
async def  lifespan(app: FastAPI):
    ensure_bucket()
    yield

app = FastAPI(lifespan=lifespan)



@app.post("/upload", status_code=status.HTTP_200_OK)
async def upload_file(file: UploadFile = File(...)):
    key = f"{uuid.uuid4()}_{file.filename}"
    s3_client.upload_fileobj(
        file.file, 
        BUCKET_NAME, 
        key
    )
    return {"key": key, "filename": file.filename}



@app.get("/download/{key}" , status_code=status.HTTP_200_OK)
async def download_file(key: str):
    try:
        obj = s3_client.get_object(
            Bucket = BUCKET_NAME, 
            Key = key
        )

    except s3_client.exceptions.NoSuchKey:
        raise HTTPException(status_code= 404, detail = "File not found")
    
    return StreamingResponse(
        obj["Body"].iter_chunks(),
        media_type = obj["ContentType"],
        headers = {"Content_Disposition": f"attachment; filename = {key}"}
    )


@app.get("/files", status_code=status.HTTP_200_OK)
async def list_files():
    response = s3_client.list_objects_v2(Bucket = BUCKET_NAME)
    return [obj["Key"] for obj in response.get("Contents", [])]



@app.delete("/files/{key}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_file(key: str):
    s3_client.delete_object(
        Bucket = BUCKET_NAME,
        Key = key
    )
    


@app.get("/presigned_url/{key}", status_code=status.HTTP_200_OK)
async def get_presigned_url(key: str):
    url = s3_client.generate_presigned_url(
        "get_object",
        Params = {
            "Bucket": BUCKET_NAME,
            "Key": key
        },
        ExpiresIn = 3600
    )
    return {"url": url}