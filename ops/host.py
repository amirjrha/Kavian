#!/usr/bin/env python3
"""Kavian host manager. Run on the Docker host. Never expose a Docker socket to the app."""

import argparse
import contextlib
import errno
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path("/opt/kavian-v2")
LIVE = ROOT / "current"
DATA = Path("/var/lib/kavian-v2")
OLD = Path("/opt/kavian")
CMD = Path("/usr/local/bin/kavian")
REPO = "https://github.com/amirjrha/Kavian.git"


def must(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def run(*args, read=False, **kw):
    if read:
        kw["stdout"] = subprocess.PIPE
    r = subprocess.run(list(map(str, args)), check=True, text=True, **kw)
    return r.stdout.strip() if read else ""


def docker(*args, **kw):
    return run("docker", *args, **kw)


def cc(*args, root=LIVE, **kw):
    env = {**os.environ, "KAVIAN_DB_PORT": str(settings().get("db_port", 55442))}
    return docker("compose", "--project-name", "kavian2", "-f", root / "compose.yaml", *args, env=env, **kw)


def write(path, msg):
    tmp = path.with_name(path.name + ".part")
    with tmp.open("w", encoding="utf-8") as f:
        f.write(msg)
        f.flush()
        os.fsync(f.fileno())
    tmp.chmod(0o600)
    tmp.replace(path)


def stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(3)


def settings():
    return json.loads((ROOT / "host.json").read_text())


def change_link(target):
    key = ROOT / (".current-" + secrets.token_hex(4))
    key.symlink_to(target, target_is_directory=True)
    key.replace(LIVE)


def image(root):
    return "kavian-panel:" + root.resolve().name


def dist(source):
    for folder in ("kavian", "ops", "web"):
        must(
            not (source / folder).is_symlink()
            and not any(p.is_symlink() for p in (source / folder).rglob("*")),
            "Unexpected source links",
        )
    meta = json.loads((source / "release.json").read_text())
    must(re.fullmatch(r"\d+\.\d+\.\d+", meta["version"]), "Invalid version")
    path = ROOT / "releases" / (meta["version"] + "-" + stamp())
    path.mkdir(parents=True)
    for f in [
        "Dockerfile",
        ".dockerignore",
        "requirements.txt",
        "compose.yaml",
        "NOTICE.md",
        "LICENSE",
        "release.json",
    ]:
        shutil.copyfile(source / f, path / f)
    for d in ["kavian", "ops", "web"]:
        shutil.copytree(
            source / d,
            path / d,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".env*", "*.key", "*.pem"),
        )
    docker("build", "--pull", "-t", image(path), path)
    return path


def port_available(port):
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", port))
        except OSError as exc:
            if exc.errno == errno.EADDRINUSE:
                return False
            raise RuntimeError(f"Unable to check local TCP port {port} (errno {exc.errno})") from None
    return True


def check_port(port):
    must(port_available(port), f"TCP port {port} is already in use. Choose a free port.")


def choose_db_port(exclude):
    # Stay below Ubuntu's usual ephemeral range and never reuse a panel endpoint.
    for port in range(15442, 15474):
        if port not in exclude and port_available(port):
            return port
    raise RuntimeError("No free local database port in 15442-15473")


def prerequisites(install=False):
    must(sys.platform == "linux" and os.geteuid() == 0, "Use sudo on a Linux host")
    must(not os.getenv("DOCKER_CONTEXT") and not os.getenv("DOCKER_HOST"), "Use a local Docker Engine")
    if install and not shutil.which("git"):
        run("apt-get", "update")
        run("apt-get", "install", "-y", "--no-remove", "git", "ca-certificates")
    if install and not shutil.which("docker"):
        must("ID=ubuntu" in Path("/etc/os-release").read_text(), "Install Docker with Compose first")
        run("apt-get", "update")
        run(
            "apt-get",
            "install",
            "-y",
            "--no-remove",
            "docker.io",
            "docker-compose-v2",
            "docker-buildx",
            "git",
            "ca-certificates",
        )
        run("systemctl", "enable", "--now", "docker")
    must(docker("context", "show", read=True) == "default", "Use the default local context")
    docker("info", stdout=subprocess.DEVNULL)
    docker("compose", "version", stdout=subprocess.DEVNULL)


def ping(port, timeout=60, public=None, version=None):
    until = time.monotonic() + timeout
    base = "https://" + public if public else f"http://127.0.0.1:{port}"
    while time.monotonic() < until:
        try:
            with urllib.request.urlopen(base + "/ready", timeout=4) as res:
                result = json.load(res)
                must(result.get("ready") and (not version or result["version"] == version), "Not ready")
            with urllib.request.urlopen(base + "/dashboard/", timeout=4) as res:
                must(b"/assets/app.mjs" in res.read(), "Dashboard verification failed")
            return
        except Exception:
            time.sleep(1)
    raise RuntimeError("Readiness failed for " + base)


def trial(path):
    name = "kav-check-" + secrets.token_hex(5)
    docker(
        "run",
        "--rm",
        "--network=none",
        "--read-only",
        "--tmpfs",
        "/state:uid=10001,gid=10001,mode=700",
        "--tmpfs",
        "/tmp",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges:true",
        "--name",
        name,
        image(path),
        "python",
        "-c",
        """from kavian.main import app
from fastapi.testclient import TestClient
with TestClient(app) as c:
 assert c.get('/ready').status_code==200
 assert c.get('/dashboard/').status_code==200
 assert c.get('/api/v1/users').status_code==401""",
    )


def use(path):
    change_link(path)
    write(ROOT / ".env", "KAVIAN_IMAGE=" + image(path) + "\n")
    os.environ["KAVIAN_IMAGE"] = image(path)


def cli(*args, read=False):
    return cc(
        "run",
        "--no-deps",
        "--rm",
        *(["-T"] if read or not sys.stdin.isatty() else []),
        "app",
        "python",
        "-m",
        "kavian.cli",
        *args,
        read=read,
    )


def start(h):
    if h.get("postgres"):
        cc("--profile", "postgres", "up", "-d", "--wait", "database")
    cc("up", "-d", "--no-build", "app")
    ping(h["port"], version=json.loads((LIVE / "release.json").read_text())["version"])
    if h.get("domain") and not h.get("legacy"):
        cc("--profile", "https", "up", "-d", "https")
        ping(h["port"], 120, h["domain"])


def stop(h):
    if h.get("domain") and not h.get("legacy"):
        cc("--profile", "https", "stop", "https")
    cc("stop", "app")


def envfile(h):
    msg = f"KAVIAN_PORT={h['port']}\nKAVIAN_SECURE={int(bool(h.get('domain') or h.get('tls')))}\n"
    if h["postgres"]:
        pw = (ROOT / "database.env").read_text().split("POSTGRES_PASSWORD=")[1].splitlines()[0]
        port = h.get("db_port", 55442)
        msg += f"DATABASE_URL=postgresql+psycopg://kavian:{pw}@127.0.0.1:{port}/kavian\n"
    write(ROOT / "panel.env", msg)
    write(ROOT / "host.json", json.dumps(h))


def domain(value):
    must(
        not value
        or (
            len(value) <= 253
            and len(value.split(".")) > 1
            and all(re.fullmatch("[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", p) for p in value.split("."))
            and not value.split(".")[-1].isdigit()
        ),
        "Provide a DNS name only",
    )
    return value


def install(args):
    legacy = OLD / "state.json"
    must(
        not ROOT.exists() and not DATA.exists() and not ROOT.is_symlink() and not DATA.is_symlink(),
        "Existing installation or staged files. Refusing to overwrite",
    )
    if legacy.exists():
        must(args.alongside, "v1 detected. Read the upgrade guide and use install --alongside")
    must(not CMD.exists() and not CMD.is_symlink(), "Existing kavian command. Review it before proceeding")
    public = domain(args.domain.lower())
    if args.alongside:
        must(legacy.is_file() and not public, "Keep the original TLS service while staging")
    if args.postgres:
        must(not Path("/var/lib/kavian-v2-pg").exists(), "Existing PG data directory")
        excluded = {args.port}
        if args.alongside:
            excluded.add(int(json.loads(legacy.read_text())["port"]))
    if public:
        check_port(80)
        check_port(443)
    must(1024 <= args.port <= 65535, "Invalid internal port")
    check_port(args.port)
    if args.postgres:
        # Fail before touching installation paths if every candidate is busy.
        db_port = choose_db_port(excluded)
    ROOT.mkdir(mode=0o700, parents=True)
    try:
        new = dist(Path(__file__).resolve().parents[1])
        trial(new)
        if args.postgres and not port_available(db_port):
            db_port = choose_db_port(excluded)
    except BaseException:
        ROOT.rename(ROOT.with_name("kavian-build-failed-" + stamp()))
        raise
    use(new)
    DATA.mkdir(mode=0o700)
    os.chown(DATA, 10001, 10001)
    h = dict(
        postgres=args.postgres,
        db_port=db_port if args.postgres else 15442,
        port=args.port,
        domain=public,
        tls=args.proxy,
        legacy=False,
        alongside=args.alongside,
    )
    pw = secrets.token_urlsafe(34)
    write(ROOT / "database.env", "POSTGRES_DB=kavian\nPOSTGRES_USER=kavian\nPOSTGRES_PASSWORD=" + pw + "\n")
    envfile(h)
    write(
        ROOT / "Caddyfile",
        "{\n admin off\n}\n"
        + (public or "localhost")
        + " {\n header -Server\n reverse_proxy 127.0.0.1:"
        + str(args.port)
        + "\n}\n",
    )
    CMD.parent.mkdir(parents=True, exist_ok=True)
    CMD.symlink_to(LIVE / "ops/host.py")
    (new / "ops/host.py").chmod(0o755)
    start(h)
    print(
        "Kavian ready on",
        ("https://" + public if public else "http://127.0.0.1:" + str(args.port)) + "/dashboard/",
    )
    if args.alongside:
        print("Staging only. Preview the old data before switching endpoints.")
    else:
        print("Create an owner with sudo kavian admin create YOUR_NAME")


def backup():
    name = cli("backup", read=True).splitlines()[-1]
    must(
        re.fullmatch(r"\d+-[0-9a-f]{10}\.kvb", name) and (DATA / "backups" / name).is_file(),
        "Snapshot failed",
    )
    print("Snapshot", name)
    return name


def install_source(src=None):
    if src:
        return dist(Path(src).resolve())
    with urllib.request.urlopen(
        "https://api.github.com/repos/amirjrha/Kavian/releases/latest", timeout=15
    ) as result:
        tag = json.load(result)["tag_name"]
    must(re.fullmatch(r"v\d+\.\d+\.\d+", tag), "Unrecognized release")
    current = json.loads((LIVE / "release.json").read_text())["version"]
    if tuple(map(int, tag[1:].split("."))) <= tuple(map(int, current.split("."))):
        print("Already current")
        return
    with tempfile.TemporaryDirectory() as folder:
        run("git", "clone", "--depth", "1", "--branch", tag, REPO, folder)
        must(
            json.loads((Path(folder) / "release.json").read_text())["version"] == tag[1:],
            "Version mismatch",
        )
        return dist(Path(folder))


def update(h, src=None):
    new = install_source(src)
    if not new:
        return
    (new / "ops/host.py").chmod(0o755)
    trial(new)
    last = LIVE.resolve()
    cc("stop", "app")
    try:
        snap = backup()
        write(ROOT / "previous.json", json.dumps({"path": str(last), "backup": snap}))
        use(new)
        start(h)
    except BaseException:
        cc("stop", "app")
        use(last)
        if "snap" in locals():
            cli("restore", snap, "--confirm", "--allow-empty")
        start(h)
        raise


def old_paths():
    return (OLD / "state.json", OLD / "panel.env", OLD / "data")


def legacy_dump():
    state, env, data = old_paths()
    must(all(p.exists() and not p.is_symlink() for p in old_paths()), "Cannot identify old installation")
    old = json.loads(state.read_text())
    must(str(old.get("version")) == "5.6.0", "Expected the 5.6.0 schema")
    home = ROOT / "legacy" / stamp()
    home.mkdir(parents=True, mode=0o700)
    shutil.copytree(OLD, home / "files", symlinks=True)
    kv = next(
        (
            x.split("=", 1)[1]
            for x in env.read_text().splitlines()
            if x.startswith("SQLALCHEMY_DATABASE_URL=")
        ),
        "",
    )
    if kv.startswith("sqlite"):
        db = data / "db.sqlite3"
        must(db.is_file() and not db.is_symlink(), "Expected a standalone SQLite backup")
        import sqlite3

        out = home / "legacy.sqlite3"
        with (
            contextlib.closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)) as a,
            contextlib.closing(sqlite3.connect(out)) as b,
        ):
            a.backup(b)
        return out
    must(
        kv.startswith("postgresql") and shutil.which("pg_dump"),
        "Install matching pg_dump and verify PostgreSQL first",
    )
    from urllib.parse import unquote

    u = urlsplit(kv)
    must(
        not u.query and u.hostname in ("127.0.0.1", "localhost", "::1") and u.path.strip("/"),
        "Use a verified local PostgreSQL endpoint",
    )
    run(
        "pg_dump",
        "--no-password",
        "--format=custom",
        "--file",
        home / "full.dump",
        env={
            **os.environ,
            "PGHOST": u.hostname,
            "PGPORT": str(u.port or 5432),
            "PGUSER": unquote(u.username or ""),
            "PGPASSWORD": unquote(u.password or ""),
            "PGDATABASE": unquote(u.path[1:]),
        },
    )
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        secret = Path(temp) / "old.env"
        shutil.copyfile(env, secret)
        os.chown(secret, 10001, 10001)
        os.chmod(secret, 0o400)
        target = "legacy-" + stamp() + ".kvx"
        docker(
            "run",
            "--rm",
            "--cap-drop=ALL",
            "--network=host",
            "--security-opt=no-new-privileges:true",
            "-v",
            f"{secret}:/input.env:ro",
            "-v",
            f"{DATA}:/state",
            image(LIVE),
            "python",
            "-m",
            "kavian.cli",
            "pg-export",
            "/input.env",
            "/state/" + target,
        )
        shutil.move(DATA / target, home / "legacy.kvx")
    return home / "legacy.kvx"


def legacy_switch(h, args):
    must(h["alongside"] and not h.get("legacy"), "Use an empty side-by-side installation")
    must(args.confirm, "Review a private preview and backups before --confirm")
    old = json.loads((OLD / "state.json").read_text())
    must(old.get("port") and old.get("version") == "5.6.0", "Unrecognized v1 state")
    must(
        docker("inspect", "--format", "{{.State.Running}}", "kavian-panel", read=True) == "true",
        "v1 is not running",
    )
    must(
        docker(
            "inspect",
            "--format",
            '{{index .Config.Labels "dev.amirjrh.kavian"}}',
            "kavian-panel",
            read=True,
        )
        == "1",
        "Unexpected v1 container",
    )
    preview = ROOT / "preview.json"
    must(preview.exists(), "First run kavian prepare-v1 and review the report")
    must(time.time() - preview.stat().st_mtime < 86400, "Repeat the preview before cutover")
    extra = []
    for opt in ["links", "roles", "prefix", "profiles"]:
        value = getattr(args, opt)
        if value:
            extra.extend(["--" + opt, value])
    prior = dict(h)
    file = json.loads(preview.read_text())["snapshot"]
    must(re.fullmatch("preview-[a-zA-Z0-9.-]+", file), "Invalid preview")
    cli(
        "migrate",
        "/state/" + file,
        "--categories",
        args.categories,
        "--require-continuity",
        "--trust-owner",
        *extra,
    )
    ping(h["port"])
    cc("stop", "app")
    stopped = False
    try:
        before = backup()
        docker("stop", "-t", "60", "kavian-panel")
        stopped = True
        db = legacy_dump()
        tmp = DATA / ("cutover-" + stamp() + db.suffix)
        shutil.copyfile(db, tmp)
        tmp.chmod(0o600)
        os.chown(tmp, 10001, 10001)
        try:
            cli(
                "migrate",
                "/state/" + tmp.name,
                "--categories",
                args.categories,
                "--apply",
                "--require-continuity",
                "--accept-report",
                "--trust-owner",
                *extra,
            )
            must("owner=True" in cli("doctor", read=True), "No accessible owner. Rollback")
        finally:
            tmp.unlink(missing_ok=True)
        start(prior)
        cc("stop", "app")
        write(
            ROOT / "legacy.json",
            json.dumps({"settings": prior, "snapshot": before, "backup": str(db.parent)}),
        )
        h.update(
            port=int(old["port"]),
            domain=domain(old.get("domain", "")),
            legacy=True,
            tls=bool(old.get("domain") or h.get("tls")),
        )
        envfile(h)
        start(h)
        if h["domain"]:
            ping(h["port"], 60, h["domain"])
    except BaseException:
        cc("stop", "app")
        envfile(prior)
        if stopped:
            docker("start", "kavian-panel")
        if "before" in locals():
            cli("restore", before, "--confirm", "--allow-empty")
        start(prior)
        raise


def rollback(h, legacy):
    if legacy:
        must(h.get("legacy"), "No v1 cutover recorded")
        backup()
        cc("stop", "app")
        try:
            docker("start", "kavian-panel")
            for _ in range(90):
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{h['port']}/health", timeout=3) as res:
                        if res.status == 200:
                            break
                except OSError:
                    pass
                time.sleep(1)
            else:
                raise RuntimeError("Old service not ready")
        except Exception:
            docker("stop", "kavian-panel")
            start(h)
            raise
        write(ROOT / "v1-active", "Do not run two panels on the same origin.")
        print("v1 is serving. v2 data retained. Reconcile intervening writes before any further cutover.")
        return
    prev = json.loads((ROOT / "previous.json").read_text())
    target = Path(prev["path"])
    must(target.is_dir() and target.resolve().parent == ROOT / "releases", "Invalid previous release")
    current = LIVE.resolve()
    cc("stop", "app")
    try:
        rescue = backup()
        use(target)
        cli("restore", prev["backup"], "--confirm", "--allow-empty")
        start(h)
    except Exception:
        use(current)
        if "rescue" in locals():
            cli("restore", rescue, "--confirm", "--allow-empty")
        start(h)
        raise


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(prog="kavian")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("install")
    p.add_argument("--domain", default="")
    p.add_argument("--proxy", action="store_true")
    p.add_argument("--postgres", action="store_true")
    p.add_argument("--port", default=8292, type=int)
    p.add_argument("--alongside", action="store_true")
    for cmd in ["start", "stop", "restart", "status", "logs", "backup", "doctor", "prepare-v1"]:
        sub.add_parser(cmd)
    for cmd in ["migrate", "admin", "pg-export", "restore"]:
        sub.add_parser(cmd).add_argument("args", nargs=argparse.REMAINDER)
    sub.add_parser("update").add_argument("--source")
    p = sub.add_parser("upgrade-v1")
    p.add_argument("--confirm", action="store_true")
    p.add_argument("--categories", default="admins,groups,users,templates,hosts,settings")
    for name in ("roles", "links", "prefix", "profiles"):
        p.add_argument("--" + name)
    p = sub.add_parser("rollback")
    p.add_argument("--v1", action="store_true")
    p.add_argument("--confirm", action="store_true", required=True)
    args = parser.parse_args()
    prerequisites(args.cmd == "install")
    import fcntl

    with Path("/run/kavian-v2.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.cmd == "install":
            return install(args)
        h = settings()
        os.environ["KAVIAN_IMAGE"] = image(LIVE)
        must(
            not (ROOT / "v1-active").exists() or args.cmd in ("logs", "status", "backup"),
            "v1 is active. Review the saved data first.",
        )
        if args.cmd == "doctor":
            ping(h["port"])
            cli("doctor")
        elif args.cmd == "status":
            cc("--profile", "*", "ps")
        elif args.cmd == "logs":
            cc("logs", "--tail", "100", "app")
        elif args.cmd == "backup":
            backup()
        elif args.cmd in ("migrate", "admin", "pg-export", "restore"):
            write_op = args.cmd in ("restore", "admin") or (
                args.cmd == "migrate" and "--apply" in args.args
            )
            if write_op:
                cc("stop", "app")
            try:
                cli(args.cmd, *args.args)
            finally:
                if write_op:
                    start(h)
        elif args.cmd == "start":
            start(h)
        elif args.cmd == "stop":
            stop(h)
        elif args.cmd == "restart":
            stop(h)
            start(h)
        elif args.cmd == "update":
            update(h, args.source)
        elif args.cmd == "prepare-v1":
            must(h["alongside"] and not h.get("legacy"), "Not a side-by-side stage")
            db = legacy_dump()
            target = DATA / ("preview-" + stamp() + db.suffix)
            shutil.copyfile(db, target)
            target.chmod(0o600)
            os.chown(target, 10001, 10001)
            print("Private preview file: /state/" + target.name, flush=True)
            cli("migrate", "/state/" + target.name, "--trust-owner")
            write(ROOT / "preview.json", json.dumps({"snapshot": target.name}))
        elif args.cmd == "upgrade-v1":
            legacy_switch(h, args)
        elif args.cmd == "rollback":
            rollback(h, args.v1)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        # Include only a location in this module. CLI arguments may include private paths.
        frame = e.__traceback__
        while frame.tb_next and frame.tb_next.tb_frame.f_code.co_filename == __file__:
            frame = frame.tb_next
        why = str(e) if isinstance(e, RuntimeError) else type(e).__name__
        print(f"STOP: {why} (host.py line {frame.tb_lineno})", file=sys.stderr)
        sys.exit(1)
