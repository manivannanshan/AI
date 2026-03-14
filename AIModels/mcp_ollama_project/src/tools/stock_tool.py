"""
Stock Tool - Get real-time stock data from NSE India
"""

import yfinance as yf
from datetime import datetime
from typing import Dict
import os
import sys

# Add src directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from base_tool import BaseTool, ToolResult


class StockTool(BaseTool):
    """Tool for fetching NSE India stock data"""

    DEFAULT_SYMBOLS = ["RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ADANIENT.NS", "ICICIBANK.NS", "SBIN.NS", "BAJFINANCE.NS", "WIPRO.NS", "LT.NS"]

    def get_name(self) -> str:
        return "get_stock_data"

    def get_description(self) -> str:
        return "Get real-time or historical stock data for NSE India stocks."

    def get_parameters(self) -> Dict:
        return {"type": "object", "properties": {"symbols": {"type": "array", "items": {"type": "string"}, "description": "List of NSE stock symbols"}, "period": {"type": "string", "enum": ["1d", "5d",
"1wk", "1mo", "3mo", "1y"], "description": "Time period", "default": "1mo"}}, "required": []}

    async def execute(self, **kwargs) -> ToolResult:
        try:
            symbols = kwargs.get("symbols", self.DEFAULT_SYMBOLS)
            period = kwargs.get("period", "1mo")
            nse_symbols = [s if ".NS" in s else f"{s}.NS" for s in symbols]
            results = []
            for symbol in nse_symbols:
                try:
                    ticker = yf.Ticker(symbol)
                    info = ticker.info
                    stock_data = {"symbol": symbol.replace(".NS", ""), "current_price": info.get("currentPrice") or info.get("regularMarketPreviousClose"), "previous_close":
info.get("regularMarketPreviousClose"), "day_high": info.get("dayHigh"), "day_low": info.get("dayLow"), "volume": info.get("volume"), "name": info.get("longName") or info.get("shortName"), "updated":
datetime.now().isoformat()}
                    if stock_data["current_price"] and stock_data["previous_close"]:
                        change = stock_data["current_price"] - stock_data["previous_close"]
                        pct_change = (change / stock_data["previous_close"]) * 100
                        stock_data["change"] = round(change, 2)
                        stock_data["pct_change"] = round(pct_change, 2)
                    results.append(stock_data)
                except Exception as e:
                    results.append({"symbol": symbol.replace(".NS", ""), "error": str(e)})
            return ToolResult(success=True, data=results)
        except Exception as e:
            return ToolResult(success=False, data=None, error=str(e))


class StockMoverTool(BaseTool):
    """Tool to find stocks that moved significantly"""

    def get_name(self) -> str:
        return "find_stock_movers"

    def get_description(self) -> str:
        return "Find NSE stocks that have moved significantly from their previous close price."

    def get_parameters(self) -> Dict:
        return {"type": "object", "properties": {"threshold": {"type": "number", "description": "Minimum percentage change", "default": 5.0}, "direction": {"type": "string", "enum": ["up", "down",
"both"], "description": "Filter by direction", "default": "both"}, "limit": {"type": "integer", "description": "Maximum stocks to return", "default": 10}}, "required": []}

    async def execute(self, **kwargs) -> ToolResult:
        try:
            threshold = kwargs.get("threshold", 5.0)
            direction = kwargs.get("direction", "both")
            limit = kwargs.get("limit", 10)
            stock_tool = StockTool()
            result = await stock_tool.execute(symbols=StockTool.DEFAULT_SYMBOLS, period="2d")
            if not result.success:
                return result
            movers = []
            for stock in result.data:
                if "error" in stock:
                    continue
                pct_change = stock.get("pct_change", 0)
                if abs(pct_change) < threshold:
                    continue
                if direction == "up" and pct_change < 0:
                    continue
                if direction == "down" and pct_change > 0:
                    continue
                movers.append(stock)
            movers.sort(key=lambda x: abs(x.get("pct_change", 0)), reverse=True)
            movers = movers[:limit]
            return ToolResult(success=True, data={"threshold": threshold, "direction": direction, "count": len(movers), "movers": movers})
        except Exception as e:
            return ToolResult(success=False, data=None, error=str(e))
