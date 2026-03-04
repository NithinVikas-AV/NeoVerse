# pipeline/stages/design.py
from ai_engine import generate_architecture

class DesignStage:
    def run(self, requirement: str) -> dict:
        result = generate_architecture(requirement)
        return {
            "stage":    "design",
            "status":   "complete",
            "diagram":  result["diagram"],
            "controls": result["controls"],
        }