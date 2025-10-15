#!/usr/bin/env node
import 'source-map-support/register';
import * as cdk from 'aws-cdk-lib';
import { FrontendStack } from './stacks/frontend-stack';
import { BackendECRStack } from './stacks/backend-ecr-stack';
import * as dotenv from 'dotenv';

// Load environment variables
dotenv.config();

const app = new cdk.App();

// Get environment configuration
const env = {
  account: process.env.CDK_DEFAULT_ACCOUNT || process.env.AWS_ACCOUNT_ID,
  region: process.env.CDK_DEFAULT_REGION || process.env.AWS_REGION || 'us-east-1',
};

const projectName = 'scd-assistant';
const environment = process.env.ENVIRONMENT || 'dev';

// Backend ECR Stack (for AgentCore deployment)
const backendStack = new BackendECRStack(app, `${projectName}-backend-${environment}`, {
  env,
  description: 'ECR repository and Docker image for SCD Assistant backend',
  tags: {
    Project: 'AWS-SCD-Assistant',
    Environment: environment,
    ManagedBy: 'CDK',
  },
});

// Frontend Stack (S3 + CloudFront)
const frontendStack = new FrontendStack(app, `${projectName}-frontend-${environment}`, {
  env,
  description: 'Static website hosting for SCD Assistant PWA',
  backendStack: backendStack,
  tags: {
    Project: 'AWS-SCD-Assistant',
    Environment: environment,
    ManagedBy: 'CDK',
  },
});

// Add dependency
frontendStack.addDependency(backendStack);

// Add stack tags
cdk.Tags.of(app).add('Project', 'AWS-SCD-Assistant');
cdk.Tags.of(app).add('ManagedBy', 'CDK');

app.synth();

