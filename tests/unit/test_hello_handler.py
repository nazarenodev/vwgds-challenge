import json

import boto3


def _post(body):
    return {"httpMethod": "POST", "body": json.dumps(body)}


def _get_item(name):
    table = boto3.resource("dynamodb").Table("greetings-test")
    return table.get_item(Key={"name": name}).get("Item")


def _count_items():
    table = boto3.resource("dynamodb").Table("greetings-test")
    return table.scan()["Count"]


def test_post_saves_item_in_dynamodb(handler_module):
    resp = handler_module.handler(_post({"name": "Ana", "message": "Olá"}), None)

    assert resp["statusCode"] == 200
    assert json.loads(resp["body"]) == {"saved": "Ana"}
    assert _get_item("Ana") == {"name": "Ana", "message": "Olá"}


def test_post_uses_default_message(handler_module):
    handler_module.handler(_post({"name": "Bruno"}), None)

    assert _get_item("Bruno")["message"] == "Hello, world!"


def test_post_without_name_returns_400_and_saves_nothing(handler_module):
    resp = handler_module.handler(_post({}), None)

    assert resp["statusCode"] == 400
    assert _count_items() == 0


def test_post_invalid_json_returns_400(handler_module):
    resp = handler_module.handler({"httpMethod": "POST", "body": "{nao-e-json"}, None)

    assert resp["statusCode"] == 400
    assert _count_items() == 0


def test_unsupported_method_returns_405(handler_module):
    resp = handler_module.handler({"httpMethod": "GET"}, None)

    assert resp["statusCode"] == 405