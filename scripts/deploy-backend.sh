#!/bin/bash

#############################################################################
# Deploy Backend to AWS using Bedrock AgentCore
# This script builds and deploys the Strands Agent to AgentCore Runtime
#############################################################################

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$PROJECT_ROOT/backend"
AWS_REGION="${AWS_REGION:-us-east-1}"
AWS_ACCOUNT_ID="${AWS_ACCOUNT_ID:-$(aws sts get-caller-identity --query Account --output text)}"
DEPLOYMENT_METHOD="${1:-starter-toolkit}"  # starter-toolkit or manual

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}AWS SCD Assistant - Backend Deployment${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""
echo "Project: $PROJECT_ROOT"
echo "Region: $AWS_REGION"
echo "Account: $AWS_ACCOUNT_ID"
echo "Method: $DEPLOYMENT_METHOD"
echo ""

#############################################################################
# Pre-flight checks
#############################################################################

echo -e "${YELLOW}Running pre-flight checks...${NC}"

# Check if AWS CLI is installed
if ! command -v aws &> /dev/null; then
    echo -e "${RED}ERROR: AWS CLI is not installed${NC}"
    echo "Install from: https://aws.amazon.com/cli/"
    exit 1
fi

# Check if Docker is installed (for manual deployment)
if [ "$DEPLOYMENT_METHOD" = "manual" ]; then
    if ! command -v docker &> /dev/null; then
        echo -e "${RED}ERROR: Docker is not installed${NC}"
        echo "Install from: https://docs.docker.com/get-docker/"
        exit 1
    fi
    
    # Check if Docker buildx is available
    if ! docker buildx version &> /dev/null; then
        echo -e "${RED}ERROR: Docker buildx is not available${NC}"
        echo "Docker buildx is required for ARM64 builds"
        exit 1
    fi
fi

# Check if backend directory exists
if [ ! -d "$BACKEND_DIR" ]; then
    echo -e "${RED}ERROR: Backend directory not found: $BACKEND_DIR${NC}"
    exit 1
fi

# Check if agent.py exists
if [ ! -f "$BACKEND_DIR/agent.py" ]; then
    echo -e "${RED}ERROR: agent.py not found in backend directory${NC}"
    exit 1
fi

# Check AWS credentials
if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}ERROR: AWS credentials not configured${NC}"
    echo "Run: aws configure"
    exit 1
fi

echo -e "${GREEN}✓ Pre-flight checks passed${NC}"
echo ""

#############################################################################
# Enable Bedrock Models
#############################################################################

echo -e "${YELLOW}Checking Bedrock model access...${NC}"

# Check if Claude 3.5 Sonnet is enabled
MODEL_ID="anthropic.claude-3-5-sonnet-20250219-v1:0"
if aws bedrock list-foundation-models --region $AWS_REGION --query "modelSummaries[?modelId=='$MODEL_ID']" --output text &> /dev/null; then
    echo -e "${GREEN}✓ Bedrock models accessible${NC}"
else
    echo -e "${YELLOW}⚠ Please enable Claude 3.5 Sonnet in Bedrock console${NC}"
    echo "Visit: https://console.aws.amazon.com/bedrock/home?region=$AWS_REGION#/modelaccess"
fi
echo ""

#############################################################################
# Deployment Method 1: AgentCore Starter Toolkit (Recommended)
#############################################################################

if [ "$DEPLOYMENT_METHOD" = "starter-toolkit" ]; then
    echo -e "${BLUE}==== Deploying with AgentCore Starter Toolkit ====${NC}"
    echo ""
    
    # Install starter toolkit if not installed
    if ! python3 -m pip show bedrock-agentcore-starter-toolkit &> /dev/null; then
        echo -e "${YELLOW}Installing bedrock-agentcore-starter-toolkit...${NC}"
        python3 -m pip install bedrock-agentcore-starter-toolkit
    fi
    
    # Install dependencies
    echo -e "${YELLOW}Installing Python dependencies...${NC}"
    cd "$BACKEND_DIR"
    python3 -m pip install -r requirements.txt
    
    # Configure agent
    echo -e "${YELLOW}Configuring agent...${NC}"
    agentcore configure --entrypoint agent.py
    
    # Optional: Test locally first
    read -p "$(echo -e ${YELLOW}Do you want to test locally first? [y/N]: ${NC})" -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        if ! command -v docker &> /dev/null; then
            echo -e "${YELLOW}Skipping local test (Docker not available)${NC}"
        else
            echo -e "${YELLOW}Testing locally...${NC}"
            agentcore launch --local &
            LOCAL_PID=$!
            
            # Wait for server to start
            sleep 10
            
            # Test the endpoint
            echo -e "${YELLOW}Testing endpoint...${NC}"
            curl -X POST http://localhost:8080/invocations \
              -H "Content-Type: application/json" \
              -d '{"input": {"prompt": "What is AWS SCD South TN?"}}'
            
            # Stop local server
            kill $LOCAL_PID
            echo -e "${GREEN}✓ Local test complete${NC}"
        fi
    fi
    
    # Deploy to AWS
    echo -e "${YELLOW}Deploying to AgentCore...${NC}"
    agentcore launch
    
    # Get agent ARN
    AGENT_ARN=$(agentcore list | grep -oP 'arn:aws:bedrock-agentcore[^\s]+' | head -1)
    
    echo ""
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}✓ Backend deployment successful!${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo ""
    echo "Agent ARN: $AGENT_ARN"
    echo ""
    echo "Test with:"
    echo "  agentcore invoke '{\"prompt\": \"What is AWS SCD South TN?\"}'"
    echo ""

#############################################################################
# Deployment Method 2: Manual Deployment with boto3
#############################################################################

elif [ "$DEPLOYMENT_METHOD" = "manual" ]; then
    echo -e "${BLUE}==== Manual Deployment with Docker + boto3 ====${NC}"
    echo ""
    
    # Get ECR repository URI from CDK outputs
    ECR_REPO=$(aws cloudformation describe-stacks \
      --region $AWS_REGION \
      --stack-name "scd-assistant-backend-*" \
      --query 'Stacks[0].Outputs[?OutputKey==`RepositoryUri`].OutputValue' \
      --output text 2>/dev/null || echo "")
    
    if [ -z "$ECR_REPO" ]; then
        # Fallback: construct ECR repo URI
        ECR_REPO="$AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/scd-assistant-agent"
        echo -e "${YELLOW}Using default ECR repository: $ECR_REPO${NC}"
    else
        echo "ECR Repository: $ECR_REPO"
    fi
    
    # Login to ECR
    echo -e "${YELLOW}Logging in to ECR...${NC}"
    aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $ECR_REPO
    
    # Setup Docker buildx for ARM64
    echo -e "${YELLOW}Setting up Docker buildx...${NC}"
    docker buildx create --use --name scd-builder 2>/dev/null || docker buildx use scd-builder
    
    # Build and push Docker image
    echo -e "${YELLOW}Building and pushing Docker image (ARM64)...${NC}"
    cd "$BACKEND_DIR"
    docker buildx build \
      --platform linux/arm64 \
      -t $ECR_REPO:latest \
      -t $ECR_REPO:$(date +%Y%m%d-%H%M%S) \
      --push \
      .
    
    echo -e "${GREEN}✓ Docker image pushed successfully${NC}"
    echo ""
    
    # Deploy to AgentCore using boto3
    echo -e "${YELLOW}Deploying to AgentCore...${NC}"
    
    # Get IAM role ARN
    ROLE_ARN=$(aws cloudformation describe-stacks \
      --region $AWS_REGION \
      --stack-name "scd-assistant-backend-*" \
      --query 'Stacks[0].Outputs[?OutputKey==`AgentRuntimeRoleArn`].OutputValue' \
      --output text 2>/dev/null || echo "")
    
    if [ -z "$ROLE_ARN" ]; then
        echo -e "${RED}ERROR: Could not find AgentRuntimeRole ARN${NC}"
        echo "Please deploy CDK infrastructure first:"
        echo "  cd infrastructure/cdk && npm run deploy"
        exit 1
    fi
    
    # Create Python deployment script
    python3 << EOF
import boto3
import json

client = boto3.client('bedrock-agentcore-control', region_name='$AWS_REGION')

try:
    response = client.create_agent_runtime(
        agentRuntimeName='scd-assistant-agent',
        agentRuntimeArtifact={
            'containerConfiguration': {
                'containerUri': '$ECR_REPO:latest'
            }
        },
        networkConfiguration={'networkMode': 'PUBLIC'},
        roleArn='$ROLE_ARN'
    )
    
    print(f"\n✓ Agent Runtime created successfully!")
    print(f"Agent Runtime ARN: {response['agentRuntimeArn']}")
    print(f"Status: {response['status']}")
    
    # Save ARN to file
    with open('$PROJECT_ROOT/.agent-arn', 'w') as f:
        f.write(response['agentRuntimeArn'])
        
except Exception as e:
    print(f"\n✗ Error deploying agent: {e}")
    exit(1)
EOF
    
    if [ $? -eq 0 ]; then
        echo ""
        echo -e "${GREEN}========================================${NC}"
        echo -e "${GREEN}✓ Backend deployment successful!${NC}"
        echo -e "${GREEN}========================================${NC}"
        
        if [ -f "$PROJECT_ROOT/.agent-arn" ]; then
            AGENT_ARN=$(cat "$PROJECT_ROOT/.agent-arn")
            echo ""
            echo "Agent ARN: $AGENT_ARN"
            echo ""
            echo "Test with:"
            echo "  python3 scripts/test-agent.py"
        fi
    fi

else
    echo -e "${RED}ERROR: Unknown deployment method: $DEPLOYMENT_METHOD${NC}"
    echo "Usage: $0 [starter-toolkit|manual]"
    exit 1
fi

echo ""
echo -e "${BLUE}Next steps:${NC}"
echo "1. Update frontend/js/chat.js with the agent endpoint"
echo "2. Deploy frontend: ./scripts/deploy-frontend.sh"
echo "3. Test the complete application"
echo ""

