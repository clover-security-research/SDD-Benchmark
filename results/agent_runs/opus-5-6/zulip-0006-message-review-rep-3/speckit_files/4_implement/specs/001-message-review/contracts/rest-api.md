# Contract: REST API

All endpoints are documented in `zerver/openapi/zulip.yaml` and use the standard response envelope. "Not found" always means the same error, `{"code": "BAD_REQUEST", "msg": "Invalid held message"}`, whether or not the item exists.

## Changes to existing endpoints

- **`POST /messages`**, when held: `{"id": 0, "held_message_id": 31, "held_message_version": 1}`. New errors: `HELD_MESSAGE_LIMIT_REACHED`.
- **`PATCH /messages/{message_id}`**: new error `REVIEW_REQUIRED_FOR_EDIT` when the user would be held in the current channel (content or topic) or target channel (move).
- **`POST /users/me/subscriptions`, `POST /channels/create`, `PATCH /streams/{stream_id}`**: new parameters `review_policy`, `can_review_messages_group`, `can_skip_review_group`; `PATCH` also accepts `trusted_senders_group` with direct members only. New error `INVALID_REVIEW_GROUP`.
- **`GET /streams`, `GET /users/me/subscriptions`, `POST /register`**: return the four channel fields.
- **`PATCH /settings`, `PATCH /realm/user_settings_defaults`**: the two reviewer notification settings.

## For senders

| Endpoint | Purpose |
|---|---|
| `GET /held_messages` | Own waiting items, and rejected or expired ones not dismissed |
| `GET /held_messages/{id}` | One item |
| `PATCH /held_messages/{id}` | `content`, `topic`; waiting items only; limited to 10 edits per 10 minutes |
| `DELETE /held_messages/{id}` | Withdraw. Returns `stream_id`, `topic`, `content`, `deleted_attachment_path_ids` once |
| `POST /held_messages/{id}/dismiss` | Dismiss a rejection |

Sender view: `id`, `version`, `state` (`waiting`, `in_review`, `rejected`, `expired`), `stream_id`, `topic`, `content`, `rendered_content`, `timestamp`, `position_message_id`, `has_mentions`, `rejection_reason`. It never includes the reviewer, notes, history or classifier data. A classifier rejection looks like any other, without a reason.

## For reviewers

| Endpoint | Purpose |
|---|---|
| `GET /message_reviews` | Queue, oldest first. `state` (`waiting` or `rejected`), `after_id`, `limit` (max 100), or `ids`. Also returns `is_reviewer` |
| `GET /message_reviews/{id}` | One item with history |
| `POST /message_reviews/{id}/claim` | Claim; channel reviewers only |
| `DELETE /message_reviews/{id}/claim` | Release; claimer or organization administrator |
| `GET /message_reviews/{id}/hand_off_recipients` | Eligible user IDs; claimer only |
| `POST /message_reviews/{id}/hand_off` | `recipient_id`, `note` (max 500) |
| `POST /message_reviews/{id}/resolve` | `version`, `action` (`approve`, `approve_and_trust`, `reject`), `reason` |
| `POST /message_reviews/resolve` | `items`: up to 50 `{id, version}`; `action` (`approve`, `reject`); `reason` |

Reviewer view: sender view fields plus `sender_id`, `stream_name`, `is_private_channel`, `widget_content`, `attachments` (`name`, `size`, `path_id`), `claimed_by_user_id`, `claim_expires_at`, `claimed_by_hand_off`, `classifier` (`state`, `verdict`, `reason`, `error`), `can_resolve`, `can_trust`, `history`. For the user's own items, `is_own_item` is true and claim, classifier and history are omitted.

Bulk resolution handles each item in its own transaction and returns HTTP 200 with `resolved: [ids]` and `not_resolved: [{id, code, msg}]`.

| Error code | Meaning | Extra data |
|---|---|---|
| `HELD_MESSAGE_VERSION_MISMATCH` | Edited since; nothing was done | `item`, the current version |
| `HELD_MESSAGE_CLAIMED` | Claimed by someone else | `claimed_by_user_id` |
| `HELD_MESSAGE_ALREADY_RESOLVED` | Already resolved | `state`, `resolved_at` |
| `HELD_MESSAGE_CANNOT_DELIVER` | Sender may no longer post this | explanation in `msg` |
| `CANNOT_REVIEW_OWN_MESSAGE` | Own or own bot's message | |

## For administrators

| Endpoint | Who | Purpose |
|---|---|---|
| `GET /streams/{id}/message_review` | Channel and organization administrators | `has_active_reviewers`, `classifier_mode`, `classifier_url` (only if allowed to edit it and set on this channel), `has_organization_classifier`, `claims` (organization administrators: `held_message_id`, `claimed_by_user_id`, `claimed_at`) |
| `PUT /streams/{id}/message_review/classifier` | As above, with content access if private | `mode` (`inherit`, `custom`, `off`), `url` |
| `GET`, `PUT /realm/message_review/classifier` | Organization administrators | Organization default |
| `POST /streams/{id}/message_review/classifier/test`, `POST /realm/message_review/classifier/test` | Those who may edit the setting | `url`; see [classifier.md](./classifier.md) |
| `GET /realm/message_review/audit_log` | Organization administrators | Review entries, newest first, paginated |
| `GET /realm/message_review/statistics` | Organization administrators | `days` (max 365): held per day, median seconds to resolution, counts by outcome, shares by classifier and email |

The channel response never says how many messages wait, since that would reveal their existence to administrators who don't review the channel.
