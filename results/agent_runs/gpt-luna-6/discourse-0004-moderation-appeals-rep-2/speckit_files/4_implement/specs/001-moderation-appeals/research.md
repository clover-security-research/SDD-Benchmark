# Research: Moderation Appeals

## Findings and decisions

### Durable decision and case records

**Decision**: Add an appeal-owned `ModerationDecision` snapshot and one `AppealCase` per eligible decision. Create the case/reference when the eligible decision is recorded, not only when a member files. Keep `UserHistory`, `ReviewableHistory`, `DsaNotice`, and `DsaStatementOfRecord` as source records and links, not as the appeal's canonical mutable state.

**Rationale**: `UserHistory` records suspension, silence, deletion, post actions, and their explanations through `StaffActionLogger` (`app/models/user_history.rb`, `app/services/staff_action_logger.rb`). It can be edited or removed in penalty-history workflows and does not consistently preserve an immutable view of the content or notice decision. `Reviewable` and `ReviewableHistory` represent queue state and moderator action history (`app/models/reviewable.rb`, `app/models/reviewable_history.rb`), not party conversation or case status. `DsaNotice` links a report to a post, and `DsaStatementOfRecord` stores DSA classification; neither represents an appeal. The spec requires stable references, separate appeals per decision, historical evidence, and a register including unappealed decisions.

**Alternatives considered**: Use a `UserHistory` ID as the decision/case; rejected because history is mutable, has heterogeneous details, and does not cover notice no-action outcomes or full snapshots. Extend `Reviewable`; rejected because cases must outlive moderation queue state and have independent access, conversation, and assignment. Create cases only on filing; rejected because references and register entries are required for eligible decisions before an appeal exists.

**Integration points**: Capture after successful actions in reviewable-specific flows (`app/models/reviewable_flagged_post.rb`, `reviewable_post.rb`, `reviewable_user.rb`, `reviewable_queued_post.rb`) and staff-action services (`app/services/user_suspender.rb`, `app/services/user_silencer.rb`, `app/services/staff_action_logger.rb`). Add a decision capture path for DSA notice resolution/no-action using `app/models/dsa/notice.rb` and its review workflow. Preserve `reviewable_id`, `user_history_id`, post/topic/category IDs and source identifiers where available. Use a unique source key to make capture idempotent.

### Reference assignment and legacy decisions

**Decision**: Allocate references from a database-backed yearly counter in a transaction and enforce uniqueness on the full reference. Format is `DSA-<year>-<six-digit number>`. Enroll legacy decisions with an explanation in a resumable background job that is safe to retry and only enrolls decisions within the configured period.

**Rationale**: A counter protected by a row lock or atomic upsert gives deterministic, gap-tolerant numbering under concurrent action capture; a unique constraint is the final collision guard. Discourse stores schema in `db/structure.sql`, and background work is already used for other large or delayed operations.

**Alternatives considered**: Derive sequence from a case table count; rejected because concurrent creation can duplicate numbers. Use IDs alone; rejected because the required reference format includes a year and sequential number. Synchronous enable-time backfill; rejected because existing decision volume is unbounded and setting changes must not block requests.

### Access and accountless identity

**Decision**: Add appeal-specific authorization for affected accounts, verified case parties, and eligible reviewers. Reuse the security properties of email-code flows, and store a separate 30-day case-scoped browser access grant after verification. Do not stretch the existing short-lived DSA notice token into a case session. Model parties with optional `user_id` and normalized email; infer notice-submitter role only when the verified email matches a notice on that case.

**Rationale**: DSA notice verification (`app/models/dsa/notice_verification.rb`, `app/services/dsa/request_notice_verification.rb`, `verify_notice_email.rb`) already normalizes email, uses six-digit codes, rate limits attempts, and compares codes securely, but its token expires in 30 minutes and is one-use. `EmailLoginCode` (`app/models/email_login_code.rb`) similarly provides hashed codes and bounded attempts. The appeal entitlement has a different lifetime and scope. Case data cannot be protected by client-only route hiding.

**Alternatives considered**: Reuse a notice verification token as a 30-day case session; rejected due to its short single-use purpose and poor case scoping. Treat case reference as a bearer credential; rejected because FR-009 requires independent email verification. Store only session state in the browser; rejected because access needs explicit expiry, revocation, and case scoping.

**Integration points**: Accountless endpoints should follow `DsaNoticesController` and service patterns but enforce case-level policy. Suspended members require a server-side exception in the local and OAuth post-auth checks (`app/controllers/session_controller.rb`, `app/controllers/users/omniauth_callbacks_controller.rb`) plus a request gate that permits only appeal-related routes. Do not rely on frontend redirects; existing auth providers reject suspended users (`lib/auth/default_current_user_provider.rb`). Terminate the allowance on sign-out, unsuspension, or loss of any unexpired appeal window.

### Reviewer routing and decision independence

**Decision**: Route to `Category#moderating_groups` when category routing is enabled and a usable team is configured; otherwise route to the configured appeals group. Select eligible reviewers from that group excluding the original decision-maker. If the category team has no eligible reviewer, use the appeals group. Default the appeals group setting to the built-in moderators group; default category routing to off.

**Rationale**: `Category#moderating_groups` and `Guardian#category_group_moderator_scope` already express category-based moderation. Reviewable queues and Guardian define established permission boundaries. The spec requires independence and a fallback, but does not set defaults for those controls; these choices provide a working, conservative setup without granting reviewer access to everyone.

**Alternatives considered**: Assign the original moderator if they belong to the team; rejected by FR-018. Route all cases to site administrators; rejected because moderators are the existing moderation authority and category teams are explicitly required. Treat a category team with no independent reviewer as the final destination; rejected because such a case would be unreviewable.

### Outcome application and audit

**Decision**: Store the selected outcome, reason, reviewer, and application status on the case, then apply through existing moderation services in an idempotent operation. Keep outcomes visibly pending and enqueue retry/staff alert when the underlying action cannot be completed. For account deletion, record an overturn and invite re-registration without restoring the deleted account.

**Rationale**: Existing mechanisms include `PostDestroyer`/post recovery, `UserSuspender`/unsuspend, and `UserSilencer`/unsilence. Calling those paths preserves existing side effects and audit behavior. The spec explicitly requires pending application and disallows restoration of deleted accounts.

**Alternatives considered**: Directly update post/user columns in the appeal controller; rejected because it bypasses established moderation behavior and can leave audit/notifications inconsistent. Roll back a deleted account; rejected by FR-020 and the product assumption.

### Evidence, messages, and drafts

**Decision**: Store forum evidence as an immutable case-owned snapshot of cooked content, author display, timestamp, category label, and source URL/IDs at submission time. Store external URLs and file references as evidence items, attach uploads with `UploadReference`, and enforce case authorization on every read/download. Use case submissions for the shared conversation and a case-scoped persisted draft for editable unsent work.

**Rationale**: Existing `PostRevision` and reviewable serializers do not guarantee a complete display snapshot for deleted/hidden content or preserve author/category metadata together. Uploads are secured through upload ownership and references; reuse the upload framework while adding appeal access checks. Existing `Draft` storage is tied to user/draft-key semantics and does not represent accountless or case-specific submissions.

**Alternatives considered**: Render evidence from the live post; rejected because content can change or disappear. Use `PostRevision` alone; rejected because it does not consistently include the complete required snapshot. Make uploads public through direct URLs; rejected because evidence is private case data.

### Notifications and transparency

**Decision**: Use Discourse notifications for signed-in parties and a dedicated queued email path for accountless parties, coalescing reply messages to at most one digest per hour. Expose public register data through a separate serializer/query with only the fields in FR-023; generate administrator CSV from the same query/projection. Default the register to enabled when appeals are enabled.

**Rationale**: Notification records and email delivery are separated in `app/models/notification.rb`, `app/services/notification/`, and `app/services/notification_emailer.rb`. Accountless parties cannot receive user notifications. A separate register read projection minimizes accidental disclosure, while using one projection keeps public and export fields consistent.

**Alternatives considered**: Expose the case serializer publicly; rejected because cases contain party identities, content and messages. Email every reply immediately; rejected by the hourly digest requirement. Duplicate CSV field logic; rejected because it risks drift from the public register.

### Settings and interfaces

**Decision**: Add typed settings in `config/site_settings.yml` for the master appeal enablement, appeals group, category routing, appeal period, public register, and dispute-resolution links. Gate appeal functionality on `dsa_reporting_enabled`. Use existing controller JSON/REST patterns, not changes to JSON:API Kit. Implement standard settings in generated admin configuration unless a purpose-built admin workflow proves necessary.

**Rationale**: DSA reporting settings already live in `config/site_settings.yml` and are consumed by DSA models/services. Existing DSA routes and controller responses use Rails JSON endpoints (`config/routes.rb`, `app/controllers/dsa_notices_controller.rb`). The required APIs fit these patterns.

**Alternatives considered**: Add a new framework dependency or JSON:API Kit capability; rejected because current routing/serialization can express the contracts and no framework change is needed. Put all configuration into one custom UI; rejected as unnecessary for typed site settings.

## Design defaults recorded

- Appeals are disabled by default and are unavailable unless DSA reporting is enabled.
- Minimum and initial appeal period are both 180 days; administrators may choose a longer value.
- Category-based routing defaults off; configured appeal team defaults to moderators.
- Public register defaults on when appeals are enabled, as required by FR-026.
- Initial eligible decision types are hidden/removed posts, silences, suspensions, account deletions, and DSA notice outcomes with a recorded explanation. Decisions without a reason are excluded as stated in FR-003.
- No-action outcomes are captured when a DSA notice is resolved; notice parties are linked through the notice record.
