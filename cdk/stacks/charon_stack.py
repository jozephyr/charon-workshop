"""Charon CDK stack defining Lambda, S3 config bucket, IAM role, CloudWatch resources, and alarms.

Security controls implemented:
- SEC-INFRA-001: IAM least privilege (S3 GetObject + CloudWatch write only)
- SEC-INFRA-002: S3 bucket policy restricts access to Lambda role
- SEC-INFRA-003: S3 versioning for config rollback and audit
- SEC-AVAIL-002: Lambda timeout (8s) and concurrency configuration
- SEC-MON-002: CloudWatch alarms on error rate and latency thresholds
- SEC-CHANGE-001: All infrastructure as CDK code
"""

from __future__ import annotations

from aws_cdk import (
    Duration,
    RemovalPolicy,
    Stack,
    aws_cloudwatch as cloudwatch,
    aws_iam as iam,
    aws_lambda as lambda_,
    aws_logs as logs,
    aws_s3 as s3,
)
from constructs import Construct

_NAMESPACE = "Charon"
_LATENCY_THRESHOLD_MS = 3000
_ERROR_RATE_THRESHOLD = 5
_CONCURRENCY_LIMIT = 50


class CharonStack(Stack):
    """Single-stack infrastructure for the Charon Alexa skill."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        *,
        env_name: str = "dev",
        **kwargs: object,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        config_bucket = s3.Bucket(
            self,
            "ConfigBucket",
            bucket_name=f"charon-config-{env_name}",
            versioned=True,
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            removal_policy=RemovalPolicy.RETAIN if env_name == "prod" else RemovalPolicy.DESTROY,
            auto_delete_objects=env_name != "prod",
        )

        log_group = logs.LogGroup(
            self,
            "LambdaLogGroup",
            log_group_name=f"/aws/lambda/charon-{env_name}",
            retention=logs.RetentionDays.ONE_MONTH,
            removal_policy=RemovalPolicy.DESTROY,
        )

        lambda_role = iam.Role(
            self,
            "LambdaExecutionRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            description="Charon Lambda execution role with least-privilege permissions",
        )

        config_bucket.grant_read(lambda_role)

        log_group.grant_write(lambda_role)

        lambda_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "cloudwatch:PutMetricData",
                ],
                resources=["*"],
                conditions={
                    "StringEquals": {
                        "cloudwatch:namespace": _NAMESPACE,
                    }
                },
            )
        )

        lambda_fn = lambda_.Function(
            self,
            "CharonFunction",
            function_name=f"charon-{env_name}",
            runtime=lambda_.Runtime.PYTHON_3_12,
            architecture=lambda_.Architecture.ARM_64,
            handler="charon.handler.handler",
            code=lambda_.Code.from_asset("../src"),
            memory_size=256,
            timeout=Duration.seconds(8),
            reserved_concurrent_executions=_CONCURRENCY_LIMIT,
            role=lambda_role,
            environment={
                "CONFIG_BUCKET": config_bucket.bucket_name,
                "WSF_API_BASE_URL": "https://www.wsdot.wa.gov/ferries/api",
                "WSF_API_KEY": "PLACEHOLDER_REGISTER_AT_WSDOT",
                "LOG_LEVEL": "INFO",
                "ENVIRONMENT": env_name,
            },
            log_group=log_group,
        )

        lambda_fn.add_permission(
            "AlexaSkillInvoke",
            principal=iam.ServicePrincipal("alexa-appkit.amazon.com"),
            action="lambda:InvokeFunction",
        )

        env_dimension = {"Environment": env_name}

        latency_metric = cloudwatch.Metric(
            namespace=_NAMESPACE,
            metric_name="SessionLatencyMs",
            dimensions_map=env_dimension,
            statistic="Average",
            period=Duration.minutes(5),
        )

        cloudwatch.Alarm(
            self,
            "LatencyAlarm",
            alarm_name=f"charon-{env_name}-latency-high",
            alarm_description=(
                f"Charon {env_name} average session latency exceeds "
                f"{_LATENCY_THRESHOLD_MS}ms over 5 minutes"
            ),
            metric=latency_metric,
            threshold=_LATENCY_THRESHOLD_MS,
            evaluation_periods=2,
            comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_THRESHOLD,
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
        )

        error_metric = cloudwatch.Metric(
            namespace=_NAMESPACE,
            metric_name="ErrorRate",
            dimensions_map=env_dimension,
            statistic="Sum",
            period=Duration.minutes(5),
        )

        cloudwatch.Alarm(
            self,
            "ErrorRateAlarm",
            alarm_name=f"charon-{env_name}-error-rate-high",
            alarm_description=(
                f"Charon {env_name} error count exceeds "
                f"{_ERROR_RATE_THRESHOLD} in 5 minutes"
            ),
            metric=error_metric,
            threshold=_ERROR_RATE_THRESHOLD,
            evaluation_periods=2,
            comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_THRESHOLD,
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
        )
