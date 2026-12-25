# Contract: Management API

**Feature**: `001-workload-identity` | Requirements: FR-001 – FR-016, FR-042 – FR-056 | Research: [R7, R10, R11](../research.md)

All routes require a signed-in Grafana identity, exist only when the feature is on for the instance (otherwise `404`), and are documented with swagger annotations like the existing service account routes (`make swagger-gen`).

## Conventions

- `{id}` is the service account's numeric ID; its UID is also accepted, resolved by the existing service-account UID resolver.
- Permissions are checked on scope `serviceaccounts:id:{id}` with the two new actions:
  - **read** = `serviceaccounts.trustpolicies:read`
  - **write** = `serviceaccounts.trustpolicies:write`
- Every lookup is confined to the caller's org and to the service account in the path. A `{uid}` or `{entry}` that belongs to another service account or org is `404`, the same as one that does not exist (FR-054).
- Errors use Grafana's standard JSON error body (`message`, `messageId`, `statusCode`). `403` when the permission is missing, `404` for unknown service account/policy/entry, `400` for validation failures (the message states the rule broken), `429` with `Retry-After` for the check limits.
- Every change is logged under `workloadidentity` with the acting user, and sent to the audit recorder.

## Routes

| Method and path | Permission | Purpose |
|---|---|---|
| `GET /api/serviceaccounts/{id}/trust-policies` | read | list policies |
| `POST /api/serviceaccounts/{id}/trust-policies` | write | create |
| `PUT /api/serviceaccounts/{id}/trust-policies/{uid}` | write | update, enable, disable |
| `DELETE /api/serviceaccounts/{id}/trust-policies/{uid}` | write | delete |
| `POST /api/serviceaccounts/{id}/trust-policies/check-issuer` | write | Check issuer |
| `POST /api/serviceaccounts/{id}/trust-policies/{uid}/check` | write | Check policy |
| `GET /api/serviceaccounts/{id}/exchanges` | read | exchange history |
| `POST /api/serviceaccounts/{id}/exchanges/{entry}/revoke` | write | revoke an issued token |
| `GET /api/org/workload-identity` | read on `serviceaccounts:*` | org on/off state |
| `PUT /api/org/workload-identity` | write on `serviceaccounts:*` | turn the feature on or off for the org |
| `GET /api/workload-identity/presets` | signed in | preset catalogue for the form |

The last three are not in the spec's FR-056 table: the org routes implement FR-055, and the preset catalogue lets the UI and API clients share one definition of FR-003.

## Trust policy object

```json
{
  "uid": "be1x9m2kq7c4ab",
  "serviceAccountId": 42,
  "name": "deploy-main",
  "enabled": true,
  "issuerKind": "github",
  "issuer": "https://token.actions.githubusercontent.com",
  "audience": "https://grafana.example.com",
  "conditions": [
    { "claim": "repository", "operator": "equals", "value": "kestrel/observability-as-code" },
    { "claim": "ref", "operator": "glob", "value": "refs/heads/release-*" },
    { "claim": "environment", "operator": "in", "values": ["staging", "production"] }
  ],
  "roleMapping": "ref == 'refs/heads/main' && 'Admin' || 'Viewer'",
  "maxLifetimeSeconds": 3600,
  "jwks": null,
  "hasPastedKeys": false,
  "createdBy": "u_ae7k…",
  "created": "2027-01-18T09:12:44Z",
  "updated": "2027-01-18T09:12:44Z",
  "lastDisabledAt": null
}
```

### `GET …/trust-policies` → `200`

```json
{ "policies": [ { /* trust policy */ } ], "limit": 20 }
```

### `POST …/trust-policies` → `201`

Body: `name`, `issuerKind`, `issuer`, `audience` (optional; defaults to the instance root URL), `conditions` (optional), `roleMapping` (optional), `maxLifetimeSeconds` (optional; default 3600), `jwks` (optional; Kubernetes only), `enabled` (optional; default `true`).

Response:

```json
{
  "policy": { /* trust policy */ },
  "warnings": [
    { "code": "no_conditions", "message": "Every workload of this issuer will be trusted." },
    { "code": "role_mapping_exceeds_service_account_role", "message": "The mapping names Admin, but the service account's role is Viewer. Tokens will carry Viewer." },
    { "code": "direct_permissions_apply", "message": "Permissions assigned directly to this service account apply to every token, whatever role is mapped." }
  ]
}
```

Refusals (`400` unless noted), each with a message naming the rule:

| Rule | Requirement |
|---|---|
| 21st policy for the service account | FR-001 |
| name empty or already used on this service account (`409`) | FR-002 |
| issuer not `https`, or has query/fragment/user info | FR-004 |
| issuer destination not permitted (private, loopback or link-local and not allowed by the operator) | FR-018 |
| audience empty | FR-005 |
| condition operator unknown, value missing, limits exceeded | FR-006 |
| shared public issuer without a pinning condition, or with a wildcard owner | FR-008 |
| role mapping does not compile | FR-010 |
| lifetime below 60 s or above the instance maximum | FR-014 |
| key set on a non-Kubernetes policy, not a valid key set, or containing private or symmetric keys | FR-015 |
| service account is managed for a plugin (external) | FR-016 |

### `PUT …/trust-policies/{uid}` → `200`

Full replacement of the editable fields; same validation and response shape as create. Setting `enabled` to `false` disables; `true` enables. Disabling, and any change to issuer, audience, conditions, role mapping or key set, invalidates workload tokens already issued under the policy.

### `DELETE …/trust-policies/{uid}` → `204`

## Check issuer

`POST …/trust-policies/check-issuer` — body `{ "issuer": "https://…" }`. Rate limit 30/min per user (shared with Check policy).

Performs the retrieval an exchange would, under the same destination rules. Always `200` when the check ran:

```json
{
  "ok": true,
  "issuer": "https://oidc.cluster.internal",
  "jwksUri": "https://oidc.cluster.internal/openid/v1/jwks",
  "keys": [ { "kid": "9a3f…", "kty": "RSA", "alg": "RS256", "use": "sig" } ]
}
```

```json
{ "ok": false, "failure": "http_status", "httpStatus": 503 }
```

`failure` ∈ `name_not_resolved`, `connection_refused`, `timeout`, `tls_failure`, `http_status`, `invalid_metadata`, `issuer_mismatch`, `invalid_keys`, `destination_not_permitted`, `response_too_large`.

Never returned: response bodies, response headers, resolved IP addresses, TLS certificate details, or free-text error strings from the network stack (FR-049).

## Check policy

`POST …/trust-policies/{uid}/check` — body is exactly one of:

```json
{ "token": "<identity token>" }
```

```json
{ "entry": "<exchange history entry uid>" }
```

`200`:

```json
{
  "source": "token",
  "signature": { "verified": true },
  "issuer":   { "match": true,  "expected": "https://token.actions.githubusercontent.com", "actual": "https://token.actions.githubusercontent.com" },
  "audience": { "match": true,  "expected": "https://grafana.example.com", "actual": ["https://grafana.example.com"] },
  "conditions": [
    { "claim": "repository", "operator": "equals", "expected": "kestrel/observability-as-code", "actual": "kestrel/observability-as-code", "match": true },
    { "claim": "ref", "operator": "glob", "expected": "refs/heads/release-*", "actual": "refs/heads/main", "match": false }
  ],
  "roleMapping": { "evaluated": true, "result": "Admin", "effectiveRole": "Viewer", "error": null },
  "wouldIssue": false
}
```

- With `token`: the signature is verified first with the policy's keys; if it fails, only `signature.verified = false` and a category are returned and nothing else is evaluated. The token is not stored and not logged.
- With `entry`: the entry must belong to this service account; its recorded claims are evaluated against the policy as it is now; `signature` is omitted.
- Nothing is issued and no history entry is written (FR-050).

## Exchange history

`GET …/exchanges?limit=<n>&before=<entry uid>` → `200`. Newest first. `limit` defaults to 100, maximum 500; the total reachable through paging is the configured history size.

```json
{
  "entries": [
    {
      "uid": "he_5c1…",
      "time": "2027-01-18T09:30:02Z",
      "referenceId": "9f2c1e7a4b",
      "policyUid": "be1x9m2kq7c4ab",
      "policyName": "deploy-main",
      "outcome": "failure",
      "reasonCode": "condition_failed",
      "checks": [ { "policy": "deploy-main", "check": "repository", "expected": "brightline/dashboards", "actual": "brightline/dashboards-v2", "match": false } ],
      "claims": { "iss": "…", "sub": "…", "repository": "…" },
      "token": null
    },
    {
      "uid": "he_5c0…",
      "time": "2027-01-18T09:12:50Z",
      "referenceId": "71b0d3c8aa",
      "policyUid": "be1x9m2kq7c4ab",
      "policyName": "deploy-main",
      "outcome": "success",
      "reasonCode": "ok",
      "checks": [],
      "claims": { "…": "…" },
      "token": { "id": "wt_8d2…", "role": "Admin", "expiresAt": "2027-01-18T10:12:50Z", "revoked": false, "revocable": true }
    }
  ]
}
```

There is no field, in this or any other response, from which a presented or issued token can be reconstructed (FR-045).

## Revoke

`POST …/exchanges/{entry}/revoke` → `204`. `400` if the entry is not a success or its token has expired; idempotent if already revoked. The token stops being accepted within the bound in [workload-token.md](./workload-token.md).

## Org setting

`GET /api/org/workload-identity` → `{ "enabled": true }`

`PUT /api/org/workload-identity` — body `{ "enabled": false }` → `200` with the new state. Turning off stops exchanges for the org at once and invalidates its issued tokens.

## Presets

`GET /api/workload-identity/presets` → `200`

```json
{
  "defaultAudience": "https://grafana.example.com",
  "maxLifetimeSeconds": 43200,
  "presets": [
    { "kind": "github", "label": "GitHub Actions", "issuer": "https://token.actions.githubusercontent.com", "issuerEditable": false, "suggestedClaims": ["repository", "ref", "environment"], "sharedPublicIssuer": true, "allowsPastedKeys": false },
    { "kind": "gitlab", "label": "GitLab.com", "issuer": "https://gitlab.com", "issuerEditable": false, "suggestedClaims": ["project_path", "ref"], "sharedPublicIssuer": true, "allowsPastedKeys": false },
    { "kind": "gitlab_self_managed", "label": "GitLab (self-managed)", "issuer": "", "issuerEditable": true, "suggestedClaims": ["project_path", "ref"], "sharedPublicIssuer": false, "allowsPastedKeys": false },
    { "kind": "kubernetes", "label": "Kubernetes", "issuer": "", "issuerEditable": true, "suggestedClaims": ["sub"], "sharedPublicIssuer": false, "allowsPastedKeys": true },
    { "kind": "generic", "label": "Generic OIDC", "issuer": "", "issuerEditable": true, "suggestedClaims": [], "sharedPublicIssuer": false, "allowsPastedKeys": false }
  ]
}
```

It does not list the operator's allowed private destinations or additional shared issuers.

## UI contract (frontend PR)

| Surface | Behaviour | Requirement |
|---|---|---|
| Service account page, below Tokens | Trust policies list; **Add trust policy** with preset picker, form, live preview of conditions; enable/disable/delete; write controls hidden or disabled without write permission | FR-048, US2 |
| Policy form | Warnings from the save response shown inline; confirmation before saving a condition-less policy on a non-shared issuer; **Check issuer** button | FR-009, FR-013, FR-049 |
| Service account page, **Exchanges** tab | History table with time, policy, outcome, reason, claims, issued token ID/role/expiry; **Revoke**; **Check policy** from an entry or a pasted token | FR-048, US6 |
| Service accounts list page | Org on/off switch for holders of the org-wide write permission | FR-055 |
| All token-derived values | Rendered as text only, never as HTML or links | FR-061 |

The UI is rendered only when the frontend settings report the feature as enabled.
