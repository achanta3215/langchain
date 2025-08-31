#!/usr/bin/env python3
"""
Flask Web UI for Claude CLI Bot Creation and Management Platform
"""

import os
import json
import uuid
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, Response, stream_template
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from wtforms import TextAreaField, StringField, PasswordField, SelectField, HiddenField
from wtforms.validators import DataRequired, Length
from cryptography.fernet import Fernet
import base64
from claude_cli_wrapper import ClaudeCLI
from langchain_core.messages import HumanMessage, SystemMessage
from bot_extractor import extract_bot_from_session, improve_existing_bot
from enhanced_claude_wrapper import (
    create_streaming_session, stream_enhanced_chat, 
    get_session_todos, get_session_info, StreamChunk
)

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///bots.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Encryption for secrets
def get_encryption_key():
    key = os.environ.get('ENCRYPTION_KEY')
    if not key:
        key = Fernet.generate_key()
        print(f"Generated encryption key: {key.decode()}")
        print("Store this in your environment as ENCRYPTION_KEY")
    else:
        key = key.encode()
    return key

ENCRYPTION_KEY = get_encryption_key()
cipher_suite = Fernet(ENCRYPTION_KEY)

# Database Models
class Bot(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    system_prompt = db.Column(db.Text, nullable=False)
    encrypted_secrets = db.Column(db.Text)  # JSON of encrypted secrets
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def set_secrets(self, secrets_dict):
        """Encrypt and store secrets"""
        if secrets_dict:
            secrets_json = json.dumps(secrets_dict)
            encrypted = cipher_suite.encrypt(secrets_json.encode())
            self.encrypted_secrets = base64.b64encode(encrypted).decode()
    
    def get_secrets(self):
        """Decrypt and return secrets"""
        if not self.encrypted_secrets:
            return {}
        try:
            encrypted = base64.b64decode(self.encrypted_secrets.encode())
            decrypted = cipher_suite.decrypt(encrypted)
            return json.loads(decrypted.decode())
        except:
            return {}

class ChatSession(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    bot_id = db.Column(db.String(36), db.ForeignKey('bot.id'), nullable=False)
    messages = db.Column(db.Text)  # JSON array of messages
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def add_message(self, role, content):
        """Add a message to the chat session"""
        messages = json.loads(self.messages) if self.messages else []
        messages.append({
            'role': role,
            'content': content,
            'timestamp': datetime.utcnow().isoformat()
        })
        self.messages = json.dumps(messages)
    
    def get_messages(self):
        """Get all messages in the chat session"""
        return json.loads(self.messages) if self.messages else []

class EnhancedChatSession(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    bot_id = db.Column(db.String(36), db.ForeignKey('bot.id'), nullable=False)
    streaming_session_id = db.Column(db.String(36))  # Links to streaming manager
    messages = db.Column(db.Text)  # JSON array of messages
    todos = db.Column(db.Text)  # JSON array of todos
    tool_usage = db.Column(db.Text)  # JSON array of tool usage
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def add_message(self, role, content, metadata=None):
        """Add a message to the enhanced chat session"""
        messages = json.loads(self.messages) if self.messages else []
        messages.append({
            'role': role,
            'content': content,
            'metadata': metadata or {},
            'timestamp': datetime.utcnow().isoformat()
        })
        self.messages = json.dumps(messages)
    
    def get_messages(self):
        """Get all messages in the chat session"""
        return json.loads(self.messages) if self.messages else []
    
    def update_todos(self, todos):
        """Update the todos for this session"""
        self.todos = json.dumps(todos)
    
    def get_todos(self):
        """Get current todos"""
        return json.loads(self.todos) if self.todos else []
    
    def add_tool_usage(self, tool_name, success, duration_ms, metadata=None):
        """Track tool usage"""
        tool_usage = json.loads(self.tool_usage) if self.tool_usage else []
        tool_usage.append({
            'tool_name': tool_name,
            'success': success,
            'duration_ms': duration_ms,
            'metadata': metadata or {},
            'timestamp': datetime.utcnow().isoformat()
        })
        self.tool_usage = json.dumps(tool_usage)

# Forms
class BotForm(FlaskForm):
    name = StringField('Bot Name', validators=[DataRequired(), Length(min=1, max=100)])
    description = TextAreaField('Description', validators=[Length(max=500)])
    system_prompt = TextAreaField('System Prompt', validators=[DataRequired()], 
                                render_kw={'rows': 10, 'placeholder': 'You are a helpful assistant that...'})

class SecretsForm(FlaskForm):
    bot_id = HiddenField()
    secrets_json = TextAreaField('Secrets (JSON format)', 
                               render_kw={'rows': 8, 'placeholder': '{"API_KEY": "your_key", "DATABASE_URL": "your_url"}'})

class ChatForm(FlaskForm):
    message = TextAreaField('Message', validators=[DataRequired()], 
                          render_kw={'rows': 3, 'placeholder': 'Type your message...'})

class BotFromChatForm(FlaskForm):
    name = StringField('Bot Name', validators=[DataRequired(), Length(min=1, max=100)])
    description = TextAreaField('Description', validators=[Length(max=500)])
    system_prompt = TextAreaField('System Prompt', validators=[DataRequired()], 
                                render_kw={'rows': 8})
    suggested_secrets = TextAreaField('Suggested Secrets (JSON)', 
                                    render_kw={'rows': 6, 'placeholder': '{}'})

# Routes
@app.route('/')
def index():
    """Dashboard showing all bots"""
    bots = Bot.query.order_by(Bot.updated_at.desc()).all()
    return render_template('index.html', bots=bots)

@app.route('/bot/create', methods=['GET', 'POST'])
def create_bot():
    """Create a new bot"""
    form = BotForm()
    if form.validate_on_submit():
        bot = Bot(
            name=form.name.data,
            description=form.description.data,
            system_prompt=form.system_prompt.data
        )
        db.session.add(bot)
        db.session.commit()
        flash(f'Bot "{bot.name}" created successfully!', 'success')
        return redirect(url_for('bot_detail', bot_id=bot.id))
    
    return render_template('create_bot.html', form=form)

@app.route('/bot/<bot_id>')
def bot_detail(bot_id):
    """Bot detail page"""
    bot = Bot.query.get_or_404(bot_id)
    recent_sessions = ChatSession.query.filter_by(bot_id=bot_id).order_by(ChatSession.created_at.desc()).limit(5).all()
    return render_template('bot_detail.html', bot=bot, recent_sessions=recent_sessions)

@app.route('/bot/<bot_id>/secrets', methods=['GET', 'POST'])
def manage_secrets(bot_id):
    """Manage bot secrets"""
    bot = Bot.query.get_or_404(bot_id)
    form = SecretsForm()
    
    if form.validate_on_submit():
        try:
            secrets = json.loads(form.secrets_json.data) if form.secrets_json.data.strip() else {}
            bot.set_secrets(secrets)
            bot.updated_at = datetime.utcnow()
            db.session.commit()
            flash('Secrets updated successfully!', 'success')
        except json.JSONDecodeError:
            flash('Invalid JSON format in secrets!', 'error')
        return redirect(url_for('bot_detail', bot_id=bot_id))
    
    # Pre-populate form with existing secrets (for display only - don't show actual values)
    existing_secrets = bot.get_secrets()
    masked_secrets = {k: '***HIDDEN***' for k in existing_secrets.keys()}
    form.secrets_json.data = json.dumps(masked_secrets, indent=2)
    form.bot_id.data = bot_id
    
    return render_template('manage_secrets.html', form=form, bot=bot)

@app.route('/bot/<bot_id>/chat')
def chat_interface(bot_id):
    """Chat interface for a bot"""
    bot = Bot.query.get_or_404(bot_id)
    session_id = request.args.get('session_id')
    
    if session_id:
        chat_session = ChatSession.query.get_or_404(session_id)
    else:
        # Create new chat session
        chat_session = ChatSession(bot_id=bot_id, messages='[]')
        db.session.add(chat_session)
        db.session.commit()
    
    form = ChatForm()
    return render_template('chat.html', bot=bot, chat_session=chat_session, form=form)

@app.route('/api/chat/<bot_id>/<session_id>', methods=['POST'])
def api_chat(bot_id, session_id):
    """API endpoint for chat messages"""
    bot = Bot.query.get_or_404(bot_id)
    chat_session = ChatSession.query.get_or_404(session_id)
    
    data = request.get_json()
    user_message = data.get('message', '').strip()
    
    if not user_message:
        return jsonify({'error': 'Message cannot be empty'}), 400
    
    try:
        # Add user message to session
        chat_session.add_message('user', user_message)
        
        # Create Claude CLI instance
        llm = ClaudeCLI()
        
        # Get bot's secrets and inject into environment temporarily
        secrets = bot.get_secrets()
        original_env = {}
        for key, value in secrets.items():
            original_env[key] = os.environ.get(key)
            os.environ[key] = value
        
        try:
            # Prepare messages for Claude
            messages = [SystemMessage(content=bot.system_prompt)]
            
            # Add conversation history
            for msg in chat_session.get_messages()[:-1]:  # Exclude the just-added user message
                if msg['role'] == 'user':
                    messages.append(HumanMessage(content=msg['content']))
                # Note: We don't add AI messages to avoid confusion, but you could enhance this
            
            # Add current user message
            messages.append(HumanMessage(content=user_message))
            
            # Get response from Claude
            response = llm.invoke(messages)
            bot_response = response.content
            
            # Add bot response to session
            chat_session.add_message('assistant', bot_response)
            
            # Save session
            db.session.commit()
            
            return jsonify({
                'response': bot_response,
                'timestamp': datetime.utcnow().isoformat()
            })
            
        finally:
            # Restore original environment
            for key, original_value in original_env.items():
                if original_value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = original_value
                    
    except Exception as e:
        return jsonify({'error': f'Chat error: {str(e)}'}), 500

@app.route('/bot/<bot_id>/export')
def export_bot(bot_id):
    """Export bot configuration (without secrets)"""
    bot = Bot.query.get_or_404(bot_id)
    
    export_data = {
        'name': bot.name,
        'description': bot.description,
        'system_prompt': bot.system_prompt,
        'created_at': bot.created_at.isoformat(),
        'secret_keys': list(bot.get_secrets().keys())  # Only key names, not values
    }
    
    return jsonify(export_data)

@app.route('/bot/<bot_id>/delete', methods=['POST'])
def delete_bot(bot_id):
    """Delete a bot and all its chat sessions"""
    bot = Bot.query.get_or_404(bot_id)
    
    # Delete associated chat sessions
    ChatSession.query.filter_by(bot_id=bot_id).delete()
    
    # Delete the bot
    db.session.delete(bot)
    db.session.commit()
    
    flash(f'Bot "{bot.name}" deleted successfully!', 'success')
    return redirect(url_for('index'))

@app.route('/chat/<session_id>/create-bot', methods=['GET', 'POST'])
def create_bot_from_chat(session_id):
    """Create a new bot based on conversation analysis"""
    chat_session = ChatSession.query.get_or_404(session_id)
    current_bot = Bot.query.get_or_404(chat_session.bot_id)
    
    if request.method == 'GET':
        # Analyze conversation and generate suggestions
        try:
            extracted_config = extract_bot_from_session(chat_session)
            
            if not extracted_config:
                flash('Not enough conversation data to analyze. Have a longer conversation first!', 'error')
                return redirect(url_for('chat_interface', bot_id=current_bot.id, session_id=session_id))
            
            form = BotFromChatForm()
            form.name.data = extracted_config['name']
            form.description.data = extracted_config['description']
            form.system_prompt.data = extracted_config['system_prompt']
            
            # Format suggested secrets as JSON
            if extracted_config['suggested_secrets']:
                secrets_dict = {}
                for secret in extracted_config['suggested_secrets']:
                    secrets_dict[secret['name']] = secret['example']
                form.suggested_secrets.data = json.dumps(secrets_dict, indent=2)
            else:
                form.suggested_secrets.data = '{}'
            
            return render_template('create_bot_from_chat.html', 
                                 form=form, 
                                 chat_session=chat_session,
                                 current_bot=current_bot,
                                 analysis=extracted_config)
                                 
        except Exception as e:
            flash(f'Error analyzing conversation: {str(e)}', 'error')
            return redirect(url_for('chat_interface', bot_id=current_bot.id, session_id=session_id))
    
    # POST - Create the bot
    form = BotFromChatForm()
    if form.validate_on_submit():
        try:
            # Create new bot
            new_bot = Bot(
                name=form.name.data,
                description=form.description.data,
                system_prompt=form.system_prompt.data
            )
            
            # Add secrets if provided
            if form.suggested_secrets.data.strip():
                try:
                    secrets = json.loads(form.suggested_secrets.data)
                    new_bot.set_secrets(secrets)
                except json.JSONDecodeError:
                    flash('Invalid JSON format in secrets. Bot created without secrets.', 'warning')
            
            db.session.add(new_bot)
            db.session.commit()
            
            flash(f'New bot "{new_bot.name}" created successfully from conversation analysis!', 'success')
            return redirect(url_for('bot_detail', bot_id=new_bot.id))
            
        except Exception as e:
            flash(f'Error creating bot: {str(e)}', 'error')
            return redirect(url_for('chat_interface', bot_id=current_bot.id, session_id=session_id))
    
    # Form validation failed
    return render_template('create_bot_from_chat.html', 
                         form=form, 
                         chat_session=chat_session,
                         current_bot=current_bot)

@app.route('/bot/<bot_id>/improve-from-chat/<session_id>')
def improve_bot_from_chat(bot_id, session_id):
    """Suggest improvements to existing bot based on conversation"""
    bot = Bot.query.get_or_404(bot_id)
    chat_session = ChatSession.query.get_or_404(session_id)
    
    try:
        messages = chat_session.get_messages()
        if not messages:
            flash('No conversation data to analyze!', 'error')
            return redirect(url_for('bot_detail', bot_id=bot_id))
        
        improved_prompt = improve_existing_bot(bot, messages)
        
        # Return as JSON for AJAX or redirect with flash message
        if request.headers.get('Content-Type') == 'application/json':
            return jsonify({'improved_prompt': improved_prompt})
        else:
            flash(f'Suggested improvement: "{improved_prompt}"', 'info')
            return redirect(url_for('bot_detail', bot_id=bot_id))
            
    except Exception as e:
        flash(f'Error analyzing conversation for improvements: {str(e)}', 'error')
        return redirect(url_for('bot_detail', bot_id=bot_id))

@app.route('/bot/<bot_id>/enhanced-chat')
def enhanced_chat_interface(bot_id):
    """Enhanced chat interface with tool access and streaming"""
    bot = Bot.query.get_or_404(bot_id)
    session_id = request.args.get('session_id')
    
    if session_id:
        enhanced_session = EnhancedChatSession.query.get_or_404(session_id)
    else:
        # Create new enhanced chat session
        streaming_session_id = create_streaming_session(
            working_directory=os.path.dirname(os.path.abspath(__file__))
        )
        
        enhanced_session = EnhancedChatSession(
            bot_id=bot_id,
            streaming_session_id=streaming_session_id,
            messages='[]',
            todos='[]',
            tool_usage='[]'
        )
        db.session.add(enhanced_session)
        db.session.commit()
    
    form = ChatForm()
    return render_template('enhanced_chat.html', 
                         bot=bot, 
                         chat_session=enhanced_session, 
                         form=form)

@app.route('/api/enhanced-chat/<session_id>/stream')
def stream_enhanced_chat_api(session_id):
    """Server-Sent Events endpoint for streaming chat"""
    enhanced_session = EnhancedChatSession.query.get_or_404(session_id)
    bot = Bot.query.get_or_404(enhanced_session.bot_id)
    
    # Get user message from query params BEFORE creating the generator
    user_message = request.args.get('message', '')
    if not user_message.strip():
        return Response(
            f"data: {json.dumps({'type': 'error', 'content': 'Empty message'})}\n\n",
            content_type='text/event-stream'
        )
    
    def event_stream():
        try:
            # Add user message to session
            enhanced_session.add_message('user', user_message)
            
            # Get bot's secrets and prepare messages
            secrets = bot.get_secrets()
            messages = enhanced_session.get_messages()
            
            # Format messages for enhanced wrapper
            formatted_messages = []
            for msg in messages:
                if msg['role'] != 'system':  # Skip system messages, they're handled by wrapper
                    formatted_messages.append({
                        'role': msg['role'],
                        'content': msg['content']
                    })
            
            # Add system prompt context
            system_message = {
                'role': 'system',
                'content': f"""{bot.system_prompt}

Available secrets: {list(secrets.keys()) if secrets else 'None'}

Use TodoWrite tool to break down complex tasks. Show your progress and tool usage to the user.
You have full tool access including Read, Write, Edit, Bash, Grep, Glob, Task, and more."""
            }
            
            formatted_messages = [system_message] + formatted_messages
            
            # Stream the response
            full_response = ""
            for chunk in stream_enhanced_chat(enhanced_session.streaming_session_id, formatted_messages):
                
                # Handle different chunk types
                if chunk.type == 'text':
                    full_response += chunk.content + " "
                    yield f"data: {json.dumps({'type': 'text', 'content': chunk.content})}\n\n"
                
                elif chunk.type == 'tool_start':
                    yield f"data: {json.dumps({'type': 'tool_start', 'content': chunk.content, 'metadata': chunk.metadata})}\n\n"
                
                elif chunk.type == 'tool_result':
                    # Save tool usage
                    metadata = chunk.metadata or {}
                    with app.app_context():
                        enhanced_session.add_tool_usage(
                            tool_name=metadata.get('tool_name', 'unknown'),
                            success=metadata.get('success', False),
                            duration_ms=metadata.get('duration_ms', 0),
                            metadata=metadata
                        )
                    yield f"data: {json.dumps({'type': 'tool_result', 'content': chunk.content, 'metadata': metadata})}\n\n"
                
                elif chunk.type == 'todo_update':
                    # Update todos in database
                    with app.app_context():
                        current_todos = get_session_todos(enhanced_session.streaming_session_id)
                        enhanced_session.update_todos(current_todos)
                    yield f"data: {json.dumps({'type': 'todo_update', 'content': chunk.content, 'todos': current_todos})}\n\n"
                
                elif chunk.type == 'complete':
                    # Add full assistant response to session
                    with app.app_context():
                        if full_response.strip():
                            enhanced_session.add_message('assistant', full_response.strip())
                        db.session.commit()  # Save all changes
                    yield f"data: {json.dumps({'type': 'complete', 'content': 'Response complete'})}\n\n"
                
                elif chunk.type == 'error':
                    yield f"data: {json.dumps({'type': 'error', 'content': chunk.content})}\n\n"
        
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'content': f'Stream error: {str(e)}'})}\n\n"
    
    return Response(event_stream(), content_type='text/event-stream')

@app.route('/api/enhanced-chat/<session_id>/todos')
def get_session_todos_api(session_id):
    """Get current todos for a session"""
    enhanced_session = EnhancedChatSession.query.get_or_404(session_id)
    current_todos = get_session_todos(enhanced_session.streaming_session_id)
    
    return jsonify({
        'todos': current_todos,
        'session_info': get_session_info(enhanced_session.streaming_session_id)
    })

@app.route('/api/enhanced-chat/<session_id>/tool-usage')
def get_tool_usage_api(session_id):
    """Get tool usage statistics for a session"""
    enhanced_session = EnhancedChatSession.query.get_or_404(session_id)
    tool_usage = json.loads(enhanced_session.tool_usage) if enhanced_session.tool_usage else []
    
    # Calculate statistics
    total_tools = len(tool_usage)
    successful_tools = len([t for t in tool_usage if t.get('success', False)])
    avg_duration = sum(t.get('duration_ms', 0) for t in tool_usage) / total_tools if total_tools > 0 else 0
    
    tool_counts = {}
    for tool in tool_usage:
        name = tool.get('tool_name', 'unknown')
        tool_counts[name] = tool_counts.get(name, 0) + 1
    
    return jsonify({
        'tool_usage': tool_usage,
        'statistics': {
            'total_tools_used': total_tools,
            'successful_tools': successful_tools,
            'success_rate': (successful_tools / total_tools * 100) if total_tools > 0 else 0,
            'average_duration_ms': avg_duration,
            'tool_counts': tool_counts
        }
    })

# Initialize database
def init_db():
    """Initialize database and create sample data"""
    db.create_all()
    
    # Create sample bot if none exist
    if Bot.query.count() == 0:
        sample_bot = Bot(
            name="General Assistant",
            description="A helpful general-purpose AI assistant",
            system_prompt="You are a helpful, knowledgeable, and friendly AI assistant. Provide clear, accurate, and helpful responses to user questions."
        )
        db.session.add(sample_bot)
        db.session.commit()
        print("Created sample bot")

if __name__ == '__main__':
    with app.app_context():
        init_db()
    
    app.run(debug=True, host='0.0.0.0', port=5000)