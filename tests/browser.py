"""Starts an isolated loopback test app. Nothing is written to a deployment directory."""

import datetime as dt
import ipaddress
import os
import secrets
import ssl
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import uvicorn
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from kavian.db import Admin
from kavian.main import create_app
from kavian.security import password


def tls(home):
    # Short-lived test-only authority for the loopback integration test.
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    now = dt.datetime.now(dt.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(minutes=1))
        .not_valid_after(now + dt.timedelta(hours=1))
        .add_extension(
            x509.SubjectAlternativeName(
                [x509.DNSName("localhost"), x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]
            ),
            False,
        )
        .sign(key, hashes.SHA256())
    )
    (home / "tls.pem").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    (home / "priv.pem").write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
        )
    )
    return dict(ssl_keyfile=str(home / "priv.pem"), ssl_certfile=str(home / "tls.pem"))


def run():
    with tempfile.TemporaryDirectory() as h:
        server = uvicorn.Server(
            uvicorn.Config(
                create_app(h, secure=False), host="127.0.0.1", port=0, log_level="error", access_log=False
            )
        )
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        try:
            for _ in range(400):
                if server.started:
                    break
                time.sleep(0.05)
            assert server.started
            pw = secrets.token_urlsafe(24)
            with server.config.app.state.store.tx() as s:
                s.add(Admin(name="TestOwner", owner=True, password=password(pw)))
            site = "http://127.0.0.1:" + str(server.servers[0].sockets[0].getsockname()[1])
            subprocess.run(
                ["node", "tests/browser.cjs"],
                check=True,
                env={**os.environ, "TEST_SITE": site, "TEST_PASSWORD": pw},
                timeout=300,
            )
        finally:
            server.should_exit = True
            thread.join(12)
        server = uvicorn.Server(
            uvicorn.Config(
                create_app(h, secure=True),
                host="127.0.0.1",
                port=0,
                log_level="error",
                access_log=False,
                **tls(Path(h)),
            )
        )
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        try:
            for _ in range(400):
                if server.started:
                    break
                time.sleep(0.05)
            assert server.started
            import httpx

            with httpx.Client(
                base_url="https://127.0.0.1:" + str(server.servers[0].sockets[0].getsockname()[1]),
                verify=ssl.create_default_context(cafile=str(Path(h) / "tls.pem")),
                trust_env=False,
            ) as c:
                r = c.post(
                    "/api/v1/login", headers={"X-Kavian": "1"}, json={"name": "TestOwner", "password": pw}
                )
                assert r.status_code == 200 and "secure" in r.headers["set-cookie"].lower()
                assert c.get("/api/v1/users").json()["total"] > 0
                print("PASS TLS verified on loopback and data retained after process lifecycle restart.")
        finally:
            server.should_exit = True
            thread.join(12)


if __name__ == "__main__":
    run()
