"""Build a disposable PostgreSQL source and verify the data-only export. No production DB."""

import json
import os
import secrets
import tempfile
import uuid
from pathlib import Path
from types import SimpleNamespace

import bcrypt
import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from kavian.db import Admin, User
from kavian.main import resources
from kavian.security import check
from kavian.transfer import export_pg, transfer


def run():
    config = conninfo_to_dict(os.environ["TEST_PG"])
    dbname = "transfer_test_" + uuid.uuid4().hex[:12]
    pw = secrets.token_urlsafe(20)
    ident = str(uuid.uuid4())
    with psycopg.connect(**config, autocommit=True) as server:
        server.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(dbname)))
        try:
            dsn = make_conninfo(**{**config, "dbname": dbname})
            with psycopg.connect(dsn) as source:
                source.execute("""CREATE TABLE users(id bigint primary key,username text,status text,admin_id bigint,used_traffic bigint,
                   data_limit bigint,proxy_settings jsonb,expire timestamptz,created_at timestamptz);
                   CREATE TABLE admins(id bigint primary key,username text,status text,role_id int,hashed_password text);
                   CREATE TABLE admin_roles(id int primary key,name text,is_owner boolean,permissions jsonb);
                   CREATE TABLE alembic_version(version_num text);
                   INSERT INTO alembic_version VALUES ('a1234f0e');
                   INSERT INTO admin_roles VALUES (1,'Owner',true,'{}')""")
                source.execute(
                    "INSERT INTO admins VALUES (3,'LocalOwner','active',1,%s)",
                    (bcrypt.hashpw(pw.encode(), bcrypt.gensalt(10)).decode(),),
                )
                source.execute(
                    "INSERT INTO users VALUES (7,'DemoUser','active',3,456,1024,%s,CURRENT_TIMESTAMP+interval '8 days',CURRENT_TIMESTAMP)",
                    (json.dumps({"vless": {"id": ident}}),),
                )
                source.commit()
            with tempfile.TemporaryDirectory() as h:
                dest = Path(h) / "dataset.kvx"
                export_pg(dsn, dest)
                app = resources(SimpleNamespace(), h, "sqlite://")
                try:
                    print("Preview", transfer(app, dest, trust_owner=True)["counts"])
                    ok = transfer(app, dest, trust_owner=True, accept=True, apply=True)
                    assert ok["applied"]
                    with app.store.tx() as s:
                        u = s.get(User, 7)
                        a = s.get(Admin, 3)
                        assert u.uid == ident and u.owner_id == 3 and u.used == 456 and u.quota == 1024
                        assert a.owner and a.enabled and check(a.password, pw)
                    print(
                        "PASS read-only PostgreSQL export, preview, SQLite import, UUID, balances and bcrypt verification"
                    )
                finally:
                    app.store.close()
        finally:
            server.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(dbname)))


if __name__ == "__main__":
    run()
