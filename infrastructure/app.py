#!/usr/bin/env python3
import os
import aws_cdk as cdk
from stacks.github_oidc_stack import GitHubOidcStack
from stacks.vpc_stack import VpcStack
from stacks.ecs_cluster_stack import EcsClusterStack
from stacks.fastapi_stack import FastApiStack
from stacks.streamlit_stack import StreamlitStack

app = cdk.App()

env = cdk.Environment(
    account=os.getenv('CDK_DEFAULT_ACCOUNT'),
    region=os.getenv('CDK_DEFAULT_REGION', 'us-east-1')
)

# OIDC stack for GitHub Actions authentication
github_oidc_stack = GitHubOidcStack(app, "GitHubOidcStack", env=env)

# Existing stacks - NO CHANGES NEEDED
vpc_stack = VpcStack(app, "VpcStack", env=env)
cluster_stack = EcsClusterStack(app, "EcsClusterStack", vpc=vpc_stack.vpc, env=env)
fastapi_stack = FastApiStack(
    app, "FastApiStack",
    vpc=vpc_stack.vpc,
    cluster=cluster_stack.cluster,
    env=env
)
streamlit_stack = StreamlitStack(
    app, "StreamlitStack",
    vpc=vpc_stack.vpc,
    cluster=cluster_stack.cluster,
    fastapi_url=f"http://{fastapi_stack.fastapi_service.load_balancer.load_balancer_dns_name}",
    fastapi_alb_sg=fastapi_stack.alb_security_group,
    env=env
)

app.synth()
