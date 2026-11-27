import json
import os

import boto3


def _get_table():
    return boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def _response(status: int, body: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def handler(event, context):
    method = event.get("httpMethod")

    if method == "POST":
        raw_body = event.get("body")
        if raw_body is None:
            return _response(400, {"error": "Mandatory field: name"})

        try:
            payload = json.loads(raw_body) if isinstance(raw_body, str) else raw_body
        except json.JSONDecodeError:
            return _response(400, {"error": "Invalid JSON"})

        if not isinstance(payload, dict):
            return _response(400, {"error": "Invalid JSON body"})

        name = payload.get("name")
        if not isinstance(name, str) or not name.strip():
            return _response(400, {"error": "Mandatory field: name"})

        clean_name = name.strip()
        _get_table().put_item(
            Item={
                "name": clean_name,
                "message": payload.get("message", "Hello, world!"),
            }
        )

        return _response(200, {"saved": clean_name})

    return _response(405, {"error": "Method not allowed"})