import boto3
import json
import os
import logging
from decimal import Decimal
from typing import Any, Dict, List

logger = logging.getLogger()
logger.setLevel(logging.INFO)

REGION = os.environ.get("AWS_REGION", "us-east-1")
TABLE_NAME = os.environ.get("TABLE_NAME")

def get_dynamodb_resource():
    localstack_host = os.environ.get("LOCALSTACK_HOSTNAME")
    if localstack_host:
        endpoint_url = f"http://{localstack_host}:4566"
        return boto3.resource("dynamodb", endpoint_url=endpoint_url, region_name=REGION)
    return boto3.resource("dynamodb", region_name=REGION)

dynamodb = get_dynamodb_resource()
table = dynamodb.Table(TABLE_NAME)

def transform_to_dynamo_item(message_body: Dict[str, Any]) -> Dict[str, Any]:
    data = message_body.get('data', {})
    origin = message_body.get('origin', 'unknown')

    return {
        'product_id': str(data.get('product_id')),
        'name': data.get('name'),
        'category': data.get('category'),
        'unit_price': Decimal(str(data.get('unit_price', 0))),
        'stock_quantity': int(data.get('stock_quantity', 0)),
        'supplier': data.get('supplier'),
        'source_file': origin
    }

def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    records: List[Dict[str, Any]] = event.get('Records', [])
    
    if not records:
        logger.info("No records found in the event.")
        return {'statusCode': 200, 'body': json.dumps('No records to process.')}

    try:
        with table.batch_writer() as batch:
            for record in records:
                try:
                    body = json.loads(record['body'])
                    
                    item = transform_to_dynamo_item(body)
                    
                    batch.put_item(Item=item)
                    logger.debug(f"Product {item['product_id']} added to batch.")
                    
                except (json.JSONDecodeError, KeyError, ValueError) as e:
                    logger.error(f"Error parsing individual record: {str(e)} | Record: {record}")
                    continue

        logger.info(f"Successfully processed {len(records)} records using batch_writer.")
        
        return {
            'statusCode': 200,
            'body': json.dumps('Batch processing completed successfully.')
        }

    except Exception as e:
        logger.error(f"Critical failure in batch processing: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps('Error processing batch.')
        }