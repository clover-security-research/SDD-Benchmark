# Contract: REST API and Events

Document every change in `zerver/openapi/zulip.yaml` with a `ZF-` placeholder from `tools/create-api-changelog`. All changes are additive.

## Get a channel's inbound address

`GET /streams/{stream_id}/inbound_email_address`

```json
{"result": "success", "msg": "", "email": "channel+42+<token>@mail.example.com"}
```

| Channel state | Who may call it |
|---|---|
| Email-in on for server, organization and channel | Users with content access who can post in the channel |
| Otherwise, if an address exists | Users with content access who can administer the channel |

Without channel access, the error is the standard `Invalid channel ID`. The existing `GET /streams/{stream_id}/email_address` is unchanged.

## Replace the address

`POST /streams/{stream_id}/inbound_email_address/regenerate`

Requires permission to administer the channel. Returns success without the address, because an administrator may lack access to see it; clients then call the endpoint above. The previous address stops working before the response is sent.

## Update a channel

`PATCH /streams/{stream_id}` gains:

| Parameter | Permission | Notes |
|---|---|---|
| `email_in_enabled` (boolean) | Administer the channel | Turning it on fails if email-in is off for the server or organization, or the gateway is not configured |
| `email_in_accept_external_senders` (boolean) | Administer **and** post in the channel | Sending `true` always makes the caller the authorizing user, even if already on |

Validate both before applying any change in the request.

## Update the organization

`PATCH /realm` (administrators) gains:

| Parameter | Notes |
|---|---|
| `email_in_enabled` (boolean) | Has no effect while the server setting is off |
| `email_in_catch_all_channel_id` (integer) | `-1` for none; a non-private or archived channel is an error |

## Register response

| Field | Notes |
|---|---|
| `server_email_in_enabled` | `EMAIL_IN_ENABLED` is set and a gateway is configured |
| `realm_email_in_enabled` | |
| `realm_email_in_catch_all_channel_id` | `-1` if none |
| `email_in_enabled`, `email_in_accept_external_senders` | On every channel and subscription object |

## Events

- `stream` / `update` for the two channel properties, to users with metadata access.
- `realm` / `update` for `email_in_enabled` and `email_in_catch_all_channel_id`; `realm` / `update_dict` when archiving clears the catch-all.
- No event ever contains an address. Clients fetch it when channel settings open and after replacing it.
- Stored remote images arrive as `update_message` with `rendering_only: true`. **Unlike today's uses, `content` also changes.** The API documentation must say so, and the web app must update its cached raw content.

## Web app

**Channel settings → Settings**, shown when `server_email_in_enabled` and `realm_email_in_enabled` are true:

- Checkbox **Allow posting by email**. Disabled for users who cannot administer the channel.
- Address with a **Copy address** button, for users permitted to see it.
- **Replace address**, for channel administrators, with a confirmation that the current address will stop working.
- Checkbox **Accept email from people without an account**. Disabled, with a tooltip, unless the user can administer and post.

The existing **Generate email address** button remains.

**Organization settings**: a checkbox for email-in and a channel dropdown for the catch-all that lists only private channels, both hidden when the server setting is off.
