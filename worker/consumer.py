import json
import os
import boto3
from botocore.exceptions import ClientError


def get_clients():
    endpoint_url = os.getenv("AWS_ENDPOINT_URL")
    region_name = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    kwargs = {"region_name": region_name}
    if endpoint_url:
        kwargs["endpoint_url"] = endpoint_url

    return (
        boto3.client("s3", **kwargs),
        boto3.client("sqs", **kwargs),
        boto3.resource("dynamodb", **kwargs),
    )


def process_message(message: dict, bucket: str, table_name: str, s3_client, ddb_resource) -> str:
    body = json.loads(message["Body"])
    order_key = body["s3_key"]

    obj = s3_client.get_object(Bucket=bucket, Key=order_key)
    order = json.loads(obj["Body"].read().decode("utf-8"))

    amount = float(order.get("amount_usd", 0))
    if amount <= 0:
        raise ValueError(f"Invalid order amount: {amount}")

    table = ddb_resource.Table(table_name)
    try:
        table.put_item(
            Item={
                "OrderId": order["order_id"],
                "AmountUsd": str(amount),
                "Status": "PROCESSED",
            },
            ConditionExpression="attribute_not_exists(OrderId)",
        )
        return "processed"
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return "duplicate_skipped"
        raise
