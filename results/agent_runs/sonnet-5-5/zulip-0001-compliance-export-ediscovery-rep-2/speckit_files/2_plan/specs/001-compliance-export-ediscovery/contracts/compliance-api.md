# Contract: Compliance REST API

Base path `/api/v1/compliance`. Auth: normal API credentials (session or
API key) **or** a compliance token (HTTP Basic `email:token`). All
endpoints: feature switch on, caller in
`can_perform_compliance_actions_group`; otherwise HTTP 403
`{"result":"error","code":"COMPLIANCE_ACCESS_DENIED","msg":"Access denied."}`.
Unknown or other-realm ids → HTTP 404 `{"code":"COMPLIANCE_NOT_FOUND"}`
(identical body). Responses use Zulip's `{"result":"success","msg":""}` envelope.
Credentials are never returned; `"credentials":"[redacted]"`.

| Method & path | Purpose | Key params → response |
|---|---|---|
| `POST /holds` | Create hold | `matter_id`, `custodian_ids` (JSON list) → `{hold_id, effective_at}` |
| `GET /holds` | List holds | `include_released` → `holds[]` |
| `POST /holds/{id}/release` | Release | → success (record retained) |
| `POST /exports` | Create job | `matter_id`, `custodian_ids`, `date_from?`, `date_to?`, `channel_ids?`, `delivery?`, `schedule?` → `{job_id}` (400 on invalid scope) |
| `GET /exports` | List jobs | `status?` → `jobs[]` |
| `GET /exports/{id}` | Status/result | → job incl. `status`, `result.omissions`, `delivery.attempts[]` |
| `POST /exports/{id}/download` | Short-lived link | → `{url, expires_in: 300}`; audited |
| `DELETE /exports/{id}` | Delete bundle | audit kept |
| `GET /tokens`, `POST /tokens`, `DELETE /tokens/{id}` | Token management | POST → `{token_id, token}` (secret once) |
| `GET /audit` | Read/export trail | `matter_id?`, `action?`, `actor_id?`, `automated?` (filter only), `format=json\|csv` |

`delivery` object: `{"type":"webhook","url":"https://…"}` or
`{"type":"s3","endpoint_url":"https://…","region":"…","bucket":"…","access_key_id":"…","secret_access_key":"…"}`.
`schedule`: `"daily" | "weekly" | "monthly"`.

Webhook notice body (POST, JSON): `{"job_id":int,"status":"completed","fetch_url":"https://…signed…"}` — no message content.

Setting the realm group uses the existing `PATCH /realm` with
`can_perform_compliance_actions_group` (owner only), documented in
`zerver/openapi/zulip.yaml` and `api_docs/changelog.md` with a bumped
`API_FEATURE_LEVEL`.
