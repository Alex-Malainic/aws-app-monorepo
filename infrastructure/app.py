#!/usr/bin/env python3
import os
import aws_cdk as cdk
from stacks.vpc_stack import VpcStack
from stacks.ecs_cluster_stack import EcsClusterStack
from stacks.fastapi_stack import FastApiStack
from stacks.streamlit_stack import StreamlitStack
from stacks.ecr_stack import EcrStack
from stacks.github_oidc_stack import GitHubOidcStack


app = cdk.App()

# Get environment from AWS CLI configuration or environment variables
env = cdk.Environment(
    account=os.getenv("CDK_DEFAULT_ACCOUNT"),
    region=os.getenv("CDK_DEFAULT_REGION")
)

# Get image tag from context (passed from GitHub Actions) or default to "latest"
image_tag = app.node.try_get_context("imageTag") or "latest"

# 1. Create OIDC and ECR stacks (deploy first, manually, before GitHub Actions can run)
github_oidc_stack = GitHubOidcStack(
    app,
    "GitHubOidcStack",
    env=env,
    description="GitHub OIDC provider and IAM role for GitHub Actions deployment"
)

ecr_stack = EcrStack(
    app,
    "EcrStack",
    env=env,
    description="ECR repositories for FastAPI and Streamlit Docker images"
)

# 2. Create VPC Stack (network foundation)
vpc_stack = VpcStack(
    app,
    "VpcStack",
    env=env,
    description="VPC with public and private subnets for secure ECS deployment"
)

# 3. Create ECS Cluster Stack (shared compute cluster)
cluster_stack = EcsClusterStack(
    app,
    "EcsClusterStack",
    vpc=vpc_stack.vpc,
    env=env,
    description="Shared ECS Fargate cluster for FastAPI and Streamlit services"
)
cluster_stack.add_dependency(vpc_stack)

# 4. Create FastAPI Stack (internal service)
# This creates an INTERNAL ALB that is NOT accessible from the internet
fastapi_stack = FastApiStack(
    app,
    "FastApiStack",
    vpc=vpc_stack.vpc,
    cluster=cluster_stack.cluster,
    ecr_repository=ecr_stack.fastapi_repo,
    image_tag=image_tag,
    env=env,
    description="FastAPI backend service with internal ALB (not publicly accessible)"
)
fastapi_stack.add_dependency(cluster_stack)
fastapi_stack.add_dependency(ecr_stack)

# 5. Create Streamlit Stack (public-facing service)
# This creates a PUBLIC ALB and configures security groups to allow communication with FastAPI
streamlit_stack = StreamlitStack(
    app,
    "StreamlitStack",
    vpc=vpc_stack.vpc,
    cluster=cluster_stack.cluster,
    fastapi_url=f"http://{fastapi_stack.fastapi_service.load_balancer.load_balancer_dns_name}",
    fastapi_alb_sg=fastapi_stack.alb_security_group,
    ecr_repository=ecr_stack.streamlit_repo,
    image_tag=image_tag,
    env=env,
    description="Streamlit frontend service with public ALB (internet-accessible)"
)
# Note: Stack dependencies are implicit through parameter passing (fastapi_url, fastapi_alb_sg)
streamlit_stack.add_dependency(ecr_stack)

app.synth()
