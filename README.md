# LangChain + Claude CLI Project

LangChain wrapper for Claude CLI with **fixed-cost billing** instead of pay-per-token API charges.

## 🚀 Essential Commands

### Start Virtual Environment
```bash
cd langchain-project
source ~/.zshrc  # Load pyenv
pyenv local langchain-project
pip install -r requirements.txt
```

### Test Everything Works  
```bash
python test_claude_cli.py
```

### Run Available Scripts
```bash
python test_claude_cli.py      # Test Claude CLI integration
python example_claude_cli.py   # See usage examples  
python main.py                 # Basic LangChain demo
```

## 🔧 Reinstall After Code Changes

```bash
# If you modify requirements.txt
pip install -r requirements.txt

# If environment gets corrupted
pyenv virtualenv-delete langchain-project
pyenv virtualenv 3.11.5 langchain-project  
pyenv local langchain-project
pip install -r requirements.txt
```

## 💻 Quick Usage

```python
# Instead of ChatAnthropic (API billing)
from claude_cli_wrapper import ClaudeCLI
llm = ClaudeCLI()

# Use in any LangChain workflow
from langchain_core.messages import HumanMessage
response = llm.invoke([HumanMessage("Hello!")])
print(response.content)
```

## 🆘 Common Issues

**Environment not working?**
```bash
source ~/.zshrc
pyenv local langchain-project
```

**Python not found?**
```bash
pyenv install 3.11.5
pyenv virtualenv 3.11.5 langchain-project
```

**Claude CLI errors?**
```bash
claude --version  # Check installation
```