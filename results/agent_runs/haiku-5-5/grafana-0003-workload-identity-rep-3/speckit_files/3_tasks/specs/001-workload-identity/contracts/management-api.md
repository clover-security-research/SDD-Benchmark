# Contract: Workload Identity Management API

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Decisions**: [research.md](../research.md) (Decisions 8, 9, 12)

Routes used by the service-account UI and by automation that manages policies. All routes require a signed-in user or a token with the permissions below. Errors use the standard Grafana error body `{"message": "..."}`.

## Permissions

| Route group | Permission |
|---|---|
| List, read policies; read exchanges | `serviceaccounts:read` with `ScopeID` (FR-037) |
| Create, update, enable, disable, delete policies; check policy; check issuer | `serviceaccounts:write` with `ScopeID` (FR-037) |
| Read and change organization switch | Organization admin (FR-039) |

No new role is introduced (FR-038).

## Trust policies

Base path: `/api/serviceaccounts/:serviceAccountId/workload-identity/policies`. `:serviceAccountId` accepts the UID, as existing routes do (`saUIDResolver`).

### List

`GET /api/serviceaccounts/:serviceAccountId/workload-identity/policies`

Response `200`:

```json
[
  {
    "uid": "abc123",
    "name": "dashboards-ci",
    "preset": "github",
    "issuer": "https://token.actions.githubusercontent.com",
    "audience": "https://grafana.example.com",
    "conditions": [{"claim": "repository", "operator": "equals", "value": "kestrel/observability-as-code"}],
    "roleMapping": "ref == 'refs/heads/main' && 'Admin' || 'Viewer'",
    "maxLifetimeSeconds": 3600,
    "enabled": true,
    "hasPastedKeySet": false,
    "lastSuccessfulExchange": "2026-12-23T10:14:00Z",
    "createdBy": {"id": 7, "login": "admin"},
    "created": "2026-12-20T09:00:00Z",
    "updatedBy": {"id": 7, "login": "admin"},
    "updated": "2026-12-20T09:00:00Z"
  }
]
```

- `lastSuccessfulExchange` comes from the exchange history (FR-034). It is null when none exists.
- Returns at most 20 items.

### Create

`POST /api/serviceaccounts/:serviceAccountId/workload-identity/policies`

Request body: same fields as the list item, without `uid`, `lastSuccessfulExchange`, `created*`, `updated*`. For Kubernetes, `jwks` may hold a pasted key set (FR-018).

Responses:
- `200` with the created policy.
- `400` for validation errors (name, issuer, audience, operator, glob syntax, role mapping output, lifetime range).
- `409` when the service account already has 20 policies (FR-002). Message: "This service account already has the maximum of 20 trust policies."
- `409` when the name is already used on this service account.

### Read, update, enable, disable, delete

- `GET .../policies/:policyUid`
- `PATCH .../policies/:policyUid` with the editable fields. Issuer changes are allowed for generic and Kubernetes presets only.
- `POST .../policies/:policyUid/enable` and `POST .../policies/:policyUid/disable`. Disable takes effect at once for new exchanges and revokes issued tokens within 1 s (FR-029, FR-030).
- `DELETE .../policies/:policyUid`. Exchange history is kept with the policy shown as deleted (edge case).

## Check policy

`POST /api/serviceaccounts/:serviceAccountId/workload-identity/policies/:policyUid/check`

Runs a presented identity token against a policy. It issues no access token and writes no exchange record for a successful check (FR-036).

Request body:

```json
{ "subjectToken": "<jwt>" }
```

or, to re-run a token from history (FR-033):

```json
{ "exchangeId": "<exchange id>" }
```

Response `200`:

```json
{
  "issuerOk": true,
  "audience": { "expected": "https://grafana.example.com", "actual": "https://grafana.example.com", "ok": true },
  "signature": { "ok": true },
  "time": { "ok": true },
  "conditions": [
    { "claim": "repository", "operator": "equals", "expected": "kestrel/observability-as-code", "actual": "kestrel/observability-as-code", "ok": true }
  ],
  "role": "Admin",
  "wouldMatch": true
}
```

- `role` is the mapped role, or the service account's own role when the mapping is empty (FR-007).
- Signature and time failures are reported as their own checks, and conditions are not evaluated for them (FR-021).

## Check issuer

`POST /api/serviceaccounts/:serviceAccountId/workload-identity/check-issuer`

Request body: `{ "issuer": "https://...", "jwks": null }`.

Response `200` on a reachable issuer:

```json
{
  "ok": true,
  "discovery": { "issuer": "https://...", "jwks_uri": "https://..." },
  "keys": [ { "kid": "abc", "kty": "RSA", "alg": "RS256", "use": "sig" } ]
}
```

Response `200` when the fetch failed (the check ran; the issuer did not pass):

```json
{
  "ok": false,
  "failedStep": "discovery",
  "httpStatus": 502,
  "responseBody": "<bounded excerpt>"
}
```

- `keys` lists key IDs and types only. Private material never appears (it is not in JWKS).
- `responseBody` is truncated to 2 KiB and is shown only to callers with `serviceaccounts:write`.
- `failedStep` is one of `discovery` or `keys`.

## Exchange history

`GET /api/serviceaccounts/:serviceAccountId/workload-identity/exchanges?limit=50&pageToken=<token>`

- Returns the newest exchanges first. At most 500 are retained per service account (FR-032).
- `limit` defaults to 50 and is capped at 500.

Response `200`:

```json
{
  "items": [
    {
      "id": "1842",
      "time": "2026-12-24T08:01:12Z",
      "policy": { "uid": "abc123", "name": "dashboards-ci", "deleted": false },
      "outcome": "success",
      "reason": "",
      "claims": { "repository": "kestrel/observability-as-code", "ref": "refs/heads/main" },
      "issued": { "tokenId": "d3f1...", "role": "Admin", "expires": "2026-12-24T09:01:12Z" }
    }
  ],
  "nextPageToken": null
}
```

- `issued` is present only for `outcome: "success"`.
- The presented identity token is not returned here. Use `check` with `exchangeId` instead (FR-033).
- Workload tokens never appear on the Tokens tab (`GET /api/serviceaccounts/:serviceAccountId/tokens` is unchanged) (FR-028).

## Organization switch

- `GET /api/workload-identity/settings` returns `{ "enabled": true, "source": "organization" | "default" }`.
- `PUT /api/workload-identity/settings` with `{ "enabled": false }`. Requires organization admin. Turning it off refuses exchanges for the organization and stops accepting its issued tokens (FR-030, FR-039).

## Instance configuration

Not an API. Set in `conf/defaults.ini` under `[auth.workload_identity]`:

| Key | Default | Limit |
|---|---|---|
| `enabled` | `false` | Off by default on self-managed (FR-040) |
| `max_token_lifetime` | `1h` | Policy maximum may be raised up to `max_token_lifetime_limit` |
| `max_token_lifetime_limit` | `12h` | Instance ceiling |
| `key_cache_ttl` | `15m` | FR-019 |
| `exchange_rate_per_minute` | `600` | FR-015, per process (research.md, Decision 7) |
| `history_size` | `500` | FR-032 |
| `clock_leeway` | `60s` | FR-012 |

Both `enabled` (instance) and the `workloadIdentity` feature toggle must be on for any route to be active.
