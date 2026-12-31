# Changelog

## [2.0.0](https://github.com/amirjrha/Kavian/releases/tag/v2.0.0) · 2026-12-31

- Replaced the previous container base and dashboard integration with an independent Python application and locally served browser modules.
- Introduced a separate SQLAlchemy schema for SQLite and PostgreSQL. Accounts, traffic events, roles, authentication secrets and service configurations use versioned native tables.
- Added Argon2id, TOTP, expiring scoped API keys, session management, ownership checks and auditing.
- Added a native account directory, bulk operations, quota reports, groups, hosts, cores, templates and an enrollment and metering contract for compatible nodes.
- Added encrypted application backups, selective offline migration and a staged upgrade path to reuse the existing TLS endpoint.
- Added an Ubuntu installation and release workflow, local integration tests and an OpenAPI reference.

**Breaking changes.** No database is upgraded in place. Node agents require explicit onboarding. A service adapter is necessary to enforce the node plan on an existing data plane. Legacy links need verified mappings. Read the [compatibility guide](docs/migration.md) before selecting any production migration date.
