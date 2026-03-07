"""
module_registry.py — Module Lookup Registry

Uses lazy imports: modules are only imported when first accessed.
This prevents a bad import in one module from crashing the entire app.
"""

from app.utils.logger import get_logger

log = get_logger(__name__)


class ModuleRegistry:
    # Class-level shared state — all instances share the same registry.
    # WHY: ExecutionEngine and ModuleService both create ModuleRegistry().
    # Without shared state, custom modules registered by ModuleService
    # were invisible to ExecutionEngine (they were in a different instance).
    _modules: dict = {}
    _loaded: bool = False

    def __init__(self):
        pass  # Uses class-level shared state

    def _load_builtins(self):
        if self._loaded:
            return
        self._loaded = True
        for mod_id, mod_path, cls_name in [
            ("requirements", "app.modules.builtin.requirements_module", "RequirementsModule"),
            ("design", "app.modules.builtin.design_module", "DesignModule"),
            ("threat_model", "app.modules.builtin.threat_model_module", "ThreatModelModule"),
            ("secure_code", "app.modules.builtin.secure_code_module", "SecureCodeModule"),
            ("sast", "app.modules.builtin.sast_module", "SASTModule"),
            ("report", "app.modules.builtin.report_module", "ReportModule"),
        ]:
            try:
                import importlib
                mod = importlib.import_module(mod_path)
                cls = getattr(mod, cls_name)
                self._modules[mod_id] = cls()
            except Exception as e:
                log.error("module_load_failed", module=mod_id, error=str(e))

    def get_module(self, module_id: str):
        self._load_builtins()
        module = self._modules.get(module_id)
        if not module:
            raise ValueError(
                f"Module '{module_id}' not found. Available: {list(self._modules.keys())}"
            )
        return module

    def register(self, module_id: str, module_instance):
        log.info("module_registered", module_id=module_id)
        self._modules[module_id] = module_instance

    def list_module_ids(self) -> list[str]:
        self._load_builtins()
        return list(self._modules.keys())
