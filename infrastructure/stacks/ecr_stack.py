from aws_cdk import (
    Stack,
    aws_ecr as ecr,
    RemovalPolicy,
    CfnOutput,
)
from constructs import Construct


class EcrStack(Stack):
    """
    ECR Stack creates Docker image repositories for FastAPI and Streamlit services.
    
    Features:
    - Image scanning on push for security
    - Lifecycle policy to keep only last 10 images (cost optimization)
    - RETAIN removal policy (don't delete images on stack deletion)
    - AES-256 encryption at rest
    """

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create ECR repository for FastAPI images
        self.fastapi_repo = ecr.Repository(
            self,
            "FastApiRepository",
            repository_name="aws-app-monorepo/fastapi",
            image_scan_on_push=True,
            encryption=ecr.RepositoryEncryption.AES_256,
            removal_policy=RemovalPolicy.RETAIN,
            lifecycle_rules=[
                ecr.LifecycleRule(
                    description="Keep only last 10 images",
                    max_image_count=10,
                )
            ],
        )

        # Create ECR repository for Streamlit images
        self.streamlit_repo = ecr.Repository(
            self,
            "StreamlitRepository",
            repository_name="aws-app-monorepo/streamlit",
            image_scan_on_push=True,
            encryption=ecr.RepositoryEncryption.AES_256,
            removal_policy=RemovalPolicy.RETAIN,
            lifecycle_rules=[
                ecr.LifecycleRule(
                    description="Keep only last 10 images",
                    max_image_count=10,
                )
            ],
        )

        # Output FastAPI repository details
        CfnOutput(
            self,
            "FastApiRepositoryUri",
            value=self.fastapi_repo.repository_uri,
            description="FastAPI ECR Repository URI",
            export_name="FastApiRepositoryUri",
        )

        CfnOutput(
            self,
            "FastApiRepositoryName",
            value=self.fastapi_repo.repository_name,
            description="FastAPI ECR Repository Name",
            export_name="FastApiRepositoryName",
        )

        # Output Streamlit repository details
        CfnOutput(
            self,
            "StreamlitRepositoryUri",
            value=self.streamlit_repo.repository_uri,
            description="Streamlit ECR Repository URI",
            export_name="StreamlitRepositoryUri",
        )

        CfnOutput(
            self,
            "StreamlitRepositoryName",
            value=self.streamlit_repo.repository_name,
            description="Streamlit ECR Repository Name",
            export_name="StreamlitRepositoryName",
        )
