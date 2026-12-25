# Contract: Message Review REST API

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Zulip REST endpoints under `/api/v1/`. The OpenAPI definitions go in `zerver/openapi/zulip.yaml`, with a changelog entry from `tools/create-api-changelog` (see `.claude/rules/api-changelog.md`). Endpoints follow the existing conventions in `zerver/views/` and `zerver/openapi/`. Error responses use the standard Zulip JSON error format.

## Channel review settings

Extends the existing channel update endpoint (`PATCH /api/v1/streams/{stream_id}`), as the other channel permission settings do.

| Parameter | Type | Rule |
|---|---|---|
| `review_policy` | enum: `off`, `guests`, `new_members`, `everyone` | FR-002. Requires channel administrator or organization administrator (FR-001, User Story 1 scenario 5). |
| `review_group` | group setting value | FR-003. Rejected if "nobody" while the policy is not `off`. |
| `skip_review_group` | group setting value or null | FR-004, FR-005. |
| `classifier_address` | URL string, or empty string to turn off | FR-006. Organization administrators only for address changes (research R6). |

Responses include the four fields in the channel representation.

## Held message: sender's view

Sender-visible held items are merged into the message feed fetch for the sender only (`GET /api/v1/messages`). Each held item appears with:

- `id`: the held item ID (distinct namespace from message IDs, so it is never confused with a delivered message).
- `held`: `true`, with `state`, `claimed` (boolean, for the "In review" label, FR-015), and `content` and `topic` as latest.
- `sender_id`, `stream_id`, `topic`, `timestamp` (original send time).

A held item never appears in any other user's response from this or any other endpoint (FR-042).

## Reviewer queue

### `GET /api/v1/message_review/queue`

Lists pending held items for the requester, oldest first (FR-019). Includes items the requester can act on: those in channels they review, plus items handed to them.

Query parameters: `stream_id` (optional filter), `anchor` and `num_items` for paging (default page 50).

Each item:

- `id`, `stream_id`, `topic`, `sender_id`, `sent_time`
- `content`, `rendered_content`, `attachments`
- `classifier`: `{verdict, reason, error}`, when present (FR-034, FR-035)
- `claimed_by` (user ID or null), `claimed_at`
- `handed_to` (user ID or null) and the latest hand-off note
- `history_url`

Response also includes `waiting_count` (the badge count, FR-037).

### `GET /api/v1/message_review/items/{held_message_id}/history`

Returns all history entries in order (FR-025). Visible to reviewers, the claimer, the hand-off recipient, and the sender. Each entry: `event_type`, `actor_id`, `route`, `details`, `timestamp`.

## Actions

All actions are `POST` with form parameters, and act only on items in `pending` state. A response reports the item's result: the new state, or the existing result if another action resolved it first (FR-032).

| Endpoint | Parameters | Who may call | Result |
|---|---|---|---|
| `POST /api/v1/message_review/items/{id}/claim` | none | Any reviewer of the channel (FR-020) | Claims if unclaimed. Claimed by someone else: refused with the claimer's name. |
| `POST /api/v1/message_review/items/{id}/release` | none | Claimer, or organization administrator (FR-021) | Unclaims and records the release. |
| `POST /api/v1/message_review/items/{id}/handoff` | `to_user_id`, optional `note` | Claimer only (FR-023) | Target must be a reviewer of at least one channel. Refused otherwise (User Story 4 scenario 4). |
| `POST /api/v1/message_review/items/{id}/resolve` | `action`: `approve`, `approve_and_trust`, `reject`; optional `reason` | Claimer, or any channel reviewer if unclaimed (FR-022). Never the sender (FR-009). | Approve delivers the message (FR-026). Trust also adds the sender to the skip-review group (FR-028), refused for role-based groups (FR-005). Reject records the reason (FR-029). |
| `POST /api/v1/message_review/items/bulk_resolve` | `held_message_ids` (up to 50, same channel, FR-024), `action`, optional `reason` | Same as resolve | Per-item results. |
| `POST /api/v1/message_review/items/{id}/withdraw` | none | Sender only, while pending (FR-014) | Item withdrawn. Response may include `restore_to_compose: text` (spec Assumptions). |

Approval refusal (sender can no longer post, attachment missing, FR-027) returns a 4xx error with the explanation, and the item stays pending.

## Sender edits

Sender edits use the existing message edit endpoint (`PATCH /api/v1/messages/{message_id}`). When the ID refers to a held item, the request is routed to the review edit action (FR-013). The item's `content`, `topic`, and attachments are updated, and a `edited` history entry is recorded. Editing a non-pending item is refused, and the normal rules for delivered messages apply (User Story 2 scenario 4).

## Errors

| Situation | Status | Message |
|---|---|---|
| Actor is not a reviewer or sender | 403 | Permission denied |
| Item not pending | 200 with existing result | Shows who resolved it and when (FR-045) |
| Sender cap reached on hold | At send time: send refused | Explains the 20-pending limit (FR-017) |
| Approval refused | 400 | Explanation, item stays pending |

## Backward compatibility

No existing endpoint changes its response for channels with the policy `off`. The new fields are additive (FR-048).
