# pipeline/stages/attackpath.py
from ai_engine import analyse_attack_paths

class AttackPathStage:
    def run(self, stride_threats: list[dict]) -> dict:
        result = analyse_attack_paths(stride_threats)
        return {
            "stage":  "attackpath",
            "status": "complete",
            **result,
        }