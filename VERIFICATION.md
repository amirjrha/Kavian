# Verification record • 31 December 2026

**Release target** • Kavian Panel 2.0.0. All records used here were generated for testing. No production credentials, users or backup files were accessed.

## Published build

[Release v2.0.0](https://github.com/amirjrha/Kavian/releases/tag/v2.0.0) points to [1193706](https://github.com/amirjrha/Kavian/commit/11937063da26a77bc04915d00f46b26e2a849ecf). [GitHub Actions run 5](https://github.com/amirjrha/Kavian/actions/runs/52925307062) completed successfully on 31 December 2026.

| Job | Verified scope | Result |
| --- | --- | --- |
| [verify](https://github.com/amirjrha/Kavian/actions/runs/52925307062/job/163854890338) | Ubuntu 24.04, SQLite and PostgreSQL tests, browser and local TLS, fresh Docker deployment, restart, backup, update, rollback and dependency checks | Passed |
| [transition](https://github.com/amirjrha/Kavian/actions/runs/52925307062/job/163854890030) | Staged migration with PostgreSQL, generated accounts and a simulated legacy HTTP endpoint, including a port conflict and recovery | Passed |
| [release](https://github.com/amirjrha/Kavian/actions/runs/52925307062) | Published the source archive and checksum after both jobs succeeded | Passed |

The [published ZIP](https://github.com/amirjrha/Kavian/releases/download/v2.0.0/Kavian-Panel-2.0.0.zip) was downloaded anonymously. Its digest matched [SHA256SUMS](https://github.com/amirjrha/Kavian/releases/download/v2.0.0/SHA256SUMS). All 67 extracted files matched the tagged tree byte for byte. Later documentation changes on `main` are separate from that release.

```text
3510293a3dfe1e9556e55ecc299730cedac65867935ebc70af7746497265dcec  Kavian-Panel-2.0.0.zip
```

The transition check uses the layout of 1.2.1 and a local test service. It does not certify a production database, a live domain, a public TLS certificate or compatibility with a specific node provider.

## Executed locally

| Check | Result | Environment and scope |
| --- | --- | --- |
| Python suite, SQLite | 28 passed, 0 failed | Python 3.14.10 on Windows, 39.066 s |
| Python suite, PostgreSQL | 28 passed, 0 failed | Same suite with a separate PostgreSQL 17.12 server for database-backed API tests, 98.323 s |
| PostgreSQL import | Passed | A generated legacy-shaped PostgreSQL database was read in a read-only transaction, previewed, then imported into SQLite. Checked owner bcrypt verification, administrator ID, UUID, used bytes and quota. |
| Browser | Passed | Real loopback FastAPI service, Chrome and Playwright 1.62.1. Sign-in, edit, selection, search, navigation, dialog availability and logout. Dashboard checked in three languages at 320, 390, 768, 1024 and 1440 pixels. |
| TLS and restart | Passed locally | Restarted the application and verified a direct loopback TLS connection with a disposable trusted certificate, a Secure session cookie and prior data. |
| Dependencies | 30 pinned packages checked | pip-audit returned no known vulnerabilities for these versions at check time. Cache write warning on this Windows host did not prevent the report. |

The two suites run the same 28 test cases with different configurations. They are 56 executions of 28 distinct cases. Cases include malformed archives, duplicate transaction rollback, rejecting incomplete link coverage, legacy roles, TOTP replay rejection, session revocation, key scope restrictions, encrypted backup restoration and rejection of tampering. Browser coverage is not exhaustive for every option and error state.

In development, a directory symlink test encountered a Windows privilege restriction. The Windows test now substitutes the active path pointer and verifies the rollback orchestration. The Linux path exercises the filesystem switch. Docker invocations in those unit-level failure tests are simulated. The expected recovery call was also corrected to include restoration of an empty staging database. Both local suites then passed.

## Measured request timing

10,000 generated users in SQLite, FastAPI TestClient on Windows, one sequential client, 2 warm-ups and 50 measured requests per route. A five-second resource cache is enabled.

| Query | Median | p95 |
| --- | ---: | ---: |
| Users page 100, page size 25 | 34.88 ms | 57.77 ms |
| Name search, page size 25 | 42.66 ms | 60.92 ms |
| Overview, 30 days | 54.06 ms | 99.25 ms |

These numbers include the local test client and scheduling overhead. They do not measure simultaneous customer traffic, off-site latency, production capacity or peak memory. Run [the benchmark](tests/load.py) on your target class of machine.

## Runner history

[The first Ubuntu job](https://github.com/amirjrha/Kavian/actions/runs/52791874654/job/163460218952) reached the load measurements after the application, browser and loopback TLS checks. It stopped before container installation. The host command wrapper passed stdout twice during the Docker prerequisites check. This was reproduced, fixed and covered by a regression test. The upgrade command also accepts the documented profile map. Additional tests now check its options, duplicate mapping keys and grants required for a same-host cutover.

[The second run](https://github.com/amirjrha/Kavian/actions/runs/52841466057) passed both Ubuntu jobs, including Docker installation, update and rollback. In [the next run](https://github.com/amirjrha/Kavian/actions/runs/52923740872) the transition job passed again but the fresh install stopped at the local port check. The previous error did not specify which port failed. Managed PostgreSQL now selects a free loopback port, persists it across restarts and avoids the two panel ports. The transition job holds the first candidate open while installing and checks that an alternative was recorded. Port errors now name the port.

The [workflow history](https://github.com/amirjrha/Kavian/actions) is authoritative for the result on each commit. The separate transition job uses a real PostgreSQL database, generated accounts and the 1.2.1 directory format. A local health responder stands in for the previous HTTP service. It exercises missing account mappings after the preview, recovery, cutover, password preservation, role restrictions, subscription content and return to the previous endpoint. This is a compatibility fixture. The actual old production image is not run.

## Boundaries

Docker Engine was unavailable on the Windows development host. See the [Ubuntu workflow](.github/workflows/release.yml) and its actual GitHub run result separately. A configured job alone is not evidence that it passed. The workflow tests a fresh hosted Ubuntu runner, managed PostgreSQL, installation, service restart and same-source update and rollback. It does not contain any customer secrets.

A full live transition from 1.2.1, real TimescaleDB extension data, third-party proxy binaries, the public certificate issuer, recovery after a power outage, every possible input schema and production load remain outside these local results. Keep v1 and its independent backup available until the complete operational rehearsal succeeds.

## خلاصهٔ فارسی

۲۸ آزمون مشترک روی هر دو موتور دیتابیس اجرا شدند و در اجرای آخر هر دو مجموعه موفق بودند. انتقال نمونه، ورود، بررسی دسترسی‌ها، تغییر کاربر، تأیید دومرحله‌ای، بازیابی، کنترل خطا و تغییر زبان نیز بررسی شد. گواهی تست روی اتصال محلی بود. انتقال سرور واقعی، صدور گواهی دامنه، اتصال نودهای واقعی و سازگاری همهٔ لینک‌های قبلی تضمین نشده است. پیش از جابه‌جایی، نتیجهٔ روند Ubuntu و مراحل بازگشت را جداگانه بررسی کنید.
