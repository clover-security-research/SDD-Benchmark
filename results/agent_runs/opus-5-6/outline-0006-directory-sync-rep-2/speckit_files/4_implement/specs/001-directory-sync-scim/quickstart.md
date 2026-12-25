# Quickstart: Validating Directory Sync

Contracts: [scim.md](./contracts/scim.md), [app-api.md](./contracts/app-api.md). State: [data-model.md](./data-model.md).

## Prerequisites

- Node version from `package.json`, Docker, `yarn install`
- Postgres and Redis (`docker compose up -d redis postgres`), a configured `.env`, and an SMTP catcher for the email scenarios

```bash
yarn db:migrate
yarn dev:watch
```

## Automated checks

```bash
yarn test server/routes/scim
yarn test server/routes/api/directorySync
yarn test server/routes/auth/welcome.test.ts
yarn tsc && yarn lint
```

For the browser scenarios, use the `verify-outline` skill, which starts an isolated instance.

## Setup

As an admin, open **Settings → Authentication**, turn on Directory Sync, choose an IdP, then generate a token with admin changes approved.

```bash
export SCIM=http://localhost:3000/scim/v2 TOKEN=ol_scim_…
scim() { curl -sS -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/scim+json" "$@"; }
```

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 Connect | `scim "$SCIM/Users?count=1"` | 200; an entry in the sync log within one second |
| 2 Isolation | Repeat one lookup with tokens for two workspaces, alternating | Each sees only its own people |
| 3 Rotate | Generate a second token, then revoke the previous one | The first works until revoked, then gives 401 |
| 4 Joiner | `POST /Users` with a new email; repeat with an existing member's email in capitals | 201 both times; one welcome email; no duplicate account |
| 5 Welcome | Fetch the emailed URL with `curl`, then open it and select **Get started**; open it again elsewhere | The fetch uses nothing; the first use signs in; the second offers a fresh link |
| 6 Leaver | Sign a person in twice with a document open, an API key and a connected app, then `PATCH` `active: false` | All four stop within 60 seconds; "Suspended by <IdP>" |
| 7 Return | `PATCH` `active: true` | Access returns; the old session, key and app stay refused |
| 8 Admin hold | Suspend by hand, then `PUT` with `active: true` | Response has `active: false` |
| 9 Last admin | Deactivate the only admin | 409; entry, problem and one alert email |
| 10 Groups | Push a group with the name of an existing one; add 1,000 members, one invalid; then all valid | Separate group; first request changes nothing; second applies |
| 11 Guest | Map a group to Guest and add a person; read the group; sync again | Guest; still listed; role unchanged |
| 12 Managed | Change name, email and role through the UI and API; sign in by SSO with another name | All refused; SSO succeeds and keeps the directory's name |
| 13 Manager | As a directory manager: map Admin, default to Admin, use a new token to add someone to the admin group or change an admin's email | All refused; a joiner and a leaver still work |
| 14 Redaction | `POST /Users` with `password`, and `PATCH` with path `password`; inspect the row, screen, download and server log | No secret anywhere; other fields as sent |
| 15 Links | Link two of three workspaces that share a domain; deactivate a shared person | Two change; the third does not. An id from the third gives 404 |
| 16 Handover | Deactivate a key owner; reassign the key; reveal it as the new owner | New key works, same scope; old key refused |
| 17 Off | Turn off during a run of requests | No change starts afterwards; people and groups are editable; a new token is needed |
| 18 Disabled | Restart with `SCIM_ENABLED=false` | `/scim` gives 404; no settings shown |

## Load check

Seed 9,000 people and 50 groups, then run at 25 requests per second for 10 minutes with a second connection running alongside.

- No 429 or 5xx, and the second connection is unaffected
- Above 50 per second, only the busy connection gets 429
- A mapping change affecting all 9,000 people finishes within one minute
- A 1,000-member change finishes within the IdP's request timeout; record the time
- Record `directory_sync_logs` growth and cleanup time (R15)

## Before general availability

Run each IdP's published provisioning test suite against a test tenant (SC-002). These need external accounts and are not part of the automated tests.
