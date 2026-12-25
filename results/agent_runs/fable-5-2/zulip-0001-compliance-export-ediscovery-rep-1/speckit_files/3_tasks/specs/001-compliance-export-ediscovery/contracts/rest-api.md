# Contract: Compliance REST API

All endpoints follow Zulip REST conventions: available under `/api/v1/` (HTTP
Basic with email and API key) and `/json/` (session), parameters
form-encoded with JSON-encoded values for lists and objects, responses
`{"result": "success", "msg": "", ...}` or
`{"result": "error", "msg": "...", "code": "..."}`. This document is the
source for the entries to be written in `zerver/openapi/zulip.yaml`.

The PRD's §6.5 request shapes were not available when this was written;
reconcile before the OpenAPI entries are finalized (plan, review gate 3).

## Authorization classes

| Class | Who |
|---|---|
| **operator** | A user who currently holds the compliance role |
| **operator+token** | As above, or a valid compliance token presented as `Authorization: Bearer zcx_…` (acts as its minter) |
| **operator/owner** | A compliance operator or an organization owner |
| **owner** | An organization owner |
| **link** | Whoever presents a valid download token; no other credential |

Checks common to every endpoint except the realm setting, in this order:

1. Authentication (existing behavior; deactivated users and wrong-subdomain
   requests are refused here).
2. Server setting `COMPLIANCE_EXPORT_ENABLED`. If off:
   `400`, code `COMPLIANCE_EXPORT_DISABLED`.
3. Authorization class. If it fails: `400`, code
   `COMPLIANCE_OPERATOR_REQUIRED`, message "Must be a compliance operator".
   The response is the same whatever object id was named and whether or not
   it exists.
4. Object lookup within the requester's organization. If missing, deleted
   from view, or in another organization: `400`, code `BAD_REQUEST`, message
   "Invalid compliance object ID" (one message per object type, identical
   for "other organization" and "does not exist").

A compliance token on any endpoint not marked **operator+token**, including
every non-compliance endpoint: `401`, code `UNAUTHORIZED`.

Rate limiting: the existing per-user API limits apply to all endpoints,
including token requests (counted against the minter).

## Role

### `PATCH /realm` (existing endpoint)

New parameter `can_manage_compliance_group` (group-setting value, see
`api_docs/group-setting-values.md`). **owner** only; others get the existing
owner-required error.

Accepted values: the Nobody system group id, or
`{"direct_members": [user ids], "direct_subgroups": []}` where every member
is an active, non-guest, human user of the organization. Anything else is
rejected with a validation error.

The setting is also reported in `POST /register` (`realm_can_manage_compliance_group`)
and in `realm` `update_dict` events, like other realm group settings, and its
configuration appears in `server_supported_permission_settings`.

Audit: `COMPLIANCE_ROLE_MEMBERSHIP_CHANGED` with `added_user_ids` and
`removed_user_ids`, in addition to the existing realm property change record.

## Holds

### `POST /compliance/holds` — **operator**

| Parameter | Type | Required | Notes |
|---|---|---|---|
| `matter_reference` | string, 1 to 200 chars | yes | |
| `custodian_ids` | JSON list of integers | yes | Non-empty after de-duplication; all in the organization |

Response: `{"id": 12}`. Audit: `COMPLIANCE_HOLD_PLACED`.

### `GET /compliance/holds` — **operator**

Optional `status`: `active` or `released`.

Response:

```json
{
  "holds": [
    {
      "id": 12,
      "matter_reference": "LIT-2027-014",
      "custodian_ids": [8, 9, 11],
      "placed_by": 5,
      "placed_at": 1798761600,
      "released_by": null,
      "released_at": null
    }
  ]
}
```

No audit record.

### `POST /compliance/holds/{hold_id}/release` — **operator**

Response: success. Releasing an already released hold is an error
("Hold already released"). Audit: `COMPLIANCE_HOLD_RELEASED`.

## Export jobs

### `POST /compliance/exports` — **operator+token**

| Parameter | Type | Required | Notes |
|---|---|---|---|
| `custodian_ids` | JSON list of integers | yes | Non-empty after de-duplication; all in the organization |
| `date_range_start` | integer (UNIX seconds) | no | Inclusive |
| `date_range_end` | integer (UNIX seconds) | no | Exclusive; must be after start. A range entirely in the future is rejected |
| `channel_ids` | JSON list of integers | no | All in the organization. Narrows scope only |
| `include_direct_messages` | boolean | no | Default `true` without `channel_ids`, `false` with |
| `matter_reference` | string, up to 200 chars | no | |
| `delivery` | JSON object | no | See below |
| `schedule` | JSON object | no | `{"frequency_days": 7}`; 1 to 365. Requires `delivery`. Not allowed with a token |

`delivery` object, bucket push:

```json
{
  "type": "s3",
  "endpoint_url": "https://objects.example.com",
  "region": "us-east-1",
  "bucket": "legal-review",
  "key_prefix": "zulip/",
  "access_key_id": "…",
  "secret_access_key": "…"
}
```

`delivery` object, completion notice:

```json
{"type": "notice", "url": "https://review.example.com/hooks/zulip"}
```

Response:

```json
{
  "id": 41,
  "schedule_id": 3,
  "delivery_signing_secret": "…"
}
```

`schedule_id` is present only when `schedule` was given.
`delivery_signing_secret` is present only for `notice` delivery and is never
returned again.

Errors, with no job created in any case: unknown or foreign custodian or
channel ("Invalid user ID" / "Invalid channel ID", the same message for
both causes); empty custodian list; invalid date range; destination not
allowed (code `COMPLIANCE_DESTINATION_NOT_ALLOWED`, no detail about what it
resolved to); daily request cap reached (code `RATE_LIMIT_HIT`); estimated
size over the server ceiling.

Audit: `COMPLIANCE_EXPORT_CREATED`, and `COMPLIANCE_SCHEDULE_CREATED` when a
schedule was created. A request that fails authorization is recorded as
`COMPLIANCE_REQUEST_REFUSED` with `refused_action: "create_export"`.

### `GET /compliance/exports` — **operator+token**

Optional `status`, `matter_reference`, `schedule_id`; `anchor` and `limit`
(default 100, max 1000), newest first.

Response: `{"exports": [<job>, …]}`. No audit record.

Job object:

```json
{
  "id": 41,
  "status": "delivered",
  "requested_by": 5,
  "compliance_token_id": null,
  "schedule_id": 3,
  "matter_reference": "LIT-2027-014",
  "custodian_ids": [8, 9, 11],
  "channel_ids": [],
  "include_direct_messages": true,
  "date_range_start": 1796083200,
  "date_range_end": 1798761600,
  "destination": {
    "type": "s3",
    "endpoint_url": "https://objects.example.com",
    "region": "us-east-1",
    "bucket": "legal-review",
    "key_prefix": "zulip/"
  },
  "date_requested": 1798761700,
  "date_started": 1798761705,
  "date_completed": 1798762300,
  "date_delivered": 1798762360,
  "date_failed": null,
  "date_deleted": null,
  "bundle_expires_at": 1801354300,
  "failure_reason": null,
  "delivery_failure_category": null,
  "delivery_attempts": 1,
  "sha256sum_hex": "…",
  "tarball_size_bytes": 1048576,
  "result": {
    "message_count": 1840,
    "channel_message_count": 1500,
    "direct_message_count": 340,
    "deleted_message_count": 12,
    "attachment_count": 27,
    "empty": false,
    "out_of_scope_channel_ids": [],
    "not_included": []
  }
}
```

`status` is one of `waiting`, `running`, `completed`, `failed`, `delivered`,
`delivery_failed`, `expired`, `deleted`. `destination` never contains
credentials. `failure_reason` and `delivery_failure_category` are fixed
codes. Deleted jobs remain listed with `status: "deleted"` and no bundle
fields.

### `GET /compliance/exports/{job_id}` — **operator+token**

Response: `{"export": <job>}`. No audit record.

### `DELETE /compliance/exports/{job_id}` — **operator+token**

Allowed in every state except `deleted`. Stops pending work at the next
phase boundary, removes the bundle and one-off destination credentials, and
invalidates issued download links. Audit: `COMPLIANCE_EXPORT_DELETED`.

### `POST /compliance/exports/{job_id}/download` — **operator+token**

Only when `status` is `completed`, `delivered`, or `delivery_failed`;
otherwise error "No bundle is available for this export".

Response:

```json
{
  "url": "https://example.zulipchat.com/compliance/exports/bundle/<token>",
  "expires_at": 1798763000
}
```

`expires_at` is at most 300 seconds ahead. Audit:
`COMPLIANCE_EXPORT_DOWNLOAD_LINK_ISSUED`. A request that fails authorization
is recorded as `COMPLIANCE_REQUEST_REFUSED` with
`refused_action: "download_export"`.

### `GET /compliance/exports/bundle/{token}` — **link**

Not under `/api/v1` or `/json`. Returns the decrypted tarball as
`application/gzip` with `Content-Disposition: attachment` and
`Cache-Control: no-store`.

Returns `404` with no body detail when the token is malformed, expired,
issued for another organization's host, or its job is no longer in a
downloadable state, or the server setting is off. All of these are
indistinguishable to the caller.

## Schedules

### `GET /compliance/export_schedules` — **operator**

Response:

```json
{
  "schedules": [
    {
      "id": 3,
      "status": "active",
      "suspended_reason": null,
      "owner": 5,
      "matter_reference": "LIT-2027-014",
      "custodian_ids": [8, 9, 11],
      "channel_ids": [],
      "include_direct_messages": true,
      "frequency_days": 7,
      "destination": {"type": "s3", "endpoint_url": "…", "region": "…", "bucket": "…", "key_prefix": "…"},
      "last_successful_run_end": 1798761600,
      "next_run_at": 1799366400,
      "date_created": 1798156800
    }
  ]
}
```

### `POST /compliance/export_schedules/{schedule_id}/take_over` — **operator**

Makes the requester the owner and returns a suspended schedule to `active`.
The stored destination, including its credentials, is kept; the requester
never sees the credentials. Audit: `COMPLIANCE_SCHEDULE_TAKEN_OVER`.

### `DELETE /compliance/export_schedules/{schedule_id}` — **operator**

Removes the schedule's destination credentials; past jobs are unaffected.
Audit: `COMPLIANCE_SCHEDULE_DELETED`.

## Tokens

### `POST /compliance/tokens` — **operator**

| Parameter | Type | Required | Notes |
|---|---|---|---|
| `description` | string, up to 100 chars | no | |
| `expires_in_days` | integer, 1 to 365 | no | Default 90; capped by `COMPLIANCE_TOKEN_MAX_LIFETIME_DAYS` |

Response: `{"id": 7, "token": "zcx_7_…", "expires_at": 1806537600}`. The
`token` value is never returned again. Audit: `COMPLIANCE_TOKEN_MINTED`.

### `GET /compliance/tokens` — **operator/owner**

Response:

```json
{
  "tokens": [
    {
      "id": 7,
      "description": "governance platform",
      "minted_by": 5,
      "date_created": 1798761600,
      "last_used": 1798848000,
      "expires_at": 1806537600,
      "revoked_at": null,
      "revoked_by": null,
      "status": "active"
    }
  ]
}
```

Includes revoked and expired tokens. `status` is `active`, `revoked`,
`expired`, or `suspended` (minter currently lacks the role or is
deactivated).

### `DELETE /compliance/tokens/{token_id}` — the minter or an **owner**

Revokes the token. Another operator who is neither the minter nor an owner
gets the "Invalid compliance object ID" error. Audit:
`COMPLIANCE_TOKEN_REVOKED`.

## Audit trail

### `GET /compliance/audit_log` — **operator/owner**

| Parameter | Type | Notes |
|---|---|---|
| `start`, `end` | integer (UNIX seconds) | Event time range |
| `matter_reference` | string | Exact match |
| `actor_id` | integer | Acting user |
| `event_types` | JSON list of strings | Names from the list below |
| `anchor` | integer | Return records with ids below this; omit for newest |
| `limit` | integer | Default 100, max 1000 |

Response:

```json
{
  "audit_records": [
    {
      "id": 90412,
      "event_type": "export_created",
      "event_time": 1798761700,
      "acting_user_id": 5,
      "compliance_token_id": 7,
      "matter_reference": "LIT-2027-014",
      "job_id": 41,
      "custodian_ids": [8, 9, 11],
      "channel_ids": [],
      "include_direct_messages": true,
      "date_range_start": 1796083200,
      "date_range_end": 1798761600,
      "destination": {"type": "s3", "endpoint_url": "https://objects.example.com", "bucket": "legal-review"}
    }
  ],
  "found_oldest": false
}
```

`event_type` values: `role_membership_changed`, `hold_placed`,
`hold_released`, `export_created`, `export_completed`, `export_failed`,
`export_delivered`, `export_delivery_failed`, `download_link_issued`,
`export_deleted`, `bundle_expired`, `schedule_created`,
`schedule_suspended`, `schedule_taken_over`, `schedule_deleted`,
`token_minted`, `token_revoked`, `token_expired`, `request_refused`.

Only compliance event types are returned. Keys that do not apply to a record
are omitted. Reading the audit trail writes no record. There is no endpoint
that modifies or deletes records.

## Which requests write audit records

| Request | Record |
|---|---|
| List or read holds, jobs, schedules, tokens, audit trail | none (FR-047) |
| Every state-changing request above | exactly one, plus `schedule_created` where noted |
| Background transitions (completed, failed, delivered, delivery failed, expired, schedule suspended, token expired) | exactly one each |
| Refused create-export or download request | one `request_refused` |

## Events

No real-time events are sent for holds, jobs, schedules, tokens, or audit
records. The only event is the existing `realm` update for the role setting.
