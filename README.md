# AWS SCD (South TN) Chatbot PWA

A progressive web app providing an AI-powered assistant for AWS Student Community Day South Tamil Nadu.

**Built with:**
- 🧠 [Strands Agents SDK](https://strandsagents.com) - AI Agent framework
- ☁️ [Amazon Bedrock AgentCore](https://aws.amazon.com/bedrock/agentcore/) - Serverless agent runtime
- 🤖 Claude 3.5 Sonnet via Amazon Bedrock
- 📱 Progressive Web App with offline support

**Developed by:** [AWS User Group Madurai](https://awsugmdu.in)

---

## 🎯 Features

### Event Chatbot (RAG-powered)
- ✅ Answers questions about AWS SCD South TN using official website content
- ✅ Real-time web scraping with domain restrictions
- ✅ Streaming responses with token-by-token rendering
- ✅ Built-in safety guardrails (anti-jailbreak, NSFW filtering)
- ✅ Citation-backed answers with source links

### PWA Capabilities
- ✅ Installable on mobile/desktop
- ✅ Offline shell with online inference
- ✅ Dark/light theme
- ✅ Mobile-first responsive design
- ✅ Service worker caching

### Cost Optimization
- ✅ Serverless architecture (pay-per-use)
- ✅ Efficient token usage with streaming
- ✅ Cached responses for common queries
- ✅ ARM64 containers for better price-performance
- ✅ CloudFront caching for static assets

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     CloudFront + S3                         │
│                  (Static PWA Hosting)                       │
└────────────────────┬────────────────────────────────────────┘
                     │
                     │ HTTPS
                     │
┌────────────────────▼────────────────────────────────────────┐
│                  API Gateway                                │
│              (WebSocket + REST)                             │
└────────────────────┬────────────────────────────────────────┘
                     │
                     │
┌────────────────────▼────────────────────────────────────────┐
│           Amazon Bedrock AgentCore Runtime                  │
│         (Serverless Agent Orchestration)                    │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐  │
│  │         Strands Agent (Python)                      │  │
│  │  - Event Domain Expert                              │  │
│  │  - Web Scraping Tool (scd.awsugmdu.in)             │  │
│  │  - Safety Guardrails                                │  │
│  │  - Response Streaming                               │  │
│  └─────────────────────────────────────────────────────┘  │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      │
        ┌─────────────┴─────────────┐
        │                           │
┌───────▼────────┐         ┌────────▼────────┐
│  Amazon        │         │  CloudWatch     │
│  Bedrock       │         │  Logs/Metrics   │
│  (Claude 3.5)  │         │  X-Ray Traces   │
└────────────────┘         └─────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.11+**
- **Node.js 18+** (for CDK)
- **AWS Account** with Bedrock access
- **Docker** (for local testing)
- **AWS CLI** configured

### 1. Install Dependencies

```bash
# Backend (Python)
cd backend
pip install -r requirements.txt

# Infrastructure (CDK)
cd ../infrastructure/cdk
npm install
```

### 2. Enable Bedrock Models

```bash
# Enable Claude 3.5 Sonnet in your AWS account
aws bedrock list-foundation-models --region us-east-1 \
  --query 'modelSummaries[?contains(modelId, `claude-3-5-sonnet`)]'
```

Go to AWS Console → Bedrock → Model access → Enable Claude 3.5 Sonnet

### 3. Local Development

```bash
# Test agent locally
cd backend
python agent.py

# In another terminal, test the endpoint
curl -X POST http://localhost:8080/invocations \
  -H "Content-Type: application/json" \
  -d '{"input": {"prompt": "What is AWS SCD South TN?"}}'
```

### 4. Deploy to AgentCore

```bash
# Option A: Quick deploy with Starter Toolkit
cd backend
pip install bedrock-agentcore-starter-toolkit
agentcore configure --entrypoint agent.py
agentcore launch

# Option B: Full deployment with CDK
cd ../infrastructure/cdk
cdk bootstrap  # First time only
cdk deploy --all
```

### 5. Deploy Frontend

```bash
cd ../../scripts
./deploy-frontend.sh
```

---

## 📁 Project Structure

```
scd-agent-app/
├── frontend/                    # PWA Static Files
│   ├── index.html              # Main app shell
│   ├── manifest.json           # PWA manifest
│   ├── sw.js                   # Service Worker
│   ├── css/
│   │   └── styles.css          # Custom styles
│   ├── js/
│   │   ├── app.js              # App initialization
│   │   ├── chat.js             # Chat interface
│   │   └── theme.js            # Theme management
│   └── assets/
│       ├── icons/              # PWA icons
│       └── offline.html        # Offline page
│
├── backend/                     # Strands Agent
│   ├── agent.py                # Main agent (AgentCore entrypoint)
│   ├── tools/
│   │   ├── web_scraper.py     # Website scraping tool
│   │   ├── rag_tool.py        # RAG search tool
│   │   └── guardrails.py      # Safety filters
│   ├── config/
│   │   └── settings.py         # Configuration
│   ├── requirements.txt        # Python deps
│   ├── Dockerfile              # ARM64 container
│   └── .env.example            # Environment template
│
├── infrastructure/              # IaC
│   └── cdk/
│       ├── app.py              # CDK app
│       ├── stacks/
│       │   ├── frontend_stack.py   # S3 + CloudFront
│       │   ├── agentcore_stack.py  # AgentCore deployment
│       │   └── api_stack.py        # API Gateway
│       ├── cdk.json
│       └── requirements.txt
│
├── scripts/                     # Deployment scripts
│   ├── deploy-frontend.sh
│   ├── deploy-backend.sh
│   └── test-local.sh
│
├── docs/                        # Documentation
│   ├── architecture.md
│   ├── deployment.md
│   └── cost-optimization.md
│
├── .gitignore
├── README.md
└── LICENSE
```

---

## 🔧 Configuration

### Environment Variables

Create `backend/.env`:

```bash
# AWS Configuration
AWS_REGION=us-east-1
AWS_ACCOUNT_ID=your-account-id

# Bedrock Configuration
BEDROCK_MODEL_ID=us.anthropic.claude-3-5-sonnet-20250219-v1:0
MAX_TOKENS=4096
TEMPERATURE=0.7

# Event Configuration
EVENT_WEBSITE_URL=https://scd.awsugmdu.in
ALLOWED_DOMAINS=scd.awsugmdu.in,awsugmdu.in

# Rate Limiting
RATE_LIMIT_PER_MINUTE=20
RATE_LIMIT_BURST=5

# Observability
ENABLE_XRAY_TRACING=true
LOG_LEVEL=INFO
```

---

## 💰 Cost Optimization Features

1. **Serverless Architecture**
   - No idle costs with AgentCore Runtime
   - Pay only for actual invocations

2. **ARM64 Containers**
   - 20% better price-performance vs x86
   - Lower compute costs

3. **Efficient Token Usage**
   - Streaming responses reduce perceived latency
   - Smart context management
   - Cached embeddings for common queries

4. **CloudFront Caching**
   - Static assets cached at edge
   - Reduced S3 requests
   - Lower data transfer costs

5. **Smart Scraping**
   - Domain allowlist prevents abuse
   - Rate limiting built-in
   - Cached scraping results

**Estimated Monthly Cost (1000 users, 10 queries/user):**
- AgentCore Runtime: ~$5-10
- Bedrock API (Claude): ~$30-50
- S3 + CloudFront: ~$2-5
- **Total: ~$40-65/month**

---

## 🔒 Security Features

### Input Validation
- ✅ Prompt injection detection
- ✅ Jailbreak attempt filtering
- ✅ NSFW content blocking
- ✅ Rate limiting per IP

### Domain Restrictions
- ✅ Web scraping limited to `scd.awsugmdu.in`
- ✅ No arbitrary URL access
- ✅ robots.txt compliance

### Data Privacy
- ✅ No user accounts/PII storage
- ✅ Stateless sessions
- ✅ CloudWatch logs with PII redaction
- ✅ HTTPS everywhere

### AWS Security
- ✅ IAM least-privilege roles
- ✅ Encrypted data at rest (S3, CloudWatch)
- ✅ VPC endpoints for Bedrock (optional)
- ✅ AWS WAF on CloudFront (optional)

---

## 📊 Monitoring & Observability

### CloudWatch Metrics
- Request count & latency
- Token usage per request
- Error rates
- Cost tracking

### X-Ray Tracing
- End-to-end request tracing
- AgentCore runtime spans
- Bedrock API call timing
- Tool execution traces

### CloudWatch Logs Insights Queries

```sql
-- Average response time
fields @timestamp, @message
| filter @message like /response_time/
| stats avg(response_time) by bin(5m)

-- Error analysis
fields @timestamp, @message, error_type
| filter @type = "ERROR"
| stats count() by error_type

-- Token usage tracking
fields @timestamp, input_tokens, output_tokens
| stats sum(input_tokens + output_tokens) as total_tokens by bin(1h)
```

---

## 🧪 Testing

### Unit Tests
```bash
cd backend
pytest tests/
```

### Integration Tests
```bash
cd backend
pytest tests/integration/ --agentcore-url=<your-agent-url>
```

### Load Testing
```bash
cd scripts
./load-test.sh <agent-url> <num-requests>
```

---

## 🚢 Deployment

### Production Checklist

- [ ] Bedrock models enabled in production region
- [ ] CloudWatch Transaction Search enabled
- [ ] Custom domain configured (Route 53)
- [ ] SSL certificate provisioned (ACM)
- [ ] WAF rules configured (optional)
- [ ] Budget alerts configured
- [ ] Backup/DR plan documented
- [ ] Load testing completed
- [ ] Security scan passed (CDK Nag)
- [ ] Cost optimization review done

### CI/CD Pipeline

See `docs/deployment.md` for GitHub Actions / CodePipeline setup.

---

## 📖 Documentation

- [Architecture Deep Dive](docs/architecture.md)
- [Deployment Guide](docs/deployment.md)
- [Cost Optimization](docs/cost-optimization.md)
- [API Reference](docs/api-reference.md)

---

## 🤝 Contributing

This is an open-source project by AWS User Group Madurai. Contributions welcome!

1. Fork the repo
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a PR

---

## 📜 License

MIT License - see [LICENSE](LICENSE)

---

## 🙏 Acknowledgments

- **Strands Agents SDK** - Excellent agent framework
- **Amazon Bedrock AgentCore** - Serverless agent runtime
- **AWS User Group Madurai** - Community support
- **Anthropic Claude** - Powerful LLM

---

## 📞 Support

- **Event Website:** https://scd.awsugmdu.in
- **AWS UG Madurai:** https://awsugmdu.in
- **Issues:** [GitHub Issues](https://github.com/awsugmdu/scd-agent-app/issues)

---

**Built with ❤️ by AWS User Group Madurai**

