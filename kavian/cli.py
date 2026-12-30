"""Private, local administration. Never pass a password as a command argument."""

import argparse
import getpass
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

from pydantic import TypeAdapter
from sqlalchemy import delete, select

from .db import Admin, Config, Key, Session, audit
from .forms import LoginName
from .main import resources
from .security import password
from .transfer import DEFAULT, TransferRefused, demand, export_pg, read_mapping, transfer
from .vault import restore, snapshot


def parse():
    p = argparse.ArgumentParser(prog="kavian")
    sub = p.add_subparsers(dest="command", required=True)
    a = sub.add_parser("admin")
    a.add_argument("action", choices=("create", "password", "reset-2fa", "list"))
    a.add_argument("name", nargs="?")
    sub.add_parser("backup")
    r = sub.add_parser("restore")
    r.add_argument("name")
    r.add_argument("--allow-empty", action="store_true")
    r.add_argument("--confirm", action="store_true", required=True)
    sub.add_parser("doctor")
    g = sub.add_parser("pg-export")
    g.add_argument("env", type=Path)
    g.add_argument("dest", type=Path)
    m = sub.add_parser("migrate")
    m.add_argument("file", type=Path)
    m.add_argument("--categories", default=",".join(DEFAULT))
    m.add_argument("--only", type=Path)
    m.add_argument("--links", type=Path)
    m.add_argument("--roles", type=Path)
    m.add_argument("--prefix")
    m.add_argument("--profiles", type=Path)
    m.add_argument("--require-continuity", action="store_true")
    m.add_argument("--apply", action="store_true")
    m.add_argument("--trust-owner", action="store_true")
    m.add_argument("--accept-report", action="store_true")
    return p.parse_args()


def pg_info(env):
    for line in env.read_text("utf-8-sig").splitlines():
        if line.strip().startswith("SQLALCHEMY_DATABASE_URL="):
            url = line.strip().split("=", 1)[1].strip().strip("'\"")
            demand(
                url.startswith(("postgresql://", "postgresql+asyncpg://", "postgresql+psycopg://")),
                "Expected PostgreSQL",
            )
            return url.replace("+asyncpg", "").replace("+psycopg", "")
    raise ValueError("Missing connection setting")


def main():
    os.umask(0o077)
    a = parse()
    if a.command == "pg-export":
        export_pg(pg_info(a.env), a.dest)
        print("Read-only export saved. Treat it as confidential.")
        return
    app = resources(SimpleNamespace())
    if a.command == "migrate":
        report = transfer(
            app,
            a.file,
            a.categories.split(","),
            set(a.only.read_text("utf-8-sig").splitlines()) if a.only else None,
            a.links,
            a.apply,
            a.trust_owner,
            a.accept_report,
            read_mapping(a.roles),
            a.prefix,
            read_mapping(a.profiles),
            a.require_continuity,
        )
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return
    with app.store.tx() as s:
        if a.command == "doctor":
            print(
                "database=ok engine="
                + app.store.engine.name
                + " settings="
                + str(bool(s.get(Config, 1)))
                + " owner="
                + str(bool(s.scalar(select(Admin.id).where(Admin.owner == True, Admin.enabled == True))))
            )
        elif a.command == "backup":
            print(snapshot(s, app.home, app.cipher))
        elif a.command == "restore":
            print("Safety backup:", restore(s, app, a.name, "local", a.allow_empty))
        elif a.command == "admin":
            if a.action == "list":
                for x in s.scalars(select(Admin)):
                    print(
                        x.id,
                        x.name,
                        "owner" if x.owner else "member",
                        "active" if x.enabled else "disabled",
                    )
                return
            name = TypeAdapter(LoginName).validate_python(a.name)
            x = s.scalar(select(Admin).where(Admin.name == name))
            if a.action == "create":
                demand(
                    not x and not s.scalar(select(Admin.id).where(Admin.owner == True)),
                    "An owner or that username already exists",
                )
                x = Admin(name=name, owner=True, enabled=True)
                s.add(x)
            else:
                demand(x, "Administrator missing")
                s.execute(delete(Session).where(Session.admin_id == x.id))
                s.execute(delete(Key).where(Key.admin_id == x.id))
            if a.action == "reset-2fa":
                x.totp = x.pending = None
            else:
                one = getpass.getpass("New password (12+ characters): ")
                demand(one == getpass.getpass("Repeat password: "), "Passwords differ")
                x.password = password(one)
                if x.owner:
                    x.enabled = True
            audit(s, "local", "admin_" + a.action, x.name)
            print("Administrator saved")


if __name__ == "__main__":
    try:
        main()
    except TransferRefused as e:
        print("STOP:", str(e), file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(
            "STOP:",
            type(e).__name__,
            "operation aborted; inspect version, inputs and permissions locally",
            file=sys.stderr,
        )
        sys.exit(1)
