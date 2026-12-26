# Contract: HTTP API

To be documented in `zerver/openapi/zulip.yaml`, with a changelog entry from `tools/create-api-changelog`. All endpoints require a logged-in user and are unavailable to spectators.

## `GET /api/v1/streams/{stream_id}/email_in`

Allowed for users who can post in the channel or administer it. Everyone else receives the standard "Invalid channel ID" error.

```json
{
  "result": "success",
  "msg": "",
  "enabled": true,
  "email": "channel+42+mfzwizltoqzxi4tbnrwgc3dpou@zulip.example.com",
  "external_senders_allowed": false
}
```

`email` is `null` while email-in is off.

## `PATCH /api/v1/streams/{stream_id}/email_in`

Allowed for users who can administer the channel.

| Parameter | Type | Notes |
| --- | --- | --- |
| `enabled` | boolean, optional | Creates the address on first use |
| `external_senders_allowed` | boolean, optional | Setting to true also requires permission to post. The caller becomes the responsible user |

Returns the same body as `GET`. Setting a value it already has changes nothing, except that `external_senders_allowed: true` from another user transfers responsibility.

## `POST /api/v1/streams/{stream_id}/email_in/address`

Allowed for users who can administer the channel. Replaces the address immediately and returns the same body as `GET`. Fails if email-in is off.

## Errors

| Case | Response |
| --- | --- |
| Feature unavailable to the organization | 400 `Email-in is not available in this organization.` |
| Can see the channel but not administer it | The existing `CannotAdministerChannelError` |
| Allowing external senders without permission to post | 400 |
| Enabling on, or replacing the address of, an archived channel | 400 |

## `PATCH /api/v1/realm`

New `email_in_misaddressed_channel_id` (integer, `-1` for none), for organization administrators. The channel must be private and accessible to the caller, and routing must be available on the server.

## `POST /api/v1/register` (with `realm` in `fetch_event_types`)

| Field | Type | Meaning |
| --- | --- | --- |
| `realm_email_in_available` | boolean | Email-in is available to this organization |
| `realm_email_in_misaddressed_channel_id` | integer | `-1` for none |
| `server_email_in_misaddressed_routing_available` | boolean | The server hosts one organization, so collection can work |

Changes to the collection channel are sent as a `realm` `update_dict` event. Channel email settings are never included in `/register` or events.

## Unchanged

`GET /streams/{stream_id}/email_address` keeps its current behaviour.
