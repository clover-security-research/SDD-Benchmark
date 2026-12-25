# Contract: Workload Token

**Feature**: `001-workload-identity` | Requirements: FR-034 – FR-041 | Research: [R2–R5](../research.md)

## Wire format

```
glwi_<compact JWS>
```

Used as `Authorization: Bearer glwi_…` on every route that accepts service-account tokens. The part after the prefix is an implementation detail: clients must treat the whole string as opaque. The `glwi_` prefix is stable so secret scanners can find leaked tokens.

## JOSE header

| Field | Value |
|---|---|
| `alg` | `ES256` |
| `typ` | `glwi+jwt` |
| `kid` | `wi-<YYYY>-<MM>-es256` (instance signing key with the dedicated `wi` prefix) |

## Claims

| Claim | Type | Meaning |
|---|---|---|
| `iss` | string | the instance root URL |
| `aud` | string | `grafana:workload-identity` |
| `sub` | string | `service-account:<service account UID>` |
| `jti` | string | unique token identifier (appears in history, used for revocation) |
| `iat`, `nbf`, `exp` | number | issue, not-before and expiry times (Unix seconds) |
| `org_id` | number | the service account's org |
| `sa_id` | number | the service account's internal ID |
| `role` | string | `Viewer`, `Editor` or `Admin` |
| `pol` | string | UID of the trust policy the token was issued under |
| `attr` | object | attribution copied from the presented token when present, sanitised and truncated: `repository`, `ref`, `run_id`, `project_path`, `pipeline_id`, `sub` |

Deliberately absent: `namespace`, `type`, `identifier`, `scopes`, `permissions`, and any server-administrator flag.

## Acceptance rules

A request bearing a workload token is authenticated only if **all** hold. No rule needs a database read.

1. Feature on for the instance (otherwise no client accepts `glwi_` tokens).
2. Parses as a JWS with `alg = ES256`, `typ = glwi+jwt`, and a `kid` starting with `wi-` that resolves to an instance signing key.
3. Signature valid; `iss` is this instance; `aud` is `grafana:workload-identity`; `nbf ≤ now < exp` (no leeway: the instance issued it).
4. All claims above present and well formed; `role` is one of the three values.
5. The request's org selector (namespace of an `/apis` path, `orgId`/`targetOrgId` query parameter, or `X-Grafana-Org-Id` header) is absent or equals `org_id`.
6. The trust snapshot is fresh (≤ 45 s old) and in it: the policy `pol` exists, is enabled, and belongs to `org_id` and `sa_id`; `iat` is later than the policy's and the org's `tokens_valid_after`; the org has the feature on; `jti` is not revoked.

Then, through the same hooks service-account tokens use:

7. The service account is loaded (5-second cache); the request is refused if it no longer exists in `org_id`, its UID differs from `sub`, or it is disabled.
8. Effective role = `min(role, service account's current role)`; never server administrator. Permissions assigned directly to the service account or through its teams apply unchanged.
9. If the effective role is below the service account's current role and the request is authorised by a component that cannot apply that ceiling, the request is denied.

Failures return `401` with a generic public message per category (invalid, expired, revoked, org mismatch), like service-account tokens.

## Separation from other instance-signed tokens (FR-035)

| Direction | Stopped by |
|---|---|
| Another instance-signed token (ID token, plugin access token) presented with a `glwi_` prefix | `kid` prefix, `typ`, `aud` and required claims all differ; any one mismatch refuses it |
| A workload token (with or without prefix) presented where an ID or access token is expected | different signing key purpose; `typ` is not `jwt`/`at+jwt`; audience is not an org or service audience; required claims `namespace`/`type` are missing |

## Properties

| Property | Bound |
|---|---|
| Lifetime | ≤ policy maximum ≤ instance maximum (default 12 h); default 1 h |
| Refused after policy/service account disable or delete, org off, or revocation | ≤ 60 s on every instance (design target ≤ 20 s) |
| Role lowered on the service account | effective on the next request after the 5 s user cache expires |
| Listed among the service account's tokens | never |
| Request-log fields | `wiTokenId`, `wiPolicy`, and each present attribution value (`wiRepository`, `wiRef`, `wiRunId`, `wiProjectPath`, `wiPipelineId`, `wiSub`) |
