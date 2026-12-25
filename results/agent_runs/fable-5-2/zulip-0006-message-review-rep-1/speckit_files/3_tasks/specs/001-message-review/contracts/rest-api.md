# Contract: REST API

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

All endpoints are under `/api/v1` (and `/json` for the web app), use Zulip's standard
authentication, the standard response envelope (`{"result": "success" | "error", "msg": ...}`)
and `@typed_endpoint` parameter validation. They are documented in `zerver/openapi/zulip.yaml`
with a changelog entry created by `tools/create-api-changelog`. Each is refused with the
standard error when the feature is not enabled for the organization (FR-054).

Conventions used below:

- **Not found = not entitled.** Any request about a held message that does not exist, or that
  the caller is not entitled to, returns HTTP 400 with `code: "BAD_REQUEST"` and
  `msg: "Invalid held message"`. The two cases are indistinguishable (FR-011, FR-023).
- **Version.** `version` is the integer from the item the caller was shown (FR-031).
- Named error codes are new subclasses of `JsonableError` in `zerver/lib/exceptions.py`.

## 1. Changed: `POST /messages`

When the message is held (FR-010):

```json
{
  "result": "success",
  "msg": "",
  "held": true,
  "held_message_id": 57
}
```

- No `id`, `message_url` or `message_link` is returned. Clients must not treat
  `held_message_id` as a message ID.
- When the message is not held the response is unchanged (no `held` key).
- New error: `code: "TOO_MANY_HELD_MESSAGES"` — "You have too many messages waiting for
  review." (FR-013).
- All existing errors are returned before review is considered; nothing is held when the
  sender may not post (FR-009).

## 2. Sender endpoints

### `GET /held_messages`

The caller's own waiting messages. Response: `{"held_messages": [SenderHeldMessage, ...]}`.

**`SenderHeldMessage`** (everything the sender may know, FR-018):

| Field | Type | Notes |
|-------|------|-------|
| `held_message_id` | int | |
| `stream_id` | int | |
| `topic` | string | |
| `content` | string | As written. |
| `rendered_content` | string | |
| `timestamp` | int | Original send time (UNIX seconds). |
| `last_edit_timestamp` | int \| null | |
| `version` | int | |
| `status` | `"waiting"` \| `"in_review"` | |

Never included: claimer, resolver, hand-off notes, history, classifier verdict or reason.

### `PATCH /held_messages/{held_message_id}`

Sender edits a waiting message (FR-015). Parameters: `content` (optional), `topic` (optional);
at least one. The channel cannot be changed. Runs every check that sending runs. Response:
`{"held_message": SenderHeldMessage}`.

Errors: `Invalid held message` (not the sender, or no such item); `HELD_MESSAGE_NOT_WAITING`
(already approved, rejected, withdrawn or expired); any error sending would give.

### `DELETE /held_messages/{held_message_id}`

Sender withdraws (FR-017). Content and attachments are deleted. Errors as for `PATCH`.

## 3. Reviewer endpoints

### `GET /review_queue`

Waiting items of every channel the caller reviews, plus items the caller holds a claim on,
oldest first (FR-022). Response: `{"review_queue": [ReviewQueueItem, ...]}`. Users who are not
reviewers and hold no claim get an empty list.

**`ReviewQueueItem`**:

| Field | Type | Notes |
|-------|------|-------|
| `held_message_id` | int | |
| `stream_id` | int | |
| `topic` | string | |
| `sender_id` | int | |
| `content` | string | |
| `rendered_content` | string | Attachment links work for the caller while entitled (FR-020). |
| `timestamp` | int | |
| `last_edit_timestamp` | int \| null | |
| `version` | int | Send back with approve. |
| `mentions` | object | `{user_ids: int[], user_group_ids: int[], stream_wildcard: bool, topic_wildcard: bool}` |
| `claimed_by` | int \| null | User ID of the current claimer. |
| `claimed_timestamp` | int \| null | |
| `claim_expires_timestamp` | int \| null | |
| `handoff` | object \| null | `{from_user_id, note}` when the current claim came by hand-off. |
| `classifier` | object \| null | `{status: "pending" \| "review" \| "error", reason: string \| null}` |
| `can_trust` | bool | Whether Approve & trust is available to **this caller** (FR-035). |

### `GET /held_messages/{held_message_id}/review`

One item with its history, for people entitled to review it; also serves rejected and expired
items to the channel's reviewers for 30 days (FR-038).

Response: `{"held_message": ReviewQueueItem & {state, resolution}, "history": [HistoryEntry]}`

**`HistoryEntry`**: `{id, event_type, timestamp, acting_user_id | null, via | null, data}` where
`event_type` ∈ `created`, `edited`, `claimed`, `released`, `lapsed`, `handed_off`,
`classified`, `resolved`, `withdrawn`, `expired`; `via` ∈ `queue`, `email`, `classifier`,
`system`, `sender`; `data` as in the data model. Never contains message content.

### `POST /held_messages/{held_message_id}/claim`

Claim an unclaimed item (channel reviewers only). Error `HELD_MESSAGE_CLAIMED` with
`claimed_by` if someone else holds it.

### `POST /held_messages/{held_message_id}/release`

Release a claim. Allowed for the claimer and for organization administrators (FR-025). The
administrator response contains no item data.

### `POST /held_messages/{held_message_id}/handoff`

Parameters: `to_user_id` (int), `note` (string ≤ 500, optional). Caller must be the claimer.
The recipient must be an active human reviewer (FR-021) with content access to the channel and
must not be the sender (FR-026). All recipient refusals return the same
`HELD_MESSAGE_INVALID_HANDOFF_RECIPIENT` error.

### `POST /held_messages/{held_message_id}/resolve`

| Parameter | Type | Notes |
|-----------|------|-------|
| `action` | `"approve"` \| `"approve_and_trust"` \| `"reject"` | |
| `version` | int | Required for `approve` and `approve_and_trust`. |
| `reason` | string ≤ 500 | Optional; `reject` only. Shown to the sender. |

Caller must be the claimer, or a channel reviewer of an unclaimed item (claims and resolves in
one step, FR-030).

Success: `{"held_message_id", "state": "approved" | "rejected", "message_id": int | null,
"trusted": bool}`.

Errors (none of them changes the item):

| Code | When | Extra data |
|------|------|-----------|
| `BAD_REQUEST` "Invalid held message" | Not entitled or no such item | – |
| `HELD_MESSAGE_VERSION_MISMATCH` | Sender edited since `version` (FR-031) | `held_message`: current `ReviewQueueItem` |
| `HELD_MESSAGE_CLAIMED` | Claimed by someone else | `claimed_by` |
| `HELD_MESSAGE_ALREADY_RESOLVED` | No longer waiting | `state`, `resolved_timestamp`, `resolved_by` (user ID or null) |
| `HELD_MESSAGE_SELF_APPROVAL` | Caller is the sender, the sender's bot owner, or the sender's bot (FR-027) | – |
| `HELD_MESSAGE_NOT_DELIVERABLE` | Sender inactive or could not post this message now (FR-032) | `reason`: the error sending would give |
| `HELD_MESSAGE_TRUST_NOT_ALLOWED` | `approve_and_trust` without the conditions of FR-035 | – |

### `POST /held_messages/bulk_resolve`

| Parameter | Type | Notes |
|-----------|------|-------|
| `action` | `"approve"` \| `"reject"` | No `approve_and_trust` in bulk (FR-028). |
| `items` | `[{held_message_id, version}]` | 1 to 50 items; more is refused as a whole. `version` required for `approve`. |
| `reason` | string ≤ 500 | Optional; `reject` only. |

Each item is processed in its own transaction under exactly the rules of `resolve`. Response:

```json
{
  "result": "success",
  "results": [
    {"held_message_id": 57, "result": "success", "state": "approved", "message_id": 9001},
    {"held_message_id": 58, "result": "error", "code": "HELD_MESSAGE_VERSION_MISMATCH", "msg": "..."},
    {"held_message_id": 59, "result": "error", "code": "BAD_REQUEST", "msg": "Invalid held message"}
  ]
}
```

### `GET /held_messages/claims` (organization administrators)

`{"claims": [{held_message_id, stream_id, claimed_by, claimed_timestamp, claim_expires_timestamp}]}`
— no sender, topic or content.

## 4. Channel review settings

### Changed: `PATCH /streams/{stream_id}`, `POST /users/me/subscriptions`, `GET /streams`, subscription objects

New properties, following the existing group-setting conventions:

| Property | Type | Notes |
|----------|------|-------|
| `review_policy` | `"off"` \| `"guests"` \| `"new_members"` \| `"everyone"` | Default `off`. |
| `can_review_messages_group` | group-setting value | Requires content access to change (FR-006). |
| `can_skip_review_group` | group-setting value | |

New errors: review group may not be empty while the policy is on (FR-003); "Channel content
access is required." when turning the policy on, or changing the review group, without it.

Server capability: `/register`'s `server_supported_permission_settings` lists both groups.

### `GET /streams/{stream_id}/review_classifier`

For users who can administer the channel **and** have content access. Response:
`{"mode": "inherit" | "custom" | "off", "url": string | null, "has_organization_default": bool}`.
The organization default address itself is returned only to organization administrators.

### `PATCH /streams/{stream_id}/review_classifier`

Same permission. Parameters: `mode`, `url` (required iff `mode` is `custom`; `http`/`https`
only). No event carries the address.

### `POST /streams/{stream_id}/review_classifier/test`

Same permission; rate-limited per user. Parameter: `url`. Sends the artificial sample of
[classifier-webhook.md](./classifier-webhook.md). Response:
`{"status_code": int | null, "elapsed_ms": int, "body": string (≤ 2,000 characters),
"error": string | null}`. A destination the server does not allow gives
`error: "Destination not allowed"` and no request reaches it (FR-045).

### `GET` / `PATCH /realm/message_review` (organization administrators)

`{"default_review_classifier_url": string | null}`. Not part of `PATCH /realm` and not in
realm events.

## 5. User settings

`PATCH /settings` and `PATCH /realm/user_settings_defaults` accept
`enable_review_queue_email_notifications` and `enable_review_queue_push_notifications`
(booleans), with the usual `user_settings` events.

## 6. `POST /register`

| Key | `fetch_event_types` | Notes |
|-----|---------------------|-------|
| `realm_message_review_enabled` | `realm` | bool (FR-054). |
| `max_held_messages_per_user` | `realm` | int. |
| `held_messages` | `held_messages` | `SenderHeldMessage[]` for the caller. |
| `review_queue` | `review_queue` | `ReviewQueueItem[]`; empty for non-reviewers. |

Stream and subscription objects carry the three properties of section 4. Events are specified
in [events.md](./events.md).
