# pipeline/stages/requirement.py
from pydantic import BaseModel

class RequirementInput(BaseModel):
    text: str

class RequirementStage:
    def run(self, requirement: str) -> dict:
        return {
            "stage":       "requirement",
            "status":      "complete",
            "requirement": requirement.strip(),
            "word_count":  len(requirement.split()),
            "components":  self._extract_components(requirement),
        }

    def _extract_components(self, text: str) -> list[str]:
        keywords = {
            "api": "REST API", "login": "Authentication", "auth": "Authentication",
            "jwt": "JWT Tokens", "database": "Database", "db": "Database",
            "user": "User Management", "payment": "Payment Processing",
            "file": "File Storage", "upload": "File Upload",
            "email": "Email Service", "notification": "Notification Service",
        }
        found, seen = [], set()
        for kw, label in keywords.items():
            if kw in text.lower() and label not in seen:
                found.append(label)
                seen.add(label)
        return found or ["Core Application"]