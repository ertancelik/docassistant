"""
logger.py - Gelismis yapisal loglama.
Tum olaylar (login, upload, query, feedback, error) tarih bazli JSONL dosyalarina yazilir.
"""
from __future__ import annotations
import json
import datetime
import traceback
from pathlib import Path
from typing import Dict, Any, Optional

LOG_DIR = Path(__file__).parent.parent / "logs"

def _write(event_type: str, data: Dict[str, Any]):
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    today = str(datetime.date.today())
    log_file = LOG_DIR / (event_type + "_" + today + ".jsonl")
    entry = {
        "timestamp": datetime.datetime.now().isoformat(),
        "event": event_type,
        **data,
    }
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")

def log_login(username: str, success: bool, ip: str = "localhost"):
    _write("login", {"username": username, "success": success, "ip": ip})

def log_upload(user: Dict, filename: str, chunk_count: int, team: str):
    _write("upload", {
        "user": user.get("username"),
        "team": team,
        "filename": filename,
        "chunk_count": chunk_count,
    })

def log_query(user: Dict, question: str, answer: str, sources: list, duration_ms: int):
    _write("query", {
        "user": user.get("username"),
        "team": user.get("team"),
        "question": question,
        "answer_snippet": answer[:300],
        "source_count": len(sources),
        "top_score": sources[0]["score"] if sources else 0,
        "duration_ms": duration_ms,
    })

def log_feedback(user: Dict, question: str, answer_snippet: str, sentiment: str, correction: Optional[str] = None):
    _write("feedback", {
        "user": user.get("username"),
        "team": user.get("team"),
        "question": question,
        "answer_snippet": answer_snippet,
        "sentiment": sentiment,
        "correction": correction,
    })

def log_error(user: Optional[Dict], context: str, error: Exception):
    _write("error", {
        "user": user.get("username") if user else "system",
        "context": context,
        "error_type": type(error).__name__,
        "error_msg": str(error),
        "traceback": traceback.format_exc()[-500:],
    })

# ── Feedback analiz raporu ────────────────────────────────────────────────────
def get_feedback_report() -> Dict:
    """Tum feedback loglarindan ozet istatistik uretir."""
    all_entries = []
    for f in sorted(LOG_DIR.glob("feedback_*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            try:
                all_entries.append(json.loads(line))
            except Exception:
                pass

    if not all_entries:
        return {"total": 0, "positive": 0, "negative": 0, "rate": 0, "by_team": {}, "corrections": []}

    positive   = [e for e in all_entries if e.get("sentiment") == "positive"]
    negative   = [e for e in all_entries if e.get("sentiment") == "negative"]
    corrections = [e for e in all_entries if e.get("correction")]

    by_team: Dict[str, Dict] = {}
    for e in all_entries:
        team = e.get("team", "unknown")
        if team not in by_team:
            by_team[team] = {"positive": 0, "negative": 0}
        by_team[team][e.get("sentiment", "unknown")] = by_team[team].get(e.get("sentiment", ""), 0) + 1

    total = len(all_entries)
    return {
        "total":       total,
        "positive":    len(positive),
        "negative":    len(negative),
        "rate":        round(len(positive) / total * 100, 1) if total else 0,
        "by_team":     by_team,
        "corrections": [{"q": e.get("question",""), "correction": e.get("correction","")} for e in corrections[-10:]],
        "recent":      all_entries[-5:][::-1],
    }

def get_query_stats() -> Dict:
    """Sorgu loglarindan istatistik uretir."""
    all_entries = []
    for f in sorted(LOG_DIR.glob("query_*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            try:
                all_entries.append(json.loads(line))
            except Exception:
                pass

    if not all_entries:
        return {"total": 0, "avg_duration_ms": 0, "avg_score": 0, "by_team": {}}

    durations = [e.get("duration_ms", 0) for e in all_entries]
    scores    = [e.get("top_score", 0) for e in all_entries]

    by_team: Dict[str, int] = {}
    for e in all_entries:
        team = e.get("team", "unknown")
        by_team[team] = by_team.get(team, 0) + 1

    return {
        "total":           len(all_entries),
        "avg_duration_ms": round(sum(durations) / len(durations)) if durations else 0,
        "avg_score":       round(sum(scores) / len(scores), 2) if scores else 0,
        "by_team":         by_team,
        "recent":          all_entries[-5:][::-1],
    }
