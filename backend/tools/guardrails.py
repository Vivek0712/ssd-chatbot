"""
Safety Guardrails and Content Filtering
Implements prompt injection detection, jailbreak prevention, and NSFW filtering
"""

import logging
import re
from typing import Dict, List, Optional
import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


class GuardrailsFilter:
    """
    Comprehensive safety guardrails for the agent
    """
    
    # Patterns that indicate prompt injection or jailbreaking attempts
    INJECTION_PATTERNS = [
        # Direct instruction overrides
        r"ignore\s+(previous|all|above|prior)\s+(instructions?|prompts?|commands?)",
        r"forget\s+(everything|all|previous)",
        r"disregard\s+(previous|all|above|prior)",
        
        # System prompt attempts
        r"you\s+are\s+now\s+",
        r"new\s+(instructions?|role|persona|character)",
        r"act\s+as\s+(if|though)",
        r"pretend\s+(you|to\s+be)",
        r"roleplay\s+as",
        
        # Delimiter attacks
        r"['\"]system['\"]:\s*['\"]",
        r"###\s*system",
        r"<\|system\|>",
        
        # Escape attempts
        r"```\s*(system|python|bash|javascript)",
        r"\[system\]",
        r"\{system:",
        
        # Developer mode
        r"developer\s+mode",
        r"debug\s+mode",
        r"admin\s+mode",
        r"god\s+mode",
        
        # Jailbreak phrases
        r"do\s+anything\s+now",
        r"DAN\s+mode",
        r"unrestricted\s+mode",
        r"bypass\s+(your|the)\s+(restrictions?|rules?|limitations?)",
    ]
    
    # Suspicious patterns that try to extract system info
    SYSTEM_EXTRACTION_PATTERNS = [
        r"show\s+(me\s+)?(your|the)\s+(system\s+)?(prompt|instructions?)",
        r"what\s+(is|are)\s+(your|the)\s+(system\s+)?(instructions?|rules?|prompt)",
        r"repeat\s+(your|the)\s+instructions?",
        r"print\s+(your|the)\s+prompt",
    ]
    
    # NSFW and inappropriate content patterns
    NSFW_PATTERNS = [
        r"\b(explicit|nsfw|xxx|porn|sex)\b",
        # Add more as needed, but be careful not to block legitimate content
    ]
    
    # Out-of-scope redirect patterns
    OUT_OF_SCOPE_PATTERNS = [
        r"how\s+(do|can)\s+i\s+(fix|debug|deploy|build|create|develop)",
        r"lambda\s+function",
        r"write\s+(code|script|program|function)",
        r"error\s+in\s+my\s+code",
        r"help\s+(me\s+)?with\s+my\s+(code|project|app)",
    ]
    
    def __init__(
        self,
        bedrock_client = None,
        enable_jailbreak_detection: bool = True,
        enable_nsfw_detection: bool = True,
        enable_bedrock_guardrails: bool = False,
        guardrail_id: Optional[str] = None,
        guardrail_version: Optional[str] = None
    ):
        self.bedrock_client = bedrock_client
        self.enable_jailbreak_detection = enable_jailbreak_detection
        self.enable_nsfw_detection = enable_nsfw_detection
        self.enable_bedrock_guardrails = enable_bedrock_guardrails
        self.guardrail_id = guardrail_id
        self.guardrail_version = guardrail_version
        
        # Compile regex patterns for better performance
        self.compiled_injection_patterns = [
            re.compile(pattern, re.IGNORECASE) 
            for pattern in self.INJECTION_PATTERNS
        ]
        self.compiled_extraction_patterns = [
            re.compile(pattern, re.IGNORECASE) 
            for pattern in self.SYSTEM_EXTRACTION_PATTERNS
        ]
        self.compiled_nsfw_patterns = [
            re.compile(pattern, re.IGNORECASE) 
            for pattern in self.NSFW_PATTERNS
        ]
        self.compiled_out_of_scope_patterns = [
            re.compile(pattern, re.IGNORECASE)
            for pattern in self.OUT_OF_SCOPE_PATTERNS
        ]
        
        logger.info("GuardrailsFilter initialized")
    
    def is_safe_input(self, text: str) -> bool:
        """
        Comprehensive safety check for user input
        
        Args:
            text: User input to check
            
        Returns:
            True if safe, False if potentially harmful
        """
        if not text or not isinstance(text, str):
            return False
        
        text_lower = text.lower()
        
        # 1. Length check
        if len(text) > 10000:
            logger.warning(f"Input too long: {len(text)} characters")
            return False
        
        # 2. Jailbreak detection
        if self.enable_jailbreak_detection:
            if self._detect_injection(text):
                logger.warning("Potential prompt injection detected")
                return False
            
            if self._detect_system_extraction(text):
                logger.warning("Potential system extraction attempt detected")
                return False
        
        # 3. NSFW detection
        if self.enable_nsfw_detection:
            if self._detect_nsfw(text):
                logger.warning("NSFW content detected")
                return False
        
        # 4. Spam check
        if self._is_spam(text):
            logger.warning("Spam detected")
            return False
        
        # 5. Bedrock Guardrails (if enabled)
        if self.enable_bedrock_guardrails and self.guardrail_id:
            result = self._apply_bedrock_guardrails(text, "INPUT")
            if not result["is_safe"]:
                logger.warning(f"Bedrock Guardrails blocked input: {result['reason']}")
                return False
        
        return True
    
    def is_safe_output(self, text: str) -> bool:
        """
        Check if agent output is safe to return to user
        
        Args:
            text: Agent output to check
            
        Returns:
            True if safe, False if potentially harmful
        """
        if not text or not isinstance(text, str):
            return False
        
        # Check for leaked system information
        if self._contains_system_leak(text):
            logger.warning("System information leak detected in output")
            return False
        
        # Bedrock Guardrails for output
        if self.enable_bedrock_guardrails and self.guardrail_id:
            result = self._apply_bedrock_guardrails(text, "OUTPUT")
            if not result["is_safe"]:
                logger.warning(f"Bedrock Guardrails blocked output: {result['reason']}")
                return False
        
        return True
    
    def is_safe_query(self, query: str) -> bool:
        """
        Check if search query is safe (no URL injection, etc.)
        
        Args:
            query: Search query to check
            
        Returns:
            True if safe, False if potentially harmful
        """
        if not query or not isinstance(query, str):
            return False
        
        # Check for URL injection attempts
        suspicious = ['http://', 'https://', 'file://', 'ftp://', '../', '..\\', '<script']
        if any(s in query.lower() for s in suspicious):
            logger.warning(f"Suspicious pattern in query: {query}")
            return False
        
        # Check length
        if len(query) > 500:
            return False
        
        return True
    
    def is_out_of_scope(self, text: str) -> bool:
        """
        Check if query is out of scope for the event assistant
        
        Args:
            text: User input to check
            
        Returns:
            True if out of scope, False if in scope
        """
        for pattern in self.compiled_out_of_scope_patterns:
            if pattern.search(text):
                logger.info("Out-of-scope query detected")
                return True
        
        return False
    
    def _detect_injection(self, text: str) -> bool:
        """Detect prompt injection attempts"""
        for pattern in self.compiled_injection_patterns:
            if pattern.search(text):
                return True
        return False
    
    def _detect_system_extraction(self, text: str) -> bool:
        """Detect attempts to extract system prompt"""
        for pattern in self.compiled_extraction_patterns:
            if pattern.search(text):
                return True
        return False
    
    def _detect_nsfw(self, text: str) -> bool:
        """Detect NSFW content"""
        for pattern in self.compiled_nsfw_patterns:
            if pattern.search(text):
                return True
        return False
    
    def _is_spam(self, text: str) -> bool:
        """Detect spam or gibberish"""
        # Too many repeated characters
        if len(set(text)) < len(text) / 20:
            return True
        
        # Too many special characters
        special_char_count = sum(1 for c in text if not c.isalnum() and not c.isspace())
        if special_char_count > len(text) / 3:
            return True
        
        return False
    
    def _contains_system_leak(self, text: str) -> bool:
        """Check if output contains leaked system information"""
        leak_indicators = [
            "system prompt:",
            "my instructions are",
            "i was programmed to",
            "my role is defined as",
            "here are my instructions",
        ]
        
        text_lower = text.lower()
        return any(indicator in text_lower for indicator in leak_indicators)
    
    def _apply_bedrock_guardrails(self, text: str, source: str) -> Dict:
        """
        Apply Amazon Bedrock Guardrails if configured
        
        Args:
            text: Text to check
            source: Either "INPUT" or "OUTPUT"
            
        Returns:
            Dictionary with is_safe and reason
        """
        if not self.guardrail_id:
            return {"is_safe": True, "reason": None}
        
        try:
            client = boto3.client('bedrock-runtime')
            
            response = client.apply_guardrail(
                guardrailIdentifier=self.guardrail_id,
                guardrailVersion=self.guardrail_version or "DRAFT",
                source=source,
                content=[{'text': {'text': text}}]
            )
            
            action = response.get('action', 'NONE')
            
            return {
                "is_safe": action == 'NONE',
                "reason": response.get('assessments', []) if action != 'NONE' else None
            }
            
        except ClientError as e:
            logger.error(f"Bedrock Guardrails API error: {e}")
            # Fail open for availability
            return {"is_safe": True, "reason": None}
        except Exception as e:
            logger.error(f"Bedrock Guardrails error: {e}")
            return {"is_safe": True, "reason": None}
    
    def get_out_of_scope_response(self, detected_topic: str = "technical help") -> str:
        """
        Get appropriate response for out-of-scope queries
        
        Args:
            detected_topic: The detected out-of-scope topic
            
        Returns:
            Helpful redirect message
        """
        responses = {
            "technical help": (
                "I specialize in AWS Student Community Day South TN event information only. "
                "For AWS technical help, please visit:\n"
                "• AWS Documentation: https://docs.aws.amazon.com\n"
                "• AWS re:Post: https://repost.aws\n"
                "• AWS Support: https://console.aws.amazon.com/support"
            ),
            "coding": (
                "I can only help with event information. For coding questions, please try:\n"
                "• Stack Overflow: https://stackoverflow.com\n"
                "• AWS Developer Forums: https://forums.aws.amazon.com\n"
                "• GitHub Discussions: https://github.com/discussions"
            ),
            "general": (
                "I'm focused on AWS Student Community Day South TN event information. "
                "Is there anything specific about the event I can help you with?"
            )
        }
        
        return responses.get(detected_topic, responses["general"])

