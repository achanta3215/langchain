#!/usr/bin/env python3
"""
Simple LangChain example demonstrating basic functionality.
"""

import os
from dotenv import load_dotenv
from langchain.schema import HumanMessage, SystemMessage
from langchain.callbacks import get_openai_callback

load_dotenv()

def main():
    print("🦜 LangChain Project Started!")
    print("="*50)
    
    # Check if OpenAI API key is set
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("❌ OPENAI_API_KEY not found in environment variables.")
        print("Please copy .env.example to .env and add your API key.")
        return
    
    print("✅ Environment configured successfully!")
    print(f"📦 LangChain version: {langchain.__version__}")
    
    # Example of using LangChain components
    try:
        # Import after checking API key
        from langchain_openai import ChatOpenAI
        
        # Initialize the language model
        llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            temperature=0.7,
            api_key=api_key
        )
        
        # Create messages
        messages = [
            SystemMessage(content="You are a helpful AI assistant."),
            HumanMessage(content="What is LangChain and why is it useful?")
        ]
        
        print("🤖 Asking the AI about LangChain...")
        
        # Track token usage
        with get_openai_callback() as cb:
            response = llm.invoke(messages)
            print(f"💬 Response: {response.content}")
            print(f"📊 Tokens used: {cb.total_tokens}")
            print(f"💰 Cost: ${cb.total_cost:.4f}")
            
    except ImportError:
        print("⚠️  OpenAI package not installed. Install with: pip install langchain-openai")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print("="*50)
    print("🎉 LangChain example completed!")

if __name__ == "__main__":
    main()