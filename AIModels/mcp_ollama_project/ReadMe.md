"""
Quick Start with MiniMax Cloud:

1. Get API key from https://platform.minimax.ai

2. Update config/config.yaml with your API key:
   minimax:
     api_key: "your_api_key_here"

3. Run with MiniMax (cloud):
   python -m src.main --backend minimax

4. Run with Ollama (local):
   python -m src.main --backend ollama

5. Run in hybrid mode:
   python -m src.main --backend hybrid
"""

# Example: Direct MiniMax usage
# =============================

async def direct_minimax_example():
    # Create client
    client = MiniMaxClient(
        api_key="YOUR_MINIMAX_API_KEY",
        model="abab6.5s-chat"
    )

    # Simple chat
    response = client.chat(
        messages=[
            {"role": "user", "content": "What is artificial intelligence?"}
        ],
        temperature=0.7
    )

    print(f"Response: {response.content}")
    print(f"Usage: {response.usage}")

# Example: Stock analysis with MiniMax
# =====================================

async def stock_analysis_minimax():
    from src.tools import StockTool

    # Get stock data
    stock_tool = StockTool()
    stock_result = await stock_tool.execute(
        symbols=["RELIANCE", "TCS", "INFY"],
        period="1mo"
    )

    # Analyze with MiniMax
    client = MiniMaxClient(
        api_key="YOUR_MINIMAX_API_KEY",
        model="abab6.5s-chat"
    )

    prompt = f"""Analyze these NSE stocks:
{stock_result.data}

Provide investment recommendations."""

    response = client.generate(prompt=prompt)
    print(response)
```

---