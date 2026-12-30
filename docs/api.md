# Kavian API v1

The machine-readable schema is available at [docs/openapi.json](openapi.json) and at `GET /api/v1/openapi.json`. The application serves `/health` and `/ready`. Keep management endpoints behind HTTPS and restrict them to authorized operators.

Every write requires `X-Kavian: 1`. Send JSON bodies as `application/json`. Browser requests must be same-origin. A session is an HTTP-only cookie and expires after an hour of inactivity or the configured maximum lifetime. For automation, issue a short-lived scoped API key from the Keys page. It appears only once.

```sh
curl --fail --silent --show-error -H "Authorization: Bearer $KAVIAN_TOKEN" \
  "https://panel.example.com/api/v1/users?page=1&size=25"
```

Keep the key out of logs, commands shared with others and public scripts. The example uses an environment variable. Use a protected client configuration on multi-user hosts.

| Endpoint under `/api/v1` | Methods and behavior |
| --- | --- |
| `login`, `logout`, `me` | POST credentials and optional six-digit code, POST logout, GET current access |
| `account/enroll`, `account/confirm`, `account/disable`, `account/password` | POST with current password and an additional code when enabled |
| `users`, `users/{id}` | GET list with q/state/page/size, POST create, GET detail, PUT replacement. Quota is bytes, expiry is a UTC Unix timestamp. Zero means unlimited. |
| `bulk` | POST an action with up to 500 IDs. Deletion, quota counter resets and subscription rotation require explicit confirmation. |
| `resources/{kind}` | GET or POST nodes, hosts, groups, templates and cores. PUT and DELETE at the numeric ID. Referenced resources cannot be removed. |
| `overview`, `reports` | GET with days equal to 1, 7, 30 or 90 |
| `roles`, `admins`, `keys`, `sessions` | Role and account management, issuance and revocation. Administration of roles and admins requires an owner. |
| `settings`, `notifications`, `audit`, `updates` | GET. Owners change settings by PUT. POST notifications/read or updates/check for actions. |
| `backups`, `jobs/{job}` | POST snapshot, GET jobs or files. POST backups/{name}/restore requires reauthentication and logs everyone out on success. |

## Node contract

Use one agent and one private directory per node. A node is a trust boundary. It can read its assigned client IDs and report usage. Limit group assignments accordingly. A node with an empty group filter receives all active accounts. Store a generated enrollment key in a private file named `key` in the node's directory. Run [ops/node.py](../ops/node.py) as a dedicated account with the pinned Python dependencies, `NODE_HOME` pointing to this directory and `KAVIAN_ORIGIN` set to the HTTPS origin.

The agent requests `GET /api/v1/agent/plan` with a node bearer credential, follows keyset pagination and atomically writes `plan.json`. It never evaluates configuration, shells out or replaces an existing service. Your local adapter must consume this plan, enforce expiry and limits, and supply actual traffic data. No pre-existing node binary is assumed to implement this protocol.

Write measured, nonnegative **delta bytes** as a JSON list in a temporary file and atomically rename to `usage.json` when that filename is free. Each item must have integer fields `id`, `up` and `down`. Each ID must occur at most once in the batch. The agent publishes a heartbeat every 30 seconds. A monotonically increasing sequence in `POST /api/v1/agent/pulse` prevents duplicate accounting on retry. Inspect rejected batches privately if a user is removed or reassigned. Stop the agent before rotating credentials and reconcile pending data.

## Subscriptions

Set an origin and path under Settings. At least one user-specific service URI or enabled matching host with a URI template is required. Templates support `{uid}`, `{name}`, `{address}` and `{port}` as literal replacements. A group can restrict the eligible inbound tags. The subscription route returns a Base64-encoded list of URI lines and a usage header. It does not automatically convert provider-specific formats. The private `/info` suffix returns account status. Rotating a link also revokes imported aliases.
