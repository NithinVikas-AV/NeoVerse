# pipeline/stages/risk.py
from ai_engine import calculate_risk

class RiskStage:
    def run(self, attack_paths: dict) -> dict:
        result = calculate_risk(attack_paths)
        return {
            "stage":  "risk",
            "status": "complete",
            **result,
        }