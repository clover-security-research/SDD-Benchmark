# Contract: Embed token and embed code

**Feature**: `001-custom-dashboards` | Requirements: FR-039, FR-042–FR-044, SC-005, SC-009

## Issuance

`POST /api/workspaces/<slug>/dashboards/<id>/embed-code/` (owner/editor, public access on) returns:

```json
{
  "token": "<jwt>",
  "expires_at": "2027-12-12T09:00:00Z",
  "embed_html": "<iframe src=\"https://plane.example.com/spaces/embed/dashboards/<jwt>\" width=\"100%\" height=\"720\" style=\"border:0\" loading=\"lazy\" referrerpolicy=\"no-referrer\" title=\"EMEA Ops\"></iframe>"
}
```

## Token format

JWT, `alg = HS256` only (any other `alg`, including `none`, is rejected).

- **Key**: `HMAC-SHA256(settings.SECRET_KEY, "plane.dashboard-embed.v1")` — purpose-bound so the token
  cannot be confused with other JWTs signed by the app (e.g. invitation tokens).
- **Header**: `{"alg": "HS256", "typ": "JWT", "kid": "v1"}`
- **Claims**:

| Claim | Meaning |
|---|---|
| `aud` | `"plane-dashboard-embed"` |
| `v` | `1` |
| `did` | dashboard UUID |
| `wid` | workspace UUID |
| `gen` | `WorkspaceDashboard.public_generation` at issue time |
| `iat` | issue time (s) |
| `exp` | `iat + 365 days` (FR-044) |

## Verification (every embed request)

1. Decode with the derived key, `algorithms=["HS256"]`, `audience="plane-dashboard-embed"`,
   `require=["exp","iat","did","wid","gen"]`, leeway 30 s.
2. Load share state `wdash:share:{did}` from Redis (≤ 30 s TTL, deleted on change); on miss, rebuild
   from DB.
3. Accept only if: state `enabled`, `state.workspace_id == wid`, `state.gen == gen`, feature flag on,
   workspace `allow_public`, instance `ENABLE_PUBLIC_DASHBOARDS`, owner active.
4. Otherwise ⇒ `404 dashboard_not_shared` (identical body for all failure reasons).

## Revocation guarantees

| Event | Mechanism | Max time to stop |
|---|---|---|
| Public access off | gen+1, DeployBoard deleted, cache key deleted | immediate (≤ 30 s if a cache delete is lost) |
| Rotate link | gen+1, new anchor, cache key deleted | same |
| Dashboard deleted | state rebuilt ⇒ not found | same |
| Workspace disallows / instance disables / flag off / owner leaves | cache keys for affected dashboards deleted; state flags | same |
| 365 days elapsed | `exp` | at expiry |

Widgets added/removed after issue are reflected automatically because the token names the dashboard,
not widgets (FR-044).
