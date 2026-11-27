import os
from datetime import datetime, timezone

import boto3
from moto import mock_aws

from src import generate_report


def _setup_aws_resources():
    boto3.client("dynamodb").create_table(
        TableName=os.environ["TABLE_NAME"],
        KeySchema=[{"AttributeName": "name", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "name", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )
    boto3.client("s3").create_bucket(
        Bucket=os.environ["BUCKET_NAME"],
        CreateBucketConfiguration={"LocationConstraint": "eu-west-1"},
    )


def test_report_with_empty_table_writes_zero_count_to_s3():
    with mock_aws():
        _setup_aws_resources()
        result = generate_report.handler({}, None)

        date_stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        expected_key = f"reports/weekly-report-{date_stamp}.txt"

        assert result["status"] == "OK"
        assert result["total_items"] == 0
        assert result["s3_key"] == expected_key

        obj = boto3.client("s3").get_object(
            Bucket=os.environ["BUCKET_NAME"],
            Key=expected_key,
        )
        body = obj["Body"].read().decode("utf-8")
        assert f"({date_stamp}): 0" in body


def test_report_counts_existing_items_in_dynamodb():
    with mock_aws():
        _setup_aws_resources()
        table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
        table.put_item(Item={"name": "Ana", "message": "Hi"})
        table.put_item(Item={"name": "Bruno", "message": "Hey"})

        result = generate_report.handler({}, None)

        assert result["status"] == "OK"
        assert result["total_items"] == 2

        obj = boto3.client("s3").get_object(
            Bucket=os.environ["BUCKET_NAME"],
            Key=result["s3_key"],
        )
        body = obj["Body"].read().decode("utf-8")
        assert ": 2" in body