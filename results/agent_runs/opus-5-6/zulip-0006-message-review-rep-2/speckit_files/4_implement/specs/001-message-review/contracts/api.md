# Contract: HTTP API

All endpoints are documented in `zerver/openapi/zulip.yaml`. They require a signed-in user unless stated. An inaccessible and a missing item give the same response: HTTP 404, "Held message does not exist".

## Changed endpoints

### `POST /messages`

When the message is held, the response is successful and has no `id`, `message_url` or `message_link`:

```json
{"result": "success", "msg": "", "held_message_id": 42}
```

| Error code | When |
|---|---|
| `TOO_MANY_HELD_MESSAGES` | The sender already has the maximum number pending. Includes `limit`. |
| `BAD_REQUEST` | A message that would be held has `widget_content`. |

### `PATCH /messages/{message_id}` and `POST /submessage`

New error `MESSAGE_REVIEW_REQUIRED` when the change would bypass review.

### `PATCH /streams/{stream_id}`, `POST /users/me/subscriptions`, `POST /channels/create`

New optional parameters `review_policy` (`"off"`, `"guests"`, `"new_members"`, `"everyone"`), `can_review_messages_group` and `can_skip_review_group`. The first two are validated together. Channel objects gain the same fields. Editing requires permission to administer the channel.

### `PATCH /settings`

New `enable_review_email_notifications`, `enable_review_push_notifications`.

## Sender

| Endpoint | Purpose |
|---|---|
| `GET /held_messages` | Own pending messages, plus rejected and expired ones not dismissed |
| `PATCH /held_messages/{id}` | `content`, `topic`; returns the new `version` |
| `DELETE /held_messages/{id}` | Withdraw; returns `content`, `topic` and `channel_id` once |
| `POST /held_messages/{id}/dismiss` | Close the "not approved" notice |

Sender view:

```json
{
  "held_message_id": 42, "channel_id": 7, "topic": "welcome",
  "content": "Hi", "rendered_content": "<p>Hi</p>",
  "timestamp": 1767225600, "last_edit_timestamp": null, "version": 1,
  "status": "waiting"
}
```

`status` is `waiting`, `in_review`, `rejected` or `expired`. The last two have `rejection_reason` and no `topic`, `content` or `rendered_content`. A classifier rejection has a null reason. The view never has reviewer, claim, classifier or history fields. Editing or withdrawing a resolved item returns `HELD_MESSAGE_ALREADY_RESOLVED`.

## Reviewer

| Endpoint | Parameters |
|---|---|
| `GET /review_queue` | `after_id`, `limit` (max 100). Oldest first. Returns `is_reviewer`, `items` and `has_more`. |
| `GET /review_queue/{id}` | Also serves rejected and expired items while retained |
| `GET /review_queue/{id}/history` | |
| `POST /review_queue/{id}/claim` | |
| `DELETE /review_queue/{id}/claim` | Claimer, or an organization administrator; an administrator's response has no item data |
| `GET /review_queue/{id}/handoff_candidates` | People who can receive this item |
| `POST /review_queue/{id}/handoff` | `user_id`, `note` (max 1,000 characters) |
| `POST /review_queue/{id}/resolve` | `action`, `version`, `reason` (reject only, max 1,000 characters) |
| `POST /review_queue/resolve` | `action` (`approve` or `reject`), `reason`, `items`: up to 50 `{held_message_id, version}` |

`action` is `approve`, `approve_and_trust` or `reject`.

Reviewer view:

```json
{
  "held_message_id": 42, "channel_id": 7, "topic": "welcome",
  "sender_id": 10, "trust_user_id": 10, "can_trust_sender": true, "can_resolve": true,
  "content": "Hi", "rendered_content": "<p>Hi</p>", "attachments": [],
  "timestamp": 1767225600, "last_edit_timestamp": null, "version": 1,
  "claim": {"user_id": 11, "expires_at": 1767227400},
  "classifier": {"status": "needs_review", "verdict": "review", "reason": "Unsure", "error": null}
}
```

`trust_user_id` differs from `sender_id` for a bot, so clients can say whom **Approve & trust** will trust. `can_trust_sender` is false when the skip-review group is role-based or directly contains such a group, and when there is no person or bot to trust.

### Errors for a decision

| Code | Meaning | Extra data |
|---|---|---|
| `HELD_MESSAGE_CHANGED` | Decision was on an older version; nothing applied | `item`: latest reviewer view |
| `HELD_MESSAGE_CLAIMED` | Someone else holds the claim | `claimer_id` |
| `HELD_MESSAGE_ALREADY_RESOLVED` | Already final | `outcome`, `resolved_at`, `resolved_by` |
| `HELD_MESSAGE_DELIVERY_BLOCKED` | Sender may no longer post this; still pending | `reason` |
| `CANNOT_REVIEW_OWN_MESSAGE` | Own message, or own bot's | |
| `CANNOT_TRUST_SENDER` | Trusting is not available here; nothing applied | |

The bulk endpoint always returns success with `results`: one `{held_message_id, result, code, msg}` per item, in order. Each item has its own transaction. After 20 seconds, remaining items are returned with the code `NOT_PROCESSED` so the client can send them again.

## Channel and organization review settings

These require permission to administer the channel, or organization administrator for `/realm`.

| Endpoint | Purpose |
|---|---|
| `GET /streams/{stream_id}/review_settings` | Classifier mode, custom address, `realm_default_classifier_configured` (boolean only), trusted sender IDs, `pending_count`, `has_eligible_reviewer`, `pending_without_reviewer_count`. Organization administrators also get active claims as item ID, claimer and time. |
| `PATCH /streams/{stream_id}/review_settings` | `classifier_mode`, `classifier_url` |
| `POST /streams/{stream_id}/trusted_senders` | `user_id` |
| `DELETE /streams/{stream_id}/trusted_senders/{user_id}` | |
| `POST /streams/{stream_id}/review_classifier/test` | `classifier_url` |
| `GET`, `PATCH /realm/review_classifier` | Default address |
| `POST /realm/review_classifier/test` | `classifier_url` |

Counts reveal no content, sender or topic. The test response is defined in [classifier.md](classifier.md#test).

## Limits (server settings)

| Setting | Default |
|---|---|
| `MAX_PENDING_HELD_MESSAGES_PER_USER` | 20 |
| `MESSAGE_REVIEW_REALMS` | `None` (all organizations) |
| `RATE_LIMITING_RULES["message_review_classifier_test_by_user"]` | 5 per minute |
| `RATE_LIMITING_RULES["message_review_email_link_by_ip"]` | 30 per minute |
