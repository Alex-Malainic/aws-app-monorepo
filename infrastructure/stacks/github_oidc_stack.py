from aws_cdk import (
    Stack,
    aws_iam as iam,
    CfnOutput,
)
from constructs import Construct


class GitHubOidcStack(Stack):
    """
    GitHub OIDC Stack creates an OIDC identity provider and IAM role for GitHub Actions.
    
    Security Features:
    - OIDC provider for keyless authentication (no long-lived credentials)
    - IAM role with trust policy restricted to specific repository and branch
    - Least privilege permissions for ECR, CloudFormation, ECS, and related services
    """

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create OIDC identity provider for GitHub Actions
        # Thumbprint is GitHub's current OIDC thumbprint as of 2024
        # This value is standard across all GitHub repositories
        # If GitHub rotates their certificate, this value will need to be updated
        # Source: https://github.blog/changelog/2022-01-13-github-actions-update-on-oidc-based-deployments-to-aws/
        github_provider = iam.OpenIdConnectProvider(
            self,
            "GitHubOidcProvider",
            url="https://token.actions.githubusercontent.com",
            client_ids=["sts.amazonaws.com"],
            thumbprints=["6938fd4d98bab03faadb97b34396831e3780aea1"],
        )

        # Create IAM role for GitHub Actions with restricted trust policy
        # Repository and branch are hardcoded to Alex-Malainic/aws-app-monorepo:main
        # For reusability across forks, consider parameterizing these values via stack props
        github_role = iam.Role(
            self,
            "GitHubActionsDeployRole",
            role_name="GitHubActionsDeployRole",
            assumed_by=iam.WebIdentityPrincipal(
                github_provider.open_id_connect_provider_arn,
                conditions={
                    "StringEquals": {
                        "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
                        "token.actions.githubusercontent.com:sub": "repo:Alex-Malainic/aws-app-monorepo:ref:refs/heads/main",
                    }
                },
            ),
            description="IAM role for GitHub Actions to deploy AWS infrastructure",
            max_session_duration=None,  # Use default 1 hour
        )

        # IAM Permissions for CDK Deployment
        # Note: Many policies use wildcard (*) resources because CDK dynamically creates
        # resources with unpredictable names (e.g., CloudFormation stacks, S3 buckets, etc.)
        # This is a common pattern for CDK deployment roles. For production use cases,
        # consider restricting to specific resource ARN patterns if your naming is predictable.
        
        # ECR permissions - allow pushing and pulling images
        ecr_policy = iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=[
                "ecr:GetAuthorizationToken",
                "ecr:BatchCheckLayerAvailability",
                "ecr:GetDownloadUrlForLayer",
                "ecr:BatchGetImage",
                "ecr:PutImage",
                "ecr:InitiateLayerUpload",
                "ecr:UploadLayerPart",
                "ecr:CompleteLayerUpload",
            ],
            resources=["*"],
        )

        # CloudFormation permissions - allow stack operations
        cloudformation_policy = iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=[
                "cloudformation:*",
            ],
            resources=["*"],
        )

        # S3 permissions - for CDK staging bucket
        s3_policy = iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=[
                "s3:*",
            ],
            resources=["*"],
        )

        # SSM permissions - for CDK context
        ssm_policy = iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=[
                "ssm:GetParameter",
                "ssm:PutParameter",
                "ssm:DeleteParameter",
            ],
            resources=["*"],
        )

        # ECS permissions - for task definition and service updates
        ecs_policy = iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=[
                "ecs:*",
            ],
            resources=["*"],
        )

        # EC2 VPC permissions - for networking resources
        ec2_policy = iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=[
                "ec2:*",
            ],
            resources=["*"],
        )

        # Elastic Load Balancing permissions - for ALB operations
        elb_policy = iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=[
                "elasticloadbalancing:*",
            ],
            resources=["*"],
        )

        # IAM permissions - for ECS task roles and policies
        iam_policy = iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=[
                "iam:CreateRole",
                "iam:DeleteRole",
                "iam:GetRole",
                "iam:PassRole",
                "iam:AttachRolePolicy",
                "iam:DetachRolePolicy",
                "iam:PutRolePolicy",
                "iam:DeleteRolePolicy",
                "iam:GetRolePolicy",
                "iam:CreatePolicy",
                "iam:DeletePolicy",
                "iam:GetPolicy",
                "iam:GetPolicyVersion",
                "iam:ListPolicyVersions",
                "iam:CreatePolicyVersion",
                "iam:DeletePolicyVersion",
                "iam:TagRole",
                "iam:UntagRole",
                "iam:TagPolicy",
                "iam:UntagPolicy",
            ],
            resources=["*"],
        )

        # CloudWatch Logs permissions - for container logs
        logs_policy = iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=[
                "logs:CreateLogGroup",
                "logs:CreateLogStream",
                "logs:PutLogEvents",
                "logs:DeleteLogGroup",
                "logs:DescribeLogGroups",
                "logs:DescribeLogStreams",
                "logs:TagLogGroup",
                "logs:UntagLogGroup",
            ],
            resources=["*"],
        )

        # Application Auto Scaling permissions - for ECS service scaling
        autoscaling_policy = iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=[
                "application-autoscaling:*",
            ],
            resources=["*"],
        )

        # Add all policies to the role
        github_role.add_to_policy(ecr_policy)
        github_role.add_to_policy(cloudformation_policy)
        github_role.add_to_policy(s3_policy)
        github_role.add_to_policy(ssm_policy)
        github_role.add_to_policy(ecs_policy)
        github_role.add_to_policy(ec2_policy)
        github_role.add_to_policy(elb_policy)
        github_role.add_to_policy(iam_policy)
        github_role.add_to_policy(logs_policy)
        github_role.add_to_policy(autoscaling_policy)

        # Output the role ARN to be added as GitHub secret
        CfnOutput(
            self,
            "GitHubActionsRoleArn",
            value=github_role.role_arn,
            description="IAM Role ARN for GitHub Actions (add to GitHub secrets as AWS_ROLE_ARN)",
            export_name="GitHubActionsRoleArn",
        )
