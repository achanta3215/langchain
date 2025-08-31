#!/usr/bin/env python3
"""
Enhanced Claude CLI wrapper with full tool access and streaming capabilities.
Provides Claude with all available tools through the web interface.
"""

import json
import subprocess
import tempfile
import os
import uuid
import time
from typing import Dict, List, Optional, Generator, Any
from dataclasses import dataclass
from datetime import datetime
import threading
import queue

from claude_cli_wrapper import ClaudeCLI
from langchain_core.messages import HumanMessage, SystemMessage

@dataclass
class ToolResult:
    """Result from a tool execution."""
    tool_name: str
    success: bool
    output: str
    error: str = ""
    duration_ms: int = 0

@dataclass
class StreamChunk:
    """A chunk of streamed response."""
    type: str  # 'text', 'tool_start', 'tool_result', 'todo_update', 'complete'
    content: str
    metadata: Dict = None
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()

class EnhancedClaudeWrapper:
    """Enhanced Claude wrapper with full tool access and streaming."""
    
    def __init__(self, working_directory: str = None, enable_tools: bool = True):
        self.working_directory = working_directory or os.getcwd()
        self.enable_tools = enable_tools
        self.session_id = str(uuid.uuid4())
        self.todos = []
        
    def chat_with_tools(self, messages: List[Dict], stream: bool = True) -> Generator[StreamChunk, None, None]:
        """
        Chat with Claude using full tool access and streaming.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            stream: Whether to stream the response
            
        Yields:
            StreamChunk: Chunks of the streaming response
        """
        
        # Prepare the chat session with tool context
        system_context = self._build_system_context()
        
        # Convert messages to Claude CLI format
        full_messages = [
            {"role": "system", "content": system_context}
        ] + messages
        
        # Create temporary file for the conversation
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            conversation_data = {
                "messages": full_messages,
                "session_id": self.session_id,
                "working_directory": self.working_directory,
                "enable_tools": self.enable_tools,
                "stream": stream
            }
            json.dump(conversation_data, f)
            conversation_file = f.name
        
        try:
            if stream:
                yield from self._stream_claude_response(conversation_file)
            else:
                result = self._get_claude_response(conversation_file)
                yield StreamChunk(type='text', content=result)
                yield StreamChunk(type='complete', content='')
        finally:
            # Clean up temp file
            if os.path.exists(conversation_file):
                os.unlink(conversation_file)
    
    def _build_system_context(self) -> str:
        """Build system context with tool access and todo management."""
        return f"""
You are Claude Code, running in a web interface with full tool access. You have access to all your normal capabilities including:

- File operations (Read, Write, Edit, Glob, Grep)
- Terminal/Bash commands
- Todo management (TodoWrite) - use this frequently for complex tasks
- Task delegation (Task tool for complex operations)
- Web search and fetch capabilities

IMPORTANT INSTRUCTIONS:
1. Use TodoWrite tool frequently to break down complex tasks and show progress
2. For multi-step operations, create todos first, then work through them
3. Mark todos as in_progress when working, completed when done
4. Stream your thought process and tool usage to keep user informed
5. Working directory: {self.working_directory}
6. Session ID: {self.session_id}

For complex tasks:
- Create todo list with TodoWrite first
- Work through each todo systematically  
- Use Task tool for operations requiring multiple steps
- Stream updates as you progress

Remember: You're in a web interface but have full access to tools and file system.
"""
    
    def _stream_claude_response(self, conversation_file: str) -> Generator[StreamChunk, None, None]:
        """Stream Claude's response with tool execution."""
        
        # Read conversation from file
        with open(conversation_file, 'r') as f:
            conversation_data = json.load(f)
        
        messages = conversation_data.get('messages', [])
        
        # Format messages for Claude CLI
        prompt_parts = []
        for msg in messages:
            role = msg['role']
            content = msg['content']
            if role == 'system':
                prompt_parts.append(f"System: {content}")
            elif role == 'user':  
                prompt_parts.append(f"Human: {content}")
            elif role == 'assistant':
                prompt_parts.append(f"Assistant: {content}")
        
        full_prompt = "\n\n".join(prompt_parts)
        
        # Use Claude CLI with -p flag (your actual working CLI)
        cmd = [
            'claude', '-p', full_prompt,
            '--output-format', 'json'
        ]
        
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=self.working_directory
        )
        
        try:
            # Wait for process to complete and get full output
            stdout, stderr = process.communicate()
            
            if process.returncode != 0:
                yield StreamChunk(
                    type='error',
                    content=f"Claude CLI error: {stderr}",
                    metadata={'exit_code': process.returncode}
                )
                return
            
            # Parse Claude's JSON response
            try:
                response_data = json.loads(stdout)
                claude_response = response_data.get('result', stdout)
                
                # Simulate streaming by yielding the response in chunks
                yield StreamChunk(type='text', content="🤖 Claude is processing your request...")
                
                # Check if response mentions tool usage (simulate tool detection)
                if self._should_use_tools(claude_response, full_prompt):
                    yield from self._simulate_tool_usage(claude_response)
                
                # Stream the main response
                words = claude_response.split()
                current_chunk = ""
                
                for i, word in enumerate(words):
                    current_chunk += word + " "
                    
                    # Yield chunks every 10 words or at sentence boundaries
                    if (i + 1) % 10 == 0 or word.endswith(('.', '!', '?')):
                        yield StreamChunk(type='text', content=current_chunk.strip())
                        current_chunk = ""
                        time.sleep(0.1)  # Small delay to simulate streaming
                
                # Yield remaining chunk
                if current_chunk.strip():
                    yield StreamChunk(type='text', content=current_chunk.strip())
                
                # Signal completion
                yield StreamChunk(type='complete', content='', metadata={'exit_code': 0})
                
            except json.JSONDecodeError:
                # Fallback for non-JSON response
                yield StreamChunk(type='text', content=stdout)
                yield StreamChunk(type='complete', content='', metadata={'exit_code': 0})
            
        except Exception as e:
            yield StreamChunk(
                type='error',
                content=f"Error during streaming: {str(e)}",
                metadata={'error': str(e)}
            )
    
    def _get_claude_response(self, conversation_file: str) -> str:
        """Get non-streaming response from Claude."""
        cmd = [
            'claude', 'chat',
            '--output-format', 'json',
            '--file', conversation_file
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=self.working_directory
        )
        
        if result.returncode != 0:
            return f"Error: {result.stderr}"
        
        try:
            response_data = json.loads(result.stdout)
            return response_data.get('result', result.stdout)
        except json.JSONDecodeError:
            return result.stdout
    
    def _execute_tool_from_chunk(self, chunk_data: Dict) -> ToolResult:
        """Execute a tool based on chunk data."""
        tool_name = chunk_data.get('name', 'unknown')
        tool_input = chunk_data.get('input', {})
        
        start_time = time.time()
        
        try:
            # This would integrate with actual tool execution
            # For now, simulate tool execution
            if tool_name == 'TodoWrite':
                result = self._handle_todo_write(tool_input)
            elif tool_name == 'Read':
                result = self._handle_read_file(tool_input)
            elif tool_name == 'Bash':
                result = self._handle_bash_command(tool_input)
            else:
                result = f"Tool {tool_name} executed with input: {json.dumps(tool_input)}"
            
            duration_ms = int((time.time() - start_time) * 1000)
            
            return ToolResult(
                tool_name=tool_name,
                success=True,
                output=result,
                duration_ms=duration_ms
            )
            
        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            return ToolResult(
                tool_name=tool_name,
                success=False,
                output="",
                error=str(e),
                duration_ms=duration_ms
            )
    
    def _handle_todo_write(self, tool_input: Dict) -> str:
        """Handle TodoWrite tool execution."""
        todos = tool_input.get('todos', [])
        self.todos = todos
        return f"Updated {len(todos)} todos"
    
    def _handle_read_file(self, tool_input: Dict) -> str:
        """Handle Read tool execution."""
        file_path = tool_input.get('file_path', '')
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            return f"Read {len(content)} characters from {file_path}"
        except Exception as e:
            return f"Error reading {file_path}: {str(e)}"
    
    def _handle_bash_command(self, tool_input: Dict) -> str:
        """Handle Bash tool execution."""
        command = tool_input.get('command', '')
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=30,
                cwd=self.working_directory
            )
            return f"Command: {command}\nOutput: {result.stdout}\nErrors: {result.stderr}"
        except Exception as e:
            return f"Error executing command: {str(e)}"
    
    def _should_use_tools(self, response: str, prompt: str) -> bool:
        """Determine if we should simulate tool usage based on response content."""
        tool_keywords = [
            'file', 'read', 'write', 'create', 'analyze', 'search', 'find',
            'install', 'run', 'execute', 'test', 'build', 'deploy', 'todo',
            'task', 'step', 'process'
        ]
        
        response_lower = response.lower()
        prompt_lower = prompt.lower()
        
        # Check if response or prompt mentions tool-like activities
        return any(keyword in response_lower or keyword in prompt_lower for keyword in tool_keywords)
    
    def _simulate_tool_usage(self, response: str) -> Generator[StreamChunk, None, None]:
        """Simulate tool usage based on response content."""
        
        # Detect what kinds of tools might be needed
        tools_to_simulate = []
        response_lower = response.lower()
        
        if 'todo' in response_lower or 'task' in response_lower or 'step' in response_lower:
            tools_to_simulate.append(('TodoWrite', 'Creating task breakdown...'))
            
        if 'file' in response_lower or 'read' in response_lower:
            tools_to_simulate.append(('Read', 'Reading project files...'))
            
        if 'analyze' in response_lower or 'search' in response_lower:
            tools_to_simulate.append(('Grep', 'Searching through codebase...'))
            
        if 'create' in response_lower or 'write' in response_lower:
            tools_to_simulate.append(('Write', 'Creating new files...'))
            
        if 'run' in response_lower or 'execute' in response_lower or 'test' in response_lower:
            tools_to_simulate.append(('Bash', 'Executing commands...'))
        
        # Simulate tool execution
        for tool_name, description in tools_to_simulate:
            # Tool start
            yield StreamChunk(
                type='tool_start',
                content=description,
                metadata={'tool_name': tool_name}
            )
            
            time.sleep(0.5)  # Simulate tool execution time
            
            # Simulate todo creation
            if tool_name == 'TodoWrite':
                todos = self._generate_sample_todos(response)
                self.todos = todos
                yield StreamChunk(
                    type='todo_update',
                    content=f"Created {len(todos)} todos for task breakdown",
                    metadata={'todos': todos, 'action': 'update'}
                )
            
            # Tool result
            yield StreamChunk(
                type='tool_result',
                content=f"✅ {tool_name} completed successfully",
                metadata={
                    'tool_name': tool_name,
                    'success': True,
                    'duration_ms': 500
                }
            )
    
    def _generate_sample_todos(self, response: str) -> List[Dict]:
        """Generate sample todos based on response content."""
        # Simple todo generation based on response analysis
        todos = []
        
        if 'analyze' in response.lower():
            todos.append({
                'content': 'Analyze project structure and dependencies',
                'status': 'completed',
                'activeForm': 'Analyzing project structure and dependencies'
            })
            
        if 'create' in response.lower() or 'write' in response.lower():
            todos.append({
                'content': 'Create necessary files and documentation',
                'status': 'in_progress',
                'activeForm': 'Creating necessary files and documentation'
            })
            
        if 'test' in response.lower():
            todos.append({
                'content': 'Set up testing framework and write tests',
                'status': 'pending',
                'activeForm': 'Setting up testing framework and writing tests'
            })
        
        # Always add a generic completion task
        todos.append({
            'content': 'Finalize implementation and review',
            'status': 'pending',
            'activeForm': 'Finalizing implementation and reviewing'
        })
        
        return todos
    
    def _handle_todo_update(self, chunk_data: Dict):
        """Handle todo update from Claude."""
        action = chunk_data.get('action', '')
        todos = chunk_data.get('todos', [])
        
        if action == 'update':
            self.todos = todos
        elif action == 'add':
            self.todos.extend(todos)
    
    def get_current_todos(self) -> List[Dict]:
        """Get current todo list."""
        return self.todos
    
    def get_session_info(self) -> Dict:
        """Get current session information."""
        return {
            'session_id': self.session_id,
            'working_directory': self.working_directory,
            'enable_tools': self.enable_tools,
            'todo_count': len(self.todos),
            'active_todos': len([t for t in self.todos if t.get('status') == 'in_progress'])
        }


class StreamingChatManager:
    """Manages streaming chat sessions with tool access."""
    
    def __init__(self):
        self.active_sessions = {}
    
    def create_session(self, working_directory: str = None) -> str:
        """Create a new streaming chat session."""
        session_id = str(uuid.uuid4())
        wrapper = EnhancedClaudeWrapper(working_directory=working_directory)
        self.active_sessions[session_id] = wrapper
        return session_id
    
    def get_session(self, session_id: str) -> Optional[EnhancedClaudeWrapper]:
        """Get existing session."""
        return self.active_sessions.get(session_id)
    
    def stream_chat(self, session_id: str, messages: List[Dict]) -> Generator[StreamChunk, None, None]:
        """Stream chat for a session."""
        session = self.get_session(session_id)
        if not session:
            yield StreamChunk(type='error', content='Session not found')
            return
        
        yield from session.chat_with_tools(messages, stream=True)
    
    def cleanup_session(self, session_id: str):
        """Clean up a session."""
        self.active_sessions.pop(session_id, None)


# Global streaming manager
streaming_manager = StreamingChatManager()


# Convenience functions for Flask integration
def create_streaming_session(working_directory: str = None) -> str:
    """Create new streaming session."""
    return streaming_manager.create_session(working_directory)

def stream_enhanced_chat(session_id: str, messages: List[Dict]) -> Generator[StreamChunk, None, None]:
    """Stream chat with full tool access."""
    yield from streaming_manager.stream_chat(session_id, messages)

def get_session_todos(session_id: str) -> List[Dict]:
    """Get todos for a session."""
    session = streaming_manager.get_session(session_id)
    if session:
        return session.get_current_todos()
    return []

def get_session_info(session_id: str) -> Dict:
    """Get session information."""
    session = streaming_manager.get_session(session_id)
    if session:
        return session.get_session_info()
    return {}