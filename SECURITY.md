# Security and deployment boundaries

Use the GitHub private vulnerability reporting form when available. If unavailable, request a private contact without publishing details. Include a synthetic reproduction, affected version and impact. Never post account exports, session cookies, API keys, service profiles, subscription links, passwords or private server logs.

- Run only reviewed release sources. Protect the release account and the host manager. Updating follows the configured repository's public version tag and does not provide an independent signing authority.
- Use HTTPS and a restricted admin origin. Trust only a controlled loopback reverse proxy. Do not configure permissive CORS. Set trusted client forwarding correctly. Access logging in the application server is off to avoid retaining sensitive paths. Apply the same policy at every proxy.
- Keep the data and backup volumes private. Protect the master key separately from snapshots. Treat the private data directory, legacy previews, application profiles, deployment credentials and database as confidential. Delete private transfer files after your retention period and the recovery drill.
- Service links are bearer capabilities. Revoke exposed links, keys and sessions immediately. Enable TOTP for administrators. A local host administrator can reset TOTP using the CLI. Require re-enrollment after a migration.
- Administrative users have access to their own accounts unless they are the owner. Network permissions can affect shared resources. Grant only the permissions an operator needs. Authorization is enforced on the API. One-time keys are displayed only when issued. Check your role mapping after import.
- Requests that modify state require the custom header and a same-origin browser context. Cookie sessions use HttpOnly and SameSite Strict. TLS deployments set Secure. Argon2id verifies new passwords. Compatible imported bcrypt credentials are upgraded on login. Throttling and background jobs are local to one process. Do not run extra workers or expose the private loopback port.
- The API service uses a non-root identity with a read-only container filesystem outside its state and scratch mounts. It does not control Docker. A local agent never evaluates remote scripts. Third-party core software must be administered separately.
- Never point this installer at a live legacy database as a target. Use isolated copies. Import only trusted owner mappings. Keep an independent backup and review every exclusion.

Security tests and a package advisory check do not constitute an independent audit. See [verification](VERIFICATION.md).
