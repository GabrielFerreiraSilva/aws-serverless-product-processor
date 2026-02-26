import os
import json
import boto3
from typing import Optional, Any
from decimal import Decimal
from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from botocore.exceptions import ClientError
from dotenv import load_dotenv

load_dotenv()

class Settings:
    AWS_ACCESS_KEY = os.getenv("AWS_ACCESS_KEY_ID")
    AWS_SECRET_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
    AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
    AWS_ENDPOINT_URL = os.getenv("AWS_ENDPOINT_URL")
    BUCKET_NAME = os.getenv("S3_BUCKET_NAME")
    TABLE_NAME = os.getenv("DYNAMODB_TABLE_NAME")

settings = Settings()

session_kwargs = {
    "aws_access_key_id": settings.AWS_ACCESS_KEY,
    "aws_secret_access_key": settings.AWS_SECRET_KEY,
    "region_name": settings.AWS_REGION,
    "endpoint_url": settings.AWS_ENDPOINT_URL
}

s3_client = boto3.client("s3", **session_kwargs)
dynamodb = boto3.resource("dynamodb", **session_kwargs)
table = dynamodb.Table(settings.TABLE_NAME)

def format_dynamo_data(obj: Any) -> Any:
    if isinstance(obj, list):
        return [format_dynamo_data(i) for i in obj]
    if isinstance(obj, dict):
        return {k: format_dynamo_data(v) for k, v in obj.items()}
    if isinstance(obj, Decimal):
        return float(obj) if obj % 1 > 0 else int(obj)
    return obj

app = FastAPI(
    title="Infrastructure Test API",
    description="API simples para validar conectividade com S3 e DynamoDB",
    version="1.0.0"
)

@app.get("/")
async def health_check():
    return {"status": "ok", "environment": "AWS/Localstack"}

@app.post("/upload-csv/", tags=["S3"])
async def upload_csv_to_s3(file: UploadFile = File(...)):
    if not file.filename.lower().endswith('.csv'):
        raise HTTPException(status_code=400, detail="O arquivo deve ser um CSV.")

    try:
        s3_client.upload_fileobj(
            file.file, 
            settings.BUCKET_NAME, 
            file.filename,
            ExtraArgs={"ContentType": "text/csv"}
        )
        return {"message": "Upload realizado", "filename": file.filename, "bucket": settings.BUCKET_NAME}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro no S3: {str(e)}")

@app.get("/items/", tags=["DynamoDB"])
async def list_items(
    limit: int = Query(10, le=100), 
    last_key: Optional[str] = Query(None, description="LastEvaluatedKey (JSON string) para paginação")
):
    try:
        scan_kwargs = {"Limit": limit}
        
        if last_key:
            try:
                scan_kwargs["ExclusiveStartKey"] = json.loads(last_key)
            except (json.JSONDecodeError, TypeError):
                raise HTTPException(status_code=400, detail="Token de paginação (last_key) inválido.")

        response = table.scan(**scan_kwargs)
        
        items = format_dynamo_data(response.get('Items', []))
        
        next_token = None
        if 'LastEvaluatedKey' in response:
            next_token = json.dumps(format_dynamo_data(response['LastEvaluatedKey']))

        return {
            "items": items,
            "next_token": next_token,
            "count": response.get('Count'),
            "table": settings.TABLE_NAME
        }

    except ClientError as e:
        raise HTTPException(status_code=500, detail=f"Erro no DynamoDB: {e.response['Error']['Message']}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro interno: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)