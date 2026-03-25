"""
auth.py - Kullanici adi + sifre tabanli kimlik dogrulama ve RBAC.
Roller: admin | team | guest
"""
from __future__ import annotations
import json
import hashlib
from pathlib import Path
from typing import Optional, Dict, List

USERS_FILE = Path(__file__).parent.parent / "config" / "users.json"

def _hash(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

DEFAULT_USERS = [
    {"username": "admin",   "password_hash": _hash("admin123"),   "role": "admin",  "team": "admin",   "display_name": "Yonetici"},
    {"username": "hukuk",   "password_hash": _hash("hukuk123"),   "role": "team",   "team": "hukuk",   "display_name": "Hukuk Ekibi"},
    {"username": "ik",      "password_hash": _hash("ik123"),      "role": "team",   "team": "ik",      "display_name": "IK Ekibi"},
    {"username": "teknik",  "password_hash": _hash("teknik123"),  "role": "team",   "team": "teknik",  "display_name": "Teknik Ekip"},
    {"username": "misafir", "password_hash": _hash("misafir123"), "role": "guest",  "team": "shared",  "display_name": "Misafir"},
]

def _load_users() -> List[Dict]:
    USERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not USERS_FILE.exists():
        USERS_FILE.write_text(json.dumps(DEFAULT_USERS, ensure_ascii=False, indent=2), encoding="utf-8")
    return json.loads(USERS_FILE.read_text(encoding="utf-8"))

def _save_users(users: List[Dict]):
    USERS_FILE.write_text(json.dumps(users, ensure_ascii=False, indent=2), encoding="utf-8")

def authenticate(username: str, password: str) -> Optional[Dict]:
    pw_hash = _hash(password)
    for u in _load_users():
        if u["username"] == username and u["password_hash"] == pw_hash:
            return u
    return None

def get_accessible_teams(user: Dict) -> List[str]:
    if user["role"] == "admin":
        teams = list({u["team"] for u in _load_users()}) + ["shared"]
        return list(set(teams))
    return [user["team"], "shared"]

def can_upload(user: Dict) -> bool:
    return user["role"] in ("admin", "team")

def can_manage_users(user: Dict) -> bool:
    return user["role"] == "admin"

def list_users() -> List[Dict]:
    return [{k: v for k, v in u.items() if k != "password_hash"} for u in _load_users()]

def add_user(username: str, password: str, role: str, team: str, display_name: str) -> bool:
    users = _load_users()
    if any(u["username"] == username for u in users):
        return False
    users.append({"username": username, "password_hash": _hash(password),
                  "role": role, "team": team, "display_name": display_name})
    _save_users(users)
    return True

def delete_user(username: str) -> bool:
    users = _load_users()
    new_users = [u for u in users if u["username"] != username]
    if len(new_users) == len(users):
        return False
    _save_users(new_users)
    return True
