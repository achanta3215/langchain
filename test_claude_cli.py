#!/usr/bin/env python3
"""
Test script for ClaudeCLI wrapper to verify it works with Claude CLI.
Run this to validate your setup before using in production.
"""

import subprocess
from claude_cli_wrapper import ClaudeCLI
from langchain_core.messages import HumanMessage, SystemMessage

def test_claude_cli_availability():
    """Test if Claude CLI is available and working."""
    print("🔍 Testing Claude CLI availability...")
    
    try:
        result = subprocess.run(
            ["claude", "--version"],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode == 0:
            print(f"✅ Claude CLI found: {result.stdout.strip()}")
            return True
        else:
            print(f"❌ Claude CLI error: {result.stderr}")
            return False
            
    except FileNotFoundError:
        print("❌ Claude CLI not found in PATH")
        print("   Install Claude CLI first: https://claude.ai/cli")
        return False
    except subprocess.TimeoutExpired:
        print("❌ Claude CLI timed out")
        return False

def test_basic_wrapper():
    """Test basic wrapper functionality."""
    print("\\n🧪 Testing ClaudeCLI wrapper...")
    
    llm = ClaudeCLI(
        model="claude-3-5-sonnet-20241022",
        max_tokens=100,
        temperature=0.3
    )
    
    messages = [
        SystemMessage(content="You are a test assistant. Keep responses brief."),
        HumanMessage(content="Say 'Hello from Claude CLI!' and nothing else.")
    ]
    
    try:
        print("🤖 Calling Claude CLI wrapper...")
        response = llm.invoke(messages)
        print(f"📝 Response: {response.content}")
        
        # Basic validation
        if "Hello from Claude CLI" in response.content:
            print("✅ Wrapper working correctly!")
            return True
        else:
            print("⚠️  Unexpected response format")
            return False
            
    except Exception as e:
        print(f"❌ Wrapper error: {e}")
        return False

def test_json_output():
    """Test if Claude CLI returns valid JSON."""
    print("\\n📊 Testing Claude CLI JSON output...")
    
    try:
        result = subprocess.run(
            ["claude", "chat", "--output-format", "json"],
            input="Say hello in exactly 3 words.",
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            print("✅ Claude CLI JSON command executed successfully")
            print(f"📄 Raw output: {result.stdout[:200]}...")
            
            import json
            try:
                parsed = json.loads(result.stdout)
                print("✅ JSON parsing successful")
                print(f"🔑 JSON keys: {list(parsed.keys())}")
                return True
            except json.JSONDecodeError as e:
                print(f"❌ JSON parsing failed: {e}")
                return False
        else:
            print(f"❌ Claude CLI command failed: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing JSON output: {e}")
        return False

def run_all_tests():
    """Run all tests and report results."""
    print("🧪 ClaudeCLI Wrapper Test Suite")
    print("=" * 50)
    
    tests = [
        ("CLI Availability", test_claude_cli_availability),
        ("JSON Output", test_json_output),
        ("Wrapper Integration", test_basic_wrapper),
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\\n▶️  Running: {test_name}")
        success = test_func()
        results.append((test_name, success))
    
    print("\\n" + "=" * 50)
    print("📊 Test Results Summary:")
    
    all_passed = True
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"  {test_name}: {status}")
        if not success:
            all_passed = False
    
    print("\\n" + "=" * 50)
    if all_passed:
        print("🎉 All tests passed! ClaudeCLI wrapper is ready to use.")
        print("💡 You can now use it in your LangChain workflows with fixed-cost billing.")
    else:
        print("⚠️  Some tests failed. Check Claude CLI installation and configuration.")
        print("📖 Troubleshooting:")
        print("   1. Install Claude CLI: https://claude.ai/cli")
        print("   2. Authenticate: claude auth login")
        print("   3. Test manually: claude chat 'hello'")
    
    return all_passed

if __name__ == "__main__":
    run_all_tests()