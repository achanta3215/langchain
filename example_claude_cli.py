#!/usr/bin/env python3
"""
Example usage of ClaudeCLI wrapper - demonstrates drop-in replacement for ChatAnthropic.
Shows how to use fixed-cost Claude CLI billing within LangChain workflows.
"""

import os
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain.chains import LLMChain
from langchain_core.prompts import ChatPromptTemplate

# Import our custom Claude CLI wrapper
from claude_cli_wrapper import ClaudeCLI, create_claude_cli

load_dotenv()

def basic_example():
    """Basic usage example - direct message handling."""
    print("🔧 Basic ClaudeCLI Example")
    print("=" * 50)
    
    # Create Claude CLI instance (drop-in replacement for ChatAnthropic)
    llm = create_claude_cli(
        model="claude-3-5-sonnet-20241022",
        temperature=0.7,
        max_tokens=1000
    )
    
    # Create messages just like with ChatAnthropic
    messages = [
        SystemMessage(content="You are a helpful coding assistant."),
        HumanMessage(content="Explain the benefits of using fixed-cost LLM pricing vs pay-per-token.")
    ]
    
    try:
        print("🤖 Calling Claude CLI...")
        response = llm.invoke(messages)
        print(f"💬 Response: {response.content}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("Make sure Claude CLI is installed and available in PATH")

def chain_example():
    """Example using ClaudeCLI in a LangChain chain."""
    print("\\n🔗 LangChain Chain Example")
    print("=" * 50)
    
    # Create Claude CLI instance
    llm = ClaudeCLI(
        model="claude-3-5-sonnet-20241022",
        temperature=0.3,
        max_tokens=500
    )
    
    # Create a prompt template
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an expert Python developer."),
        ("human", "Write a simple {language} function that {task}. Include docstring and type hints.")
    ])
    
    # Create chain (works exactly like with ChatAnthropic!)
    chain = prompt | llm
    
    try:
        print("🔗 Running chain with Claude CLI...")
        response = chain.invoke({
            "language": "Python",
            "task": "calculates the factorial of a number"
        })
        
        print(f"💬 Generated Code:\\n{response.content}")
        
    except Exception as e:
        print(f"❌ Chain error: {e}")

def comparison_example():
    """Show how to easily switch between API and CLI versions."""
    print("\\n🔄 API vs CLI Comparison")
    print("=" * 50)
    
    # This is how you'd normally use ChatAnthropic (API billing)
    print("📊 API Version (pay-per-token):")
    print("from langchain_anthropic import ChatAnthropic")
    print("llm = ChatAnthropic(model='claude-3-5-sonnet-20241022')")
    
    print("\\n💰 CLI Version (fixed cost):")
    print("from claude_cli_wrapper import ClaudeCLI")
    print("llm = ClaudeCLI(model='claude-3-5-sonnet-20241022')")
    
    print("\\n✅ Both work identically in LangChain chains, agents, and tools!")

def advanced_chain_example():
    """Advanced example with multiple chain steps."""
    print("\\n🚀 Advanced Chain Example")
    print("=" * 50)
    
    llm = create_claude_cli(temperature=0.5)
    
    # Multi-step chain
    step1_prompt = ChatPromptTemplate.from_template(
        "Generate a creative business idea for: {industry}"
    )
    
    step2_prompt = ChatPromptTemplate.from_template(
        "Create a marketing slogan for this business idea: {idea}"
    )
    
    # Chain the steps
    chain1 = step1_prompt | llm
    chain2 = step2_prompt | llm
    
    try:
        print("🎯 Step 1: Generate business idea...")
        idea_response = chain1.invoke({"industry": "sustainable technology"})
        business_idea = idea_response.content
        print(f"💡 Business Idea: {business_idea[:100]}...")
        
        print("\\n🎯 Step 2: Create marketing slogan...")
        slogan_response = chain2.invoke({"idea": business_idea})
        print(f"📢 Marketing Slogan: {slogan_response.content}")
        
    except Exception as e:
        print(f"❌ Advanced chain error: {e}")

def main():
    """Run all examples."""
    print("🦜 ClaudeCLI LangChain Integration Examples")
    print("This demonstrates fixed-cost Claude CLI usage in LangChain")
    print("=" * 70)
    
    # Run examples
    basic_example()
    chain_example()
    comparison_example()
    advanced_chain_example()
    
    print("\\n" + "=" * 70)
    print("🎉 Examples completed!")
    print("💡 You can now use ClaudeCLI anywhere you'd use ChatAnthropic")
    print("💰 Benefit: Fixed cost instead of per-token billing")

if __name__ == "__main__":
    main()