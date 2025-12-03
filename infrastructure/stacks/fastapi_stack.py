from aws_cdk import (
    Stack,
    aws_ecs as ecs,
    aws_ec2 as ec2,
    aws_ecr as ecr,
    aws_ecs_patterns as ecs_patterns,
    CfnOutput,
    Duration,
)
from constructs import Construct
from typing import Optional


class FastApiStack(Stack):
    """
    FastAPI Stack creates an INTERNAL-only FastAPI service.
    
    Security Features:
    - Internal Application Load Balancer (NOT internet-facing)
    - Fargate tasks in private subnets with no public IPs
    - Security group allows traffic only from Streamlit tasks
    - Health checks ensure service availability
    - This service is NOT accessible from the internet
    """

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        vpc: ec2.IVpc,
        cluster: ecs.ICluster,
        ecr_repository: Optional[ecr.IRepository] = None,
        image_tag: str = "latest",
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Determine container image source
        # If ECR repository is provided, use it; otherwise build from local assets (for initial setup)
        if ecr_repository:
            container_image = ecs.ContainerImage.from_ecr_repository(
                repository=ecr_repository,
                tag=image_tag
            )
        else:
            container_image = ecs.ContainerImage.from_asset("../services/fastapi")

        # Create Fargate service with INTERNAL load balancer
        # This is the key security feature - the ALB is not internet-facing
        self.fastapi_service = ecs_patterns.ApplicationLoadBalancedFargateService(
            self,
            "FastApiService",
            cluster=cluster,
            cpu=256,  # 0.25 vCPU
            memory_limit_mib=512,  # 512 MB
            desired_count=1,  # Number of tasks to run
            task_image_options=ecs_patterns.ApplicationLoadBalancedTaskImageOptions(
                image=container_image,
                container_port=8000,
                container_name="fastapi",
            ),
            # CRITICAL: Internal load balancer - not accessible from internet
            public_load_balancer=False,
            # Deploy tasks in private subnets
            task_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
            ),
        )

        # Configure health check for the internal ALB
        self.fastapi_service.target_group.configure_health_check(
            path="/health",
            interval=Duration.seconds(30),
            timeout=Duration.seconds(5),
            healthy_threshold_count=2,
            unhealthy_threshold_count=3,
        )

        # Store security group for later reference (Streamlit will need to access this)
        self.service_security_group = self.fastapi_service.service.connections.security_groups[0]
        
        # Store ALB security group (Streamlit tasks will connect to this)
        self.alb_security_group = self.fastapi_service.load_balancer.connections.security_groups[0]

        # Output the internal ALB DNS name (only accessible within VPC)
        CfnOutput(
            self,
            "FastApiInternalUrl",
            value=f"http://{self.fastapi_service.load_balancer.load_balancer_dns_name}",
            description="FastAPI Internal URL (NOT publicly accessible)",
            export_name="FastApiInternalUrl",
        )

        # Output security group ID for cross-stack reference
        CfnOutput(
            self,
            "FastApiAlbSecurityGroupId",
            value=self.alb_security_group.security_group_id,
            description="FastAPI Internal ALB Security Group ID",
            export_name="FastApiAlbSecurityGroupId",
        )

        CfnOutput(
            self,
            "FastApiServiceSecurityGroupId",
            value=self.service_security_group.security_group_id,
            description="FastAPI Service Security Group ID",
            export_name="FastApiServiceSecurityGroupId",
        )
