# Contract: REST API

Endpoints are under `/api/v1/compliance/` and, for the web app, `/json/compliance/`. They follow Zulip conventions: form-encoded parameters with JSON values, `result`/`msg` responses, and `rest_path` routing. Each must be documented in `zerver/openapi/zulip.yaml` with an API changelog entry made by `tools/create-api-changelog`.

## Authentication

| Credential | Access |
|---|---|
| Session or API key of a user with the compliance role | All endpoints |
| Session or API key of an owner without the role | Only rows marked **owner** |
| `Authorization: Bearer zct_...` | Only rows marked **token** |

Tokens work only on `/api/v1`. On any other Zulip endpoint they get the existing "requires HTTP basic authentication" error.

## Endpoints

| Method and path | Purpose | Also allowed |
|---|---|---|
| `POST /compliance/legal_holds` | Create a hold | |
| `GET /compliance/legal_holds` | List holds | |
| `GET /compliance/legal_holds/{hold_id}` | View a hold | |
| `POST /compliance/legal_holds/{hold_id}/custodians` | Add custodians | |
| `POST /compliance/legal_holds/{hold_id}/release` | Release | |
| `POST /compliance/exports` | Request an export | token |
| `GET /compliance/exports` | List jobs | token |
| `GET /compliance/exports/{job_id}` | View a job | token |
| `POST /compliance/exports/{job_id}/download_link` | Get a download link | token |
| `DELETE /compliance/exports/{job_id}` | Delete a job's bundle, or cancel it | |
| `POST /compliance/destinations` | Create | |
| `GET /compliance/destinations` | List | |
| `PATCH /compliance/destinations/{destination_id}` | Change, or replace the secret | |
| `DELETE /compliance/destinations/{destination_id}` | Remove | |
| `POST /compliance/schedules` | Create | |
| `GET /compliance/schedules` | List | |
| `PATCH /compliance/schedules/{schedule_id}` | Pause, resume or take over | |
| `DELETE /compliance/schedules/{schedule_id}` | Delete | |
| `POST /compliance/tokens` | Create | |
| `GET /compliance/tokens` | List | owner |
| `DELETE /compliance/tokens/{token_id}` | Revoke | owner |
| `GET /compliance/audit_log` | View the trail | owner, limited to role changes and tokens |
| `GET /compliance/audit_log/export` | Download the trail | |

The role itself is changed with the existing `PATCH /realm`, parameter `can_manage_compliance_group`, by owners only.

## Holds

`POST /compliance/legal_holds`

| Parameter | Type | Required |
|---|---|---|
| `matter_id` | string | yes |
| `custodian_ids` | integer[] | yes, at least one |

```json
{
  "result": "success",
  "msg": "",
  "hold": {
    "id": 7,
    "matter_id": "LIT-2027-014",
    "custodians": [{"user_id": 12, "added_at": 1798200000, "added_by": 9}],
    "status": "active",
    "created_by": 9,
    "created_at": 1798200000,
    "released_by": null,
    "released_at": null
  },
  "notice": "Content permanently removed before this hold was created cannot be recovered."
}
```

A success response means preservation is in force. If the lock in research R3 is not obtained in time, the response is `COMPLIANCE_BUSY` and nothing is created.

Releasing a released hold succeeds with `"already_released": true` and changes nothing.

## Exports

`POST /compliance/exports`

| Parameter | Type | Required | Notes |
|---|---|---|---|
| `matter_id` | string | yes | |
| `custodian_ids` | integer[] | yes | |
| `start_time`, `end_time` | ISO 8601 string with offset | no | Start inclusive, end exclusive. No offset is an error |
| `channel_ids` | integer[] | no | Omitted means all channels. An empty list is an error |
| `include_direct_messages` | boolean | with `channel_ids` | |
| `destination_id` | integer | no | An existing destination. Destination details are not accepted here |

Returns `{"job": {...}}`:

```json
{
  "id": 31,
  "matter_id": "LIT-2027-014",
  "status": "completed",
  "requested_by": 9,
  "token_id": null,
  "schedule_id": null,
  "scope": {
    "custodian_ids": [12, 15],
    "start_time": "2026-01-01T00:00:00+00:00",
    "end_time": null,
    "channel_ids": null,
    "include_direct_messages": true
  },
  "progress": {"phase": "done", "processed": 48211, "total": 48211},
  "cutoff_time": "2026-12-25T10:00:00+00:00",
  "created_at": 1798192790,
  "completed_at": 1798193400,
  "expires_at": 1800785400,
  "bundle": {"size": 734003200, "sha256": "..."},
  "failure_code": null,
  "delivery": {
    "destination_id": 2,
    "status": "delivered",
    "attempts": 1,
    "delivered_at": 1798193520,
    "error_code": null
  }
}
```

`POST .../download_link` returns `{"url": "...", "expires_at": ...}`, valid for at most 5 minutes. It fails with `COMPLIANCE_EXPORT_EXPIRED` for expired jobs and `COMPLIANCE_EXPORT_NOT_READY` for unfinished ones.

`GET /compliance/download/{signed_token}` (outside `/api/v1`) serves the bundle. It needs no other credential, but re-checks that the job is available and the issuer still holds the role. It supports range requests. Any failure returns the same 404.

**Failure codes**: `requester_not_authorized`, `too_many_messages`, `too_large`, `insufficient_disk_space`, `reconciliation_failed`, `storage_error`, `interrupted`, `internal_error`.

## Destinations

`POST /compliance/destinations`: `name`, `type` (`s3` or `webhook`), `config`, `secret`.

- S3 `config`: `endpoint_url`, `region`, `bucket`, `access_key_id`, optional `prefix` and `addressing_style`. `secret` is the secret access key.
- Webhook `config`: `url`. `secret` is the signing secret, at least 32 characters.

URLs must use `https`. Responses include `has_secret: true` and never the secret. An address that is not allowed returns `COMPLIANCE_DESTINATION_NOT_ALLOWED` with one fixed message, whether it was private, unresolvable or a metadata address.

## Schedules

`POST /compliance/schedules`: `matter_id`, `custodian_ids`, optional `channel_ids`, `include_direct_messages`, `destination_id`, and `interval` (`daily`, `weekly` or `monthly`). The first run is a full export.

`PATCH`: `status` (`active` or `paused`), or `take_over: true` to make the caller the owner. A schedule paused because its owner lost the role can be resumed only by taking it over.

## Tokens

`POST /compliance/tokens`: `name`, optional `expires_in_days` (default 90, from 1 to 365). The response is the only one that ever includes `secret`.

Listings show `id`, `name`, `prefix`, `created_by`, `created_at`, `expires_at`, `last_used_at` and `status`.

## Audit trail

`GET /compliance/audit_log`: filters `matter_id`, `actor_id`, `token_id`, `actions`, `start_time`, `end_time`; `include_routine` (default false); paging with `before_id` and `limit` (default 100, maximum 1000). The response states how many routine requests were hidden.

`GET /compliance/audit_log/export` takes the same filters and returns a ZIP with `audit-log.csv`, `audit-log.json`, `README.txt` and `SHA256SUMS`. Over the size limit it returns `COMPLIANCE_AUDIT_EXPORT_TOO_LARGE` instead of a partial file.

## Errors

| Case | Response |
|---|---|
| Feature off for the server or organization | 400, `COMPLIANCE_NOT_ENABLED` |
| Caller lacks the role | 400, `BAD_REQUEST`, "Insufficient permission", as for other Zulip permissions. Audited |
| Token invalid, expired, revoked, or creator lost the role | 401, identical in every case |
| Object missing **or in another organization** | 404, "Invalid compliance object ID", identical body |
| Custodian or channel missing **or in another organization** | 400, whole request rejected, identical body |
| Rate limit | 429 |

Requests are limited by a new `api_by_compliance_token` rule (60 per minute per token) in addition to the existing per-user limit.
