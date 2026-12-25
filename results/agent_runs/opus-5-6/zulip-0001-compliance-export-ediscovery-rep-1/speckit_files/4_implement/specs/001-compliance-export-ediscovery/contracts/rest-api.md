# Contract: Compliance REST API

Paths are relative to `/api/v1`. All endpoints are documented in `zerver/openapi/zulip.yaml`, marked as new in
Zulip 14.0 through `tools/create-api-changelog`. Models: [data-model.md](../data-model.md).

## Common rules

**Authentication**: an operator's session or API key works for every endpoint. A compliance token
(`Authorization: Bearer zcmp_...`) works only where the *Token* column says yes.

**Order of checks**: authentication, then feature availability and permission, then parameters, then the record.
Someone without permission always gets the same error, whether or not the record or feature exists.

| Situation | Response |
|---|---|
| No permission, or feature unavailable | 400, `BAD_REQUEST`, "Insufficient permission" |
| Record missing or in another organization | 404, `COMPLIANCE_RECORD_NOT_FOUND`; identical in both cases |
| Invalid scope | 400, `COMPLIANCE_INVALID_SCOPE`, listing every invalid ID; nothing is created |
| Too many jobs | 400, `COMPLIANCE_EXPORT_LIMIT_REACHED` |
| Hold could not be established in time | 503, `COMPLIANCE_HOLD_RETRY`; nothing was created |
| Same `client_request_id`, different parameters | 409, `COMPLIANCE_REQUEST_CONFLICT` |
| Bundle expired | 410, `COMPLIANCE_EXPORT_EXPIRED` |
| Invalid, expired or revoked token | 401, `UNAUTHORIZED`; same message for each |
| Valid token on a compliance endpoint not marked for tokens | 400, `BAD_REQUEST`, "Insufficient permission"; the view never runs and the refusal is audited |
| Token on any other Zulip endpoint | 400, the existing "requires HTTP basic authentication" error; the token is not looked up |

An invalid ID in another organization is reported exactly like a nonexistent one. Lists use `before_id` and `limit`
(default 100, maximum 1,000), newest first. Times are UNIX timestamps.

## Holds

| Method and path | Token | Purpose |
|---|---|---|
| `POST /compliance/holds` | No | `matter_id`, `custodian_ids`, optional `client_request_id`. Returns `hold` and `custodians_with_compliance_access`, the custodians who are operators |
| `GET /compliance/holds` | No | Optional `matter_id`, `active_only` |
| `GET /compliance/holds/{hold_id}` | No | One hold |
| `POST /compliance/holds/{hold_id}/release` | No | Refused if already released, or if the caller is a custodian of the hold |

Success from `POST /compliance/holds` means preservation is already in effect.

## Exports

| Method and path | Token | Purpose |
|---|---|---|
| `POST /compliance/exports` | Yes | Request an export |
| `GET /compliance/exports` | Yes | Optional `matter_id`, `state` |
| `GET /compliance/exports/{job_id}` | Yes | Status, scope, counts, exceptions, parts, deliveries |
| `POST /compliance/exports/{job_id}/download` | Yes | Links for all parts |
| `DELETE /compliance/exports/{job_id}` | No | Delete the bundle, or cancel an unfinished job |
| `POST /compliance/exports/{job_id}/deliveries` | No | `destination_id`; deliver, or retry a failed delivery |

Tokens see every export in the organization, the same as their creator.

**Request**:

```json
{
  "matter_id": "LIT-2027-014",
  "custodian_ids": [12, 34],
  "start": 1767225600,
  "end": 1782864000,
  "channel_ids": [7],
  "include_direct_messages": false,
  "destination_ids": [3],
  "client_request_id": "siem-2027-01-05-001"
}
```

Only `matter_id` and `custodian_ids` are required. Repeating a request with the same `client_request_id` and
parameters returns the original job.

**Job**:

```json
{
  "id": 81,
  "kind": "content",
  "matter_id": "LIT-2027-014",
  "state": "completed_with_exceptions",
  "scope": {"custodian_ids": [12, 34], "start": 1767225600, "end": 1782864000,
            "channel_ids": [7], "include_direct_messages": false},
  "requested_by": 9,
  "requested_by_token_id": null,
  "date_requested": 1782900000,
  "snapshot_time": 1782900042,
  "expires_at": 1785492300,
  "counts": {"messages": 4210, "deleted_messages": 17, "attachments": 96},
  "exception_count": 1,
  "parts": [{"part_number": 1, "size": 48100233, "sha256": "..."}],
  "deliveries": [{"destination_id": 3, "destination_name": "Review platform",
                  "state": "pending", "attempts": 1, "last_error_code": "timeout"}]
}
```

**Download response**: `{"expires_at": ..., "parts": [{"part_number": 1, "url": "..."}]}`.
`GET /compliance/download/{secret}` is outside `/api/v1` and needs no other credentials. It checks the grant, bundle and
operator's access on each use, and returns 404 for every failure except expiry of the bundle (410). Issuing links
and each use of one are audited. Responses use `Cache-Control: no-store` and `Referrer-Policy: no-referrer`.

## Destinations

| Method and path | Purpose |
|---|---|
| `POST /compliance/destinations` | `name`, `type`, `config`, and `credentials` for S3 |
| `GET /compliance/destinations` | Never includes credentials |
| `PATCH /compliance/destinations/{id}` | Replace the name, configuration or credentials. Changing the URL, endpoint or bucket requires new credentials |
| `DELETE /compliance/destinations/{id}` | Refused while an active schedule uses it |
| `POST /compliance/destinations/{id}/test` | Sends a test event or writes and removes a small test object; returns a fixed result code |

None accepts tokens. Webhook creation returns `signing_secret` once. Requiring new credentials with a new address stops
an operator sending someone else's saved credentials to a server they control.

## Schedules

| Method and path | Purpose |
|---|---|
| `POST /compliance/schedules` | `matter_id`, scope without `end`, `interval`, `destination_ids`, optional `client_request_id` |
| `GET /compliance/schedules` | Includes state, owner, `next_run_at`, `covered_through` and last job |
| `PATCH /compliance/schedules/{id}` | `state` (`active` or `paused`), `take_over` (boolean) |
| `DELETE /compliance/schedules/{id}` | Cancel; earlier jobs remain |

None accepts tokens. A schedule paused because its owner lost access can resume only with `take_over`.

## Tokens

| Method and path | Purpose |
|---|---|
| `POST /compliance/tokens` | `name`, optional `expires_at` (default and maximum one year). Returns `token` once |
| `GET /compliance/tokens` | All tokens: name, hint, creator, creation, expiry, last use, revocation |
| `DELETE /compliance/tokens/{id}` | Revoke, effective immediately |

None accepts tokens. `GET` is also open to organization owners who are not operators, and returns the same fields,
which contain no matters, custodians or exports.

## Audit trail

| Method and path | Purpose |
|---|---|
| `GET /compliance/audit_log` | Filters: `start`, `end`, `matter_id`, `actor_type`, `acting_user_id`, `token_id`, `action`, `include_summaries` (default true) |
| `POST /compliance/audit_log/export` | Same filters; creates a job of kind `audit_trail` |

Neither accepts tokens. Both are themselves audited.

## Changes to existing endpoints

- `PATCH /realm`: accepts `can_manage_compliance_group` from owners only.
- `POST /register` and `realm` events: `realm_can_manage_compliance_group`, and
  `realm_compliance_export_available` for showing the setting and accurate privacy wording.
- User group, invitation and user endpoints: "Must be an organization owner" when a change would affect who holds the
  permission ([R8](../research.md#r8-permission-and-who-can-change-it)).

No new event is sent for holds, exports, tokens, destinations or schedules.
