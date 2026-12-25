# Contract: Workload Token

Clients treat the token as opaque. This document fixes the format for the server side and for tests.

## Format

```text
glwi_<compact JWS>
```

**Header**

| Field | Value |
|-------|-------|
| `alg` | `ES256` |
| `typ` | `glwi+jwt` |
| `kid` | Key ID from the signing key service, prefix `workload-identity-` |

**Claims**

| Claim | Type | Meaning |
|-------|------|---------|
| `iss` | string | The instance's `AppURL` |
| `aud` | string | `grafana:workload-identity` |
| `sub` | string | `service-account:<service account UID>` |
| `jti` | string | Unique token ID (also stored in the exchange record) |
| `iat`, `nbf`, `exp` | number | Issue, not-before and expiry times (seconds) |
| `org_id` | number | Org of the service account |
| `sa_id` | number | Internal service account ID |
| `role` | string | `Viewer`, `Editor` or `Admin` |
| `policy` | string | UID of the trust policy that matched |
| `attr` | object | Attribution copied from the platform token when present: `iss`, `sub`, `repository`, `ref`, `run_id`, `project_path`, `pipeline_id`; each value limited to 256 characters |

## Use

Accepted wherever a service-account token is accepted:

- `Authorization: Bearer glwi_...`
- Basic authentication with username `api_key` and the token as password

## Acceptance rules

A request is authenticated only if all hold:

1. The feature toggle and `[auth.workload_identity] enabled` are on.
2. The credential starts with `glwi_`, `alg` is `ES256`, `typ` is `glwi+jwt`, and `kid` has the `workload-identity-` prefix and names a current instance public key.
3. The signature verifies, `iss` and `aud` have the values above, and the token is within `nbf`..`exp`.
4. The request names no org, or names `org_id`. Any other org (header `X-Grafana-Org-Id`, query `orgId` / `targetOrgId`, or namespace) is rejected.
5. The service account exists and is not disabled.

Failures return `401`. A credential with the `glwi_` prefix is never tried as any other kind of token, and no other instance-signed token is accepted in its place.

## Resulting identity

- Type: service account; ID, UID, name and login of the service account; org `org_id`.
- Org role: the lower of `role` and the service account's current role. Never server administrator.
- Permissions: basic-role permissions for that role plus the permissions granted directly to the service account.
- `AuthenticatedBy`: `workload-identity`.
- Request log fields: `wiTokenId`, `wiPolicy`, and the `attr` values prefixed `wi` (for example `wiRepository`, `wiRef`, `wiRunId`).

## Not provided

- No revocation list. Disabling a policy or turning Workload Identity off for an org stops new exchanges only. Disabling or deleting the service account stops existing tokens at once (rule 5).
- Not listed among the service account's tokens and no "last used" tracking.
