# Research: Team Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-23

This file resolves every open technical question for the plan. Each entry is a decision, the reason for it, and the alternatives that were weighed. The spec-level decisions already recorded in `spec.md` (Assumptions) are not repeated here.

Repository facts used below were verified in the checkout (Ruby 4.0 per `Gemfile`, Ember 7.3 per `frontend/discourse/package.json`, `CODEOWNERS` assigns `/lib/json_api_kit/` and related paths to `@Flink`).

## 1. Where the feature lives: Discourse core, not a plugin

- **Decision**: Implement in core (`app/`, `lib/`, `db/`, `config/`, `frontend/discourse/app/`), gated by a single upcoming-change site setting (see §2).
- **Rationale**: The feature changes behaviour that core owns: authentication refusal (FR-004), session creation and ending (FR-003, FR-011, FR-034), `Guardian` permission evaluation (FR-016, FR-021), `PostCreator` and `PostRevisor` (FR-016 to FR-029), the composer, the group page and the notification menu. Plugins can only reach these through events, which would require either new core hooks or duplicated logic. Discourse has an established pattern for shipping a core capability behind a flag that moves from beta to general availability, which matches FR-008 exactly.
- **Alternatives considered**:
  - *Plugin (`plugins/discourse-team-accounts`)*: Ships faster and can be disabled wholesale, but auth refusal and session marking would need several new core extension points that have no other consumer. It would also leave the feature outside the general-availability release train the spec targets.
  - *Core, always on, with no flag*: Rejected because FR-008 requires an off-by-default beta.

## 2. Beta and general-availability gating

- **Decision**: Add an upcoming-change setting `team_accounts_enabled` (default off, promoted to on at 2027.4), following the `discourse-upcoming-changes` skill. Add a plain site setting `team_accounts_max_count` (integer, default 10) for FR-007. Both are declared in `config/site_settings.yml`.
- **Rationale**: The upcoming-changes framework already expresses "off in beta, on at general availability" and is visible to admins. Keeping the cap as an ordinary integer setting makes it admin-editable as FR-007 requires.
- **Alternatives considered**: A plugin-style `enable_*` setting alone (no promotion path); a hard-coded constant for the cap (fails FR-007).

## 3. Storage of the team account and its link to a group

- **Decision**: New table `team_accounts` with one row per team account: `user_id` (unique, the converted account), `group_id` (unique, nullable so that a deleted group can leave the row in place, per spec edge case), `review_before_publish` (boolean, default false), `converted_by_user_id`, timestamps. Categories live in a join table `team_account_categories` (`team_account_id`, `category_id`, unique pair). Uniqueness on `group_id` enforces FR-005.
- **Rationale**: A dedicated record keeps team state out of `users` and `groups` (no custom-field sprawl) and gives FK-level guarantees for the one-to-one links. Storing the converter supports the "record of the admin who converted it" in Key Entities.
- **Alternatives considered**:
  - *Custom fields on `users` and `groups`*: No foreign keys, no uniqueness, and loads cannot be indexed. Rejected.
  - *Reuse `category_groups`/`category_moderation_groups` for team categories*: Those tables grant group-level permissions and would couple team scope to moderation. Rejected; team categories only drive the picker and the team's post scope (FR-014, Assumptions "Team categories").

## 4. Membership and roles come from the existing group

- **Decision**: No new membership table. A writer is a `group_users` row for the team group; a manager is `group_users.owner = true` for that group. All team checks read these rows through one resolver (`TeamAccount` model methods used by the Guardian module).
- **Rationale**: FR-009 forbids a second list. `Group#add_owner` and the existing `group_users` flags already drive membership, requests, auto-membership by email domain and action logging (FR-010, FR-013). Reading the rows at request time satisfies "takes effect on next page load" (Assumptions) without a cache-expiry design.
- **Alternatives considered**: A `team_memberships` table synced from groups (two sources of truth; violates FR-009). A cached membership set in Redis (adds an expiry period the spec does not allow).

## 5. How a manager's browser acts as the team: a switched-session marker

- **Decision**: Add `team_account_switches` table keyed to `user_auth_tokens` (unique `user_auth_token_id`, `master_user_id` = manager, `team_account_id`), modelled on the existing `anonymous_mode_sessions` precedent. `UserAuthToken#user` resolves to the team account when a switch row exists, the same way it resolves to `impersonated_user` today. Switch and switch-back move the session by exchanging the token row, as `AnonymousModeSession.exchange!` does, so the login row and its device identity persist.
- **Rationale**: FR-034 and the Assumptions say switched sessions follow ordinary session lifetime and limits, not the shorter admin-impersonation limits. Admin impersonation uses `impersonated_user_id` and `impersonation_expires_at` with `ClearExpiredImpersonations`; reusing those columns would inherit the short expiry and the admin-only guardian check (`can_impersonate?`). A sibling table keeps the two concepts separate, and the anonymous-mode precedent already solves "one login, two personas, end the link when the login ends" via cascading foreign keys.
- **Alternatives considered**:
  - *Reuse `impersonated_user_id`*: Inherits impersonation expiry and admin-only rules; violates the spec's "Admin impersonation ... unchanged" and FR-034. Rejected.
  - *Separate login with a long-lived second cookie*: Two sessions to revoke, and the sessions list would show two devices (FR-035 needs one row showing "switched by"). Rejected.

## 6. Authentication refusal for team accounts

- **Decision**: Add a single predicate on `User` (team account, no password, no second factor, not sign-in-able), and enforce it in every authentication path that can create a session for an account: password login, email login link, OmniAuth/social login, and DiscourseConnect SSO. The refusal is the same error response those paths already return for suspended or inactive accounts. Also clear password, second-factor and sessions at conversion (FR-003).
- **Rationale**: FR-004 lists four methods; a predicate checked at each entry point is explicit and testable. Reusing the existing "cannot log in" response keeps client handling unchanged.
- **Alternatives considered**: Blanking the password hash only (leaves email links and SSO open); a single check inside `UserAuthToken` creation (misses flows that never create a token before failing, and would change error copy inconsistently).
- **Open item for tasks**: enumerate every entry point with `rg` during the first task so none is missed.

**Enumeration (T001).** Every path below creates or resumes a session (`log_on_user`, `login`, or `UserAuthToken` creation) or sets a password that would enable one. Each must refuse a team account.

| # | Entry point | Location |
|---|---|---|
| 1 | Password login | `SessionController#create` (`login_not_approved_for?` check, then `login`) |
| 2 | Passkey login | `SessionController#passkey_login` (line ~451, `log_on_user` via `login`) |
| 3 | Email login link | `SessionController#email_login` (line ~521) and `UsersController#email_login` (line ~1139) |
| 4 | Login code (email code, invite code) | `SessionController#login_with_login_code`, `#process_verified_invite_login_code` |
| 5 | One-time password link (`otp_` token) | `SessionController` one-time-password branch (line ~595) |
| 6 | Password reset, which sets a password and signs in | `UsersController#password_reset_update` and `#logon_after_password_reset` (line ~1096) |
| 7 | Account activation and confirm-email token | `UsersController#perform_account_activation` (line ~1252), `#confirm_email_token` (line ~1090) |
| 8 | Invite redemption for an existing user | `InvitesController` (line ~451) |
| 9 | Anonymous-mode toggle exchange | `UsersController#toggle_anon` (line ~1198) |
| 10 | OmniAuth and social login (`finish_login`, `LoginActivator`) | `Users::OmniauthCallbacksController#finish_login` (line ~438), `UserActivator` `LoginActivator` in `app/services/user_activator.rb` |
| 11 | DiscourseConnect SSO | `SessionController#sso_login` / `login_sso_user` (line ~387) and `lib/discourse_connect_base.rb` consumers; `redeem_invitation` path in the same action |
| 12 | Development-only `become` | `SessionController#become` (line ~163, non-production only) |
| 13 | Default current user provider | `lib/auth/default_current_user_provider.rb` `log_on_user` (line ~370) is the common sink. A guard here alone is not enough, because callers already have a session and redirect before it is reached |

Entry points 1 to 5 and 10 to 11 are FR-004's listed methods. Entries 6 to 9 and 12 are additional routes to a session and are covered by the same predicate. The refusal response must match `failed_to_login` (suspended) for the JSON login paths.

## 7. Posting as the team: acting user, not a new post path

- **Decision**: The post API and composer send an optional `team_account_id` with the normal post create request. The server resolves it through `TeamAccount` membership (writer or manager), then calls the existing `PostCreator.new(team_user, guardian: team_user.guardian, acting_user: writer, ...)`. `acting_user` already exists in `PostCreator` options (used for whisperer checks and notifications), so the writer is recorded as `acting_user` for attribution and the team account is the post author.
- **Rationale**: FR-016 requires the team to be "the author in every respect": post count, notifications from the team, team permissions and team rate limits (FR-017). Creating the post as the team user through the standard service gets all of those for free. Passing a guardian for the team keeps permission checks on the team account even where the writer could not post.
- **Alternatives considered**: A new `TeamPostCreator` duplicating validation and hooks (drifts from `PostCreator`); creating the post as the writer then reassigning `user_id` (skips permission and rate-limit checks and risks wrong counters). Rejected.

## 8. Attribution record

- **Decision**: New table `team_post_attributions` (`post_id` unique, `writer_user_id` nullable with `on_delete: nullify`, `team_account_id`, timestamps). Written in the same transaction as the post. `writer_user_id` is nulled only when the writer's user record is deleted, so attribution survives leaving the team (FR-018, US8 scenario 5).
- **Rationale**: Discourse has no existing "created on behalf of" column on `posts` that is reliable for this; `posts.user_id` is the team and must stay that way. A side table keeps the hot posts table unchanged and makes the "written by" read indexable.
- **Alternatives considered**: New `posts` column (touches the largest table and every post serializer); deriving the writer from the post's `Reviewable` or revision history (not reliable after approval or edits).

## 9. Review before publish

- **Decision**: Reuse the existing review queue. When a writer's team post would be published while `review_before_publish` is on, `PostCreator` routes the post to `ReviewableQueuedPost` (the same path as `ReviewablePost.queue_for_review_if_possible`), with `target_created_by` set to the team account and `created_by` set to the writer. Approval already calls `PostCreator.new(target_created_by, ...)`, so approval publishes under the team account and keeps the writer on the reviewable (FR-028). Managers' posts skip the queue (FR-026).
- **Rationale**: The queued-post machinery already models "submitted by X, published as Y", which is exactly the spec's queued team post. It also already handles rejection notifications (spec decision) and the review queue UI.
- **Alternatives considered**: A separate team queue (duplicates the review UI and its permissions, violates the "normal review-queue behaviour" decision in the spec). Rejected.
- **Approval-time check (spec decision)**: Approval runs `PostCreator` with the team account's guardian, so a closed topic or lost permission produces the existing refusal and leaves the reviewable pending (US5 scenario 8).

## 10. Editing a team post

- **Decision**: Keep `PostRevisor` as the editing path. The editor is the writer (`revise!(writer, ...)`), so `PostRevision.user_id` records the writer (FR-022). The edit permission check is extended in `PostGuardian#can_edit_post?` so a writer or manager of the post's team passes the normal edit rules, evaluated for the team account (time window, grace period, locks) per FR-021. The composer receives raw text only for team writers and managers (FR-023).
- **Rationale**: Reusing `PostRevisor` keeps edit-history, grace-period folding and edit-conflict behaviour as they are today (US4 scenarios 2 and 3; edge case on concurrent edits). Edits do not go through the review queue (FR-029), which `PostRevisor` already does for non-queued edits.
- **Open item for tasks**: `PostRevisor#should_create_new_version?` and `grace_period_edit?` compare against the last editor. Confirm that a writer editing a team post inside the grace period does not create a new revision when the previous editor was another writer; adjust only if needed, and cover it with a spec.

## 11. Access control for team data

- **Decision**: A new guardian module `lib/guardian/team_account_guardian.rb` included into `Guardian`, exposing `can_act_for_team_account?`, `can_manage_team_account?` (owner or staff), `can_see_team_post_writer?` (manager or staff), `can_switch_to_team_account?` (manager only), `can_edit_team_post?`. Callers use `user.guardian` shorthand per CLAUDE.md.
- **Rationale**: Discourse permissions are centralised in Guardian modules; putting every team rule in one module makes FR-040 to FR-043 auditable. The writer-visibility rule is a single predicate used by the serializer, the Team tab endpoint and webhook payload.
- **Alternatives considered**: Checks inline in controllers (scattered, easy to miss a path).

## 12. Services and business logic

- **Decision**: Put state changes in `Service::Base` services under `app/services/team_accounts/`: `Convert`, `Revert`, `UpdateSettings` (categories and review setting), `Switch`, `SwitchBack`. Controllers only parse params and render. Use the `discourse-service-authoring` skill when implementing.
- **Rationale**: CLAUDE.md requires business logic in services. Conversion and revert touch passwords, sessions, emails and logs, so transactional services with explicit contracts are the right shape.
- **Action logging**: Membership and role changes already log via `GroupActionLogger` (FR-013). Conversion, revert and review-setting changes use `StaffActionLogger` (SC-008).

## 13. Notifications: a Team tab and a combined badge

- **Decision**: Extend the existing notifications endpoint with an optional `team_account_id` filter that is permitted only for team writers and managers (FR-036, edge case: non-members get nothing). Marking read with that filter updates the team account's notifications (FR-037). The badge count sums personal and team unread counts (FR-038). Team notification emails go to `group.incoming_email` when present, otherwise to the team account's email (FR-039).
- **Rationale**: The notification pipeline already sends from the recipient user; using the team account as the recipient keeps title, excerpt and read state consistent with personal notifications.
- **Alternatives considered**: A separate team notification table (duplicates the notification pipeline).

## 14. API access

- **Decision**: No changes to the JSON:API Kit. Team posting, editing and reading use the existing post endpoints (create with `team_account_id`, update and show unchanged), gated by the Guardian rules above, for both session and API-key callers (FR-043). Webhook payloads include the writer only when the consumer's key has the matching scope (FR-042).
- **Constitution/CLAUDE.md check**: `CODEOWNERS` places `/lib/json_api_kit/` and related paths under `@Flink`. No Kit change is needed for this feature. If a later task finds that the Kit cannot express an endpoint this feature needs, stop and ask the engineer to contact `@discourse/dev-xp` as CLAUDE.md requires. Do not change the Kit.
- **Alternatives considered**: New JSON:API resources for team accounts (would require Kit changes owned by another team; the feature does not need them).

## 15. Mobile app connection

- **Decision**: Reuse `UserApiKey` and its push client flow. A manager who is switched into the team account connects the DiscourseHub app to the team account by creating a key for that account through the existing flow (`UserApiKey#has_push?`, `push_clients_for`). The key is owned by the team account, so team notifications reach the manager's phone (FR-032).
- **Rationale**: The spec's Dependencies section states the app already supports this flow; no new key type is needed.

## 16. Group deletion

- **Decision**: On group destroy, `team_accounts.group_id` is nulled through a foreign key with `on_delete: nullify`. Every posting, switching and team-data check requires `group_id` to be present, so a team with no group is disabled for those actions without deleting posts or attribution (spec edge case and Assumptions "Deleted team group").
- **Rationale**: A single nullable link makes "disabled" a data state the guardian can read, with no separate flag to keep in sync.

## 17. Frontend approach

- **Decision**: Build UI from ui-kit primitives (`d-*`) and FormKit per CLAUDE.md. Add: author picker in the composer (shown only in team categories for team members; FR-014), remembered last author per user and topic (FR-019, stored client-side with the draft or server-side in a user custom field; default is client-side to avoid a new table), team management section and Team tab on the group page, a "Switch to" item in the user menu for managers, a switched-session banner modelled on `frontend/discourse/app/components/impersonation-notice.gjs`, and a Team tab in the notification menu. Models for team data use WarpDrive per `discourse-warpdrive-models` if a new model is needed; otherwise plain REST via the existing ajax helper.
- **Rationale**: These are the spec's named surfaces (US1, US3, US6, US7, US8). The impersonation banner is the closest existing pattern for a "you are acting as someone else" notice.

## Summary of decisions

| # | Topic | Decision |
|---|---|---|
| 1 | Location | Core, not a plugin |
| 2 | Gating | Upcoming-change setting plus integer cap setting |
| 3 | Team record | `team_accounts` + `team_account_categories` |
| 4 | Membership | Existing `group_users` (owner = manager) |
| 5 | Switching | `team_account_switches` keyed to `user_auth_tokens` |
| 6 | Sign-in refusal | Predicate at each authentication entry point |
| 7 | Posting | `PostCreator` as team with `acting_user` = writer |
| 8 | Attribution | `team_post_attributions` side table |
| 9 | Review | Existing `ReviewableQueuedPost` |
| 10 | Editing | Existing `PostRevisor`, writer as editor |
| 11 | Access | New `TeamAccountGuardian` module |
| 12 | Logic | `Service::Base` services in `app/services/team_accounts/` |
| 13 | Notifications | Team filter on the existing endpoint |
| 14 | API | No Kit change; existing post endpoints |
| 15 | Mobile | Existing `UserApiKey` flow |
| 16 | Group delete | Nullable `group_id` with FK nullify |
| 17 | Frontend | ui-kit, FormKit, impersonation banner pattern |

No `NEEDS CLARIFICATION` markers remain.
