# Data Model

## TrustPolicy (table `workload_identity_policy`)
| Field | Type | Notes |
|---|---|---|
| id | int64 PK | |
| uid | string(40), unique | Stable public ID |
| org_id | int64 | Indexed; equals the SA's org |
| service_account_id | int64 | Indexed; max 20 policies per SA (FR-001) |
| name | string | Required, unique per SA |
| issuer_kind | enum | `github`, `gitlab_com`, `gitlab_self`, `kubernetes`, `generic` (metrics label) |
| issuer | string | Exact `iss` match; indexed for lookup |
| audience | string | Defaults to instance root URL (FR-004) |
| conditions | JSON | List of `{claim, operator: equals\|glob\|in, value(s)}` |
| role_mapping | text, nullable | Role attribute path expression, validated at save (D6) |
| max_lifetime_seconds | int | Default 3600, at most the instance max (FR-007) |
| enabled | bool | |
| key_set | text, nullable | Pasted JWKS (Kubernetes only) |
| revision | int64 | Incremented on change, used for revocation (D2) |
| created_by, created, updated_by, updated | | FR-030 |

**Validation**:
- `github` and `gitlab_com` require at least one condition on repository/project claims (FR-010).
- Issuer URL and `key_set` must be well-formed (SSRF rules apply at fetch, not save).
- At most 20 policies per SA.
- Condition claim names and operators are validated.
- Role mapping must compile.

## ExchangeRecord (table `workload_identity_exchange`)
| Field | Type | Notes |
|---|---|---|
| id | int64 PK | |
| org_id, service_account_id | int64 | Indexed together with `created` |
| policy_id | int64, nullable | Set when known |
| outcome | enum | `success`, `failure` |
| reason | string | Sanitized |
| claims | JSON | Token claims |
| presented_token | text | Signature segment stripped (non-replayable) |
| token_id (jti), role, expires_at | | Successes only |
| created | time | |

**Rules**: Written only for verified tokens with an identifiable SA/policy (FR-023). Pruned to the newest 500 per SA (configurable) every 10 minutes. Readable by SA read; `presented_token` only by policy managers (FR-022).

## Org setting
Key `workload_identity.enabled` per org (default: enabled when the instance feature is on). Disabling blocks exchanges and revokes outstanding tokens (D2).

## In-memory only
- **IssuerKeyCache**: `issuer → {metadata, jwks, fetchedAt, lastRefreshAttempt}`.
- **RevocationCache**: `{saID → minRevision/disabled, policyID → revision/disabled, orgDisabled, instanceDisabled}`.
- **Rate limiters**: keyed by (issuer, subject) and by client IP.

## WorkloadToken claims (not stored)
`iss`, `sub` (SA UID), `org`, `role`, `policy` (UID) and revisions, `jti`, `iat`, `exp`, plus attribution claims (repository, ref, actor, run ID). All of these are copied from the verified source token. Unknown claims are never copied.

## State transitions
Policy: `enabled ⇄ disabled → deleted`. Each transition bumps `revision` and so revokes tokens within 60 s. Exchange record: `created → pruned`.
