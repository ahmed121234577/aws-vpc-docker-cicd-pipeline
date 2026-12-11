import json
import os
import boto3
import pytest
from worker.consumer import process_message


@pytest.fixture
def aws_env():
    endpoint = os.getenv("AWS_ENDPOINT_URL", "http://127.0.0.1:9297")
    region = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    os.environ.setdefault("AWS_ACCESS_KEY_ID", "test")
    os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "test")

    s3 = boto3.client("s3", region_name=region, endpoint_url=endpoint)
    ddb = boto3.resource("dynamodb", region_name=region, endpoint_url=endpoint)

    bucket = "ci-order-raw-orders"
    table_name = "CIOrders"

    s3.create_bucket(Bucket=bucket)
    ddb.create_table(
        TableName=table_name,
        KeySchema=[{"AttributeName": "OrderId", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "OrderId", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )
    return s3, ddb, bucket, table_name


def test_idempotent_order_processing(aws_env):
    s3, ddb, bucket, table_name = aws_env
    key = "orders/ord-101.json"
    s3.put_object(
        Bucket=bucket,
        Key=key,
        Body=json.dumps({"order_id": "ord-101", "amount_usd": 49.99}).encode("utf-8"),
    )
    msg = {"Body": json.dumps({"s3_key": key})}

    first = process_message(msg, bucket, table_name, s3, ddb)
    second = process_message(msg, bucket, table_name, s3, ddb)

    assert first == "processed"
    assert second == "duplicate_skipped"


def test_rejects_non_positive_amount(aws_env):
    s3, ddb, bucket, table_name = aws_env
    key = "orders/ord-bad.json"
    s3.put_object(
        Bucket=bucket,
        Key=key,
        Body=json.dumps({"order_id": "ord-bad", "amount_usd": -5}).encode("utf-8"),
    )
    msg = {"Body": json.dumps({"s3_key": key})}

    with pytest.raises(ValueError):
        process_message(msg, bucket, table_name, s3, ddb)
