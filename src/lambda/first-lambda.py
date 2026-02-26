import boto3
import json
import os
import csv
import io
import logging
from uuid import uuid4
from typing import List, Dict, Any

logger = logging.getLogger()
logger.setLevel(logging.INFO)

SQS_BATCH_SIZE = 10
REGION = os.environ.get("AWS_REGION", "us-east-1")

def get_boto3_client(service_name: str):
    localstack_host = os.environ.get("LOCALSTACK_HOSTNAME")
    if localstack_host:
        endpoint_url = f"http://{localstack_host}:4566"
        return boto3.client(service_name, endpoint_url=endpoint_url, region_name=REGION)
    return boto3.client(service_name, region_name=REGION)

sqs_client = get_boto3_client("sqs")
s3_client = get_boto3_client("s3")

def send_sqs_batch(queue_url: str, entries: List[Dict[str, Any]]) -> None:
    if not entries:
        return

    try:
        response = sqs_client.send_message_batch(
            QueueUrl=queue_url,
            Entries=entries
        )
        
        failed = response.get('Failed', [])
        if failed:
            logger.error(f"Failed to send {len(failed)} messages: {failed}")
        
        logger.info(f"Successfully sent batch of {len(entries) - len(failed)} messages.")
        
    except Exception as e:
        logger.error(f"Error sending message batch to SQS: {str(e)}")
        raise e

def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    queue_url = os.environ["SQS_QUEUE_URL"]
    
    try:
        for record in event.get('Records', []):
            bucket = record['s3']['bucket']['name']
            key = record['s3']['object']['key']
            
            logger.info(f"Processing file: {key} from bucket: {bucket}")

            response = s3_client.get_object(Bucket=bucket, Key=key)
            content = response['Body'].read().decode('utf-8')
            csv_reader = csv.DictReader(io.StringIO(content))
            
            message_batch = []
            
            for row in csv_reader:
                message_batch.append({
                    'Id': str(uuid4()),
                    'MessageBody': json.dumps({
                        "origin": key,
                        "data": row
                    })
                })

                if len(message_batch) == SQS_BATCH_SIZE:
                    send_sqs_batch(queue_url, message_batch)
                    message_batch = []

            if message_batch:
                send_sqs_batch(queue_url, message_batch)

        return {
            'statusCode': 200,
            'body': json.dumps('CSV processed and messages sent successfully.')
        }

    except Exception as e:
        logger.error(f"Process failed: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps(f'Error processing file: {str(e)}')
        }