# Contract: REST API

All changes are documented in `zerver/openapi/zulip.yaml` with an `api_docs/unmerged.d/` changelog entry. `GET /streams/{stream_id}/email_address` is unchanged.

## Channel endpoints

| Endpoint | Who may call it |
| -------- | --------------- |
| `GET /streams/{stream_id}/email_in` | Anyone who can post in the channel, or can administer it |
| `PATCH /streams/{stream_id}/email_in` | Channel administrators |
| `POST /streams/{stream_id}/email_in/replace_address` | Channel administrators |

`PATCH` takes optional booleans `enabled` and `accept_outside_mail`. Sending `accept_outside_mail=true` when it is already on records the caller as the person who enabled it. `POST` takes no parameters.

All three return the resulting state:

```json
{
    "result": "success",
    "msg": "",
    "enabled": true,
    "address": "channel+12+0123456789abcdef0123456789abcdef@zulip.example.com",
    "accept_outside_mail": true,
    "outside_mail_status": "active"
}
```

- `address` is `null` when email-in is off **or the caller cannot currently post in the channel**, including for administrators.
- `outside_mail_status` is `off`, `active`, or `needs_reenabling`.

**Errors**

| Case | Response |
| ---- | -------- |
| Channel missing, or caller cannot see it | "Invalid channel ID", identical in both cases |
| Caller can see it but may neither post nor administer | Existing permission error |
| Enabling outside mail without being able to post | Existing "Not authorized to send" error |
| Archived channel | Existing archived-channel error |
| Feature off on this server | "Email-in is not enabled on this server." |

## Organization setting

`PATCH /realm` accepts `email_catch_all_channel_id` (administrators only; `-1` turns it off). It fails if the channel is not private, is archived, or is inaccessible to the caller, or if the server does not host exactly one organization.

## `POST /register`

| Field | Event type | Meaning |
| ----- | ---------- | ------- |
| `server_email_in_enabled` | `realm` | Whether to show the channel settings controls |
| `server_email_catch_all_available` | `realm` | Whether to show the organization setting |
| `realm_email_catch_all_channel_id` | `realm` | `-1` if unset; updated by `realm/update` events |

As with `realm_moderation_request_channel_id`, the numeric ID is visible to all members, but not the channel's name.
