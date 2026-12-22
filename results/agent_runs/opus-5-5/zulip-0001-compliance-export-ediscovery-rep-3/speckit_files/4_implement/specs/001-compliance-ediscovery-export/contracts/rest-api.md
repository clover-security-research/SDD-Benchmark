# Contract: Compliance REST API

All endpoints are registered with `rest_path(...)` in `zproject/urls.py`, so they are
served at both `/json/...` (web session) and `/api/v1/...` (HTTP Basic). They are
documented in `zerver/openapi/zulip.yaml` with
`**Changes**: New in Zulip 14.0 (feature level ZF-xxxxxx).`

Endpoints marked **[T]** carry the `allow_compliance_token` view flag. On `/api/v1`,
they also accept `Authorization: Basic base64(email:zcompliance_…)`.

## Common rules

| Rule | Behavior |
|---|---|
| Feature switch off (`compliance_features_enabled(realm)` false) | `404 {"result":"error","code":"NOT_FOUND","msg":"Feature not available"}` |
| Caller not in `can_manage_compliance_group` (and not an owner on owner-readable endpoints) | `403 {"code":"UNAUTHORIZED_PRINCIPAL", "msg":"Insufficient permission"}` |
| Compliance token used on a non-compliance endpoint | `401 INVALID_API_KEY` (rejected by the api-key format check) |
| Unknown or other-realm id | `400 {"code":"BAD_REQUEST","msg":"Invalid {hold|export|schedule|token|user|channel} ID"}`, identical in both cases |
| Rate limits | Domains `compliance_read`, `compliance_write`, `compliance_export_create`, `compliance_download`. `429 RATE_LIMIT_HIT` with `Retry-After`. |
| Audit | Every state-changing call writes exactly one `ComplianceAuditLog` row in the same transaction. GET calls write none, except where noted. |

"Owner (read)" means organization owners may call the endpoint read-only for
oversight (FR-012, FR-041, FR-046) even when they are not operators.

---

## Capabilities

### `GET /compliance/capabilities`  [T]

Who: any authenticated user in a realm with the feature enabled.

```json
{"result":"success","msg":"","can_manage_compliance":true,"is_owner_oversight":false,
 "limits":{"download_link_seconds":900,"bundle_expiry_days":30,"delivery_max_attempts":5}}
```

---

## Legal holds

### `POST /compliance/holds`  [T] — operator

| Param | Type | Required |
|---|---|---|
| `matter_id` | string ≤200, non-empty | yes |
| `custodian_ids` | JSON int[] (≥1, realm users, active or deactivated, bots allowed) | yes |
| `description` | string | no |

→ `{"hold": Hold}`. Audit: `HOLD_CREATED`. The server also runs
`rehome_held_archived_messages` synchronously (batched).

### `GET /compliance/holds`  [T] — operator; owner (read)

| Query | Type |
|---|---|
| `status` | `active` \| `released` \| `all` (default `all`) |

→ `{"holds": Hold[]}`. Owners who are not operators get
`{"holds":[{"id","matter_id","status","date_created"}]}`, with no custodians.

### `GET /compliance/holds/{hold_id}`  [T] — operator

→ `{"hold": Hold}`

### `POST /compliance/holds/{hold_id}/release`  [T] — operator

→ `{"hold": Hold}`. Audit: `HOLD_RELEASED`. Releasing an already released hold
returns `400 "Hold already released"`.

**Hold object**:

```json
{"id":12,"matter_id":"LIT-2027-014","description":"","status":"active",
 "custodian_ids":[9,10],"created_by":{"user_id":5},"date_created":1795000000,
 "released_by":null,"date_released":null}
```

---

## Exports

### `POST /compliance/exports`  [T] — operator

| Param | Type | Required | Notes |
|---|---|---|---|
| `matter_id` | string | yes, unless `hold_id` given | |
| `hold_id` | int | no | Defaults `matter_id`; custodians default to the hold's. |
| `custodian_ids` | JSON int[] | yes, unless `hold_id` | |
| `start` / `end` | ISO-8601 date or datetime (UTC) | no | Inclusive. A date-only `end` means 23:59:59.999999. |
| `channel_ids` | JSON int[] | no | Omitted means all channels. |
| `include_direct_messages` | bool | no (default `true`) | **Required** when `channel_ids` is given (spec US3 scenario 3). |
| `delivery` | JSON Delivery | no | See below. |

Errors:
- `"At least one custodian is required"`
- `"End must not be before start"`
- `"Start must not be in the future"`

→ `{"export": Export}` with state `queued`. Audit: `EXPORT_CREATED`, with scope and
redacted destination. Rate domain: `compliance_export_create`.

**Delivery** (write shape):

```json
{"type":"webhook","url":"https://grc.example.com/zulip-hook"}
{"type":"s3","endpoint_url":"https://s3.eu-west-1.amazonaws.com","region":"eu-west-1",
 "bucket":"legal-review","path_prefix":"zulip/LIT-2027-014/",
 "credentials":{"access_key_id":"…","secret_access_key":"…","session_token":null}}
```

For `webhook`, the response includes `"webhook_signing_secret": "…"` **once**.

### `GET /compliance/exports`  [T] — operator

| Query | Type |
|---|---|
| `matter_id` | string |
| `state` | string |
| `anchor` | int |
| `limit` | int ≤ 200 |

→ `{"exports": Export[]}`, realm-scoped only. Not audited.

### `GET /compliance/exports/{export_id}`  [T] — operator

→ `{"export": Export}`, including `manifest` when succeeded. Not audited (FR-040).

### `POST /compliance/exports/{export_id}/download_url`  [T] — operator

→ `{"url": "/compliance/exports/bundle/<signed-token>", "expires_at": 1795000900}`.

- Requires state `succeeded` and a bundle present.
- Audit: `BUNDLE_DOWNLOAD_LINK_ISSUED` (FR-040: downloads are always audited).
- Rate domain: `compliance_download`.

### `GET /compliance/exports/bundle/<token>` — unauthenticated, signed

- Not under `/json` or `/api`. Registered with `path()` like
  `serve_file_unauthed_from_token`.
- Token: `TimestampSigner(salt="compliance_bundle")`, max age 900 s, bound to
  `{job, realm, nonce}`. The job is re-loaded and checked.
- S3: `302` to a presigned GET with a 60 s expiry.
- Local: `X-Accel-Redirect` to `/internal/local/uploads/compliance_exports/...`.
- Invalid or expired links, deleted jobs, and expired bundles all return
  `404 "Invalid or expired link"` (US5 scenario 4).

### `DELETE /compliance/exports/{export_id}`  [T] — operator

- Removes the bundle and delivery credentials, rotates the nonce, sets state
  `deleted` (or `cancel_requested` when running). Audit rows are kept (FR-037).
- Audit: `BUNDLE_DELETED`.

**Export object**:

```json
{"id":81,"matter_id":"LIT-2027-014","hold_id":12,"schedule_id":null,
 "scope":{"custodian_ids":[9,10],"channel_ids":null,"include_direct_messages":true,
          "start":"2027-01-01T00:00:00Z","end":"2027-03-31T23:59:59.999999Z","changed_since":null},
 "state":"succeeded","progress":{"phase":"done","done":4210,"total":4210},
 "failure_reason":null,
 "created_by":{"user_id":5,"credential_type":"compliance_token","token_id":3},
 "date_requested":1795000000,"date_finished":1795000420,"expires_at":1797592420,
 "bundle":{"size_bytes":10485760,"sha256":"…"},
 "delivery":{"type":"s3","endpoint_url":"…","region":"…","bucket":"…","path_prefix":"…",
             "credentials_set":true,"state":"delivered",
             "attempts":[{"attempt":1,"time":1795000430,"succeeded":true,"error":null}]},
 "manifest": {"…": "see bundle-format.md#manifest"}}
```

The `delivery` object never contains credential values.

---

## Export schedules

### `POST /compliance/export_schedules`  [T] — operator

Params:
- `matter_id`, `hold_id?`
- `custodian_ids`, `channel_ids?`, `include_direct_messages`
- `start?` (lower bound for the first run)
- `frequency` (`daily` | `weekly` | `monthly`)
- `delivery?`

→ `{"schedule": Schedule}`. Audit: `SCHEDULE_CREATED`.

### `GET /compliance/export_schedules`  [T] — operator → `{"schedules": Schedule[]}`

### `PATCH /compliance/export_schedules/{schedule_id}`  [T] — operator

Params:
- `state` (`active` | `paused`). `active` from `suspended` is not allowed here; use
  the confirm endpoint.
- `frequency`, `channel_ids`, `include_direct_messages`, `custodian_ids`
- `delivery`, which replaces the destination. Credentials are write-only.

Audit: one of `SCHEDULE_UPDATED`, `SCHEDULE_PAUSED`, or `SCHEDULE_RESUMED`.

### `POST /compliance/export_schedules/{schedule_id}/confirm`  [T] — operator

Reactivates a `suspended` schedule. The caller becomes the owning operator.
Audit: `SCHEDULE_CONFIRMED`.

### `DELETE /compliance/export_schedules/{schedule_id}`  [T] — operator

Deletes the schedule and its destination credentials. Audit: `SCHEDULE_DELETED`.

**Schedule object**:

```json
{"id":4,"matter_id":"LIT-2027-014","hold_id":12,"frequency":"weekly","state":"suspended",
 "suspended_reason":"creator_lost_permission","scope":{…},"owner_user_id":5,
 "last_successful_cutoff":1795000000,"next_run_at":1795604800,"delivery":{…redacted…}}
```

---

## Audit trail

### `GET /compliance/audit_log`  [T] — operator; owner (read)

| Query | Type |
|---|---|
| `matter_id` | string |
| `acting_user_id` | int |
| `token_id` | int |
| `credential_type` | string |
| `event_types` | JSON string[] |
| `start` / `end` | ISO-8601 |
| `anchor` | int, entry id |
| `limit` | int ≤ 1000 |

→ `{"entries": AuditEntry[], "found_oldest": bool}`. Not audited.

### `GET /compliance/audit_log/export`  [T] — operator; owner (read)

- Same filters as the list endpoint. Returns a streamed `application/x-ndjson`
  attachment.
- Audit: `AUDIT_LOG_EXPORTED`, which records the filters.

**AuditEntry**:

```json
{"id":991,"event_type":"export_created","event_time":1795000000,
 "acting_user_id":5,"credential_type":"compliance_token","token_id":3,
 "matter_id":"LIT-2027-014","hold_id":12,"export_id":81,"schedule_id":null,
 "details":{"scope":{…},"destination":{"type":"s3","bucket":"legal-review",…},"outcome":"accepted"}}
```

No endpoint updates or deletes entries (FR-041).

---

## Compliance tokens

### `POST /compliance/tokens`  — operator, **session or API key only** (a token cannot mint tokens)

Param: `name`. → `{"token":{"id":3,"name":"SIEM","prefix":"zcompliance_AbCd","date_created":…},"secret":"zcompliance_…"}`.
The secret is shown once. Audit: `TOKEN_CREATED`.

### `GET /compliance/tokens`  [T] — operator (own tokens); owner (read all, `?all=true`)

→ `{"tokens":[{"id","name","prefix","user_id","date_created","last_used_at","date_revoked","revocation_reason"}]}`

### `DELETE /compliance/tokens/{token_id}`  [T] — the token's owner, or an organization owner

Audit: `TOKEN_REVOKED`.

---

## Changes to existing endpoints

| Endpoint | Change |
|---|---|
| `PATCH /realm` | New param `can_manage_compliance_group` (`GroupSettingChangeRequest`). Owner-only. The value must be `role:nobody` or `{"direct_members":[…], "direct_subgroups":[]}`. Audit: `COMPLIANCE_ROLE_GRANTED`/`REVOKED` plus the existing `REALM_PROPERTY_CHANGED`. |
| `POST /register` | `realm_can_manage_compliance_group` is included only for owners, and only when the feature is enabled. |
| `GET /events` | `realm`/`update_dict` events for this setting go only to owners. |
| Account deletion paths (`do_delete_user*`): the `delete_user` management command and the `/activity/support` delete action in `corporate/views/support.py`. No public REST endpoint deletes users. | Refused with `"This account cannot be deleted because it is subject to a compliance hold."` while the user is an active custodian. Deactivation (`DELETE /users/{id}`) is unaffected. |
| `DELETE /attachments/{id}` | Response unchanged. The file is preserved server-side when covered by a hold. |
