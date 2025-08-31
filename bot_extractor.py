#!/usr/bin/env python3
"""
AI-powered bot extraction from conversations.
Analyzes chat sessions to automatically generate system prompts and identify required secrets.
"""

import json
import re
from typing import Dict, List, Tuple
from claude_cli_wrapper import ClaudeCLI
from langchain_core.messages import HumanMessage, SystemMessage

class BotExtractor:
    """Extract bot configurations from conversation history using AI analysis."""
    
    def __init__(self):
        self.llm = ClaudeCLI()
    
    def analyze_conversation(self, messages: List[Dict]) -> Dict:
        """
        Analyze conversation to extract bot personality, capabilities, and secrets needed.
        
        Args:
            messages: List of conversation messages with 'role' and 'content'
            
        Returns:
            Dict with suggested bot configuration
        """
        # Prepare conversation text for analysis
        conversation_text = self._format_conversation(messages)
        
        # Extract system prompt
        system_prompt = self._extract_system_prompt(conversation_text)
        
        # Identify required secrets
        secrets_needed = self._identify_secrets(conversation_text)
        
        # Generate bot metadata
        metadata = self._generate_metadata(conversation_text)
        
        return {
            'name': metadata['name'],
            'description': metadata['description'], 
            'system_prompt': system_prompt,
            'suggested_secrets': secrets_needed,
            'conversation_analysis': {
                'message_count': len(messages),
                'user_messages': len([m for m in messages if m['role'] == 'user']),
                'topics_covered': metadata['topics'],
                'complexity_level': metadata['complexity']
            }
        }
    
    def _format_conversation(self, messages: List[Dict]) -> str:
        """Format conversation for AI analysis."""
        formatted = []
        for msg in messages:
            role = msg['role'].title()
            content = msg['content']
            formatted.append(f"{role}: {content}")
        
        return "\n\n".join(formatted)
    
    def _extract_system_prompt(self, conversation: str) -> str:
        """Use AI to extract an optimal system prompt from the conversation."""
        
        analysis_prompt = f"""
Analyze this conversation and create an optimal system prompt that would enable an AI assistant to replicate the assistant's behavior, knowledge, and capabilities shown in this conversation.

The system prompt should:
1. Capture the assistant's personality and communication style
2. Define the specific domain expertise demonstrated
3. Specify the types of tasks the assistant should excel at
4. Include any special instructions for response format or approach
5. Be clear, concise, and actionable

Conversation to analyze:
{conversation}

Generate a system prompt that starts with "You are a..." and is 2-4 sentences long:
"""
        
        messages = [
            SystemMessage("You are an expert prompt engineer specializing in creating effective system prompts for AI assistants."),
            HumanMessage(analysis_prompt)
        ]
        
        response = self.llm.invoke(messages)
        
        # Clean up the response to extract just the system prompt
        system_prompt = self._clean_system_prompt(response.content)
        
        return system_prompt
    
    def _identify_secrets(self, conversation: str) -> List[Dict]:
        """Use AI to identify what secrets/credentials this bot might need."""
        
        secrets_prompt = f"""
Analyze this conversation and identify what API keys, credentials, or environment variables the assistant might need to perform similar tasks.

Look for mentions of:
- External APIs (OpenAI, GitHub, databases, cloud services)
- File system access or specific directories
- Database connections
- Third-party services or tools
- Authentication requirements

Conversation:
{conversation}

For each potential secret needed, provide:
1. Variable name (in UPPER_CASE format)
2. Description of what it's for
3. Example placeholder value
4. Whether it's required or optional

Respond in JSON format:
[
  {{
    "name": "API_KEY_NAME", 
    "description": "What this is used for",
    "example": "placeholder_value",
    "required": true/false
  }}
]

If no secrets are needed, return an empty array [].
"""

        messages = [
            SystemMessage("You are an expert in software development and API integrations. You specialize in identifying credential and configuration requirements."),
            HumanMessage(secrets_prompt)
        ]
        
        response = self.llm.invoke(messages)
        
        # Try to extract JSON from response
        try:
            # Find JSON in the response
            json_match = re.search(r'\[.*\]', response.content, re.DOTALL)
            if json_match:
                secrets_json = json_match.group(0)
                secrets = json.loads(secrets_json)
                return secrets
            else:
                return []
        except (json.JSONDecodeError, AttributeError):
            return []
    
    def _generate_metadata(self, conversation: str) -> Dict:
        """Generate bot name, description, and analysis metadata."""
        
        metadata_prompt = f"""
Analyze this conversation and suggest:
1. A good bot name (2-4 words, descriptive of its specialty)
2. A brief description (1-2 sentences about what this bot excels at)
3. Main topics/domains covered in the conversation
4. Complexity level (beginner, intermediate, advanced, expert)

Conversation:
{conversation}

Respond in JSON format:
{{
  "name": "Suggested Bot Name",
  "description": "Brief description of bot capabilities",
  "topics": ["topic1", "topic2", "topic3"],
  "complexity": "intermediate"
}}
"""

        messages = [
            SystemMessage("You are an expert in categorizing and summarizing AI assistant capabilities based on conversation analysis."),
            HumanMessage(metadata_prompt)
        ]
        
        response = self.llm.invoke(messages)
        
        # Try to extract JSON from response
        try:
            json_match = re.search(r'\{.*\}', response.content, re.DOTALL)
            if json_match:
                metadata_json = json_match.group(0)
                metadata = json.loads(metadata_json)
                return metadata
            else:
                # Fallback metadata
                return {
                    "name": "Custom Assistant",
                    "description": "An AI assistant based on conversation analysis",
                    "topics": ["general"],
                    "complexity": "intermediate"
                }
        except (json.JSONDecodeError, AttributeError):
            # Fallback metadata
            return {
                "name": "Custom Assistant", 
                "description": "An AI assistant based on conversation analysis",
                "topics": ["general"],
                "complexity": "intermediate"
            }
    
    def _clean_system_prompt(self, raw_prompt: str) -> str:
        """Clean and validate the generated system prompt."""
        # Remove any markdown formatting
        cleaned = re.sub(r'```.*?```', '', raw_prompt, flags=re.DOTALL)
        cleaned = re.sub(r'`([^`]+)`', r'\1', cleaned)
        
        # Extract the main prompt if it's embedded in explanation
        lines = cleaned.strip().split('\n')
        
        # Look for lines that start with "You are"
        for line in lines:
            line = line.strip()
            if line.startswith('"You are') and line.endswith('"'):
                return line[1:-1]  # Remove quotes
            elif line.startswith('You are'):
                return line
        
        # If no "You are" found, try to find the most substantial line
        substantial_lines = [line.strip() for line in lines 
                           if len(line.strip()) > 20 and not line.strip().startswith(('*', '-', '#'))]
        
        if substantial_lines:
            return substantial_lines[0]
        
        # Fallback
        return "You are a helpful AI assistant specialized in the tasks and topics discussed in our previous conversation."
    
    def suggest_improvements(self, current_prompt: str, conversation: str) -> str:
        """Suggest improvements to an existing system prompt based on conversation."""
        
        improvement_prompt = f"""
Here's a current system prompt:
"{current_prompt}"

And here's a conversation that shows how the assistant actually behaved:
{conversation}

Suggest improvements to the system prompt to better match the assistant's actual capabilities and behavior. 
The improved prompt should be more specific and actionable.

Provide just the improved system prompt, starting with "You are...":
"""
        
        messages = [
            SystemMessage("You are an expert prompt engineer who improves system prompts based on actual conversation performance."),
            HumanMessage(improvement_prompt)
        ]
        
        response = self.llm.invoke(messages)
        return self._clean_system_prompt(response.content)


# Convenience functions for Flask integration
def extract_bot_from_session(chat_session) -> Dict:
    """Extract bot configuration from a ChatSession object."""
    extractor = BotExtractor()
    messages = chat_session.get_messages()
    
    if not messages:
        return None
        
    return extractor.analyze_conversation(messages)

def improve_existing_bot(bot, conversation_messages: List[Dict]) -> str:
    """Suggest improvements to existing bot based on conversation."""
    extractor = BotExtractor()
    conversation = extractor._format_conversation(conversation_messages)
    return extractor.suggest_improvements(bot.system_prompt, conversation)