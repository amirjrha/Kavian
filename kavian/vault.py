"""Authenticated, portable snapshots. No SQL, pickle or shell commands are executed."""

import json
import os
import re
import secrets

from sqlalchemy import delete, select

from .db import DATA, STEPS, Session, audit, now
from .security import require


def vault_path(home):
    p = home / "backups"
    p.mkdir(mode=0o700, parents=True, exist_ok=True)
    return p


def snapshot(s, home, cipher):
    s.flush()
    payload = {"schema": len(STEPS), "at": now(), "tables": {}}
    for model in DATA:
        entries = payload["tables"][model.__tablename__] = []
        for obj in s.scalars(select(model).execution_options(yield_per=1000)):
            entries.append({k.name: getattr(obj, k.name) for k in model.__table__.columns})
    b = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
    require(len(b) < 300_000_000, "snapshot_limit", 413)
    path = vault_path(home) / (str(now()) + "-" + secrets.token_hex(5) + ".kvb")
    part = path.with_suffix(".part")
    with part.open("xb") as f:
        f.write(cipher.encrypt(b))
        f.flush()
        os.fsync(f.fileno())
    part.chmod(0o600)
    part.rename(path)
    return path.name


def getfile(home, name):
    require(re.fullmatch(r"[0-9]+-[a-f0-9]{10}\.kvb", name), "invalid_name", 422)
    p = vault_path(home) / name
    require(p.is_file() and not p.is_symlink() and p.stat().st_size < 415_000_000, "missing", 404)
    return p


def restore(s, app, name, actor, allow_empty=False):
    p = getfile(app.home, name)
    try:
        payload = json.loads(app.cipher.decrypt(p.read_bytes()))
    except Exception:
        require(False, "invalid_snapshot", 422)
    require(
        payload["schema"] == len(STEPS) and set(payload["tables"]) == {m.__tablename__ for m in DATA},
        "schema",
        422,
    )
    require(
        (allow_empty and not payload["tables"]["kv_admins"])
        or any(a["enabled"] and a["owner"] for a in payload["tables"]["kv_admins"]),
        "owner_required",
        422,
    )
    safeguard = snapshot(s, app.home, app.cipher)
    s.expunge_all()
    s.execute(delete(Session))
    for model in reversed(DATA):
        s.execute(delete(model))
    for model in DATA:
        rows = payload["tables"][model.__tablename__]
        if rows:
            for i in range(0, len(rows), 500):
                s.execute(model.__table__.insert(), rows[i : i + 500])
    app.store.reseed(s)
    audit(s, actor, "restore", safeguard)
    return safeguard
