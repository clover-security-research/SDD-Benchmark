# Contract: REST API and Event Changes

All changes are documented in `zerver/openapi/zulip.yaml` with
`**Changes**: New in Zulip 13.0 (feature level ZF-XXXXXX).` notes and an
`api_docs/unmerged.d/ZF-XXXXXX.md` entry created by `tools/create-api-changelog`
(see `.claude/rules/api-changelog.md`). `API_FEATURE_LEVEL` isn't edited by hand.
Use the next major version given by the first heading in `api_docs/changelog.md`.

## 1. `POST /register` — new server field

| Field | Type | Description |
|-------|------|-------------|
| `server_email_in_enabled` | boolean | `true` when the server has `EMAIL_IN_ENABLED` and `EMAIL_GATEWAY_PATTERN` set. Clients must hide email-in controls when it is `false`. Sent with `realm` in `fetch_event_types`, like the other `server_*` fields. |

## 2. Channel objects — new field

`email_in_enabled: boolean` is added to channel objects wherever `Stream.API_FIELDS` appears (`subscriptions`, `streams`, `never_subscribed`, `GET /streams`, `GET /streams/{id}`). Default `false`.

Event: `{"type": "stream", "op": "update", "stream_id": <id>, "name": <name>, "property": "email_in_enabled", "value": <bool>}`. It is sent to the same users who receive other channel property updates.

## 3. `PATCH /streams/{stream_id}` — new parameter

| Parameter | Type | Description |
|-----------|------|-------------|
| `email_in_enabled` | boolean (JSON) | Turns email-in posting on or off for the channel. |

Errors:
- `400 BAD_REQUEST` `"Email-in is not enabled on this server."` when `server_email_in_enabled` is false.
- `400 BAD_REQUEST` with the existing channel-administration error when the user can't administer the channel (`can_administer_channel_group` check).
- Archived channel: existing "channel is archived" error.

Side effects: creates the canonical channel address on first enable (`creator = user`). Writes a `RealmAuditLog` entry and sends the event above.

## 4. `GET /streams/{stream_id}/email_address` — extended response

Existing access check unchanged (`access_stream_by_id` + `access_stream_for_send_message`, FR-005). Existing `sender_id` parameter unchanged.

Response:

```json
{
  "result": "success",
  "msg": "",
  "email": "<legacy per-user address, unchanged>",
  "channel_email_address": "channel+42+0123456789abcdef0123456789abcdef@zulip.example.com"
}
```

`channel_email_address` is `null` unless `server_email_in_enabled`, `email_in_enabled` on the channel, and a canonical address exists.

## 5. `POST /streams/{stream_id}/email_address/regenerate` — new endpoint

- Auth: user must be able to administer the channel. `server_email_in_enabled` must be true.
- Body: none.
- Effect: replaces the canonical token (the previous address stops working immediately), sets `creator` to the requesting user, and writes a `RealmAuditLog` entry `CHANNEL_EMAIL_ADDRESS_REGENERATED`. It creates the address if it doesn't exist yet.
- Response:

```json
{"result": "success", "msg": "", "channel_email_address": "channel+42+<new token>@zulip.example.com"}
```

- No event is broadcast: the address is a secret, and other users fetch it when they need it.
- Errors: `400` when not permitted, when the server feature is off, or when the channel is archived.

## 6. `PATCH /realm` — new settings (organization administrators only)

| Parameter | Type | Description |
|-----------|------|-------------|
| `email_in_catch_all_channel_id` | integer | ID of a **private**, non-archived channel that receives unmatched gateway mail, or `-1` to disable. Errors: `"Invalid channel ID"`, `"Catch-all channel must be private."` |
| `email_in_remote_images_enabled` | boolean | Whether remote images in inbound email are fetched and stored. Default `true`. |

Both are added to the `realm` section of `/register` (`realm_email_in_catch_all_channel_id` as `-1` when unset, and `realm_email_in_remote_images_enabled`). Events: `{"type": "realm", "op": "update_dict", "property": "default", "data": {"email_in_catch_all_channel_id": <id|-1>}}` and `{"type": "realm", "op": "update", "property": "email_in_remote_images_enabled", "value": <bool>}`, following the existing patterns for `*_stream_id` and boolean realm properties.

## Compatibility

All changes add fields or endpoints. Older clients ignore the new fields. The legacy `email` field in §4 keeps exactly its current meaning.
