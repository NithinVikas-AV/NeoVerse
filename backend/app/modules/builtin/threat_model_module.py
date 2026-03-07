"""
threat_model_module.py — Threat Modeling Module (STRIDE + DREAD + Tavily)

WHY THIS MODULE:
  Most threat models are generic: "consider SQL injection, consider XSS".
  This module makes threat analysis CONTEXT-AWARE by:
  1. Generating search queries specific to the tech stack
  2. Fetching LIVE CVE and threat intelligence from the web via Tavily
  3. Feeding that real-world data into the LLM's STRIDE/DREAD analysis

  A generic prompt says "consider authentication attacks".
  This module says "JWT bypass via algorithm confusion (CVE-2022-21449)
  affects your Java RS256 implementation — here's how to mitigate it."

  STRIDE = Spoofing, Tampering, Repudiation, Information Disclosure, DoS, Elevation
  DREAD = Damage, Reproducibility, Exploitability, Affected Users, Discoverability

WHAT IT DOES:
  1. Reads design output + requirements output from accumulated_context
  2. Generates 3-5 targeted security search queries (via LLM or heuristics)
  3. Runs those queries through Tavily web search
  4. Aggregates article summaries as threat intelligence
  5. Sends design + threat intel to Gemini for STRIDE/DREAD analysis

  This is the only module with TWO LLM calls (query gen + analysis) and
  one external API call (Tavily). That's intentional — threat modeling is
  the most research-intensive phase.
"""

from app.modules.core.base_module import BaseModule
from app.llm.llm_router import get_llm_client
from app.retrieval.tavily_client import TavilyClient
from app.retrieval.search_query_generator import SearchQueryGenerator


class ThreatModelModule(BaseModule):

    @property
    def module_id(self) -> str:
        return "threat_model"

    async def run(self, project_context, accumulated_context, llm_provider, log_callback):
        # ── Step 1: Generate search queries ──────────────────────────────────
        await log_callback("tool", "🔍 Generating threat intelligence search queries...", "threat_model")

        design_output = accumulated_context.get("design", "")
        requirements_output = accumulated_context.get("requirements", "")

        query_gen = SearchQueryGenerator()
        queries = await query_gen.generate(
            project_context=project_context,
            design_context=design_output,
        )

        # ── Step 2: Run Tavily searches ───────────────────────────────────────
        tavily = TavilyClient()
        all_articles = []

        for query in queries[:5]:  # Cap at 5 searches to control latency
            await log_callback("tool", f"🌐 Tavily search: '{query}'", "threat_model")
            try:
                articles = await tavily.search(query)
                all_articles.extend(articles)
            except Exception as e:
                await log_callback("warn", f"⚠ Search failed: {query}", "threat_model")

        await log_callback(
            "tool",
            f"← Retrieved {len(all_articles)} threat intelligence articles",
            "threat_model",
        )

        # ── Step 3: LLM STRIDE/DREAD Analysis ────────────────────────────────
        await log_callback("llm", f"→ Sending to {llm_provider or 'gemini'}: STRIDE/DREAD analysis", "threat_model")

        prompt_template = self._load_prompt("threat_model_prompt.txt")
        threat_intel = self._format_articles(all_articles)
        project_str = self._format_project_context(project_context)
        previous = self._format_previous_outputs(accumulated_context, ["requirements", "design"])

        prompt = prompt_template.format(
            project_context=project_str,
            previous_outputs=previous,
            threat_intelligence=threat_intel,
        )
        prompt += self._get_human_feedback(accumulated_context)

        client = await get_llm_client(llm_provider, module_id=self.module_id, log_callback=log_callback)
        output = await client.complete(prompt)

        await log_callback("llm", f"← Received: {len(output)} chars", "threat_model")
        return output

    def _format_articles(self, articles: list[dict]) -> str:
        """Format Tavily search results into readable threat intel context."""
        if not articles:
            return "No additional threat intelligence retrieved."

        sections = []
        for article in articles[:8]:  # Use top 8 most relevant
            title = article.get("title", "Unknown")
            snippet = article.get("content", "")[:400]
            url = article.get("url", "")
            sections.append(f"Source: {title}\nURL: {url}\nSummary: {snippet}")

        return "\n\n---\n\n".join(sections)
