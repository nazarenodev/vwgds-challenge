import importlib
import sys

import boto3
import pytest
from moto import mock_aws

@pytest.fixture
def handler_module(monkeypatch):
    """
    Import handler with mocked DynamoDB (the handler will create the table during the import)
    """
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRETE_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "eu-west-1")
    monkeypatch.setenv("TABLE_NAME", "greetings-test")

    with mock_aws():
        boto3.client("dynamodb").create_table(
            TableName="greetings-test",
            KeySchema=[{"AttributeName": "name", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "name", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        from src import hello_handler
        
        yield importlib.reload(hello_handler)
