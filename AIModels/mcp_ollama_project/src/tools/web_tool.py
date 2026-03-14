"""
Web Search Tool - Search the web for information
"""

import requests
from bs4 import BeautifulSoup
from typing import Dict
import os
import sys

# Add src directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from base_tool import BaseTool, ToolResult


class WebSearchTool(BaseTool):
    """Tool for web searching and scraping"""

    def get_name(self) -> str:
        return "web_search"

    def get_description(self) -> str:
        return "Search the web for information and retrieve web page content."

    def get_parameters(self) -> Dict:
        return {"type": "object", "properties": {"query": {"type": "string", "description": "Search query"}, "url": {"type": "string", "description": "Specific URL to fetch"}, "max_results": {"type":
"integer", "description": "Maximum results", "default": 5}}, "required": []}

    async def execute(self, **kwargs) -> ToolResult:
        try:
            query = kwargs.get("query")
            url = kwargs.get("url")
            max_results = kwargs.get("max_results", 5)
            if url:
                return await self._fetch_url(url)
            elif query:
                return await self._search(query, max_results)
            else:
                return ToolResult(success=False, data=None, error="Either query or url must be provided")
        except Exception as e:
            return ToolResult(success=False, data=None, error=str(e))

    async def _search(self, query: str, max_results: int) -> ToolResult:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        search_url = f"https://html.duckduckgo.com/html/?q={requests.utils.quote(query)}"
        response = requests.get(search_url, headers=headers, timeout=10)
        if response.status_code != 200:
            return ToolResult(success=False, data=None, error="Search failed")
        soup = BeautifulSoup(response.text, "html.parser")
        results = []
        for result in soup.select(".result")[:max_results]:
            title = result.select_one(".result__title")
            link = result.select_one(".result__url")
            snippet = result.select_one(".result__snippet")
            if title and link:
                results.append({"title": title.get_text(strip=True), "url": link.get_text(strip=True), "snippet": snippet.get_text(strip=True) if snippet else ""})
        return ToolResult(success=True, data={"results": results, "query": query})

    async def _fetch_url(self, url: str) -> ToolResult:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(url, headers=headers, timeout=15)
        if response.status_code != 200:
            return ToolResult(success=False, data=None, error="Failed to fetch URL")
        soup = BeautifulSoup(response.text, "html.parser")
        for script in soup(["script", "style"]):
            script.decompose()
        title = soup.title.string if soup.title else "No title"
        text = soup.get_text(separator="\n", strip=True)
        if len(text) > 5000:
            text = text[:5000] + "..."
        return ToolResult(success=True, data={"url": url, "title": title, "content": text})
