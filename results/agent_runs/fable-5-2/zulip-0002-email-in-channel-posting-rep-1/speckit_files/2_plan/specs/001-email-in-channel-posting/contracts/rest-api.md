# Contract: REST API

All endpoints are documented in `zerver/openapi/zulip.yaml` with an
`api_docs/unmerged.d/ZF-*.md` changelog entry created by
`tools/create-api-changelog`. Paths are shown under `/json`; the same routes
exist under `/api/v1`.

When `EMAIL_IN_ENABLED` is false, every endpoint in this file returns
`400 BAD_REQUEST` with "Posting by email is not enabled on this server."

## GET `/json/streams/{stream_id}/email_in`

Read the email-in state of a channel.

- **Access**: `access_stream_by_id` (the user can access the channel).
- **Response**:

  ```json
  {"result": "success", "msg": "", "enabled": true, "email": "channel+12+0123456789abcdef0123456789abcdef@zulip.example.com"}
  ```

  - `enabled`: boolean.
  - `email`: string. Present only when `enabled` is true **and** the user
    passes `access_stream_for_send_message`. Otherwise the key is absent
    (FR-006).

- **Errors**: invalid or inaccessible channel returns the standard
  "Invalid channel ID" error, identical for both cases.

## PATCH `/json/streams/{stream_id}/email_in`

Enable or disable email-in for a channel.

- **Parameters**: `enabled` (boolean, required).
- **Access**: user can administer the channel
  (`can_administer_accessible_channel`). Archived channels are rejected.
- **Effect**: creates the address row on first enable; writes a
  `RealmAuditLog` row. Idempotent.
- **Response**: same shape as `GET`.

## POST `/json/streams/{stream_id}/email_in/regenerate`

Replace the channel's routing token.

- **Access**: as `PATCH`.
- **Effect**: new random token saved in one transaction; the old address is
  rejected from that moment (FR-007). Writes a `RealmAuditLog` row.
- **Response**: same shape as `GET`. An administrator who cannot post in the
  channel gets no `email` key.
- **Errors**: `400` if email-in was never enabled for the channel.

## PATCH `/json/realm` (changed)

- **New parameter**: `email_in_catch_all_channel_id` (integer; `-1` unsets).
- **Access**: organization administrators (existing rule for this endpoint).
- **Validation**: the channel must exist in the organization and the acting
  administrator must be able to access it; otherwise the standard invalid
  channel error.
- **Event**: `realm` / `update` with property
  `email_in_catch_all_channel_id`.

## POST `/json/register` (changed)

- New `realm_email_in_catch_all_channel_id` (integer, `-1` if unset) in the
  `realm` data.
- New `server_email_in_enabled` (boolean).

## GET `/json/realm/inbound_email_log`

Read the organization's inbound email records (FR-044).

- **Access**: organization administrators only (`require_realm_admin`).
- **Parameters**: `anchor` (record id, optional), `num_before` (integer,
  maximum 1000).
- **Response**: `records`, newest first, each with `id`, `timestamp`,
  `sender_address`, `sender_verified`, `resolved_user_id` (or null),
  `channel_id` (or null), `address_kind`, `outcome`, `reason` (or null),
  `notice_sent`.
- Only rows with `realm` equal to the caller's organization are returned.
  For a private channel the administrator cannot access, `channel_id` is
  still returned (administrators can already list all channel ids); no
  channel name is included.

## Unchanged

- `GET /json/streams/{stream_id}/email_address` (legacy mirror address).
- `POST /json/messages`: email-in posts are produced through the same
  `check_send_message` function and are indistinguishable from app posts
  except for the client name `ZulipEmailIn`.
- Stream objects and stream events carry no email-in field.
