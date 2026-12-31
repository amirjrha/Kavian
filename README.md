<p align="center"><img src="docs/kavian.svg" alt="Kavian Panel · AmirJRH" width="100%"></p>

<p align="center"><strong>English</strong> &nbsp;·&nbsp; <a href="README.fa.md">فارسی</a> &nbsp;·&nbsp; <a href="README.ru.md">Русский</a></p>
<p align="center"><strong>Manage accounts, subscriptions, nodes and traffic on your own server.</strong></p>
<p align="center">
  <a href="https://github.com/amirjrha/Kavian/releases/download/v2.0.0/Kavian-Panel-2.0.0.zip"><strong>Download v2.0.0 ZIP</strong></a> &nbsp; · &nbsp;
  <a href="https://github.com/amirjrha/Kavian/releases/tag/v2.0.0">Release notes</a> &nbsp; · &nbsp;
  <a href="VERIFICATION.md">Test results</a> &nbsp; · &nbsp;
  <a href="LICENSE">AGPL-3.0</a>
</p>
<p align="center"><a href="https://github.com/amirjrha/Kavian/actions/workflows/release.yml"><img alt="Kavian CI · main" src="https://github.com/amirjrha/Kavian/actions/workflows/release.yml/badge.svg?branch=main"></a></p>

| Start here | First step |
| :--- | :--- |
| **New Ubuntu 24.04 server** | [Download and verify the release](#download-and-verify) before [creating the first owner](#new-installation). |
| **Kavian 1.2.1 on this server** | [Stage the upgrade](docs/upgrade.md) on a separate port. Keep the existing owner, domain and TLS endpoint. |
| **Move an existing database** | [Preview an offline import](docs/migration.md) and review all exclusions before moving traffic. |

[![Kavian in dark mode with traffic history, account status and server resources](docs/overview.png)](docs/overview.png)

Kavian runs its own FastAPI service, dashboard and authentication system. Choose SQLite or PostgreSQL. The interface starts in English with a dark theme. Persian includes a right-to-left layout. Both themes and all three languages are available on mobile and desktop. The screenshots use generated accounts from a browser test.

## What you can manage

| Area | Operations |
| --- | --- |
| Accounts | Search, filter and edit users, apply templates, assign groups, set quotas and expiry dates, rotate links and run bulk actions. |
| Infrastructure | Manage hosts, inbound tags, core settings and enrolled nodes. Review traffic history and recent activity. |
| Access | Assign roles, restrict API keys, enroll in two-factor authentication, revoke sessions and review the audit log. |
| Operations | Create an encrypted snapshot, restore data, preview an import and manage releases from the server. |

| [User directory](docs/accounts.png) | [Host inventory](docs/hosts.png) |
| :---: | :---: |
| [![User status, quotas and expiry dates](docs/accounts.png)](docs/accounts.png) | [![Host names, addresses and service state](docs/hosts.png)](docs/hosts.png) |

[Persian dashboard](docs/persian.png)  ·  [Russian mobile view](docs/mobile.png)  ·  [Architecture](docs/architecture.md)  ·  [API and node integration](docs/api.md)  ·  [OpenAPI](docs/openapi.json)

> [!IMPORTANT]
> Serving traffic requires a compatible service on each node. The [included agent](ops/node.py) stores the plan and reports usage. Your service must apply that plan. To deliver a subscription, configure an enabled host template or explicit service links for the user.

## Download and verify

Use a fresh directory on Ubuntu 24.04 with `curl`, `unzip` and Python 3 installed. The commands below download the [published release](https://github.com/amirjrha/Kavian/releases/tag/v2.0.0) and check its SHA-256 digest before extraction.

```sh
mkdir -m 700 "$HOME/kavian-2.0.0" &&
cd "$HOME/kavian-2.0.0" &&
base=https://github.com/amirjrha/Kavian/releases/download/v2.0.0 &&
curl -fsSL "$base/Kavian-Panel-2.0.0.zip" -o Kavian-Panel-2.0.0.zip &&
curl -fsSL "$base/SHA256SUMS" -o SHA256SUMS &&
sha256sum --check SHA256SUMS &&
unzip -q Kavian-Panel-2.0.0.zip &&
cd Kavian
```

Continue only after `Kavian-Panel-2.0.0.zip: OK` and a successful extraction. Inspect the sources in `$HOME/kavian-2.0.0/Kavian`. If a step fails, stop and [check the installation notes](SUPPORT.md).

## New installation

For a fresh deployment with PostgreSQL and automatic HTTPS, point your hostname at the server, check both A and AAAA records and make TCP ports 80 and 443 available. Replace `panel.example.com` and `YOUR_USERNAME` below. Run the commands from the extracted directory.

```sh
sudo python3 ops/host.py install --postgres --domain panel.example.com &&
sudo kavian admin create YOUR_USERNAME &&
sudo kavian doctor
```

Open `https://panel.example.com/dashboard/`, sign in with the password you just set and enable two-factor authentication in **My account**. Press **Ctrl+K** to search. Omit `--postgres` for SQLite. See [installation and recovery](docs/install.md) for private testing and existing reverse proxies.

## Upgrading from 1.2.1

First test a separate backup of your old database, deployment files and certificates. Check the [supported installation layout](docs/upgrade.md) and use a compatible `pg_dump` for a local PostgreSQL source. Keep the current service running. Use the extracted directory above and **skip new owner creation**.

```sh
sudo python3 ops/host.py install --alongside --postgres &&
sudo kavian prepare-v1
```

This stages v2 and prepares a private preview. Review the [role, subscription and profile mappings](docs/migration.md) on a separate copy. Nodes and cores are excluded by default. Imported hosts start disabled. Check previous links in a real client and verify the node service before the [switch and rollback procedure](docs/upgrade.md).

## Daily operations

| Command | Purpose |
| --- | --- |
| `sudo kavian status` · `sudo kavian doctor` | Check containers, readiness, the database and owner state. |
| `sudo kavian start` · `sudo kavian stop` · `sudo kavian restart` | Control the deployment. |
| `sudo kavian logs` | Inspect recent service logs privately. |
| `sudo kavian admin list` | Review local administrators. |
| `sudo kavian admin password NAME` | Change a password and invalidate sessions and keys. |
| `sudo kavian backup` | Make an encrypted snapshot. Protect the master key separately. |
| `sudo kavian migrate /state/source.kvx` | Preview an offline import. |
| `sudo kavian update` | Check the official release and install a newer version when available. |

For changes that replace data, read the [restore procedure](docs/install.md) or [rollback procedure](docs/upgrade.md) first.

## Project

[Support](SUPPORT.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [Ubuntu release checks](https://github.com/amirjrha/Kavian/actions/runs/52925307062)

Kavian Panel by **[AmirJRH](https://github.com/amirjrha)** is licensed under [GNU AGPL v3 only](LICENSE). See [third-party notices](NOTICE.md).
