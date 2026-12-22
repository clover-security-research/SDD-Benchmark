# Research findings

## Decision identity and launch

**Decision.** Add a core DSA decision registry linked one-to-one to existing statements and to explicit notice closure records. Allocate site-local yearly references in UTC from a transactional PostgreSQL counter. Use an ordered, resumable backfill before activating live allocation, with a short recording fence at final cutover to drain the backlog in order.

**Rationale.** `DsaStatementOfRecord.record!` in `app/models/dsa_statement_of_record.rb` centralizes existing statements and stores report payloads separately from appeals. Creation time plus statement UUID deterministically orders legacy ties. Recording-time context is needed because a reviewable can disappear or later change. Persist the deadline and published rule label at capture, and cover records created while appeals are off wherever DSA reporting records decisions.

**Alternatives considered.** IDs derived from row counts race. UUIDs cannot represent recording order. Putting workflow state in the existing statement payload couples appeals to the statement export and complicates notice outcomes.

## Authentication and party grants

**Decision.** Preserve normal authentication and determine appeal mode from current suspension and case eligibility on every request. Use a deny-by-default set of permitted operations for suspended actors with case-level policy checks. Reuse the notice verification experience, rate-limiting patterns and mail delivery with an appeal-specific challenge, browser grant and invitation purpose.

**Rationale.** `DsaNoticesController` and `app/services/dsa/{request_notice_verification,verify_notice_email}.rb` provide the accountless flow. A notice-submission token has a different purpose and lifetime. A public reference may appear anywhere, so identity verification also needs a matching party or a valid invitation.

**Alternatives considered.** A parallel suspended-member login would duplicate providers. Granting ordinary forum authentication access and relying on frontend navigation would leave direct operations available. Site-wide email grants would exceed the case boundary.

## Private record and routing

**Decision.** Use dedicated submissions, evidence and events with separate party and reviewer projections. Render cooked content with a constrained case composer and case file renderer. Extend the review route with an Appeals tab backed by appeal queries and current review-category permissions.

**Rationale.** Shared case records have different visibility, naming, participant and suspension rules from ordinary topics. The shared projection also serves HTML export and notification rendering. Capture the original category and actor while the source is available. Evaluate assignment and decision eligibility again at write time.

**Alternatives considered.** A general private message exposes topic-specific surfaces and assumptions. Modeling cases as ordinary flags conflates the decision being appealed and the appeal outcome.

## Outcome application

**Decision.** Commit the immutable decision and pending application together. Process application through core jobs with a persisted intent, action-specific precondition, stable idempotency key and reconciliation of pending work. Keep a distinct party-visible decision timestamp and applied marker.

**Rationale.** Existing moderator operations own side effects. The applicability of a reversal depends on the original action identity and current state. Persisted work allows recovery across worker and enqueue failures.

**Alternatives considered.** Applying synchronously couples review to external side effects. Blind retries can change newer restrictions or send duplicate communications.

## Reporting and rollout

**Decision.** Use one public-field projection for the paginated register and yearly CSV, and SQL aggregates for admin metrics. Gate routes, notifications and login exceptions on both DSA settings. Prompt eligible admins at GA using the existing admin notice mechanism.

**Rationale.** A shared projection limits disclosed fields and prevents drift. Existing email instructions in `lib/dsa/appeal_instructions.rb` remain the fallback for chat and disabled sites. Register data is site-wide and may be publicly cached, with filter-aware keys and invalidation.

**Alternatives considered.** Separate exports risk field and filter drift. Publishing private DTOs with a redaction pass exposes newly added fields by default.

## Integration details from the checkout

- `Reviewable#perform` records statements inside the action transaction. Capture original actor, category and action generation there and collect verified email before account deletion. `classified_by_id` identifies the classifier. Legacy records with incomplete actor provenance stay available for filing and reporting, with assignment and decision blocked until provenance is verified.
- `Dsa::Notice#post_id` identifies the staff conversation post. Resolve and persist reported content separately and close under the same authority as the notice conversation. Existing notice references retain their current meaning.
- Audit local and external login in `SessionController`, `Auth::Result` and `Auth::DefaultCurrentUserProvider`. Keep the restricted browser principal out of ordinary current-user and Guardian flows. Explicitly gate MessageBus in `config/initializers/004-message_bus.rb` and use case polling for updates. Use case/principal drafts and prevent restricted tokens from issuing ordinary API credentials.
- Use private appeal-owned storage for staged uploads even when regular secure uploads are disabled. Authorize delivery through the case endpoint. Strictly check same-site origin and resolve post/topic paths with existing Discourse route helpers. Snapshot safe full text and remove embedded requests and unauthorized quoted content before sharing.
- Appeals-only reviewers need their own navigation permission. Extend the existing review navigation in `frontend/discourse/app/components/reviewable/nav.gjs`, register a static child ahead of the dynamic reviewable route in `app-route-map.js`, and link authorized cases from `frontend/discourse/admin/templates/admin-user/index.gjs`.
- Use `Post#unhide!`, `PostDestroyer#recover`, `Post#hide!`, `UserSuspender.unsuspend`, `UserSilencer.unsilence` and `Reviewable.needs_review!` through explicit outcome handlers. Track both steps of recover-and-hide and suppress new decision hooks for corrective actions. For silences, verify the stored original action identity as well as `silenced_till`.
- Use a seven-day representative invitation, renewable by issuing a new invitation. Use UTC calendar years for the register and UTC elapsed time for review metrics. Display elapsed days as completed 24-hour periods and compute dashboard medians using unrounded durations.
