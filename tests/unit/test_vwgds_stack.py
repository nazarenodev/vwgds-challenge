import aws_cdk as core
import pytest
from aws_cdk.assertions import Match, Template

from vwgds.vwgds_stack import VwgdsStack

@pytest.fixture(scope="module")
def template():
    app = core.App()
    return Template.from_stack(VwgdsStack(app, "TestStack"))

def test_table_is_provisioned_for_free_tier(template):
    template.has_resource_properties(
        "AWS::DynamoDB::Table",
        {
            "BillingMode": Match.absent(), # absent = PROVISIONED
            "ProvisionedThroughput": {"ReadCapacityUnits": 1, "WriteCapacityUnits": 1},
            "KeySchema": [{"AttributeName": "name", "KeyType": "HASH"}],
        },
    )

def test_lambda_runtime_add_env(template):
    template.has_resource_properties(
        "AWS::Lambda::Function",
        {
            "Runtime": "python3.12",
            "Handler": "hello_handler.handler",
            "Environment": {"Variables": {"TABLE_NAME": Match.any_value()}},
        },
    )

def test_lambda_policy_is_scoped_to_table_only(template):
    policies = template.find_resources("AWS::IAM::Policy")
    statements = [
        st
        for pol in policies.values()
        for st in pol["Properties"]["PolicyDocument"]["Statement"]
    ]
    assert statements, "waited at least one policy for the lambda"
    for st in statements:
        assert st["Effect"] == "Allow"
        assert st["Resource"] != "*"
        assert all(a.startswith("dynamodb:") for a in st["Action"])

def test_hello_resource_exists(template):
    template.has_resource_properties("AWS::ApiGateway::Resource", {"PathPart": "hello"})

def test_methods_with_validation(template):
    template.has_resource_properties(
        "AWS::ApiGateway::Method",
        {
            "HttpMethod": "POST",
            "RequestValidatorId": Match.any_value(),
        },
    )

def test_only_expected_methods_are_exposed(template):
    template.resource_count_is("AWS::ApiGateway::Method", 1)

def test_post_model_requires_name(template):
    template.has_resource_properties(
        "AWS::ApiGateway::Model",
        {
            "Schema": Match.object_like({"required": ["name"]})
        }
    )