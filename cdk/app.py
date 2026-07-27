#!/usr/bin/env python3
"""CDK application entry point for the Charon infrastructure stack."""

from __future__ import annotations

import os

import aws_cdk as cdk

from stacks.charon_stack import CharonStack

app = cdk.App()

env_name = app.node.try_get_context("env") or os.environ.get("CHARON_ENV", "dev")

CharonStack(
    app,
    f"CharonStack-{env_name}",
    env_name=env_name,
    env=cdk.Environment(
        account=os.environ.get("CDK_DEFAULT_ACCOUNT"),
        region=os.environ.get("CDK_DEFAULT_REGION", "us-west-2"),
    ),
)

app.synth()
