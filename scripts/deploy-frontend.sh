#!/bin/bash

#############################################################################
# Deploy Frontend PWA to S3 + CloudFront using AWS CDK
#############################################################################

set -e  # Exit on error

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CDK_DIR="$PROJECT_ROOT/infrastructure/cdk"
FRONTEND_DIR="$PROJECT_ROOT/frontend"

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}AWS SCD Assistant - Frontend Deployment${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

#############################################################################
# Pre-flight checks
#############################################################################

echo -e "${YELLOW}Running pre-flight checks...${NC}"

# Check Node.js
if ! command -v node &> /dev/null; then
    echo -e "${RED}ERROR: Node.js is not installed${NC}"
    exit 1
fi

# Check npm
if ! command -v npm &> /dev/null; then
    echo -e "${RED}ERROR: npm is not installed${NC}"
    exit 1
fi

# Check CDK directory
if [ ! -d "$CDK_DIR" ]; then
    echo -e "${RED}ERROR: CDK directory not found: $CDK_DIR${NC}"
    exit 1
fi

# Check frontend directory
if [ ! -d "$FRONTEND_DIR" ]; then
    echo -e "${RED}ERROR: Frontend directory not found: $FRONTEND_DIR${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Pre-flight checks passed${NC}"
echo ""

#############################################################################
# Install CDK dependencies
#############################################################################

echo -e "${YELLOW}Installing CDK dependencies...${NC}"
cd "$CDK_DIR"

if [ ! -d "node_modules" ]; then
    npm install
else
    echo "Dependencies already installed"
fi

echo -e "${GREEN}✓ Dependencies installed${NC}"
echo ""

#############################################################################
# Bootstrap CDK (if needed)
#############################################################################

echo -e "${YELLOW}Checking CDK bootstrap...${NC}"

AWS_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
AWS_REGION="${AWS_REGION:-us-east-1}"

# Check if already bootstrapped
if aws cloudformation describe-stacks --stack-name CDKToolkit --region $AWS_REGION &> /dev/null; then
    echo "CDK already bootstrapped"
else
    echo -e "${YELLOW}Bootstrapping CDK for the first time...${NC}"
    npm run cdk bootstrap aws://$AWS_ACCOUNT/$AWS_REGION
fi

echo -e "${GREEN}✓ CDK ready${NC}"
echo ""

#############################################################################
# Deploy infrastructure
#############################################################################

echo -e "${YELLOW}Deploying infrastructure...${NC}"

# Synthesize CloudFormation template
echo "Synthesizing CloudFormation template..."
npm run synth

# Deploy
echo "Deploying stacks..."
npm run deploy -- --require-approval never

echo -e "${GREEN}✓ Infrastructure deployed${NC}"
echo ""

#############################################################################
# Get CloudFront URL
#############################################################################

echo -e "${BLUE}========================================${NC}"
echo -e "${GREEN}✓ Frontend deployment successful!${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Get outputs
DISTRIBUTION_URL=$(aws cloudformation describe-stacks \
  --region $AWS_REGION \
  --query 'Stacks[?StackName==`scd-assistant-frontend-*`][].Outputs[?OutputKey==`DistributionURL`].OutputValue' \
  --output text 2>/dev/null | head -1)

BUCKET_NAME=$(aws cloudformation describe-stacks \
  --region $AWS_REGION \
  --query 'Stacks[?StackName==`scd-assistant-frontend-*`][].Outputs[?OutputKey==`BucketName`].OutputValue' \
  --output text 2>/dev/null | head -1)

if [ -n "$DISTRIBUTION_URL" ]; then
    echo "🚀 Your PWA is live at:"
    echo "   $DISTRIBUTION_URL"
    echo ""
    echo "📦 S3 Bucket: $BUCKET_NAME"
    echo ""
    echo "⏱️  Note: CloudFront distribution takes 10-15 minutes to fully propagate"
    echo ""
else
    echo -e "${YELLOW}Could not retrieve CloudFront URL from stack outputs${NC}"
    echo "Check AWS Console: https://console.aws.amazon.com/cloudformation"
fi

echo "Next steps:"
echo "1. Wait for CloudFront distribution to propagate"
echo "2. Visit $DISTRIBUTION_URL to test the PWA"
echo "3. Install the PWA on your mobile device"
echo ""

