# Contract: Compliance REST API

Base path `/api/v1/compliance/`. These definitions are the source for the
`zerver/openapi/zulip.yaml` entries and `api_docs/changelog.md`
(feature level 527). All responses use Zulip's standard
`{"result": "success"|"error", "msg": ...}` envelope.

**Authentication**: either a normal authenticated request (session or
user API key) from a member of `can_operate_compliance_group`, or a
compliance token (`Authorization: Bearer zct_...`). Tokens work on this
path only. Owners/admins outside the group receive `403` (audited as
`COMPLIANCE_ACCESS_DENIED`). When `COMPLIANCE_EXPORT_ENABLED` is false
every endpoint returns the same `404` as an unknown route. All queries
are confined to the caller's realm.

**Common errors**: `400` invalid input (nothing is created); `403`
not an operator; `404` unknown or foreign object (identical body and
status, `code: "BAD_REQUEST"`-style generic "not found" message, no
detail); `429` rate or concurrency limit.

## Holds
| Method & path | Parameters | Result |
|---|---|---|
| `POST /holds` | `matter_id` (string), `custodian_ids` (int list, 1..500) | `{hold_id}`; atomic, rejects users outside realm / unknown, duplicate active matter |
| `GET /holds` | `include_released` (bool, default false) | `{holds:[{hold_id, matter_id, custodian_ids, created_by, created_at, released_at}]}` |
| `GET /holds/{hold_id}` | | single hold |
| `DELETE /holds/{hold_id}` | | releases hold, cancels linked schedules; idempotent error if already released |

## Exports
| Method & path | Parameters | Result |
|---|---|---|
| `POST /exports` | `custodian_ids` (required, non-empty), `date_start`, `date_end` (ISO-8601, optional, start < end), `channel_ids` (optional, must exist in realm), `matter_id` (optional), `destination` (optional object, below) | `{export_id}`; job queued |
| `GET /exports` | `state` filter | `{exports:[...]}` (summary: id, state, delivery_state, scope, progress, created_at, expires_at, omissions_count) |
| `GET /exports/{export_id}` | | summary plus `manifest_sha256`, `bundle_sha256`, `bundle_size_bytes` |
| `POST /exports/{export_id}/download` | | `{url, expires_at}`; audited; only for finished, non-deleted bundles |
| `DELETE /exports/{export_id}` | | removes bundle; job row and audit entries remain |

`destination` object (write-only credentials; never returned):
```json
{"type": "webhook", "url": "https://..."}
{"type": "s3", "endpoint_url": "https://minio.corp:9000", "region": "us-east-1",
 "bucket": "legal", "key_prefix": "zulip/", "access_key_id": "...", "secret_access_key": "..."}
```
Read responses carry only `{"type", "host", "bucket", "region"}`.

Webhook notice (HTTP POST, JSON, no content):
`{"event": "compliance_export.completed", "export_id", "state", "bundle_sha256", "fetch_url", "expires_at"}`.

## Schedules
| Method & path | Parameters | Result |
|---|---|---|
| `POST /schedules` | export scope params, `interval` (`daily`/`weekly`), `destination` (required), `matter_id` (optional) | `{schedule_id}` |
| `GET /schedules` | | list incl. `next_run_at`, `last_cutoff`, `active` |
| `DELETE /schedules/{schedule_id}` | | cancels |

## Tokens
| Method & path | Parameters | Result |
|---|---|---|
| `POST /tokens` | `name` | `{token_id, token}` (secret shown once); not callable with a token |
| `GET /tokens` | | `{tokens:[{token_id, name, owner_id, created_at, last_used_at, revoked_at}]}`; operators see all realm tokens, never hidden |
| `DELETE /tokens/{token_id}` | | revoke; allowed for any operator or a realm owner |

## Audit
`GET /audit_log` — filters `matter_id`, `actor_id`, `action` (event name),
`start`, `end`, `token_id`; `anchor`/`num_after` pagination; `format=json`
(default) or `format=csv` for export. Operators only. Entries never contain secrets.

## Fetch link
`GET /compliance/fetch/{signed_token}` (outside `/api/v1`, no other
auth): valid for `COMPLIANCE_DOWNLOAD_LINK_TTL_SECONDS` (default 900);
returns the decrypted tarball as `application/gzip` with
`Content-Disposition: attachment`; expired or invalid tokens return `404`.

## Realm setting
`can_operate_compliance_group` appears in `realm` objects and
`PATCH /realm` (owner-only, system role groups rejected); changes emit
`COMPLIANCE_GROUP_CHANGED`.
