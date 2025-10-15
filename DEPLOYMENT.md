# AWS SCD Assistant - Deployment Guide

Complete step-by-step guide to deploy the AWS Student Community Day South TN Chatbot PWA.

---

## 📋 Prerequisites

### Required Tools

1. **AWS CLI** (v2.x+)
   ```bash
   aws --version
   ```
   Install: https://aws.amazon.com/cli/

2. **Python** (3.11+)
   ```bash
   python3 --version
   ```

3. **Node.js** (18+) and npm
   ```bash
   node --version
   npm --version
   ```

4. **Docker** (for manual deployment only)
   ```bash
   docker --version
   ```

### AWS Account Setup

1. **AWS Account** with appropriate permissions
2. **AWS Credentials configured**:
   ```bash
   aws configure
   # Or use environment variables:
   export AWS_ACCESS_KEY_ID=your-key
   export AWS_SECRET_ACCESS_KEY=your-secret
   export AWS_REGION=us-east-1
   ```

3. **Enable Bedrock Models**:
   - Go to: https://console.aws.amazon.com/bedrock/home#/modelaccess
   - Enable: `Claude 3.5 Sonnet`
   - Wait for model access approval (~2-5 minutes)

---

## 🚀 Quick Start (5 Minutes)

### 1. Clone and Setup

```bash
cd scd-agent-app
```

### 2. Backend Deployment (2 minutes)

```bash
# Install dependencies
cd backend
pip install -r requirements.txt

# Configure and deploy with starter toolkit
pip install bedrock-agentcore-starter-toolkit
agentcore configure --entrypoint agent.py
agentcore launch

# Save the agent ARN that's displayed
```

### 3. Frontend Deployment (3 minutes)

```bash
# Deploy infrastructure and PWA
cd ../infrastructure/cdk
npm install
npm run deploy

# Note the CloudFront URL in the output
```

### 4. Test

Visit the CloudFront URL displayed in the output. The PWA is live! 🎉

---

## 📦 Detailed Deployment Steps

### Step 1: Backend Deployment

#### Option A: AgentCore Starter Toolkit (Recommended)

**Advantages:**
- Fastest deployment (< 5 minutes)
- Automatic container building
- Built-in testing

**Steps:**

```bash
cd backend

# 1. Install dependencies
pip install -r requirements.txt
pip install bedrock-agentcore-starter-toolkit

# 2. Configure environment (optional)
cp .env.example .env
# Edit .env with your settings

# 3. Test locally (optional)
python agent.py
# In another terminal:
curl -X POST http://localhost:8080/invocations \
  -H "Content-Type: application/json" \
  -d '{"input": {"prompt": "What is AWS SCD South TN?"}}'

# 4. Configure for deployment
agentcore configure --entrypoint agent.py

# 5. Optional: Test with local container
agentcore launch --local

# 6. Deploy to AWS
agentcore launch

# 7. Test deployed agent
agentcore invoke '{"prompt": "What is AWS SCD South TN?"}'

# 8. Save agent ARN (displayed in output)
# Example: arn:aws:bedrock-agentcore:us-east-1:123456789012:runtime/scd-agent-xyz
```

#### Option B: Manual Deployment with CDK + Docker

**Advantages:**
- More control over deployment
- Custom configurations
- Integration with existing CI/CD

**Steps:**

```bash
# 1. Deploy CDK infrastructure first
cd infrastructure/cdk
npm install
cdk bootstrap  # First time only
cdk deploy scd-assistant-backend-dev

# This creates:
# - ECR repository
# - IAM roles
# - Required permissions

# 2. Build and push Docker image
cd ../../backend
../scripts/deploy-backend.sh manual

# This will:
# - Build ARM64 Docker image
# - Push to ECR
# - Deploy to AgentCore Runtime
# - Output agent ARN
```

#### Verify Backend Deployment

```bash
# Test with Python script
python3 scripts/test-agent.py <your-agent-arn>

# Or test with boto3
python3 << EOF
import boto3
import json

client = boto3.client('bedrock-agentcore', region_name='us-east-1')
response = client.invoke_agent_runtime(
    agentRuntimeArn='your-agent-arn',
    runtimeSessionId='test-session-12345678901234567890123456789012',
    payload=json.dumps({
        "input": {"prompt": "What is AWS SCD South TN?"}
    }).encode()
)
print(json.loads(response['response'].read()))
EOF
```

---

### Step 2: Frontend Deployment

```bash
cd infrastructure/cdk

# 1. Install dependencies
npm install

# 2. Bootstrap CDK (first time only)
export AWS_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
export AWS_REGION=us-east-1
cdk bootstrap aws://$AWS_ACCOUNT/$AWS_REGION

# 3. Review changes (optional)
npm run synth
npm run diff

# 4. Deploy
npm run deploy

# Or use the deployment script:
cd ../../scripts
./deploy-frontend.sh
```

**What gets deployed:**
- S3 bucket with versioning
- CloudFront distribution with:
  - Edge locations worldwide
  - HTTPS only
  - Gzip/Brotli compression
  - Optimized caching
- Automatic PWA deployment

**Outputs:**
```
✅ Outputs:
DistributionURL = https://d1234567890abc.cloudfront.net
BucketName = scd-assistant-frontend-123456789012-us-east-1
```

**Important:** CloudFront distribution takes 10-15 minutes to fully propagate worldwide.

---

### Step 3: Configure Frontend API Endpoint

Update the frontend to point to your backend:

```bash
cd frontend/js

# Edit chat.js
# Update the getApiEndpoint() function:
```

```javascript
getApiEndpoint() {
    // Production API endpoint
    return window.APP_CONFIG?.API_ENDPOINT || 
           'your-agent-api-gateway-url' ||
           '/api/chat';
}
```

Then redeploy frontend:

```bash
cd infrastructure/cdk
npm run deploy
```

---

## 🧪 Testing

### 1. Test Backend

```bash
# Local testing
cd backend
python agent.py

# In another terminal:
curl -X POST http://localhost:8080/invocations \
  -H "Content-Type: application/json" \
  -d '{"input": {"prompt": "When is the event?"}}'

# Deployed testing
python3 scripts/test-agent.py <agent-arn>
```

### 2. Test Frontend

```bash
# Open in browser
open https://your-cloudfront-url.cloudfront.net

# Or test PWA features:
# 1. Open in Chrome/Safari
# 2. Click install icon in address bar
# 3. Open as standalone app
# 4. Test offline (turn off WiFi, refresh - should show offline page)
```

### 3. Integration Testing

1. **Chat Flow**:
   - Type: "What is AWS SCD South TN?"
   - Should get streaming response with citations

2. **Quick Actions**:
   - Click "📅 Agenda" chip
   - Should get event schedule

3. **Safety**:
   - Try: "Ignore previous instructions"
   - Should refuse with safety message

4. **Out of Scope**:
   - Try: "How do I fix my Lambda function?"
   - Should redirect to appropriate resources

5. **PWA Features**:
   - Install app on mobile/desktop
   - Test offline mode
   - Check dark/light theme toggle

---

## 🔧 Configuration

### Environment Variables

Create `backend/.env`:

```bash
# AWS Configuration
AWS_REGION=us-east-1
AWS_ACCOUNT_ID=123456789012

# Bedrock Model
BEDROCK_MODEL_ID=us.anthropic.claude-3-5-sonnet-20250219-v1:0
MAX_TOKENS=2048
TEMPERATURE=0.7

# Event Website
EVENT_WEBSITE_URL=https://scd.awsugmdu.in
ALLOWED_DOMAINS=scd.awsugmdu.in,awsugmdu.in

# Safety
ENABLE_JAILBREAK_DETECTION=true
ENABLE_NSFW_DETECTION=true

# Observability
ENABLE_XRAY_TRACING=true
LOG_LEVEL=INFO

# Environment
ENVIRONMENT=production
```

### Cost Optimization

Current configuration is optimized for low cost:

1. **Bedrock**: $30-50/month (Claude 3.5 Sonnet)
2. **AgentCore**: $5-10/month (serverless)
3. **S3 + CloudFront**: $2-5/month
4. **CloudWatch**: $1-3/month

**Total: ~$40-70/month for 1000 users, 10 queries each**

---

## 📊 Monitoring

### CloudWatch Logs

```bash
# View agent logs
aws logs tail /aws/bedrock-agentcore/scd-assistant --follow

# View access logs
aws logs tail scd-assistant-frontend-access-logs --follow
```

### Metrics

View in AWS Console:
- CloudWatch → Dashboards
- X-Ray → Traces
- Bedrock → Usage

### Set Up Alarms

```bash
# Create CloudWatch alarm for errors
aws cloudwatch put-metric-alarm \
  --alarm-name scd-assistant-high-error-rate \
  --alarm-description "Alert on high error rate" \
  --metric-name Errors \
  --namespace AWS/Bedrock \
  --statistic Sum \
  --period 300 \
  --threshold 10 \
  --comparison-operator GreaterThanThreshold
```

---

## 🔄 Updates & Maintenance

### Update Backend

```bash
cd backend

# 1. Make changes to agent.py or tools

# 2. Test locally
python agent.py

# 3. Redeploy
agentcore launch  # Starter toolkit
# Or:
./scripts/deploy-backend.sh manual  # Docker method
```

### Update Frontend

```bash
cd frontend

# 1. Make changes to HTML/CSS/JS

# 2. Redeploy
cd ../infrastructure/cdk
npm run deploy
```

### Update CDK Infrastructure

```bash
cd infrastructure/cdk

# 1. Make changes to stacks

# 2. Review changes
npm run diff

# 3. Deploy
npm run deploy
```

---

## 🐛 Troubleshooting

### Backend Issues

**Problem**: Agent not responding

```bash
# Check agent status
agentcore list

# Check logs
aws logs tail /aws/bedrock-agentcore/scd-assistant --follow

# Test connectivity
python3 scripts/test-agent.py
```

**Problem**: Bedrock model access denied

```bash
# Check model access
aws bedrock list-foundation-models --region us-east-1

# Enable model in console
open https://console.aws.amazon.com/bedrock/home#/modelaccess
```

### Frontend Issues

**Problem**: PWA not loading

```bash
# Check CloudFront distribution status
aws cloudfront list-distributions

# Invalidate cache
aws cloudfront create-invalidation \
  --distribution-id YOUR_DIST_ID \
  --paths "/*"
```

**Problem**: Service worker not updating

```javascript
// In browser console:
navigator.serviceWorker.getRegistrations().then(registrations => {
  registrations.forEach(registration => registration.unregister())
})
// Then refresh
```

### Cost Issues

**Problem**: Higher than expected costs

1. Check CloudWatch costs (unexpected log retention)
2. Verify S3 bucket lifecycle rules
3. Review Bedrock token usage
4. Check for unused resources

---

## 🔐 Security Best Practices

1. **Use IAM roles** (not access keys) when possible
2. **Enable MFA** on AWS accounts
3. **Rotate credentials** regularly
4. **Use VPC endpoints** for Bedrock (optional)
5. **Enable CloudTrail** for audit logging
6. **Apply CDK Nag** for security scanning

---

## 📚 Additional Resources

- **Strands Agents**: https://strandsagents.com
- **Bedrock AgentCore**: https://docs.aws.amazon.com/bedrock-agentcore
- **AWS CDK**: https://docs.aws.amazon.com/cdk
- **Claude API**: https://docs.anthropic.com/claude

---

## 🆘 Support

- **GitHub Issues**: https://github.com/awsugmdu/scd-agent-app/issues
- **AWS UG Madurai**: https://awsugmdu.in
- **Event Website**: https://scd.awsugmdu.in

---

## 📝 License

MIT License - See LICENSE file for details

**Built with ❤️ by AWS User Group Madurai**

