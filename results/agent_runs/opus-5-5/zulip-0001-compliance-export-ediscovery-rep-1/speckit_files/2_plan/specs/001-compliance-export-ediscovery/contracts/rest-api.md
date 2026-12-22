# Contract: Compliance REST API

**Feature**: `001-compliance-export-ediscovery` | See also: [data-model.md](../data-model.md), [research.md](../research.md) R10, R13, R16

This is the planning contract. During implementation, the source of
truth becomes `zerver/openapi/zulip.yaml` (tag `compliance`), plus an
`api_docs/unmerged.d/ZF-*.md` changelog entry. Every endpoint follows
Zulip's conventions: `/api/v1` prefix, `{"result": "success", "msg": "", ...}`
responses, `JsonableError` errors with `code`, `@typed_endpoint`
parameters, and JSON-encoded list and object parameters.

## Common rules (all `/compliance/*` endpoints)

| Rule | Behavior |
|---|---|
| Feature disabled on server (FR-001) | `400 {"code": "BAD_REQUEST", "msg": "Compliance exports are not enabled on this server."}` |
| Authentication (R10) | A web session, the user's API key (Basic `email:api_key`), or a compliance credential (Basic `email:zulipcompliance_...`). Compliance credentials are rejected by **every** non-`/compliance/*` endpoint with `INVALID_API_KEY` format errors. |
| Authorization | `is_compliance_operator(user)` is required unless an endpoint says otherwise. Failure returns `403 {"code": "UNAUTHORIZED_PRINCIPAL" ...}` with the message "Insufficient permission". |
| Owner exceptions | Owners who are not operators may call `GET /compliance/credentials`, `DELETE /compliance/credentials/{id}`, and `GET /compliance/audit_log`. |
| Object lookup (FR-039) | An object that doesn't exist and an object that belongs to another realm both return the **same** `400 {"msg": "Invalid <object> ID"}`. |
| Audit (FR-040 to FR-042) | Every `POST`, `PATCH`, and `DELETE` here writes a `ComplianceAuditLog` entry with the request's credential context. Plain `GET` list and detail calls don't, except `GET /compliance/audit_log`. Refused attempts by authenticated non-operators are **not** audited, because there is no matter context and doing so would let anyone flood the log. They go to the normal server logs instead. |
| Hold confidentiality (FR-014) | No endpoint here sends events. None of these objects appear in `/register`. |

---

## Permission setting (existing endpoint)

### `PATCH /realm`
- New parameter: `can_manage_compliance_group` — a group-setting value
  (`int` group ID, or `{"direct_members": [...], "direct_subgroups": []}`).
  Only `role:nobody` or an anonymous group made only of users is
  accepted (R3).
- Only owners may change it. Otherwise the endpoint returns
  `OrganizationOwnerRequiredError`.
- Errors: `'can_manage_compliance_group' setting cannot be set to '<group>' group.`,
  `'can_manage_compliance_group' setting must contain only users.`, and
  `Guests and bots cannot manage compliance.`
- `/register` → `realm_can_manage_compliance_group`. It's present only
  when the feature is enabled on the server. The `realm` / `update_dict`
  event is sent as for other group settings.

---

## Legal holds

### `POST /compliance/holds`
| Param | Type | Required | Notes |
|---|---|---|---|
| `matter_id` | string ≤100 | yes | |
| `description` | string ≤10000 | no | |
| `custodian_ids` | int[] (1–1000) | yes | Users in this realm. Guests, bots, and deactivated users are allowed. |

→ `{"hold_id": int}`. Audit `HOLD_CREATED`.

### `GET /compliance/holds`
Query: `include_released` (bool, default false).
→ `{"holds": [Hold]}`

### `GET /compliance/holds/{hold_id}`
→ `{"hold": Hold}`

### `PATCH /compliance/holds/{hold_id}`
| Param | Type | Notes |
|---|---|---|
| `description` | string | |
| `add_custodian_ids` | int[] | |
| `remove_custodian_ids` | int[] | Removing every remaining custodian is an error. |

Refused if the hold has been released. Audit `HOLD_MODIFIED`.

### `POST /compliance/holds/{hold_id}/release`
Audit `HOLD_RELEASED`. This is idempotent: releasing an already-released
hold returns an error and writes no new entry.

**Hold object**
```json
{
  "id": 7, "matter_id": "LIT-2027-014", "description": "...",
  "created_by_user_id": 12, "date_created": 1795000000,
  "released_by_user_id": null, "date_released": null, "is_active": true,
  "custodians": [
    {"user_id": 31, "date_added": 1795000000, "added_by_user_id": 12,
     "date_removed": null, "removed_by_user_id": null}
  ]
}
```
Timestamps are UNIX seconds, as in the rest of the Zulip API.

---

## Exports

### `POST /compliance/exports`
| Param | Type | Required | Notes |
|---|---|---|---|
| `matter_id` | string ≤100 | yes | |
| `custodian_ids` | int[] (1–100) | yes | |
| `start_date` | int (UNIX ts) | no | Inclusive. |
| `end_date` | int (UNIX ts) | no | Inclusive, and must be ≥ `start_date`. |
| `channel_ids` | int[] | no | Empty or absent means the default scope (FR-021). |
| `include_direct_messages` | bool | no | Default `true`. |
| `destination_id` | int | no | |

→ `{"export_id": int}`. Audit `EXPORT_CREATED`.
Error if the realm is at `COMPLIANCE_MAX_CONCURRENT_EXPORTS_PER_REALM`.

### `GET /compliance/exports`
Query: `status` (optional string filter), `matter_id` (optional),
`anchor` / `num_before`-style pagination is **not** used. The endpoint
uses `limit` (≤1000, default 100) and `before_id`.
→ `{"exports": [Export]}`, newest first.

### `GET /compliance/exports/{export_id}`
→ `{"export": Export}`

### `DELETE /compliance/exports/{export_id}`
A queued or running job is cancelled (`EXPORT_CANCELLED`). Any other job
has its bundle deleted (`EXPORT_DELETED`). Pending deliveries are
cancelled.

### `POST /compliance/exports/{export_id}/download_url`
→ `{"url": "https://org.example.com/compliance/bundles/<token>", "manifest_url": ".../<token>?file=manifest", "expires_at": int}`.
The link lasts at most 15 minutes. Audit `DOWNLOAD_LINK_ISSUED`.
Errors: `"This export has expired."` (code `COMPLIANCE_EXPORT_EXPIRED`)
and `"This export is not available for download."`

### `GET /compliance/bundles/{token}` (not under `/api/v1`; no other auth)
- Checks the token signature, age (≤15 min), realm or subdomain match,
  export state, and that the user who requested the link is still an
  operator.
- `200` streams `application/gzip` with
  `Content-Disposition: attachment; filename="zulip-compliance-<export_id>.tar.gz"`,
  `Cache-Control: no-store`, and `X-Content-SHA256: <hex>`.
- `?file=manifest` returns `application/json`.
- An invalid or expired token returns `403` with the same body for every
  failure reason.

**Export object**
```json
{
  "id": 42, "matter_id": "LIT-2027-014",
  "status": "completed_with_exceptions",
  "progress_percent": 100,
  "requested_by_user_id": 12, "credential_type": "compliance_credential", "credential_id": 3,
  "schedule_id": null,
  "scope": {"custodian_ids": [31, 32], "start_date": 1767225600, "end_date": 1798761599,
            "channel_ids": [], "include_direct_messages": true, "incremental_since": null},
  "date_requested": 1795000000, "date_started": 1795000005, "date_completed": 1795003600,
  "snapshot_time": 1795000005, "expires_at": 1797595600,
  "bundle_available": true, "bundle_size_bytes": 123456789, "bundle_sha256": "…",
  "manifest_summary": {"message_count": 51234, "deleted_message_count": 17,
                       "attachment_count": 803, "conversation_count": 64,
                       "exception_count": 2},
  "failure_reason": null,
  "deliveries": [{"id": 9, "destination_id": 4, "destination_identity": "s3:minio.corp.example/legal/zulip",
                  "status": "succeeded", "attempt_count": 1, "last_error_code": null,
                  "last_error_detail": null, "date_succeeded": 1795003700}]
}
```
`status` is one of `queued`, `running`, `completed`,
`completed_with_exceptions`, `failed`, `cancelled`, `expired`, or
`deleted`.

---

## Delivery destinations

### `POST /compliance/destinations`
| Param | Type | Notes |
|---|---|---|
| `name` | string ≤100 | |
| `type` | `"s3"` \| `"webhook"` | |
| `config` | object | S3: `{endpoint_url, bucket, path_prefix?, region}`. Webhook: `{url}`. |
| `credentials` | object | S3 only: `{access_key_id, secret_access_key}`. |

→ `{"destination_id": int}`. For webhooks the response also includes
`"signing_secret": "<shown once>"`. Validation runs `check_delivery_url`
(errors: `"Destination URL must use HTTPS."` and
`"Destination address is not allowed."`). Audit `DESTINATION_CREATED`.

### `GET /compliance/destinations`, `GET /compliance/destinations/{id}`
→ Destination objects: `{id, name, type, config, destination_identity, has_credentials, created_by_user_id, date_created, date_updated, deactivated}`.
These **never** include secrets.

### `PATCH /compliance/destinations/{id}`
Params: `name`, `config`, `credentials` (this replaces the stored
credentials), `rotate_signing_secret` (bool; the response contains the
new secret once), and `deactivated`. Audit `DESTINATION_CHANGED`.

---

## Schedules

### `POST /compliance/schedules`
Params: `matter_id`, `custodian_ids`, `channel_ids?`,
`include_direct_messages?`, `destination_id?`, `cadence`
(`"daily"`|`"weekly"`), `weekday?` (0 = Monday), `hour_utc`, and
`start_date?`.
→ `{"schedule_id": int}`. Audit `SCHEDULE_CREATED`. The caller becomes
the owner.

### `GET /compliance/schedules`, `GET /compliance/schedules/{id}`
→ `{id, matter_id, owner_user_id, scope, destination_id, cadence, weekday, hour_utc, status: "active"|"suspended", suspended_reason, last_successful_snapshot_time, next_run_at}`

### `PATCH /compliance/schedules/{id}`
Same parameters as creation, plus `status: "active"` to resume a
suspended schedule (the caller becomes the owner). Audit
`SCHEDULE_CHANGED`.

### `DELETE /compliance/schedules/{id}`
Audit `SCHEDULE_DELETED`.

---

## Automation credentials

### `POST /compliance/credentials`
Params: `name` (≤100), and `expires_at?` (UNIX ts, which must be in the
future).
→ `{"credential_id": int, "secret": "zulipcompliance_<id>_<…>"}`. The
secret is returned **only** here. Audit `CREDENTIAL_MINTED`.
Creating credentials with a compliance credential is refused, so a
credential can't create more credentials. This requires a session or
API key. **[confirm]**

### `GET /compliance/credentials`
Operators see their own credentials. Owners see every credential in the
realm. Each entry is `{id, name, created_by_user_id, date_created, last_used, expires_at, date_revoked, revocation_reason}`.

### `DELETE /compliance/credentials/{id}`
Allowed for the creator or any owner. Audit `CREDENTIAL_REVOKED`.

---

## Audit trail

### `GET /compliance/audit_log`
Allowed for operators and owners.
| Param | Type | Notes |
|---|---|---|
| `start` / `end` | int (UNIX ts) | Required. The range may be at most 366 days. |
| `event_types` | string[] | Optional filter (Deviation 1, filterable). |
| `format` | `"json"` \| `"jsonl"` | `jsonl` streams a downloadable file (`Content-Disposition: attachment`). |

→ `{"entries": [AuditEntry]}` (json). Every call writes
`AUDIT_LOG_EXPORTED`, with the requested range in `extra_data`.

**AuditEntry**
```json
{"id": 1001, "event_time": 1795000000, "event_type": "export_created",
 "acting_user": {"id": 12, "full_name": "Vera", "delivery_email": "vera@example.com"},
 "credential_type": "compliance_credential", "credential_id": 3,
 "matter_id": "LIT-2027-014", "hold_id": null, "export_id": 42, "schedule_id": null,
 "destination_id": 4, "destination_identity": "s3:minio.corp.example/legal/zulip",
 "scope": {"custodian_ids": [31, 32], "start_date": 1767225600, "end_date": 1798761599,
           "channel_ids": [], "include_direct_messages": true},
 "outcome": "success", "extra_data": {}}
```

There are no endpoints to edit or delete audit entries (FR-043).

---

## Changes to existing behavior visible through the API

| Endpoint / command | Change |
|---|---|
| `manage.py delete_user`, and the Zulip Cloud support panel's "delete user" and "scrub realm" actions (`corporate/views/support.py`) | When the user is an active custodian, or the realm has active holds, the action is refused with `"This user's data is subject to a preservation requirement and cannot be permanently deleted."` (FR-015). Zulip has no organization-administrator API that scrubs a user or realm, so the "administrators" in US2-AS5 are server administrators and Zulip Cloud support staff. Ordinary deactivation (`DELETE /users/{id}`) is unchanged. |
| `manage.py scrub_realm` / `delete_realm` | Refused while the realm has active holds unless `--override-legal-holds` is passed. |
| Message deletion and retention endpoints | **No visible change** (FR-013). |
