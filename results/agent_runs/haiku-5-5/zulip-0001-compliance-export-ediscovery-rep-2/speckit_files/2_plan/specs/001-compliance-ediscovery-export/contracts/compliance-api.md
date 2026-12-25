# Contract: Compliance REST API

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

This is the interface the feature exposes to operators, auditors, and compliance-export tokens. It follows Zulip's REST conventions: routes are registered in `zproject/urls.py` with `rest_path`, views use `typed_endpoint` and the decorators in `zerver/decorator.py`, and responses use `json_success` / `JsonableError`. Public documentation goes into `zerver/openapi/zulip.yaml` with double-entry changelog entries (`.claude/rules/api-changelog.md`). Those entries are a tasks-phase item.

Paths are proposals under `/json/compliance/`, mirroring the existing `export/realm` routes. Final names are fixed in tasks.

## Authorization

| Caller | Allowed | Notes |
|---|---|---|
| Compliance operator (member of `can_manage_compliance_group`) | All endpoints below | Not admin or owner by virtue of the role (FR-003) |
| Owner or administrator not in the group | None of the compliance endpoints | Returns the same "not permitted" error as a regular member (FR-004) |
| Auditor | Audit trail read endpoint only | Auditors are compliance operators with `audit_read` scope in v1; see tasks for the decision |
| Compliance-export token | Endpoints tagged `compliance_export` only | Any other endpoint is refused (FR-048) |
| Any other member | None | |

Every request re-checks membership, feature switch and token revocation (FR-005, FR-006, FR-049). Knowledge of a job ID grants nothing (FR-028).

When `COMPLIANCE_EXPORT_ENABLED` is off, every endpoint returns the same error and no record is removed (FR-006). The error does not reveal whether the caller is an operator.

## Endpoints

### Holds

| Method and path | Purpose | Request | Response |
|---|---|---|---|
| `POST /json/compliance/holds` | Place a hold | `matter_id: str`, `custodian_user_ids: int[]` (≥1) | `{id, matter_id, custodian_user_ids, placed_at}` |
| `GET /json/compliance/holds` | List holds | `matter_id?`, `include_released: bool = false` | `{holds: [...]}` |
| `POST /json/compliance/holds/{hold_id}/release` | Release a hold | none | `{id, released_at}`; refused if already released |

Custodians are never told. No endpoint available to custodians reports holds (FR-010).

### Export jobs

| Method and path | Purpose | Request | Response |
|---|---|---|---|
| `POST /json/compliance/exports` | Create a job | `matter_id`, `custodian_user_ids: int[]`, `date_from?: YYYY-MM-DD`, `date_to?: YYYY-MM-DD`, `channel_ids?: int[]`, `destination_id?: int` | `{id, status: "queued"}` (202-style, returns before work starts; FR-026) |
| `GET /json/compliance/exports` | List jobs | `matter_id?`, `status?`, pagination | `{exports: [...]}` |
| `GET /json/compliance/exports/{job_id}` | Status and manifest | none | `{id, status, delivery_status, failure_reason, manifest?, bundle_expires_at?}` |
| `DELETE /json/compliance/exports/{job_id}` | Delete job and bundle | none | `{}`; writes `bundle_deleted` audit record; job history stays visible as deleted (spec US4-5) |

Rules:
- `date_from` and `date_to` are interpreted in UTC and are inclusive (FR-019).
- `channel_ids` narrows channel messages only. The manifest states that DMs of custodians remain in scope (FR-017).
- Empty custodian list is refused. A custodian with no in-scope content is still listed (FR-025).
- A job already `expired` is never silently replaced; creating a new export is the only route (spec edge case).

### Bundle download

| Method and path | Purpose | Response |
|---|---|---|
| `POST /json/compliance/exports/{job_id}/download` | Request a download link | `{url, expires_at}`. Link valid 15 minutes by default (FR-029). Writes `download_issued` audit record |

The link itself carries a short-lived signed token, and the bundle is served only through a path that re-checks operator membership at request time (FR-028, FR-033). Refused for `expired` or `deleted` jobs with an explicit status in the error.

### Delivery destinations

| Method and path | Purpose | Request | Response |
|---|---|---|---|
| `POST /json/compliance/destinations` | Create | `name`, `kind: "webhook" \| "s3"`, `webhook_url?` or (`s3_endpoint`, `s3_region`, `s3_bucket`, `s3_prefix?`, `access_key_id`, `secret_access_key`) | `{id, kind, credentials_hint?}` |
| `PATCH /json/compliance/destinations/{id}` | Update | same fields; credential fields are write-only | `{id, kind, credentials_hint?}` |
| `GET /json/compliance/destinations` | List | none | `{destinations: [...]}`; **never** includes credential values (FR-036) |

Refused with a clear error when any URL or endpoint is not HTTPS (FR-035).

### Schedules

| Method and path | Purpose | Request | Response |
|---|---|---|---|
| `POST /json/compliance/schedules` | Create | `matter_id`, `custodian_user_ids`, `channel_ids?`, `date_from?`, `cadence: "daily" \| "weekly"`, `destination_id` | `{id, next_run_at}` |
| `PATCH /json/compliance/schedules/{id}` | Enable/disable or change cadence | `enabled?`, `cadence?` | `{id, enabled, next_run_at}` |
| `GET /json/compliance/schedules` | List | none | `{schedules: [...]}` |

Each run after the first covers only the period since the last successful run; the manifest states that period (FR-039).

### Audit trail (auditor)

| Method and path | Purpose | Request | Response |
|---|---|---|---|
| `GET /json/compliance/audit` | Records for a date range | `date_from`, `date_to` (UTC, inclusive), `include_routine: bool = false`, `format: "json" \| "jsonl"` | `{records: [...]}` or a JSON Lines stream |

- Records are never editable or deletable through any endpoint (FR-044). No `PATCH` or `DELETE` route exists for audit records.
- `include_routine=false` omits routine token activity from this listing by default; the full trail with `include_routine=true` includes every compliance action (FR-050, spec US6-5).
- Each record contains actor, matter, scope, destination summary, outcome and time, and never credentials or message content (FR-042, FR-043).

### Compliance-export tokens

| Method and path | Purpose | Request | Response |
|---|---|---|---|
| `POST /json/compliance/tokens` | Mint | `name` | `{id, token}`. `token` is shown **once** (FR-047) |
| `GET /json/compliance/tokens` | List | none | `{tokens: [...]}` with prefix, name, last used, revoked state; never the token |
| `POST /json/compliance/tokens/{id}/revoke` | Revoke | none | `{id, revoked_at}` (FR-049); owners and operators may revoke |

Tokens are accepted only on endpoints tagged `compliance_export` (FR-048). Attempts to use them elsewhere return the same refusal as any unauthorized request.

## Error model

- Refusals use `JsonableError` with a message that does not reveal hidden data (for example, a non-operator cannot tell whether a matter exists).
- Job failure is reported in the job's `status` and `failure_reason`, never as a success response (FR-024).
- Delivery failure is reported in `delivery_status` and `delivery_failure_reason`; it never sets `delivered` (FR-038).

## Compatibility

- New feature; no existing contract is changed.
- Realm export endpoints (`/json/export/realm`) are unchanged. Consent gating in `get_consented_user_ids` is not affected (spec Assumptions).
