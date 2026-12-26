# Contract: REST API

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md) | **Research**: [../research.md](../research.md)

All endpoints are under `/api/v1` (and `/json` for the web app), authenticated as usual, registered in `zproject/urls.py` with `rest_path`, implemented with `@typed_endpoint`, and documented in `zerver/openapi/zulip.yaml` with changelog entries created by `tools/create-api-changelog` (`.claude/rules/api-changelog.md`). Group values use the existing group-setting value format. This document is the design contract; the OpenAPI file is the authoritative reference once written.

## Rules that apply to every endpoint here

- A held message that does not exist, is in another organization, or is not visible to the caller gives the same error: HTTP 400, `code: BAD_REQUEST`, "Invalid held message ID". No endpoint distinguishes these cases.
- Permissions are evaluated at the time of each request (FR-029).
- Guests, bots and ordinary members get no special treatment beyond the access table in research R6.
- New error codes (`ErrorCode` in `zerver/lib/exceptions.py`):

| Code | Meaning | Extra fields |
|---|---|---|
| `HELD_MESSAGE_VERSION_MISMATCH` | The sender edited the message after the reviewer saw it (FR-031). | `held_message` (current reviewer view) |
| `HELD_MESSAGE_ALREADY_RESOLVED` | Already approved, rejected, withdrawn or expired. | `state`, `resolved_at` |
| `HELD_MESSAGE_CLAIMED` | Claimed by someone else (FR-024). | `claimed_by` |
| `HELD_MESSAGE_LIMIT_REACHED` | Sender has the maximum number of pending held messages (FR-014). | `limit` |
| `CLASSIFIER_DESTINATION_NOT_ALLOWED` | Classifier address refused (FR-049). | — |

## Changed endpoints

### `POST /messages`

New optional parameter `allow_held_message` (boolean, default `false`).

| Situation | Response |
|---|---|
| Not held | Unchanged. |
| Held, `allow_held_message=true` | `{"result": "success", "held_message_id": 17}`; no `id`. |
| Held, parameter false or absent | `{"result": "success", "id": <ID of a Notification Bot notice to the sender>, "held_message_id": 17}` (research R4). |
| Sender may not post | Same error as today; review is not evaluated (FR-008). |
| Pending limit reached | Error `HELD_MESSAGE_LIMIT_REACHED`. |

Direct messages are never held.

### `PATCH /messages/{message_id}` and `POST /submessage`

A user whose new messages to the channel would be held gets an error when the request edits content of a message in that channel, renames a topic there, moves messages into that channel, or adds text through a submessage (FR-034, research R2). Other requests are unchanged.

### `PATCH /streams/{stream_id}`, `POST /users/me/subscriptions`, channel objects

New channel properties, present in channel objects in `GET /streams`, `GET /users/me/subscriptions`, `POST /register` and `stream` events:

| Property | Value |
|---|---|
| `review_policy` | `"off" \| "guests" \| "new_members" \| "everyone"` |
| `can_review_messages_group` | group-setting value |
| `can_skip_message_review_group` | group-setting value |
| `review_classifier_policy` | `"organization_default" \| "custom" \| "disabled"` |

`PATCH /streams/{stream_id}` accepts all four; channel creation accepts the two groups. Changing any of them requires the right to administer the channel **and** content access to it ("Channel content access is required." otherwise). Refused: any change while the organization has review turned off; `review_policy` other than `off` with a review group of Nobody; a review group of Everyone. Each change writes an audit log entry with old and new value.

### `POST /register`

- New `held_messages`: list of held message objects visible to the user (below).
- New `realm_message_review_enabled`: boolean.
- New user settings `enable_message_review_email_notifications`, `enable_message_review_push_notifications` (also in `PATCH /settings` and `PATCH /realm/user_settings_defaults`).

## Held message object

Two shapes; the server chooses by the caller's relation to the item.

**Sender view** (the caller is the sender-side principal):

```json
{
  "held_message_id": 17,
  "view": "sender",
  "stream_id": 5,
  "topic": "licensing",
  "content": "raw Markdown",
  "rendered_content": "<p>…</p>",
  "timestamp": 1798250000,
  "position_message_id": 40213,
  "version": 2,
  "review_state": "waiting"
}
```

`review_state` is `waiting` or `in_review`. No reviewer identity, hand-off note, classifier data or history (FR-010, US2 scenario 4).

**Reviewer view** (review group member or current hand-off holder): the fields above except `review_state`, plus

```json
{
  "view": "reviewer",
  "sender_id": 31,
  "state": "pending",
  "mentions_users": true,
  "claimed_by": 12,
  "claimed_at": 1798250300,
  "claim_expires_at": 1798252100,
  "claim_is_handoff": false,
  "handoff_note": "",
  "classifier_status": "verdict_review",
  "classifier_reason": "plain text, at most 500 characters",
  "can_trust_sender": true,
  "history": [
    {"type": "created", "timestamp": 1798250000, "user_id": 31, "version": 1},
    {"type": "handed_off", "timestamp": 1798250400, "user_id": 12, "to_user_id": 44, "note": "…"}
  ]
}
```

`classifier_reason` is untrusted plain text; clients must display it as text.

## New endpoints

### `GET /held_messages`

Returns `held_messages` visible to the caller: own pending items (sender view) and pending items the caller may review (reviewer view), oldest first. Optional `include_resolved=true` adds rejected and expired items of the last 30 days in channels the caller reviews (FR-038).

### `GET /held_messages/{held_message_id}`

One object, by the same rules.

### `PATCH /held_messages/{held_message_id}` — sender edit (FR-011)

Parameters: `content`, `topic` (at least one). Sender-side principal only, pending only. Validated like a new message to the same channel. Increments `version`; reviewers and the sender receive an `update` event; the classifier is called again. The channel cannot be changed.

### `DELETE /held_messages/{held_message_id}` — withdraw (FR-012)

Sender-side principal only, pending only. Response contains `content` and `topic` so the client can put them back in the compose box. Content is deleted on the server.

### `POST /held_messages/{held_message_id}/claim`

Review group members of the item's channel only (FR-023). Refused if actively claimed by someone else. Calling it again as the claimer extends the claim.

### `DELETE /held_messages/{held_message_id}/claim`

The claimer, or an organization administrator (FR-024). The administrator's response is an empty success and reveals nothing about the item; an administrator who is not otherwise allowed to see the item gets the uniform "Invalid held message ID" for IDs that are not currently claimed pending items.

### `POST /held_messages/{held_message_id}/handoff`

Parameters: `user_id`, optional `note` (max 1000). Caller must hold the claim. The recipient must be eligible (FR-026); otherwise a single generic error. The item becomes claimed by the recipient with `claim_is_handoff=true`.

### `POST /held_messages/{held_message_id}/resolve`

Parameters:

| Name | Type | Notes |
|---|---|---|
| `action` | `"approve" \| "approve_and_trust" \| "reject"` | |
| `version` | integer, required | Version the reviewer was shown (FR-031). |
| `reason` | string, max 1000, optional | For `reject`. |

Checks, in one transaction with the row locked: caller may resolve (R6); pending; `version` matches; unclaimed or claimed by the caller; for approvals, the caller is not the sender, the sender's bot owner or the review subject (FR-030), and the sender is active and may still post (FR-032); `approve_and_trust` only for members of the channel's review group (FR-035, FR-036).

Response for approvals: `{"message_id": 40377}`.

### `POST /held_messages/resolve` — bulk (FR-028)

Parameters: `action` (`approve` or `reject`), `reason` (optional), `held_messages`: list of at most 50 `{"held_message_id", "version"}`.

Each item is decided independently, in its own transaction, by the same checks as the single endpoint. Response:

```json
{"results": [
  {"held_message_id": 17, "result": "success", "message_id": 40377},
  {"held_message_id": 18, "result": "error", "code": "HELD_MESSAGE_VERSION_MISMATCH", "msg": "…"},
  {"held_message_id": 19, "result": "error", "code": "BAD_REQUEST", "msg": "Invalid held message ID"}
]}
```

An item the caller may not see is reported exactly like one that does not exist.

### `GET /streams/{stream_id}/trusted_senders`, `DELETE /streams/{stream_id}/trusted_senders/{user_id}`

Channel administrators (FR-006). The list returns `user_id`, `date_added`. Removal writes `CHANNEL_TRUSTED_SENDER_REMOVED`. There is no endpoint to add a trusted sender; that happens only through `approve_and_trust`.

### `GET /streams/{stream_id}/review_classifier`, `PATCH /streams/{stream_id}/review_classifier`

Channel administrators with content access. `GET` returns `review_classifier_policy`, `review_classifier_url`, and whether an organization default exists. `PATCH` accepts `review_classifier_policy` and `review_classifier_url`. An address that is not acceptable gives `CLASSIFIER_DESTINATION_NOT_ALLOWED` and nothing is saved.

### `POST /streams/{stream_id}/review_classifier/test` (FR-050)

Parameter: `url`. Same permission as above; rate limited per user. Sends the sample payload defined in [classifier.md](./classifier.md). Response:

```json
{"status_code": 200, "duration_ms": 184, "response_excerpt": "first 2,000 characters, as text"}
```

or `CLASSIFIER_DESTINATION_NOT_ALLOWED`, or a result with `status_code: null` and an `error` of `timeout` / `connection_failed`.

### `GET /realm/review_classifier`, `PATCH /realm/review_classifier`

Organization administrators. `default_review_classifier_url` (FR-045). Same validation.

### `GET /realm/held_message_claims`

Organization administrators. Lists active claims as `held_message_id`, `claimed_by`, `claimed_at` and nothing else, so that a claim can be released without showing the message (FR-024).

## Feature availability

When `realm_message_review_enabled` is false, the setting endpoints above refuse changes and `POST /messages` never holds. Read, resolve, withdraw and claim endpoints keep working for items that are already pending.
