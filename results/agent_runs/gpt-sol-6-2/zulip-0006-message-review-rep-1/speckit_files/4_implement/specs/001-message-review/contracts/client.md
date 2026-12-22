# Client contract — Message Review

Proposed API names are relative to `/api/v1`. Use Zulip authentication, response envelopes and typed error codes. Expose availability and support in server discovery. Publish schemas and version notes with implementation.

| Interface | Input | Result |
|---|---|---|
| `POST /messages` | Existing inputs plus `supports_message_review=true` | Ordinary success with `id`, or success with `status=pending`, `held_message_ref` and `revision`. Ordinary validation errors take precedence. Review-required sends without capability return `MESSAGE_REVIEW_CLIENT_REQUIRED`. Full pending quota returns `MESSAGE_REVIEW_LIMIT`. |
| `GET /message-review` | `scope=sender\|queue`, opaque cursor, bounded page size | Authorized entries oldest first by submission time and ref. Sender scope includes own pending items and terminal status/recovery as allowed. Queue scope includes channel-review authority and active hand-offs without duplicates. |
| `GET /message-review/{ref}`, `GET /message-review/{ref}/history` | Optional bounded history cursor | Current item or authorized activity page. Reject unknown/inaccessible references with indistinguishable responses. |
| `PATCH /message-review/{ref}` | Expected revision, changed topic/content, attachments via existing upload links | Sender-only pending edit and new version. |
| `POST /message-review/{ref}/action` | Action, expected revision, expected claim identity for claim mutations, optional reason or target reviewer/note | `claim`, `release`, `handoff`, `approve`, `reject`, `approve_and_trust`, `withdraw`. Return resulting state, with delivered ID on approval. Show current group name and shared scope before trust confirmation and require confirmation of that group selection. |
| `POST /message-review/bulk` | Approve or reject, 1–50 distinct refs and versions, optional rejection reason | One outcome per input in input order. Process each item through its own transaction and authorization. |
| Existing channel, realm and user settings APIs | Review config, default destination/limit and reviewer email/push toggles under appropriate permissions | Serialized effective values, including inherited channel defaults and authorized approved destination labels. |
| `POST /message-review/classifier-test` | Channel and approved destination selection | HTTP status when available, elapsed milliseconds, and up to 2,000 safe diagnostic characters. Channel settings authorization required. |

Items expose ref, revision, channel label/ID, topic, sender, original time, rendered content, authorized attachments, lifecycle and action availability. Queue entries add claim holder/deadline and current classifier status/reason/error. Sender status includes **Waiting for review** or **In review** and the localized rejection status/reason. Withdrawn items offer explicit **Restore to compose** via sender-only recovery. Pending entries use the held reference namespace throughout.

Use stable error codes for stale revision, changed claim, already resolved and delivery validation failure. Refetch and require a new decision for stale state. Return private responses with no shared caching. Expose item-scoped media that repeats current item and revision authorization. Delegation never grants channel browsing or unrelated metadata.

## Registration and UI

Opt in to a `message_review` event capability and event type on `POST /register`. Return review eligibility and visible counts with the initial cursor. Fetch items with REST on load and reconnect. Recipient-specific `message_review` events invalidate counts, settings or item state after commit, with no content; current and former audiences receive the invalidations necessary to evict stale state. Apply events received during fetch before accepting the snapshot or refetch after a concurrent invalidation.

Render sender-only pending entries at submission time in the corresponding channel/topic feed. Correlate local sends through existing queue/local IDs and the acknowledgment; reconcile delivery without counting a pending post as unread. Reviewer sidebar visibility follows active reviewer eligibility, with live queue badge and accessible queue/actions on web and mobile. Gate notification preferences on reviewer eligibility. Channel settings show policy, groups, classifier selection and test diagnostics in **Permissions**. The existing message reporting interface continues to operate on delivered messages.
