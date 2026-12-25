# Message Review interfaces

Proposed authenticated JSON operations under `/api/v1` use Zulip parameter encoding, standard result/msg envelopes, integer IDs and Unix seconds. Use existing realm, stream and user settings PATCH operations for the fields in [the model](../data-model.md). Only channel or organization administrators change channel review, only organization administrators change the default classifier, and existing threshold permissions apply. Validate same-realm groups, modes and URL policy atomically.

| Operation | Input and result |
| --- | --- |
| POST /messages | Existing parameters. Ordinary success unchanged. Held success adds only `held_message_id` to the success envelope in place of id and links. Limit error `REVIEW_LIMIT` preserves compose input. |
| GET /message-review | scope own or queue, opaque cursor and limit (default 50). Return authorized pending rows ordered by submitted time then ID, next cursor, total and channel counts. Delegates count only their assigned items outside normal assignments. |
| GET /message-review/{id} | Return current authorized detail and ordered history. Include channel ID/name, topic, sender, submitted time, rendered content, files, revision, claim, classification and allowed actions. Sender receives editable source and no internal notes or diagnostic data. Terminal content follows retention and current access. |
| PATCH /message-review/{id} | Sender supplies revision and changed topic/content including upload links. Return latest detail. |
| POST /message-review/{id}/{action} | withdraw, claim, heartbeat, release, transfer, approve, approve_and_trust or reject. Require revision and authority generation from detail. Transfer takes reviewer_id and optional note, reject optional reason. Return state, time, permitted delivery ID and independent trust status/error. |
| POST /message-review/bulk | action approve or reject, optional rejection reason and 1–50 distinct item IDs with revisions and generations. Reject invalid selection before writes. Return ordered per-item success or error. |
| POST /message-review/test-classifier | Proposed URL and optional stream_id determine admin scope. Return elapsed_ms, HTTP status and first 2,000 response characters as plain text even for malformed output, or connection error. |

Use normal authentication and posting errors. Conceal inaccessible items as missing. Return Zulip JSON errors with stable codes REVIEW_STALE, REVIEW_CLAIMED, REVIEW_CLASSIFYING or REVIEW_RESOLVED for authorized conflicts. Refetch before retry. Release permits owner or realm admin via metadata alone. Transfer requires current owner and another active realm reviewer. Only owner decides claimed items. Hide and reject trust for role groups.

## Events and UI

Register `message_review` with own pending items, reviewer capability and per-channel counts. Send targeted invalidations with item ID, revision and operation for add, edit, claim, transfer, classification and removal. Invalidate previous viewers' caches without sending new content. Refresh counts and membership on access changes. Reconcile registration races and reconnect by replacing private state. Generic alert events contain only activity indication and an authorized channel target. Recheck access on open.

Web and mobile show Review under channel Permissions, reviewer-only Review queue and notification controls, History, claim actions, bulk selection and shared-group warning. Show Waiting for review or In review in sender feed with normal edit controls. Offer Restore to compose box immediately after withdrawal from local state without creating a draft. Show “Your message to #channel was not approved” with optional reason or Expired. Do not show approval counts.

## Email

Signed-out HTTPS links bind recipient, role, item, version and permitted operation. GET never mutates. Separate Open from action navigation. Exchange a valid token for a short-lived action-bound POST challenge, enforce same-origin submission and current rights, exclude secrets from logs and referrers and disable caching. View and Withdraw only for sender. Reviewer alternatives require individually authorized grants. Show authorized pending detail and permitted actions, then destination on successful approval where accessible. Subsequent visits show only outcome and time, attributing reviewer email decisions to the channel review team via email. Revoked pending links reveal nothing.

## Classifier

POST JSON with exactly `held_message_id`, `organization: {id,name}`, `channel: {id,name}`, `topic`, `content` (original Markdown), `sender: {id,full_name,role,age_days}` and `attachments: [{name,size_bytes}]`. Tests use fictitious values only. Expect HTTP 2xx JSON with verdict approve, reject or review and optional string reason. Enforce ten seconds total. Expose sanitized failure or review reason immediately and unlock human action. Retry connection failures and 5xx once after 30 seconds. Ignore late, obsolete or terminal responses. Use classifier attribution and the same publication checks as human actions.
