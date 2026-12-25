# Contract: Compliance REST API

Base path `/api/v1/compliance/` (and `/json/compliance/` for the web session).
Authentication: normal session or API key **and** membership in
`can_manage_compliance_group`; or a compliance token (HTTP Basic, email:token) valid
only on these routes. Server flag off, wrong realm, missing role, and nonexistent ids
all return the identical `404`-style error (FR-004, FR-029). Denials are audited.
Errors use Zulip's standard `{"result": "error", "msg": ..., "code": ...}`.

| Method & path | Purpose | Key params → response |
|---|---|---|
| `POST /holds` | Place hold (FR-005) | `matter_id`, `custodian_ids[]` → `hold_id` |
| `GET /holds` | List holds | → `holds[]` |
| `POST /holds/{id}/release` | Release | → success |
| `POST /exports` | Create job (FR-012, 020, 026) | `custodian_ids[]`, `date_start?`, `date_end?`, `channel_ids?[]`, `matter_id?`, `destination?` {`type`: webhook\|s3, `url` \| `endpoint`,`region`,`bucket`,`access_key_id`,`secret_access_key`}, `schedule_interval_days?` → `export_id` |
| `GET /exports` | List jobs (own realm) | → `exports[]` (no credentials) |
| `GET /exports/{id}` | Status, completeness report, delivery state | |
| `POST /exports/{id}/download` | Short-lived link (FR-028) | → `url`, `expires_at` |
| `DELETE /exports/{id}` | Delete bundle, keep audit | |
| `POST /tokens` | Mint token (shown once) | `label`, `expires_in_days` → `token` |
| `GET /tokens` / `DELETE /tokens/{id}` | List / revoke | |
| `GET /audit` | Audit trail (FR-034/036) | `event_type?`, `matter_id?`, `since?`, `exclude_routine?`, `group_by?`, `format=json\|csv`, cursor → `entries[]` |

Validation: empty `custodian_ids`, foreign/unknown users or channels, and
`date_start > date_end` → `400`. Non-HTTPS webhook or disallowed address → `400` with
reason. Webhook payload: `{"event": "export.completed", "export_id", "status",
"size_bytes", "sha256", "fetch_url"}`; `fetch_url` is the authorized download endpoint
and no message content is sent. Credentials never appear in any response, log or audit
entry. All additions are documented in `zerver/openapi/zulip.yaml` with
`New in Zulip 15.0 (feature level ZF-XXXXXX)`.
