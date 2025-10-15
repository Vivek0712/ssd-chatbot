"""
AWS SCD South TN Event Chatbot Agent
Built with Strands Agents SDK + Amazon Bedrock AgentCore

This agent provides information about AWS Student Community Day South TN
using real-time web scraping and RAG capabilities.
"""

import os
import sys
from typing import Optional, Dict, Any
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from strands import Agent, tool, ToolContext
from strands.bedrock import BedrockClient

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from tools.web_scraper import WebScraperTool
from tools.guardrails import GuardrailsFilter
from config.settings import Settings

# Initialize configuration
settings = Settings()

# Initialize BedrockAgentCore app
app = BedrockAgentCoreApp()

# Initialize Bedrock client with cost-optimized settings
bedrock_client = BedrockClient(
    model_id=settings.MODEL_ID,
    region=settings.AWS_REGION,
    temperature=settings.TEMPERATURE,
    max_tokens=settings.MAX_TOKENS,
)

# Initialize tools
web_scraper = WebScraperTool(
    allowed_domains=settings.ALLOWED_DOMAINS,
    user_agent=settings.USER_AGENT
)
guardrails = GuardrailsFilter(
    bedrock_client=bedrock_client,
    enable_jailbreak_detection=True,
    enable_nsfw_detection=True
)

# System prompt for the agent
SYSTEM_PROMPT = """You are an AI assistant for AWS Student Community Day South Tamil Nadu (AWS SCD South TN).

Your primary role is to answer questions about the AWS SCD South TN event by searching the official event website.

**Your Responsibilities:**
1. Answer questions about:
   - Event date, time, and schedule
   - Venue location and directions
   - Speakers and their sessions
   - Registration process and tickets
   - Event agenda and tracks
   - Code of conduct
   - Sponsors and partners
   - Contact information

2. **ALWAYS cite your sources** with URL references when providing information
3. Use the web scraping tool to get real-time information from the official website
4. If information is not found on the website, clearly state that
5. Be friendly, concise, and helpful

**Strict Rules:**
- ✅ ONLY answer questions about AWS SCD South TN event
- ✅ ALWAYS cite sources from the official website
- ✅ Use the search_event_website tool for all event queries
- ❌ REFUSE questions about:
  - Other events or conferences
  - General AWS technical help (redirect to AWS documentation)
  - Personal advice unrelated to the event
  - Coding problems or debugging
  - Political, religious, or controversial topics

**Response Format:**
When answering:
1. Provide clear, concise information
2. Include relevant details (dates, times, locations)
3. Add source citations as: "Source: [URL]"
4. Suggest related queries if helpful

**If asked out-of-scope questions:**
Respond: "I can only help with AWS Student Community Day South TN event information. For [topic], please visit [appropriate resource]."

**Examples:**

User: "When is the event?"
Assistant: "AWS Student Community Day South TN is scheduled for [date] from [start time] to [end time]. 
Source: https://scd.awsugmdu.in/schedule"

User: "How do I fix my Lambda function?"
Assistant: "I specialize in AWS SCD South TN event information only. For technical AWS help, please visit:
- AWS Documentation: https://docs.aws.amazon.com
- AWS re:Post: https://repost.aws"
"""


class EventAgent:
    """
    Main Event Chatbot Agent for AWS SCD South TN
    """
    
    def __init__(self):
        # Define tools as instance methods to access web_scraper
        @tool(context=True)
        def search_event_website(query: str, tool_context: ToolContext) -> str:
            """
            Search the official AWS SCD South TN website for information.
            
            This tool scrapes and searches the event website to find relevant
            information about the event.
            
            Args:
                query: The search query to find event information (e.g., "event schedule", 
                       "venue location", "speaker list")
            
            Returns:
                Relevant information from the event website with source citations
            """
            # Pre-flight guardrails check
            if not guardrails.is_safe_query(query):
                return "I cannot process that query. Please ask about the AWS SCD South TN event."
            
            # Get invocation state for context
            session_id = tool_context.invocation_state.get("session_id", "default")
            
            try:
                # Search the event website
                results = web_scraper.search(
                    query=query,
                    max_results=3
                )
                
                if not results:
                    return (
                        "I couldn't find specific information about that on the event website. "
                        "Could you rephrase your question or try asking about:\n"
                        "- Event date and schedule\n"
                        "- Venue location\n"
                        "- Speakers and sessions\n"
                        "- Registration process"
                    )
                
                # Format results with citations
                formatted_results = []
                for idx, result in enumerate(results, 1):
                    formatted_results.append(
                        f"**Result {idx}:**\n"
                        f"{result['content']}\n\n"
                        f"*Source: {result['url']}*"
                    )
                
                return "\n\n---\n\n".join(formatted_results)
                
            except Exception as e:
                app.logger.error(f"Web scraping error: {e}")
                return (
                    "I encountered an error while searching the event website. "
                    "Please try again or visit https://scd.awsugmdu.in directly."
                )
        
        @tool(context=True)
        def get_event_quick_info(info_type: str, tool_context: ToolContext) -> str:
            """
            Get quick information about common event queries without full search.
            
            This is optimized for frequently asked questions to reduce latency.
            
            Args:
                info_type: Type of information requested. Options: "date", "venue", 
                          "registration", "contact", "website"
            
            Returns:
                Quick information about the requested topic
            """
            quick_info = {
                "date": "AWS Student Community Day South TN is typically held in [check website for exact date]. For the most current date, please visit: https://scd.awsugmdu.in",
                "venue": "The event venue details are available at: https://scd.awsugmdu.in/venue",
                "registration": "To register for the event, please visit: https://scd.awsugmdu.in/register",
                "contact": "For event inquiries, contact AWS User Group Madurai via: https://awsugmdu.in/contact",
                "website": "Official event website: https://scd.awsugmdu.in\nAWS UG Madurai: https://awsugmdu.in"
            }
            
            info = quick_info.get(info_type.lower())
            if info:
                return info
            else:
                return "Please specify what information you need: date, venue, registration, contact, or website."
        
        # Create the agent with tools
        self.agent = Agent(
            name="EventAssistant",
            model=bedrock_client,
            system_prompt=SYSTEM_PROMPT,
            tools=[search_event_website, get_event_quick_info],
            max_iterations=3,  # Limit iterations for cost control
        )
    
    def invoke(self, prompt: str, session_id: str = "default") -> Dict[str, Any]:
        """
        Synchronous invocation
        
        Args:
            prompt: User's question
            session_id: Session identifier for context
            
        Returns:
            Agent response
        """
        # Pre-flight safety check
        if not guardrails.is_safe_input(prompt):
            return {
                "message": "I cannot respond to that. Please ask about the AWS SCD South TN event.",
                "safe": False
            }
        
        try:
            # Invoke agent with session context
            response = self.agent(prompt, session_id=session_id)
            
            return {
                "message": response.message,
                "safe": True
            }
            
        except Exception as e:
            app.logger.error(f"Agent invocation error: {e}")
            return {
                "message": "I encountered an error processing your request. Please try again.",
                "error": str(e),
                "safe": True
            }
    
    async def invoke_async(self, prompt: str, session_id: str = "default"):
        """
        Asynchronous streaming invocation
        
        Args:
            prompt: User's question
            session_id: Session identifier for context
            
        Yields:
            Streaming events from the agent
        """
        # Pre-flight safety check
        if not guardrails.is_safe_input(prompt):
            yield {
                "type": "text",
                "text": "I cannot respond to that. Please ask about the AWS SCD South TN event."
            }
            return
        
        try:
            # Stream agent response
            async for event in self.agent.stream_async(prompt, session_id=session_id):
                yield event
                
        except Exception as e:
            app.logger.error(f"Agent streaming error: {e}")
            yield {
                "type": "error",
                "error": str(e)
            }


# Initialize the agent
event_agent = EventAgent()


# AgentCore entrypoint for non-streaming
@app.entrypoint
def invoke(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    AgentCore entrypoint for synchronous invocation
    
    Payload format:
    {
        "input": {
            "prompt": "user question",
            "session_id": "optional-session-id"
        }
    }
    """
    try:
        # Extract input
        input_data = payload.get("input", {})
        prompt = input_data.get("prompt", "")
        session_id = input_data.get("session_id", "default")
        
        if not prompt:
            return {
                "output": {
                    "message": "Please provide a prompt in the input.",
                    "error": "No prompt provided"
                }
            }
        
        # Invoke agent
        result = event_agent.invoke(prompt, session_id)
        
        # Format response
        return {
            "output": {
                "message": {
                    "role": "assistant",
                    "content": [
                        {"text": result["message"]}
                    ]
                },
                "safe": result.get("safe", True)
            }
        }
        
    except Exception as e:
        app.logger.error(f"Entrypoint error: {e}")
        return {
            "output": {
                "message": {
                    "role": "assistant",
                    "content": [
                        {"text": f"An error occurred: {str(e)}"}
                    ]
                },
                "error": str(e)
            }
        }


# AgentCore entrypoint for streaming
@app.entrypoint
async def invoke_stream(payload: Dict[str, Any]):
    """
    AgentCore entrypoint for streaming invocation
    
    Yields streaming events
    """
    try:
        # Extract input
        input_data = payload.get("input", {})
        prompt = input_data.get("prompt", "")
        session_id = input_data.get("session_id", "default")
        
        if not prompt:
            yield {"error": "No prompt provided"}
            return
        
        # Stream agent response
        async for event in event_agent.invoke_async(prompt, session_id):
            # Format streaming event
            if event.get("type") == "text_delta":
                yield {
                    "type": "content_block_delta",
                    "delta": {"text": event.get("text", "")}
                }
            elif event.get("type") == "message_complete":
                yield {
                    "type": "message_complete"
                }
            else:
                yield event
                
    except Exception as e:
        app.logger.error(f"Streaming entrypoint error: {e}")
        yield {"error": str(e)}


# For local testing
if __name__ == "__main__":
    import asyncio
    
    print("🚀 Starting AWS SCD Assistant (local mode)")
    print(f"📍 Event website: {settings.EVENT_WEBSITE_URL}")
    print(f"🤖 Model: {settings.MODEL_ID}")
    print(f"🌐 Allowed domains: {settings.ALLOWED_DOMAINS}")
    print("\n" + "="*60 + "\n")
    
    # Test synchronous invocation
    print("Testing synchronous invocation...")
    test_query = "What is AWS SCD South TN?"
    result = event_agent.invoke(test_query)
    print(f"Q: {test_query}")
    print(f"A: {result['message']}\n")
    
    # Test streaming invocation
    async def test_streaming():
        print("Testing streaming invocation...")
        test_query = "Tell me about the event venue"
        print(f"Q: {test_query}")
        print("A: ", end="", flush=True)
        
        async for event in event_agent.invoke_async(test_query):
            if event.get("type") == "text_delta":
                print(event.get("text", ""), end="", flush=True)
        print("\n")
    
    asyncio.run(test_streaming())
    
    # Start the HTTP server
    print("\n" + "="*60)
    print("Starting AgentCore HTTP server on http://localhost:8080")
    print("Test with: curl -X POST http://localhost:8080/invocations \\")
    print('  -H "Content-Type: application/json" \\')
    print('  -d \'{"input": {"prompt": "What is AWS SCD South TN?"}}\'')
    print("="*60 + "\n")
    
    app.run()

