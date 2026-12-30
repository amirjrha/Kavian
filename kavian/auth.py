import pyotp
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import delete, select

from .db import PERMS, Admin, Config, Key, Role, Session, audit, now
from .forms import AdminInput, Change, KeyInput, Login, RoleInput
from .security import DUMMY, check, code_ok, password, require, sha, token

router = APIRouter(prefix="/api/v1")
COOKIE = "kavian_session"


def rights(s, a):
    return set(PERMS) if a.owner else set(s.get(Role, a.role_id).grants) if a.role_id else set()


def identity(s, a, scope=None):
    return dict(
        id=a.id,
        name=a.name,
        owner=a.owner,
        role_id=a.role_id,
        enabled=a.enabled,
        grants=sorted(rights(s, a) if scope is None else scope),
        two_factor=bool(a.totp),
        created=a.created,
    )


class Context:
    def __init__(self, req):
        self.app = req.app.state
        self.ticket = None
        self.actor = None
        self.grants = set()
        self.api = False
        self.req = req

    def bind(self, s):
        self.s = s
        key = self.req.headers.get("authorization", "")
        if key:
            require(key.startswith("Bearer kv_"), "login_required", 401)
            row = s.scalar(select(Key).where(Key.digest == sha(key[7:]), Key.expires > now()))
            self.api = True
        else:
            row = s.scalar(
                select(Session).where(
                    Session.digest == sha(self.req.cookies.get(COOKIE, "")),
                    Session.expires > now(),
                    Session.seen > now() - 3600,
                )
            )
            if row:
                if row.seen < now() - 45:
                    row.seen = now()
                self.ticket = row.id
        require(row, "login_required", 401)
        self.actor = s.get(Admin, row.admin_id)
        require(self.actor and self.actor.enabled, "login_required", 401)
        self.grants = rights(s, self.actor)
        if self.api:
            self.grants.intersection_update(row.scopes)
        return self

    def need(self, p):
        require(p in self.grants)

    def owner(self):
        require(self.actor.owner and not self.api)

    def human(self):
        require(not self.api)

    def log(self, verb, subject=""):
        audit(self.s, self.actor, verb, subject)


async def ctx(req: Request):
    import sys

    import anyio

    tx = req.app.state.store.tx()
    app = req.app.state
    async with app.serial:
        s = await anyio.to_thread.run_sync(tx.__enter__)
        try:
            yield await anyio.to_thread.run_sync(Context(req).bind, s)
        finally:
            with anyio.CancelScope(shield=True):
                await anyio.to_thread.run_sync(tx.__exit__, *sys.exc_info())


# Synchronous handlers use a non-thread-affine mutex in the store.
C = Depends(ctx, scope="function")


@router.post("/login")
def login(d: Login, req: Request, res: Response):
    app = req.app.state
    app.rate.hit(("login", req.client.host), 15, 300)
    app.rate.hit(("login_user", sha(d.name.lower())), 8, 300)
    with app.store.tx() as s:
        a = s.scalar(select(Admin).where(Admin.name == d.name))
        valid = check(a.password if a and a.enabled else DUMMY, d.password)
        if not (a and a.enabled and valid and code_ok(app.cipher, a, d.code)):
            audit(s, "anonymous", "login_failed")
            result = None
        else:
            if not a.password.startswith("$argon2id$"):
                from .security import ph

                a.password = ph.hash(d.password)
            s.execute(delete(Session).where((Session.expires <= now()) | (Session.seen <= now() - 3600)))
            key = token()
            ttl = s.get(Config, 1).settings["ttl"] * 3600
            s.add(
                Session(
                    digest=sha(key),
                    admin_id=a.id,
                    agent=req.headers.get("user-agent", "")[:180],
                    expires=now() + ttl,
                )
            )
            audit(s, a, "login")
            result = identity(s, a)
    require(result, "invalid_login", 401)
    res.set_cookie(COOKIE, key, secure=app.secure, httponly=True, samesite="strict", max_age=ttl, path="/")
    return result


@router.get("/me")
def me(c=C):
    return {
        **identity(c.s, c.actor, c.grants),
        "permissions": PERMS,
        "title": c.s.get(Config, 1).settings["title"],
    }


@router.post("/logout")
def logout(res: Response, c=C):
    c.human()
    c.s.execute(delete(Session).where(Session.id == c.ticket))
    c.log("logout")
    res.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.post("/account/{action}")
def account(action: str, d: Change, c=C):
    c.human()
    a = c.actor
    c.app.rate.hit(("confirm", a.id), 8, 300)
    require(check(a.password, d.password), "invalid_login")
    box = c.app.cipher
    if action == "enroll":
        require(not a.totp)
        k = pyotp.random_base32()
        a.pending = box.encrypt(k.encode()).decode()
        c.log("totp_requested")
        return {"secret": k}
    if action == "confirm":
        require(a.pending and not a.totp and code_ok(box, a, d.code, a.pending), "invalid_code")
        a.totp = a.pending
        a.pending = None
    elif action == "disable":
        require(a.totp and code_ok(box, a, d.code), "invalid_code")
        a.totp = None
        a.pending = None
    elif action == "password":
        require(code_ok(box, a, d.code), "invalid_code")
        a.password = password(d.new)
        a.pending = None
    else:
        raise HTTPException(404, "unknown")
    c.s.execute(delete(Session).where(Session.admin_id == a.id, Session.id != c.ticket))
    c.s.execute(delete(Key).where(Key.admin_id == a.id))
    c.log("account_" + action)
    return {"ok": True}


@router.get("/sessions")
def sessions(c=C):
    c.human()
    q = select(Session).where(Session.expires > now(), Session.seen > now() - 3600)
    if "sessions" not in c.grants:
        q = q.where(Session.admin_id == c.actor.id)
    return [
        dict(
            id=x.id,
            name=c.s.get(Admin, x.admin_id).name,
            agent=x.agent,
            seen=x.seen,
            expires=x.expires,
            current=x.id == c.ticket,
        )
        for x in c.s.scalars(q.order_by(Session.id.desc()).limit(500))
    ]


@router.delete("/sessions/{id}")
def revoke(id: int, c=C):
    c.human()
    row = c.s.get(Session, id)
    require(
        row
        and (row.admin_id == c.actor.id or "sessions" in c.grants and not c.s.get(Admin, row.admin_id).owner)
    )
    c.s.delete(row)
    c.log("revoke_session", id)
    return {"ok": True}


@router.get("/admins")
def admins(c=C):
    c.need("admins")
    return [identity(c.s, a) for a in c.s.scalars(select(Admin).order_by(Admin.id))]


@router.get("/roles")
def roles(c=C):
    c.need("roles")
    return [dict(id=r.id, name=r.name, grants=r.grants) for r in c.s.scalars(select(Role))]


@router.post("/roles")
@router.put("/roles/{id}")
def role(d: RoleInput, id: int | None = None, c=C):
    c.owner()
    r = c.s.get(Role, id) if id else Role()
    require(r is not None, "missing", 404)
    r.name = d.name
    r.grants = d.grants
    c.s.add(r)
    c.s.flush()
    c.log("save_role", r.id)
    return {"id": r.id}


@router.post("/admins")
@router.put("/admins/{id}")
def admin(d: AdminInput, id: int | None = None, c=C):
    c.owner()
    a = c.s.get(Admin, id) if id else Admin()
    require(a is not None and not a.owner)
    require(c.s.get(Role, d.role_id), "invalid_role", 422)
    if d.password or not id:
        a.password = password(d.password)
    a.name = d.name
    a.enabled = d.enabled
    a.role_id = d.role_id
    if id:
        c.s.execute(delete(Session).where(Session.admin_id == id))
        c.s.execute(delete(Key).where(Key.admin_id == id))
    c.s.add(a)
    c.s.flush()
    c.log("save_admin", a.id)
    return {"id": a.id}


@router.delete("/admins/{id}")
def remove_admin(id: int, c=C):
    c.owner()
    a = c.s.get(Admin, id)
    require(a and not a.owner)
    c.s.delete(a)
    c.log("remove_admin", id)
    return {"ok": True}


@router.delete("/roles/{id}")
def remove_role(id: int, c=C):
    c.owner()
    r = c.s.get(Role, id)
    require(r, "missing", 404)
    c.s.delete(r)
    c.log("remove_role", id)
    return {"ok": True}


@router.get("/keys")
def keys(c=C):
    c.need("keys")
    return [
        dict(id=k.id, name=k.name, scopes=k.scopes, expires=k.expires)
        for k in c.s.scalars(select(Key).where(Key.admin_id == c.actor.id))
    ]


@router.post("/keys")
def issue(d: KeyInput, c=C):
    c.need("keys")
    c.human()
    require(set(d.scopes) <= c.grants)
    t = "kv_" + token()
    c.s.add(
        Key(name=d.name, digest=sha(t), admin_id=c.actor.id, scopes=d.scopes, expires=now() + d.days * 86400)
    )
    c.log("issue_key", d.name)
    return {"secret": t}


@router.delete("/keys/{id}")
def revoke_key(id: int, c=C):
    c.need("keys")
    row = c.s.get(Key, id)
    require(row and row.admin_id == c.actor.id)
    c.s.delete(row)
    c.log("revoke_key", id)
    return {"ok": True}
