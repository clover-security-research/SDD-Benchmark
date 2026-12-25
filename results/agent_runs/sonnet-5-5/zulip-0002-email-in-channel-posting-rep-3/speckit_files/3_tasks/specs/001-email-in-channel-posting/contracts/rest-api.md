# Contract: REST API and Events

Feature level: bump `API_FEATURE_LEVEL` in `version.py` and add an
entry to `api_docs/changelog.md`, with matching `zulip.yaml` updates
(see `.claude/rules/api-changelog.md`).

## `GET /api/v1/streams/{stream_id}/email_address` (existing)

- Behavior change: when the server setting is on and the channel has
  `email_in_enabled`, the returned `email` is the new-style address;
  otherwise the existing behavior. Same access rule as today.

## `PATCH /api/v1/streams/{stream_id}` (existing)

New optional parameters:

| Parameter | Type | Permission |
|---|---|---|
| `email_in_enabled` | boolean | channel administrator |
| `email_in_allow_external_senders` | boolean | channel administrator; rejected with `400` if the server setting is off |

## `POST /api/v1/streams/{stream_id}/email_address/regenerate` (new)

- Requires channel administrator permission.
- Response: `{"result":"success","msg":"","email":"<new address>"}`.
- Effect: previous address stops resolving immediately.
- Errors: `400` if email-in is not enabled for the channel or server; `403` without permission.

## Events and registration

- `stream` objects in `register` and `stream` events (`op: update`) include `email_in_enabled` and `email_in_allow_external_senders` (booleans). Tokens/addresses are never included.
- `realm`/server capabilities: `server_email_in_enabled` boolean in `register` response so the UI can hide controls.
