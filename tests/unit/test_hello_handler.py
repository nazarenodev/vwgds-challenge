import json
import os

import boto3
from moto import mock_aws

from src import hello_handler


def _setup_table():
    boto3.client("dynamodb").create_table(
        TableName=os.environ["TABLE_NAME"],
        KeySchema=[{"AttributeName": "name", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "name", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )


def _post(body):
    return {"httpMethod": "POST", "body": json.dumps(body)}


def _table():
    return boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def _get_item(name):
    return _table().get_item(Key={"name": name}).get("Item")


def _count_items():
    return _table().scan()["Count"]


def test_post_saves_item_in_dynamodb():
    with mock_aws():
        _setup_table()
        resp = hello_handler.handler(_post({"name": "Ana", "message": "Olá"}), None)

        assert resp["statusCode"] == 200
        assert json.loads(resp["body"]) == {"saved": "Ana"}
        assert _get_item("Ana") == {"name": "Ana", "message": "Olá"}


def test_post_uses_default_message():
    with mock_aws():
        _setup_table()
        hello_handler.handler(_post({"name": "Bruno"}), None)

        assert _get_item("Bruno")["message"] == "Hello, world!"


def test_post_without_name_returns_400_and_saves_nothing():
    with mock_aws():
        _setup_table()
        resp = hello_handler.handler(_post({}), None)

        assert resp["statusCode"] == 400
        assert _count_items() == 0


def test_post_missing_body_returns_400_and_saves_nothing():
    with mock_aws():
        _setup_table()
        resp = hello_handler.handler({"httpMethod": "POST"}, None)

        assert resp["statusCode"] == 400
        assert _count_items() == 0


def test_post_invalid_json_returns_400():
    with mock_aws():
        _setup_table()
        resp = hello_handler.handler({"httpMethod": "POST", "body": "{nao-e-json"}, None)

        assert resp["statusCode"] == 400
        assert _count_items() == 0


def test_unsupported_method_returns_405():
    with mock_aws():
        _setup_table()
        resp = hello_handler.handler({"httpMethod": "GET"}, None)

        assert resp["statusCode"] == 405