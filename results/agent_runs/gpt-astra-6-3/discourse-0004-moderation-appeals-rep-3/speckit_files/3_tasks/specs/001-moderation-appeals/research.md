# Phase 0 research

Findings from checkout b69b9c02e63. The following decisions resolve the planning questions.

## Decision provenance and delivery

**Decision** Capture context before Reviewable performs the action, then persist a companion decision in the transaction of DsaStatementOfRecord.record!. Pass the resulting identifier to deferred message builders after commit. Backfill by statement UUID using created_at and only unambiguous review history. Use the configured site timezone, falling back to UTC, and freeze the window at issuance or initial historical enrollment.

**Rationale** app/models/reviewable.rb executes the action before recording. Classification may happen later and classified_by_id need not identify the actor. lib/dsa/appeal_instructions.rb currently takes no decision. Unknown historical actors require staff provenance resolution before assignment. Missing historical content stays unavailable.

**Alternatives considered** Looking up the latest statement by review or user confuses simultaneous measures. Using classification time extends old windows.

## Notice closure and admission

**Decision** Resolve local content_url to a retained target separately from Dsa::Notice#post (the staff PM). Link notices explicitly at disposition. Reuse the Dsa::NoticeVerification code generator, mail pipeline and lib/dsa/notice_rate_limiter.rb with separate purpose and decision keys. Atomically compare and consume an unexpired challenge in Redis before issuing access. Keep the existing 30-minute lifetime and five-attempt limit.

**Rationale** A notice receipt reference differs from a decision number. Anyone verifying any mailbox can join with a public reference. Explain that exposure to admins and contributors before sharing evidence and review it with partners before beta.

**Alternatives considered** Matching only reporter mailboxes excludes representatives. Reusing a generic verified flag would cross case boundaries.

## Session boundary

**Decision** Share one eligibility predicate across SessionController#login_error_check, Users::OmniauthCallbacksController, lib/auth/result.rb and the browser cookie path in lib/auth/default_current_user_provider.rb. Preserve User#suspended? and existing API key, impersonation and shared-session exclusions. Check live state before bootstrap and on every request.

**Rationale** Ordinary UserAuthToken expiry supports all enabled sign-ins. Server enforcement must also cover routes outside Rails, particularly MessageBus.

**Alternatives considered** A client redirect leaves ordinary data accessible. A second password flow loses provider parity.

## Conversation and evidence

**Decision** Use case-specific records, private storage and explicit audience serializers. Resolve local links server-side with deleted rows included, freeze sanitized PrettyText output and retain referenced media privately. Use existing onebox previews for external links only when safe, otherwise render a link. Apply FinalDestination validation on every redirect and connection for any fetch.

**Rationale** Ordinary topics, public upload URLs and live post embeds cannot ensure stable evidence, custom guest access and actor concealment together.

**Alternatives considered** A private message still requires accounts and exposes forum attribution. Live quotes lose removed versions.

## Review and application

**Decision** Use originating category moderation groups, independent assignment checks and durable application records. Reuse Post#unhide!, PostDestroyer#recover, Post#hide!, UserSuspender.unsuspend and UserSilencer.unsilence through system-attributed adapters. Track measure generations at ordinary moderation writes too.

**Rationale** A new restriction can have the same expiry as the old one. Database locks serialize confirmation while a durable job can resume application after process failure.

**Alternatives considered** Direct field updates omit moderation side effects. Retrying the entire confirmation duplicates history and delivery.

## Publication and reporting

**Decision** Left join from decisions, project only public columns, stream CSV and aggregate in PostgreSQL. Use elapsed seconds divided by 86400, floor for displayed whole days and retain precision for medians. Group by original type.

**Rationale** Unappealed decisions must remain countable. A shared relation keeps year boundaries and filters consistent.

**Alternatives considered** An appeal-only report drops unfiled rows. A separate analytics store creates reconciliation lag.
