# Architecture and upgrade boundaries

## 2.0.0

- The HTTP application is a standalone FastAPI process under an unprivileged user. The browser serves local ES modules, fonts and SVG controls. The interface renders API responses and defaults to dark English. Capability checks are repeated on the server.
- SQLAlchemy manages a versioned schema. SQLite uses foreign key enforcement and WAL. PostgreSQL uses a bounded pool and a transaction advisory lock. The current design favors consistent writes on one small host. It serializes administration transactions. Avoid multiple web workers. Migrations advance `kv_schema` and stop on a newer schema.
- Dashboard traffic is aggregated from timestamped reports and entitlement state is computed from quota, usage, status and expiry. Resource samples have a five-second cache. Browser refresh pauses in hidden tabs. Current resource readings are derived from the runtime's operating-system view.
- The private CLI creates owners, imports offline data and restores snapshots. Encrypted application snapshots are data-only. The backup encryption key is separate. Background jobs use one maintenance slot in the service. They are in-process and are not resumed after a crash. Large backups can temporarily block writes. Use the native database tools for large installations.
- Docker Compose runs only the app and optional managed database and TLS terminator. The host manager handles new deployments, staged transitions and rollback. Updating is deliberately privileged and outside the dashboard process.
- The agent receives active entitlements and core data over authenticated HTTPS. It persists plans locally and submits resource measurements and usage deltas. Running a protocol-specific service remains an operator responsibility.

## Change from 1.2.1

The previous engine image, overlay, bridge script, external console routes, database schema and authentication flow have been removed. The server no longer starts another panel. Data uses independent tables and explicit conversion. Compatibility with old software exists only through a data reader and explicit alias mapping. A previous token is never treated as a Kavian administrative credential. Old hardware restrictions and reset schedules need review.

## Capacity

The dashboard, accounts, activity and inventory endpoints query the database as needed. User pagination is bounded at 200 items. Agent batches are bounded. The browser does not download the full account table. Search by substring and the history table can become expensive at large scale. Archive historical data according to a private retention policy. The importer targets files under 450 MB and the application snapshot encoder limits plaintext to 300 MB. Both need free RAM for encoded and decoded copies. The tests do not establish a maximum user or node count.
