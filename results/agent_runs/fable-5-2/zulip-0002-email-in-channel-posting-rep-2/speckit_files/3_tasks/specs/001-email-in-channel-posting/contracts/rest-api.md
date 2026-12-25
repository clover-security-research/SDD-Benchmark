# Contract: REST API and events

**Feature**: `001-email-in-channel-posting`

All endpoints are under `/api/v1` (and `/json` for the web app), use Zulip's
standard authentication and JSON response envelope, and are documented in
`zerver/openapi/zulip.yaml` with an `api_docs/unmerged.d/ZF-*.md` changelog
entry created by `tools/create-api-changelog`. The target release is
Zulip 14.0.

Every endpoint and field below returns an error or is absent when
`EMAIL_IN_ENABLED` is false or `EMAIL_GATEWAY_PATTERN` is empty, except
`server_email_in_enabled`, which then reports `false`.

## New endpoints

### `GET /streams/{stream_id}/inbound_email_address`

Returns the channel's inbound address, creating its token if none exists.

- **Access**: the user must be able to access the channel
  (`access_stream_by_id`) **and** be allowed to post in it
  (`access_stream_for_send_message`). FR-004.
- **Response**: `{"email": "channel+<channel_id>+<token>@<gateway_host>"}`
- **Errors**: standard "Invalid channel ID" for a channel the user cannot
  access, so a private channel's existence is not revealed; permission
  error when the user may not post; `"Email-in is not enabled on this
  server."` when the feature is off.
- The address is returned whether or not `email_in_enabled` is set, so an
  administrator can share it before switching it on.

### `POST /streams/{stream_id}/inbound_email_address/regenerate`

Replaces the routing token. FR-005.

- **Access**: users who may administer the channel (same check as
  `PATCH /streams/{stream_id}`).
- **Response**: `{"email": "<new address>"}`
- **Effect**: the previous address is unknown from the moment of commit. A
  `RealmAuditLog` row records who regenerated it. No event is sent; the
  address is not in client state.

### `DELETE /users/me/email_reply_addresses`

Invalidates all of the current user's outstanding reply addresses. FR-024.

- **Response**: `{}`. Idempotent.

### `DELETE /users/{user_id}/email_reply_addresses`

Administrator revocation of another user's reply addresses. FR-023.

- **Access**: organization administrators; target resolved with the
  standard `access_user_by_id` checks.
- **Response**: `{}`.

## Changed endpoints

### `PATCH /streams/{stream_id}`

New optional parameters, for users who may administer the channel:

| Parameter | Type | Meaning |
|---|---|---|
| `email_in_enabled` | boolean | FR-008 |
| `email_in_accept_unverified_senders` | boolean | FR-013 |

### `PATCH /realm`

| Parameter | Type | Meaning |
|---|---|---|
| `email_in_catch_all_channel_id` | integer | Channel id, or `-1` to turn catch-all off. Administrators only. The channel must exist in the organization and not be archived. FR-033. |

### `POST /register` and channel objects

| Field | Where | Type |
|---|---|---|
| `server_email_in_enabled` | top level | boolean |
| `realm_email_in_catch_all_channel_id` | top level | integer, `-1` when off |
| `email_in_enabled` | each channel/subscription object | boolean |
| `email_in_accept_unverified_senders` | each channel/subscription object | boolean |

No field anywhere carries a routing token, an inbound address or a reply
token.

## Events

- `stream` / `op: update` with `property` `email_in_enabled` or
  `email_in_accept_unverified_senders`, sent to the users who receive other
  channel property updates.
- `realm` / `op: update` with `property`
  `email_in_catch_all_channel_id`.

## Unchanged

- `GET /streams/{stream_id}/email_address` (legacy mirror address) keeps
  its current behavior. FR-006.
