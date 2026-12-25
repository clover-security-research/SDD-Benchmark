# Contract: REST API

All endpoints are documented in `zerver/openapi/zulip.yaml` and an `api_docs/unmerged.d/ZF-*.md` changelog file. Unknown, foreign and inaccessible items all return `Invalid held message ID`.

## Changed endpoints

**`POST /messages`**: when held, returns `{"held": true, "held_message_id": 71, "id": 0}`. `id` is a compatibility placeholder. `message_url`, `message_link` and `automatic_new_visibility_policy` are absent.

**`PATCH /messages/{id}`**: moving to a channel where the caller would be held fails with `MESSAGE_REVIEW_REQUIRED`.

**`PATCH /streams/{id}`**: new optional `review_policy`, `can_review_messages_group`, `skip_review_group`, `review_classifier_url` (string or JSON `null`).

**`PATCH /realm`**: new `default_review_classifier_url`, organization administrators only.

**`PATCH /settings`**: new `enable_review_push_notifications`, `enable_review_email_notifications`.

## Objects

**Sender view**, the only one a sender ever receives:

```json
{"held_message_id": 71, "stream_id": 9, "topic": "install issues", "content": "...",
 "rendered_content": "<p>...</p>", "timestamp": 1798160000, "anchor_message_id": 5120,
 "version": 2, "status": "waiting", "resolved_at": null, "reason": null,
 "delivered_message_id": null}
```

`status`: `waiting`, `in_review`, `approved`, `rejected`, `withdrawn`, `expired`. For classifier rejections `reason` is null and nothing indicates the classifier.

**Reviewer view**: the fields above without `anchor_message_id`, plus

```json
{"sender_id": 31, "sender_full_name": "...", "attachments": [{"id": 4, "name": "log.txt", "size": 812}],
 "claim": {"user_id": 12, "expires_at": 1798161800, "is_hand_off": false},
 "classifier": {"status": "answered", "verdict": "review", "reason": "...", "error": null},
 "can_approve_and_trust": true}
```

`GET /held_messages/{id}` adds `history` for reviewers.

## New endpoints

| Endpoint | Who | Notes |
|----------|-----|-------|
| `GET /held_messages` | Any user | `role=reviewer` (default) or `sender`; `state=pending` (default) or `rejected` (includes expired); `after_id`, `limit` (100, at most 500). Oldest first. Returns `held_messages`, `found_newest` |
| `GET /held_messages/{id}` | Sender or reviewer | View depends on the caller; the sender view wins |
| `PATCH /held_messages/{id}` | Sender | `content`, `topic`. Returns the sender view. Rate limited |
| `DELETE /held_messages/{id}` | Sender | Withdraws. Returns `content`, `topic`, `deleted_attachments` for restoring |
| `POST /held_messages/{id}/claim` | Reviewer | |
| `POST /held_messages/{id}/release` | Claimer, organization administrator | Never returns content |
| `POST /held_messages/{id}/hand_off` | Claimer | `user_id`, `note` |
| `POST /held_messages/{id}/resolve` | Claimer, or any channel reviewer if unclaimed | `action`: `approve`, `approve_and_trust`, `reject`; `version`, required to approve; `reason`, for reject only |
| `POST /held_messages/resolve` | As above, per item | `items`: 1 to 50 of `{held_message_id, version}`; `action`: `approve` or `reject`; `reason`. Returns `resolved` and `failed: [{held_message_id, code, msg}]` with HTTP 200 |
| `GET /streams/{id}/review` | People who administer the channel | `trusted_senders_group_id`, `trusted_sender_ids`, `has_default_classifier`, `warnings`; `review_classifier_url` only with content access |
| `POST /streams/{id}/review/classifier_test` | Channel administration plus content access | `url`. See [classifier-protocol.md](classifier-protocol.md). Rate limited |

`warnings`: `new_member_threshold_is_zero`, `no_active_reviewer_with_access`, `everyone_skips_review`.

Trusted senders are changed through the existing `POST /user_groups/{id}/members`, which for these groups requires administering the channel. Adding by hand is allowed to the same people.

## Errors

| Code | When | Extra data |
|------|------|-----------|
| `HELD_MESSAGE_LIMIT_REACHED` | A send would exceed the limit | `limit` |
| `HELD_MESSAGE_ALREADY_RESOLVED` | Any action on a resolved item | `status`, `resolved_at`; `delivered_message_id` if the caller can access it |
| `HELD_MESSAGE_VERSION_MISMATCH` | Approval of an older version | `held_message`, the current reviewer view |
| `HELD_MESSAGE_CLAIMED` | Claimed by someone else | `claimed_by_user_id` |
| `HELD_MESSAGE_OWN_MESSAGE` | Own or own bot's message | |
| `HELD_MESSAGE_DELIVERY_FAILED` | The sender could not send this now | `reason`; the item stays pending |
| `MESSAGE_REVIEW_REQUIRED` | Moving into a reviewed channel | |
| `REVIEW_GROUP_REQUIRED` | *Nobody* as review group with review on | |
