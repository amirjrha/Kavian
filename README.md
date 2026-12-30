<h1 align="center"><img src="docs/kavian.svg" alt="Kavian Panel • AmirJRH" width="100%"></h1>

<p align="center"><strong>English</strong> · <a href="README.fa.md">فارسی</a></p>
<p align="center"><b>Independent user, access and network administration for a self-hosted Linux server.</b></p>
<p align="center"><a href="#install-on-a-new-server">Install</a> · <a href="docs/upgrade.md">Upgrade</a> · <a href="docs/migration.md">Import</a> · <a href="docs/api.md">API</a> · <a href="VERIFICATION.md">Test evidence</a> · <a href="SECURITY.md">Security</a></p>

[![Traffic, capacity and account status in Kavian](docs/overview.png)](docs/overview.png)

**2.0.0** · Python / FastAPI · SQLite or PostgreSQL · English, فارسی and Русский · AGPL-3.0-only

Kavian runs its own dashboard, API, database and authentication service. The application starts with an empty database. The screenshots show an isolated installation populated by the browser test. The marks and typefaces ship locally.

> [!IMPORTANT]
> Rehearse on an isolated host before replacing an active panel. Read the [compatibility limits](docs/migration.md) and [verification report](VERIFICATION.md). Version 2 uses a different node protocol. Keeping the same domain alone cannot preserve subscriptions.

## Features

| Area | Available operations |
| --- | --- |
| Accounts | Server-side pagination, search, quotas, expiry, status, ownership, bulk actions, account templates, subscription rotation |
| Network | Manage groups, inbound tags, host link templates and core JSON. Register a reporting agent and inspect resource readings and per-user usage. |
| Reports | Time series over 24 hours, 7, 30 or 90 days. The recent activity metric counts accounts with traffic reports in the last two minutes. |
| Access | Owner, operator and custom role permissions, TOTP, API keys with scopes, active sessions, revocation and an audit log |
| Operations | Encrypted snapshots, asynchronous backup and restore, quota notifications, release lookup, command-line updates and rollback |
| Transfer | Read-only data export, selective preview, explicit exclusions, automatic pre-import backup, transactional import |

Generating a link does not deploy a proxy service. Connect a compatible data plane using the [agent contract](docs/api.md). Generated links require an enabled host template or explicit service links on a user. Update and migration commands run on the host. The web service has no Docker administration socket.

| User administration | Host inventory |
| --- | --- |
| [![User list](docs/accounts.png)](docs/accounts.png) | [![Hosts](docs/hosts.png)](docs/hosts.png) |

[Persian dashboard](docs/persian.png) · [Russian phone layout](docs/mobile.png)

## Install on a new server

Use a dedicated Ubuntu 24.04 host. Start in the extracted `Kavian` directory containing `release.json`. Inspect the sources first. Set the DNS A record and any AAAA record to the host before enabling public HTTPS. Allow TCP 80/443 to the reverse proxy. Keep PostgreSQL and the application loopback ports private. Replace the example hostname.

```sh
sudo python3 ops/host.py install --postgres --domain panel.example.com
sudo kavian admin create YOUR_USERNAME
sudo kavian doctor
```

Open `https://panel.example.com/dashboard/`. Choose a unique password in the terminal, then enable two-factor authentication in **My account**. Use **Ctrl+K** for search. The default language and theme are English and dark.

For a new SQLite installation omit `--postgres`. For private testing without DNS, omit `--domain` and use an SSH local forward to `127.0.0.1:8292`. Existing installations must use the [upgrade procedure](docs/upgrade.md). Do not initialize a new owner on a destination intended to preserve an existing owner.

The installer checks Docker Engine, the local context and Compose, builds a non-root Python image, verifies its readiness in an isolated container and creates the `kavian` command. It can install Ubuntu's Docker packages on a clean server. Existing installations of Docker need the Compose v2 plugin and Buildx.

## Administration

| Command | Purpose |
| --- | --- |
| `sudo kavian status` | List the deployment containers |
| `sudo kavian start`, `stop`, `restart` | Control the application and its managed proxy |
| `sudo kavian logs` | Inspect recent service logs privately |
| `sudo kavian doctor` | Verify the dashboard, application, database and owner state |
| `sudo kavian admin list` | Inspect local administrators |
| `sudo kavian admin password NAME` | Set a password and invalidate sessions and keys |
| `sudo kavian backup` | Create a private encrypted snapshot |
| `sudo kavian restore FILE.kvb --confirm` | Replace the app data using a snapshot already inside the backup directory |
| `sudo kavian migrate /state/source.kvx` | Preview an offline import |
| `sudo kavian update` | Check the official public release tag and update if newer |
| `sudo kavian rollback --confirm` | Restore the previous application and its pre-update database snapshot |

Review the [installation notes](docs/install.md), [architecture](docs/architecture.md), [release changes](CHANGELOG.md), [security guidance](SECURITY.md) and [test instructions](CONTRIBUTING.md). Use the [API guide](docs/api.md) or inspect the [OpenAPI document](docs/openapi.json).

## License

Kavian Panel by **AmirJRH** is distributed under [GNU AGPL version 3 only](LICENSE). See [third-party notices](NOTICE.md). Preserve source availability when you deploy a modified version.
