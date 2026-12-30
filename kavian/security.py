"""Session tickets and one-time secrets are never written to logs."""

import hashlib
import hmac
import os
import secrets
import threading
import time
from collections import OrderedDict, deque

import bcrypt
import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from cryptography.fernet import Fernet
from fastapi import HTTPException

ph = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)
DUMMY = ph.hash(secrets.token_urlsafe(34))


def require(valid, message="forbidden", code=403):
    if not valid:
        raise HTTPException(code, message)


def token():
    return secrets.token_urlsafe(32)


def sha(x):
    return hashlib.sha256(x.encode("utf8")).hexdigest()


def password(x):
    require(12 <= len(x) <= 256 and x.strip() == x, "password_length", 422)
    return ph.hash(x)


def check(pw, x):
    try:
        if pw.startswith(("$2b$", "$2a$", "$2y$")):
            return len(x.encode()) <= 72 and bcrypt.checkpw(x.encode(), pw.encode())
        return ph.verify(pw, x)
    except (VerificationError, InvalidHashError, ValueError, TypeError):
        return False


def code_ok(cipher, a, value, secret=None):
    if not (secret or a.totp):
        return True
    key = pyotp.TOTP(cipher.decrypt((secret or a.totp).encode()).decode())
    n = int(time.time()) // 30
    for step in (n, n - 1, n + 1):
        if step > (a.last_code if a.last_code is not None else -1) and hmac.compare_digest(
            key.at(step * 30), value
        ):
            a.last_code = step
            return True
    return False


def secret(home):
    p = home / "secret"
    if not p.exists():
        with os.fdopen(os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as stream:
            stream.write(Fernet.generate_key())
    if p.is_symlink() or (os.name == "posix" and p.stat().st_mode & 0o077):
        raise ValueError("Check secret file permissions")
    return Fernet(p.read_bytes().strip())


class Throttle:
    def __init__(self):
        self.buckets = OrderedDict()
        self.lock = threading.Lock()

    def hit(self, key, count, span=60):
        with self.lock:
            now = time.monotonic()
            q = self.buckets.pop(key, deque())
            while q and q[0] <= now - span:
                q.popleft()
            self.buckets[key] = q
            if len(self.buckets) > 16000:
                self.buckets.popitem(last=False)
            require(len(q) < count, "rate_limit", 429)
            q.append(now)
