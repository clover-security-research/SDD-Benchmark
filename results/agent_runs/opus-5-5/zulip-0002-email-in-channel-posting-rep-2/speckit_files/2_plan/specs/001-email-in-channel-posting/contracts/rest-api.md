# Contract: REST API changes

All changes are documented in `zerver/openapi/zulip.yaml` with
`**Changes**: New in Zulip 14.0 (feature level ZF-XXXXXX).` notes and a
`tools/create-api-changelog` entry under `api_docs/unmerged.d/`, per
`.claude/rules/api-changelog.md`. All changes are additive; existing clients
are unaffected (FR-003). When `EMAIL_IN_ENABLED` is `False`, new fields are
absent/`null` and new endpoints return an error, as described below.

Error responses use the standard `{"result": "error", "msg": …, "code": …}`
format. Permission names refer to existing helpers:
`access_stream_by_id`, `access_stream_for_send_message`,
`check_stream_access_based_on_can_administer_channel_group` (or the
equivalent used by `PATCH /streams/{stream_id}`).

---

## 1. `GET /streams/{stream_id}/email_address` (extended)

Existing auth: user must have content access and be allowed to post
(unchanged; FR-007).

Existing parameter `sender_id` and response field `email` are unchanged
(legacy/designated-sender address).

New response field:

```yaml
inbound_email:
  nullable: true   # null when the server setting EMAIL_IN_ENABLED is off
  type: object
  properties:
    address:
      type: string   # "channel+<stream_id>+<64 hex>@<gateway host>"
    enabled:
      type: boolean
    accept_outside_senders:
      type: boolean  # always false for private channels
    can_accept_outside_senders:
      type: boolean  # false for private channels; drives the UI control
```

The address row is created lazily on first call.

## 2. `PATCH /streams/{stream_id}/email_address` (new)

Changes per-channel email-in settings (FR-002, FR-014).

- Auth: user must be able to administer the channel
  (`can_administer_channel_group` or realm administrator, same rule as
  `PATCH /streams/{stream_id}`).
- Parameters (form-encoded, JSON values, both optional, at least one required):
  - `enabled`: boolean
  - `accept_outside_senders`: boolean
- Errors:
  - `400 BAD_REQUEST` "Incoming email is not enabled on this server." when
    `EMAIL_IN_ENABLED` is off.
  - `400 BAD_REQUEST` "Mail from outside senders can only be accepted in
    public channels." when `accept_outside_senders=true` and the channel is
    private.
  - `400 BAD_REQUEST` "Insufficient permission" for non-administrators.
  - `400 BAD_REQUEST` "Invalid channel ID" (existing) for inaccessible channels.
- Success: `{"result": "success", "msg": "", "inbound_email": {…same object as above…}}`
- Side effects: one `RealmAuditLog` `CHANNEL_EMAIL_IN_SETTINGS_CHANGED` row
  per changed property. No client events (the state is not part of stream
  objects; the settings UI refetches).

## 3. `POST /streams/{stream_id}/email_address/regenerate` (new)

Rotates the token (FR-006).

- Auth: same as §2.
- Parameters: none.
- Errors: as §2 (server disabled, permission, invalid channel).
- Success: `{"result": "success", "msg": "", "inbound_email": {…}}` with
  the new `address`.
- Side effects: old token invalid immediately (single row update, in a
  transaction); `RealmAuditLog` `CHANNEL_EMAIL_IN_ADDRESS_REGENERATED`.

## 4. `PATCH /realm` (extended)

New parameter `email_in_catch_all_channel_id` (FR-033, FR-034):

- Type: integer; `-1` disables (same convention as
  `new_stream_announcements_stream_id`).
- Auth: organization administrator (existing `PATCH /realm` rules).
- Errors:
  - "Incoming email is not enabled on this server." when the server switch is off.
  - "The catch-all channel must be a private channel that only
    administrators can access and post in." when validation fails.
- Event: `realm` / `update` with `property: "email_in_catch_all_channel_id"`,
  sent **only to administrators** (the channel may be private).

## 5. `POST /register` (extended)

New fields, present when `realm` is in `fetch_event_types`:

| Field | Type | Who receives it |
|---|---|---|
| `server_email_in_enabled` | boolean | everyone |
| `realm_email_in_catch_all_channel_id` | integer (`-1` = off) | administrators only; absent for others |

## 6. `GET /realm/inbound_emails` (new)

Admin review of inbound email audit entries (FR-042).

- Auth: organization administrator.
- Parameters:
  - `anchor`: integer, optional — return records with `id` < anchor.
  - `num_records`: integer, optional, default 100, max 1000.
  - `channel_id`: integer, optional filter.
- Response:

```yaml
inbound_emails:
  type: array
  items:
    type: object
    properties:
      id: {type: integer}
      received_timestamp: {type: integer}     # UNIX seconds
      address_kind: {type: string, enum: [channel, reply, legacy_channel, legacy_reply, unrecognized]}
      claimed_from: {type: string}
      authentication_result: {type: string, enum: [pass, fail, none, untrusted_relay]}
      resolved_user_id: {type: integer, nullable: true}
      channel_id: {type: integer, nullable: true}
      message_id: {type: integer, nullable: true}
      outcome: {type: string, enum: [posted, posted_as_gateway, caught_all, rejected, dropped, duplicate]}
      reason: {type: string, nullable: true}  # snake_case of EmailInRejectionReason
      bounce_sent: {type: boolean}
```

- Errors: server disabled; not an administrator.
- Never returns tokens, subjects, bodies or recipient local parts (FR-041).
