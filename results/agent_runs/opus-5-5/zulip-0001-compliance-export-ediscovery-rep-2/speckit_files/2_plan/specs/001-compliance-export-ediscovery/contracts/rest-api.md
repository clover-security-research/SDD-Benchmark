# Contract: Compliance REST API

**Feature**: `001-compliance-export-ediscovery`

These endpoints are documented in `zerver/openapi/zulip.yaml` under a
new `compliance` tag, with a new `api_docs` section and an
`api_docs/changelog.md` entry. They follow the double-entry changelog
process in `.claude/rules/api-changelog.md`. All of them are new in
the same feature level, **FL N**, which `tools/merge-api-changelogs`
assigns.

Routes are registered in `zproject/urls.py` with `rest_path(...)`.
Every route except `/compliance/bundles/<token>` and the token-management
routes is wrapped as `(view, {"allow_compliance_token"})`.

## Common rules

The rules below are checked in this order:

1. **Feature flag**: if `settings.COMPLIANCE_FEATURES_ENABLED` is false,
   the response is `400 {"code": "COMPLIANCE_FEATURES_DISABLED"}`.
2. **Authentication**: a session (`/json`), an API key, or a compliance
   token (`/api`) with HTTP Basic `email:zcmp_...`, where the route
   allows it.
3. **Authorization**: the requester must be in
   `realm.can_access_compliance_features_group`. Otherwise the response
   is `400 {"code": "UNAUTHORIZED_PRINCIPAL"}` with the message
   "Insufficient permission". This uses the existing error class for
   permission failures.
   - Exceptions: owners may call `GET /compliance/audit_log`,
     `GET /compliance/audit_log/export`, `GET /compliance/tokens`, and
     `DELETE /compliance/tokens/{id}` (FR-003).
   - Administrators get no exceptions (US1 scenario 5).
4. **Object lookup**: any `{id}` that is missing *or* belongs to
   another realm returns `404 {"code": "NOT_FOUND"}` with the same
   message for each resource type (FR-029 and R12).
5. **Audit**: the audit event written by each endpoint is listed
   below. With a compliance token, `acting_user` is the owner and
   `extra_data.actor_token_id` is set. Token GET requests that are not
   data-access only increment `ComplianceTokenDailyUsage`.
6. **No client events**: these endpoints never call `send_event`.
7. **Rate limiting**: the standard per-user API rate limits apply.
   Export creation also has an extra per-realm limit (for example, 20
   per hour). It reuses the `export_realm` rate-limit pattern in
   `zerver/views/realm_export.py`.

Parameters use `@typed_endpoint`. Timestamps are ISO 8601 UTC strings
in requests and UNIX timestamps (integer seconds) in responses, which is
consistent with other Zulip APIs.

---

## Legal holds

### `POST /compliance/legal_holds`

| Param | Type | Required | Notes |
|---|---|---|---|
| `matter` | string (1–100) | yes | |
| `custodian_ids` | int[] (≥1) | yes | Same realm only. Guests, bots, and deactivated users are allowed. |

Response `200`: `{"result":"success","legal_hold": LegalHold}`.

Errors: `"Invalid user ID: {id}"` (for other-realm or unknown IDs),
`"Matter must be 1–100 characters."`, `"At least one custodian is
required."`.

Audit: `COMPLIANCE_LEGAL_HOLD_CREATED`.

### `GET /compliance/legal_holds`

Query: `include_released` (bool, default `false`).

Response: `{"legal_holds": [LegalHold]}`.

### `GET /compliance/legal_holds/{legal_hold_id}`

Response: `{"legal_hold": LegalHold}`.

### `PATCH /compliance/legal_holds/{legal_hold_id}`

| Param | Type | Notes |
|---|---|---|
| `add_custodian_ids` | int[] | |
| `remove_custodian_ids` | int[] | The hold must keep at least one custodian, so removing them all is an error. To end the hold, use release. |

Errors: the hold is released (`"Legal hold has been released."`), or
the ID is invalid.

Audit: `COMPLIANCE_LEGAL_HOLD_CUSTODIANS_ADDED` and/or
`COMPLIANCE_LEGAL_HOLD_CUSTODIANS_REMOVED`. Removing custodians triggers
protection recomputation (R2.4).

### `POST /compliance/legal_holds/{legal_hold_id}/release`

Idempotency: releasing a hold that is already released is an error,
`"Legal hold has already been released."`.

Audit: `COMPLIANCE_LEGAL_HOLD_RELEASED`.

**`LegalHold` object**

```json
{
  "id": 7,
  "matter": "LIT-2027-014",
  "custodians": [{"user_id": 12, "date_added": 1798761600, "added_by_user_id": 4}],
  "removed_custodians": [{"user_id": 15, "date_added": 1798761600, "date_removed": 1799000000}],
  "created_by_user_id": 4,
  "created_by_token_id": null,
  "date_created": 1798761600,
  "released_by_user_id": null,
  "date_released": null
}
```

---

## Delivery destinations

### `POST /compliance/destinations`

| Param | Type | Required | Notes |
|---|---|---|---|
| `name` | string (1–100) | yes | |
| `type` | `"webhook"` \| `"s3"` | yes | |
| `url` | string | yes | Must be HTTPS. Validated against the SSRF rules (R6). |
| `s3_bucket`, `s3_region` | string | if `type="s3"` | |
| `s3_path_prefix` | string | no | |
| `s3_access_key_id`, `s3_secret_access_key` | string | if `type="s3"` | Write-only. |
| `webhook_signing_secret` | string (≥32) | no | Write-only. If omitted, the server generates one and returns it **once** as `generated_webhook_signing_secret`. |

Errors:

- `"Destination URL must use HTTPS."`
- `"Destination host resolves to a disallowed address."` The message
  includes no resolved IPs, so the endpoint cannot be used to probe
  internal DNS.
- missing S3 fields

Audit: `COMPLIANCE_DESTINATION_CREATED`.

### `GET /compliance/destinations`

Response: `{"destinations": [Destination]}`.

### `PATCH /compliance/destinations/{destination_id}`

Accepts the same fields as `POST`. Credentials can only be replaced.

Audit: `COMPLIANCE_DESTINATION_CHANGED`.

### `DELETE /compliance/destinations/{destination_id}`

Soft-deactivates the destination. This fails if an active or paused
schedule uses it.

Audit: `COMPLIANCE_DESTINATION_DELETED`.

**`Destination` object** (it never contains credentials; FR-024 and
US4 scenario 5):

```json
{"id": 3, "name": "Review platform", "type": "s3",
 "url": "https://minio.example.com", "s3_bucket": "ediscovery", "s3_region": "us-east-1",
 "s3_path_prefix": "zulip/", "has_credentials": true,
 "created_by_user_id": 4, "date_created": 1798761600}
```

---

## Exports

### `POST /compliance/exports`

| Param | Type | Required | Notes |
|---|---|---|---|
| `matter` | string (0–100) | no | |
| `custodian_ids` | int[] (≥1) | yes | |
| `start` / `end` | ISO 8601 UTC | no | `start` is inclusive and `end` is exclusive. If both are given, `start < end`. |
| `channel_ids` | int[] | no | If omitted, all channels in scope are covered (FR-13). |
| `include_direct_messages` | bool | no | Defaults to `true`. It is ignored, and treated as `true`, when `channel_ids` is omitted. |
| `destination_id` | int | no | Delivers the bundle on completion. |

Response: `{"id": 42}`. The job is queued in the
`deferred_work_high_latency` queue with `queue_event_on_commit`.

Errors are returned before any job is created (spec edge cases):
empty or inverted range, unknown channel, zero custodians,
other-realm custodian, invalid destination.

Audit: `COMPLIANCE_EXPORT_CREATED`.

### `GET /compliance/exports`

Query: `matter` (optional filter), `include_deleted` (default `false`).

Response: `{"exports": [ExportSummary]}`, containing only the
requester's realm (US5 scenario 1).

### `GET /compliance/exports/{export_id}`

Response: `{"export": Export}`, which includes the full `manifest` once
the job is complete.

### `POST /compliance/exports/{export_id}/download_url`

The job must be `completed` with `bundle_state=available`. Otherwise
the response is `"Export bundle is not available."`.

Response: `{"url": "/compliance/bundles/<signed>", "expires_at": 1798762500}`.
The URL is relative to the realm's host. It expires in
`COMPLIANCE_DOWNLOAD_LINK_SECONDS` (≤ 900).

Audit: `COMPLIANCE_EXPORT_DOWNLOAD_URL_ISSUED`.

### `DELETE /compliance/exports/{export_id}`

If the job is `queued`, it is cancelled. If it is `running`, deletion
is refused with `"Export is still running."`. If it is `completed` or
`failed`, any bundle is removed from storage, `status` becomes
`deleted`, and `bundle_state` becomes `deleted`.

Audit: `COMPLIANCE_EXPORT_DELETED`.

### `GET /compliance/bundles/{signed_token}`  *(unauthenticated; signature is the credential)*

The signature, the age (≤ 900 s), the bundle hash, the realm (which
must match the subdomain), and `bundle_state=available` are all
checked. The response is `200` with a streamed
`application/gzip` body and `Content-Disposition: attachment;
filename="zulip-compliance-export-<realm>-<id>.tar.gz"`.

Every failure returns the same `404`.

Audit: `COMPLIANCE_EXPORT_BUNDLE_FETCHED`.

Headers on the response: `Cache-Control: no-store` and
`Referrer-Policy: no-referrer`.

**`Export` object**

```json
{
  "id": 42, "matter": "LIT-2027-014",
  "scope": {"custodian_ids": [12, 13], "start": 1767225600, "end": 1798761600,
            "channel_ids": null, "include_direct_messages": true, "changed_since": null},
  "authority": "compliance",
  "status": "completed",              // queued | running | completed | failed | deleted
  "failure_reason": null,
  "progress_percent": 100,
  "bundle_state": "available",        // none | available | expired | deleted
  "bundle_size_bytes": 81234567,
  "bundle_sha256": "…",
  "date_bundle_expires": 1801353600,
  "delivery_status": "delivered",     // not_requested | pending | delivered | delivery_failed
  "destination": {"id": 3, "name": "Review platform", "type": "s3", "host": "minio.example.com"},
  "delivery_attempts": [{"attempt_number": 1, "scheduled_time": 1798761900, "outcome": "success", "error_summary": null}],
  "schedule_id": null,
  "created_by_user_id": 4, "created_by_token_id": null,
  "date_created": 1798761600, "date_started": 1798761605, "date_completed": 1798762100,
  "manifest": { /* see bundle-format.md#compliance_manifestjson */ }
}
```

`ExportSummary` contains the same fields without `manifest` and
`delivery_attempts`. It adds `manifest_summary`
(`{"message_count", "conversation_count", "attachment_count",
"user_count", "excluded_item_count"}`).

---

## Schedules

### `POST /compliance/schedules`

| Param | Type | Required |
|---|---|---|
| `matter` | string (1–100) | yes |
| `custodian_ids`, `channel_ids`, `include_direct_messages` | as in exports | `custodian_ids` is required |
| `frequency` | `"daily"` \| `"weekly"` | yes |
| `destination_id` | int | yes |

Audit: `COMPLIANCE_SCHEDULE_CREATED`.

### `GET /compliance/schedules`

Response: `{"schedules": [Schedule]}`.

### `PATCH /compliance/schedules/{schedule_id}`

`state` can be `"active"`, `"paused"`, or `"cancelled"`. `frequency`
and `destination_id` can also be changed. A cancelled schedule cannot
be changed.

Audit: `COMPLIANCE_SCHEDULE_CHANGED`.

**`Schedule` object**: `{id, matter, scope, frequency, state,
destination, next_run_time, last_successful_run_end, created_by_user_id,
date_created}`.

---

## Compliance tokens

These routes do **not** accept a compliance token, so a token cannot
mint or revoke tokens.

### `POST /compliance/tokens`

Operators only. Param: `name` (1–100).

Response: `{"id": 9, "token": "zcmp_…", "token_prefix": "zcmp_AbCdEfGh"}`.
The secret is returned once.

Audit: `COMPLIANCE_TOKEN_CREATED`.

### `GET /compliance/tokens`

Operators and owners. Returns all of the realm's tokens:
`{"tokens": [{id, name, token_prefix, owner_user_id, date_created,
last_used, revoked_at, revoked_by_user_id, status}]}`. `status` is
`active`, `revoked`, `inactive_owner_deactivated`, or
`inactive_owner_not_operator`.

### `DELETE /compliance/tokens/{token_id}`

Allowed for the token's owner, if they are still an operator, and for
any realm owner.

Audit: `COMPLIANCE_TOKEN_REVOKED`.

---

## Audit trail

### `GET /compliance/audit_log`

Operators and owners.

| Query | Type | Notes |
|---|---|---|
| `anchor` | int \| `"newest"` | Paginates by `RealmAuditLog.id`. |
| `num_before` | int ≤ 1000 | |
| `matter` | string | Exact match on `extra_data.matter`. |
| `event_types` | string[] | Names such as `"compliance_legal_hold_created"`. |
| `actor_type` | `"user"` \| `"token"` \| `"all"` | Defaults to `all`. |
| `include_polling_summaries` | bool | Defaults to `true`. |
| `start` / `end` | ISO 8601 | |

Response:

```json
{"entries": [
  {"id": 9912, "event_type": "compliance_export_created", "event_time": 1798761600,
   "actor": {"type": "token", "user_id": 4, "email": "vera@example.com", "token_id": 9, "token_prefix": "zcmp_AbCdEfGh"},
   "matter": "LIT-2027-014",
   "scope": {...}, "destination": {...} ,
   "details": {"export_id": 42}},
  {"id": null, "event_type": "compliance_token_polling_summary", "event_time": 1798761600,
   "actor": {"type": "token", ...}, "details": {"date": "2027-01-01", "read_request_count": 288}}
 ],
 "found_oldest": false}
```

### `GET /compliance/audit_log/export`

Takes the same filters, without pagination. The response is a
downloadable `application/x-ndjson` file
(`Content-Disposition: attachment`), with one JSON entry per line in the
same shape as above (US7 scenario 2).

It is generated synchronously, with an upper bound of 100k entries, and
returns an error asking the caller to narrow the filters if the bound is
exceeded. **[review]** An asynchronous version can follow if audit
volume requires it.

---

## Changes to existing endpoints

- `POST /register`: new top-level `server_compliance_features_enabled`
  (bool) and realm field `realm_can_access_compliance_features_group`
  (group-setting value).
- `PATCH /realm`: accepts `can_access_compliance_features_group`, from
  owners only (`OrganizationOwnerRequiredError`). It is rejected when
  the feature is off, and rejected when the value includes subgroups.
- `POST /realm/deactivate` (owners), when `deletion_delay_days` would
  schedule permanent deletion of the organization: refused while any
  hold in the realm is active, with
  `{"code": "LEGAL_HOLD_ACTIVE", "msg": "This organization's data is subject to a legal hold and cannot be scheduled for deletion."}`.
  Deactivating without scheduled deletion is still allowed.
- Non-API hard-delete paths (`manage.py delete_user`, `delete_realm`,
  `scrub_realm`, the `scrub_deactivated_realm` worker, and
  `delete_expired_demo_organizations`) raise or log the same
  `LegalHoldActiveError` (R2.6).
- `DELETE /users/me` and administrator deactivation of a user are
  **unchanged**. They only deactivate, and any messages they delete go
  through the archive, which is hold-aware. In current Zulip, no API
  path that a custodian can reach performs a hard delete. So a custodian
  can never observe a hold through an error (FR-008). The test
  `test_custodian_cannot_observe_hold` enforces this.
