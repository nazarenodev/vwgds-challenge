import json
import os

import boto3

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])

def _response(status: int, body: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }

def handler(event, context):
    method = event.get("httpMethod")

    if method == "POST":
        try:
            payload = json.loads(event.get("body") or {})
        except json.JSONDecodeError:
            return _response(400, {"error": "Invalid JSON"})

        name = payload.get("name")
        if not name:
            return _response(400, {"error": "Mandatory field: name"})

        table.put_item(
            Item={"name": name, "message": payload.get("message", "Hello, world!")}
        )

        return _response(200, {"saved": name})

    return _response(405, {"error": "método não suportado"})