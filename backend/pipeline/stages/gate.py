# pipeline/stages/gate.py
from ai_engine import evaluate_gate

class GateStage:
    def run(self, risk_data: dict, attack_path_data: dict) -> dict:
        result = evaluate_gate(risk_data, attack_path_data)
        return {
            "stage":  "gate",
            "status": "complete",
            **result,
        }