"""Local request timing, single client, generated rows. No external load generation."""

import secrets
import statistics
import tempfile
import time
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import insert

from kavian.db import Admin, User
from kavian.main import create_app
from kavian.security import password


def run():
    with tempfile.TemporaryDirectory() as h:
        app = create_app(h, secure=False)
        with TestClient(app, headers={"X-Kavian": "1"}) as c:
            pw = secrets.token_urlsafe(24)
            with app.state.store.tx() as s:
                s.add(Admin(name="Test", owner=True, password=password(pw)))
                s.flush()
                for b in range(10):
                    rows = [
                        dict(
                            name=f"bench_{i:05d}",
                            uid=str(uuid.uuid4()),
                            token=secrets.token_urlsafe(),
                            state="active",
                            groups=[],
                            owner_id=1,
                        )
                        for i in range(1000 * b, 1000 * (b + 1))
                    ]
                    s.execute(insert(User), rows)
            assert c.post("/api/v1/login", json=dict(name="Test", password=pw)).status_code == 200
            for path in ["users?page=100&size=25", "users?q=bench_09&size=25", "overview?days=30"]:
                times = []
                for i in range(52):
                    t = time.perf_counter()
                    response = c.get("/api/v1/" + path)
                    elapsed = (time.perf_counter() - t) * 1000
                    assert response.status_code == 200
                    if i >= 2:
                        times.append(elapsed)
                print(path, "n=50 median=%.2f ms p95=%.2f ms" % (statistics.median(times), sorted(times)[47]))


if __name__ == "__main__":
    run()
