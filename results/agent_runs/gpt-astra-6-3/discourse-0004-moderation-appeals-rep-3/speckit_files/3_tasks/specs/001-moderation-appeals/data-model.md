# Appeal records and invariants

Use site-local PostgreSQL tables under dsa_ with ActiveRecord timestamps and bigint primary keys unless specified. Store instants in UTC. Preserve historical identifiers and snapshots across source deletion. Never cascade user or post removal into the case.

## Decision

- decision_counters uses site calendar year as primary key and last_number. Atomic upsert/increment and decision insert share a transaction. Lock the source first, return an existing mapping before allocating, and enforce unique reference and (year, number). Format DSA-YYYY-NNNNNN starting at one, padding to at least six digits.
- decisions stores unique nullable statement UUID, unique nullable no_action_notice_id, exactly one source, reviewable_id, originating category_id, actor_id, affected_user_id, target_post_id, type, decided_at, local date/year, deadline, rule ground, facts, captured content and measure generation/end. Keep statement status separate. Copy late classification into missing reasons once. Index affected user/deadline and year/date/id. Deadline includes the exact original instant plus configured calendar days in site time.
- decision_notices uniquely pairs decision and notice. Link all related notices using confirmed disposition context. A No action finding has its own source and actor even without an originating reviewable.
- Backfill in bounded batches ordered by created_at and UUID per year, using the same allocator as live inserts. Seed historical mappings before rollout, reconcile concurrent writes and verify counts. Freeze historical deadlines on first activation. Retain incomplete rows with null unknown fields. Never infer ownership or current measure from a username or current post.

## Access and participation

- parties belongs to decision even before filing. Store role (affected, submitter, representative), user_id or normalized email, preferred locale, joined_at and digest cursor/last_sent_at. Partial unique indexes per decision on each identity. Create affected participation from verified ownership. Preserve linked notice contacts separately for delivery. Avoid duplicate deliveries to the same mailbox.
- Redis challenges bind purpose, reference, normalized address and random token. Browser cookie (Secure in production, HttpOnly, SameSite=Lax) holds an opaque random identifier. Store only its digest with party, decision and absolute verified_at + 30 days expiry in grants. Index digest/decision and expiry. Reverification renews access without duplicating membership. Revoke on logout.
- drafts belongs to decision and author principal, unique per pair. Keep text and staged evidence IDs private. Clear only on successful submission. Expire abandoned temporary files separately from committed evidence.

## Appeal and record

- appeals has unique decision_id, filed_at, status, routed group IDs, assignee_id, reviewer_id, outcome, reason, revised_end_at and confirmed_at. Index status/filed_at and assignee/status. Lock decision for first filing. Recheck time under lock and append concurrent valid contributions to the same appeal. Use unique client submission ID per author and case for safe retries.
- Open → under review on independent pickup or assignment → decided on confirmed valid outcome by current eligible assignee. Reassignment retains under review. Recheck routing and actor exclusion under lock. Unstaffed cases remain pending with an admin alert. A decided case is immutable except for application and delivery state.
- submissions stores appeal, party or reviewer actor, raw and sanitized body, team label and time. Initial trimmed text 50–20,000 Unicode characters inclusive, replies nonblank with unlimited count. Lock appeal against confirmation on append. Reject all writes to a closed thread.
- evidence stores submission, position (unique per submission, 1–10), kind, private blob ID or URL, source IDs, availability, author, source date, category and frozen formatted body. Validate combined item count before commit. Bind staged files to case and uploader, validate type and size using site limits. Keep private media dependencies with the snapshot.
- events stores decision, optional appeal, kind, occurred_at, actor, audience and typed details, indexed by decision/time/id. Import review scores, flaggers, notes and actions with source IDs for deduplication. Append joins, filing, assignments, submissions, evidence, confirmation and application. Project by audience before rendering.

## Reliable effects

- applications has unique appeal_id, state (pending, applied, failed), attempts, next_attempt_at, last_error, disposition and applied_at. Index pending due time. Lock application and target, compare generation and active state, and commit mutation with completion marker. Track recover and hide separately if they cannot commit together. Record expired or superseded as successful no-op dispositions. Never overwrite a newer measure. Unknown provenance requires reconciliation, never a blind change.
- deliveries uniquely keys event, recipient and channel. Queue after commit with a scheduled sweep for missed work. Lock per recipient for digest batching, advance cursor only on delivery and deduplicate retries. Staff history references decision, event time, actor and action, with system identity for automatic effects.
