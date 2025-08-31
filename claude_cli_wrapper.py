#!/usr/bin/env python3
"""
LangChain wrapper for Claude CLI that preserves fixed-cost billing model.
Drop-in replacement for ChatAnthropic that uses subprocess to call Claude CLI.
"""

import json
import subprocess
import logging
from typing import Any, Dict, List, Optional, Iterator

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field

logger = logging.getLogger(__name__)


class ClaudeCLI(BaseChatModel):
    """
    LangChain wrapper for Claude CLI.
    
    This class provides a drop-in replacement for ChatAnthropic that uses
    the Claude CLI instead of the API, preserving fixed-cost billing.
    """
    
    model: str = Field(default="claude-3-5-sonnet-20241022", description="Claude model to use")
    max_tokens: int = Field(default=4096, description="Maximum tokens in response")
    temperature: float = Field(default=0.7, description="Sampling temperature")
    cli_command: str = Field(default="claude", description="Claude CLI command name")
    timeout: int = Field(default=60, description="Subprocess timeout in seconds")
    
    class Config:
        """Configuration for this pydantic object."""
        extra = "forbid"
    
    @property
    def _llm_type(self) -> str:
        """Return identifier of the LLM."""
        return "claude_cli"
    
    @property
    def _identifying_params(self) -> Dict[str, Any]:
        """Return a dictionary of identifying parameters."""
        return {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
        }
    
    def _format_messages(self, messages: List[BaseMessage]) -> str:
        """Format LangChain messages for Claude CLI input."""
        formatted_parts = []
        
        for message in messages:
            if isinstance(message, SystemMessage):
                # Claude CLI handles system messages differently
                formatted_parts.append(f"System: {message.content}")
            elif isinstance(message, HumanMessage):
                formatted_parts.append(f"Human: {message.content}")
            elif isinstance(message, AIMessage):
                formatted_parts.append(f"Assistant: {message.content}")
            else:
                # Fallback for other message types
                formatted_parts.append(f"User: {message.content}")
        
        return "\\n\\n".join(formatted_parts)
    
    def _call_claude_cli(self, prompt: str) -> Dict[str, Any]:
        """Call Claude CLI and return parsed JSON response."""
        try:
            # Claude Code CLI format: claude -p "prompt" --output-format json
            cmd = [
                self.cli_command,
                "-p", prompt,
                "--output-format", "json"
            ]
            
            logger.debug(f"Executing Claude CLI command: {' '.join(cmd[:2])} [prompt] --output-format json")
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=False  # Don't raise exception on non-zero exit
            )
            
            if result.returncode != 0:
                error_msg = f"Claude CLI failed with return code {result.returncode}"
                if result.stderr:
                    error_msg += f": {result.stderr}"
                raise RuntimeError(error_msg)
            
            if not result.stdout.strip():
                raise RuntimeError("Claude CLI returned empty output")
            
            try:
                response = json.loads(result.stdout)
                return response
            except json.JSONDecodeError as e:
                raise RuntimeError(f"Failed to parse Claude CLI JSON output: {e}")
                
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"Claude CLI timed out after {self.timeout} seconds")
        except FileNotFoundError:
            raise RuntimeError(f"Claude CLI command '{self.cli_command}' not found. Is Claude CLI installed?")
        except Exception as e:
            raise RuntimeError(f"Error calling Claude CLI: {e}")
    
    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Generate a response using Claude CLI."""
        
        # Format messages for Claude CLI
        prompt = self._format_messages(messages)
        
        # Call Claude CLI
        try:
            response_data = self._call_claude_cli(prompt)
            
            # Extract content from response
            # Claude Code CLI returns "result" field in JSON
            content = ""
            if "result" in response_data:
                content = response_data["result"]
            elif "content" in response_data:
                content = response_data["content"]
            elif "message" in response_data:
                content = response_data["message"]
            elif "response" in response_data:
                content = response_data["response"]
            elif "text" in response_data:
                content = response_data["text"]
            else:
                # Fallback: try to find text content in the response
                content = str(response_data)
            
            # Create AI message
            message = AIMessage(content=content)
            
            # Create chat generation
            generation = ChatGeneration(message=message)
            
            return ChatResult(generations=[generation])
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            raise
    
    async def _agenerate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Async generate - falls back to sync for now."""
        # For now, just call the sync version
        # In a production implementation, you might want to use asyncio.create_subprocess_exec
        return self._generate(messages, stop, run_manager, **kwargs)
    
    def _stream(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> Iterator[ChatGeneration]:
        """Stream responses (not implemented - falls back to regular generation)."""
        # Claude CLI doesn't support streaming, so we fall back to regular generation
        result = self._generate(messages, stop, run_manager, **kwargs)
        for generation in result.generations:
            yield generation


# Convenience function for easy import/usage
def create_claude_cli(
    model: str = "claude-3-5-sonnet-20241022",
    max_tokens: int = 4096,
    temperature: float = 0.7,
    **kwargs
) -> ClaudeCLI:
    """Create a ClaudeCLI instance with common parameters."""
    return ClaudeCLI(
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        **kwargs
    )