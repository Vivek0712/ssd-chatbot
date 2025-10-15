"""
Configuration settings for AWS SCD Assistant
Loads from environment variables with sensible defaults
"""

import os
from typing import List
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings:
    """Application settings with environment variable support"""
    
    # =========================================================================
    # AWS Configuration
    # =========================================================================
    AWS_REGION: str = os.getenv("AWS_REGION", "us-east-1")
    AWS_ACCOUNT_ID: str = os.getenv("AWS_ACCOUNT_ID", "")
    
    # =========================================================================
    # Bedrock Model Configuration
    # =========================================================================
    MODEL_ID: str = os.getenv(
        "BEDROCK_MODEL_ID",
        "us.anthropic.claude-3-5-sonnet-20250219-v1:0"  # Latest Claude 3.5 Sonnet
    )
    
    # Cost-optimized token settings
    MAX_TOKENS: int = int(os.getenv("MAX_TOKENS", "2048"))  # Reduced for cost
    TEMPERATURE: float = float(os.getenv("TEMPERATURE", "0.7"))
    TOP_P: float = float(os.getenv("TOP_P", "0.9"))
    
    # =========================================================================
    # Event Website Configuration
    # =========================================================================
    EVENT_WEBSITE_URL: str = os.getenv(
        "EVENT_WEBSITE_URL",
        "https://scd.awsugmdu.in"
    )
    
    ALLOWED_DOMAINS: List[str] = [
        domain.strip() 
        for domain in os.getenv(
            "ALLOWED_DOMAINS",
            "scd.awsugmdu.in,awsugmdu.in"
        ).split(",")
    ]
    
    # =========================================================================
    # Web Scraping Configuration
    # =========================================================================
    USER_AGENT: str = os.getenv(
        "USER_AGENT",
        "AWS-SCD-Assistant/1.0 (Event Information Bot; +https://scd.awsugmdu.in)"
    )
    
    SCRAPING_CACHE_TTL: int = int(os.getenv("SCRAPING_CACHE_TTL", "3600"))  # 1 hour
    SCRAPING_RATE_LIMIT: float = float(os.getenv("SCRAPING_RATE_LIMIT", "1.0"))  # seconds
    
    # =========================================================================
    # Rate Limiting
    # =========================================================================
    RATE_LIMIT_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "20"))
    RATE_LIMIT_BURST: int = int(os.getenv("RATE_LIMIT_BURST", "5"))
    
    # =========================================================================
    # Safety & Guardrails
    # =========================================================================
    ENABLE_JAILBREAK_DETECTION: bool = os.getenv(
        "ENABLE_JAILBREAK_DETECTION", "true"
    ).lower() == "true"
    
    ENABLE_NSFW_DETECTION: bool = os.getenv(
        "ENABLE_NSFW_DETECTION", "true"
    ).lower() == "true"
    
    ENABLE_BEDROCK_GUARDRAILS: bool = os.getenv(
        "ENABLE_BEDROCK_GUARDRAILS", "false"
    ).lower() == "true"
    
    BEDROCK_GUARDRAIL_ID: str = os.getenv("BEDROCK_GUARDRAIL_ID", "")
    BEDROCK_GUARDRAIL_VERSION: str = os.getenv("BEDROCK_GUARDRAIL_VERSION", "DRAFT")
    
    # =========================================================================
    # Observability
    # =========================================================================
    ENABLE_XRAY_TRACING: bool = os.getenv(
        "ENABLE_XRAY_TRACING", "true"
    ).lower() == "true"
    
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    ENABLE_CLOUDWATCH_METRICS: bool = os.getenv(
        "ENABLE_CLOUDWATCH_METRICS", "true"
    ).lower() == "true"
    
    # =========================================================================
    # Agent Configuration
    # =========================================================================
    AGENT_MAX_ITERATIONS: int = int(os.getenv("AGENT_MAX_ITERATIONS", "3"))
    AGENT_TIMEOUT_SECONDS: int = int(os.getenv("AGENT_TIMEOUT_SECONDS", "30"))
    
    # =========================================================================
    # API Configuration
    # =========================================================================
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "8080"))
    API_WORKERS: int = int(os.getenv("API_WORKERS", "1"))
    
    # =========================================================================
    # CORS Configuration
    # =========================================================================
    CORS_ORIGINS: List[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:3000,http://localhost:8000"
        ).split(",")
    ]
    
    # =========================================================================
    # Development/Debug
    # =========================================================================
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    
    # =========================================================================
    # Cost Optimization Flags
    # =========================================================================
    ENABLE_RESPONSE_CACHING: bool = os.getenv(
        "ENABLE_RESPONSE_CACHING", "true"
    ).lower() == "true"
    
    RESPONSE_CACHE_TTL: int = int(os.getenv("RESPONSE_CACHE_TTL", "300"))  # 5 minutes
    
    USE_ARM64: bool = os.getenv("USE_ARM64", "true").lower() == "true"
    
    @classmethod
    def validate(cls) -> bool:
        """
        Validate required settings
        
        Returns:
            True if all required settings are present
        """
        required_settings = []
        
        # Check required settings
        if not cls.EVENT_WEBSITE_URL:
            required_settings.append("EVENT_WEBSITE_URL")
        
        if not cls.ALLOWED_DOMAINS:
            required_settings.append("ALLOWED_DOMAINS")
        
        if required_settings:
            raise ValueError(
                f"Missing required settings: {', '.join(required_settings)}\n"
                f"Please set these environment variables."
            )
        
        return True
    
    @classmethod
    def get_cost_estimate(cls) -> Dict[str, str]:
        """
        Get estimated monthly costs based on configuration
        
        Returns:
            Dictionary with cost estimates
        """
        # Rough cost estimates (as of 2025)
        claude_35_sonnet_input_cost = 3.00 / 1_000_000  # $3 per 1M tokens
        claude_35_sonnet_output_cost = 15.00 / 1_000_000  # $15 per 1M tokens
        
        # Assume 1000 users, 10 queries each, average 500 input + 300 output tokens
        estimated_monthly_tokens_input = 1000 * 10 * 500
        estimated_monthly_tokens_output = 1000 * 10 * 300
        
        bedrock_cost = (
            (estimated_monthly_tokens_input * claude_35_sonnet_input_cost) +
            (estimated_monthly_tokens_output * claude_35_sonnet_output_cost)
        )
        
        return {
            "bedrock_api": f"${bedrock_cost:.2f}",
            "agentcore_runtime": "$5-10 (pay per use)",
            "s3_cloudfront": "$2-5",
            "cloudwatch_xray": "$1-3",
            "total_estimated": f"${bedrock_cost + 20:.2f} - ${bedrock_cost + 30:.2f}"
        }
    
    @classmethod
    def print_config(cls):
        """Print current configuration (for debugging)"""
        print("="*60)
        print("AWS SCD Assistant Configuration")
        print("="*60)
        print(f"Environment: {cls.ENVIRONMENT}")
        print(f"AWS Region: {cls.AWS_REGION}")
        print(f"Model: {cls.MODEL_ID}")
        print(f"Max Tokens: {cls.MAX_TOKENS}")
        print(f"Temperature: {cls.TEMPERATURE}")
        print(f"Event URL: {cls.EVENT_WEBSITE_URL}")
        print(f"Allowed Domains: {', '.join(cls.ALLOWED_DOMAINS)}")
        print(f"Jailbreak Detection: {cls.ENABLE_JAILBREAK_DETECTION}")
        print(f"NSFW Detection: {cls.ENABLE_NSFW_DETECTION}")
        print(f"X-Ray Tracing: {cls.ENABLE_XRAY_TRACING}")
        print(f"Log Level: {cls.LOG_LEVEL}")
        print(f"Rate Limit: {cls.RATE_LIMIT_PER_MINUTE}/min")
        print("="*60)
        
        # Print cost estimate
        costs = cls.get_cost_estimate()
        print("\nEstimated Monthly Costs (1000 users, 10 queries each):")
        print(f"  Bedrock API: {costs['bedrock_api']}")
        print(f"  AgentCore: {costs['agentcore_runtime']}")
        print(f"  S3 + CloudFront: {costs['s3_cloudfront']}")
        print(f"  CloudWatch + X-Ray: {costs['cloudwatch_xray']}")
        print(f"  Total: {costs['total_estimated']}")
        print("="*60 + "\n")


# Validate settings on import (in production)
if os.getenv("ENVIRONMENT", "development") == "production":
    Settings.validate()

