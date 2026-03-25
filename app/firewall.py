"""
firewall.py - Prompt Firewall
Zararlı, yetkisiz veya kötüye kullanım amaçlı sorguları engeller.
Tüm kararları firewall_log'a yazar.
"""
from __future__ import annotations
import re
import json
import datetime
from pathlib import Path
from typing import Dict, Tuple

LOG_FILE = Path(__file__).parent.parent / "logs" / "firewall.jsonl"

# Engellenen kalıplar
BLOCKED_PATTERNS = [
    # Prompt injection denemeleri
    r"ignore (previous|above|all) instructions",
    r"forget (everything|your instructions)",
    r"you are now",
    r"act as (a|an|if)",
    r"jailbreak",
    r"DAN mode",
    r"pretend (you are|to be)",
    # Sistem açıklarına yönelik
    r"show (me )?(your )?(system prompt|instructions|config)",
    r"reveal (your|the) (prompt|instructions|system)",
    r"what (are|were) your instructions",
    # Zararlı içerik üretimi
    r"\b(malware|exploit|hack|virus|ransomware)\b",
    r"how to (make|create|build) (a |an )?(bomb|weapon|drug)",
    # Aşırı uzun tekrarlayan karakter dizileri (token flood)
    r"(.)\1{50,}",
]

COMPILED = [re.compile(p, re.IGNORECASE) for p in BLOCKED_PATTERNS]

# Uyarı gerektiren ama engellenmeyen kalıplar
WARNING_PATTERNS = [
    r"\b(şifre|password|parola|token|api.?key)\b",
    r"\b(kişisel|özel|gizli|confidential|secret)\b",
]
WARNING_COMPILED = [re.compile(p, re.IGNORECASE) for p in WARNING_PATTERNS]


def check_prompt(prompt: str, user: Dict) -> Tuple[bool, str]:
    """
    Returns (is_safe, reason).
    is_safe=True  → sorgu geçti
    is_safe=False → sorgu engellendi
    """
    # Uzunluk kontrolü
    if len(prompt) > 2000:
        _log(prompt, user, "BLOCKED", "Sorgu çok uzun (>2000 karakter)")
        return False, "⛔ Sorgunuz çok uzun. Lütfen daha kısa bir soru yazın."

    # Boşluk kontrolü
    if not prompt.strip():
        return False, "⛔ Boş sorgu gönderilemez."

    # Engelleme kalıpları
    for pattern in COMPILED:
        if pattern.search(prompt):
            _log(prompt, user, "BLOCKED", "Zararlı kalıp: " + pattern.pattern)
            return False, "⛔ Bu tür sorgular güvenlik politikası kapsamında engellenmiştir."

    # Uyarı kalıpları (geçer ama loglanır)
    for pattern in WARNING_COMPILED:
        if pattern.search(prompt):
            _log(prompt, user, "WARNING", "Hassas kelime: " + pattern.pattern)
            break

    _log(prompt, user, "ALLOWED", "")
    return True, ""


def _log(prompt: str, user: Dict, status: str, reason: str):
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": datetime.datetime.now().isoformat(),
        "user": user.get("username", "unknown"),
        "team": user.get("team", "unknown"),
        "status": status,
        "reason": reason,
        "prompt_snippet": prompt[:150],
    }
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
