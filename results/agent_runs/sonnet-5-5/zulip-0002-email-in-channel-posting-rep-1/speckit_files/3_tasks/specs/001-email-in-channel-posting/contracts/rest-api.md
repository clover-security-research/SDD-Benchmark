# Contract: REST API

All endpoints are session/API-key authenticated, rate limited as other `/json` and `/api/v1` endpoints, and documented in `zerver/openapi/zulip.yaml` with an `api_docs/changelog.md` entry and bumped `ZULIP_FEATURE_LEVEL`.

## GET /api/v1/streams/{stream_id}/email_address  (existing, extended)

New optional parameter `inbound: boolean` (default false). When true (and `EMAIL_IN_SENDER_ATTRIBUTION_ENABLED`), returns the clean shareable channel address.

- Auth: user must pass `access_stream_by_id` **and** `access_stream_for_send_message` (FR-002); otherwise `BAD_REQUEST` with the standard invalid-channel error (does not reveal private channel existence).
- Response 200: `{"result":"success","msg":"","email":"general.ci0123…@gateway.example.com","email_in_enabled":true}`
- Feature switch off → 400 `"Email-in is not enabled on this server."`

## PATCH /api/v1/streams/{stream_id}/email_in

Body: `enabled: boolean` (required). Auth: realm admin or channel administrator. Effect immediate (FR-003). Response `{"result":"success","msg":""}`. Idempotent.

## POST /api/v1/streams/{stream_id}/email_address/regenerate

Auth as above. Replaces the token; returns `{"result":"success","msg":"","email":"…"}`. Old address rejected from this moment.

Errors: standard `{"result":"error","code":"BAD_REQUEST"|"UNAUTHORIZED_PRINCIPAL"|"RATE_LIMIT_HIT"}`.
