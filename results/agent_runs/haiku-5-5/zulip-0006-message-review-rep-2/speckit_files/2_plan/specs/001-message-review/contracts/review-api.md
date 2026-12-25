# Contract: Review web-app JSON routes

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

Internal JSON routes used by the Zulip web app (decision D21). They are not part of the public API in this release, so they are not in `zerver/openapi/zulip.yaml`. All routes require a logged-in user (session or API key), CSRF protection on unsafe methods, and return the standard Zulip error envelope `{"result": "error", "msg": ...}`.

Routes live in `zerver/views/message_review.py` and are registered in `zerver/urls.py` under `/json/message_review/`.

## Authorization model

| Actor | May do |
|---|---|
| Sender | View own held items; edit content, topic, attachments while `PENDING`; withdraw while `PENDING` |
| Reviewer of channel (member of `can_review_messages_group`) | List, claim, release, resolve, hand-off, bulk resolve for that channel |
| Hand-off recipient | Resolve, hand on, release, while they hold the claim |
| Organization administrator | Release any claim (FR-016); change channel settings (FR-001) |
| Any user | Nothing else |

Access checks run in `zerver/actions/message_review.py`, never only in the view, so a new endpoint cannot skip them.

## Routes

### GET `/json/message_review/queue`

Returns items the caller can act on, oldest first (FR-015).

Response 200:
```json
{
  "result": "success",
  "msg": "",
  "items": [
    {
      "held_message_id": 123,
      "stream_id": 5,
      "topic": "homework",
      "sender_id": 42,
      "sent_time": 1767225600,
      "content": "rendered or raw per client capability",
      "attachments": [{"id": 9, "name": "photo.jpg", "size": 1234}],
      "has_mention": true,
      "classifier": {"verdict": "review", "reason": "...", "error": null},
      "claim": {"state": "unclaimed"} ,
      "handed_off_from": null,
      "version": 2
    }
  ],
  "count": 1
}
```

`claim.state` is one of `unclaimed`, `claimed_by_you`, `claimed_by_other` (with `claimer_id`), and `handed_off` (with `handed_off_from`).

### GET `/json/message_review/items/<held_message_id>`

Returns one item with its history (FR-020). The sender sees their own item with `"label": "Waiting for review"` or `"In review"` (FR-009, FR-012). Other callers get 404 unless they are a reviewer of the channel or the claimer, so existence is not leaked.

### POST `/json/message_review/items/<held_message_id>/claim`

Claims an unclaimed item (FR-016). Error if already claimed by someone else.

### POST `/json/message_review/items/<held_message_id>/release`

Releases the caller's claim, or any claim for an organization administrator (FR-016). Writes `RELEASED`.

### POST `/json/message_review/items/<held_message_id>/resolve`

Parameters:
- `action`: `approve`, `approve_and_trust`, or `reject`.
- `reason`: optional string, only for `reject`, shown to the sender (FR-017).

Rules:
- Claimer may resolve any action (FR-017).
- A reviewer of the channel may resolve an unclaimed item directly, which claims and resolves in one step (FR-017).
- `approve_and_trust` is refused when the channel's skip-review group is a system group (FR-004, D6).
- Approval is refused with an explanation when an attachment has been deleted (edge case).
- Repeated calls return the existing decision and do not change it (FR-036).

Response 200 on first resolution, with `"resolved_via": "queue"` and `"delivered_message_id"` on approval. Response 200 with `"already_resolved": true` and the existing decision on a repeat.

### POST `/json/message_review/items/<held_message_id>/hand-off`

Parameters:
- `to_user_id`: must review at least one channel in the realm (FR-018). Refused otherwise.
- `note`: optional, stored in history (FR-018).

Only the current claimer may hand off (US6-4).

### POST `/json/message_review/bulk-resolve`

Parameters:
- `held_message_ids`: 1 to 50 integers (FR-019).
- `action`: `approve` or `reject`. Bulk trust is not offered.

Refused with 400 if the items span more than one channel (FR-019, US3-8). Each item is resolved independently; the response lists per-item outcomes.

### POST `/json/message_review/items/<held_message_id>/edit`

Sender only, while `PENDING` (FR-010). Parameters: `content`, `topic`, `attachment_ids`. Increments `version`, records `EDITED`, and queues a classifier re-check (FR-025). Refused with an explanation if the item is no longer pending (US2-4).

### POST `/json/message_review/items/<held_message_id>/withdraw`

Sender only, while `PENDING` (FR-011). Parameter `restore_to_compose` (boolean). When true, the response contains the content and topic for the compose box (US2-3). Content is cleared server-side.

### GET `/json/message_review/status`

Returns the caller's count of actionable items for the sidebar badge (FR-030) and whether the sender's pending total is below the limit (FR-014). Real-time updates come from events (see `events.md`), so clients only fetch this on load.

### POST `/json/message_review/classifier/test`

Administrator only (FR-029). Parameter `channel_id`. Sends a sample held message to the channel's effective classifier URL and returns:
```json
{"result": "success", "http_status": 200, "elapsed_ms": 143, "body_preview": "first 2000 characters"}
```
Refused with an explanation when the channel has no effective URL (US8-3). On connection failure, returns `"error": "connection_failed"` with no body (US8-2).

### Channel and realm settings

Channel review settings use the existing channel update route (`PATCH /json/streams/<stream_id>`), extended with `review_policy`, `can_review_messages_group`, `can_skip_message_review_group`, and `message_classifier_url`, following how other channel settings are updated. Realm settings use the existing realm update route for `default_message_classifier_url`.

## Error cases

| Situation | Status | Message |
|---|---|---|
| Item not found or not visible to caller | 404 | "No such held message" |
| Item no longer pending | 400 | "This message is no longer waiting for review." (includes final state) |
| Claimed by someone else | 409 | "Already claimed by <name>" |
| Hand-off target reviews no channel | 400 | "That user does not review any channel." |
| Sender at pending limit | 400 | "You have too many messages waiting for review." (FR-014) |
| Bulk over 50 or mixed channels | 400 | Explanation |
