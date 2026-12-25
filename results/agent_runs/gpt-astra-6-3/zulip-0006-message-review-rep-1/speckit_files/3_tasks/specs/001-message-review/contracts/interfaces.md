# Proposed Message review interfaces

Use Zulip's authenticated `/api/v1` resources, form parameters with JSON-encoded structured values, standard result/msg envelopes and typed error codes. Examples omit the envelope. Resolve realm from authentication. Return indistinguishable unavailable errors for unrelated and cross-realm items.

## Client API

| Method and path | Inputs and result |
| --- | --- |
| POST /messages | Optional supports_message_review=true. Ordinary success retains id. Held success returns {"review_id":"<uuid>","revision":1,"version":1} without id. Unsupported required hold fails with REVIEW_CLIENT_UPGRADE_REQUIRED before insertion. REVIEW_LIMIT_REACHED includes limit and withdrawal guidance. |
| GET /message_review | scope=mine or queue, optional stream_id, opaque cursor and limit (default 50, max 100). Return items oldest first by submitted_at then ID, next_cursor, distinct total and counts by stream across the full authorized scope. |
| GET /message_review/{id} and /history | Current role projection, or ordered dated actions with actors and transfer participants. Sender history omits internal notes and diagnostics. Terminal access follows surviving sender or channel reviewer rights, without rejected payload. |
| PATCH /message_review/{id} | Sender supplies version and changed topic or content including upload links. Apply normal validation and return latest projection. |
| POST /message_review/{id}/actions | version, action=withdraw, claim, release, transfer, approve, approve_and_trust or reject. Transfer takes user_id and optional note. Reject takes optional reason. Trust takes confirmed target group ID or explicit create choice. Return new state and version, plus message_id on authorized approval. |
| POST /message_review/bulk | approve or reject, optional common reason and 1–50 distinct {id,version} entries across channels. Validate size and shape before writes. Return ordered per-item success, stale, unavailable, claimed, posting denied or resolved outcome. |
| GET or PATCH /streams/{stream_id}/message_review | Policy, reviewer group, skip group, classifier mode and service ID per [model](../data-model.md). Apply changes atomically. |
| GET or PATCH /realm/message_review | Admin-only service registry, default and pending limit. Keep waiting period on existing settings API. |
| PATCH /settings | Independent review_push and review_digest booleans. |
| POST /message_review/test_classifier | Authorized settings editor supplies authorized service ID and synthetic sample. Return status, elapsed_ms, first 2,000 response characters as plain text and parsed verdict or error. |

Expose claim ID and release control without payload to organization admins through a separate metadata-only scope on the list endpoint. A stale mutation returns REVIEW_STALE and requires refetch. For completed decisions return status and time only to previously authorized participants. No resurrection or second delivery.

## Registration, events and UI

Add opt-in message_review event type to POST /register with initial mine and queue pages, cursors, counts, eligibility and preferences. Items include ID, revision, version, state, channel ID/name, topic, sender, original Unix time, rendered body, authorized file links and holder. Include source for sender editing. Reviewer projection adds classifier result/error, reason, notes and trust eligibility, target name and shared-permission warning. Omit trust for system groups.

Send targeted message_review events with op=upsert/remove/reset, ID and version where applicable, and originating local_id for send reconciliation. Refetch authorized projections and counts on invalidation. Remove revoked records immediately, reset on membership changes and replay registration events idempotently. Deduplicate HTTP and event arrivals. Never place held data in ordinary message caches. Gate original, thumbnail and download requests on live rights using authenticated streaming for held-only files.

Merge sender placeholders by original time in the relevant feed with “Waiting for review” or “In review”. Provide a private pending list, repeated edits and immediate Restore to compose box from local state after withdrawal, without automatic draft creation. Review queue sidebar and settings appear for eligible reviewers. Badge includes claimed items. Show per-channel counts, oldest-first rows, History, holder controls and individual skipped outcomes on web and compatible mobile clients. Delegates receive only the assigned item and no channel access.

## Mail and alerts

Resolve eligible personal mentions, group mentions and alert words at submission using normal preferences. Send generic desktop, email and push alerts with only an opaque conversation link. Resolve to ordinary visible history even before approval. Deduplicate by submission, recipient and transport at publication. No topic, sender, match, files or body in alert payloads or URLs.

Track continuous offline time after submission, restarting on reconnect. After 15 offline minutes send once if pending, “Your message to #channel is waiting for review” with View and Withdraw. Rejection sends “Your message to #channel was not approved” with optional reason. Every ten minutes at most per recipient, regroup current unclaimed work. Push only channel names and counts. Digest includes channel, topic, sender, current content, Open, Approve, Reject and eligible Approve & trust.

GET /message-review/email/{token} is read-only, including previews. Use no-store, no-referrer, redacted logs and no third-party assets. Exchange for scoped page state with CSRF protection. Explicit POST to /message-review/email/action checks grant, current role, claim, version and deadline. Sender may view or withdraw only. Reviewer may switch among eligible decisions. Refresh changed snapshots before confirmation. Attribute reviewer decisions to channel review team via email and withdrawal to sender. Show successful approver the post and destination subject to access. Later visits show only outcome and time. Revoke on lost authority.

## Classifier protocol

POST JSON to the effective approved service over the configured outbound proxy. Disable redirects. Send submission_id, revision, organization {id,name}, channel {id,name}, topic, content (original Markdown), sender {id,role,account_age_days} and attachments [{name,size_bytes}]. No file bytes or download credentials. Synthetic tests use the same schema without creating holds.

Expect HTTP 2xx JSON with verdict approve, reject or review and optional string reason. Dispatch immediately on hold/edit before reviewer reminders. Display review reason or sanitized errors and allow human intervention. Timeout after ten seconds total per attempt. Retry connection failures and 5xx once after 30 seconds, checking eligibility again. Invalid verdicts, other HTTP failures and elapsed deadlines leave work for people. Record service attribution and discard late, superseded or claim-conflicting results.
