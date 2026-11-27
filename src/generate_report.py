import os
from datetime import datetime, timezone

import boto3


def handler(event, context):
    table_name = os.environ["TABLE_NAME"]
    bucket_name = os.environ["BUCKET_NAME"]

    dynamodb = boto3.client("dynamodb")
    s3 = boto3.client("s3")

    total_items = 0
    response = dynamodb.scan(TableName=table_name, Select="COUNT")
    total_items += response.get("Count", 0)

    while "LastEvaluatedKey" in response:
        response = dynamodb.scan(
            TableName=table_name,
            Select="COUNT",
            ExclusiveStartKey=response["LastEvaluatedKey"],
        )
        total_items += response.get("Count", 0)

    date_stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    s3_key = f"reports/weekly-report-{date_stamp}.txt"
    report_body = f"Total items in {table_name} ({date_stamp}): {total_items}\n"

    s3.put_object(
        Bucket=bucket_name,
        Key=s3_key,
        Body=report_body.encode("utf-8"),
        ContentType="text/plain",
    )

    return {
        "status": "OK",
        "total_items": total_items,
        "s3_key": s3_key,
    }