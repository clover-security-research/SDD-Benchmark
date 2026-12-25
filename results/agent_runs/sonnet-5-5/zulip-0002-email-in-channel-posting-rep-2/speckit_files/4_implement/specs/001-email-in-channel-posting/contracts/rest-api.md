# Contract: REST API additions

Documented in `zerver/openapi/zulip.yaml` with `python_examples.py` entries and an `api_docs/changelog.md` entry; `API_FEATURE_LEVEL` is bumped in `version.py` (double-entry rule in `.claude/rules/api-changelog.md`).

## GET /api/v1/streams/{stream_id}/inbound_address

Any user who can access the channel (`access_stream_by_id`). Returns `{"result":"success","inbound_address":"…","enabled":true}`. Inaccessible private channel: standard `BAD_REQUEST` "Invalid channel ID". When `EMAIL_IN_ENABLED` is false or the gateway is unconfigured, `inbound_address` is `""`.

## PATCH /api/v1/streams/{stream_id}/inbound_address

Channel administrators. Body `enabled` (boolean). Logged to `RealmAuditLog`. Broadcasts a `stream` `update` event with property `inbound_address_enabled`.

## POST /api/v1/streams/{stream_id}/inbound_address/regenerate

Channel administrators. Replaces the token; the old address stops working immediately. Returns the new `inbound_address`.

## Existing endpoint unchanged

`GET /streams/{id}/email_address` (per-user address) is unchanged for backwards compatibility.

## Events

`stream/update` gets `property: "inbound_address_enabled"`. The address itself is not sent in events (fetched on demand), so a leaked event feed does not expose private-channel tokens.
