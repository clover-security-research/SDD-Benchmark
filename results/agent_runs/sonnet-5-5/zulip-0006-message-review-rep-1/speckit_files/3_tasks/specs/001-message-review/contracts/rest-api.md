# Contract: REST API

All endpoints are authenticated (except the token pages in [email-links.md](email-links.md)), return the standard Zulip `{"result": ..., "msg": ...}` envelope, and are documented in `zerver/openapi/zulip.yaml` with a feature level bump and `api_docs/changelog.md` entry.

## Sending
`POST /messages` (existing). When the message is held: `result: "success"`, `held: true`, `held_message_id`, no `id`. Error `MAX_PENDING_HELD_MESSAGES` exceeded: `code: "TOO_MANY_HELD_MESSAGES"`, nothing stored.

## Sender
- `GET /held_messages`: own pending items.
- `PATCH /held_messages/{id}`: `content`, `topic` (sender, pending only; bumps `version`).
- `DELETE /held_messages/{id}`: withdraw; response includes `content` and `topic` to restore compose.

## Reviewer
- `GET /review_queue?anchor&num_before&num_after`: items oldest first, with channel, topic, sender, `date_sent`, rendered content, attachments, classifier fields, claim state, history, `version`.
- `POST /held_messages/{id}/claim`, `POST /held_messages/{id}/release`
- `POST /held_messages/{id}/hand_off` `{recipient_id, note?}`: 400 if recipient is not a reviewer or lacks channel access.
- `POST /held_messages/{id}/resolve` `{action: approve|approve_and_trust|reject, version, reason?}`: 400 `STALE_VERSION`, `ALREADY_RESOLVED`, `CLAIMED_BY_OTHER`, `DELIVERY_NOT_PERMITTED` (item stays pending), `TRUST_NOT_AVAILABLE`.
- `POST /held_messages/bulk_resolve` `{ids (≤50), action, reason?}`: 200 with per-item `{id, result, code?, msg?}`; more than 50 → 400.

## Channel settings
`PATCH /streams/{stream_id}` gains `review_policy`, `can_review_messages_group`, `can_skip_review_group`, `review_classifier_mode`, `review_classifier_url` (channel or organization administrators only; nobody-group refused while policy ≠ off). `PATCH /realm` gains `default_review_classifier_url` (organization administrators). `POST /streams/{stream_id}/review_classifier/test`: channel administrators; returns `{status, elapsed_ms, body (≤2000 chars)}`, or the outbound-protection error.

## Register / events
`POST /register` gains `held_messages` (own) and, for reviewers, `review_queue_count`, plus `server_message_review_enabled`. See [events.md](events.md).
