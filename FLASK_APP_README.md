# 🤖 Claude Bot Manager Flask App

A complete web interface for creating, managing, and chatting with Claude-powered bots using your fixed-cost Claude CLI.

## 🚀 **Quick Start**

```bash
# 1. Activate environment
cd langchain-project
pyenv activate langchain-project

# 2. Start the app
python run_app.py

# 3. Open browser
http://localhost:5001
```

## ✨ **Features Built**

### **🏠 Dashboard**
- View all your bots
- Quick stats and overview
- Create new bots with one click

### **🤖 Bot Creation**
- Custom system prompts
- Description and naming
- Example prompts for different use cases

### **🔒 Secrets Management**
- Encrypted storage of API keys, database URLs, etc.
- Secrets are separate from system prompts
- Environment injection during conversations only

### **💬 Chat Interface**
- Real-time chat with your bots
- Conversation history
- Quick action buttons
- Session management

### **📊 Bot Management**
- Edit bot configurations
- Export bot settings (without secrets)
- Delete bots and sessions
- View chat history

## 🎯 **Core Components**

```
Flask App Structure:
├── app.py                    # Main Flask application
├── run_app.py               # Development startup script
├── claude_cli_wrapper.py    # Your existing Claude CLI integration
├── templates/               # HTML templates
│   ├── base.html           # Base template with Bootstrap
│   ├── index.html          # Dashboard
│   ├── create_bot.html     # Bot creation form
│   ├── chat.html           # Chat interface
│   ├── bot_detail.html     # Bot management
│   └── manage_secrets.html  # Secrets configuration
└── bots.db                 # SQLite database (auto-created)
```

## 💻 **How It Works**

### **1. Bot Creation Flow**
```
User creates bot → System prompt stored → Secrets encrypted separately
→ Bot ready for conversations
```

### **2. Chat Flow**
```
User message → Decrypt bot secrets → Inject into environment
→ Call Claude CLI with system prompt + conversation history  
→ Return response → Clean environment → Store conversation
```

### **3. Security Architecture**
- **System Prompts**: Stored in plain text (exportable)
- **Secrets**: Encrypted with industry-standard encryption
- **Environment**: Secrets temporarily injected only during chat
- **Sessions**: Conversation history stored separately

## 🔧 **Available Bot Types**

The app includes example system prompts for:

### **📝 Code Review Assistant**
```
You are an expert code reviewer. Analyze code for best practices, 
potential bugs, security issues, and performance optimizations.
```

### **🛠️ DevOps Assistant** 
```
You are a DevOps expert specializing in CI/CD, containerization, 
and cloud infrastructure. Help with Docker, Kubernetes, GitHub Actions.
```

### **📊 Data Analysis Assistant**
```
You are a data scientist and analyst. Help with data analysis, 
visualization, statistical modeling, and machine learning.
```

## 🔐 **Secrets Management**

### **Supported Secret Types**
- **API Keys**: `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`
- **Database URLs**: `DATABASE_URL`, `REDIS_URL`  
- **Auth Tokens**: `GITHUB_TOKEN`, `SLACK_TOKEN`
- **Custom**: Any environment variable your bot needs

### **Example Secrets JSON**
```json
{
  "OPENAI_API_KEY": "sk-1234567890abcdef...",
  "DATABASE_URL": "postgresql://user:pass@localhost/db",
  "GITHUB_TOKEN": "ghp_1234567890abcdef...",
  "CUSTOM_API_URL": "https://api.example.com"
}
```

## 🌐 **API Endpoints**

- `GET /` - Dashboard
- `GET /bot/create` - Create bot form
- `GET /bot/<id>` - Bot details
- `GET /bot/<id>/chat` - Chat interface  
- `POST /api/chat/<bot_id>/<session_id>` - Send message
- `GET /bot/<id>/export` - Export bot config
- `POST /bot/<id>/delete` - Delete bot

## 🚢 **Deployment Ready**

### **Export & Import**
- Export bot configurations (without secrets)
- Repackage bots for different environments
- Secrets managed separately for security

### **Environment Variables**
```bash
# Required
ENCRYPTION_KEY=your_32_char_encryption_key

# Optional  
FLASK_ENV=production
SECRET_KEY=your_flask_secret_key
```

## 💡 **Usage Examples**

### **1. Create a GitHub Assistant**
```
System Prompt: "You are a GitHub expert. Help with repository management, 
GitHub Actions, pull requests, and issue tracking."

Secrets: {"GITHUB_TOKEN": "ghp_..."}
```

### **2. Create a Database Helper** 
```
System Prompt: "You are a database expert. Help write SQL queries, 
optimize performance, and troubleshoot database issues."

Secrets: {"DATABASE_URL": "postgresql://..."}
```

### **3. Create a Code Generator**
```
System Prompt: "You are a senior software engineer. Generate clean, 
well-documented code with proper error handling and best practices."

Secrets: {"OPENAI_API_KEY": "sk-..."}  # If bot needs additional AI APIs
```

## 🎉 **What You've Built**

✅ **Complete Bot Management Platform**  
✅ **Secure Secrets Handling**  
✅ **Real-time Chat Interface**  
✅ **Fixed-Cost Claude CLI Integration**  
✅ **Export/Import Capabilities**  
✅ **Multi-Bot Support**  
✅ **Session Management**  
✅ **Bootstrap UI with Mobile Support**

## 🔄 **Next Steps**

1. **Create your first custom bot** with specific system prompt
2. **Add secrets** for bots that need external APIs
3. **Export configurations** for deployment to other environments
4. **Scale up** with multiple specialized bots for different tasks

Your Flask app is now a complete bot creation and management platform! 🚀