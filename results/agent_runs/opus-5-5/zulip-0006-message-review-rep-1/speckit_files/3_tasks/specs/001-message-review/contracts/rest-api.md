# Contract: REST API (Message Review)

Every endpoint is documented in `zerver/openapi/zulip.yaml`. Each one
has a `**Changes**: New in Zulip 14.0 (feature level ZF-XXXXXX).` note
and an `api_docs/unmerged.d/ZF-XXXXXX.md` entry created with
`tools/create-api-changelog` (FR-046; `.claude/rules/api-changelog.md`).
Routes go in `zproject/urls.py`. Views go in `zerver/views/message_review.py`.
Parameters use `typed_endpoint`.

Common objects are defined at the end. Errors use the standard
`{"result": "error", "msg", "code"}` shape. New error codes:

| Code | When |
|---|---|
| `HELD_MESSAGE_VERSION_MISMATCH` | `version` sent ≠ current. Body includes `held_message` (current item). |
| `HELD_MESSAGE_ALREADY_RESOLVED` | Item not pending. Body includes `state`, `resolved_by` (user ID or `null`), `resolution_via`, `resolved_at`. |
| `HELD_MESSAGE_CLAIMED` | Claimed by someone else. Body includes `claimed_by`, `claim_expires_at`. |
| `TOO_MANY_HELD_MESSAGES` | Per-user pending limit reached (FR-015). |

Items the user may not view return the standard 400 `"Invalid held message"`.
Existence is not revealed.

---

## Changed: `POST /messages`

When the message is held (FR-009):

```json
{"result": "success", "msg": "", "held_message_id": 42}
```

`id`, `message_url` and `message_link` are absent when the message is
held. Clients that do not support this feature level treat the
response as success without an `id`. See research R14 for the
compatibility decision.

## Changed: `PATCH /streams/{stream_id}` and `POST /users/me/subscriptions` (channel creation)

New optional parameters (FR-001–FR-005):

| Param | Type | Notes |
|---|---|---|
| `review_policy` | `"off" \| "guests" \| "new_members" \| "everyone"` | When it is not `"off"`: refused if the realm is not allowlisted, or if the review group would be Nobody. When the review group was Nobody and is not sent, the channel administrators' group is copied in (R4). |
| `can_review_messages_group` | group-setting-value (`{"new": …, "old": …}` on PATCH) | Nobody refused while policy ≠ off. |
| `can_skip_review_group` | group-setting-value | |
| `review_classifier_mode` | `"inherit" \| "custom" \| "off"` | |
| `review_classifier_url` | string URL | Required when mode = `custom`. |

Permission: channel administrators and realm administrators, via the
existing `PATCH /streams` checks.

Stream objects (in `GET /streams`, `subscriptions` in `/register`, and
`stream` events) gain `review_policy`, `can_review_messages_group`,
`can_skip_review_group`, `review_trusted_senders_group_id`
(int|null) and `review_classifier_mode`. `review_classifier_url` and
`review_classifier_token` are included **only** for users who can
administer the channel.

## Changed: `PATCH /realm`

| Param | Type | Notes |
|---|---|---|
| `message_review_classifier_url` | string URL or `""` to clear | Realm administrators only. The token is regenerated when the URL changes. |

`/register` adds `realm_message_review_available: bool` (R16) for
everyone. `realm_message_review_classifier_url` and
`realm_message_review_classifier_token` are sent to administrators
only.

## Changed: user settings

`PATCH /settings` and `/register` `user_settings` gain
`enable_message_review_email_notifications` and
`enable_message_review_push_notifications` (bool).

## Changed: `/register`

| Key | Fetch type | Description |
|---|---|---|
| `held_messages` | `held_messages` | Array of the user's own pending `HeldMessage` (sender view). |
| `review_queue_count` | `review_queue` | Number of pending items the user can act on: unclaimed or claimed by them, in channels they review, plus hand-offs to them. |
| `is_message_reviewer` | `review_queue` | True if the user is in the review group of at least one channel, or holds a handed-off claim (FR-016). |

---

## New: `GET /held_messages`

Returns the user's own pending held messages.
`{"held_messages": [HeldMessage, …]}`

## New: `GET /held_messages/{held_message_id}`

Returns `{"held_message": HeldMessage, "history": [HistoryEntry, …]}`.
The sender sees a reduced object: no classifier fields, no history
notes, and no names of reviewers who have not acted (FR-011). Reviewers
and the claimer see the full object (FR-017).

## New: `PATCH /held_messages/{held_message_id}` (sender edit, FR-012)

| Param | Type |
|---|---|
| `content` | string, optional |
| `topic` | string, optional |

Sender only, and only while pending. Topic rules (length,
`topics_policy`, `can_create_topic_group`) are re-checked with the same
helpers as `POST /messages`. Channel cannot be changed. On success it
increments `version`, re-claims attachments, re-enqueues the classifier
if applicable, and returns `{"held_message": HeldMessage}`.

## New: `DELETE /held_messages/{held_message_id}` (withdraw, FR-013)

Sender only, while pending. Content is cleared immediately. Returns
`{}`. The web client keeps the raw content locally for "Restore to
compose box" (R18).

## New: `GET /review_queue`

| Param | Type | Notes |
|---|---|---|
| `anchor` | int held_message_id, optional | Pagination: items after this anchor. |
| `num_after` | int ≤ 200, default 100 | |
| `channel_id` | int, optional | Filter. |

Returns pending items, oldest first, from channels the user reviews
plus items handed off to them (FR-017):
`{"held_messages": [HeldMessage], "found_newest": bool}`.

## New: `POST /held_messages/{held_message_id}/claim`

Requires the user to be a reviewer and not the sender. Fails with
`HELD_MESSAGE_CLAIMED` if someone else holds an active claim. Sets
`claim_expires_at = now + 30 min`.

## New: `DELETE /held_messages/{held_message_id}/claim`

Releases a claim. Allowed for the claimer or a realm administrator (FR-018).

## New: `POST /held_messages/{held_message_id}/hand_off`

| Param | Type |
|---|---|
| `user_id` | int |
| `note` | string ≤ 1000, optional |

Caller must be the active claimer. The recipient must pass
`can_receive_hand_off` (FR-033); otherwise the request fails with
`"User cannot receive this held message"` and the item is unchanged
(US3 AS7).

## New: `POST /held_messages/{held_message_id}/resolve`

| Param | Type | Notes |
|---|---|---|
| `action` | `"approve" \| "approve_and_trust" \| "reject"` | |
| `version` | int | Required (FR-020). |
| `reason` | string ≤ 1000, optional | `reject` only. Shown to the sender. |

Implicitly claims an unclaimed item (FR-019). `approve` /
`approve_and_trust` return
`{"message_id": int, "message_url": str}`. `approve_and_trust` is
refused when `can_approve_and_trust` is false (FR-026). Approval fails
with the original send error if the sender can no longer post (edge
case).

## New: `POST /held_messages/resolve` (bulk, FR-022)

| Param | Type |
|---|---|
| `items` | JSON array (≤ 50) of `{"held_message_id": int, "version": int}` |
| `action` | `"approve" \| "reject"` |
| `reason` | string, optional |

Each item is processed in its own transaction. Response:
`{"results": [{"held_message_id", "result": "success" | "error", "code"?, "msg"?, "message_id"?}]}`.
Approve & trust is not offered in bulk.

## New: `POST /message_review/classifier/test` (FR-032, US6 AS8)

| Param | Type | Notes |
|---|---|---|
| `url` | string | |
| `channel_id` | int, optional | If given, the caller must administer the channel. Otherwise the caller must be a realm administrator. |

Sends the fixed sample payload ([classifier-protocol.md](./classifier-protocol.md))
through Smokescreen. Rate-limited. Returns
`{"status_code": int | null, "elapsed_ms": int, "response_body": str /* ≤ 2000 chars */, "error": str | null}`.
A request blocked by the proxy reports `error` with the proxy's
denial. No request is made directly.

---

## Objects

### `HeldMessage`

```json
{
  "held_message_id": 42,
  "channel_id": 7,
  "topic": "install issues",
  "sender_id": 31,
  "date_sent": 1765530000,
  "content": "raw markdown",
  "rendered_content": "<p>…</p>",
  "version": 3,
  "state": "pending",
  "claimed_by": 12,
  "claim_expires_at": 1765531800,
  "claimed_via_hand_off": false,
  "classifier": {"verdict": "review", "reason": "…", "error": null, "version": 3},
  "can_approve_and_trust": true
}
```

`claimed_by` is `null` when there is no active claim. `classifier` is
`null` when no classifier applies, and is omitted from the sender's
view. `can_approve_and_trust` is computed for the requesting user and
omitted for the sender. Sender's view: `status` is
`"waiting_for_review"` or `"in_review"` instead of the claim fields
(FR-011).

### `HistoryEntry`

```json
{"type": "handed_off", "user_id": 12, "timestamp": 1765530600, "version": 3,
 "via": "queue", "data": {"to_user_id": 15, "note": "You know this topic"}}
```
