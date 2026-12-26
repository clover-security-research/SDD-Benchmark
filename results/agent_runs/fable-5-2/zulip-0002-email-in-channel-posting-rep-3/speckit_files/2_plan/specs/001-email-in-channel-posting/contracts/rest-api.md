# Contract: REST API and events

**Feature**: `001-email-in-channel-posting`

All endpoints follow Zulip's existing REST conventions (`rest_path` in
`zproject/urls.py`, `@typed_endpoint` views, documented in
`zerver/openapi/zulip.yaml` with a changelog entry per
`.claude/rules/api-changelog.md`). Every endpoint and field below is new; no
existing endpoint changes shape. When `EMAIL_IN_ENABLED` is off, the new
endpoints return the error noted and new parameters are rejected.

## Server and realm state (`POST /register`)

| Field | Type | Meaning |
| --- | --- | --- |
| `server_email_in_enabled` | boolean | Value of `EMAIL_IN_ENABLED` and a configured `EMAIL_GATEWAY_PATTERN`. Clients hide all email-in UI when false. |
| `realm_email_in_catch_all_channel_id` | integer | Catch-all channel id, or `-1`. |

## Channel objects (streams, subscriptions, `stream` events)

| Field | Type | Meaning |
| --- | --- | --- |
| `email_in_enabled` | boolean | Email-in is on for this channel. |
| `email_in_allow_senders_without_accounts` | boolean | Channel accepts mail from addresses with no account. |

The inbound address and its token are **never** part of a channel object or
of any event.

## `PATCH /json/streams/{stream_id}` (existing endpoint, new parameters)

| Parameter | Type | Permission |
| --- | --- | --- |
| `email_in_enabled` | boolean | `can_administer_channel_group` (the endpoint's existing check) |
| `email_in_allow_senders_without_accounts` | boolean | same |

- Enabling for the first time creates the channel's address.
- Errors: `"Email-in is not enabled on this server."` (400) when the server
  switch is off.
- Emits `stream` / `op: update` events for the changed property, to the same
  audience as other channel property updates.

## `GET /json/streams/{stream_id}/email_in_address`

Returns the channel's current inbound address.

- **Permission**: the user must have content access to the channel
  (`access_stream_by_id`) **and** be allowed to post to it
  (`access_stream_for_send_message`), the same two checks as the existing
  `GET /streams/{stream_id}/email_address`.
- **Success**: `{"result": "success", "email": "channel+12+<token>@<gateway host>"}`
- **Errors**:
  - No content access, nonexistent channel, archived channel: the standard
    `"Invalid channel ID"` error, identical in all three cases.
  - Content access without permission to post: the same error
    `access_stream_for_send_message` raises today.
  - Server switch off or channel not enabled:
    `"Email-in is not enabled for this channel."`

## `POST /json/streams/{stream_id}/email_in_address/regenerate`

Replaces the channel's address; the previous one stops working immediately.

- **Permission**: `can_administer_channel_group`.
- **Success**: `{"result": "success", "email": "<new address>"}`. The `email`
  key is present only if the requester also satisfies the `GET` permission
  above; an administrator with metadata-only access gets a success response
  without it.
- Writes `RealmAuditLog.CHANNEL_EMAIL_IN_ADDRESS_REGENERATED`. Sends no event
  (the address is not client state).

## `PATCH /json/realm` (existing endpoint, new parameter)

| Parameter | Type | Permission |
| --- | --- | --- |
| `email_in_catch_all_channel_id` | integer (`-1` to disable) | organization administrator |

Validated like `moderation_request_channel_id`: the channel must exist in the
realm and not be archived. Emits the usual `realm` / `op: update` event.

## `DELETE /json/users/me/email_in_reply_addresses`

Invalidates every outstanding reply-by-email address of the requesting user.

- **Success**: `{"result": "success"}` (idempotent).

## `DELETE /json/users/{user_id}/email_in_reply_addresses`

Same, for another user.

- **Permission**: organization administrator, target accessed with the
  existing `access_user_by_id` rules.

Both write `RealmAuditLog.USER_EMAIL_IN_REPLY_TOKENS_REVOKED`.

## Message objects

No new fields. An email-in post has `client: "Email gateway"`.

## Web app surfaces (UI contract)

| Surface | Shown to | Content |
| --- | --- | --- |
| Channel settings → General, "Email-in" section | Hidden entirely unless `server_email_in_enabled` | Enable toggle and "Accept mail from senders without accounts" checkbox (enabled only for channel administrators); the address with a copy button (fetched on demand from the `GET` endpoint; section shows nothing address-related if that request is refused); "Generate new address" button with a confirmation dialog (channel administrators). |
| Organization settings → Organization settings | Organization administrators, when `server_email_in_enabled` | Catch-all channel dropdown, default "Disabled", with a suggestion to create a private "email" channel and a warning when a public or web-public channel is selected. |
| Personal settings → Account & privacy | Every user, when `server_email_in_enabled` | "Invalidate reply-by-email addresses" button with confirmation. |
| Manage user modal | Organization administrators | Same action for the selected user. |

The existing "Generate email address" control for legacy addresses stays as
it is.
