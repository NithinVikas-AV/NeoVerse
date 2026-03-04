# pipeline/orchestrator.py
# ─────────────────────────────────────────────────────────────────────────────
# Runs each SDLC stage in order and collects results.
# Each stage is isolated — add/remove/reorder without touching others.
# ─────────────────────────────────────────────────────────────────────────────
import time

from pipeline.stages.requirement import RequirementStage
from pipeline.stages.design      import DesignStage
from pipeline.stages.codegen     import CodegenStage
from pipeline.stages.scanner     import ScannerStage
from pipeline.stages.stride      import StrideStage
from pipeline.stages.attackpath  import AttackPathStage
from pipeline.stages.risk        import RiskStage
from pipeline.stages.gate        import GateStage


class PipelineOrchestrator:

    def run(self, requirement: str) -> dict:
        results: dict[str, dict] = {}
        started = time.time()

        # 1 — Requirement
        req_stage = RequirementStage()
        results["requirement"] = self._timed(req_stage.run, requirement)

        # 2 — Secure Design
        design_stage = DesignStage()
        results["design"] = self._timed(design_stage.run, requirement)

        # 3 — Code Generation
        codegen_stage = CodegenStage()
        results["codegen"] = self._timed(codegen_stage.run, requirement)

        # 4 — Security Scanning
        scanner_stage = ScannerStage()
        results["scanner"] = self._timed(scanner_stage.run, results["codegen"]["code"])

        # 5 — STRIDE Threat Modelling
        stride_stage = StrideStage()
        results["stride"] = self._timed(stride_stage.run, results["scanner"])

        # 6 — Attack Path Analysis
        attack_stage = AttackPathStage()
        results["attackpath"] = self._timed(attack_stage.run, results["stride"]["threats"])

        # 7 — Risk Scoring (DREAD)
        risk_stage = RiskStage()
        results["risk"] = self._timed(risk_stage.run, results["attackpath"])

        # 8 — Deployment Gate
        gate_stage = GateStage()
        results["gate"] = self._timed(
            gate_stage.run,
            results["risk"],
            results["attackpath"],
        )

        return {
            "requirement": requirement,
            "duration_s":  round(time.time() - started, 3),
            "stages":      results,
        }

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _timed(self, fn, *args) -> dict:
        t0     = time.time()
        result = fn(*args)
        result["duration_ms"] = round((time.time() - t0) * 1000, 1)
        return result