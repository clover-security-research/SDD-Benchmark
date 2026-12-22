# Contract: REST API changes

Every change below is documented in `zerver/openapi/zulip.yaml` with a
`**Changes**: New in Zulip 12.0 (feature level FL)` note and an
`api_docs/unmerged.d/ZF-*.md` changelog entry. See
`.claude/rules/api-changelog.md`. `FL` is assigned by
`tools/merge-api-changelogs`.

## 1. `GET /streams/{stream_id}/email_address` (existing, behavior change)

- The authorization rule is unchanged: the caller must be able to post to
  the channel (`access_stream_for_send_message`) (FR-006).
- New error: if `EMAIL_IN_ENABLED` is on and the channel's
  `email_in_enabled` is false, the endpoint returns
  `400 {"code": "BAD_REQUEST", "msg": "Email posting is disabled for this channel."}`.
- The `email` value uses the new format when `EMAIL_IN_ENABLED` is on:

```json
{"result": "success", "msg": "", "email": "channel+12+0f3c…9a@gateway.example.com"}
```

  When `EMAIL_IN_ENABLED` is off, the value is unchanged from today
  (`<slug>.<token>.show-sender@…`).

## 2. `POST /streams/{stream_id}/email_address/regenerate` (new)

Regenerates the channel's inbound address tokens (FR-007).

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `all_addresses` | `Json[bool]` | `false` | If true, regenerates **every** address of the channel. The caller must be in `can_administer_channel_group`. If false, regenerates the caller's own addresses (`creator = caller`) for this channel. |
| `sender_id` | `Json[int] \| None` | Email Gateway bot | Same meaning as for `GET …/email_address`. Picks which of the caller's addresses to return in the response. |

Authorization:
- For `all_addresses=false`, the caller must be able to post to the
  channel.
- For `all_addresses=true`, the caller must pass the channel-admin check
  (`access_stream_for_administering`-style).

Response:

```json
{"result": "success", "msg": "", "email": "channel+12+<new token>@gateway.example.com"}
```

Errors:
- `400 "Insufficient permission"` if the caller is not authorized;
- `400 "Invalid channel ID"` if the channel doesn't exist or isn't
  accessible;
- `400 "Email posting is disabled for this channel."`.

Side effects:
- Each regenerated row gets one `RealmAuditLog`
  `CHANNEL_EMAIL_ADDRESS_REGENERATED` entry, with
  `extra_data = {"channel_email_address_id": …}`. The token is never
  recorded.
- No client event is sent. Addresses are fetched on demand.

## 3. `PATCH /streams/{stream_id}` (existing, new parameters)

| Param | Type | Description |
|-------|------|-------------|
| `email_in_enabled` | `Json[bool]` | FR-002. |
| `email_in_unverified_sender_policy` | `Json[int]` (1 = post as fallback sender with unverified label, 2 = reject) | FR-014. |

Authorization: the caller must be in `can_administer_channel_group`,
which is the same check as the other channel properties. Each change
sends a `{"type": "stream", "op": "update", "property": "email_in_enabled", "value": …}`
event and writes a `CHANNEL_PROPERTY_CHANGED` audit log entry.

Both fields are added to the channel objects returned by `GET /streams`,
`GET /streams/{stream_id}`, `subscriptions` and `streams` in
`POST /register`, and `stream`/`create`.

## 4. `PATCH /realm` (existing, new parameters)

| Param | Type | Description |
|-------|------|-------------|
| `email_in_sender_attribution_enabled` | `Json[bool]` | FR-012. |
| `email_in_catch_all_channel_id` | `Json[int]`, where `-1` means disabled | FR-033, FR-034. Uses the same `-1` sentinel convention as `moderation_request_channel_id`. |

Authorization: the caller must be a realm administrator.

Validation for `email_in_catch_all_channel_id`:
- the channel must exist in the realm and not be archived;
- it must be `invite_only=true`;
- it must have `is_web_public=false`.

If validation fails, the response is
`400 "The catch-all channel for email must be a private channel."`.

Events: `{"type": "realm", "op": "update_dict", "property": "default", "data": {…}}`.

Register response: `realm_email_in_sender_attribution_enabled`, and
`realm_email_in_catch_all_channel_id` (`-1` when disabled).

## 5. `DELETE /users/me/email_reply_addresses` (new)

Revokes all of the caller's outstanding notification reply addresses
(FR-024).

- Takes no parameters.
- Response: `{"result": "success", "msg": "", "revoked_count": 17}`.
- Side effects:
  - writes a `RealmAuditLog` `USER_EMAIL_REPLY_ADDRESSES_REVOKED` entry
    with `extra_data = {"count": 17}`;
  - sends no event.

## 6. `POST /register` (existing, new field)

- `server_email_in_enabled: bool` is true when `EMAIL_IN_ENABLED` is on
  and `EMAIL_GATEWAY_PATTERN` is set. The web app uses it to show or hide
  the controls above.
