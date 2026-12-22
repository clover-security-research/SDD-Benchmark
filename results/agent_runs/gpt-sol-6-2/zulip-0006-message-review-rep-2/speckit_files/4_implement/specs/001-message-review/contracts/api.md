# Message Review API and UI Contract

Proposed routes below are relative to `/api/v1` with web equivalents under `/json`. Authenticated requests use standard Zulip authentication and success/error envelopes.

## Settings, send and events

- Extend channel settings with `message_review_policy`, `can_review_messages_group`, `skip_message_review_group_id`, `message_review_classifier_mode` and an override destination reference. Extend realm settings with the default destination and allow administrators to manage the existing threshold. Use normal group validation and settings events. Limit destination configuration details to settings administrators. Expose explicit approve-and-trust delegation creation and revocation via `POST`/`DELETE /message_review/trust_delegations` for a channel/group pair.
- `POST /messages` preserves the delivered response with `id`. A held success returns `status: "pending"` and `held_message_id`, without an ordinary `id`. This applies to all callers since policy is enforced server-side. Clients that assume success always contains `id` need an update for review-enabled channels. Document this before activation, test older clients' error display, and coordinate mobile and bot/integration rollout. Never substitute a held ID as a message ID.
- Negotiate optional `message_review` in `POST /register`. Report realm availability, reviewer eligibility and counts, and sender recovery metadata via registration when requested. Obtain current content via the authenticated list/detail endpoints. Use content-free `message_review` invalidations for current and former audiences, filtered to capable event queues. Invalidate on settings, claims, membership, roles, item and account changes. Re-fetch scoped state on invalidation/reconnect and remove revoked items promptly. No review data in ordinary message events.
- Reviewer notification preferences use the existing settings API. Push contains counts and channel names, no held content. Reviewer digest contains the specified snapshot and actions, checked against eligibility at dispatch. Sender waiting email has View and Withdraw. Notify the sender of rejection or expiry using recipient-only surfaces.

## Resources and commands

| Method and path | Input and outcome |
| --- | --- |
| `GET /message_review/items` | Scope `sent`, `queue` or `history`, bounded limit and opaque cursor. Queue lists authorized pending items oldest first. History lists authorized retained rejections/expirations and content-free resolved records; the ordinary delivered message stays subject to ordinary access. |
| `GET /message_review/items/{id}` | Current authorized detail, with revision, original time, state, channel/topic, sender, rendered body, protected attachment URLs, and permitted actions. Reviewer details include current classifier status/reason and assignee; exclude internal notes from sender projection. |
| `GET /message_review/items/{id}/history` | Paginated reviewer history. |
| `PATCH /message_review/items/{id}` | Sender-only current revision, topic and content, including Markdown upload references. Success returns the new revision. |
| `POST /message_review/items/{id}/withdraw` | Sender-only, expected revision; success returns a restore-to-compose payload (channel/topic, raw content and sender-authorized uploads). |
| `POST /message_review/items/{id}/claim`, `/release`, `/heartbeat`, `/handoff` | Claim unclaimed item; release as assignee or org admin; heartbeat as current assignee; hand off as assignee with target user and optional note. Return current state subject to continued access. An administrator with release-only permission gets a minimal success response. |
| `POST /message_review/items/{id}/decision` | Decision `approve`, `approve_and_trust` or `reject`, expected revision and optional rejection reason. Return state and delivered message ID when applicable. Trust confirmation discloses shared group scope. |
| `POST /message_review/bulk_decisions` | One approve/reject operation and up to 50 unique held IDs with revision per item, optional shared rejection reason. Reject malformed batches up front. Process each entry in its own transaction through the same decision service. Return one success/error result per input in input order. |

Use standard Zulip error envelopes and dedicated codes for revision conflict, claim conflict, delivery eligibility failure and pending cap. Missing and unauthorized item reads and mutations use the same generic item-unavailable response. Never expose existence in bulk failures or counts. Return current revision only when authorized. Show a stable terminal outcome for authorized users after races. Read permission does not itself grant action permission.

## Web and supported mobile behavior

- At send acknowledgement, convert local echo into a distinct sender overlay keyed by held ID with original placement preserved. Rebuild from server recovery data. Apply overlay only to matching channel/topic and Combined feed, outside ordinary message store, unread state, search and actions. Use a delivery anchor paired with original time so late approval does not require rewriting ordinary cursors.
- Reuse normal edit and compose affordances with held routes. Withdrawal offers explicit restoration to compose. Handle either arrival order of ordinary message delivery and held resolution without persistent duplicate rows. Use delivery correlation in sender-authorized review state only.
- Review queue shows counts, claimed/unclaimed state, original channel/topic/time, sender, rendered current body and attachments, classifier status/reason, and allowed actions. Refresh on live invalidations. Cap selection at 50. Provide distinct status and item-level failure feedback. Never add channel subscription or history access on hand-off.
- Web anchors include `web/src/{transmit.ts,compose.ts,echo.ts,message_edit.ts,stream_edit.ts,server_events_dispatch.js}` and `web/templates/stream_settings/channel_permissions.hbs`. Native Zulip Flutter consumes this contract in its own repository.

## Signed-out confirmation

Use separate signed-out review URLs outside the API routes. GET with the audience-bound token displays authorized current content or a minimal terminal receipt, without mutation. Render a first-party form with CSRF and a signed confirmation binding the grant, intent and displayed revision. POST checks grant, deadline, live rights and claim state and runs the ordinary decision or withdrawal service. A consumed/terminal action cannot resolve again. Sender grant supports view/withdrawal only. Reviewer grant supports view and authorized decision actions, with trust offered only if currently eligible. Record intended recipient as actor, channel review authority or assignment where applicable, and email as source. Keep tokens out of logs, user-visible resource URLs and referrers. Render protected attachments through scoped authenticated retrieval without public bearer URLs.
