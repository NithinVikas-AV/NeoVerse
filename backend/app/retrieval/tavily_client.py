"""
tavily_client.py — Tavily Web Search Client

WHY THIS FILE:
  The threat modeling module needs CURRENT security intelligence.
  CVEs from 2024, newly discovered attack patterns, real-world breach
  reports — this information doesn't exist in any LLM's training data.

  Tavily is a search API purpose-built for LLM applications:
  - Returns clean, structured results (not raw HTML)
  - Filters spam/ads automatically
  - Includes content snippets (not just URLs)
  - Optimized for security and research queries

  WHY NOT GOOGLE/BING API:
  - Those return raw HTML requiring scraping
  - Tavily is designed for exactly this use case
  - Results are already LLM-consumable

WHAT IT DOES:
  Sends search queries to Tavily API and returns structured article results.
"""

import httpx
from app.utils.logger import get_logger
from app.config import settings

log = get_logger(__name__)


class TavilyClient:
    """
    Searches for real-world security intelligence via Tavily.
    Used by ThreatModelModule to enrich STRIDE/DREAD analysis.
    """

    API_URL = "https://api.tavily.com/search"

    async def search(self, query: str, max_results: int = 5) -> list[dict]:
        """
        Execute a web search and return structured results.

        Args:
            query: Search query (e.g. "JWT bypass vulnerability 2024 CVE")
            max_results: Maximum number of results to return

        Returns:
            List of article dicts with title, url, content
        """
        if not settings.tavily_api_key:
            log.warning("tavily_no_api_key")
            return []

        payload = {
            "api_key": settings.tavily_api_key,
            "query": query,
            "search_depth": "basic",
            "max_results": max_results,
            "include_answer": False,
            "include_domains": [
                "nvd.nist.gov",
                "cve.mitre.org",
                "owasp.org",
                "portswigger.net",
                "snyk.io",
                "securityfocus.com",
            ],  # Prefer authoritative security sources
        }

        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.post(self.API_URL, json=payload)
                response.raise_for_status()
                data = response.json()
                results = data.get("results", [])
                log.info("tavily_search", query=query, results=len(results))
                return results
            except Exception as e:
                log.warning("tavily_search_error", query=query, error=str(e))
                return []
