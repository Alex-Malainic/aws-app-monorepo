from aws_cdk import (
    Stack,
    aws_ecs as ecs,
    aws_ec2 as ec2,
    CfnOutput,
)
from constructs import Construct


class EcsClusterStack(Stack):
    """
    ECS Cluster Stack creates a shared Fargate cluster for both services.
    
    This cluster will host both the FastAPI (internal) and Streamlit (public-facing) services.
    Using a single cluster is cost-effective and simplifies management.
    """

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        vpc: ec2.IVpc,
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create ECS cluster with container insights enabled for monitoring
        self.cluster = ecs.Cluster(
            self,
            "AppCluster",
            vpc=vpc,
            cluster_name="app-cluster",
            container_insights=True,  # Enable CloudWatch Container Insights
        )

        # Output cluster name and ARN
        CfnOutput(
            self,
            "ClusterName",
            value=self.cluster.cluster_name,
            description="ECS Cluster Name",
        )

        CfnOutput(
            self,
            "ClusterArn",
            value=self.cluster.cluster_arn,
            description="ECS Cluster ARN",
        )
