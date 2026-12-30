"""Database schema. All timestamps are UTC Unix seconds. Traffic is measured in bytes."""

import threading
import time
from contextlib import contextmanager

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Index,
    Integer,
    String,
    Text,
    create_engine,
    event,
    func,
    select,
    text,
)
from sqlalchemy import Column as C
from sqlalchemy import ForeignKey as FK
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool

Base = declarative_base()


def now():
    return int(time.time())


def pk():
    return C(Integer, primary_key=True)


def stamp():
    return C(BigInteger, default=now, nullable=False)


def namecol():
    return C(String(140), unique=True, nullable=False)


def attrs():
    return C(JSON, default=dict, nullable=False)


class Version(Base):
    __tablename__ = "kv_schema"
    id = pk()
    applied = stamp()


class Role(Base):
    __tablename__ = "kv_roles"
    id = pk()
    name = namecol()
    grants = C(JSON, nullable=False)


class Admin(Base):
    __tablename__ = "kv_admins"
    id = pk()
    name = namecol()
    password = C(Text, nullable=False)
    role_id = C(Integer, FK("kv_roles.id", ondelete="RESTRICT"))
    owner = C(Boolean, default=False, nullable=False)
    enabled = C(Boolean, default=True, nullable=False)
    totp = C(Text)
    pending = C(Text)
    last_code = C(BigInteger, default=-1)
    created = stamp()


class Session(Base):
    __tablename__ = "kv_sessions"
    id = pk()
    digest = namecol()
    admin_id = C(Integer, FK("kv_admins.id", ondelete="CASCADE"), index=True)
    created = stamp()
    expires = C(BigInteger, index=True)
    seen = stamp()
    agent = C(String(180))


class Key(Base):
    __tablename__ = "kv_api_keys"
    id = pk()
    name = namecol()
    digest = C(String(64), unique=True)
    scopes = C(JSON)
    admin_id = C(Integer, FK("kv_admins.id", ondelete="CASCADE"))
    expires = C(BigInteger)
    created = stamp()


class Record(Base):
    __tablename__ = "kv_records"
    id = pk()
    kind = C(String(32), nullable=False, index=True)
    name = C(String(140), nullable=False)
    data = attrs()
    created = stamp()
    changed = stamp()
    __table_args__ = (Index("kv_unique_resource", "kind", "name", unique=True),)


class User(Base):
    __tablename__ = "kv_users"
    id = pk()
    name = namecol()
    owner_id = C(Integer, FK("kv_admins.id", ondelete="RESTRICT"), index=True)
    uid = C(String(120), unique=True, nullable=False)
    token = C(String(96), unique=True, nullable=False)
    state = C(String(18), nullable=False, index=True)
    used = C(BigInteger, default=0, nullable=False)
    quota = C(BigInteger, default=0, nullable=False)
    expires = C(BigInteger, index=True, nullable=False, default=0)
    created = stamp()
    note = C(Text, default="")
    groups = C(JSON, default=list, nullable=False)
    links = C(JSON, default=list, nullable=False)
    online = C(BigInteger, default=0)
    __table_args__ = {"sqlite_autoincrement": True}


class Alias(Base):
    __tablename__ = "kv_aliases"
    id = pk()
    digest = namecol()
    user_id = C(Integer, FK("kv_users.id", ondelete="CASCADE"), nullable=False, index=True)


class Usage(Base):
    __tablename__ = "kv_events"
    id = pk()
    at = C(BigInteger, default=now, nullable=False, index=True)
    user_id = C(Integer, index=True)
    node = C(Integer, index=True)
    up = C(BigInteger)
    down = C(BigInteger)
    __table_args__ = (Index("kv_user_report", "user_id", "at"),)


class Audit(Base):
    __tablename__ = "kv_audit"
    id = pk()
    at = stamp()
    actor = C(String(140))
    verb = C(String(72))
    subject = C(String(140))


class Config(Base):
    __tablename__ = "kv_options"
    id = pk()
    settings = attrs()


class Alert(Base):
    __tablename__ = "kv_alerts"
    id = pk()
    at = stamp()
    message = C(String(250))
    seen = C(Boolean, default=False)


class Sync(Base):
    __tablename__ = "kv_node_auth"
    id = pk()
    node = C(Integer, FK("kv_records.id", ondelete="CASCADE"), unique=True)
    digest = C(String(64), unique=True)
    seen = C(BigInteger, default=0)
    seq = C(BigInteger, default=0)
    metrics = attrs()


DATA = (Role, Admin, Config, Record, User, Alias, Sync, Key, Usage, Audit, Alert)
PERMS = (
    "overview",
    "users",
    "users.write",
    "nodes",
    "hosts",
    "groups",
    "cores",
    "templates",
    "reports",
    "admins",
    "roles",
    "keys",
    "sessions",
    "settings",
    "audit",
    "notifications",
    "backups",
    "updates",
)


def audit(s, a, action, subject=""):
    s.add(Audit(actor=a.name if isinstance(a, Admin) else str(a), verb=action, subject=str(subject)[:140]))


def status(u):
    if u.state != "active":
        return u.state
    if u.expires and u.expires <= now():
        return "expired"
    if u.quota and u.used >= u.quota:
        return "limited"
    return "active"


def init(s):
    if s.get(Version, 1) is None:
        s.add_all(
            [
                Version(id=1),
                Config(
                    id=1, settings={"title": "Kavian", "prefix": "sub", "base": "", "alerts": True, "ttl": 12}
                ),
                Role(
                    name="Operator",
                    grants=["overview", "users", "users.write", "reports", "groups", "templates"],
                ),
                Role(name="Observer", grants=["overview", "reports"]),
            ]
        )
        s.flush()


def indexes(s):
    for sql in (
        "CREATE INDEX IF NOT EXISTS kv_users_expiry ON kv_users (state,expires)",
        "CREATE INDEX IF NOT EXISTS kv_node_report ON kv_events (node,at)",
    ):
        s.execute(text(sql))
    s.add(Version(id=2))
    s.flush()


STEPS = (init, indexes)


class Store:
    def __init__(self, url):
        if url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+psycopg://", 1)
        self.pg = url.startswith("postgresql+psycopg://")
        if not (self.pg or url.startswith("sqlite:")):
            raise ValueError("Unsupported database")
        opts = (
            {"pool_size": 5, "max_overflow": 5, "pool_pre_ping": True, "pool_recycle": 600}
            if self.pg
            else {"connect_args": {"check_same_thread": False, "timeout": 15}}
        )
        if url == "sqlite://":
            opts["poolclass"] = StaticPool
        self.engine = create_engine(url, hide_parameters=True, **opts)
        if not self.pg:

            @event.listens_for(self.engine, "connect")
            def sqlite(db, _):
                db.execute("PRAGMA foreign_keys=ON")
                db.execute("PRAGMA trusted_schema=OFF")
                db.execute("PRAGMA journal_mode=WAL")

        self.factory = sessionmaker(self.engine, expire_on_commit=False)
        self.lock = threading.Lock()
        with self.engine.begin() as conn:
            if self.pg:
                conn.execute(text("SELECT pg_advisory_xact_lock(76199105)"))
            Base.metadata.create_all(conn)
        with self.tx() as s:
            version = s.scalar(select(func.max(Version.id))) or 0
            if version > len(STEPS):
                raise ValueError("Schema is newer than this version")
            for step in STEPS[version:]:
                step(s)

    @contextmanager
    def tx(self):
        with self.lock, self.factory.begin() as s:
            if self.pg:
                s.execute(text("SELECT pg_advisory_xact_lock(76199105)"))
            yield s

    def reseed(self, s):
        s.flush()
        if self.pg:
            for m in DATA:
                tbl = m.__tablename__
                s.execute(
                    text(
                        f"SELECT setval(pg_get_serial_sequence('{tbl}','id'), COALESCE(MAX(id),1),MAX(id) IS NOT NULL) FROM {tbl}"
                    )
                )

    def close(self):
        self.engine.dispose()
