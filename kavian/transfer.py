"""Data-only importer. Never loads the legacy application, executes dumps or writes upstream."""

import datetime as dt
import json
import re
import sqlite3
import uuid
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import TypeAdapter
from sqlalchemy import select

from .db import PERMS, Admin, Alias, Config, Record, Role, User, audit, now
from .forms import FORM, LoginName, Member, Preferences
from .security import sha, token
from .vault import snapshot

# A static list for both readers. Never interpolate caller-provided identifiers.
COLUMNS = {
    "admins": "id username hashed_password role_id status created_at",
    "admin_roles": "id name is_owner permissions",
    "users": "id username admin_id status expire created_at used_traffic data_limit proxy_settings note data_limit_reset_strategy",
    "groups": "id name",
    "inbounds": "id tag",
    "inbounds_groups_association": "inbound_id group_id",
    "users_groups_association": "user_id groups_id",
    "hosts": "id remark address port inbound_tag is_disabled",
    "user_templates": "id name data_limit expire_duration",
    "template_group_association": "user_template_id group_id",
    "nodes": "id name address core_config_id",
    "core_configs": "id name config type",
    "settings": "id subscription",
    "alembic_version": "version_num",
}
CATEGORIES = ("admins", "groups", "users", "templates", "hosts", "settings", "nodes", "cores")
DEFAULT = CATEGORIES[:-2]


class TransferRefused(ValueError):
    """Only fixed messages may be exposed by the private CLI."""


def demand(x, reason):
    if not x:
        raise TransferRefused(reason)


def read_mapping(path):
    if path is None:
        return None
    demand(
        not path.is_symlink() and path.is_file() and 0 < path.stat().st_size <= 100_000_000,
        "Invalid mapping file",
    )
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    demand(isinstance(data, dict), "Mapping must be a JSON object")
    return data


def dataset(tables, omitted):
    demand({"users", "admins", "alembic_version"} <= tables.keys(), "Missing source tables")
    demand(len(tables["alembic_version"]) == 1, "Unknown migration head")
    return {"format": "kavian-import/1", "tables": tables, "other": sorted(omitted)}


def read_sqlite(path):
    demand(
        not Path(str(path) + "-wal").exists() and not Path(str(path) + "-journal").exists(),
        "Use a clean backup",
    )
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 4 * 1024 * 1024)
        demand(
            not db.execute(
                "SELECT 1 FROM sqlite_schema WHERE type IN ('view','trigger') OR upper(sql) LIKE '%VIRTUAL TABLE%'"
            ).fetchone(),
            "Unsupported schema",
        )
        seen = {x[0] for x in db.execute("SELECT name FROM sqlite_schema WHERE type='table'")}
        result = {}
        extra = seen - set(COLUMNS)
        for t, cols in COLUMNS.items():
            if t not in seen:
                continue
            allcols = {r[1] for r in db.execute(f'PRAGMA table_info("{t}")')}
            fields = [x for x in cols.split() if x in allcols]
            demand(fields, "Unknown schema")
            extra.update(t + "." + k for k in allcols - set(fields))
            sql = "SELECT " + ",".join('"' + x + '"' for x in fields) + f' FROM "{t}"'
            result[t] = [dict(zip(fields, row)) for row in db.execute(sql)]
        return dataset(result, extra)


def collect_pg(dsn):
    """Export a consistent read-only snapshot of a trusted PostgreSQL or TimescaleDB source."""
    import psycopg
    from psycopg import sql

    result = {}
    with psycopg.connect(dsn, connect_timeout=8) as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        db.execute("SET LOCAL search_path=pg_catalog")
        db.execute("SET LOCAL statement_timeout='5min'")
        cols = defaultdict(set)
        for table, col in db.execute("""SELECT t.relname, a.attname FROM pg_class t JOIN pg_namespace n
         ON n.oid=t.relnamespace JOIN pg_attribute a ON a.attrelid=t.oid WHERE n.nspname='public'
         AND t.relkind IN ('r','p') AND a.attnum>0 AND NOT a.attisdropped"""):
            cols[table].add(col)
        extra = set(cols) - set(COLUMNS)
        for t, keys in COLUMNS.items():
            if t not in cols:
                continue
            fields = [x for x in keys.split() if x in cols[t]]
            extra.update(t + "." + k for k in cols[t] - set(fields))
            demand(fields, "Unexpected fields")
            query = sql.SQL("SELECT {} FROM public.{}").format(
                sql.SQL(",").join(map(sql.Identifier, fields)), sql.Identifier(t)
            )
            result[t] = [dict(zip(fields, row)) for row in db.execute(query)]
    return dataset(result, extra)


def encode(obj):
    if isinstance(obj, dt.datetime):
        return obj.isoformat()
    if isinstance(obj, uuid.UUID):
        return str(obj)
    raise ValueError("Unsupported field type")


def export_pg(dsn, dest):
    with dest.open("x", encoding="utf-8") as f:
        json.dump(collect_pg(dsn), f, default=encode, allow_nan=False)
    dest.chmod(0o600)


def unique(pairs):
    out = {}
    for k, v in pairs:
        demand(k not in out, "Duplicate key")
        out[k] = v
    return out


def load(path):
    demand(
        not path.is_symlink() and path.is_file() and 0 < path.stat().st_size <= 450_000_000,
        "Expected a regular data file up to 450 MB",
    )
    if path.suffix in (".sqlite", ".sqlite3", ".db"):
        return read_sqlite(path)
    demand(path.suffix == ".kvx", "Use .kvx or SQLite, never executable SQL")
    result = json.loads(path.read_bytes(), object_pairs_hook=unique)
    demand(
        result["format"] == "kavian-import/1" and not set(result["tables"]) - set(COLUMNS),
        "Unsupported input",
    )
    for name, rows in result["tables"].items():
        demand(
            isinstance(rows, list)
            and all(isinstance(row, dict) and set(row) <= set(COLUMNS[name].split()) for row in rows),
            "Invalid data",
        )
    demand(
        all(isinstance(x, str) and re.fullmatch(r"[a-zA-Z0-9._]{1,140}", x) for x in result["other"]),
        "Invalid report field",
    )
    return dataset(result["tables"], result["other"])


def epoch(v):
    if not v:
        return 0
    if isinstance(v, (int, float)) or str(v).isdigit():
        return int(v)
    x = dt.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    return int((x if x.tzinfo else x.replace(tzinfo=dt.timezone.utc)).timestamp())


def unpack(v):
    if isinstance(v, str):
        return json.loads(v, object_pairs_hook=unique)
    return v or {}


def uid(row):
    proxy = unpack(row.get("proxy_settings"))
    for k in ("vless", "vmess"):
        info = unpack(proxy.get(k))
        if info.get("id"):
            return str(uuid.UUID(info["id"]))
    return None


def check_id(n):
    demand(type(n) is int and 0 < n < 2147483647, "Incompatible ID range")
    return n


def mapping(path):
    if not path:
        return {}
    demand(
        not path.is_symlink() and path.is_file() and path.stat().st_size < 100_000_000, "Invalid link list"
    )
    result = defaultdict(list)
    for line in path.read_text("utf-8-sig").splitlines():
        if not line.strip():
            continue
        user, url = line.split()
        x = urlsplit(url)
        demand(
            x.scheme == "https" and x.hostname and not x.username and not x.query and not x.fragment,
            "Invalid original URL",
        )
        clean = x.path.lstrip("/")
        demand(
            re.fullmatch(r"[A-Za-z0-9_-]{1,60}/[a-zA-Z0-9._=-]{10,1024}", clean),
            "Unsupported subscription path",
        )
        result[user].append(sha(clean))
    return result


class Preview(Exception):
    pass


def transfer(
    app,
    source,
    categories=DEFAULT,
    only=None,
    links=None,
    apply=False,
    trust_owner=False,
    accept=False,
    role_map=None,
    prefix=None,
    profiles=None,
    require_continuity=False,
):
    """Preview runs the same database operations in an always-rolled-back transaction."""
    demand(categories and set(categories) <= set(CATEGORIES), "Invalid selection")
    if only is not None:
        demand(only and "users" in categories, "Empty user selection")
    doc = load(source)
    t = doc["tables"]
    previous = mapping(links)
    profiles = profiles or {}
    demand(isinstance(profiles, dict), "Profiles must be an object")
    demand(not set(profiles) - {u["username"] for u in t["users"]}, "Unknown subscription account")
    if require_continuity:
        demand({"admins", "users"} <= set(categories) and not only, "Cutover requires all accounts")
    counts = Counter()
    warnings = Counter()
    report = {
        "revision": str(t["alembic_version"][0]["version_num"])[:64],
        "selected": list(categories),
        "excluded": sorted(set(CATEGORIES) - set(categories)),
        "not_imported": doc["other"],
        "counts": counts,
        "warnings": warnings,
        "applied": False,
    }
    demand(re.fullmatch("[a-zA-Z0-9_]{4,64}", report["revision"]), "Invalid revision")
    demand(not set(previous) - {u["username"] for u in t["users"]}, "Unknown subscription account")
    if role_map is None:
        role_map = {}
    demand(isinstance(role_map, dict), "Roles must be an object")
    if "admins" in categories:
        demand(
            set(role_map) <= {str(r["id"]) for r in t.get("admin_roles", [])},
            "Unknown source role in mapping",
        )
    try:
        with app.store.tx() as s:
            if apply:
                report["backup"] = snapshot(s, app.home, app.cipher)
            existing = s.scalar(select(Admin).where(Admin.owner == True))
            if trust_owner:
                demand(not existing, "An owner already exists")
            owners = set()
            role_ids = {}
            if "admins" in categories:
                for r in t.get("admin_roles", []):
                    k = r["id"]
                    if r.get("is_owner") in [True, 1]:
                        owners.add(k)
                    grants = role_map.get(str(k), [])
                    demand(isinstance(grants, list) and set(grants) <= set(PERMS), "Unknown role grant")
                    if r.get("permissions") and not grants and k not in owners:
                        warnings["roles_require_manual_mapping"] += 1
                    title = "Migrated " + str(k) + " · " + str(r.get("name") or "Role")[:54]
                    role = s.scalar(select(Role).where(Role.name == title))
                    if role:
                        demand(set(role.grants) == set(grants), "Role conflicts with existing grants")
                    if not role:
                        role = Role(name=title, grants=grants)
                        s.add(role)
                        s.flush()
                    role_ids[k] = role.id
                for a in t["admins"]:
                    k = check_id(a["id"])
                    demand(not s.get(Admin, k), "Administrator ID conflict")
                    name = TypeAdapter(LoginName).validate_python(a["username"])
                    pw = a.get("hashed_password") or ""
                    # Bound imported work factors. No executable password handlers.
                    valid = bool(re.fullmatch(r"\$2[aby]\$(?:10|11|12|13|14)\$[./a-zA-Z0-9]{53}", pw))
                    owner = bool(a.get("role_id") in owners and trust_owner)
                    if owner:
                        demand(existing is None and valid, "Cannot import owner")
                    if not valid:
                        warnings["password_reset_required"] += 1
                    if a.get("role_id") in owners and not owner:
                        warnings["owner_not_promoted"] += 1
                    if a.get("role_id") not in role_ids:
                        warnings["admin_without_role"] += 1
                    enabled = bool(
                        valid
                        and a.get("status", "active") == "active"
                        and (owner or a.get("role_id") in role_ids)
                    )
                    if require_continuity and a.get("status", "active") == "active":
                        demand(enabled, "An active administrator cannot be restored")
                        demand(
                            owner or str(a.get("role_id")) in role_map,
                            "Explicit grants required for every active non-owner role",
                        )
                    obj = Admin(
                        id=k,
                        name=name,
                        password=pw if valid else "locked",
                        role_id=role_ids.get(a.get("role_id")),
                        owner=owner,
                        enabled=enabled,
                        created=epoch(a.get("created_at")) or now(),
                    )
                    s.add(obj)
                    if owner:
                        existing = obj
                    counts["admins"] += 1
                s.flush()
            ids = {}
            tags = {r["id"]: r["tag"] for r in t.get("inbounds", [])}
            assoc = defaultdict(list)
            for x in t.get("inbounds_groups_association", []):
                assoc[x["group_id"]].append(tags[x["inbound_id"]])

            def add(kind, row, name, data):
                value = FORM[kind].model_validate(data).model_dump()
                obj = Record(kind=kind, name=str(name)[:120], data=value)
                s.add(obj)
                s.flush()
                ids[kind, row["id"]] = obj.id
                counts[kind] += 1

            if "groups" in categories:
                for r in t.get("groups", []):
                    add("groups", r, r["name"], {"tags": assoc[r["id"]]})
            if "cores" in categories:
                for r in t.get("core_configs", []):
                    fmt = r.get("type", "xray")
                    if fmt not in ("xray", "sing-box", "json"):
                        warnings["unhandled_core_type"] += 1
                        fmt = "json"
                    add("cores", r, r["name"], {"config": unpack(r["config"]), "format": fmt})
            if "nodes" in categories:
                for r in t.get("nodes", []):
                    add(
                        "nodes",
                        r,
                        r["name"],
                        dict(
                            address=r["address"],
                            enabled=False,
                            core=ids.get(("cores", r.get("core_config_id"))),
                        ),
                    )
                    warnings["node_needs_enrollment"] += 1
            if "hosts" in categories:
                for r in t.get("hosts", []):
                    addr = r.get("address") or ""
                    if isinstance(addr, str) and addr.startswith("["):
                        addr = unpack(addr)
                    if isinstance(addr, list):
                        addr = ",".join(addr)
                    for i, address in enumerate(addr.split(",")):
                        try:
                            add(
                                "hosts",
                                r,
                                f"{r.get('remark') or 'Host'} · {r['id']}.{i}",
                                dict(
                                    address=address.strip(),
                                    port=r.get("port") or 443,
                                    tag=r.get("inbound_tag") or "",
                                    enabled=False,
                                    link="",
                                ),
                            )
                            warnings["host_needs_link_template"] += 1
                        except ValueError:
                            warnings["unhandled_host_address"] += 1

            def memberships(table, key, field):
                out = defaultdict(list)
                for x in t.get(table, []):
                    group = ids.get(("groups", x[field]))
                    if not group:
                        warnings["unmapped_membership"] += 1
                    else:
                        out[x[key]].append(group)
                return out

            if "templates" in categories:
                joins = memberships("template_group_association", "user_template_id", "group_id")
                for r in t.get("user_templates", []):
                    secs = int(r.get("expire_duration") or 0)
                    if secs % 86400:
                        warnings["template_duration_rounded_down"] += 1
                    add(
                        "templates",
                        r,
                        r.get("name") or "Template " + str(r["id"]),
                        dict(days=secs // 86400, quota=r.get("data_limit") or 0, groups=joins[r["id"]]),
                    )
            if "users" in categories:
                joins = memberships("users_groups_association", "user_id", "groups_id")
                matched = set()
                for r in t["users"]:
                    if only is not None and r["username"] not in only:
                        continue
                    k = check_id(r["id"])
                    matched.add(r["username"])
                    demand(not s.get(User, k), "Duplicate user ID")
                    ownerid = r.get("admin_id")
                    if ownerid and ("admins" not in categories or not s.get(Admin, ownerid)):
                        demand(not require_continuity, "Unresolved user ownership")
                        warnings["unassigned_admin"] += 1
                        ownerid = None
                    v = Member(
                        name=r["username"],
                        owner_id=ownerid,
                        quota=r.get("data_limit") or 0,
                        expires=epoch(r.get("expire")),
                        state=r["status"],
                        groups=joins[k],
                        note=r.get("note") or "",
                    )
                    configured = profiles.get(r["username"], [])
                    v = Member(**{**v.model_dump(), "links": configured})
                    if not v.links:
                        warnings["missing_service_profile"] += 1
                    if require_continuity:
                        demand(
                            previous.get(r["username"]) and v.links,
                            "Missing confirmed link or service profile",
                        )
                    ident = uid(r)
                    if not ident:
                        warnings["new_service_uuid"] += 1
                    if r.get("data_limit_reset_strategy") not in (None, "no_reset"):
                        warnings["manual_reset_schedule"] += 1
                    if r.get("proxy_settings"):
                        warnings["only_primary_uuid_imported"] += 1
                    demand(
                        type(r["used_traffic"]) is int and 0 <= r["used_traffic"] < 2**63, "Invalid usage"
                    )
                    s.add(
                        User(
                            id=k,
                            **v.model_dump(),
                            token=token(),
                            uid=ident or str(uuid.uuid4()),
                            used=r["used_traffic"],
                            created=epoch(r.get("created_at")) or now(),
                        )
                    )
                    s.flush()
                    counts["users"] += 1
                    if r["username"] not in previous:
                        warnings["missing_original_link"] += 1
                    for digest in previous.get(r["username"], []):
                        s.add(Alias(digest=digest, user_id=k))
                        counts["link_aliases"] += 1
                if only is not None:
                    demand(only == matched, "Selection incomplete")
            if "settings" in categories:
                pref = s.get(Config, 1)
                updates = {}
                if prefix:
                    updates["prefix"] = prefix
                for r in t.get("settings", []):
                    sub = unpack(r.get("subscription"))
                    if sub.get("profile_title") and re.fullmatch(
                        r"[A-Za-z0-9 _.-]{1,90}", sub["profile_title"]
                    ):
                        updates["title"] = sub["profile_title"]
                    warnings["verify_subscription_settings"] += 1
                pref.settings = Preferences(**{**pref.settings, **updates}).model_dump()
                counts["settings"] = len(updates)
            s.flush()
            if require_continuity:
                demand(
                    existing and existing.enabled and counts["users"] == len(t["users"]),
                    "No verifiable owner or incomplete user inventory",
                )
            if not apply:
                raise Preview
            demand(accept or not (warnings or doc["other"]), "Review exclusions and supply --accept-report")
            app.store.reseed(s)
            audit(s, "local", "migration", counts.get("users", 0))
            report["applied"] = True
    except Preview:
        pass
    return report
