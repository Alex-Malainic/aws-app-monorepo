# AWS ECS Monorepo - Secure FastAPI + Streamlit Deployment

A production-ready monorepo demonstrating secure AWS ECS deployment with FastAPI backend (internal only) and Streamlit frontend (public-facing) using AWS CDK Infrastructure as Code.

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
├── services/
│   ├── fastapi/                    # Backend API service
│   │   ├── Dockerfile
│   │   ├── .dockerignore
│   │   ├── pyproject.toml
│   │   └── app/
│   │       └── main.py             # FastAPI endpoints
│   └── streamlit/                  # Frontend UI service
│       ├── Dockerfile
│       ├── .dockerignore
│       ├── pyproject.toml
│       └── app/
│           └── app.py              # Streamlit application
└── infrastructure/                 # AWS CDK Infrastructure
    ├── app.py                      # Main CDK app
    ├── pyproject.toml
    ├── cdk.json
    └── stacks/
        ├── __init__.py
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

## 📦 Deployment Instructions

### 1. Clone the Repository

```bash
git clone <repository-url>
cd aws-app-monorepo
```

### 2. Set Up CDK Environment

```bash
cd infrastructure

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install uv if not already installed
pip install uv

# Install dependencies using uv
uv pip install aws-cdk-lib==2.114.1 "constructs>=10.0.0,<11.0.0"
```

### 3. Bootstrap CDK (First Time Only)

Bootstrap CDK in your AWS account (only needed once per account/region):

```bash
cdk bootstrap
```

### 4. Review Infrastructure Changes

Preview what will be created:

```bash
cdk diff
```

### 5. Deploy All Stacks

Deploy all stacks in the correct order:

```bash
cdk deploy --all
```

**Note:** This will:
- Create VPC with public and private subnets
- Create ECS cluster
- Build and push Docker images for FastAPI and Streamlit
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

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install uv if not already installed
pip install uv

# Install dependencies using uv
uv pip install fastapi==0.104.1 uvicorn[standard]==0.24.0 pydantic==2.5.0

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

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install uv if not already installed
pip install uv

# Install dependencies using uv
uv pip install streamlit==1.28.2 requests==2.31.0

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
