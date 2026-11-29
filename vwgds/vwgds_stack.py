from aws_cdk import (
    CfnOutput,
    Duration,
    RemovalPolicy,
    Stack,
    TimeZone,
    aws_apigateway as apigw,
    aws_dynamodb as dynamodb,
    aws_lambda as _lambda,
    aws_s3 as s3,
    aws_scheduler as scheduler,
    aws_scheduler_targets as targets,
    aws_sqs as sqs,
)
from constructs import Construct

class VwgdsStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # DynamoDB with minimum provisioned capacity: The permanent free tier covers 25 provisioned RCU/WCU, but it does NOT cover on-demand mode.
        table = dynamodb.Table(
            self,
            "GreetingsTable",
            partition_key=dynamodb.Attribute(
                name="name", type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PROVISIONED,
            read_capacity=1,
            write_capacity=1,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # S3 Bucket
        report_bucket = s3.Bucket(
            self,
            "ReportBucket",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED,
            auto_delete_objects=True,
            enforce_ssl=True,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # Lambda 1
        hello_fn = _lambda.Function(
            self,
            "HelloFunction",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="hello_handler.handler",
            code=_lambda.Code.from_asset("src"),
            timeout=Duration.seconds(10),
            environment={"TABLE_NAME": table.table_name},
        )

        #lambda 2
        report_fn = _lambda.Function(
            self,
            "WeeklyReportFunction",
            runtime=_lambda.Runtime.PYTHON_3_12,
            handler="generate_report.handler",
            code=_lambda.Code.from_asset("src"),
            timeout=Duration.minutes(5),
            environment={
                "TABLE_NAME": table.table_name,
                "BUCKET_NAME": report_bucket.bucket_name,
            },
        )

        # Policies
        table.grant_write_data(hello_fn)
        table.grant_read_data(report_fn)
        report_bucket.grant_put(report_fn)

        # Dead-Letter Queue for failed schedule invocations
        dlq = sqs.Queue(
            self,
            "ReportSchedulerDlq",
            retention_period=Duration.days(14),
        )

        # EventBridge Scheduler (runs every Monday at 08:00 Europe/Lisbon)
        scheduler.Schedule(
            self,
            "WeeklyReportScheduler",
            description="Triggers weekly DynamoDB-to-S3 report generation",
            schedule=scheduler.ScheduleExpression.cron(
                minute="0",
                hour="8",
                week_day="MON",
                time_zone=TimeZone.EUROPE_LISBON,
            ),
            target=targets.LambdaInvoke(
                report_fn,
                dead_letter_queue=dlq,
                retry_attempts=2,
                max_event_age=Duration.hours(1),
            ),
        )

        # REST API Gateway with proxy integration: every request goes to Lambda
        # api = apigw.LambdaRestApi(self, "HelloApi", handler=fn, proxy=True)

        # REST API Gateway without a proxy: routes, methods, and validations declared in the CDK
        api = apigw.RestApi(self, "HelloApi")
        hello = api.root.add_resource("hello")
        integration = apigw.LambdaIntegration(hello_fn)

        # A single validator that checks both the body and query params 
        # (the API Gateway rejects invalid requests with a 400 status code before invoking the Lambda, so they incur no cost)
        validator = api.add_request_validator(
            "HelloValidator",
            validate_request_body=True,
            validate_request_parameters=True,
        )

        # POST /hello: the body needs to follow the schema (name mandatory)
        greeting_model = api.add_model(
            "GreetingModel",
            content_type="application/json",
            model_name="GreetingModel",
            schema=apigw.JsonSchema(
                schema=apigw.JsonSchemaVersion.DRAFT4,
                type=apigw.JsonSchemaType.OBJECT,
                required=["name"],
                properties={
                    "name": apigw.JsonSchema(
                        type=apigw.JsonSchemaType.STRING, min_length=1
                    ),
                    "message": apigw.JsonSchema(type=apigw.JsonSchemaType.STRING),
                },
            ),
        )

        hello.add_method(
            "POST",
            integration,
            request_models={"application/json": greeting_model},
            request_validator=validator
        )

        CfnOutput(self, "ApiUrl", value=api.url)
        CfnOutput(self, "TableName", value=table.table_name)
        CfnOutput(self, "ReportLamdaName", value=report_fn.function_name)
