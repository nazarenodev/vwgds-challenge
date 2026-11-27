import aws_cdk as core
import pytest
from aws_cdk.assertions import Match, Template

from vwgds.vwgds_stack import VwgdsStack


@pytest.fixture(scope="module")
def template():
    app = core.App()
    return Template.from_stack(VwgdsStack(app, "TestStack"))


def test_table_is_provisioned_for_free_tier(template):
    # CDK omits BillingMode when PROVISIONED is used
    template.has_resource_properties(
        "AWS::DynamoDB::Table",
        {
            "BillingMode": Match.absent(),
            "ProvisionedThroughput": {"ReadCapacityUnits": 1, "WriteCapacityUnits": 1},
            "KeySchema": [{"AttributeName": "name", "KeyType": "HASH"}],
        },
    )


def test_ingestion_lambda_configuration(template):
    template.has_resource_properties(
        "AWS::Lambda::Function",
        {
            "Runtime": "python3.12",
            "Handler": "hello_handler.handler",
            "Environment": {"Variables": {"TABLE_NAME": Match.any_value()}},
        },
    )


def test_weekly_report_lambda_configuration(template):
    template.has_resource_properties(
        "AWS::Lambda::Function",
        {
            "Runtime": "python3.12",
            "Handler": "generate_report.handler",
            "Environment": {
                "Variables": {
                    "TABLE_NAME": Match.any_value(),
                    "BUCKET_NAME": Match.any_value(),
                }
            },
        },
    )


def test_hello_endpoint_has_request_validation(template):
    template.has_resource_properties("AWS::ApiGateway::Resource", {"PathPart": "hello"})
    template.has_resource_properties(
        "AWS::ApiGateway::Method",
        {
            "HttpMethod": "POST",
            "RequestValidatorId": Match.any_value(),
        },
    )
    template.has_resource_properties(
        "AWS::ApiGateway::Model",
        {
            "Schema": Match.object_like({"required": ["name"]}),
        },
    )


def test_weekly_report_resources_exist(template):
    template.resource_count_is("AWS::S3::Bucket", 1)
    template.resource_count_is("AWS::SQS::Queue", 1)
    template.resource_count_is("AWS::Scheduler::Schedule", 1)