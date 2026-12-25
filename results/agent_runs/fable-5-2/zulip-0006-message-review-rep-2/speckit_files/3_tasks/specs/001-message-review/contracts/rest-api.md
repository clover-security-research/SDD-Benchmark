# Contract: REST API

All endpoints exist under both `/json/` (session) and `/api/v1/` (API key),
are registered in `zproject/urls.py` with `rest_path`, implemented with
`@typed_endpoint`, and documented in `zerver/openapi/zulip.yaml` with a
changelog entry created by `tools/create-api-changelog`
(`.claude/rules/api-changelog.md`). Errors use the standard
`{"result": "error", "msg", "code"}` shape.

Every endpoint returns `BAD_REQUEST` "Message review is not enabled" when
`realm.message_review_enabled()` is false. Every endpoint that names a held
message obtains it through `access_held_message_as_sender` or
`access_held_message_for_review` (research R-05); a held message the caller
may not access is indistinguishable from one that does not exist
("Invalid held message ID").

## Objects

### `HeldMessageForSender`

```json
{
  "held_message_id": 17,
  "stream_id": 5,
  "topic": "install help",
  "content": "How do I ...",
  "rendered_content": "<p>How do I ...</p>",
  "timestamp": 1798200000,
  "version": 2,
  "review_state": "waiting",
  "outcome": null,
  "rejection_reason": null
}
```

- `review_state`: `"waiting"` | `"in_review"` (pending only).
- `outcome`: `null` | `"approved"` | `"rejected"` | `"withdrawn"` |
  `"expired"`; with `"approved"` the object also has `message_id`.
- No other fields. In particular no reviewer IDs, notes, history or
  classifier data (FR-014).

### `HeldMessageForReviewer`

```json
{
  "held_message_id": 17,
  "stream_id": 5,
  "topic": "install help",
  "sender_id": 31,
  "content": "How do I ...",
  "rendered_content": "<p>How do I ...</p>",
  "timestamp": 1798200000,
  "date_held": 1798200000,
  "last_edit_timestamp": 1798200300,
  "version": 2,
  "state": "pending",
  "has_mention": true,
  "attachments": [{"id": 9, "name": "log.txt", "size": 1204, "path_id": "2/ab/log.txt"}],
  "claim": {"user_id": 12, "claimed_at": 1798200400, "expires_at": 1798202200, "via_handoff": false},
  "handoff_note": null,
  "classifier": {"status": "answered", "verdict": "review", "reason": "Possible advert", "error": null, "version": 2},
  "permitted_actions": ["approve", "approve_and_trust", "reject", "release", "hand_off"],
  "resolution": null
}
```

- `claim` is `null` when there is no effective claim.
- `permitted_actions` is computed for the requesting user by
  `get_review_capabilities`; the server enforces the same set.
- `resolution` (for rejected/expired items within retention):
  `{"state", "resolved_at", "resolved_by_user_id", "route", "reason"}`.

## Changed endpoints

### `POST /messages`

New error when the message was accepted and held (research R-17):

```json
{
  "result": "error",
  "code": "MESSAGE_HELD_FOR_REVIEW",
  "msg": "Your message was received and is waiting for review. Do not send it again.",
  "held_message_id": 17
}
```

HTTP 400. The held message has been stored when this is returned. Sending
fails as today, with today's errors, when any existing check fails; nothing
is held in that case (FR-007). New error when the sender is at the cap:
`code: "HELD_MESSAGE_LIMIT_REACHED"`, nothing stored (FR-016).

### `PATCH /messages/{message_id}`

New refusal (`code: "MESSAGE_REVIEW_REQUIRED"`) for content edits, topic
changes and moves described in research R-18.

### `PATCH /streams/{stream_id}` and `POST /users/me/subscriptions`

New optional parameters: `review_policy` (`"off" | "guests" | "new_members"
| "everyone"`), `can_review_messages_group`,
`can_skip_message_review_group` (group-setting values, as other channel
permissions), `message_review_classifier_mode` (`"inherit" | "custom" |
"off"`), `message_review_classifier_url`.

- Permission: channel administrator (existing check). Private channel:
  also content access, else `CANNOT_ADMINISTER_CHANNEL`-style refusal.
- `review_policy != "off"` with a Nobody review group → error.
- URL validation errors (research R-13) → error naming the reason; no
  request is made.
- Channel objects (`GET /streams`, subscriptions, `/register`, `stream`
  events) gain the fields listed in data-model §5.

### `PATCH /realm`

New parameter `message_review_default_classifier_url` (organization
administrators). Same URL validation.

### `PATCH /settings`, `PATCH /realm/user_settings_defaults`

New booleans `enable_review_queue_email_notifications`,
`enable_review_queue_push_notifications`.

### `POST /register`

- `realm_message_review_enabled: bool`
- `max_pending_held_messages_per_user: int`
- With `fetch_event_types` including `held_messages`:
  `held_messages: HeldMessageForSender[]` (the user's own pending items).
- With `review_queue`: `review_queue: {"pending_count": int}`; the count is
  0 for users who review nothing.

## New endpoints — sender

| Method and path | Purpose | Notes |
|---|---|---|
| `GET /held_messages` | Own pending items | Same as register state. |
| `PATCH /held_messages/{id}` | Edit `content` and/or `topic` | Pending only. Runs every new-message check as the sender. Response: updated `HeldMessageForSender`. Otherwise `HELD_MESSAGE_ALREADY_RESOLVED` with `outcome` (scenario 2.6). |
| `DELETE /held_messages/{id}` | Withdraw | Pending only; content deleted. |

## New endpoints — reviewer

| Method and path | Purpose | Parameters |
|---|---|---|
| `GET /held_messages/review_queue` | Pending items the caller may review, oldest first | `anchor_id` (optional), `limit` (≤ 100), `include_resolved` (bool; rejected/expired within retention, review-group members only). Response: `items: HeldMessageForReviewer[]`, `found_newest: bool`, `pending_count: int`. |
| `GET /held_messages/{id}/review` | One item, current version | |
| `GET /held_messages/{id}/history` | History entries | `{event_type, timestamp, actor_user_id, route, version, extra}`. |
| `POST /held_messages/{id}/claim` | Claim | Fails `HELD_MESSAGE_ALREADY_CLAIMED` (`claimed_by_user_id`). Review-group members only. |
| `DELETE /held_messages/{id}/claim` | Release own claim | |
| `POST /held_messages/{id}/hand_off` | Hand to a colleague | `to_user_id`, `note` (≤ 1000). Caller must hold the claim. Target rules: FR-024. |
| `POST /held_messages/{id}/approve` | Approve | `expected_version` (required), `trust_sender` (bool, default false). |
| `POST /held_messages/{id}/reject` | Reject | `expected_version` (required), `reason` (≤ 1000, optional). |
| `POST /held_messages/bulk` | Bulk approve/reject | `action` (`"approve" | "reject"`), `items: [{held_message_id, expected_version}]` (≤ 50), `reason`. Response `results: [{held_message_id, result, code?, msg?}]`; HTTP 200 even when some items fail. |

Approve/reject error codes:

| Code | Meaning | Extra data |
|---|---|---|
| `HELD_MESSAGE_CHANGED` | `expected_version` is stale; nothing done | `held_message` (current reviewer object) |
| `HELD_MESSAGE_ALREADY_CLAIMED` | Effective claim by someone else | `claimed_by_user_id` |
| `HELD_MESSAGE_ALREADY_RESOLVED` | Not pending | `state`, `resolved_at` |
| `HELD_MESSAGE_SENDER_CANNOT_POST` | Re-check failed at approval; nothing delivered | `reason` (the send error text) |
| `HELD_MESSAGE_TRUST_NOT_PERMITTED` | `trust_sender` not allowed (FR-031); nothing done, including no approval | |

Approve success: `{"result": "success", "message_id": 123456}`.

## New endpoints — administration

| Method and path | Who | Purpose |
|---|---|---|
| `GET /held_messages/claims` | Organization administrators | Claims in the realm: `[{held_message_id, stream_id, claimed_by_user_id, claimed_at}]`. No content, topic or sender (FR-022). |
| `DELETE /held_messages/{id}/claim?as_admin=true` | Organization administrators | Release any claim. Response has no item data. |
| `POST /streams/{stream_id}/message_review_classifier/test` | Channel administrators (with content access on private channels) | `url` (optional; defaults to the saved effective classifier). Response `{ok, status_code, duration_ms, body_preview}`; `body_preview` ≤ 2000 chars, plain text. Rate-limited per user. |
| `POST /realm/message_review_classifier/test` | Organization administrators | Same for the default classifier. |

## Permission summary (server-enforced, independent of client)

| Action | Sender | Review-group member | Hand-off claim holder | Org admin only |
|---|---|---|---|---|
| View item | own, sender view | yes | that item | no |
| Edit / withdraw | own, pending | no | no | no |
| Claim | never own | yes | — | no |
| Release | — | own claim | own claim | any claim |
| Hand off | — | own claim | own claim | no |
| Approve / reject | never own | yes, unless claimed by another | yes | no |
| Approve & trust | never | per FR-031 | never | no |
| History | no | yes | yes | no |
