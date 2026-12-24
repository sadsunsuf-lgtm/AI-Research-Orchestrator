"""Registration, login and login tokens. The web page and the API both use these."""
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import bcrypt
import jwt

from database.database import Database
from src.utils.cache import cache
from src.utils.helpers import env_value

ALGORITHM = "HS256"
TOKEN_HOURS = 24
MAX_FAILED_LOGINS = 5
LOCK_SECONDS = 15 * 60

# Without SECRET_KEY a random key is used, so tokens stop working when the server restarts
SECRET_KEY = env_value("SECRET_KEY") or secrets.token_hex(32)
_UNKNOWN = bcrypt.hashpw(b"nobody", bcrypt.gensalt())


class AuthError(Exception):
    """The message can be shown to the user."""


def register(database: Database, email: str, password: str) -> Dict[str, Any]:
    email = email.strip().lower()
    if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise AuthError("Please enter a valid email address.")
    if len(password) < 8:
        raise AuthError("The password needs at least 8 characters.")
    if len(password.encode()) > 72:
        raise AuthError("The password is too long.")
    account_id = database.add_account(email, bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode())
    if account_id is None:
        raise AuthError("This email is already registered.")
    return {"id": account_id, "email": email}


def login(database: Database, email: str, password: str) -> Dict[str, Any]:
    email = email.strip().lower()[:254]
    if (cache.get(f"failed:{email}") or 0) >= MAX_FAILED_LOGINS:
        raise AuthError("Too many wrong passwords. Please try again in 15 minutes.")
    account = database.find_account(email=email) if email else None
    known = account["password_hash"].encode() if account else _UNKNOWN      # an unknown email takes as long as a known one
    right = len(password.encode()) <= 72 and bcrypt.checkpw(password.encode(), known)
    if not account or not right:
        cache.count(f"failed:{email}", LOCK_SECONDS)
        raise AuthError("The email or the password is wrong.")
    cache.set(f"failed:{email}", 0, LOCK_SECONDS)
    return {"id": account["id"], "email": account["email"]}


def create_token(account_id: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(hours=TOKEN_HOURS)
    return jwt.encode({"sub": str(account_id), "exp": expires}, SECRET_KEY, algorithm=ALGORITHM)


def read_token(token: str) -> Optional[int]:
    """The account id, or None if the token is wrong or too old."""
    try:
        return int(jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM], options={"require": ["exp", "sub"]})["sub"])
    except (jwt.InvalidTokenError, ValueError):
        return None
