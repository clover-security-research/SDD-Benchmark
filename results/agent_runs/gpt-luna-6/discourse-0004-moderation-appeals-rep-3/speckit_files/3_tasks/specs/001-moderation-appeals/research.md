# Research: Moderation Appeals

This research resolves implementation choices for the plan. Repository references are relative to the checkout root.

## Decision capture and source records

**Decision**: Keep `Reviewable` as the moderation action/history source, link each appeal decision record to its `Reviewable` and optional `DsaStatementOfRecord`, and snapshot party-visible decision context in the appeal record.

**Rationale**: `app/models/reviewable.rb` records actions, transitions, histories, and DSA statements. Reviewable subclasses such as `app/models/reviewable_flagged_post.rb`, `app/models/reviewable_post.rb`, and `app/models/reviewable_user.rb` own action-specific behavior. `DsaStatementOfRecord` (`app/models/dsa_statement_of_record.rb`) stores the statement payload and classification. An appeal snapshot is still needed because live posts, accounts, classifications, and moderation records can change or disappear after the decision.

**Alternatives considered**: Replace `Reviewable` history with appeal-specific decisions (rejected because it would duplicate moderation action semantics and break existing integrations); make the statement-of-record payload the only case source (rejected because it has no case conversation, appeal status, parties, or complete public-safe snapshot).

## Reference allocation and rollout

**Decision**: Add a yearly counter table protected by a row lock, a unique reference index, and an idempotent batch backfill for eligible existing decisions. The backfill uses the configured appeal window and only records decisions with a statement of reasons.

**Rationale**: The required reference sequence is human-readable and ordered within a year. A transactionally locked counter is safe across concurrent decision writes, while uniqueness protects against retries. Large historical datasets require resumable batches rather than a single migration transaction. The rollout must not create references for decisions excluded by FR-029.

**Alternatives considered**: A random short token (rejected because references must be numbered); a global PostgreSQL sequence formatted with the year (rejected because it does not reset annually); a single unbounded migration backfill (rejected due to deploy and lock duration risk).

## Case conversation and identity

**Decision**: Store party and reviewer submissions in appeal-specific records with explicit public/internal visibility. Give members account-backed parties; give non-account participants case-scoped verified email access that expires after 30 days. Do not represent the case as a private-message topic.

**Rationale**: `app/models/dsa/notice_verification.rb`, `app/services/dsa/request_notice_verification.rb`, `app/services/dsa/verify_notice_email.rb`, and `app/jobs/regular/dsa_notice_verification.rb` provide an existing six-digit email verification pattern, including expiry, rate limiting, and secure code comparison. However, normal private messages require topic membership and authenticated users (`lib/guardian/topic_guardian.rb` and `lib/guardian.rb`), so they cannot support representatives without accounts or suspended authors. Separate party-safe and reviewer projections are required to omit staff identities and internal notes.

**Alternatives considered**: Private-message topic per appeal (rejected because the access model cannot include verified non-account parties and suspended senders); a single untyped message blob (rejected because it cannot safely separate internal notes from shared submissions).

## Suspended member access

**Decision**: Preserve the existing sign-in methods, then establish a narrowly scoped appeal mode for a suspended member with at least one eligible decision. Permit only My appeals and authorized case endpoints in that mode, redirect other site routes, and end the mode at sign-out, suspension expiry, or when no eligible decision remains.

**Rationale**: `app/controllers/session_controller.rb` and `lib/auth/default_current_user_provider.rb` reject or filter suspended users from normal requests. Broadly treating suspended users as ordinary authenticated users would grant more access than FR-016 allows. The exception therefore needs explicit server-side routing and Guardian/controller checks.

**Alternatives considered**: Reuse normal `current_user` site access while suspended (rejected because it violates the appeal-only boundary); email-only access for suspended members (rejected because FR-015 requires usual sign-in methods).

## Evidence and uploads

**Decision**: Use existing `Upload`/`UploadReference` storage for uploaded evidence and attach case authorization to retrieval. Snapshot linked community content at submission with author, timestamp, category, and rendered text. Retain external URLs and available previews as links.

**Rationale**: Existing upload infrastructure lives in `app/models/upload.rb`, `app/models/upload_reference.rb`, `app/controllers/uploads_controller.rb`, and `app/models/concerns/has_post_upload_references.rb`. Evidence snapshots satisfy the requirement that later post edits, hiding, or deletion do not change the evidence seen by parties and reviewers.

**Alternatives considered**: Store file bytes in new appeal tables (rejected because upload storage already exists); resolve community links live each time (rejected because the evidence would change or disappear).

## Outcome application and audit

**Decision**: Route outcome application through existing moderation behavior where available, with a case-level state/event record and idempotent retry for work that cannot complete immediately. Keep party-facing event data separate from staff identities and notes.

**Rationale**: Existing primitives include `User::Suspend` (`app/services/user/suspend.rb`), `User::Silence` (`app/services/user/silence.rb`), `UserSilencer` (`app/services/user_silencer.rb`), `Post#unhide!`, `PostDestroyer#recover`, and reviewable action implementations. `Reviewable#perform_ignore_and_do_nothing` defers flags but does not itself route content back to review, so no-action reversal needs an explicit queue/review path. `ReviewableHistory` and `ReviewableNote` are staff-oriented and should not be exposed directly to parties.

**Alternatives considered**: Directly mutate suspension and post columns from the appeal controller (rejected because it bypasses established side effects and audit); tell parties an outcome applied before its effect succeeds (rejected by the spec).

## Notifications and non-account digests

**Decision**: Use Discourse notifications for signed-in account parties and a separate case mail/digest path for non-account parties. Group non-account case replies so no address receives more than one digest per hour.

**Rationale**: `app/models/notification.rb`, `app/services/notification_emailer.rb`, and existing notification jobs cover account notifications. Existing digest scheduling is account/preference-oriented and does not meet the non-account party requirement. Emails and notices must attribute actions to the applicable moderation team.

**Alternatives considered**: Send one email for every reply (rejected because the spec caps mail frequency); create shadow user accounts for representatives (rejected because representatives must not need an account).

## Routing, settings, and public reporting

**Decision**: Add typed core settings in `config/site_settings.yml` for enablement, appeals group, category routing, minimum-180-day appeal window, and public register. Route cases to category moderators when configured and available, falling back to the configured appeals group. Build a separate allow-listed public register projection and staff-only CSV download.

**Rationale**: Existing settings use `type: group`, integer bounds, and server/client translations in `config/site_settings.yml` and `config/locales`. Site settings are delivered through the native admin config flow. Public endpoints should follow enabled-setting checks such as `app/controllers/directory_items_controller.rb`; CSV downloads follow `app/controllers/admin/watched_words_controller.rb` (`CSV.generate` and `send_data`). Reviewer access and appeals-group management belong in core controllers and Guardian authorization.

**Alternatives considered**: Put each setting in a custom admin form (rejected because normal site settings already cover those controls); expose reviewer serializer fields in the public register (rejected because it risks identity/content leakage); reuse reviewer case endpoints for anonymous register reads (rejected because the public projection has a different authorization and field contract).

## Frontend and project conventions

**Decision**: Add Ember routes and components under `frontend/discourse/app`, using existing UI-kit primitives and the repository's translation and accessibility conventions. Keep administrator controls in native site settings where possible and use an admin page only for actions such as protected export.

**Rationale**: The project is a Rails-backed Ember application. Existing review routes and templates are under `frontend/discourse/app/routes/review` and `frontend/discourse/app/templates/review`; admin configuration patterns appear in `frontend/discourse/admin/routes/admin-config` and `frontend/discourse/admin/templates/admin-config`.

**Alternatives considered**: A plugin implementation (rejected because the spec requires core moderation behavior, site settings, suspended-user routing, and public register integration); a separate frontend application (rejected because it duplicates existing routing, authentication, and component infrastructure).

## Open technical points resolved

- No explicit latency or dataset size target is present. Use indexed case/reference lookups and paginated queue/register queries without adding invented numeric SLOs.
- The repository constitution is an unfilled template, so there are no additional feature gates. Repository-level development instructions supply the applicable conventions.
- Case retention policy beyond the guaranteed 180-day availability is not specified. The case and decision snapshot must remain accessible for at least that period; any later archival/deletion policy is outside this feature plan.
