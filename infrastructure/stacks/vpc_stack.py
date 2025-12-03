from aws_cdk import (
    Stack,
    aws_ec2 as ec2,
    CfnOutput,
)
from constructs import Construct


class VpcStack(Stack):
    """
    VPC Stack creates the network foundation for the application.
    
    Security Features:
    - Public subnets for load balancers (internet-facing)
    - Private subnets for ECS tasks (no direct internet access)
    - NAT Gateway for outbound internet access from private subnets
    - Isolated network architecture following AWS best practices
    """

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create VPC with public and private subnets across 2 AZs
        # Private subnets will have NAT Gateway for outbound internet access
        self.vpc = ec2.Vpc(
            self,
            "AppVpc",
            ip_addresses=ec2.IpAddresses.cidr("10.0.0.0/16"),
            max_azs=2,
            nat_gateways=1,  # Single NAT Gateway for cost optimization (use 2+ for production HA)
            subnet_configuration=[
                # Public subnets for load balancers
                ec2.SubnetConfiguration(
                    name="Public",
                    subnet_type=ec2.SubnetType.PUBLIC,
                    cidr_mask=24,
                ),
                # Private subnets for ECS tasks (with NAT Gateway for outbound)
                ec2.SubnetConfiguration(
                    name="Private",
                    subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS,
                    cidr_mask=24,
                ),
            ],
        )

        # Output VPC ID for reference
        CfnOutput(
            self,
            "VpcId",
            value=self.vpc.vpc_id,
            description="VPC ID",
        )

        # Output VPC CIDR for reference
        CfnOutput(
            self,
            "VpcCidr",
            value=self.vpc.vpc_cidr_block,
            description="VPC CIDR Block",
        )
