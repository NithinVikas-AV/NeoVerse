# pipeline/stages/scanner.py
from ai_engine import run_security_scan

class ScannerStage:
    def run(self, code: str) -> dict:
        result = run_security_scan(code)
        return {
            "stage":   "scanner",
            "status":  "complete",
            **result,
        }