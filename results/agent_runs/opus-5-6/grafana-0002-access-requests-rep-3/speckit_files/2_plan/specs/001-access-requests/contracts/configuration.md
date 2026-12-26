# Contract: Configuration

**Spec**: [../spec.md](../spec.md)

## `[access_requests]` in `conf/defaults.ini`

| Key | Default | Rules |
|---|---|---|
| `enabled` | `false` | Turning it off stops new requests. Existing grants still end |
| `max_grant_duration` | `8h` | More than 24 h is reduced to 24 h with a warning |
| `sweep_interval` | `60s` | Between 10 s and 60 s; other values are clamped with a warning |
| `allow_cross_org_requests` | `true` | |
| `oncall_cache_ttl` | `30s` | 0 turns it off; more than 30 s is reduced to 30 s |
| `oncall_allowed_hosts` | empty | New. Space separated `host` or `host:port`, no wildcards. Without a port, only 443 is allowed. Listing an exact IP address also allows that address when it would otherwise be blocked |
| `trusted_email_auth_modules` | `auth.saml ldap oauth_okta oauth_google` | New. Sign-in modules whose email addresses count as verified |

Also documented in `conf/sample.ini` and `docs/sources/setup-grafana/configure-grafana/`.

`sweep_interval` is capped at 60 s because longer values could not meet the two-minute target in SC-003.

## Feature toggle

`accessRequests`, owner `identityAccessTeam`, stage experimental, `Expression: "false"`, needed by backend and frontend. Both the toggle and `enabled` must be on.

## Public URLs

| URL | Page |
|---|---|
| `/access-requests` | The signed-in user's requests and inbox |
| `/access-requests/{uid}?orgId={orgId}` | One request. Used in email and Slack; opening it never decides anything |
| `/admin/access-requests` | Org settings, default policy, active and overdue grants |

Slack apps must send interactivity requests to `{root_url}/api/access-requests/integrations/slack/actions` and need the scopes `chat:write`, `users:read` and `users:read.email`.
