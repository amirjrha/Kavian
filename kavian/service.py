"""Account, entitlement, resource and subscription operations."""

import base64
import re
import uuid
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import PlainTextResponse
from pydantic import ValidationError
from sqlalchemy import case, delete, func, select

from .auth import C
from .db import Admin, Alert, Alias, Config, Record, Sync, Usage, User, now, status
from .forms import FORM, Bulk, Heartbeat, Member, Preferences, Resource
from .security import require, sha, token

router = APIRouter(prefix="/api/v1")
external = APIRouter()


def effective():
    return case(
        (User.state != "active", User.state),
        ((User.expires > 0) & (User.expires <= now()), "expired"),
        ((User.quota > 0) & (User.used >= User.quota), "limited"),
        else_="active",
    )


def scope(c):
    return True if c.actor.owner else User.owner_id == c.actor.id


def member(c, u):
    require(u and (c.actor.owner or u.owner_id == c.actor.id), "missing", 404)
    return u


def check_groups(s, groups):
    if groups:
        require(
            len(groups)
            == s.scalar(
                select(func.count()).select_from(Record).where(Record.kind == "groups", Record.id.in_(groups))
            ),
            "invalid_group",
            422,
        )


def show(u):
    return dict(
        id=u.id,
        name=u.name,
        state=u.state,
        status=status(u),
        owner_id=u.owner_id,
        quota=u.quota,
        used=u.used,
        expires=u.expires,
        created=u.created,
        note=u.note,
        groups=u.groups,
        online=u.online,
    )


def paginate(q, page, size):
    require(1 <= page <= 10000000 and 1 <= size <= 200, "invalid_page", 422)
    return q.limit(size).offset((page - 1) * size)


@router.get("/users")
def users(q: str = "", state: str = "", page: int = 1, size: int = 25, c=C):
    c.need("users")
    require(len(q) <= 96, "invalid_filter", 422)
    w = [scope(c)]
    if q:
        w.append(User.name.icontains(q, autoescape=True))
    if state:
        w.append(effective() == state)
    return {
        "items": [
            show(u)
            for u in c.s.scalars(paginate(select(User).where(*w).order_by(User.id.desc()), page, size))
        ],
        "total": c.s.scalar(select(func.count(User.id)).where(*w)),
    }


@router.get("/users/{id}")
def details(id: int, c=C):
    c.need("users")
    u = member(c, c.s.get(User, id))
    item = show(u)
    if "users.write" in c.grants:
        pref = c.s.get(Config, 1).settings
        return {
            **item,
            "uid": u.uid,
            "links": u.links,
            "subscription": pref["base"] + "/" + pref["prefix"] + "/" + u.token,
        }
    return item


@router.post("/users")
@router.put("/users/{id}")
def save_user(d: Member, id: int | None = None, c=C):
    c.need("users.write")
    check_groups(c.s, d.groups)
    u = (
        member(c, c.s.get(User, id))
        if id
        else User(uid=str(uuid.uuid4()), token=token(), owner_id=c.actor.id)
    )
    if d.owner_id is not None and d.owner_id != u.owner_id:
        c.owner()
        require(c.s.get(Admin, d.owner_id), "invalid_owner", 422)
        u.owner_id = d.owner_id
    for k, v in d.model_dump(exclude={"owner_id"}).items():
        setattr(u, k, v)
    c.s.add(u)
    c.s.flush()
    c.log("edit_user" if id else "create_user", u.id)
    return show(u)


@router.post("/bulk")
def batch(d: Bulk, c=C):
    c.need("users.write")
    people = c.s.scalars(select(User).where(scope(c), User.id.in_(d.ids))).all()
    require(len(people) == len(d.ids) > 0, "invalid_selection", 422)
    if d.action in ("delete", "rotate", "reset"):
        require(d.confirm, "confirm", 409)
    if d.action == "groups":
        check_groups(c.s, d.groups)
    if d.action == "extend":
        require(0 < d.value <= 36500, "days", 422)
    for u in people:
        if d.action == "delete":
            c.s.delete(u)
        elif d.action == "reset":
            u.used = 0
            if u.state == "limited":
                u.state = "active"
        elif d.action == "rotate":
            c.s.execute(delete(Alias).where(Alias.user_id == u.id))
            u.token = token()
        elif d.action == "extend":
            u.expires = max(now(), u.expires) + d.value * 86400
            if u.state == "expired":
                u.state = "active"
        elif d.action == "quota":
            u.quota = d.value
        elif d.action == "groups":
            u.groups = d.groups
        else:
            u.state = d.action
        c.log("user_" + d.action, u.id)
    return {"affected": len(people)}


def lookup(s, kind, id):
    x = s.get(Record, id)
    require(x and x.kind == kind, "missing", 404)
    return x


def resource(s, r):
    x = dict(id=r.id, name=r.name, data=r.data, changed=r.changed)
    if r.kind == "nodes":
        auth = s.scalar(select(Sync).where(Sync.node == r.id))
        x["metrics"] = auth.metrics if auth else {}
        x["seen"] = auth.seen if auth else 0
        x["online"] = bool(r.data["enabled"] and auth and auth.seen > now() - 120)
    return x


@router.get("/resources/{kind}")
def records(kind: str, q: str = "", page: int = 1, size: int = 25, c=C):
    require(kind in FORM, "unknown", 404)
    c.need(kind)
    w = [Record.kind == kind]
    if q:
        w.append(Record.name.icontains(q[:140], autoescape=True))
    return dict(
        items=[
            resource(c.s, r)
            for r in c.s.scalars(paginate(select(Record).where(*w).order_by(Record.id.desc()), page, size))
        ],
        total=c.s.scalar(select(func.count(Record.id)).where(*w)),
    )


@router.post("/resources/{kind}")
@router.put("/resources/{kind}/{id}")
def save_record(kind: str, d: Resource, id: int | None = None, c=C):
    require(kind in FORM, "unknown", 404)
    c.need(kind)
    try:
        values = FORM[kind].model_validate(d.data).model_dump()
    except (ValidationError, ValueError):
        raise HTTPException(422, "invalid_record")
    r = lookup(c.s, kind, id) if id else Record(kind=kind)
    if values.get("core"):
        lookup(c.s, "cores", values["core"])
    check_groups(c.s, values.get("groups", []))
    r.name = d.name
    r.data = values
    r.changed = now()
    c.s.add(r)
    c.s.flush()
    c.log("save_" + kind, r.id)
    return resource(c.s, r)


@router.delete("/resources/{kind}/{id}")
def remove(kind: str, id: int, c=C):
    require(kind in FORM)
    c.need(kind)
    r = lookup(c.s, kind, id)
    if kind == "groups":
        require(not any(id in groups for groups in c.s.scalars(select(User.groups))), "in_use", 409)
        require(
            not any(
                id in item.get("groups", [])
                for item in c.s.scalars(
                    select(Record.data).where(Record.kind.in_(["nodes", "hosts", "templates"]))
                )
            ),
            "in_use",
            409,
        )
    if kind == "cores":
        require(
            not any(
                item.get("core") == id
                for item in c.s.scalars(select(Record.data).where(Record.kind == "nodes"))
            ),
            "in_use",
            409,
        )
    c.s.delete(r)
    c.log("remove_" + kind, id)
    return {"ok": True}


@router.post("/nodes/{id}/enroll")
def enroll(id: int, c=C):
    c.need("nodes")
    c.human()
    lookup(c.s, "nodes", id)
    auth = c.s.scalar(select(Sync).where(Sync.node == id)) or Sync(node=id)
    k = "node_" + token()
    auth.digest = sha(k)
    auth.seq = 0
    auth.seen = 0
    c.s.add(auth)
    c.log("rotate_node", id)
    return {"secret": k}


def assigned(r, u):
    return not r.data.get("groups") or bool(set(u.groups).intersection(r.data["groups"]))


def device(s, req):
    key = req.headers.get("authorization", "")
    require(key.startswith("Bearer node_"))
    item = s.scalar(select(Sync).where(Sync.digest == sha(key[7:])))
    require(item, "invalid_node", 401)
    r = lookup(s, "nodes", item.node)
    require(r.data["enabled"])
    return item, r


@router.post("/agent/pulse")
def pulse(req: Request, d: Heartbeat):
    with req.app.state.store.tx() as s:
        item, r = device(s, req)
        if item.seq == d.seq and d.seq:
            return {"ack": item.seq, "duplicate": True}
        require(item.seq + 1 == d.seq, "sequence", 409)
        require(len({t.id for t in d.usage}) == len(d.usage), "duplicate", 422)
        users = {u.id: u for u in s.scalars(select(User).where(User.id.in_([t.id for t in d.usage])))}
        changed = []
        for t in d.usage:
            u = users.get(t.id)
            require(u and assigned(r, u), "assignment", 409)
            before = status(u)
            require(u.used + t.up + t.down <= 2**63 - 1, "overflow", 422)
            u.used += t.up + t.down
            u.online = now()
            s.add(Usage(node=r.id, user_id=u.id, up=t.up, down=t.down))
            if before != status(u) and status(u) == "limited":
                changed.append(u.id)
        if changed and s.get(Config, 1).settings["alerts"]:
            s.add(Alert(message="quota:" + ",".join(map(str, changed[:12]))))
        item.seq = d.seq
        item.seen = now()
        item.metrics = d.model_dump(exclude={"seq", "usage"})
        return {"ack": d.seq}


@router.get("/agent/plan")
def plan(req: Request, after: int = 0):
    with req.app.state.store.tx() as s:
        item, r = device(s, req)
        core = lookup(s, "cores", r.data["core"]).data if r.data["core"] else None
        rows = s.scalars(
            select(User).where(User.id > after, effective() == "active").order_by(User.id).limit(1001)
        ).all()
        return dict(
            node=r.id,
            seq=item.seq,
            core=core,
            next=rows[999].id if len(rows) > 1000 else None,
            users=[
                dict(id=u.id, uid=u.uid, expires=u.expires, remaining=u.quota - u.used if u.quota else None)
                for u in rows[:1000]
                if assigned(r, u)
            ],
        )


@router.get("/settings")
def prefs(c=C):
    c.need("settings")
    return c.s.get(Config, 1).settings


@router.put("/settings")
def pref_update(d: Preferences, c=C):
    c.owner()
    c.s.get(Config, 1).settings = d.model_dump()
    c.log("settings")
    return d


@external.get("/{prefix}/{ticket}")
@external.get("/{prefix}/{ticket}/info")
def subscription(prefix: str, ticket: str, req: Request):
    req.app.state.rate.hit(("sub", req.client.host), 180)
    require(re.fullmatch(r"[a-zA-Z0-9._=-]{10,1024}", ticket), "missing", 404)
    with req.app.state.store.tx() as s:
        u = None
        if prefix == s.get(Config, 1).settings["prefix"]:
            u = s.scalar(select(User).where(User.token == ticket))
        if not u:
            alias = s.scalar(select(Alias).where(Alias.digest == sha(prefix + "/" + ticket)))
            if alias:
                u = s.get(User, alias.user_id)
        require(u is not None, "missing", 404)
        if req.url.path.endswith("/info"):
            return dict(username=u.name, used=u.used, limit=u.quota, expire=u.expires, status=status(u))
        require(status(u) == "active", "inactive", 403)
        lines = list(u.links)
        tags = set()
        if u.groups:
            for g in s.scalars(select(Record).where(Record.id.in_(u.groups), Record.kind == "groups")):
                tags.update(g.data["tags"])
        for h in s.scalars(select(Record).where(Record.kind == "hosts").order_by(Record.id)):
            v = h.data
            if not (v["enabled"] and v["link"] and assigned(h, u)):
                continue
            if v.get("tag") and v["tag"] not in tags:
                continue
            lines.append(
                v["link"]
                .replace("{uid}", u.uid)
                .replace("{name}", quote(u.name, safe=""))
                .replace("{address}", v["address"])
                .replace("{port}", str(v["port"]))
            )
        require(lines, "no_profiles", 409)
        body = base64.b64encode("\n".join(dict.fromkeys(lines)).encode()).decode()
        return PlainTextResponse(
            body,
            headers={
                "subscription-userinfo": f"upload=0; download={u.used}; total={u.quota}; expire={u.expires}"
            },
        )
