
"""
first try with playwright 17.10.2025
"""

from browser_use import Agent, Controller
from langchain_anthropic import ChatAnthropic
import os
from dotenv import load_dotenv


#load the key 
load_dotenv(dotenv_path="../../.env")



# Definiere die Aufgabe
agent = Agent(
    task="""
    1. Go to https://www.customs.go.jp/english/tariff/index.htm
    2. Find the most recent tariff schedule (latest year and month)
    3. Click on it to open
    4. Find Chapter 61 (Apparel and clothing accessories)
    5. Click on the tariff rate link for Chapter 61
    6. Extract the URL and return it
    """,
    llm_config = {
            "provider": "anthropic",
            "model": "claude-3-5-sonnet-20241022",
            "api_key": os.environ.get("ANTHROPIC_API_KEY")
    }

)

result = agent.run()


#shows the tokens
if hasattr(result, "token_usage"):
        print("\n" + "="*60)
        print("TOKEN USAGE:")
        print(f"Input Tokens:  {result.token_usage.get('input_tokens', 'N/A')}")
        print(f"Output Tokens: {result.token_usage.get('output_tokens', 'N/A')}")
        print(f"Total Tokens:  {result.token_usage.get('total_tokens', 'N/A')}")
        print("="*60)
    

print(f"Result: {result}")
print(f"Chapter 61 URL: {result.final_result()}")
