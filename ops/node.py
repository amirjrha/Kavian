"""Unprivileged delta reporter and local plan consumer. No remote commands are executed."""

import json
import logging
import os
import time
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import psutil


def atomic(path, data):
    temp = path.with_suffix(".writing")
    with temp.open("w", encoding="utf-8") as f:
        json.dump(data, f)
        f.flush()
        os.fsync(f.fileno())
    temp.replace(path)


def cycle(c, home):
    plan = c.get("agent/plan").raise_for_status().json()
    after = plan.pop("next")
    while after:
        more = c.get("agent/plan", params={"after": after}).raise_for_status().json()
        plan["users"].extend(more["users"])
        after = more["next"]
    atomic(home / "plan.json", plan)
    pending = home / "pending.json"
    if not pending.exists():
        batch = home / "usage.json"
        processing = home / "inflight.json"
        if not processing.exists() and batch.exists():
            batch.rename(processing)
        usage = json.loads(processing.read_bytes()) if processing.exists() else []
        atomic(
            pending,
            dict(
                seq=plan["seq"] + 1,
                cpu=psutil.cpu_percent(0.25),
                ram=psutil.virtual_memory().percent,
                disk=psutil.disk_usage(str(home)).percent,
                usage=usage,
            ),
        )
    payload = json.loads(pending.read_bytes())
    response = c.post("agent/pulse", json=payload).raise_for_status().json()
    if response["ack"] != payload["seq"]:
        raise ValueError("Unexpected acknowledgement")
    (home / "inflight.json").unlink(missing_ok=True)
    pending.unlink()


def main():
    os.umask(0o077)
    home = Path(os.environ["NODE_HOME"])
    base = os.environ["KAVIAN_ORIGIN"].rstrip("/")
    if urlsplit(base).scheme != "https":
        raise SystemExit("HTTPS required")
    with httpx.Client(
        base_url=base + "/api/v1/",
        headers={"Authorization": "Bearer " + (home / "key").read_text().strip(), "X-Kavian": "1"},
        timeout=15,
        follow_redirects=False,
    ) as c:
        while True:
            try:
                cycle(c, home)
            except Exception as e:
                logging.warning("Heartbeat failed (%s). Preserving the current batch.", type(e).__name__)
            time.sleep(30)


if __name__ == "__main__":
    main()
