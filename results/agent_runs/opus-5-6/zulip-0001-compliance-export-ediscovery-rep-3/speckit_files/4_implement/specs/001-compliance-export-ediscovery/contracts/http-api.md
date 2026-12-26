# Contract: HTTP API

Conventions follow the existing Zulip API: form-encoded parameters with JSON values, `{"result": "success", ...}` responses, `{"result": "error", "code", "msg"}` errors, and Unix timestamps in responses. Request times are ISO 8601 with a required time zone.

## Who can call what

| Path prefix | Credential | Notes |
|---|---|---|
| `/json/compliance/` | Logged-in session with CSRF token | Holds, destinations, schedules, tokens, audit, exports |
| `/api/v1/compliance/exports` | `Authorization: Bearer zcx_...` | Token operations only, marked **T** below |
| `/compliance/download/<signed>` | The signed link itself | 5 minutes, one bundle |
| `/api/v1/compliance/audit_signing_key` | None | Server-wide public key |

Personal and bot API keys are refused everywhere under these prefixes. Any compliance action by someone who may not perform it returns the same `403`, whether or not the organization has compliance enabled:

```json
{"result": "error", "code": "COMPLIANCE_PERMISSION_REQUIRED", "msg": "Insufficient permission"}
```

An object that does not exist and an object in another organization both return `404` with code `COMPLIANCE_NOT_FOUND` and identical bodies. Refusals are recorded in the caller's organization's trail.

## Role

`PATCH /json/realm` (existing) with `can_manage_compliance_group={"new": {"direct_members": [12, 15], "direct_subgroups": []}}`

- The caller must be an owner. Others get the existing `OrganizationOwnerRequiredError`.
- `COMPLIANCE_NOT_ENABLED` if the server operator has not enabled compliance.
- `400` naming the problem if the value has subgroups, a named group other than Nobody, guests, bots, or inactive users.

`POST /register` adds `realm_can_manage_compliance_group` and `realm_compliance_export_enabled`, and `require_direct_members` in `server_supported_permission_settings`.

## Legal holds

| Method and path | Purpose |
|---|---|
| `GET /json/compliance/legal_holds` | List. Filters: `status` (`active`, `released`, `all`), `matter_id` |
| `POST /json/compliance/legal_holds` | Place |
| `GET /json/compliance/legal_holds/{id}` | View |
| `POST /json/compliance/legal_holds/{id}/release` | Release |

**Place** parameters: `matter_id` (string), `custodian_ids` (list of user IDs), `acknowledge_operator_custodians` (default false).

```json
{
  "result": "success", "msg": "",
  "legal_hold": {
    "id": 7, "matter_id": "LIT-2027-014", "status": "active",
    "custodians": [{"user_id": 41, "full_name": "…", "is_operator": false}],
    "placed_by": {"user_id": 15, "full_name": "…"}, "placed_at": 1798243200,
    "released_by": null, "released_at": null
  },
  "warnings": ["Content permanently deleted before this hold was placed cannot be recovered."]
}
```

Errors: `COMPLIANCE_UNKNOWN_CUSTODIANS` with `custodian_ids`; `COMPLIANCE_OPERATOR_CUSTODIAN` with `custodian_ids`, until acknowledged; `COMPLIANCE_HOLD_BUSY` (`503`, retry) if the lock wait timed out.

**Release** errors: `COMPLIANCE_SELF_RELEASE` when the caller is a custodian of the hold; `COMPLIANCE_ALREADY_RELEASED`.

There is no update or delete operation.

## Exports

Paths marked **T** exist under both `/json/compliance/exports` and `/api/v1/compliance/exports`. The others exist only under `/json/`.

| Method and path | T | Purpose |
|---|---|---|
| `GET /exports` | T | List, newest first, max 100. Filters: `matter_id`, `status`, `before`, `limit` |
| `POST /exports` | T | Create |
| `GET /exports/{id}` | T | Status, progress, exceptions |
| `POST /exports/{id}/download_link` | T | Issue a download link |
| `GET /exports/{id}/bundle` | T | `302` to a new download link |
| `POST /exports/{id}/retry` | | Failed, or expired (creates a new job) |
| `POST /exports/{id}/redeliver` | | Optional `destination_ids` |
| `POST /exports/{id}/resume` | | Take over a paused job, or paused deliveries |
| `DELETE /exports/{id}` | | Cancel or delete |

**Create** parameters:

| Name | Required | Notes |
|---|---|---|
| `matter_id` | yes | |
| `custodian_ids` | yes | |
| `start`, `end` | no | Start included, end excluded, by sent time |
| `channel_ids` | no | Omitted means all channels |
| `include_direct_messages` | no | Default `true` |
| `destination_ids` | no | Saved destinations only |
| `idempotency_key` | no | Same key and same parameters returns the existing job; different parameters is an error |

```json
{
  "id": 31, "matter_id": "LIT-2027-014", "status": "completed_with_exceptions",
  "scope": {"custodian_ids": [41], "start": "2026-01-01T00:00:00Z", "end": null,
            "channel_ids": null, "include_direct_messages": true, "mode": "full"},
  "requested_by": {"user_id": 15, "full_name": "…"}, "responsible_operator_id": 15,
  "token_id": null, "schedule_id": null,
  "requested_at": 1798243200, "cutoff_time": 1798243260, "completed_at": 1798246800,
  "expires_at": 1800838800,
  "progress": {"phase": "done", "messages_done": 1200, "messages_total": 1200},
  "counts": {"messages": 1200, "messages_deleted": 14, "attachments": 88},
  "bundle": {"size": 104857600, "sha256": "…"},
  "exceptions": [{"type": "attachment", "id": 911, "file_name": "plan.pdf", "reason": "file_missing"}],
  "exceptions_truncated": false,
  "deliveries": [{"destination_id": 3, "status": "delivered", "attempts": 1, "error_code": null, "next_attempt_at": null, "delivered_at": 1798250000}]
}
```

The response shows up to 100 exceptions. The manifest always lists all of them.

**Download link** response: `{"url": "https://…/compliance/download/…", "expires_at": …}`. It returns `COMPLIANCE_BUNDLE_UNAVAILABLE` unless status is `complete` or `completed_with_exceptions`. Downloads support `Range`. The response is `application/gzip`, `Content-Disposition: attachment`, `Cache-Control: private, no-store`.

**Delete** response includes `delivered_copies_remain: true` when any destination already has a copy.

## Destinations

`GET`, `POST /json/compliance/destinations`; `PATCH`, `DELETE .../{id}`; `POST .../{id}/test`.

- S3: `name`, `kind=s3`, `endpoint_url`, `region`, `bucket`, `prefix`, `addressing_style`, `access_key_id`, `secret_access_key`.
- Webhook: `name`, `kind=webhook`, `url`. The response to creation, and to a change of address, includes `signing_secret` once.

Responses otherwise never include credentials, only `has_credentials: true`. Changing the address without credentials returns `COMPLIANCE_CREDENTIALS_REQUIRED`.

**Test** writes and removes a small fixed object (S3) or sends a `test` event (webhook). Error codes, also used for deliveries: `destination_not_allowed`, `dns_failure`, `connection_failed`, `timeout`, `tls_certificate_invalid`, `redirect_refused`, `access_denied`, `bucket_not_found`, `wrong_region`, `clock_skew`, `verification_failed`, `remote_error`, `bundle_expired`, `internal_error`. The response has `error_code`, which is null on success. Saving an unusable address fails with `COMPLIANCE_DESTINATION_UNUSABLE` and the same `error_code`. A disallowed address always gives `destination_not_allowed`, whichever internal range it is in.

## Schedules

`GET`, `POST /json/compliance/schedules`; `PATCH`, `DELETE .../{id}`; `POST .../{id}/resume`.

Create takes the export scope without `end`, plus `frequency`, `mode`, `destination_ids`, `first_run_at` and `end_date`. `PATCH` accepts `frequency`, `destination_ids` and `end_date` only. An empty `end_date` removes it. A different scope needs a new schedule, since coverage belongs to a scope. `resume` takes over a paused schedule, including its paused exports and deliveries.

## Tokens

| Method and path | Who |
|---|---|
| `GET /json/compliance/tokens` | Owners and operators |
| `POST /json/compliance/tokens` | Operators. `purpose`, `expires_in_days` (1 to 365, default 90), `password` where password login is enabled |
| `DELETE /json/compliance/tokens/{id}` | Owners and operators |

Creation returns `token` once, and its `token_details`, which are the same as in the list. `COMPLIANCE_REAUTHENTICATION_REQUIRED` means a wrong password or a session older than 10 minutes. Owners who are not operators see tokens but no matter, job or custodian.

## Audit trail

`GET /json/compliance/audit_log`: filters `matter_id`, `actor_user_id`, `custodian_id`, `event_type`, `start`, `end`; paging by `before` and `limit` (max 1000); `include_routine` (default false). The response has `routine_entries_summarized` and, when it is above zero, `summaries`.

`POST /json/compliance/audit_log/export`: same filters except `include_routine`; always contains every matching entry. Returns the file described in [audit-export.md](./audit-export.md).
