"""
input_normalizer.py — Multi-Format Input Normalization

WHY THIS FILE:
  Every module expects a consistent ProjectContext dict as input.
  But users provide project info in 4 different formats. Centralizing
  normalization here means modules never have to handle different input shapes.

  WHY NORMALIZATION MATTERS FOR SECURITY:
  - Prompt injection prevention: raw user text is sanitized before being
    inserted into LLM prompts
  - Consistent structure means the prompt templates can rely on specific fields
  - GitHub/ZIP inputs go through summarization to avoid overwhelming context windows

WHAT IT DOES:
  Converts text / form / GitHub URL / ZIP → normalized ProjectContext dict.
"""

import re
import zipfile
import io
import httpx
from app.utils.logger import get_logger

log = get_logger(__name__)

# Characters that could interfere with LLM prompts (basic prompt injection prevention)
DANGEROUS_PATTERNS = [
    r"ignore previous instructions",
    r"system prompt",
    r"you are now",
    r"<\|.*?\|>",   # Token injection patterns
]


class InputNormalizer:
    """
    Converts any input format into a normalized ProjectContext.
    """

    def from_text(self, description: str) -> dict:
        """
        Plain text → ProjectContext.
        Sanitizes input and extracts basic project info.
        """
        sanitized = self._sanitize(description)
        return {
            "project_name": "Unnamed Project",
            "description": sanitized,
            "tech_stack": "Not specified",
            "security_requirements": [],
            "repo_path": None,
            "input_type": "text",
        }

    def from_form(self, form_data) -> dict:
        """
        Structured form → ProjectContext.
        More complete data = better module outputs.
        """
        return {
            "project_name": self._sanitize(form_data.project_name),
            "description": self._sanitize(form_data.description),
            "tech_stack": self._sanitize(form_data.tech_stack or ""),
            "security_requirements": form_data.security_requirements or [],
            "repo_path": None,
            "input_type": "form",
        }

    async def from_github(self, repo_url: str) -> dict:
        """
        GitHub URL → Fetch README + file tree → ProjectContext.

        WHY: Existing projects need threat modeling too.
        We fetch the README and file listing to give modules context
        about what already exists in the codebase.
        """
        # Extract owner/repo from URL
        match = re.search(r"github\.com/([^/]+)/([^/\s]+)", repo_url)
        if not match:
            raise ValueError(f"Invalid GitHub URL: {repo_url}")

        owner, repo = match.group(1), match.group(2).rstrip(".git")
        api_base = f"https://api.github.com/repos/{owner}/{repo}"

        async with httpx.AsyncClient() as client:
            # Fetch README
            readme_text = ""
            try:
                r = await client.get(f"{api_base}/readme")
                if r.status_code == 200:
                    import base64
                    readme_text = base64.b64decode(r.json()["content"]).decode("utf-8")[:2000]
            except Exception:
                pass

            # Fetch repo metadata
            repo_meta = {}
            try:
                r = await client.get(api_base)
                repo_meta = r.json()
            except Exception:
                pass

        return {
            "project_name": repo,
            "description": readme_text or f"GitHub repository: {repo_url}",
            "tech_stack": repo_meta.get("language", "Unknown"),
            "security_requirements": [],
            "repo_path": repo_url,
            "input_type": "github",
        }

    async def from_zip(self, contents: bytes, filename: str) -> dict:
        """
        ZIP upload → Extract key files → ProjectContext.
        Reads README, requirements.txt, package.json etc. for context.
        """
        key_files_content = []
        try:
            with zipfile.ZipFile(io.BytesIO(contents)) as zf:
                for name in zf.namelist():
                    basename = name.split("/")[-1].lower()
                    if basename in {"readme.md", "readme.txt", "requirements.txt", "package.json"}:
                        try:
                            text = zf.read(name).decode("utf-8", errors="ignore")[:1000]
                            key_files_content.append(f"--- {name} ---\n{text}")
                        except Exception:
                            pass
        except Exception as e:
            log.warning("zip_parse_error", error=str(e))

        description = "\n\n".join(key_files_content) or f"ZIP upload: {filename}"
        return {
            "project_name": filename.replace(".zip", ""),
            "description": self._sanitize(description),
            "tech_stack": "Extracted from ZIP",
            "security_requirements": [],
            "repo_path": None,
            "input_type": "zip",
        }

    def _sanitize(self, text: str) -> str:
        """
        Remove prompt injection patterns and excessive whitespace.
        WHY: User input is injected directly into LLM prompts.
        Without sanitization, a malicious user could override system instructions.
        """
        if not text:
            return ""
        for pattern in DANGEROUS_PATTERNS:
            text = re.sub(pattern, "[REDACTED]", text, flags=re.IGNORECASE)
        # Normalize whitespace
        text = re.sub(r"\s+", " ", text).strip()
        return text[:5000]  # Hard cap on input length
