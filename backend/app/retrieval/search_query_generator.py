"""
search_query_generator.py — Threat Intelligence Query Generator

WHY THIS FILE:
  We need to search for SPECIFIC threats relevant to this project's
  tech stack, not generic security articles. Generic queries like
  "security vulnerabilities" return useless results.

  We generate queries like:
  - "Flask Python JWT authentication bypass CVE 2024"
  - "PostgreSQL SQL injection parameterized queries OWASP"
  - "REST API rate limiting bypass techniques 2024"

  These queries are derived from the project's tech stack and the
  design module's architecture output.

WHAT IT DOES:
  Given project context and design output, generates 3-5 targeted
  threat intelligence search queries. Uses heuristics first, with
  an optional LLM fallback for complex tech stacks.
"""

import re
from app.utils.logger import get_logger

log = get_logger(__name__)

# Security topic heuristics based on common tech patterns
TECH_SECURITY_TOPICS = {
    "flask": ["Flask Python security vulnerabilities 2024", "SSTI Flask template injection"],
    "django": ["Django CSRF SQL injection security 2024"],
    "fastapi": ["FastAPI authentication JWT OAuth2 security"],
    "jwt": ["JWT algorithm confusion attack CVE bypass"],
    "postgresql": ["PostgreSQL SQL injection prevention OWASP"],
    "mysql": ["MySQL SQL injection parameterized queries"],
    "redis": ["Redis authentication bypass security misconfiguration"],
    "docker": ["Docker container escape privilege escalation 2024"],
    "aws": ["AWS IAM privilege escalation S3 bucket exposure"],
    "rest api": ["REST API broken authentication OWASP Top 10"],
    "react": ["React XSS dangerouslySetInnerHTML security"],
    "node": ["Node.js prototype pollution security vulnerabilities"],
    "authentication": ["authentication bypass vulnerabilities OWASP A07"],
    "payment": ["payment processing security PCI-DSS vulnerabilities"],
    "banking": ["financial application security threats OWASP"],
}

DEFAULT_QUERIES = [
    "OWASP Top 10 web application vulnerabilities 2024",
    "API security authentication authorization vulnerabilities",
    "injection attacks prevention best practices 2024",
]


class SearchQueryGenerator:
    """
    Generates targeted security search queries from project context.
    """

    async def generate(
        self, project_context: dict, design_context: str
    ) -> list[str]:
        """
        Generate search queries for threat intelligence.

        Args:
            project_context: Normalized project info (tech_stack, description)
            design_context: Design module output (architecture description)

        Returns:
            List of 3-5 targeted search query strings
        """
        queries = set()
        tech_stack = (project_context.get("tech_stack") or "").lower()
        description = (project_context.get("description") or "").lower()
        combined = f"{tech_stack} {description} {design_context.lower()}"

        # Match tech keywords → security queries
        for keyword, topic_queries in TECH_SECURITY_TOPICS.items():
            if keyword in combined:
                queries.update(topic_queries[:2])  # Max 2 per topic

        # Add default queries if we don't have enough
        if len(queries) < 3:
            queries.update(DEFAULT_QUERIES)

        result = list(queries)[:5]  # Cap at 5 searches
        log.info("queries_generated", count=len(result), queries=result)
        return result
