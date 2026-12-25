# Contract: Compliance API

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

This document summarizes the endpoints the feature adds. It is not the OpenAPI source of truth: the endpoints are documented in `zerver/openapi/zulip.yaml` under the double-entry changelog, as required by `.claude/rules/api-changelog.md`. Paths follow Zulip's `/json/` internal and `/api/v1/` public split; the public subset is the one callable with a `compliance_export` token.

## Conventions

- **Authentication**: Session or API key for people (`UserProfile`). `compliance_export` token for automation, sent as the standard HTTP Basic or Bearer credential used by `/api/v1` (exact header to match the existing API auth path).
- **Authorization**: Every endpoint requires an active compliance grant for the acting person, or for the token's `minted_by` user. Realm owners are not exempt (FR-002).
- **Uniform refusal**: When the caller lacks the grant, every compliance endpoint returns the same 404-style response, regardless of whether the referenced hold, job, schedule, or destination exists (FR-005, FR-040, SC-007). Refusals create a `ComplianceAuditEntry` with `outcome = refused` (FR-047).
- **Feature gate**: When `COMPLIANCE_EXPORT_ENABLED` is false, all endpoints return the same uniform refusal (FR-060). Hold enforcement continues regardless (FR-061).
- **Secrets**: Request bodies may contain credentials on create. Responses never include credentials or the token secret after creation (FR-036, FR-050).
- **Timestamps**: ISO 8601 in UTC.
- **Errors**: Standard Zulip JSON error envelope (`result: "error"`, `msg`, `code`).

## Owner-only: operator grants

| Method | Path | Purpose | Requirements |
|---|---|---|---|
| POST | `/json/compliance/operators` | Grant the role to a user | Realm owner only (FR-001). Body: `user_id` |
| DELETE | `/json/compliance/operators/{user_id}` | Revoke the role | Realm owner only (FR-001). Does not revoke that operator's tokens (FR-055) |
| GET | `/json/compliance/operators` | List active grants with `granted_by` and `granted_at` | Compliance operator |

Owners and administrators who are not operators receive the uniform refusal on `GET` (FR-002, FR-005).

## Legal holds

| Method | Path | Purpose | Audit |
|---|---|---|---|
| POST | `/json/compliance/holds` | Create hold: `matter_id`, `custodian_user_ids` (non-empty) | `hold_placed` |
| POST | `/json/compliance/holds/{hold_id}/release` | Release a hold | `hold_released` |
| GET | `/json/compliance/holds?matter_id=...` | List holds for a matter. Shows custodians to operators only | none (read) |

- Custodians never receive hold data. No hold field appears in any user, settings, session, or message response (FR-010).
- Releasing a hold does not delete content (FR-012).

## Export jobs

| Method | Path | Purpose | Audit |
|---|---|---|---|
| POST | `/json/compliance/exports` | Create job: `matter_id`, `custodian_user_ids`, optional `date_from`, `date_to`, `conversation_recipient_ids`, optional `destination_id` | `export_created` |
| GET | `/json/compliance/exports` | List all jobs in the realm with state, creator, and scope (FR-037) | none |
| GET | `/json/compliance/exports/{job_id}` | Status, counts, `earliest_available_message_at`, omissions summary, last error (FR-038) | none |
| POST | `/json/compliance/exports/{job_id}/download-link` | Issue a short-lived signed link, valid 5 minutes (FR-039) | `bundle_downloaded` recorded when the link is redeemed |
| GET | `/json/compliance/exports/{job_id}/download?sig=...` | Redeem the link; re-checks the grant and job state on redemption (FR-040) | `bundle_downloaded` |
| POST | `/json/compliance/exports/{job_id}/redeliver` | Retry delivery for `delivery_failed` jobs | `export_delivered` on success |
| DELETE | `/json/compliance/exports/{job_id}` | Delete job and bundle; audit remains (FR-041) | `bundle_deleted` |

Validation failures (empty custodians, `date_from > date_to`, unknown custodian, conversation not participated in) return an error and create a refusal entry (FR-028, FR-019).

**Outcome semantics**:
- `state = completed` means every in-scope item was included. `omitted_count` is `0`.
- `state = incomplete` means at least one item was omitted. The response lists omissions (FR-025, FR-026).
- Zero matches returns `completed` with `included_count = 0` (User Story 3, scenario 8).

## Destinations

| Method | Path | Purpose |
|---|---|---|
| POST | `/json/compliance/destinations` | Create `webhook` or `s3` destination. Credentials accepted once |
| GET | `/json/compliance/destinations` | List destinations: name, kind, endpoint, bucket, region, delivery mode. Never credentials (FR-036) |
| DELETE | `/json/compliance/destinations/{destination_id}` | Soft delete. Does not affect completed bundles |

## Schedules

| Method | Path | Purpose | Audit |
|---|---|---|---|
| POST | `/json/compliance/schedules` | Create weekly schedule: `matter_id`, `custodian_user_ids`, `destination_id`, optional `date_from` | `schedule_created` |
| POST | `/json/compliance/schedules/{schedule_id}/pause` | FR-059 | `schedule_paused` |
| POST | `/json/compliance/schedules/{schedule_id}/resume` | Resume a paused schedule | `schedule_resumed` |
| POST | `/json/compliance/schedules/{schedule_id}/cancel` | Terminal (FR-059) | `schedule_cancelled` |

Each run appears as an ordinary export job with `schedule_id` set. Runs appear under `schedule_run_created` in the audit trail.

## Tokens

| Method | Path | Purpose | Audit |
|---|---|---|---|
| POST | `/json/compliance/tokens` | Mint token with `scope = compliance_export` and a label. Response includes the secret once (FR-050) | `token_minted` |
| GET | `/json/compliance/tokens` | List tokens minted by the caller: label, created, revoked. Never the secret | none |
| DELETE | `/json/compliance/tokens/{token_id}` | Revoke. Next request is refused (FR-052) | `token_revoked` |

- A token can call every endpoint above except owner-only grant endpoints and the token-mint endpoint itself. Administrative endpoints outside `/json/compliance/` are not reachable with a token (FR-051).
- Tokens are excluded from session listings and from every user-visible audit or device listing (FR-053).

## Audit

| Method | Path | Purpose |
|---|---|---|
| GET | `/json/compliance/audit?matter_id=...` | Entries for one matter in order (FR-049). Includes `actor_user` or `actor_token` marker |
| GET | `/json/compliance/audit/export?matter_id=...` | Same entries as a downloadable JSON file (FR-049) |

- There is no write, update, or delete endpoint (FR-048).
- Token-originated entries are marked `actor_kind = token`, not attributed to a person (FR-054).

## Refusal response

Used for every compliance endpoint when the caller lacks the grant, the feature is off, or the target is missing for an unauthorized caller:

```json
{ "result": "error", "msg": "Not found", "code": "NOT_FOUND" }
```

The message and code are the same for existing and nonexistent targets (SC-007).

## Not in this contract

- Any custodian-facing hold indication (forbidden, FR-010).
- Admin or settings UI screens (see plan.md Open Decisions).
- Restore from archive.
