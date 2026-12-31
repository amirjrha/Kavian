# Installation and maintenance

The host manager targets Ubuntu 24.04 with root on a dedicated Linux host and a local Docker Engine. Do not mix the installer with hand-edited production Compose projects. Keep the system clock synchronized for TOTP and TLS. Review the release, then run commands from its root.

```sh
python3 --version
df -h / /var
sudo python3 ops/host.py install --help
```

Choose one mode. Use only a new host for these examples.

| Mode | Command |
| --- | --- |
| Local SQLite | `sudo python3 ops/host.py install` |
| Managed PostgreSQL and Caddy | `sudo python3 ops/host.py install --postgres --domain panel.example.com` |
| Already-proxied TLS | `sudo python3 ops/host.py install --proxy --postgres` |

For the third option, configure a trusted reverse proxy on the same host to pass the public host, scheme, client address and all paths to `127.0.0.1:8292`. Only trust your own proxy. The installer uses a private listener. Without the domain or proxy flag, cookies are suitable only for loopback testing through an encrypted SSH tunnel. From your computer run `ssh -N -L 8292:127.0.0.1:8292 user@SERVER` and open `http://127.0.0.1:8292/dashboard/`. For normal access configure HTTPS before production.

For a new service run `sudo kavian admin create OWNERNAME`. There is no default password. Confirm `sudo kavian doctor` shows an owner. For an import that includes the original owner, create the owner through the import only.

The installer chooses an unused PostgreSQL loopback port between 15442 and 15473 and records it in the private host settings. Restarts, updates and rollback reuse that port. The panel port stays at 8292 unless you pass `--port`. If an explicitly required port is occupied, the installer stops before overwriting an installation. Do not expose the database listener to the Internet.

## Data

| Path | Contents |
| --- | --- |
| `/opt/kavian-v2/current` | Active code symlink, managed by the updater |
| `/opt/kavian-v2/panel.env` | Private connection and runtime settings |
| `/var/lib/kavian-v2` | App state, mounted as `/state`, uid 10001 |
| `/var/lib/kavian-v2/secret` | Master key used to encrypt TOTP and backups |
| `/var/lib/kavian-v2/backups` | Authenticated application snapshots |
| `/var/lib/kavian-v2-pg` | Managed PostgreSQL volume when selected |
| `/var/lib/kavian-v2-tls` | Managed Caddy certificate state |

## Recovery drill

1. Run `sudo kavian backup`. Copy the encrypted snapshot and master key to separate protected storage. Keep deployment settings, proxy configuration and a database-native backup separately. For PostgreSQL use `pg_dump` and test restoration against a disposable database.
2. On the same deployment use `sudo kavian restore NAME.kvb --confirm` with just the filename. A new safety snapshot is created before replacement. Old sessions are invalidated. Review restored API keys and re-enroll agents if their sequence numbers changed.
3. For disaster recovery install the identical version in an isolated environment, stop the app, restore the original master key and snapshot directory with uid 10001 and mode 0600 for files, and run the restore command. Check owner login, sample accounts and health before switching traffic.

On failures use `sudo kavian status` and `sudo kavian logs` privately. Preserve any staged directories. An interrupted install can leave files that deliberately block a second installation. Inspect them before retrying. No uninstall or implicit data purge is performed.
