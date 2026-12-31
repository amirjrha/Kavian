"""Disposable Ubuntu integration exercise of the installer and the full v1 switch.

The prior service is a loopback health responder with a 1.2.1 directory layout.
All records are generated for this test. Never run on an operator's machine.
"""

import base64
import json
import os
import re
import secrets
import socket
import subprocess
import tempfile
import time
import uuid
from pathlib import Path

import bcrypt
import httpx
import psycopg

OLD = Path("/opt/kavian")
STATE = Path("/var/lib/kavian-v2")
CMD = "/usr/local/bin/kavian"
BASE = "http://127.0.0.1:8397"
DB_PORT = 57328


def run(*command, **kwargs):
    return subprocess.run(command, check=True, text=True, **kwargs)


def control(*args):
    return run("sudo", CMD, *args)


def private(path, value, owner="0"):
    with tempfile.TemporaryDirectory() as d:
        src = Path(d) / "in"
        src.write_text(value, encoding="utf-8")
        run("sudo", "install", "-o", owner, "-g", owner, "-m", "0600", src, path)


def check_old():
    for _ in range(60):
        try:
            if httpx.get(BASE + "/health", timeout=2).text == "legacy":
                return
        except httpx.TransportError:
            pass
        time.sleep(0.5)
    raise RuntimeError("The original test service did not resume")


def run_test():
    if os.getenv("GITHUB_ACTIONS") != "true" or os.getenv("RUNNER_ENVIRONMENT") != "github-hosted":
        raise RuntimeError("Requires a clean GitHub-hosted CI machine")
    if any(p.exists() or p.is_symlink() for p in (OLD, STATE, Path("/opt/kavian-v2"), Path(CMD))):
        raise RuntimeError("An installation already exists")
    os.umask(0o077)
    version = run("pg_dump", "--version", capture_output=True).stdout
    major = int(re.search(r"\b(\d+)\.", version)[1])
    assert 14 <= major <= 19
    secret = secrets.token_urlsafe(27)
    pw = secrets.token_urlsafe(24)
    token = secrets.token_urlsafe(24)
    for value in (secret, pw, token):
        print("::add-mask::" + value, flush=True)
    dsn = f"postgresql://postgres:{secret}@127.0.0.1:{DB_PORT}/postgres"
    ident = str(uuid.uuid4())
    profile = "vless://" + ident + "@test.invalid:443"
    run(
        "docker",
        "run",
        "-d",
        "--name",
        "kav-ci-source",
        "-p",
        f"127.0.0.1:{DB_PORT}:5432",
        "-e",
        "POSTGRES_PASSWORD",
        f"postgres:{major}-alpine",
        env=dict(os.environ, POSTGRES_PASSWORD=secret),
    )
    for _ in range(90):
        try:
            db = psycopg.connect(dsn, autocommit=True, connect_timeout=2)
            break
        except psycopg.OperationalError:
            time.sleep(1)
    else:
        raise RuntimeError("Source database is not ready")

    with db:
        db.execute("""
        CREATE TABLE admins(id integer primary key,username text,status text,role_id int,hashed_password text);
        CREATE TABLE admin_roles(id int primary key,name text,is_owner boolean,permissions jsonb);
        CREATE TABLE users(id integer primary key,username text,status text,admin_id int,used_traffic bigint,
         data_limit bigint,proxy_settings jsonb,expire timestamptz,created_at timestamptz);
        CREATE TABLE alembic_version(version_num text);
        INSERT INTO alembic_version VALUES ('a1234f0e');
        INSERT INTO admin_roles VALUES (1,'Owner',true,'{}'), (2,'Support',false,'{"read":true}');
        """)
        db.execute(
            "INSERT INTO admins VALUES (3,'LocalOwner','active',1,%s),(5,'Support','active',2,%s)",
            tuple(bcrypt.hashpw(pw.encode(), bcrypt.gensalt(10)).decode() for _ in range(2)),
        )
        db.execute(
            """INSERT INTO users VALUES
                   (7,'DemoUser','active',5,456,1024,%s,CURRENT_TIMESTAMP+interval '8 days',CURRENT_TIMESTAMP)""",
            (json.dumps({"vless": {"id": ident}}),),
        )
        run("sudo", "install", "-d", "-m", "0700", OLD, OLD / "data")
        private(OLD / "state.json", json.dumps({"version": "5.6.0", "domain": "", "port": 8397}))
        private(
            OLD / "panel.env",
            "SQLALCHEMY_DATABASE_URL=" + dsn.replace("postgresql:", "postgresql+asyncpg:") + "\n",
        )
        # No previous panel code or user data is downloaded into this CI job.
        run(
            "docker",
            "run",
            "-d",
            "--name",
            "kavian-panel",
            "--network=host",
            "--user",
            "10001:10001",
            "--label",
            "dev.amirjrh.kavian=1",
            "--cap-drop=ALL",
            "python:3.13-slim-bookworm",
            "python",
            "-c",
            """from http.server import BaseHTTPRequestHandler, HTTPServer
class Previous(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'legacy')
HTTPServer(('127.0.0.1',8397),Previous).serve_forever()
""",
        )
        check_old()
        # Keep the first candidate unavailable for the entire real Docker install.
        with socket.socket() as held:
            held.bind(("127.0.0.1", 15442))
            held.listen()
            run("sudo", "python3", "ops/host.py", "install", "--postgres", "--alongside")
            host = json.loads(run("sudo", "cat", "/opt/kavian-v2/host.json", capture_output=True).stdout)
            assert 15443 <= host["db_port"] <= 15473
        print("PASS private database chose a free alternate port", flush=True)
        control("prepare-v1")
        check_old()
        private(STATE / "roles.json", json.dumps({"2": ["overview", "users"]}), "10001")
        private(STATE / "links.txt", f"DemoUser https://test.invalid/legacy/{token}\n", "10001")
        private(STATE / "profiles.json", json.dumps({"DemoUser": [profile]}), "10001")
        switch = [
            "upgrade-v1",
            "--roles",
            "/state/roles.json",
            "--links",
            "/state/links.txt",
            "--profiles",
            "/state/profiles.json",
            "--confirm",
        ]
        # A new row after preview must cause a real import failure and restore the old endpoint.
        db.execute(
            "INSERT INTO users SELECT 8,'LateUser',status,admin_id,0,1024,'{}',expire,created_at FROM users WHERE id=7"
        )
        result = subprocess.run(["sudo", CMD, *switch], text=True)
        assert result.returncode != 0
        check_old()
        check = run("sudo", CMD, "doctor", capture_output=True)
        assert "owner=False" in check.stdout
        print("PASS failed cutover kept v1 live and restored empty stage", flush=True)
        db.execute("DELETE FROM users WHERE id=8")
        control("prepare-v1")
        control(*switch)
        control("doctor")
        with httpx.Client(base_url=BASE, headers={"X-Kavian": "1"}) as c:

            def login(name):
                return c.post("/api/v1/login", json=dict(name=name, password=pw)).raise_for_status().json()

            assert login("LocalOwner")["owner"]
            assert c.get("/api/v1/users").raise_for_status().json()["total"] == 1
            info = c.get("/legacy/" + token + "/info").raise_for_status().json()
            assert info["username"] == "DemoUser" and info["limit"] - info["used"] == 568
            assert (
                base64.b64decode(c.get("/legacy/" + token).raise_for_status().content).decode() == profile
            )
            c.post("/api/v1/logout").raise_for_status()
            assert not login("Support")["owner"]
            assert c.post("/api/v1/users", json={"name": "NoWrite"}).status_code == 403
        assert db.execute("SELECT id,admin_id,used_traffic,data_limit FROM users").fetchall() == [
            (7, 5, 456, 1024)
        ]
        run("sudo", "test", "-s", "/opt/kavian-v2/legacy.json")
        dumps = run(
            "sudo",
            "find",
            "/opt/kavian-v2/legacy",
            "-name",
            "full.dump",
            "-size",
            "+0c",
            capture_output=True,
        )
        assert len(dumps.stdout.splitlines()) >= 3
        control("rollback", "--v1", "--confirm")
        check_old()
        print(
            "PASS staged PG switch, two roles, alias, profile, balances, private dumps and manual rollback"
        )


if __name__ == "__main__":
    run_test()
