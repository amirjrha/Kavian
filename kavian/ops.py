"""Runtime metrics, notifications, reporting, encrypted backups and release checks."""

import logging
import re
import secrets
import time
from functools import lru_cache

import httpx
import psutil
from fastapi import APIRouter, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy import func, select, update

from . import VERSION
from .auth import C
from .db import Alert, Audit, Record, Sync, Usage, User, audit, now
from .forms import Change
from .security import check, code_ok, require
from .service import effective, paginate, scope
from .vault import getfile, restore, snapshot, vault_path

router = APIRouter(prefix="/api/v1")


def reports(c, days):
    require(days in [1, 7, 30, 90], "period", 422)
    tick = 3600 if days == 1 else 86400
    n = 24 if days == 1 else days
    start = now() // tick * tick - (n - 1) * tick
    bucket = Usage.at // tick
    stmt = select(bucket, func.sum(Usage.up), func.sum(Usage.down)).where(Usage.at >= start)
    if not c.actor.owner:
        stmt = stmt.join(User, User.id == Usage.user_id).where(scope(c))
    data = {int(i): [int(u), int(d)] for i, u, d in c.s.execute(stmt.group_by(bucket))}
    return [
        dict(at=i * tick, up=data.get(i, (0, 0))[0], down=data.get(i, (0, 0))[1])
        for i in range(start // tick, start // tick + n)
    ]


@router.get("/reports")
def stats(days: int = 7, c=C):
    c.need("reports")
    q = select(User.id, User.name, User.used, User.quota).where(scope(c)).order_by(User.used.desc()).limit(25)
    return dict(series=reports(c, days), leaders=[dict(r._mapping) for r in c.s.execute(q)])


@lru_cache(maxsize=2)
def readings(home, window):
    return {
        "cpu": psutil.cpu_percent(interval=0.035),
        "memory": psutil.virtual_memory().percent,
        "disk": psutil.disk_usage(home).percent,
        "uptime": int(time.time() - psutil.boot_time()),
    }


@router.get("/overview")
def overview(days: int = 7, c=C):
    c.need("overview")
    status = effective()
    total = {
        k: int(n)
        for k, n in c.s.execute(select(status, func.count(User.id)).where(scope(c)).group_by(status))
    }
    online = c.s.scalar(
        select(func.count(User.id)).where(scope(c), User.online > now() - 120, effective() == "active")
    )
    usage = c.s.scalar(select(func.sum(User.used)).where(scope(c))) or 0
    return dict(
        users=sum(total.values()),
        online=online,
        counts=total,
        usage=int(usage),
        series=reports(c, days),
        nodes=c.s.scalar(select(func.count(Record.id)).where(Record.kind == "nodes")),
        online_nodes=c.s.scalar(select(func.count(Sync.id)).where(Sync.seen > now() - 120)),
        **readings(str(c.app.home), now() // 5),
        at=now(),
    )


@router.get("/audit")
def history(page: int = 1, size: int = 25, c=C):
    c.need("audit")
    return dict(
        total=c.s.scalar(select(func.count(Audit.id))),
        items=[
            dict(id=x.id, name=x.actor, action=x.verb, subject=x.subject, at=x.at)
            for x in c.s.scalars(paginate(select(Audit).order_by(Audit.id.desc()), page, size))
        ],
    )


@router.get("/notifications")
def notices(c=C):
    c.need("notifications")
    return [
        dict(id=x.id, at=x.at, message=x.message, seen=x.seen)
        for x in c.s.scalars(select(Alert).order_by(Alert.id.desc()).limit(100))
    ]


@router.post("/notifications/read")
def acknowledge(c=C):
    c.need("notifications")
    c.s.execute(update(Alert).values(seen=True))
    c.log("notifications_read")
    return {"ok": True}


@router.get("/backups")
def files(c=C):
    c.owner()
    return [
        {"name": p.name, "at": int(p.stat().st_mtime), "size": p.stat().st_size}
        for p in sorted(vault_path(c.app.home).glob("*.kvb"), reverse=True)
        if not p.is_symlink()
    ]


@router.get("/backups/{name}")
def download(name: str, c=C):
    c.owner()
    p = getfile(c.app.home, name)
    c.log("download", name)
    return FileResponse(p, filename=p.name, media_type="application/octet-stream")


def run_task(app, job, action, actor, name):
    try:
        with app.store.tx() as s:
            if action == "backup":
                result = snapshot(s, app.home, app.cipher)
                audit(s, actor, "backup", result)
            else:
                result = restore(s, app, name, actor)
        app.jobs[job] = {"state": "done", "name": result}
    except Exception as e:
        logging.warning("Maintenance failed (%s)", type(e).__name__)
        app.jobs[job] = {"state": "failed"}
    finally:
        app.busy.release()


def enqueue(c, bg, action, name=None):
    c.owner()
    require(c.app.busy.acquire(False), "busy", 409)
    job = secrets.token_hex(16)
    if len(c.app.jobs) >= 64:
        c.app.jobs.pop(next(iter(c.app.jobs)))
    c.app.jobs[job] = {"state": "running"}
    bg.add_task(run_task, c.app, job, action, c.actor.name, name)
    return {"job": job}


@router.post("/backups", status_code=202)
def create(bg: BackgroundTasks, c=C):
    return enqueue(c, bg, "backup")


@router.post("/backups/{name}/restore", status_code=202)
def recover(name: str, d: Change, bg: BackgroundTasks, c=C):
    c.owner()
    c.app.rate.hit(("confirm", c.actor.id), 8, 300)
    require(check(c.actor.password, d.password) and code_ok(c.app.cipher, c.actor, d.code), "invalid_login")
    getfile(c.app.home, name)
    return enqueue(c, bg, "restore", name)


@router.get("/jobs/{job}")
def task(job: str, c=C):
    c.owner()
    require(job in c.app.jobs, "missing", 404)
    return c.app.jobs[job]


@router.get("/updates")
def versions(c=C):
    c.need("updates")
    return dict(installed=VERSION, **c.app.release)


@router.post("/updates/check")
def refresh(c=C):
    c.need("updates")
    c.app.rate.hit(("release", 0), 3, 60)
    try:
        r = httpx.get(
            "https://api.github.com/repos/amirjrha/Kavian/releases/latest", timeout=6, follow_redirects=False
        )
        r.raise_for_status()
        tag = r.json()["tag_name"]
        if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
            raise ValueError()
        c.app.release = {"version": tag, "checked": now()}
    except Exception:
        require(False, "release_unavailable", 503)
    c.log("check_updates")
    return versions(c)
