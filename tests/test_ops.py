import json
import os
import sqlite3
import socket
import subprocess
import sys
import tempfile
import unittest
import uuid
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import bcrypt
from sqlalchemy import select

from kavian.db import Admin, Record, User
from kavian.main import resources
from kavian.security import check
from kavian.transfer import load, read_mapping, transfer
from ops import host


class UpgradeTest(unittest.TestCase):
    def test_domain_and_input(self):
        for d in ["..", "name.example\nadmin", "https://x.example", "a/xx", "a.b:200", "localhost"]:
            with self.assertRaises(RuntimeError):
                host.domain(d)
        self.assertEqual(host.domain("panel.example.com"), "panel.example.com")

    def test_failure_after_switch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            old = root / "a"
            new = root / "b"
            for folder in (old, new):
                (folder / "ops").mkdir(parents=True)
                (folder / "ops/host.py").touch()

            # Windows sandboxes cannot create directory symlinks. Exercise the real
            # atomic rename on Linux, and the same release selection via a test pointer here.
            def select_path(target):
                host.LIVE = target

            changes = patch.object(host, "change_link", select_path) if os.name == "nt" else nullcontext()
            with (
                changes,
                patch.multiple(host, ROOT=root, LIVE=root / "current"),
                patch.dict(os.environ, {}),
                patch.object(host, "cc"),
                patch.object(host, "trial"),
                patch.object(host, "install_source", return_value=new),
                patch.object(host, "backup", return_value="safety.kvb"),
                patch.object(host, "start", side_effect=[RuntimeError("new not ready"), None]) as start,
                patch.object(host, "cli") as cli,
            ):
                host.use(old)
                with self.assertRaises(RuntimeError):
                    host.update({})
                self.assertEqual(host.LIVE.resolve(), old)
                cli.assert_called_once_with("restore", "safety.kvb", "--confirm", "--allow-empty")
                self.assertEqual(start.call_count, 2)

    def test_refuse_v1_without_confirm(self):
        with self.assertRaises(RuntimeError):
            host.legacy_switch(dict(alongside=True), SimpleNamespace(confirm=False))

    def test_docker_prerequisites(self):
        # Exercise the real docker/run wrappers with mocked binaries only.
        with (
            patch.object(host.sys, "platform", "linux"),
            patch.object(host.os, "geteuid", return_value=0, create=True),
            patch.dict(os.environ, {"DOCKER_CONTEXT": "", "DOCKER_HOST": ""}),
            patch.object(host.shutil, "which", return_value="/usr/bin/tool"),
            patch.object(subprocess, "run") as invoke,
        ):
            invoke.return_value.stdout = "default\n"
            host.prerequisites(install=True)
            self.assertEqual(
                [c.args[0] for c in invoke.call_args_list],
                [["docker", "context", "show"], ["docker", "info"], ["docker", "compose", "version"]],
            )
            self.assertEqual(
                [c.kwargs["stdout"] for c in invoke.call_args_list],
                [subprocess.PIPE, subprocess.DEVNULL, subprocess.DEVNULL],
            )
        self.assertEqual(host.run(sys.executable, "-c", "print(2)", read=True), "2")
        self.assertEqual(host.run(sys.executable, "-V", stdout=subprocess.DEVNULL), "")

    def test_port_selection_and_persistence(self):
        with socket.socket() as held:
            held.bind(("127.0.0.1", 0))
            held.listen()
            port = held.getsockname()[1]
            with self.assertRaisesRegex(RuntimeError, str(port)):
                host.check_port(port)
        with patch.object(host, "port_available", side_effect=[False, True]):
            self.assertEqual(host.choose_db_port({15443}), 15444)
        with patch.object(host, "port_available", return_value=False):
            with self.assertRaisesRegex(RuntimeError, "No free"):
                host.choose_db_port(set())
        with tempfile.TemporaryDirectory() as d, patch.object(host, "ROOT", Path(d)):
            (Path(d) / "database.env").write_text("POSTGRES_PASSWORD=temporary\n")
            for db_port in (15449, None):
                cfg = dict(postgres=True, port=8292)
                if db_port:
                    cfg["db_port"] = db_port
                host.envfile(cfg)
                expected = str(db_port or 55442)
                self.assertIn("@127.0.0.1:" + expected + "/kavian", (Path(d) / "panel.env").read_text())
                with patch.object(host, "docker") as docker:
                    host.cc("ps")
                    self.assertEqual(docker.call_args.kwargs["env"]["KAVIAN_DB_PORT"], expected)

    def test_v1_command_options(self):
        argv = [
            "kavian",
            "upgrade-v1",
            "--roles",
            "/state/roles.json",
            "--links",
            "/state/links.txt",
            "--profiles",
            "/state/profiles.json",
            "--confirm",
        ]
        with (
            patch.object(sys, "argv", argv),
            patch.object(host.os, "umask"),
            patch.object(host, "prerequisites", side_effect=RuntimeError("parsed")) as pre,
            self.assertRaisesRegex(RuntimeError, "^parsed$"),
        ):
            host.main()
        pre.assert_called_once_with(False)

    def test_v1_rollback_control(self):
        with tempfile.TemporaryDirectory() as d:
            old = Path(d) / "old"
            old.mkdir()
            (old / "state.json").write_text(json.dumps({"port": 8191, "version": "5.6.0"}))
            (Path(d) / "preview.json").write_text(json.dumps({"snapshot": "preview-001.kvx"}))
            h = {"alongside": True, "port": 8292}
            with (
                patch.multiple(host, OLD=old, ROOT=Path(d)),
                patch.object(host, "docker", side_effect=["true", "1", "", ""]) as docker,
                patch.object(host, "cc"),
                patch.object(host, "backup", return_value="first"),
                patch.object(host, "legacy_dump", side_effect=RuntimeError("failed")),
                patch.object(host, "cli"),
                patch.object(host, "start"),
                patch.object(host, "ping"),
                patch.object(host, "envfile"),
            ):
                with self.assertRaises(RuntimeError):
                    host.legacy_switch(
                        h,
                        SimpleNamespace(
                            confirm=True,
                            profiles=None,
                            roles=None,
                            prefix=None,
                            links=None,
                            categories="users,admins",
                        ),
                    )
                docker.assert_called_with("start", "kavian-panel")


class TransferTest(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.app = resources(SimpleNamespace(), self.home.name, "sqlite://")
        self.pw = uuid.uuid4().hex
        self.uid = str(uuid.uuid4())
        self.tables = {
            "alembic_version": [dict(version_num="aabbcc20")],
            "admins": [
                dict(
                    id=1,
                    username="Demo",
                    role_id=1,
                    status="active",
                    hashed_password=bcrypt.hashpw(self.pw.encode(), bcrypt.gensalt(10)).decode(),
                )
            ],
            "admin_roles": [dict(id=1, name="Owner", is_owner=True, permissions={})],
            "users": [
                dict(
                    id=37,
                    username="sample",
                    status="active",
                    used_traffic=200,
                    data_limit=1000,
                    admin_id=1,
                    proxy_settings={"vless": {"id": self.uid}},
                )
            ],
            "groups": [dict(id=3, name="Shared")],
            "users_groups_association": [dict(user_id=37, groups_id=3)],
            "hosts": [dict(id=4, address="panel.invalid", port=8080, remark="origin")],
            "core_configs": [dict(id=1, name="test", config={})],
            "nodes": [dict(id=20, name="one", address="local.invalid", core_config_id=1)],
            "user_templates": [dict(id=8, name="starter", data_limit=5000, expire_duration=86400)],
        }
        self.file = Path(self.home.name) / "test.kvx"

    def dump(self):
        self.file.write_text(json.dumps(dict(format="kavian-import/1", other=[], tables=self.tables)))

    def tearDown(self):
        self.app.store.close()
        self.home.cleanup()

    def test_legacy_owner(self):
        self.dump()
        result = transfer(self.app, self.file, trust_owner=True, apply=True, accept=True)
        self.assertEqual(result["counts"]["hosts"], 1)
        with self.app.store.tx() as s:
            a = s.get(Admin, 1)
            self.assertTrue(a.owner and check(a.password, self.pw))
            self.assertEqual(s.get(User, 37).uid, self.uid)
            self.assertIsNone(s.scalar(select(Record).where(Record.kind == "nodes")))

    def test_explicit_nodes(self):
        self.dump()
        r = transfer(self.app, self.file, ["nodes", "cores"], apply=True, accept=True)
        with self.app.store.tx() as s:
            node = s.scalar(select(Record).where(Record.kind == "nodes"))
            self.assertFalse(node.data["enabled"])
            self.assertEqual(s.get(Record, node.data["core"]).name, "test")

    def test_duplicate_transaction(self):
        self.tables["users"].append(dict(self.tables["users"][0]))
        self.dump()
        with self.assertRaises(Exception):
            transfer(self.app, self.file, trust_owner=True, apply=True, accept=True)
        with self.app.store.tx() as s:
            self.assertFalse(s.scalar(select(Admin.id)))

    def test_archive_rejects_trigger(self):
        p = Path(self.home.name) / "bad.db"
        db = sqlite3.connect(p)
        db.executescript(
            "create table a (k int); create trigger trap after insert on a begin select 1; end;"
        )
        db.close()
        with self.assertRaisesRegex(ValueError, "Unsupported schema"):
            load(p)

    def test_json_duplicates(self):
        self.file.write_text('{"tables":{},"tables":{}}')
        with self.assertRaises(ValueError):
            load(self.file)

    def test_role_map_duplicate(self):
        self.file.write_text('{"2":["users"],"2":["admins"]}')
        with self.assertRaisesRegex(ValueError, "Duplicate key"):
            read_mapping(self.file)

    def test_continuity_requires_grants_and_ownership(self):
        self.tables["admin_roles"].append(dict(id=2, name="Support", is_owner=False, permissions={}))
        self.tables["admins"].append(dict(self.tables["admins"][0], id=8, username="Agent", role_id=2))
        self.tables["users"][0]["admin_id"] = 8
        self.dump()
        links = self.file.with_suffix(".list")
        links.write_text("sample https://old.invalid/legacy/longrandomsample")
        options = dict(
            trust_owner=True,
            links=links,
            profiles={"sample": ["vless://" + self.uid + "@example.invalid:443"]},
            require_continuity=True,
        )
        with self.assertRaisesRegex(ValueError, "Explicit grants"):
            transfer(self.app, self.file, **options)
        self.assertEqual(
            transfer(self.app, self.file, role_map={"2": ["users"]}, **options)["counts"]["admins"], 2
        )
        self.tables["users"][0]["admin_id"] = 1999
        self.dump()
        with self.assertRaisesRegex(ValueError, "Unresolved user ownership"):
            transfer(self.app, self.file, role_map={"2": ["users"]}, **options)

    def test_require_link_and_profiles(self):
        self.dump()
        options = dict(trust_owner=True, require_continuity=True)
        with self.assertRaises(ValueError):
            transfer(self.app, self.file, **options)
        links = self.file.with_suffix(".list")
        links.write_text("sample https://old.invalid/legacy/longrandomsample")
        profiles = {"sample": ["vless://" + self.uid + "@example.invalid:443"]}
        self.assertEqual(
            transfer(self.app, self.file, links=links, profiles=profiles, **options)["counts"][
                "link_aliases"
            ],
            1,
        )
