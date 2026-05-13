from __future__ import annotations
import json
import os
import httpx
from src.tools.base import Tool, ToolResult


class WebSearch(Tool):
    name = "web_search"
    description = "Search the web for current information. Returns a list of results with titles, URLs, and summaries."
    input_schema = {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "The search query"},
            "count": {"type": "integer", "description": "Number of results (max 10)", "default": 5},
        },
        "required": ["query"],
    }

    async def run(self, query: str, count: int = 5, **kwargs) -> ToolResult:
        api_key = os.environ.get("FIRECRAWL_API_KEY")
        if api_key:
            return await self._firecrawl_search(query, min(count, 10), api_key)
        return await self._duckduckgo_search(query, min(count, 10))

    async def _firecrawl_search(self, query: str, count: int, api_key: str) -> ToolResult:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.post(
                "https://api.firecrawl.dev/v1/search",
                headers={"Authorization": f"Bearer {api_key}"},
                json={"query": query, "pageSize": count},
            )
            if r.status_code != 200:
                return ToolResult(success=False, error=f"Search API error: {r.status_code}")
            data = r.json()
            results = []
            for item in (data.get("data", []) or [])[:count]:
                results.append({
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "snippet": item.get("description", ""),
                })
            return ToolResult(success=True, data=results)

    async def _duckduckgo_search(self, query: str, count: int) -> ToolResult:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
            r = await client.get(
                "https://html.duckduckgo.com/html/",
                params={"q": query},
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if r.status_code != 200:
                return ToolResult(success=False, error=f"DuckDuckGo error: {r.status_code}")
            import re
            from urllib.parse import unquote
            results = []
            for item in re.finditer(
                r'class="result__a"[^>]*href="([^"]*)"[^>]*>(.*?)</a>.*?class="result__snippet"[^>]*>(.*?)</(?:a|div)>',
                r.text, re.DOTALL,
            ):
                url = unquote(re.sub(r"^//", "", item.group(1).split("&uddg=")[-1] if "&uddg=" in item.group(1) else item.group(1)))
                title = re.sub(r"<[^>]+>", "", item.group(2)).strip()
                snippet = re.sub(r"<[^>]+>", "", item.group(3)).strip()
                results.append({"title": title, "url": url, "snippet": snippet})
                if len(results) >= count:
                    break
            return ToolResult(success=True, data=results)


class WebFetch(Tool):
    name = "web_fetch"
    description = "Fetch and extract the text content from a URL."
    input_schema = {
        "type": "object",
        "properties": {
            "url": {"type": "string", "description": "The URL to fetch"},
        },
        "required": ["url"],
    }

    async def run(self, url: str, **kwargs) -> ToolResult:
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
            try:
                r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
                r.raise_for_status()
            except httpx.HTTPError as e:
                return ToolResult(success=False, error=str(e))
            import re
            text = re.sub(r"<script[^>]*>.*?</script>", "", r.text, flags=re.DOTALL)
            text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL)
            text = re.sub(r"<[^>]+>", " ", text)
            text = re.sub(r"\s+", " ", text).strip()[:8000]
            return ToolResult(success=True, data=text)
