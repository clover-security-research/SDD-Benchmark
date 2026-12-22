# Contract: REST API (Message Review)

**Feature**: `001-message-review` | **Feature level**: 527 (provisional) | **Source of truth after implementation**: `zerver/openapi/zulip.yaml`

All endpoints are under `/api/v1/` (and `/json/` for the web app). They use the standard Zulip error shape
`{"result": "error", "msg": ..., "code": ...}`. When review is not enabled for the realm (R-15), every
endpoint below returns `400 {"code": "BAD_REQUEST", "msg": "Message review is not enabled."}`. The
exception is `GET /held_messages?as=sender`, which keeps working so senders can still see and withdraw items.

Shared object **HeldMessage** (as returned to entitled users):

```json
{
  "held_message_id": 17,
  "stream_id": 9,
  "topic": "installing on Windows",
  "sender_id": 31,
  "date_sent": 1765536000,
  "content": "raw markdown",             // sender and reviewers only; omitted after purge
  "rendered_content": "<p>…</p>",
  "version": 2,
  "state": "pending",                    // pending | approved | rejected | withdrawn | expired
  "claim": {"user_id": 5, "claimed_at": 1765536300} | null,
  "classifier": {"verdict": "review", "reason": "…", "error": null, "version": 2} | null,
  "can_approve_and_trust": true,         // reviewer view only; computed for the requesting user
  "resolution": {"by_user_id": 5 | null, "via": "app"|"email"|"classifier"|"system", "at": 1765536400, "reason": "…"} | null
}
```

Senders get the same object without `classifier` and `can_approve_and_trust`. Their `claim` is reduced
to `{"claimed": true}`, so the label *In review* works without revealing the reviewer's identity.
**(product)**: revealing who reviews is not requested by the spec.

---

## Sending

### `POST /messages` (changed)

Unchanged request. When the message is held:

```json
{"result": "success", "msg": "", "held_message_id": 17}
```

`id` is **absent**. Errors:

| Code | When |
|---|---|
| `HELD_MESSAGE_LIMIT_REACHED` | Sender already has `MAX_PENDING_HELD_MESSAGES_PER_USER` pending items (FR-015). Nothing is stored or delivered. |

All existing send errors take precedence (FR-008).

## Sender endpoints

### `GET /held_messages`

Query: `as` = `sender` (default) | `reviewer`; `anchor_held_message_id` (optional, pagination);
`num` (default 100, max 1000).

- `as=sender` returns the caller's own pending items.
- `as=reviewer` returns the review queue: pending items from every channel the caller reviews, plus items
  claimed by the caller, oldest first (FR-017).

Response: `{"held_messages": [HeldMessage, ...], "has_more": false}`.

### `GET /held_messages/{held_message_id}`

Returns a single HeldMessage, plus `"history": [HeldMessageEvent, ...]` for reviewers (FR-041). It is
available to entitled users (R-04) and to the sender. Realm admins can also read rejected/expired items
during retention. Anyone else gets `404 Invalid held message ID` (existence is not revealed).

`HeldMessageEvent`: `{"type": "handed_off", "user_id": 5|null, "time": 1765536300, "version": 2, "data": {"from_user_id": 5, "to_user_id": 8, "note": "licensing?"}}`.

### `PATCH /held_messages/{held_message_id}`

Sender only. Body: `content` (optional), `topic` (optional); at least one is required. Effect: new version,
`edited` history entry, live update to reviewers, re-classification (FR-012).
Response: `{"version": 3}`. Errors: `HELD_MESSAGE_NOT_PENDING`, plus the normal content/topic validation
errors.

### `DELETE /held_messages/{held_message_id}`

Sender only. This is the withdraw action (FR-013). Response: `{}`. Error: `HELD_MESSAGE_NOT_PENDING`.

## Reviewer endpoints

All reviewer actions require that the caller is entitled to the item (R-04). Each call re-checks this.

### `POST /held_messages/{held_message_id}/claim`

Claims the item. Errors: `HELD_MESSAGE_ALREADY_CLAIMED` (with `claimed_by_user_id`),
`HELD_MESSAGE_NOT_PENDING`.

### `POST /held_messages/{held_message_id}/release`

Releases the claim. Allowed for the claimer or a realm admin (realm admins need no content access for this
endpoint).

### `POST /held_messages/{held_message_id}/hand_off`

Body: `user_id` (int), `version` (int), `note` (optional string, ≤ 1,000 chars). Caller must be the claimer.
Errors: `HELD_MESSAGE_VERSION_MISMATCH`, `BAD_REQUEST "This user can't review this message."` (any
recipient-eligibility failure; FR-021).

### `GET /held_messages/{held_message_id}/hand_off_candidates`

Returns `{"user_ids": [...]}`: users eligible to receive this item. Used by the hand-off typeahead, so
clients don't need to compute eligibility.

### `POST /held_messages/{held_message_id}/resolve`

Body:

| Param | Type | Notes |
|---|---|---|
| `action` | `"approve"` \| `"approve_and_trust"` \| `"reject"` | |
| `version` | int | Version the caller saw (FR-020). |
| `reason` | string, optional | Reject only; ≤ 1,000 chars. |

Allowed for the claimer, or for a review-group member when the item is unclaimed (claim-and-resolve,
FR-019). Response: `{"state": "approved", "message_id": 1234}` (for approve) or `{"state": "rejected"}`.

Errors:

| Code | Extra fields | When |
|---|---|---|
| `HELD_MESSAGE_VERSION_MISMATCH` | `current_version` | Edited since the caller's version. |
| `HELD_MESSAGE_NOT_PENDING` | `state`, `resolved_by_user_id`, `resolved_at` | Already resolved/withdrawn/expired. |
| `HELD_MESSAGE_ALREADY_CLAIMED` | `claimed_by_user_id` | Claimed by someone else. |
| `BAD_REQUEST` | | `approve_and_trust` not permitted (FR-026). |
| `HELD_MESSAGE_SENDER_CANNOT_POST` | `reason` | Permission re-check failed. The item is now rejected with `via=system` (edge case). |

### `POST /held_messages/bulk_resolve`

Body: `held_messages`: `[{"held_message_id": 17, "version": 2}, ...]` (1–50 items); `action` (`approve` |
`reject`); `reason` (optional). Each item is processed independently, with the same checks as `/resolve`
(FR-023). Response:

```json
{"results": [{"held_message_id": 17, "result": "success", "state": "approved", "message_id": 1234},
             {"held_message_id": 18, "result": "error", "code": "HELD_MESSAGE_VERSION_MISMATCH", "msg": "…", "current_version": 3}]}
```

## Settings endpoints

### `PATCH /streams/{stream_id}` (changed)

New optional parameters: `message_review_policy` (`"off"|"guests"|"new_members"|"everyone"`, sent as
int enum like `topics_policy`), `can_review_messages_group` and `can_skip_message_review_group` (group
setting value update objects `{new, old?}`, the standard group-setting format),
`message_review_classifier_mode` (`"inherit"|"off"|"custom"`), and `message_review_classifier_url`
(string; realm admin only). Validation: data-model V-S1…V-S3. Errors:
`BAD_REQUEST "Message review requires at least one reviewer who can read this channel."`, and
`UNAUTHORIZED_PRINCIPAL`-style permission errors (403 `"Must be an organization administrator"`).

`POST /users/me/subscriptions` (channel creation) accepts the same parameters.

### `PATCH /realm` (changed)

New `message_review_classifier_url` (string or empty to clear). Realm admin only.

### `POST /realm/message_review_classifier/test`

Realm admin only. Body: `url`. The server sends the fixed sample payload (see
[classifier-protocol.md](./classifier-protocol.md#sample-test-payload)) through the outgoing proxy.
Response (always `success` unless validation fails):

```json
{"status_code": 200 | null, "elapsed_ms": 143, "valid_verdict": true,
 "verdict": "approve" | null, "error": null | "Address not allowed by this server's outgoing request policy",
 "response_body": "first 2000 characters…" | null}
```

`response_body` is `null` when the proxy refused the address or the connection failed (FR-033, US7-6).

### `PATCH /settings` (changed)

New booleans `enable_message_review_emails` and `enable_message_review_push_notifications`. They are also
accepted by `PATCH /realm/user_settings_defaults`.

## `/register` additions

| Key | Who | Value |
|---|---|---|
| `realm_message_review_enabled` | all | Feature flag result for this realm (R-15). |
| `realm_message_review_classifier_url` | realm admins | string \| null |
| `realm_message_review_classifier_configured` | all | bool |
| `held_messages` (`fetch_event_types: ["held_messages"]`) | all | The caller's own pending items as sender (FR-044). |
| `held_message_counts` | all (empty for non-reviewers) | `[{"stream_id": 9, "unclaimed": 3, "pending": 4}]` for channels the user reviews. Non-empty ⇒ show the Review queue entry (FR-034). |
| `enable_message_review_emails`, `enable_message_review_push_notifications` | all | In `user_settings`. |
| Stream objects | all | New fields `message_review_policy`, `can_review_messages_group`, `can_skip_message_review_group`, `message_review_trusted_senders_group_id`, `message_review_classifier_mode`, `message_review_classifier_url` (admins only, else null). |

## Changelog

`api_docs/changelog.md` gets a "Feature level 527" entry that lists all of the above. Every changed
or new OpenAPI object carries `**Changes**: New in Zulip 12.0 (feature level 527).`
