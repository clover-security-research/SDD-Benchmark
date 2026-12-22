# Contract: Workload Token (`glwi_`)

FR-021, FR-027 – FR-032.

## Format

`glwi_` + compact JWS (ES256) signed by the instance key `signingkeys.GetOrCreatePrivateKey("workload-identity", ES256)`. The token is opaque to clients; only the prefix is a stable contract (secret scanners match `glwi_[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+`).

JOSE header: `{"alg":"ES256","kid":"<month-scoped key id>","typ":"glwi+jwt"}`

Claims:

| Claim | Meaning |
|-------|---------|
| `iss` | `[server] root_url` |
| `aud` | `grafana:workload-identity` |
| `sub` | `service-account:<sa_uid>` |
| `jti` | token ID (ULID), recorded in history |
| `iat`, `nbf`, `exp` | issue/validity times; `exp - iat` = granted lifetime |
| `org_id` | SA's org |
| `sa_id`, `sa_uid` | service account |
| `role` | `Viewer` \| `Editor` \| `Admin` |
| `pid` | trust policy UID |
| `att` | attribution: `{iss, sub, repository?, project_path?, ref?, run_id?, pipeline_id?, workflow?, environment?}` copied from the identity token (strings ≤ 256 chars) |

## Use on the API

```http
GET /api/dashboards/uid/abc HTTP/1.1
Authorization: Bearer glwi_...
X-Grafana-Org-Id: 7        # optional; must equal org_id
```

- Accepted wherever `glsa_` tokens are accepted (`Authorization: Bearer`, and Basic with user `api_key`), including `/apis/*` app-platform routes.
- authn client priority 25 (before API key 30); the API-key client's `Test` returns false for `glwi_` tokens.
- Identity: `Type=service-account`, `ID=sa_id`, `OrgID=org_id`, `AuthenticatedBy="workload_identity"`, `ClientParams{FetchSyncedUser:true, SyncPermissions:true}`; post-auth hook (priority 105) enforces SA exists/enabled and sets org role to `min(role, SA current role)`.
- Rejections (all `401` with `errutil` IDs):
  - `workload-identity.token.invalid` — bad signature, unknown key, wrong `typ`/`aud`/`iss`
  - `workload-identity.token.expired`
  - `workload-identity.token.revoked` — policy deleted/disabled, org switched off, SA disabled/deleted
  - `workload-identity.token.org-mismatch` — `X-Grafana-Org-Id` ≠ `org_id`
  - `workload-identity.disabled` — toggle or instance setting off
- Not listed under SA *Tokens* (`GET /api/serviceaccounts/:id/tokens` unchanged); no last-used writes.
- Request logs include `workloadPolicy`, `workloadIssuer`, `workloadSubject`, `workloadRepository|workloadProject`, `workloadRef`, `workloadRun`; the token itself is never logged.
