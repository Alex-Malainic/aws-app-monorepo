from aws_cdk import (
    Stack,
    aws_ecs as ecs,
    aws_ec2 as ec2,
    aws_ecr as ecr,
    aws_ecs_patterns as ecs_patterns,
    aws_elasticloadbalancingv2 as elbv2,
    CfnOutput,
    Duration,
)
from constructs import Construct
from typing import Optional


class StreamlitStack(Stack):
    """
    Streamlit Stack creates a PUBLIC-facing Streamlit service.
    
    Security Features:
    - Public Application Load Balancer (internet-facing)
    - Fargate tasks in private subnets with no public IPs (traffic via ALB only)
    - Security group allows inbound only from public ALB
    - Security group allows outbound to FastAPI internal ALB
    - Environment variable points to internal FastAPI URL
    - This is the only publicly accessible service
    """

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        vpc: ec2.IVpc,
        cluster: ecs.ICluster,
        fastapi_url: str,
        fastapi_alb_sg: ec2.ISecurityGroup,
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
            container_image = ecs.ContainerImage.from_asset("../services/streamlit")

        # Create Fargate service with PUBLIC load balancer
        self.streamlit_service = ecs_patterns.ApplicationLoadBalancedFargateService(
            self,
            "StreamlitService",
            cluster=cluster,
            cpu=256,  # 0.25 vCPU
            memory_limit_mib=512,  # 512 MB
            desired_count=1,  # Number of tasks to run
            task_image_options=ecs_patterns.ApplicationLoadBalancedTaskImageOptions(
                image=container_image,
                container_port=8501,
                container_name="streamlit",
                # Pass FastAPI internal URL as environment variable
                environment={
                    "FASTAPI_URL": fastapi_url,
                },
            ),
            # PUBLIC load balancer - accessible from internet
            public_load_balancer=True,
            # Deploy tasks in private subnets (they connect via ALB, not directly)
            task_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
            ),
        )

        # Configure health check for the public ALB
        self.streamlit_service.target_group.configure_health_check(
            path="/_stcore/health",  # Streamlit's built-in health endpoint
            interval=Duration.seconds(30),
            timeout=Duration.seconds(5),
            healthy_threshold_count=2,
            unhealthy_threshold_count=3,
        )

        # Get Streamlit task security group
        streamlit_task_sg = self.streamlit_service.service.connections.security_groups[0]

        # CRITICAL SECURITY CONFIGURATION:
        # Allow Streamlit tasks to connect to FastAPI internal ALB
        # Using CfnSecurityGroupIngress (low-level construct) to avoid circular dependency
        # that would occur with add_ingress_rule() due to cross-stack security group modification
        ec2.CfnSecurityGroupIngress(
            self,
            "FastApiAlbIngressFromStreamlit",
            group_id=fastapi_alb_sg.security_group_id,
            source_security_group_id=streamlit_task_sg.security_group_id,
            ip_protocol="tcp",
            from_port=80,
            to_port=80,
            description="Allow Streamlit tasks to access FastAPI internal ALB",
        )

        # Output the public URL
        CfnOutput(
            self,
            "StreamlitPublicUrl",
            value=f"http://{self.streamlit_service.load_balancer.load_balancer_dns_name}",
            description="Streamlit Public URL (accessible from internet)",
        )

        # Output load balancer DNS name
        CfnOutput(
            self,
            "StreamlitLoadBalancerDns",
            value=self.streamlit_service.load_balancer.load_balancer_dns_name,
            description="Streamlit Load Balancer DNS Name",
        )
