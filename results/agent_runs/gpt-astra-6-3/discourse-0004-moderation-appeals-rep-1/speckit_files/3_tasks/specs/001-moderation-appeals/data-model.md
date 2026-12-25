# Data model and invariants

All new records use site-local bigint keys and UTC timestamps unless specified. Keep historical identifiers across source deletion. Use foreign keys between owned records and unique indexes as concurrency guards.

## Decision and admission

- **Year counter** keyed by UTC year stores last allocated number. Lock and increment transactionally, zero-pad to six digits, never recycle or wrap. Alert before exhaustion and fail allocation explicitly at capacity.
- **Decision** has unique statement UUID and permanent unique DSA-YYYY-NNNNNN reference, decided_at (statement creation), year, kind, rule label, facts, reviewable, category, original actor, affected user, retained encrypted contact when available, target type/id and action history id or version, original restriction end, sanitized content snapshot or gap reason. Index year/type/date and user/date. Preserve independent action identity even when target disappears. Never infer actor from classifier. Deadline equals decided_at plus configured days (minimum/default 180). Eligibility includes exact deadline. Existing unresolved filings survive cutoff.
- **Decision notice** uniquely pairs decision and Dsa::Notice. Lock notice on closure and enforce one closure per notice. Keep intake PM separate from the reviewed post.
- **Party** belongs to decision before filing. Store role (affected, reporter, representative), user id or encrypted verified email and normalized lookup digest, source notice or inviting party, admitted_at. Deduplicate by decision and identity. Only affected account id admits directly. Address matching applies to linked notices and retained former-member contacts.
- **Invitation** stores opaque token digest, decision, sponsor, expiry (30 days), consumed_at. Redeem atomically after successful verification. Allow fresh invitations. **Challenge** in Redis binds decision, normalized address, invitation if needed and browser nonce to a six-digit code digest for ten minutes, maximum five attempts, single use. **Grant** binds random browser token digest to decision and party, expires after 30 days without sliding, revocable on logout. Check each request. Keep grants separate across cases.

## Conversation

- **Appeal** unique decision_id, filed_at, status, assignee, team display label, outcome, final reason, reviewer, resolved_at, proposed_end_at. Receiving groups in unique appeal/group join rows. Index group/appeal and status/filed_at. Lock decision for first filing and appeal for writes. Concurrent distinct valid filings become first submission and follow-up. Deduplicate retries by decision, author and request id.
- **Submission** immutable appeal, party or reviewer, created_at, raw and safe cooked text. Trim and count Unicode characters, 50–20,000 for filing and 1–20,000 for replies. Validate at most ten combined evidence items before commit. **Draft** upsert by decision and principal, private, clear only on successful send. Preserve rejected edits locally.
- **Evidence** submission, position 1–10 unique within submission, kind, URL or private blob key, frozen sanitized preview or unavailable state. Resolve relative and same-origin URLs locally. Freeze specified post or topic opener with author, date, category and full formatted content. Require submitter visibility and case-wide sharing rights including future guests. Allow moderated material only with explicit case release. Otherwise persist a generic unavailable card without URL or metadata. Redact staff attribution and private links, copy authorized media privately. Stage uploads by principal and decision, validate site size and type, bind once and purge abandoned staging.
- **Event** append-only decision, optional appeal, timestamp, kind, actor, staff details, safe team event data. Order by timestamp then id. Merge with reviewable scores, histories and notes for staff. Keep party serializers independent of staff payloads.

## Review, relief and delivery

Open on filing. Route to originating category groups if enabled and an active independent member exists, otherwise configured group (default moderators). Admins independently qualify. Alert admins if nobody qualifies and leave open. Reject original actor even as admin for pickup, reassignment and ruling. Revalidate active recipients under lock. Pickup sets under_review. Reassignment selects an independent recipient and records assignment. Require current independent assignee, confirmation and nonblank reason to move under_review to decided. Terminal state freezes thread and outcome.

**Application** unique appeal, action, target version, pending/applied/failed, attempts, next_attempt_at, last error code, applied_at. Persist with ruling. Attempt immediately after commit, lock application and target and compare action identity on every attempt. Retry transient failures with increasing delays capped at the 24-hour boundary. Scheduled sweep recovers missed jobs. Alert admins on exhaustion. Record superseded or expired sanctions as successful record-only reversals with explicit explanation. Missing proof of identity blocks mutation and triggers investigation.

| Kind | Overturn | Modify |
|---|---|---|
| Hidden | Post#unhide! | Reject |
| Removed | PostDestroyer#recover | Recover then Post#hide! before publishing |
| Silence | UserSilencer.unsilence | Shorten current silence |
| Suspension | UserSuspender.unsuspend | Shorten current suspension |
| Deleted account | Record reversal and queue registration invitation | Reject |
| No action | Return linked review to pending with private appeal link | Reject |

Uphold succeeds without mutation. Require now < proposed end < current active end at confirmation and recheck before changing expiry. Never extend or recreate restrictions. Compare suspend_record or silenced_record and post action history, including later actions, under lock. Use Discourse.system_user, preserve standard expiry jobs and invalidate session caches. Commit local effects, staff history, event and application marker together. Defer external side effects until commit.

**Delivery** unique event/recipient/channel, due_at, sent_at, retry state and stable delivery key. Persist with events, claim under lock and use idempotent provider keys where available. Coalesce guest replies by recipient with last-send lock and one-hour minimum interval. Send final decisions separately to every party. Record pickup, reassignment, reviewer outcome and system actions in staff history. Never expose actor ids in party delivery.
