# Contract: Management API

All routes require sign-in and exist only while the toggle and instance setting are on. `:serviceAccountId` accepts an ID or UID, as existing service account routes do. "Read" is `serviceaccounts.trustpolicies:read` and "Write" is `serviceaccounts.trustpolicies:write`, both scoped to that service account.

Base path: `/api/serviceaccounts/:serviceAccountId`

| Method and path | Permission | Purpose |
|---|---|---|
| `GET /trust-policies` | Read | List policies |
| `GET /trust-policies/:uid` | Read | One policy |
| `POST /trust-policies` | Write | Create |
| `PUT /trust-policies/:uid` | Write | Replace all editable fields |
| `DELETE /trust-policies/:uid` | Write | Delete |
| `POST /trust-policies/check-issuer` | Write | Test an issuer |
| `POST /trust-policies/check` | Write | Test a saved policy or unsaved draft |
| `GET /workload-identity/exchanges` | Read | History |
| `GET /workload-identity/exchanges/:reference` | Read | One entry |

Org and instance state:

| Method and path | Permission | Purpose |
|---|---|---|
| `GET /api/workload-identity/settings` | Signed in, with `serviceaccounts.trustpolicies:read` on any account or `orgs:write` | State and editor defaults |
| `PUT /api/workload-identity/settings` | `orgs:write` in the current org | Body: `{"enabled": false}` |

A policy or entry belonging to another service account or org returns `404`, exactly like one that does not exist. Externally managed service accounts are refused with `400` on every write.

## Policy

```json
{
  "uid": "server-generated",
  "name": "GitHub main",
  "enabled": true,
  "issuerKind": "github_actions",
  "issuer": "https://token.actions.githubusercontent.com",
  "audience": "https://grafana.example.com/",
  "conditions": [
    { "claim": "repository", "operator": "equals", "values": ["kestrel/observability-as-code"] }
  ],
  "acknowledgeNoConditions": false,
  "roleMapping": "ref == 'refs/heads/main' && 'Admin' || 'Viewer'",
  "maxLifetimeSeconds": 3600,
  "jwks": null,
  "created": "…", "createdBy": "…", "updated": "…", "updatedBy": "…",
  "effectiveMaxLifetimeSeconds": 3600,
  "warnings": ["audience_differs"]
}
```

`uid`, `created*`, `updated*`, `effectiveMaxLifetimeSeconds` and `warnings` are read-only. Validation rules: [data-model.md](../data-model.md#trust-policy-workload_identity_policy).

- **PUT** must include `updated` from the last read. If the policy changed since, the response is `409`, so one person's edit cannot silently re-enable a policy that another just disabled.
- **Disabling** always works: an update that only turns `enabled` off is not validated again, so a policy that a lowered instance limit no longer allows can still be cut off.
- **Warnings**: `audience_differs`, `no_conditions`, `lifetime_limited_by_instance`.

| Error ID | Status | Cause |
|---|---|---|
| `workload-identity.invalid-name` | 400 | Missing or longer than 190 characters |
| `workload-identity.invalid-audience` | 400 | Longer than 512 characters or surrounded by spaces |
| `workload-identity.invalid-condition` | 400 | Missing claim, unknown operator, wrong number of values or over a size limit |
| `workload-identity.invalid-policy` | 400 | Unknown issuer kind, or an update without `updated` or `enabled` |
| `workload-identity.owner-not-pinned` | 400 | FR-006; explains that anyone on the platform could match |
| `workload-identity.conditions-required` | 400 | Kind does not allow an empty list |
| `workload-identity.acknowledgement-required` | 400 | Empty list without acknowledgement |
| `workload-identity.invalid-issuer` | 400 | Not HTTPS or malformed |
| `workload-identity.invalid-role-mapping` | 400 | Syntax, length or unsupported function |
| `workload-identity.invalid-key-set` | 400 | Private, symmetric or malformed keys, wrong kind, shared issuer |
| `workload-identity.invalid-lifetime` | 400 | Outside the allowed range |
| `workload-identity.policy-limit` | 400 | 20 policies already exist; states the limit |
| `workload-identity.external-service-account` | 400 | FR-011 |
| `workload-identity.conflict` | 409 | Duplicate name or stale update |

## Check issuer

Request: `{"issuer": "https://…"}`. Limited per user (`429`). Bypasses the key cache but uses the exchange's connection rules.

```json
{ "ok": true, "issuer": "https://…", "jwksUri": "https://…/keys", "keyIds": ["abc"] }
```

```json
{ "ok": false, "stage": "discovery", "category": "http_status", "httpStatus": 403 }
```

- `stage`: `discovery` or `keys`
- `category`: `not_permitted`, `name_not_found`, `connection_failed`, `tls_error`, `http_status`, `invalid_content`

`not_permitted` tells the user that the instance operator must permit the address. Response bodies, resolved IP addresses and raw errors are never returned. At most 50 key IDs of 128 characters each are shown. An issuer value that does not match is reported as `invalid_content` without showing it.

## Check policy

Supply exactly one of `policyUid` or `policy` (draft), and exactly one of `token` or `exchangeReference`.

```json
{
  "accepted": false,
  "signatureAndExpiryChecked": false,
  "checks": [
    { "check": "issuer", "expected": "…", "actual": "…", "passed": true },
    { "check": "repository", "operator": "equals", "expected": ["kestrel/a"], "actual": "kestrel/b", "passed": false }
  ],
  "role": "Viewer", "roleCapped": false, "roleOnly": true
}
```

No token is issued or stored and no history entry is created. For a history entry, `signatureAndExpiryChecked` is false and the UI must say so. A fetched-key draft may contact its issuer under the same limits as **Check issuer**.

## Exchanges

Query: `outcome`, `reference`, `limit` (default 50, maximum 500), `before` (cursor from the previous page). Response: `{"items": [...], "next": "…"}`. Items contain the [exchange record](../data-model.md#exchange-record-workload_identity_exchange) fields without internal IDs, newest first. No response contains a token.

## Settings

```json
{
  "orgEnabled": true,
  "canChange": false,
  "defaultAudience": "https://grafana.example.com/",
  "maxTokenLifetimeSeconds": 43200,
  "maxPolicies": 20,
  "historySize": 500
}
```

The permitted private issuer list is not returned. When the org is off, policies and history remain readable and editable.
