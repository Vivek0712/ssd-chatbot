import * as cdk from 'aws-cdk-lib';
import * as ecr from 'aws-cdk-lib/aws-ecr';
import * as iam from 'aws-cdk-lib/aws-iam';
import { Construct } from 'constructs';

export class BackendECRStack extends cdk.Stack {
  public readonly repository: ecr.Repository;
  public readonly agentRuntimeRole: iam.Role;

  constructor(scope: Construct, id: string, props?: cdk.StackProps) {
    super(scope, id, props);

    // =========================================================================
    // ECR Repository for Agent Container
    // =========================================================================
    this.repository = new ecr.Repository(this, 'AgentRepository', {
      repositoryName: 'scd-assistant-agent',
      imageScanOnPush: true,
      imageTagMutability: ecr.TagMutability.MUTABLE,
      removalPolicy: cdk.RemovalPolicy.RETAIN, // Keep repository on stack deletion
      lifecycleRules: [
        {
          description: 'Keep last 10 images',
          maxImageCount: 10,
          rulePriority: 1,
        },
        {
          description: 'Remove untagged images after 7 days',
          maxImageAge: cdk.Duration.days(7),
          rulePriority: 2,
          tagStatus: ecr.TagStatus.UNTAGGED,
        },
      ],
    });

    // =========================================================================
    // IAM Role for AgentCore Runtime
    // =========================================================================
    this.agentRuntimeRole = new iam.Role(this, 'AgentRuntimeRole', {
      assumedBy: new iam.ServicePrincipal('bedrock-agentcore.amazonaws.com'),
      roleName: 'SCD-AssistantAgentRuntimeRole',
      description: 'IAM role for AWS SCD Assistant AgentCore runtime',
      maxSessionDuration: cdk.Duration.hours(1),
    });

    // Grant permissions to pull from ECR
    this.repository.grantPull(this.agentRuntimeRole);

    // Grant permissions to invoke Bedrock models
    this.agentRuntimeRole.addToPolicy(
      new iam.PolicyStatement({
        effect: iam.Effect.ALLOW,
        actions: [
          'bedrock:InvokeModel',
          'bedrock:InvokeModelWithResponseStream',
        ],
        resources: [
          // Claude 3.5 Sonnet
          `arn:aws:bedrock:${this.region}::foundation-model/anthropic.claude-3-5-sonnet-*`,
          `arn:aws:bedrock:us-east-1::foundation-model/us.anthropic.claude-3-5-sonnet-*`,
        ],
      })
    );

    // Grant permissions for CloudWatch Logs
    this.agentRuntimeRole.addToPolicy(
      new iam.PolicyStatement({
        effect: iam.Effect.ALLOW,
        actions: [
          'logs:CreateLogGroup',
          'logs:CreateLogStream',
          'logs:PutLogEvents',
        ],
        resources: [
          `arn:aws:logs:${this.region}:${this.account}:log-group:/aws/bedrock-agentcore/*`,
        ],
      })
    );

    // Grant permissions for X-Ray tracing
    this.agentRuntimeRole.addToPolicy(
      new iam.PolicyStatement({
        effect: iam.Effect.ALLOW,
        actions: [
          'xray:PutTraceSegments',
          'xray:PutTelemetryRecords',
        ],
        resources: ['*'],
      })
    );

    // Optional: Grant permissions for Bedrock Guardrails (if used)
    this.agentRuntimeRole.addToPolicy(
      new iam.PolicyStatement({
        effect: iam.Effect.ALLOW,
        actions: [
          'bedrock:ApplyGuardrail',
        ],
        resources: [
          `arn:aws:bedrock:${this.region}:${this.account}:guardrail/*`,
        ],
      })
    );

    // =========================================================================
    // Outputs
    // =========================================================================
    new cdk.CfnOutput(this, 'RepositoryUri', {
      value: this.repository.repositoryUri,
      description: 'ECR repository URI',
      exportName: 'SCD-Assistant-ECR-URI',
    });

    new cdk.CfnOutput(this, 'RepositoryName', {
      value: this.repository.repositoryName,
      description: 'ECR repository name',
    });

    new cdk.CfnOutput(this, 'AgentRuntimeRoleArn', {
      value: this.agentRuntimeRole.roleArn,
      description: 'IAM role ARN for AgentCore runtime',
      exportName: 'SCD-Assistant-Runtime-Role-ARN',
    });

    new cdk.CfnOutput(this, 'DeploymentInstructions', {
      value: 'Use bedrock-agentcore-starter-toolkit or boto3 to deploy',
      description: 'Next steps for deployment',
    });
  }
}

