import os
import secrets
import sqlite3
import tempfile
import unittest
from pathlib import Path

import pyotp
from fastapi.testclient import TestClient

from kavian.db import Admin
from kavian.main import create_app
from kavian.security import password
from kavian.transfer import transfer
from kavian.vault import restore


class TestPanel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = secrets.token_urlsafe(24)
        cls.hashed = password(cls.pw)

    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.pg = os.environ.get("TEST_PG")
        if self.pg:
            # Tests create and then remove only a randomly named schema.
            import psycopg

            self.schema = "kv_test_" + secrets.token_hex(7)
            with psycopg.connect(self.pg) as db:
                db.execute("CREATE SCHEMA " + self.schema)
            self.pg += "?options=-csearch_path%3D" + self.schema
        self.app = create_app(self.home.name, self.pg, secure=False)
        self.c = TestClient(self.app, headers={"X-Kavian": "1"}).__enter__()
        self.store = self.app.state.store
        with self.store.tx() as s:
            s.add(Admin(name="TestOwner", owner=True, password=self.hashed))
        self.base = "/api/v1/"
        self.login()

    def login(self, **params):
        return self.post("login", dict(name="TestOwner", password=self.pw, **params))

    def tearDown(self):
        self.c.__exit__(None, None, None)
        self.home.cleanup()
        if self.pg:
            import psycopg

            with psycopg.connect(os.environ["TEST_PG"]) as db:
                db.execute("DROP SCHEMA " + self.schema + " CASCADE")

    def post(self, path, d=None, expect=200):
        r = self.c.post(self.base + path, json=d)
        self.assertEqual(r.status_code, expect, r.text[:130])
        return r.json()

    def get(self, path):
        r = self.c.get(self.base + path)
        self.assertEqual(r.status_code, 200, r.text[:130])
        return r.json()

    def test_owner_session_logout(self):
        self.assertTrue(self.get("me")["owner"])
        self.assertTrue(self.get("sessions")[0]["current"])
        self.post("logout")
        self.assertEqual(self.c.get(self.base + "me").status_code, 401)

    def test_users_quota(self):
        u = self.post("users", dict(name="A_100", quota=50))
        self.post("users", dict(name="A_100"), 409)
        self.post("users", dict(name="bad'name"), 422)
        self.assertEqual(self.get("users?q=%25")["total"], 0)
        self.post("bulk", dict(action="disabled", ids=[u["id"]]))
        self.assertEqual(self.get("users?state=disabled")["total"], 1)
        self.post("bulk", dict(action="delete", ids=[u["id"]]), 409)
        self.post("bulk", dict(action="delete", confirm=True, ids=[u["id"]]))
        self.assertEqual(self.get("users")["total"], 0)

    def test_origin_security(self):
        self.assertEqual(
            self.c.post(self.base + "logout", headers={"Origin": "https://unrelated.invalid"}).status_code,
            403,
        )
        self.assertIn("frame-ancestors 'none'", self.c.get("/health").headers["content-security-policy"])
        self.assertEqual(self.c.get("/ready").status_code, 200)
        r = self.c.post(self.base + "users", json={"name": "<body>", "password": self.pw})
        self.assertNotIn(self.pw, r.text)
        self.assertEqual(r.status_code, 422)

    def test_access(self):
        role = self.post("roles", dict(name="Watcher", grants=["users"]))["id"]
        self.post("admins", dict(name="reader", password=self.pw, role_id=role))
        self.post("users", dict(name="owner_user"))
        self.post("login", dict(name="reader", password=self.pw))
        self.assertEqual(self.get("users")["total"], 0)
        for path in ["users", "roles", "keys", "admins"]:
            p = {
                "users": {"name": "bad"},
                "roles": {"name": "R", "grants": []},
                "admins": {"name": "other", "role_id": role},
                "keys": {"name": "k", "scopes": ["users"], "days": 1},
            }
            self.post(path, p[path], 403)
        for path in ["backups", "users/1", "admins", "settings", "audit"]:
            self.assertIn(self.c.get(self.base + path).status_code, [403, 404])

    def test_key_and_revoke(self):
        key = self.post("keys", dict(name="read", scopes=["users"], days=1))["secret"]
        h = {"Authorization": "Bearer " + key}
        self.assertEqual(self.c.get(self.base + "users", headers=h).status_code, 200)
        self.assertEqual(self.c.get(self.base + "keys", headers=h).status_code, 403)
        self.assertEqual(self.c.delete(self.base + "keys/" + str(self.get("keys")[0]["id"])).status_code, 200)
        self.assertEqual(self.c.get(self.base + "users", headers=h).status_code, 401)

    def test_account(self):
        key = self.post("account/enroll", {"password": self.pw})["secret"]
        otp = pyotp.TOTP(key).now()
        self.post("account/confirm", dict(password=self.pw, code=otp))
        self.assertTrue(self.get("me")["two_factor"])
        self.post("login", dict(name="TestOwner", password=self.pw, code=otp), 401)
        self.post("login", dict(name="TestOwner", password=self.pw), 401)

    def test_throttle(self):
        for i in range(7):
            self.post("login", dict(name="TestOwner", password="incorrect"), 401)
        self.post("login", dict(name="TestOwner", password="incorrect"), 429)

    def test_node_and_reports(self):
        for kind, data in [
            ("cores", dict(config={"inbounds": []})),
            ("groups", dict(tags=["T"])),
            ("templates", dict(days=20)),
        ]:
            self.post("resources/" + kind, dict(name="Sample", data=data))
        n = self.post("resources/nodes", dict(name="Node", data={"address": "node.invalid"}))["id"]
        k = self.post(f"nodes/{n}/enroll")["secret"]
        h = {"Authorization": "Bearer " + k}
        u = self.post("users", dict(name="Alice", quota=100))["id"]
        body = dict(seq=1, cpu=40, ram=20, disk=80, usage=[dict(id=u, up=80, down=22)])
        for _ in range(2):
            self.assertEqual(self.c.post(self.base + "agent/pulse", json=body, headers=h).status_code, 200)
        self.assertEqual(self.get("overview")["usage"], 102)
        self.assertEqual(self.get("reports")["series"][-1]["up"], 80)
        self.assertEqual(self.get("users")["items"][0]["status"], "limited")
        self.assertEqual(self.c.get(self.base + "agent/plan", headers=h).json()["users"], [])
        self.assertTrue(self.get("notifications"))
        self.post("notifications/read")
        self.assertTrue(self.get("notifications")[0]["seen"])

    def test_deliver_and_rotate(self):
        self.post(
            "resources/hosts",
            dict(
                name="Frankfurt",
                data={"address": "s.invalid", "link": "vless://{uid}@{address}:{port}#{name}"},
            ),
        )
        u = self.post("users", dict(name="user1"))["id"]
        link = self.get(f"users/{u}")["subscription"]
        self.assertEqual(self.c.get(link).status_code, 200)
        self.post("bulk", dict(ids=[u], action="rotate", confirm=True))
        self.assertEqual(self.c.get(link).status_code, 404)

    def test_backup_restore(self):
        self.post("users", dict(name="first"))
        job = self.post("backups", expect=202)
        b = self.get("jobs/" + job["job"])["name"]
        self.post("users", dict(name="second"))
        self.post("backups/" + b + "/restore", dict(password=self.pw), 202)
        self.login()
        self.assertEqual(self.get("users")["total"], 1)
        path = Path(self.home.name) / "backups" / b
        self.assertNotIn(b"first", path.read_bytes())
        path.write_bytes(b"corrupted")
        with self.assertRaises(Exception):
            with self.store.tx() as s:
                restore(s, self.app.state, b, "tester")
        self.assertEqual(self.get("users")["total"], 1)

    def test_restart(self):
        self.post("users", dict(name="persistent"))
        self.store.engine.dispose()
        with TestClient(
            create_app(self.home.name, self.pg, secure=False), headers={"X-Kavian": "1"}
        ) as other:
            self.assertEqual(
                other.post(self.base + "login", json=dict(name="TestOwner", password=self.pw)).status_code,
                200,
            )
            self.assertEqual(other.get(self.base + "users").json()["total"], 1)

    def test_migration(self):
        src = Path(self.home.name) / "old.sqlite3"
        db = sqlite3.connect(src)
        db.executescript("""CREATE TABLE admins (id INTEGER,username TEXT,hashed_password TEXT,role_id INT);
         CREATE TABLE alembic_version(version_num TEXT);
         INSERT INTO alembic_version VALUES ('abcd1234');
         CREATE TABLE users(id INTEGER,username TEXT,admin_id INTEGER,status TEXT,used_traffic INTEGER,data_limit INTEGER,expire TEXT,proxy_settings TEXT);
         INSERT INTO users VALUES (21,'legacy_1',6,'active',45,90,'2032-03-01','{}');
         INSERT INTO users VALUES (52,'legacy_2',6,'active',78,100,NULL,'{}');
         CREATE TABLE nodes(id INTEGER,name TEXT,address TEXT);
         INSERT INTO nodes VALUES (31,'Remote','test.invalid');
         CREATE TABLE groups(id INTEGER,name TEXT);
         INSERT INTO groups VALUES (7,'Prod');
         CREATE TABLE users_groups_association(user_id INTEGER,groups_id INTEGER);
         INSERT INTO users_groups_association VALUES (21,7);""")
        db.execute("INSERT INTO admins VALUES (6,'legacyadmin',?,1)", (self.hashed,))
        db.commit()
        db.close()
        before = src.read_bytes()
        links = src.with_name("urls")
        links.write_text("legacy_1 https://example.invalid/s/olderexampletoken")
        opts = dict(only={"legacy_1"}, links=links)
        self.assertFalse(transfer(self.app.state, src, **opts)["applied"])
        self.assertEqual(self.get("users")["total"], 0)
        self.assertTrue(transfer(self.app.state, src, **opts, apply=True, accept=True)["applied"])
        self.assertEqual(self.get("users/21")["used"], 45)
        self.assertEqual(self.get("users/21")["owner_id"], 6)
        self.assertEqual(self.get("resources/nodes")["total"], 0)
        self.assertEqual(self.c.get("/s/olderexampletoken/info").json()["username"], "legacy_1")
        with self.assertRaises(Exception):
            transfer(self.app.state, src, apply=True, accept=True)
        self.assertEqual(before, src.read_bytes())
        self.assertEqual(self.get("users")["total"], 1)

    def test_invalid_archive(self):
        p = Path(self.home.name) / "untrusted.sql"
        p.write_text("Nothing in this file can run")
        with self.assertRaises(ValueError):
            transfer(self.app.state, p)
        self.assertEqual(self.get("users")["total"], 0)
