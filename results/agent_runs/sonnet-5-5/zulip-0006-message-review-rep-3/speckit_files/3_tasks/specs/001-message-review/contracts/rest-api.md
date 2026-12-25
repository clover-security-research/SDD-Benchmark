# REST contracts: Message Review

All endpoints are available as `/json/...` (web) and `/api/v1/...` (API key)
and documented in `zerver/openapi/zulip.yaml`. Error shape is the standard
Zulip `{"result":"error","code":...,"msg":...}`. A changelog fragment is created
with `tools/create-api-changelog` (never bump `API_FEATURE_LEVEL` manually).

## Sending

`POST /messages` — unchanged request. New success response when held:

```json
{"result":"success","msg":"","held":true,"held_message_id":123}
```

`id` is absent in that case. Errors: `TOO_MANY_PENDING_HELD_MESSAGES` when at the limit (FR-015).

## Sender operations

| Method/path | Body | Result |
|---|---|---|
| `GET /held_messages` | — | Sender's pending held messages (also in `register`) |
| `PATCH /held_messages/{id}` | `content?`, `topic?` (attachments derived from content) | Bumps `version`; `HELD_MESSAGE_NOT_PENDING` if terminal (story 2.5) |
| `DELETE /held_messages/{id}` | — | Withdraw; returns `content` so clients can restore to compose (FR-016) |

## Reviewer operations

| Method/path | Body | Result |
|---|---|---|
| `GET /review_queue` | `anchor?`, `num_items?` | Items oldest first + `count` (FR-017); item fields: `id`, `stream_id`, `topic`, `sender_id`, `date_sent`, `rendered_content`, `content`, `attachments`, `version`, `classifier{verdict,reason,error}`, `claim{user_id,claimed_at}`, `previous_approved_count`, `events[]`, `can_trust` |
| `POST /review_queue/{id}/claim` | — | `ALREADY_CLAIMED`, `CANNOT_REVIEW_OWN_MESSAGE` |
| `POST /review_queue/{id}/release` | — | Claimer or org admin |
| `POST /review_queue/{id}/hand_off` | `user_id`, `note?` | Recipient validated per FR-022 |
| `POST /review_queue/{id}/resolve` | `action` = `approve`\|`approve_and_trust`\|`reject`, `expected_version`, `reason?` | `VERSION_MISMATCH` returns updated item (FR-028); `SENDER_CANNOT_POST` (FR-029); `ALREADY_RESOLVED` |
| `POST /review_queue/bulk` | `action`, `items=[{id,expected_version}]` (≤50) | `results=[{id,result,code?,msg?}]` (FR-023) |

## Settings

- Channel properties added to `POST /streams/create` and `PATCH /streams/{id}`:
  `review_policy`, `can_review_messages_group`, `can_skip_review_group`,
  `review_classifier_mode`, `review_classifier_url`; also in `stream` objects
  of `register`/`GET /streams` and `stream update` events.
- Realm property `default_review_classifier_url` via `PATCH /realm`.
- `POST /streams/{id}/review_classifier/test` — `url`; channel admins only.
  Response: `{status_code?, elapsed_ms, excerpt?, error?}` (excerpt policy in research R7).

## Events

- `held_message` — `op`: `add|update|remove`; `held_message` object (sender view: id, stream_id, topic, content, `label` waiting|in_review, version; reviewer view: queue item).
- `review_queue` — `op`: `update_count`, `count`.
- `register` gains `held_messages`, `review_queue` (opt-in via `fetch_event_types`/`client_capabilities`).
- `stream` events/`realm` events carry the new properties.
