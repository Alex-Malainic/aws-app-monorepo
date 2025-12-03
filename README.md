# AWS ECS Monorepo: Streamlit + FastAPI

Secure, production-ready AWS ECS deployment with FastAPI backend and Streamlit frontend. 
Fully automated deployment via GitHub Actions with OIDC authentication.

## 🏗️ Architecture

```
                                    ┌─────────────────────────────────────────┐
                                    │         AWS Cloud (VPC)                 │
                                    │                                         │
┌──────────┐                        │  ┌────────────────────────────────┐    │
│ Internet │──────HTTP/HTTPS───────▶│  │  Public ALB                    │    │
│  Users   │                        │  │  (Internet-facing)              │    │
└──────────┘                        │  └────────────┬───────────────────┘    │
                                    │               │                         │
                                    │               │ HTTP                    │
                                    │               ▼                         │
                                    │  ┌────────────────────────────────┐    │
                                    │  │  Streamlit ECS Tasks           │    │
                                    │  │  (Private Subnet)               │    │
                                    │  │  - Port 8501                    │    │
                                    │  │  - No Public IP                 │    │
                                    │  └────────────┬───────────────────┘    │
                                    │               │                         │
                                    │               │ HTTP (internal)         │
                                    │               ▼                         │
                                    │  ┌────────────────────────────────┐    │
                                    │  │  Internal ALB                   │    │
                                    │  │  (NOT Internet-facing)          │    │
                                    │  └────────────┬───────────────────┘    │
                                    │               │                         │
                                    │               │ HTTP                    │
                                    │               ▼                         │
                                    │  ┌────────────────────────────────┐    │
                                    │  │  FastAPI ECS Tasks              │    │
                                    │  │  (Private Subnet)               │    │
                                    │  │  - Port 8000                    │    │
                                    │  │  - No Public IP                 │    │
                                    │  └────────────────────────────────┘    │
                                    │               │                         │
                                    │               │ NAT Gateway             │
                                    │               ▼                         │
                                    │         Internet (egress only)          │
                                    └─────────────────────────────────────────┘

┌─────────────┐      ┌──────────────────┐      ┌────────────────┐
│  Developer  │─────▶│  GitHub Actions  │─────▶│   AWS Account  │
│  git push   │      │  OIDC Auth       │      │   ECS + ECR    │
└─────────────┘      └──────────────────┘      └────────────────┘
```

## 🔒 Security Features

### 1. **Network Isolation**
- ✅ **All ECS tasks run in private subnets** - No tasks have public IP addresses
- ✅ **FastAPI is completely internal** - Only accessible via internal ALB (not from internet)
- ✅ **NAT Gateway for outbound** - Private tasks can download updates but cannot receive inbound connections
- ✅ **Public access only to Streamlit** - Single entry point through public ALB

### 2. **Defense in Depth Security**
The application implements multiple layers of security:

```
Layer 1: Public ALB
  ├─ Accepts HTTP/HTTPS from internet
  └─ Forwards only to Streamlit tasks

Layer 2: Streamlit ECS Tasks (Private Subnet)
  ├─ Accept traffic only from Public ALB
  ├─ Can initiate connections to Internal ALB
  └─ Cannot be accessed directly from internet

Layer 3: Internal ALB
  ├─ Accepts traffic only from Streamlit tasks
  ├─ NOT accessible from internet
  └─ Forwards only to FastAPI tasks

Layer 4: FastAPI ECS Tasks (Private Subnet)
  ├─ Accept traffic only from Internal ALB
  ├─ Cannot be accessed directly
  └─ Completely isolated from internet
```

### 3. **Security Group Chain**
Each component has tightly scoped security groups:

| Component | Inbound | Outbound |
|-----------|---------|----------|
| **Public ALB** | HTTP/HTTPS from 0.0.0.0/0 | HTTP to Streamlit tasks |
| **Streamlit Tasks** | HTTP from Public ALB | HTTP to Internal ALB |
| **Internal ALB** | HTTP from Streamlit tasks | HTTP to FastAPI tasks |
| **FastAPI Tasks** | HTTP from Internal ALB | HTTPS to internet (via NAT) |

## 📁 Repository Structure

```
aws-app-monorepo/
├── README.md
├── .gitignore
├── .github/
│   └── workflows/
│       └── deploy.yml              # GitHub Actions CI/CD workflow
├── services/
│   ├── fastapi/                    # Backend API service
│   │   ├── Dockerfile
│   │   ├── .dockerignore
│   │   ├── pyproject.toml
│   │   ├── uv.lock
│   │   └── app/
│   │       └── main.py             # FastAPI endpoints
│   └── streamlit/                  # Frontend UI service
│       ├── Dockerfile
│       ├── .dockerignore
│       ├── pyproject.toml
│       ├── uv.lock
│       └── app/
│           └── app.py              # Streamlit application
└── infrastructure/                 # AWS CDK Infrastructure
    ├── app.py                      # Main CDK app
    ├── pyproject.toml
    ├── requirements.txt
    ├── cdk.json
    └── stacks/
        ├── __init__.py
        ├── github_oidc_stack.py    # GitHub OIDC provider and IAM role
        ├── vpc_stack.py            # VPC with public/private subnets
        ├── ecs_cluster_stack.py    # Shared ECS cluster
        ├── fastapi_stack.py        # FastAPI with internal ALB
        └── streamlit_stack.py      # Streamlit with public ALB
```

## Prerequisites

- AWS Account with admin access
- GitHub repository with Actions enabled
- That's it! No local AWS CLI or Docker needed.

## One-Time Setup

### Step 1: Bootstrap OIDC Stack

The OIDC stack creates the IAM role that allows GitHub Actions to deploy to AWS securely (no access keys needed).

**You can deploy this either:**

**Option A: From your local machine (one time only)**

```bash
cd infrastructure
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cdk bootstrap  # First time only
cdk deploy GitHubOidcStack
```

**Option B: Create the role manually in AWS Console**
- Follow AWS documentation to create OIDC provider and IAM role
- Trust GitHub: `repo:Alex-Malainic/aws-app-monorepo:ref:refs/heads/main`

### Step 2: Add GitHub Secret

After deploying GitHubOidcStack, you'll see an output:
```
GitHubOidcStack.GitHubActionsRoleArn = arn:aws:iam::123456789012:role/GitHubActionsDeployRole
```

Add this as a GitHub secret:
1. Go to: https://github.com/Alex-Malainic/aws-app-monorepo/settings/secrets/actions
2. Click "New repository secret"
3. Name: `AWS_ROLE_ARN`
4. Value: (paste the role ARN from output)
5. Click "Add secret"

### Step 3: Deploy Everything

Push to main branch:
```bash
git push origin main
```

GitHub Actions will automatically:
- ✅ Authenticate to AWS via OIDC
- ✅ Build Docker images for FastAPI and Streamlit
- ✅ Create ECR repositories and push images
- ✅ Deploy VPC, ECS cluster, load balancers, and services
- ✅ Output the public Streamlit URL

**That's it! No manual Docker builds, no AWS CLI commands.**

## Developer Workflow

### Making Changes

1. Create a feature branch:
```bash
git checkout -b feature/new-endpoint
```

2. Make changes to services:
```bash
# Edit services/fastapi/app/main.py
# or services/streamlit/app/app.py
```

3. Push and create PR:
```bash
git push origin feature/new-endpoint
# Create PR on GitHub
```

4. **GitHub Actions automatically:**
   - Runs CDK diff
   - Shows what infrastructure changes will be made
   - Comments the diff on your PR

5. **Merge to deploy:**
   - Merge PR to main
   - GitHub Actions automatically deploys changes
   - New Docker images are built and pushed
   - ECS services are updated with new images

### Monitoring Deployments

- View GitHub Actions: https://github.com/Alex-Malainic/aws-app-monorepo/actions
- Each deployment shows full logs
- CDK outputs are displayed (including Streamlit URL)

## Testing

After deployment completes, check the GitHub Actions logs for:
```
StreamlitStack.StreamlitPublicUrl = http://Strea-Strea-XXX.us-east-1.elb.amazonaws.com
```

Visit the URL to access your Streamlit app!

### Verify Security

Try accessing FastAPI directly (should FAIL):
```bash
# This proves FastAPI is not publicly accessible
curl http://internal-fastapi-alb.internal/health
# Error: Unable to resolve host
```

From Streamlit UI:
- Click "Check Health" → Should succeed (internal access works)
- Click "Fetch Data" → Should succeed (Streamlit can reach FastAPI)

## Architecture Details

### VPC Configuration

The VPC uses a standard AWS architecture pattern:

- **Public Subnets**: Host load balancers (ALBs) that accept internet traffic
- **Private Subnets**: Host ECS tasks with no public IPs
- **NAT Gateway**: Allows private subnets to access internet for outbound connections (e.g., downloading packages)
- **Internet Gateway**: Routes traffic between internet and public subnets

### Security Groups

Security groups act as virtual firewalls:

1. **Public ALB Security Group**:
   - Inbound: Allow HTTP/HTTPS from anywhere (0.0.0.0/0)
   - Outbound: Allow connections to Streamlit tasks

2. **Streamlit Task Security Group**:
   - Inbound: Allow HTTP from Public ALB only
   - Outbound: Allow connections to Internal ALB

3. **Internal ALB Security Group**:
   - Inbound: Allow HTTP from Streamlit tasks only
   - Outbound: Allow connections to FastAPI tasks

4. **FastAPI Task Security Group**:
   - Inbound: Allow HTTP from Internal ALB only
   - Outbound: Allow HTTPS to internet (via NAT Gateway)

### Why This Architecture?

**Defense in Depth**: Multiple layers of security ensure that even if one layer is compromised, other layers protect the system.

**Zero Trust**: No implicit trust between components. Each component must explicitly allow connections.

**Least Privilege**: Each component can only access what it absolutely needs.

## Cost Estimate

**Monthly costs (approximate, us-east-1):**

| Service | Configuration | Estimated Cost |
|---------|--------------|----------------|
| **ECS Fargate** | 2 tasks × 0.25 vCPU, 0.5 GB | ~$25/month |
| **Application Load Balancers** | 2 ALBs (public + internal) | ~$40/month |
| **NAT Gateway** | 1 NAT Gateway + data transfer | ~$35/month |
| **CloudWatch Logs** | Container logs (moderate usage) | ~$5/month |
| **ECR Storage** | Docker images | ~$2/month |

**Total: ~$107/month**

### Cost Optimization Tips

1. **Development/Testing:**
   - Delete stacks when not in use
   - Use 1 NAT Gateway (done by default)

2. **Production:**
   - Use multiple NAT Gateways for high availability
   - Increase `desired_count` for redundancy

## Cleanup

To destroy all resources:

```bash
cd infrastructure
cdk destroy --all
```

Or manually delete CloudFormation stacks in AWS Console.

## FAQ

### Do I need Docker installed locally?
No! GitHub Actions builds all Docker images in the cloud.

### Do I need AWS CLI configured locally?
No! All deployments happen through GitHub Actions with OIDC.

### Where are Docker images stored?
CDK automatically creates ECR repositories and manages image versions.

### How do I update a service?
Just modify the code and push to main. GitHub Actions handles the rest.

### Can I still deploy manually?
Yes, but you'll need AWS CLI configured locally. The recommended way is GitHub Actions.

### What if deployment fails?
Check GitHub Actions logs for errors. Common issues:
- AWS_ROLE_ARN secret not set
- IAM role permissions insufficient
- AWS account limits reached

### How does CDK know to build Docker images?
The service stacks use `ecs.ContainerImage.from_asset()` which tells CDK to:
1. Build the Docker image from the specified directory
2. Create an ECR repository if it doesn't exist
3. Push the image to ECR
4. Update the ECS task definition to use the new image

### What about image tags and versioning?
CDK automatically manages image tags. Each deployment gets a unique content-based hash tag, ensuring immutable deployments.

## Additional Resources

- [AWS CDK Documentation](https://docs.aws.amazon.com/cdk/)
- [AWS ECS Best Practices](https://docs.aws.amazon.com/AmazonECS/latest/bestpracticesguide/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [GitHub Actions OIDC with AWS](https://docs.github.com/en/actions/deployment/security-hardening-your-deployments/configuring-openid-connect-in-amazon-web-services)

## Contributing

Feel free to submit issues and enhancement requests!

## License

This project is provided as-is for educational and demonstration purposes.

---

**Built with ❤️ using AWS CDK, FastAPI, and Streamlit**
