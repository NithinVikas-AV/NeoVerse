"""
services/module_service.py — Module Library Service

Handles both built-in module catalog (static) and custom modules (DB-persisted).
Custom modules are also registered in the ModuleRegistry at creation time
so the execution engine can run them immediately without restarting.
"""

import re
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.custom_module import CustomModule
from app.schemas.module_schema import CustomModuleCreate
from app.utils.logger import get_logger

log = get_logger(__name__)

BUILTIN_MODULE_CATALOG = [
    {"id": "requirements", "name": "Requirements Analysis", "type": "prompt", "icon": "📋",
     "description": "Generates functional & security requirements from project description",
     "default_llm": "gemini", "color": "#58a6ff"},
    {"id": "design", "name": "Design Generation", "type": "prompt", "icon": "🏗️",
     "description": "Produces system architecture and component breakdowns",
     "default_llm": "gemini", "color": "#bc8cff"},
    {"id": "threat_model", "name": "Threat Modeling", "type": "tool+prompt", "icon": "🎯",
     "description": "STRIDE/DREAD analysis with live web threat intelligence via Tavily",
     "default_llm": "gemini", "color": "#f0a500"},
    {"id": "secure_code", "name": "Secure Code Generation", "type": "prompt", "icon": "⚡",
     "description": "Generates code with security controls based on threat model",
     "default_llm": "groq", "color": "#39d353"},
    {"id": "sast", "name": "SAST Scan", "type": "tool", "icon": "🔍",
     "description": "Static analysis using Semgrep + Bandit on generated code",
     "default_llm": None, "color": "#f85149"},
    {"id": "report", "name": "Security Report", "type": "prompt", "icon": "📊",
     "description": "Compiles all outputs into an executive security report",
     "default_llm": "gemini", "color": "#58a6ff"},
]


def _slugify(name: str) -> str:
    """Convert 'GDPR Compliance Check' -> 'gdpr_compliance_check'"""
    slug = re.sub(r"[^\w\s]", "", name.lower())
    slug = re.sub(r"\s+", "_", slug.strip())
    return slug[:80]


class ModuleService:
    def __init__(self, db: AsyncSession | None):
        self.db = db

    def get_builtin_modules(self) -> list[dict]:
        return BUILTIN_MODULE_CATALOG

    async def list_custom_modules(self) -> list[CustomModule]:
        result = await self.db.execute(
            select(CustomModule).order_by(CustomModule.created_at.desc())
        )
        return result.scalars().all()

    async def get_custom_module(self, module_id: int) -> CustomModule | None:
        return await self.db.get(CustomModule, module_id)

    async def create_custom_module(self, payload: CustomModuleCreate) -> CustomModule:
        """
        Persists a custom module to the DB and registers it in the
        ModuleRegistry so it's immediately executable in workflows.
        """
        slug = _slugify(payload.name)

        # Ensure slug is unique
        existing = await self.db.execute(
            select(CustomModule).where(CustomModule.slug == slug)
        )
        if existing.scalar_one_or_none():
            slug = f"{slug}_{hash(payload.name) % 10000}"

        module = CustomModule(
            slug=slug,
            name=payload.name,
            description=payload.description,
            icon=payload.icon or "🔧",
            color=payload.color or "#8b949e",
            prompt_template=payload.prompt_template,
            llm_provider=payload.llm_provider or "gemini",
            completion_criteria=payload.completion_criteria,
            use_full_context=payload.use_full_context if payload.use_full_context is not None else True,
            tags=",".join(payload.tags) if payload.tags else None,
        )
        self.db.add(module)
        await self.db.flush()

        # Register in the live registry so it's immediately usable
        self._register_in_registry(module)
        log.info("custom_module_created", slug=slug, name=payload.name)
        return module

    async def update_custom_module(self, module_id: int, payload: CustomModuleCreate) -> CustomModule | None:
        module = await self.get_custom_module(module_id)
        if not module:
            return None
        module.name = payload.name
        module.description = payload.description
        module.icon = payload.icon or module.icon
        module.color = payload.color or module.color
        module.prompt_template = payload.prompt_template
        module.llm_provider = payload.llm_provider or module.llm_provider
        module.completion_criteria = payload.completion_criteria
        if payload.use_full_context is not None:
            module.use_full_context = payload.use_full_context
        module.tags = ",".join(payload.tags) if payload.tags else module.tags
        await self.db.flush()
        self._register_in_registry(module)
        return module

    async def delete_custom_module(self, module_id: int) -> bool:
        module = await self.get_custom_module(module_id)
        if not module:
            return False
        await self.db.delete(module)
        await self.db.flush()
        return True

    async def load_all_into_registry(self):
        """
        Called on app startup to re-register all custom modules from DB.
        WHY: The registry is in-memory; it loses custom modules on restart.
        """
        if not self.db:
            return
        modules = await self.list_custom_modules()
        for module in modules:
            self._register_in_registry(module)
        log.info("custom_modules_loaded", count=len(modules))

    def _register_in_registry(self, module: CustomModule):
        """Register this module in the live execution engine registry."""
        try:
            from app.core.module_registry import ModuleRegistry
            from app.modules.custom.custom_module_executor import CustomModuleExecutor
            registry = ModuleRegistry()
            registry.register(module.slug, CustomModuleExecutor(module))
        except Exception as e:
            log.error("registry_register_failed", slug=module.slug, error=str(e))
