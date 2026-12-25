# Contract: Channel inbound address API

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Proposed REST endpoints for the channel settings UI and API clients. They follow the existing channel endpoints in `zerver/views/streams.py` and must be documented in `zerver/openapi/zulip.yaml`, with double-entry changelog entries per `.claude/rules/api-changelog.md`.

The existing endpoint `GET /api/v1/streams/{stream_id}/email_address` (`get_stream_email_address`) remains unchanged for the per-sender tokens (plan D-1).

## 1. Get the channel inbound address

`GET /api/v1/streams/{stream_id}/inbound_email_address`

- **Access**: Users who can see a public channel; members of a private channel (FR-002). Others receive the standard "channel does not exist" error, not a permission error that reveals the channel.
- **Response 200**:

  ```json
  {
    "result": "success",
    "msg": "",
    "email": "general.<token>@example.com",
    "email_posting_enabled": true
  }
  ```

  `email` is absent when the server switch `EMAIL_POSTING_ENABLED` is off (FR-039). `email_posting_enabled` reports the channel flag.

- **Errors**: `400` if the feature is not available on this server.

## 2. Enable or disable email posting

`PATCH /api/v1/streams/{stream_id}/inbound_email_address`

- **Access**: Channel administrators only (FR-003, SC-007).
- **Request**: `email_posting_enabled` (boolean, required).
- **Response 200**: same shape as section 1.
- **Errors**: `400` for non-administrators of the channel, and `400` if the server switch is off.

Disabling takes effect immediately: mail to the address is bounced by the worker with reason `channel_disabled` (contracts/inbound-mail.md, section 5).

## 3. Replace the address

`POST /api/v1/streams/{stream_id}/inbound_email_address/replace`

- **Access**: Channel administrators only (FR-004).
- **Request**: no body.
- **Response 200**: same shape as section 1, with the new `email`.
- **Effect**: The previous token is marked `replaced` and no longer routes mail (FR-004). Mail to the old address is refused and bounced with reason `channel_replaced` (US5-4).
- **Errors**: `400` for non-administrators of the channel, and `400` if the server switch is off.

## Event

Changes to `email_posting_enabled` and address replacement emit a `stream` update event so open channel settings views refresh (`zerver/lib/events.py`). The event carries the same fields as section 1 and is sent only to users who may see the address (FR-002). Exact event shape to be specified in tasks.md with the openapi entries.

## Notes

- The address is never included in general channel-list payloads. Only the endpoint above returns it, so it is not exposed to users who cannot see the channel.
- The response is not cacheable across users; it must not be cached by any shared cache.
