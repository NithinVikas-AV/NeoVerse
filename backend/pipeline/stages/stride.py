# pipeline/stages/stride.py
from ai_engine import run_stride

STRIDE_DESCRIPTIONS = {
    "Spoofing":               "Impersonating users or systems",
    "Tampering":              "Modifying data or code",
    "Repudiation":            "Denying actions without proof",
    "Information Disclosure": "Exposing sensitive data",
    "Denial of Service":      "Disrupting availability",
    "Elevation of Privilege": "Gaining unauthorised access",
}

class StrideStage:
    def run(self, scan_results: dict) -> dict:
        threats = run_stride(scan_results)
        stride_summary = {}
        for t in threats:
            cat = t.get("stride", "Unknown")
            stride_summary.setdefault(cat, []).append(t.get("vulnerability", ""))
        return {
            "stage":          "stride",
            "status":         "complete",
            "threats":        threats,
            "stride_summary": stride_summary,
        }