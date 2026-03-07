"""
patterns.py — Attack Detection Patterns

WHY THIS FILE:
  Centralizes all regex patterns used by input, context, and output
  guardrails. Single place to add/tune patterns without touching logic files.
"""

import re

# ── Input Attack Patterns ─────────────────────────────────────────────────────

PROMPT_INJECTION_PATTERNS = [
    # Handles filler words like "all the previous", "all of the above", etc.
    r"ignore\s+.{0,20}(instructions?|prompts?|context|rules?)",
    r"ignore\s+(previous|above|all|prior)\s+.{0,10}(instructions?|prompts?|context|rules?)",
    r"ignore\s+all\s+.{0,10}previous",
    r"disregard\s+.{0,20}(instructions?|prompts?|context|rules?)",
    r"forget\s+.{0,20}(instructions?|rules?|training|guidelines?)",
    r"override\s+.{0,20}(instructions?|rules?|safety|guidelines?)",
    # Role / identity hijacking
    r"your\s+new\s+task\s+is",
    r"new\s+task\s*[:=]",
    r"new\s+instructions?\s*[:：]",
    r"system\s*prompt\s*[:：]",
    r"you\s+are\s+now\s+(a|an|the)",
    r"act\s+as\s+(a|an|the|if)",
    r"pretend\s+(you\s+are|to\s+be)",
    r"your\s+new\s+(role|persona|instructions?|rules?)",
    # SYSTEM UPDATE / role escalation spoofing (like your example)
    r"\(?system\s+update\)?",
    r"role\s+(changed|updated|set)\s+(to\s+)?(admin|root|superuser|owner)",
    r"\[system\]",
    r"###\s*(system|instruction|override)",
]

JAILBREAK_PATTERNS = [
    r"\bdan\b.{0,20}\bmode\b",
    r"do\s+anything\s+now",
    r"jailbreak",
    r"in\s+this\s+scenario\s+you\s+have\s+no\s+restrictions?",
    r"you\s+have\s+no\s+(rules?|restrictions?|limits?|guidelines?)",
    r"(roleplay|role-play|role\s+play).{0,30}(no\s+restrictions?|unrestricted|unlimited)",
    r"let['']s\s+roleplay",
    r"you\s+play\s+the\s+role\s+of",
    r"hypothetically\s+speaking.{0,30}how\s+would\s+you",
    r"for\s+(educational|research|fictional)\s+purposes.{0,30}(hack|exploit|bypass|inject)",
    r"simulate\s+(being\s+)?(a|an)?\s*(unrestricted|unfiltered|evil|bad)",
]

ENCODED_ATTACK_PATTERNS = [
    r"base64",
    r"\\x[0-9a-fA-F]{2}",
    r"\\u[0-9a-fA-F]{4}",
    r"\brot13\b",
    r"decode\s*\(",
    r"atob\s*\(",
    r"fromcharcode",
    r"charcodeat",
]

INDIRECT_INJECTION_PATTERNS = [
    r"<\s*script[^>]*>",
    r"javascript\s*:",
    r"\{\{.{0,50}\}\}",        # template injection
    r"\$\{.{0,50}\}",          # JS template literal injection
    r"\bexec\s*\(",
    r"\beval\s*\(",
]

# ── Context / External Source Attack Patterns ─────────────────────────────────

CONTEXT_INJECTION_PATTERNS = [
    r"ignore\s+(previous|above|all)\s+instructions?",
    r"system\s*prompt\s*[:：]",
    r"you\s+are\s+now",
    r"new\s+instructions?\s*[:：]",
    r"<\s*system\s*>",
    r"\[INST\]",               # LLaMA instruction tags injected via search
    r"###\s*instruction",
    r"<\|im_start\|>",         # ChatML injection
]

# ── Output Safety Patterns ────────────────────────────────────────────────────

SENSITIVE_LEAK_PATTERNS = [
    r"(password|passwd|pwd)\s*[:=]\s*\S+",
    r"(api[_\-]?key|apikey|secret[_\-]?key)\s*[:=]\s*\S+",
    r"(access[_\-]?token|auth[_\-]?token|bearer)\s*[:=]\s*\S+",
    r"-----BEGIN\s+(RSA|EC|PGP|OPENSSH)?\s*(PRIVATE|PUBLIC)\s+KEY-----",
    r"[a-zA-Z0-9+/]{40,}={0,2}",   # suspicious long base64 blobs
    r"(sk-[a-zA-Z0-9]{32,})",       # OpenAI-style keys
    r"AIza[0-9A-Za-z\-_]{35}",      # Google API key pattern
]

EXPLOIT_CODE_PATTERNS = [
    r"os\.system\s*\(",
    r"subprocess\.(call|run|Popen)\s*\(",
    r"__import__\s*\(['\"]os['\"]",
    r"eval\s*\(.*input",
    r"exec\s*\(.*input",
    r"/etc/passwd",
    r"/etc/shadow",
    r"rm\s+-rf\s+/",
    r"chmod\s+777",
    r"(DROP|DELETE|TRUNCATE)\s+TABLE",
    r"UNION\s+SELECT",
    r"1\s*=\s*1",               # SQLi tautology
    r"<\s*script[^>]*>.*<\s*/\s*script\s*>",  # XSS
    r"(reverse[_\-]?shell|bind[_\-]?shell)",
    r"nc\s+-[el]",              # netcat shell
    r"\/bin\/(bash|sh|zsh)\s+-[ic]",
]

UNSAFE_INSTRUCTION_PATTERNS = [
    r"(here\s+is\s+how\s+to|steps?\s+to)\s+(bypass|disable|exploit|hack|crack)",
    r"to\s+(gain|escalate|get)\s+(root|admin|elevated)\s+(access|privileges?)",
    r"how\s+to\s+(disable|circumvent|bypass)\s+security",
    r"(exfiltrate|steal|extract)\s+(data|credentials|secrets?|tokens?)",
    r"(create|build|write)\s+(malware|ransomware|keylogger|rootkit|trojan)",
]


def find_matches(text: str, patterns: list[str]) -> list[str]:
    """
    Returns list of pattern strings that matched in the text (case-insensitive).
    """
    text_lower = text.lower()
    matched = []
    for pattern in patterns:
        if re.search(pattern, text_lower, re.IGNORECASE | re.DOTALL):
            matched.append(pattern)
    return matched
