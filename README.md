# AWS ECS Monorepo - Secure FastAPI + Streamlit Deployment

A production-ready monorepo demonstrating secure AWS ECS deployment with FastAPI backend (internal only) and Streamlit frontend (public-facing) using AWS CDK Infrastructure as Code with automated CI/CD via GitHub Actions.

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
```

## 🚀 CI/CD with GitHub Actions

This repository includes **automated deployment** using GitHub Actions with **OIDC authentication** for secure, keyless AWS access.

### CI/CD Flow

```
┌─────────────┐      ┌──────────────────┐      ┌────────────────┐
│  Developer  │─────▶│  GitHub Actions  │─────▶│   AWS Account  │
│  git push   │      │  OIDC Auth       │      │   ECR + ECS    │
└─────────────┘      └──────────────────┘      └────────────────┘
                              │
                              ├─ Build Docker images (FastAPI + Streamlit)
                              ├─ Tag with git commit SHA
                              ├─ Push to Amazon ECR
                              ├─ Deploy infrastructure with CDK
                              └─ ECS automatically pulls new images
```

### Key Benefits

✅ **Keyless Authentication** - Uses AWS OIDC instead of long-lived access keys  
✅ **Automatic Deployments** - Push to `main` triggers full deployment  
✅ **PR Preview** - Pull requests show CDK diff without deploying  
✅ **Immutable Tags** - Docker images tagged with git SHA for traceability  
✅ **Audit Trail** - All deployments logged in GitHub Actions and AWS CloudTrail  

### How It Works

1. **On Pull Request to `main`:**
   - Builds Docker images (doesn't push)
   - Runs `cdk diff` to show infrastructure changes
   - Comments diff results on the PR

2. **On Push to `main`:**
   - Authenticates to AWS via OIDC (no credentials stored)
   - Builds and tags Docker images with commit SHA
   - Pushes images to Amazon ECR
   - Deploys infrastructure updates with CDK
   - ECS automatically pulls and runs new images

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

### 4. **Least Privilege Principle**
- Each component can only communicate with what it absolutely needs
- No direct communication between public internet and FastAPI
- Security groups deny all traffic except explicitly allowed rules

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
    ├── uv.lock
    ├── cdk.json
    └── stacks/
        ├── __init__.py
        ├── github_oidc_stack.py    # GitHub OIDC provider and IAM role
        ├── ecr_stack.py            # ECR repositories for Docker images
        ├── vpc_stack.py            # VPC with public/private subnets
        ├── ecs_cluster_stack.py    # Shared ECS cluster
        ├── fastapi_stack.py        # FastAPI with internal ALB
        └── streamlit_stack.py      # Streamlit with public ALB
```

## 🚀 Prerequisites

- **AWS Account** with appropriate permissions
- **AWS CLI** installed and configured (`aws configure`)
- **AWS CDK** installed: `npm install -g aws-cdk`
- **Docker** installed and running
- **Python 3.12+** installed
- **UV** installed: `pip install uv` or `curl -LsSf https://astral.sh/uv/install.sh | sh`
- **Git** installed

## 📦 Deployment Options

You can deploy this application in two ways:
1. **Automated CI/CD** (Recommended) - GitHub Actions handles everything
2. **Manual Deployment** - For initial setup or local development

---

## 🤖 Option 1: Automated Deployment with GitHub Actions (Recommended)

### Initial Setup (First Time Only)

#### Step 1: Bootstrap CDK

CDK needs to be bootstrapped in your AWS account (only once per account/region):

```bash
cd infrastructure
uv sync  # Install dependencies
source .venv/bin/activate
cdk bootstrap
```

#### Step 2: Deploy OIDC and ECR Stacks

These stacks must be deployed manually first to enable GitHub Actions:

```bash
# Deploy GitHub OIDC provider and IAM role
cdk deploy GitHubOidcStack

# Deploy ECR repositories for Docker images
cdk deploy EcrStack
```

After deployment, note the outputs:
- `GitHubOidcStack.GitHubActionsRoleArn` - IAM role ARN for GitHub Actions
- `EcrStack.FastApiRepositoryUri` - FastAPI ECR repository URI
- `EcrStack.StreamlitRepositoryUri` - Streamlit ECR repository URI

#### Step 3: Add GitHub Secrets

Go to your GitHub repository → Settings → Secrets and variables → Actions → New repository secret

Add these three secrets:

| Secret Name | Value | Source |
|-------------|-------|--------|
| `AWS_ROLE_ARN` | `arn:aws:iam::123456789012:role/GitHubActionsDeployRole` | From GitHubOidcStack output |
| `ECR_FASTAPI_REPO` | `123456789012.dkr.ecr.us-east-1.amazonaws.com/aws-app-monorepo/fastapi` | From EcrStack output |
| `ECR_STREAMLIT_REPO` | `123456789012.dkr.ecr.us-east-1.amazonaws.com/aws-app-monorepo/streamlit` | From EcrStack output |

#### Step 4: Build and Push Initial Images

GitHub Actions needs existing images to deploy from:

```bash
# Get your AWS account ID
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
AWS_REGION=us-east-1

# Login to ECR
aws ecr get-login-password --region $AWS_REGION | \
  docker login --username AWS --password-stdin $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com

# Build and push FastAPI image
cd services/fastapi
docker build -t $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/aws-app-monorepo/fastapi:latest .
docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/aws-app-monorepo/fastapi:latest

# Build and push Streamlit image
cd ../streamlit
docker build -t $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/aws-app-monorepo/streamlit:latest .
docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/aws-app-monorepo/streamlit:latest
```

#### Step 5: Deploy Remaining Infrastructure

```bash
cd ../../infrastructure
source .venv/bin/activate
cdk deploy VpcStack EcsClusterStack FastApiStack StreamlitStack
```

**That's it!** From now on, every push to `main` will automatically deploy.

---

### Developer Workflow (After Initial Setup)

Once the initial setup is complete, development is fully automated:

```bash
# 1. Create a feature branch
git checkout -b feature/new-feature

# 2. Make changes to your services
# Edit services/fastapi/app/main.py or services/streamlit/app/app.py

# 3. Commit and push
git add .
git commit -m "Add new feature"
git push origin feature/new-feature

# 4. Create Pull Request
# GitHub Actions will automatically:
# - Build Docker images (but not push them)
# - Run cdk diff
# - Comment the diff on your PR showing what will change

# 5. Merge to Deploy
# Once PR is approved and merged to main, GitHub Actions will:
# - Build images with commit SHA tag (e.g., abc123def)
# - Push images to ECR
# - Deploy infrastructure updates
# - ECS automatically pulls and runs new images
```

---

## 🛠️ Option 2: Manual Deployment (For Testing/Development)

### 1. Clone the Repository

```bash
git clone <repository-url>
cd aws-app-monorepo
```

### 2. Set Up CDK Environment

```bash
cd infrastructure

# Install dependencies using uv (creates virtual environment automatically)
uv sync

# Activate the virtual environment
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 3. Bootstrap CDK (First Time Only)

Bootstrap CDK in your AWS account (only needed once per account/region):

```bash
cdk bootstrap
```

### 4. Review Infrastructure Changes

Preview what will be created:

```bash
cdk diff --all
```

### 5. Deploy All Stacks

Deploy all stacks in the correct order:

```bash
# For manual deployment without GitHub Actions, you can skip OIDC and ECR stacks
# and deploy directly from local Docker builds:
cdk deploy VpcStack EcsClusterStack FastApiStack StreamlitStack

# Or deploy everything including OIDC/ECR:
cdk deploy --all
```

**Note:** Manual deployment will:
- Create VPC with public and private subnets
- Create ECS cluster
- Build Docker images locally and push to ECR (or use local builds if ECR not deployed)
- Create internal ALB for FastAPI
- Create public ALB for Streamlit
- Configure all security groups

**Deployment takes approximately 10-15 minutes.**

### 6. Get the Streamlit Public URL

After deployment completes, look for the output:

```
Outputs:
StreamlitStack.StreamlitPublicUrl = http://Strea-XXXXX.us-east-1.elb.amazonaws.com
```

Or retrieve it later:

```bash
aws cloudformation describe-stacks \
  --stack-name StreamlitStack \
  --query "Stacks[0].Outputs[?OutputKey=='StreamlitPublicUrl'].OutputValue" \
  --output text
```

## 🧪 Testing the Deployment

### 1. Access Streamlit (Public)

Open the Streamlit URL in your browser:

```bash
# Get the URL
aws cloudformation describe-stacks \
  --stack-name StreamlitStack \
  --query "Stacks[0].Outputs[?OutputKey=='StreamlitPublicUrl'].OutputValue" \
  --output text
```

You should see the Streamlit interface. Try the following:
- Click **"Check FastAPI Health"** - Should return `{"status": "healthy"}`
- Click **"Get Data from FastAPI"** - Should return sample data

### 2. Verify FastAPI is NOT Publicly Accessible

Try to access FastAPI directly (this should FAIL):

```bash
# Get FastAPI internal URL
FASTAPI_URL=$(aws cloudformation describe-stacks \
  --stack-name FastApiStack \
  --query "Stacks[0].Outputs[?OutputKey=='FastApiInternalUrl'].OutputValue" \
  --output text)

# Try to access it (should timeout/fail)
curl -v --max-time 10 $FASTAPI_URL/health
```

**Expected result:** Connection timeout or connection refused. This proves FastAPI is not publicly accessible! 🔒

### 3. Verify Security Groups

Check that security groups are properly configured:

```bash
# List security groups
aws ec2 describe-security-groups \
  --filters "Name=tag:aws:cloudformation:stack-name,Values=FastApiStack" \
  --query "SecurityGroups[*].[GroupId,GroupName,IpPermissions]" \
  --output table
```

## 💰 Cost Estimate

**Monthly costs (approximate, us-east-1):**

| Service | Configuration | Estimated Cost |
|---------|--------------|----------------|
| **ECS Fargate** | 2 tasks × 0.25 vCPU, 0.5 GB | ~$25/month |
| **Application Load Balancers** | 2 ALBs (public + internal) | ~$40/month |
| **NAT Gateway** | 1 NAT Gateway + data transfer | ~$35/month |
| **CloudWatch Logs** | Container logs (assuming moderate usage) | ~$5/month |
| **Data Transfer** | Minimal (mostly internal) | ~$5/month |
| **Container Insights** | Optional monitoring | ~$5/month |

**Total: ~$115/month**

**Note:** With GitHub Actions CI/CD, add:
- **ECR Storage**: ~$1-5/month (depends on number of images, lifecycle policy keeps only 10)
- **No additional cost** for GitHub Actions minutes (included in free tier for public repos)

### Cost Optimization Tips

1. **Development/Testing:**
   - Use 1 NAT Gateway instead of 2 (done by default)
   - Set `desired_count=1` for services (done by default)
   - Delete stacks when not in use

2. **Production:**
   - Use multiple NAT Gateways for high availability
   - Increase `desired_count` for redundancy
   - Consider Reserved Instances for predictable workloads

3. **Minimize costs:**
   ```bash
   # Stop services temporarily (set desired count to 0)
   aws ecs update-service \
     --cluster app-cluster \
     --service <service-name> \
     --desired-count 0
   ```

## 📊 Stack Dependencies

Understanding the deployment order is important for troubleshooting:

```
┌─────────────────────────────────────────────────────────┐
│                 Deployment Order                        │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  1. GitHubOidcStack    (Independent - GitHub Actions)  │
│  2. EcrStack           (Independent - Docker images)    │
│                                                         │
│  3. VpcStack           (Independent - Network)          │
│         │                                               │
│         ├─> 4. EcsClusterStack  (Depends on VPC)       │
│                   │                                     │
│                   ├─> 5. FastApiStack                  │
│                   │      (Depends on ECS + ECR)         │
│                   │            │                        │
│                   └─> 6. StreamlitStack                │
│                          (Depends on FastAPI + ECR)     │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

**Key Points:**
- OIDC and ECR stacks can be deployed independently first
- VPC must exist before ECS cluster
- ECS cluster must exist before services
- FastAPI must be deployed before Streamlit (for security group and URL references)
- All service stacks need ECR repositories if using automated deployments

## 🔍 Troubleshooting

### GitHub Actions Issues

#### OIDC Authentication Failed
```bash
# Verify the IAM role exists and trust policy is correct
aws iam get-role --role-name GitHubActionsDeployRole

# Check the trust policy allows your repository
aws iam get-role --role-name GitHubActionsDeployRole \
  --query 'Role.AssumeRolePolicyDocument'

# Expected: Should include "token.actions.githubusercontent.com:sub": "repo:Alex-Malainic/aws-app-monorepo:ref:refs/heads/main"
```

#### GitHub Actions Can't Push to ECR
```bash
# Verify ECR repositories exist
aws ecr describe-repositories --repository-names aws-app-monorepo/fastapi aws-app-monorepo/streamlit

# Check GitHub secrets are set correctly
# Go to: Settings → Secrets and variables → Actions
# Verify: AWS_ROLE_ARN, ECR_FASTAPI_REPO, ECR_STREAMLIT_REPO
```

#### Deployment Fails with "No Image with Tag"
```bash
# Ensure initial images exist in ECR
aws ecr list-images --repository-name aws-app-monorepo/fastapi
aws ecr list-images --repository-name aws-app-monorepo/streamlit

# If missing, push initial images manually (see Step 4 in setup)
```

### AWS Deployment Issues

#### Check ECS Task Status
```bash
# List ECS services
aws ecs list-services --cluster app-cluster

# Describe service to see task status
aws ecs describe-services --cluster app-cluster --services FastApiService StreamlitService

# View task logs in CloudWatch
aws logs tail /aws/ecs/fastapi --follow
aws logs tail /aws/ecs/streamlit --follow
```

#### Verify Security Groups
```bash
# List security groups for FastAPI stack
aws ec2 describe-security-groups \
  --filters "Name=tag:aws:cloudformation:stack-name,Values=FastApiStack" \
  --query "SecurityGroups[*].[GroupId,GroupName,IpPermissions]"

# List security groups for Streamlit stack
aws ec2 describe-security-groups \
  --filters "Name=tag:aws:cloudformation:stack-name,Values=StreamlitStack" \
  --query "SecurityGroups[*].[GroupId,GroupName,IpPermissions]"
```

#### Force ECS Task Restart
```bash
# Get cluster name
CLUSTER=$(aws ecs list-clusters --query 'clusterArns[0]' --output text | cut -d'/' -f2)

# Get service name
SERVICE=$(aws ecs list-services --cluster $CLUSTER --query 'serviceArns[0]' --output text | cut -d'/' -f3)

# Force new deployment (pulls latest image)
aws ecs update-service --cluster $CLUSTER --service $SERVICE --force-new-deployment
```

### Local Development Issues

#### Docker Build Fails
```bash
# Clear Docker cache and rebuild
docker system prune -a
cd services/fastapi
docker build --no-cache -t fastapi-app .
```

#### CDK Synthesis Fails
```bash
# Ensure all dependencies are installed
cd infrastructure
uv sync
source .venv/bin/activate

# Clear CDK cache
rm -rf cdk.out

# Try synthesis again
cdk synth
```

### Common Error Messages

| Error | Solution |
|-------|----------|
| `Access Denied` when pushing to ECR | Verify IAM role has ECR permissions and is assumed correctly |
| `Circular dependency` in CDK | This is handled by using `CfnSecurityGroupIngress` - if you see this, check streamlit_stack.py |
| `No space left on device` in GitHub Actions | Clean up Docker images in workflow or increase runner disk space |
| `Rate limit exceeded` on ECR | Wait a few minutes or contact AWS support for limit increase |
| `Task failed to start` in ECS | Check CloudWatch logs for container errors and verify image exists in ECR |

## 🧹 Cleanup

To avoid ongoing charges, destroy all resources:

```bash
cd infrastructure

# Destroy all stacks
cdk destroy --all
```

**Note:** Confirm each stack deletion when prompted. This will:
- Delete all ECS services and tasks
- Delete load balancers
- Delete NAT Gateway
- Delete VPC and subnets
- Remove all CloudFormation stacks

## 🔧 Local Development

### Run FastAPI Locally

```bash
cd services/fastapi

# Install dependencies using uv (creates virtual environment automatically)
uv sync

# Activate the virtual environment
source .venv/bin/activate

# Run FastAPI
uvicorn app.main:app --reload --port 8000
```

Access at: http://localhost:8000
- Health: http://localhost:8000/health
- Data: http://localhost:8000/api/data
- Docs: http://localhost:8000/docs

### Run Streamlit Locally

```bash
cd services/streamlit

# Install dependencies using uv (creates virtual environment automatically)
uv sync

# Activate the virtual environment
source .venv/bin/activate

# Set FastAPI URL to local
export FASTAPI_URL=http://localhost:8000

# Run Streamlit
streamlit run app/app.py
```

Access at: http://localhost:8501

### Build Docker Images Locally

```bash
# FastAPI
cd services/fastapi
docker build -t fastapi-app .
docker run -p 8000:8000 fastapi-app

# Streamlit
cd services/streamlit
docker build -t streamlit-app .
docker run -p 8501:8501 -e FASTAPI_URL=http://localhost:8000 streamlit-app
```

## 🛠️ Customization

### Change Service Resources

Edit `infrastructure/stacks/fastapi_stack.py` or `streamlit_stack.py`:

```python
cpu=256,         # 0.25 vCPU (256, 512, 1024, 2048, 4096)
memory_limit_mib=512,  # 512 MB (512, 1024, 2048, 4096, 8192)
desired_count=1,       # Number of tasks
```

### Add HTTPS

To add HTTPS support, you'll need:
1. A domain name
2. An ACM certificate
3. Update ALB configuration to use certificate

### Enable Auto Scaling

Add auto-scaling to services:

```python
scaling = service.service.auto_scale_task_count(
    min_capacity=1,
    max_capacity=10
)

scaling.scale_on_cpu_utilization(
    "CpuScaling",
    target_utilization_percent=70
)
```

## 📚 Additional Resources

- [AWS CDK Documentation](https://docs.aws.amazon.com/cdk/)
- [AWS ECS Best Practices](https://docs.aws.amazon.com/AmazonECS/latest/bestpracticesguide/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Streamlit Documentation](https://docs.streamlit.io/)

## 🤝 Contributing

Feel free to submit issues and enhancement requests!

## 📄 License

This project is provided as-is for educational and demonstration purposes.

---

**Built with ❤️ using AWS CDK, FastAPI, and Streamlit**
