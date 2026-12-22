# Contract: REST API (Message Review)

All endpoints are documented in `zerver/openapi/zulip.yaml` with
`**Changes**: New in Zulip 14.0 (feature level ZF-XXXXXX).`, plus an
`api_docs/unmerged.d/ZF-XXXXXX.md` entry created by `tools/create-api-changelog`
(FR-042). Paths follow Zulip's `rest_path` conventions (`zproject/urls.py`). Errors use
the standard `{"result": "error", "msg": …, "code": …}` envelope.

Shared object definitions:

- **`HeldMessageForSender`**: `{held_message_id, stream_id, topic, content, rendered_content, date_sent (unix s), version, status: "waiting" | "in_review", attachments: [{id, name, size, path_id}]}`
- **`ReviewQueueItem`**: `HeldMessageForSender` without `status`, plus:
  `{sender_id, mentioned_user_ids, mentioned_user_group_ids, wildcard_mention, claimed_by_user_id | null, claim_kind: "claim" | "hand_off" | null, claimed_at | null, hand_off_note | null, handed_off_by_user_id | null, classifier: {verdict | null, reason | null, error | null, version | null}, can_approve_and_trust: bool, last_edit_time | null}`

---

## Changed endpoints

### `POST /messages` (also webhooks and the email gateway)

- **Not held**: unchanged, plus `"held": false`.
- **Held** (FR-009): `200 {"result": "success", "held": true, "held_message_id": 123}`. No `id`,
  `message_url` or `automatic_new_visibility_policy` is returned.
- **Errors**:
  - The existing permission errors come first and are unchanged (FR-008).
  - `400 code=TOO_MANY_HELD_MESSAGES`: "You have too many messages waiting for review." (FR-016)

### `PATCH /streams/{stream_id}` and `POST /users/me/subscriptions` (channel creation)

New parameters:

| Param | Type | Who | Notes |
|---|---|---|---|
| `message_review_policy` | `"off" \| "guests" \| "new_members" \| "everyone"` | channel admin, realm admin | 400 if not `off` and the review group has no possible members. |
| `can_review_messages_group` | group-setting value (`int` or `{direct_members, direct_subgroups}`); `PATCH` uses `{new, old?}` | channel admin, realm admin | Same semantics as other channel group settings. 400 if "nobody" while the policy is not `off`. |
| `can_skip_message_review_group` | group-setting value | channel admin, realm admin | |
| `message_review_classifier_mode` | `"inherit" \| "off" \| "custom"` | `inherit`/`off`: channel admin; `custom`: realm admin | |
| `message_review_classifier_url` | string URL | realm admin | Required with `custom`. |

`GET /streams`, `GET /streams/{id}`, the `subscriptions` register data and `stream` objects
add: `message_review_policy`, `can_review_messages_group`, `can_skip_message_review_group`,
`message_review_classifier_mode`. `message_review_classifier_url` is included only for realm
admins. `stream/update` events carry the same properties (FR-007).

### `PATCH /realm`

- `message_review_classifier_url: string | null`. Realm admin only. Reported in the
  `realm/update_dict` event and the register `realm_message_review_classifier_url` field, which
  is sent to admins only.
- The register response also adds `realm_message_review_enabled: bool` (feature flag, R19) and
  `max_pending_held_messages_per_user: int`.

### `PATCH /settings`

- `enable_review_queue_push_notifications: bool` and `enable_review_queue_email_notifications: bool` (FR-034).

---

## New endpoints: sender

### `GET /held_messages`

Returns `{held_messages: HeldMessageForSender[]}`, the caller's pending items, oldest first.

### `PATCH /held_messages/{held_message_id}` (FR-012, FR-014)

- Params: `content?: string`, `topic?: string`. Attachments follow content: uploads are linked
  by the `/user_uploads/…` references in the content, the same as for messages.
- Only the sender may call it, and only while the item is pending. Otherwise:
  `400 code=HELD_MESSAGE_NOT_PENDING` (with `state`, `resolved_by…`), or `404` for other users.
- Effect: `version += 1`, the item is re-rendered, and an `edited` history event is written.
  A classifier run is queued and `held_messages`/`review_queue` update events are sent.
- Response: `{version: int}`.

### `DELETE /held_messages/{held_message_id}` (withdraw, FR-013)

- Only the sender may call it, and only while the item is pending.
- Response: `{content: string, topic: string, stream_id: int}`, so the client can restore the
  compose box. The server clears the stored content once the response has been built.

---

## New endpoints: reviewers

Access is checked per item with `can_review_held_message` (FR-028). A user who isn't a reviewer
of the item's channel (and holds no hand-off) gets `404` "Invalid held message", so the
endpoint doesn't reveal whether the item exists.

### `GET /review_queue`

- Params: `anchor_held_message_id?: int`, `num_items?: int (≤100, default 100)`, `stream_id?: int`.
- Response: `{items: ReviewQueueItem[], has_more: bool, unclaimed_count: int}`. Returns pending
  items in the caller's channels plus items handed to them, oldest `date_sent` first (FR-017).

### `GET /review_queue/{held_message_id}`

Response: `{item: ReviewQueueItem}`.

### `GET /review_queue/{held_message_id}/history`

Response: `{events: [{event_type, event_time, acting_user_id | null, actor_kind: "user" | "classifier" | "system", version, data}]}`.
Also available to realm admins for resolved items (FR-010, audit visibility).

### `POST /review_queue/{held_message_id}/claim`

- Fails with `400 code=HELD_MESSAGE_ALREADY_CLAIMED` (`claimed_by_user_id`, `claimed_at`) or
  `HELD_MESSAGE_NOT_PENDING` (`state`, `resolved_by_user_id`, `resolved_by_kind`, `resolved_at`) (FR-023).

### `POST /review_queue/{held_message_id}/release`

- Allowed for the claimer or a realm admin. Everyone else gets `403`-style
  `400 code=UNAUTHORIZED` (US4 AS4).

### `POST /review_queue/{held_message_id}/hand_off`

- Params: `user_id: int`, `note?: string (≤1000)`.
- The caller must be the claimer. The recipient must be active, review at least one channel, and
  have content access to the item's channel (FR-021, FR-028). Otherwise:
  `400 code=HAND_OFF_RECIPIENT_NOT_ALLOWED`.

### `POST /review_queue/{held_message_id}/resolve`

- Params: `action: "approve" | "approve_and_trust" | "reject"`, `version: int`, `reason?: string (≤1000, reject only)`.
- The caller must be the claimer, or a reviewer of the channel for an unclaimed item (claim and
  resolve in one step). The sender can never resolve their own item.
- Errors:
  - `HELD_MESSAGE_VERSION_MISMATCH` (`current_version`): "This message was edited; please review the latest version." (FR-020)
  - `HELD_MESSAGE_NOT_PENDING` or `HELD_MESSAGE_ALREADY_CLAIMED` (FR-023)
  - `APPROVE_AND_TRUST_NOT_ALLOWED` (FR-024)
  - `SENDER_CANNOT_POST`, with the underlying reason (FR-025)
- Response: approve → `{message_id: int}`; reject → `{}`.

### `POST /review_queue/bulk_resolve`

- Params: `items: [{held_message_id: int, version: int}]` (1–50), `action: "approve" | "reject"`,
  `reason?: string`.
- More than 50 items → `400 code=TOO_MANY_ITEMS` (US4 AS9).
- Each item is processed in its own transaction (FR-022).
- Response: `{processed: [{held_message_id, message_id?}], not_processed: [{held_message_id, code, msg}]}`.

---

## New endpoints: classifier test (organization admins)

### `POST /realm/message_review_classifier/test`

- Params: `url?: string`. Defaults to the realm's configured URL.
- Realm admin only.
- Sends the synthetic payload from [classifier.md](./classifier.md) through `OutgoingSession`
  (FR-033).
- Response: `{status_code: int | null, elapsed_ms: int, response_body: string (≤2000 chars), error: string | null}`.
  A proxy refusal is reported in `error` (FR-032).

---

## Non-API web routes (unauthenticated)

These are documented in [one-click-links-and-notifications.md](./one-click-links-and-notifications.md):

- `GET /review/action/<token>/`: confirmation page. Changes no state.
- `POST /review/action/<token>/`: performs the confirmed action.
