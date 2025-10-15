#!/usr/bin/env python3

"""
Test script for AWS SCD Assistant Agent
Tests both local and deployed AgentCore endpoints
"""

import boto3
import json
import sys
import os
from pathlib import Path

# Colors for output
class Colors:
    BLUE = '\033[0;34m'
    GREEN = '\033[0;32m'
    YELLOW = '\033[1;33m'
    RED = '\033[0;31m'
    NC = '\033[0m'  # No Color

def test_local_agent():
    """Test locally running agent"""
    import requests
    
    print(f"{Colors.BLUE}Testing local agent...{Colors.NC}")
    
    try:
        response = requests.post(
            'http://localhost:8080/invocations',
            headers={'Content-Type': 'application/json'},
            json={
                'input': {
                    'prompt': 'What is AWS Student Community Day South TN?'
                }
            },
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"{Colors.GREEN}✓ Local agent responded successfully{Colors.NC}")
            print("\nResponse:")
            print(json.dumps(result, indent=2))
            return True
        else:
            print(f"{Colors.RED}✗ Local agent returned status {response.status_code}{Colors.NC}")
            print(response.text)
            return False
            
    except requests.exceptions.ConnectionError:
        print(f"{Colors.YELLOW}⚠ Local agent not running{Colors.NC}")
        print("Start it with: cd backend && python agent.py")
        return False
    except Exception as e:
        print(f"{Colors.RED}✗ Error: {e}{Colors.NC}")
        return False

def test_agentcore_deployment(agent_arn=None):
    """Test deployed AgentCore agent"""
    print(f"{Colors.BLUE}Testing AgentCore deployment...{Colors.NC}")
    
    # Try to get agent ARN from file if not provided
    if not agent_arn:
        project_root = Path(__file__).parent.parent
        arn_file = project_root / '.agent-arn'
        if arn_file.exists():
            agent_arn = arn_file.read_text().strip()
    
    if not agent_arn:
        print(f"{Colors.RED}✗ Agent ARN not provided and not found in .agent-arn{Colors.NC}")
        print("Usage: python test-agent.py <agent-runtime-arn>")
        return False
    
    print(f"Agent ARN: {agent_arn}")
    
    try:
        client = boto3.client('bedrock-agentcore')
        
        # Generate a session ID
        import time
        session_id = f"test-session-{int(time.time())}-{os.urandom(8).hex()}"
        
        payload = json.dumps({
            'input': {
                'prompt': 'What is AWS Student Community Day South TN?',
                'session_id': session_id
            }
        })
        
        response = client.invoke_agent_runtime(
            agentRuntimeArn=agent_arn,
            runtimeSessionId=session_id,
            payload=payload.encode(),
            qualifier='DEFAULT'
        )
        
        # Read response
        response_body = response['response'].read()
        result = json.loads(response_body)
        
        print(f"{Colors.GREEN}✓ AgentCore agent responded successfully{Colors.NC}")
        print("\nResponse:")
        print(json.dumps(result, indent=2))
        return True
        
    except Exception as e:
        print(f"{Colors.RED}✗ Error: {e}{Colors.NC}")
        return False

def main():
    """Main test function"""
    print(f"{Colors.BLUE}========================================{Colors.NC}")
    print(f"{Colors.BLUE}AWS SCD Assistant - Agent Testing{Colors.NC}")
    print(f"{Colors.BLUE}========================================{Colors.NC}\n")
    
    # Test local agent first
    local_success = test_local_agent()
    print()
    
    # Test deployed agent
    agent_arn = sys.argv[1] if len(sys.argv) > 1 else None
    deployed_success = test_agentcore_deployment(agent_arn)
    print()
    
    # Summary
    print(f"{Colors.BLUE}========================================{Colors.NC}")
    print(f"{Colors.BLUE}Test Summary{Colors.NC}")
    print(f"{Colors.BLUE}========================================{Colors.NC}")
    print(f"Local Agent:    {'✓ PASS' if local_success else '✗ FAIL'}")
    print(f"Deployed Agent: {'✓ PASS' if deployed_success else '✗ FAIL'}")
    print()
    
    return 0 if (local_success or deployed_success) else 1

if __name__ == '__main__':
    sys.exit(main())

