# pipeline/stages/codegen.py
from ai_engine import generate_code

class CodegenStage:
    def run(self, requirement: str) -> dict:
        result = generate_code(requirement)
        return {
            "stage":    "codegen",
            "status":   "complete",
            **result,
        }