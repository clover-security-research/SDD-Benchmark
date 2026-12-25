# Research: Team Accounts

**Feature**: `001-team-accounts` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

No `[NEEDS CLARIFICATION]` markers were left in the spec, so Phase 0 resolves the
design questions the spec leaves open and the repository facts the design depends on.
Nobody was available to answer, so each decision below was made here. Each one is
recorded with its rationale and the alternatives rejected. Decisions marked **Confirm**
are the ones most worth a product or engineering review before build.

## Repository facts the design relies on

| Area | Existing mechanism (file) | Consequence |
|------|---------------------------|-------------|
| Session tokens | `UserAuthToken` with `user_id` (the logged-in person), `impersonated_user_id`, `impersonation_expires_at` (`app/models/user_auth_token.rb`) | A switched browser can be expressed as a token owned by the manager, pointing at the team account. |
| Admin impersonation | `Guardian#can_impersonate?` requires admin; `GlobalSetting.allow_impersonation`; `experimental_impersonation_time_limit_minutes` (default 15); `ImpersonatorConstraint` uses `is_impersonating` (`lib/guardian.rb`, `lib/impersonator_constraint.rb`) | Reusing these would be wrong for team switching (see D4). |
| Persona exchange | `AnonymousModeSession.exchange!` moves a token pointer to a successor token and retires the old one (`app/models/anonymous_mode_session.rb`) | Shows the repo already handles a second persona on one browser login; the switch design follows the same token-ownership principle. |
| Post creation | `PostsController#create` → `NewPostManager.new(user, params)` → `PostCreator` (`app/controllers/posts_controller.rb`, `lib/new_post_manager.rb`, `lib/post_creator.rb`). `PostCreator` already accepts `guardian:` and `acting_user:` options. | Posting as the team can run the existing pipeline with the team account as `user`. |
| Post-creation modifier | `DiscoursePluginRegistry.apply_modifier(:posts_controller_create_user, …)` in `PostsController#create` | Available, but core should resolve the author explicitly rather than rely on a plugin modifier (D5). |
| Review queue | `ReviewableQueuedPost` (`app/models/reviewable_queued_post.rb`); approval calls `PostCreator.new(target_created_by, …)`; `NewPostManager.post_needs_approval?` returns a reason symbol and is extensible with `add_handler` | Team review can reuse the queue; approval naturally publishes as `target_created_by`. |
| First decision wins | `Reviewable#perform` runs `increment_version!` and `validate_action!`, which raises `InvalidAction` when the action is no longer offered for a non-pending item (`app/models/reviewable.rb`) | Meets FR-029 without new locking code, to be confirmed by a concurrency spec (see risks). |
| Edit permission | `Guardian#can_edit_post?(post)` evaluates the current user against the post (`lib/guardian/post_guardian.rb`) | Calling it with the team account's guardian applies the team's time limit, grace and lock rules (FR-020). |
| Revision editor | `PostRevisor#revise!(editor, fields, opts)` accepts `guardian:` and sets `post.last_editor_id` / `acting_user` to the editor (`lib/post_revisor.rb`) | The writer can be recorded as editor while the team guardian decides permission (FR-019, FR-022). **Confirm** that the post-history view reads the editor, not only the author (see risks). |
| Group ownership | `group_users.owner` boolean; `Group#add`; `GroupHistory` and `GroupActionLogger` record membership changes (`app/models/group_user.rb`, `app/services/group_action_logger.rb`) | Managers = owners and writers = members with no new roster (FR-009). Membership features are unchanged (FR-010). |
| Group email | `Group#incoming_email` with validation (`app/models/group.rb`) | Team notification email routing (FR-041). |
| Notifications | `Notification.types`; unread counts exposed in `CurrentUserSerializer` (`app/models/notification.rb`, `app/serializers/current_user_serializer.rb`) | Team tab and badge extend existing notification reads. |
| Staff log | `StaffActionLogger` methods per action, `UserHistory` action enum (`app/services/staff_action_logger.rb`, `app/models/user_history.rb`) | Add conversion, reversion and review-setting entries (FR-046). |
| Feature rollout | Upcoming-changes framework: `upcoming_change:` block in `config/site_settings.yml` (see `.skills/discourse-upcoming-changes`) | Satisfies FR-045 (admin-editable, off in beta, on at GA). |
| Stack | Ruby on Rails (`Gemfile.lock`), Ember `~7.3.0` with `.gjs/.gts` components (`frontend/discourse/package.json`), QUnit and RSpec | Plan uses the repo's own stack. |
| Repo rules | `CLAUDE.md`: services for business logic (`Service::Base`), ui-kit primitives, FormKit, BEM, migrations per `.skills/discourse-migration`, `bin/lint --fix` before hand-off | Applied in the plan (see Constitution Check in `plan.md`). |
| JSON:API Kit | Owned by the Flink team per `CODEOWNERS` | Not used and not changed by this feature. No framework change is needed, so no Kit approval is required. |
| Constitution | `.specify/memory/constitution.md` is still the unfilled template | No constitution gates exist. The repo `CLAUDE.md` rules are used as the gate set instead. |

## Decisions

### D1. Placement: core application, behind an upcoming-change flag
- **Decision**: Implement in core (`app/`, `lib/`, `config/`, `frontend/discourse/app/`), not in a plugin. Gate the whole feature with one `upcoming_change` site setting (`enable_team_accounts`, status `beta`, hidden from the client only where the upcoming-change rules say so).
- **Rationale**: The feature changes core login, session, posting, guardian, notification and group-page behaviour. A plugin would need hooks in the login refusal, token lookup and `NewPostManager` paths that core does not expose. The upcoming-change flag gives the admin-editable switch FR-045 requires.
- **Alternatives considered**: A plugin with its own settings (rejected: it would need several new core hooks and would be harder to make a guaranteed sign-in refusal). A hard-coded flag with no admin control (rejected: FR-045).

### D2. Team account identity: keep the existing user row, add a link table
- **Decision**: A team account is the existing `users` row. A new `team_accounts` table links one `user_id` to one `group_id` (both unique), and holds `review_before_publish`, `converted_by_id`, and timestamps.
- **Rationale**: FR-002 and SC-009 require the identifier, username, history, badges and staff status to be unchanged. A new user row would break all of these.
- **Alternatives considered**: A new "team" user type column on `users` (rejected: it would mix a type flag into every user query and still need a link to the group). A separate team table with its own identity (rejected: it would duplicate posts and notifications).

### D3. Sign-in refusal at every entry point, plus a model predicate
- **Decision**: Add `User#team_account?` (true when a `team_accounts` row exists). Refuse sign-in when it is true at every path: password login, email login codes, one-time password, password reset redemption, social/OAuth callbacks, and SSO login. Conversion removes `UserPassword`, `user_second_factors`, security keys and `UserAuthToken` rows for the account. Associated social accounts are **not** deleted: they are refused at the login gate, so a revert restores them (FR-004, edge case "old password-reset or social link").
- **Rationale**: Removing only the password would leave email login, social login and SSO working (FR-004). Refusing at the gate keeps revert possible without data loss.
- **Alternatives considered**: Delete all associated accounts (rejected: data loss on revert, and FR-002 keeps identity). Refuse only in `SessionController#create` (rejected: misses the email, social and SSO paths).
- **Confirm**: The exact list of entry points must be enumerated by the implementer and each one covered by a request spec (see risks).

### D4. Switching: a token owned by the manager, with a dedicated pointer column
- **Decision**: Add a nullable `switched_user_id` (indexed where not null) to `user_auth_tokens`. A switched browser is the manager's own token (`user_id` = manager) with `switched_user_id` = team account. `UserAuthToken#user` returns the switched team account when the pointer is set and the manager still passes the team-manager check, otherwise the manager. Lifetime, "remember me", session count limit and last-seen behaviour are the token's normal ones; no `impersonation_expires_at` is used.
- **Rationale**:
  - FR-036 needs the session list to show the manager as the starter: `user_id` already does this.
  - FR-035 needs the normal lifetime rules: the impersonation expiry (15 minutes, experimental) would break them.
  - FR-037 needs a per-request re-check: `UserAuthToken#user` runs on every request, so removing the manager's ownership takes effect on the next request.
  - Reusing `impersonated_user_id` would tie team switching to `Guardian#can_impersonate?` (admin-only), `GlobalSetting.allow_impersonation`, and the 15-minute limit. It would also set `is_impersonating`, which `ImpersonatorConstraint` treats as admin-level access to admin routes.
- **Alternatives considered**: Sign in to the team account with its own token (rejected: violates FR-004). Reuse impersonation fields (rejected above).

### D5. Admin privilege while switched
- **Decision**: Do not allow admin accounts to be converted (the admin accounts are refused with a clear message). Moderator and other staff accounts keep their staff status (FR-002). A switched session never sets `is_impersonating`, so `ImpersonatorConstraint` and admin-only routes stay closed. Admin-only checks (`current_user.admin?`) therefore stay false for the switched session.
- **Rationale**: Without this, a manager who switches into an admin team account gains admin powers through a team role. Moderator status is kept as the spec requires. The spec is silent on admins, so this is a judgement call.
- **Confirm**: Product should confirm that admin accounts cannot be converted and that moderator-level powers are intended to carry over while switched.

### D6. Posting as the team: the team account is the author, the writer is recorded for attribution
- **Decision**: On `POST /posts` (and new-topic creation through the same path), when the request names a team account as author, `TeamAccounts::ResolveAuthor` checks that the requester is a live writer or manager of that team (group membership checked on each request) and that the topic's category is a team category (FR-013). If so, `NewPostManager` / `PostCreator` runs with `user` = team account and the team account's own guardian and rate limiters (FR-014, FR-015, FR-016). The writer is recorded in a `team_post_attributions` row (`post_id` unique, `team_account_id`, `writer_user_id`) (FR-018). `acting_user` is not used for attribution, to avoid changing the meaning of `acting_user` in the whisper and history paths.
- **Rationale**: The existing pipeline then handles counts, notifications, slow mode, permissions and rate limits as the team account (FR-014 to FR-016). A separate attribution table is queryable and clearly scoped to team posts (Key Entity "Team post attribution").
- **Alternatives considered**: Reuse the `posts_controller_create_user` modifier from a plugin (rejected: it is an extension point, not core behaviour, and does not do the membership and category checks). Store the writer in a post custom field (rejected: no index, awkward for the team tab and attribution queries).
- **Client detail**: The author choice is kept in the browser per topic (A-03). No server record.

### D7. Review before publish: reuse the reviewable queue
- **Decision**: Add a `team_review` reason to `NewPostManager.post_needs_approval?` (checked before `:skip`). It applies when the author is a team account, `review_before_publish` is on, and the writer is not a manager of the team. The queued item is a `ReviewableQueuedPost` whose `target_created_by` is the team account (so approval publishes through `PostCreator` as the team, FR-027), and whose `created_by` is the writer (FR-028, Key Entity "Queued team post"). Managers are not queued (FR-026). Staff can always act on the item, which covers the no-owner fallback (A-08). Reject notifies the writer (`created_by`) instead of the team account. Penalty actions (silence, suspend) are not offered for team-targeted items.
- **Rationale**: The queue, its UI and its permissions already exist. Approval reuses `perform_approve_post`, so the post is published "at the time of approval" (FR-027). Penalties are withheld because a writer's mistake should not silence or suspend the whole team account.
- **Alternatives considered**: A new queue table (rejected: duplicates `reviewables`, its UI and its audit trail). Holding the post in a draft-like state (rejected: it cannot be approved by others and loses the post-creation path).
- **Confirm**: Whether team-targeted items should hide penalty actions (decided here as yes).

### D8. Editing as the team
- **Decision**: Add `Guardian#can_edit_team_post?(post)`, which returns true when the post has a team attribution row, the viewer is a live writer or manager of that team, and `Guardian.new(team_account).can_edit_post?(post)` is true. Edits run through `PostRevisor#revise!(writer, fields, guardian: team_account.guardian)`, so the team's time limit, grace period and lock rules apply (FR-020) and the writer is recorded as the editor (FR-022). Edit permission does not look at the current category (FR-023). Queued review does not apply to edits (FR-030, FR-031).
- **Rationale**: Reuses the existing `PostRevisor` `guardian:` option. The team guardian decides permission and the writer is recorded as the editor.
- **Confirm**: Revision display must show the editor (writer) to managers and staff, not only the author. See risks.

### D9. Team categories: a join table, no new ACL
- **Decision**: `team_account_categories` (`team_account_id`, `category_id`, unique pair) lists the categories where writers may choose the team as author. Permission to post and see in those categories stays with the team account's own groups and trust level (FR-016 and the "closed topic or restricted category" scenario).
- **Rationale**: The spec says the team account's own permissions decide, so the team category is only an author-choice allow-list, not a grant. An ACL target would add a permission model the spec does not ask for.
- **Alternatives considered**: `AccessControlList` target per team (rejected: the ACL framework is for owner/permission targets, and this feature needs no ownership model beyond the group). Adding the team account to category groups (rejected: it would change everything the account can do, not just authoring).

### D10. Switching flow and endpoints
- **Decision**: Managers only (FR-032). Web: a "Switch to [team]" item in the user menu, shown to managers of the team. A switched browser shows a persistent banner naming the team with a switch-back control (FR-034). Switch-back returns the manager's own token (`switched_user_id` cleared). Switching to another team first returns to the manager's own account (edge case). Mobile: a manager can connect the team's mobile app while switched; the connection is recorded against the team account, using the existing user API key mechanism (FR-033). Mobile switching is the last phase because it needs the most new work.
- **Rationale**: Keeps one switched session per browser, which the spec requires, and reuses the token model from D4.
- **Alternatives considered**: A separate switched cookie (rejected: a second session store to keep in sync with revocation and remember-me). Client-only switching (rejected: the server must attribute actions to the team account).

### D11. Team notifications, badge and email
- **Decision**: The Team tab lists `Notification` rows for the team account, filtered to teams where the viewer is a live writer or manager (FR-038, FR-005). Marking read applies to the team's notification, so it is read for every member (FR-039). The menu badge adds team unread counts to the viewer's own unread count, computed in one query over the viewer's teams (FR-040). Team notification email goes to the group's `incoming_email` when set, and is suppressed otherwise, never to individual writers (FR-041).
- **Rationale**: Reuses the existing notification model and the serializer's unread count. Routing email to the incoming address matches the no-reply/incoming-email replacement in FR-003.
- **Confirm**: Suppressing email when no incoming address is configured is a judgement call. The spec's "goes to the incoming email if one is configured" reads as "not sent otherwise".

### D12. Attribution and visibility
- **Decision**: "Written by" under a team post, and the writer on each revision, are visible to managers and staff only (FR-042, FR-043; A-01). The team group's Team tab lists writers, managers, team categories, the review setting and recent team posts; writer names on the posts are shown to the same people. Serializers add the writer only when the viewer passes the check, and topic post streams preload attributions to avoid N+1 queries.
- **Rationale**: The spec resolves the PRD conflict to the stricter reading (A-01). A preload keeps topic loads flat.

### D13. Membership changes
- **Decision**: No new roster. Writers are members and managers are owners of the team group. Every permission check reads group membership live, so a removal takes effect on the next request (FR-011, SC-006). Existing features (add from group page, membership requests, free join/leave, email-domain auto-join) are used unchanged (FR-010). Owner changes and membership changes are recorded in the group's existing history (FR-047). **Confirm** during build that `GroupHistory` records owner promotion and demotion, not only membership add and remove.

### D14. Conversion, reversion and the cap
- **Decision**:
  - Conversion (`TeamAccounts::Convert`) is one transaction. It checks admin rights, rejects admin accounts (D5), checks the group is not already linked (FR-005), and checks the cap (FR-008). The cap check and insert run under a transaction-scoped advisory lock so two admins cannot exceed it.
  - The cap is a site setting `team_accounts_max_count`, default 10.
  - "Create a new team group" makes a group named `support-team`. If that name is taken, the admin must pick an existing group, and the conversion asks for a different choice rather than renaming.
  - Reversion (`TeamAccounts::Revert`) ends all switched sessions, rejects the team's pending queued posts with writers notified (edge case), removes the team row, and requires a new email address (validated as a normal account email). It then sends a password reset to that address (FR-006, A-15).
  - A team account cannot be deleted while linked. Deletion is refused until it is reverted, so posts are not orphaned (decision, not in the spec).
- **Rationale**: The advisory lock is the simplest race-free cap, and reverting before deleting keeps the audit trail.

### D15. Audit
- **Decision**: New `StaffActionLogger` methods for conversion, reversion and review-setting changes (FR-046), following the existing `log_*` conventions. Each records the admin and the team account.

## Risks and open items

1. **Login refusal coverage** (D3): every auth path must be enumerated and tested. Missing one lets a converted account sign in. Mitigation: one predicate in the shared gate, plus a request spec per path.
2. **Revision editor** (D8): if post history reads only the post author, revisions made by writers would show the team, not the writer. Verify in `PostRevisor` and `PostRevision` during build; if needed, record the writer in `team_post_attributions` per revision.
3. **Approval penalties** (D7): withheld for team items by design. Confirm the reviewable action builder hides them.
4. **First-decision race** (FR-029): relies on `Reviewable` versioning. Needs a concurrency spec with two approvals.
5. **Mobile switching** (D10): the largest unknown. Scoped as the last phase, with its own tasks.
6. **Staff account privilege** (D5): confirm with product.
7. **Upcoming-change registration**: the flag must follow the upcoming-changes rules (status, impact, audience) and the translation rules.
8. **Constitution**: unfilled template, so no principle-level check was possible. The repo `CLAUDE.md` rules were applied instead.
