# Phase 0 Research: Moderation Appeals

No `NEEDS CLARIFICATION` remained in the spec. These are the technical decisions made (nobody was available to confirm; each is reversible at tasks time).

## R1. Where the feature lives
- **Decision**: Core (`app/`, `lib/`, `frontend/discourse/`), not a plugin.
- **Rationale**: Spec says "ships in core"; it hooks `UserSuspender`, `SessionController`, `Reviewable`, and `DsaStatementOfRecord`, all core.
- **Alternatives**: Plugin: rejected, needs core hooks in login and request pipeline.

## R2. API style: standard controllers, not JSON:API Kit
- **Decision**: Rails controllers with Active Model Serializers, `Service::Base` services, `render json:`.
- **Rationale**: The Kit is owned by `@Flink` and under shared development; CLAUDE.md forbids framework changes without owner approval. Existing `Dsa*` controllers use plain JSON.
- **Alternatives**: Kit resources: rejected, would likely need Kit changes (anonymous-party auth, masking) we are not authorised to make. If wanted later, contact `@discourse/dev-xp`.

## R3. Case reference and access code
- **Decision**: Add to `dsa_statement_of_records`: `case_reference` (unique), `case_year`, `access_code_digest`, `appeal_deadline_at`, `appealable`. References come from `dsa_case_reference_counters (year PK, last_number)` incremented under `SELECT … FOR UPDATE` inside the creating transaction; year is UTC of decision time. Access code: 16+ chars from `SecureRandom`, shown once in the decision message and appeal link; only a SHA-256 digest is stored (high-entropy, so a fast hash is adequate); compared with `ActiveSupport::SecurityUtils.secure_compare`. Plaintext is generated at record time and carried to message jobs via job args, not stored.
- **Rationale**: Row-lock counter gives gap-free, duplicate-free numbering (FR-001); a sequence would leave gaps on rollback and cannot reset per year. Digest-only storage means a DB leak does not leak access.
- **Alternatives**: Postgres sequences (gaps, per-year reset awkward); storing plaintext code (rejected, leak risk). Because the plaintext cannot be re-shown, a resent decision email must regenerate the code (rotate digest); this is documented in the contract.

## R3a. Backfill (FR-006)
- **Decision**: Post-deploy-safe data migration/job in decision-date order assigns references per year and `appeal_deadline_at = decision date + 180 days` (the minimum window), for statements with `status = ready` (a statement of reasons). Access codes for old decisions are generated lazily and delivered by a one-time "your decision can now be appealed" step only when the member opens My appeals while signed in; accountless backfilled cases are reachable by new access-code delivery on request via a rotation endpoint available to signed-in members only. Run in batches via `Jobs::` to avoid a long migration.
- **Rationale**: Old messages carry no code, so a code cannot be recovered; signed-in members do not need one.

## R4. Parties, access and email verification
- **Decision**: Reuse `Dsa::NoticeVerification` / `Dsa::RequestNoticeVerification` / `Dsa::VerifyNoticeEmail` and `Dsa::NoticeRateLimiter` for the 6-digit code. After verification create `DsaAppealParty` (role, `email_digest` for accountless, `user_id` for members) and `DsaAppealAccess` (random token, stored as digest, 30-day `expires_at`) delivered as a signed, `HttpOnly`, `SameSite=Lax` cookie scoped to `/dsa/appeals/<reference>`. Role = notice_submitter when the verified email matches a notice on the case's decision (compare normalized email digest), else representative. Join without a valid code returns the same 404-like generic response as a nonexistent case, with constant-time comparison and equal rate-limit costs.
- **Rationale**: Meets FR-008/009/015/016 and SC-009; removing a party deletes its accesses (immediate revocation).
- **Alternatives**: Magic-link-only (forwarded emails would grant access silently, defeating representative separation).

## R5. Case conversation as dedicated tables
- **Decision**: `dsa_appeal_posts` (appeal, party or reviewer author, `author_role`, raw text, cooked HTML, created_at) plus `dsa_appeal_evidence`. Rendered authors are always the role label; real `user_id` kept server-side for reviewers only. Cooking uses `PrettyText.cook` with a restricted markdown set (no mentions, no onebox fetch of private URLs). Uploads use the `UploadCreator` with `secure: true` and a dedicated upload-security type so access goes through a guarded `/dsa/appeals/:ref/uploads/:sha` route.
- **Rationale**: Topics/posts surface in search, listings, user activity and notifications; a bespoke table cannot leak by construction (FR-014). Members' silence, new-user limits and post rate limits apply to `Post` creation and so do not apply (FR-017).
- **Alternatives**: Hidden PM topic with a custom Guardian: rejected for leak surface via many existing queries (search, `/u/*/messages`, backups of topic lists, emails).

## R6. Evidence cards
- **Decision**: `CaptureEvidence` service parses submitted links: same-host or relative URLs resolve via `Discourse.route_for`/`TopicLink`-style parsing to a post; `Guardian#can_see?` is evaluated for the submitting party, with explicit allowances (own posts including deleted/hidden, the decision's content, the post it replied to). Passing creates an immutable `DsaAppealEvidence` row with `kind: post_snapshot`, frozen author username/avatar-less display, created date, category name, and cooked + raw text. Failing creates no row and returns an "could not be attached" notice indistinguishable between missing and forbidden. Other websites: `kind: link`; preview built from existing onebox with `FinalDestination`. Max 10 per submission validated server and client. Snapshots expose the content author per FR-018, which is why snapshots of other users' content are limited by FR-019.
- **Rationale**: Straight from FR-018–020; avoids PRD's capture of arbitrary stored posts.

## R7. Appeal mode (server-enforced)
- **Decision**: Allow suspended login when `Dsa::AppealMode.eligible?(user)`: user is suspended, a `DsaAppeal` for them is open/under review, or a non-expired appealable decision's record supports the current suspension (matched on the statement's suspension `user_history` id equal to the user's current suspension, tracked on the statement as `supports_suspension_history_id`). `SessionController#login_error_check` skips the suspended error then and the session is marked `appeal_mode` in the session store. A `before_action` in `ApplicationController` (and `Api` base) calls `Dsa::AppealMode.enforce!(request)`: for sessions in appeal mode only an allow-list of controller#actions is permitted (appeal endpoints, own notifications, drafts keyed to appeal threads, uploads for appeals, session logout, `/dsa/appeals*` HTML shell, and the minimal `current_user`/site preload needed to boot); everything else gets 403 JSON or a redirect to `/dsa/appeals`. `CurrentUserProvider` keeps returning the user, but `Guardian` for appeal-mode users returns false for all `can_*` except appeal permissions, a defence-in-depth layer that also covers MessageBus channel auth (subscriptions limited to the user's notification and case channels). Appeal mode ends when the user's suspension ends, no eligible decision remains, or sign-out.
- **Rationale**: Spec FR-022 requires server enforcement including direct requests; an allow-list fails closed.
- **Alternatives**: Client-only route guard (rejected explicitly by spec). A separate "limited" user object (more invasive).

## R8. Routing and independence
- **Decision**: `Route` service picks groups from category moderation groups (`Category#reviewable_by_group_id`/`category_moderation_groups`) when `dsa_appeals_category_moderators` is on, else `dsa_appeals_group`. Decision-maker comes from the statement's reviewable `performed_by` (store `decided_by_id` on the statement; null for system). `Assign` and `Decide` both reject the decision-maker (even admins) and parties; fall back category team → appeals group → unassigned flagged to admins (`AdminNotice` via existing `admin_notices` service). Review visibility via a new "Appeals" tab in the review route, backed by its own endpoint, because appeals are not `Reviewable` records; reviewers see only cases whose team groups include them.
- **Rationale**: Making appeals non-Reviewable avoids reviewable score/ flag semantics and keeps masking simple.
- **Alternatives**: Subclass `Reviewable` (rejected: reviewable actions UI, scores and notes would be visible to the wrong audience and the decision-maker exclusion is not modelled).

## R9. Applying outcomes (FR-028)
- **Decision**: `Decide` records the outcome in a transaction and enqueues `Jobs::DsaApplyAppealOutcome` with retries; `ApplyOutcome` is idempotent keyed by `applied_at`/`apply_state` (`pending|applied|nothing_to_apply|other_restriction_remains|failed`). Mapping: hidden → `PostRevealer`/`post.unhide!`; removed → `PostDestroyer.new(system, post).recover`, Modify also hides; silence → `UserSilencer.unsilence` / adjust `silenced_till` via the silencer with an earlier date; suspend → `UserSuspender`-inverse (`user.suspended_till = nil` path used by `UnsuspendUser`/admin action) or earlier `suspended_till` (rescheduling the expiry job); account deleted → record only; no action → reopen the reviewable for the notice's post with the appeal attached via a reviewable note. Overlap check (FR-005): lift a restriction only if no other standing decision of the same kind is open (not yet overturned and not expired) for that user. Expired silence: mark the `UserHistory` record as overturned (`UserHistory` gets `appeal_overturned_at`), no restriction change. Modify date validation: strictly earlier than current end; past ⇒ end immediately. After 24 hours of failed retries `Jobs::DsaAppealOutcomeFailureAlert` sets `apply_state: failed` and alerts admins; party notice is deferred until `applied` (FR-029). Actor is the system user; admin logs `StaffActionLogger` entries added for decision, application and reassignment (FR-034).
- **Rationale**: Reuses existing state-changing code paths so side effects (notifications, events) stay consistent.

## R10. Masking (FR-011/013)
- **Decision**: One `PartyView` presenter used by serializers, notifications, emails and case-file; party serializers are separate classes with explicit allow-lists (never `attributes` copied from reviewer serializers). `DsaAppealEvent.party_visible` plus `party_label` precomputed at write time, so the party timeline is a filtered query not a transform. Reviewer replies' notifications/emails use the team label and omit `user` data (custom `Notification` data keys, custom mailer template). A request spec asserts no forbidden strings in every party response; a shared example runs it on each surface.
- **Rationale**: Allow-list + write-time labelling is the most robust against accidental leakage (SC-006).

## R11. Notifications and email
- **Decision**: New notification type `dsa_appeal_update` (data: reference, label, event) for members; accountless parties get emails via `Jobs::DsaSendAppealReplyEmail`, throttled to 1/hour/case with a Redis key per party; emails link to the case with no moderator data and no access code. Decision messages are extended in `Dsa::AppealInstructions` to emit reference, deadline, appeal link (including access code fragment) when `dsa_appeals_enabled` and reporting are on, otherwise the existing email line; chat decisions keep the email line.

## R12. Register, export, case file
- **Decision**: `DsaAppeal`-independent view over statements (`appealable = true`, in-app). Register endpoint paginated, filters `year`, `outcome`; serializer allow-list: reference, decision date, type, community rule ground, appealed flag, outcome, days_to_decision. Anonymous allowed, cacheable. CSV via streaming enumerator, admin-only; totals via SQL (`percentile_cont(0.5)` for median) grouped by type. Case file: server-rendered self-contained HTML (inline CSS, no external assets) built from party-visible events/posts; PDF out of scope.

## R13. Frontend
- **Decision**: New routes `/my/appeals`, `/dsa/appeals/:reference`, `/dsa/appeals/register`, `/review/appeals`. Appeals layout is a separate application template variant chosen when `currentUser.appeal_mode` (serialized), hiding header/sidebar. Components built with FormKit (appeal form, decision form), ui-kit primitives, BEM. A client route guard redirects appeal-mode users to My appeals (UX only; server is authoritative). WarpDrive models per skill. Localisation of accountless page uses `Accept-Language` through existing locale resolution for anonymous users.

## R14. Settings
- **Decision**: In `config/site_settings.yml` under experimental area, admin-only (no `client` exposure except `dsa_appeals_enabled` needed by UI, computed as enabled-and-reporting): `dsa_appeals_enabled` (bool, false), `dsa_appeals_group` (group, default the moderators group), `dsa_appeals_category_moderators` (bool, true), `dsa_appeal_window_days` (int, default and min 180), `dsa_appeals_register_enabled` (bool, true), `dsa_dispute_settlement_links` (objects, default empty). Validators: window ≥ 180. Admin notice (FR-036) when `dsa_moderation_appeal_email` is set and appeals are off.
- **Note**: the PRD says defaults "given in the PRD", which is not in the repo; defaults here follow the spec text.

## R15. Data retention
- Case data participates in `UserDestroyer`/anonymiser: party rows and post authorship are scrubbed; register fields and counters are kept (anonymised).
