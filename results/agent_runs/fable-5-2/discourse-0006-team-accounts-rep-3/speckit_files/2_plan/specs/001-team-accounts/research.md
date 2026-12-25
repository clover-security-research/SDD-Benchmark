# Phase 0 Research: Team Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-23

Nobody was available to answer questions during planning. Every open point was resolved by reading the repository and choosing the option that satisfies the spec with the least new surface. Each decision below is final for this plan; the ones marked **Confirm** change something a reviewer might expect and should be confirmed by the engineering lead before `/speckit-implement`.

No `NEEDS CLARIFICATION` items remain in the plan's Technical Context.

---

## R1. Core feature, not a plugin

- **Decision**: Build in Discourse core (`app/`, `lib/`, `frontend/discourse/`), behind the `enable_team_accounts` site setting.
- **Rationale**: The feature has to change how a session resolves its user (`UserAuthToken#user`, `Auth::DefaultCurrentUserProvider`), what `log_on_user` accepts, how `PostCreator`, `PostRevisor`, `NewPostManager` and `Reviewable.viewable_by` behave, and which credential rows a user may own. None of these have plugin extension points strong enough to enforce "by any route" requirements (FR-005, FR-013, FR-036).
- **Alternatives considered**: A bundled plugin under `plugins/`. Rejected: it would need to monkey-patch the session provider and credential models, and a disabled plugin would reopen converted accounts' invariants.

## R2. Team account storage

- **Decision**: A new `team_accounts` table (one row per team account: `user_id` unique, `group_id` unique, `review_before_publish`, `converted_by_id`, timestamps) and a `team_account_categories` join table. `User has_one :team_account`, `Group has_one :team_account`. Reverting deletes the row and its categories; attribution rows (R9) keep the team's `user_id` and survive.
- **Rationale**: Two unique indexes enforce FR-007 in the database. A separate table keeps hot `users`/`groups` rows untouched and makes "is this a team account" one primary-key-indexed lookup. Deleting on revert makes every role check fail closed with no extra `reverted_at` condition to forget.
- **Alternatives considered**: A boolean on `users` plus custom fields (no integrity for the one-to-one group link); keeping reverted rows with `reverted_at` (every query needs the extra predicate, and re-conversion needs a partial unique index for no benefit).

## R3. Team roles are computed, never stored

- **Decision**: `TeamAccount#role_for(user)` returns `:manager`, `:writer` or `nil` from `group_users` (`owner` flag) at call time, after an eligibility check. Eligibility requires: feature enabled; the person is a human, active, approved (when the site requires approval), not suspended, not silenced, not staged, not an anonymous-mode shadow, not a team account; the person object is not an impersonated or switched identity (`is_impersonating` / `team_switch_manager` unset); the team account itself is active, not suspended and not silenced; and, when the team account is a moderator, the person is staff. The check lives in a new `TeamAccountGuardian` module mixed into `Guardian` (`lib/guardian/team_account_guardian.rb`). No caching beyond the request.
- **Rationale**: FR-012 forbids a second roster; FR-013 requires the role at the time of each action. `group_users` has unique indexes on `(group_id, user_id)` and `(user_id, group_id)`, so the check is one index lookup.
- **Alternatives considered**: Caching roles in Redis or on the session (stale after removal, violates FR-013); a `team_members` table (violates FR-012).

## R4. Switching uses a pointer on the manager's own session token — **Confirm**

- **Decision**: Add `team_switch_user_id` and `team_switched_at` to `user_auth_tokens`. `UserAuthToken#user` already resolves an impersonated user per request; it gains a second branch that resolves the team account when the pointer is set and the token's owner is still an eligible manager of that team (R3, plus the second-factor rule in R17). The resolved `User` instance carries `team_switch_manager` (the token owner), in the same way an impersonated user carries `is_impersonating`. The pointer has no expiry of its own. Switching back clears the pointer.
  - When the pointer no longer resolves (role lost, manager suspended, team reverted, feature off), the request that discovers it is refused with 403 `team_switch_ended`, the pointer is cleared, a `team_account_switch_ended` history entry is written, and the browser is told to reload. Later requests are the manager's own session. The request is refused, not silently re-run as the manager, so a reply typed as the team is never published under the manager's own name.
  - No `user_auth_tokens` row ever has `user_id` = a team account. `log_on_user` refuses team accounts outright (R6).
- **Rationale**: The spec lists "the existing session exchange used by anonymous mode" as the basis. In this repository that exchange (`AnonymousModeSession.exchange!`) issues a real token owned by the target account, retires the source cookie, and relies on the master/shadow credential lock in `User#lock_credential_identity`. For a team account that would create exactly what FR-005 forbids (a standing session owned by the team account) and would need every revocation path (`revoke_credentials!`, device list, strict logout, session-count limit) taught that such a token is really the manager's. With the pointer:
  - FR-040 "stops when the manager signs out of or loses all their own sessions" is automatic: the session *is* the manager's token.
  - FR-037 "switch back returns to the account they switched from and to no other" is structural: there is nothing else to return to.
  - FR-040 "same lifetime and remember-me behaviour" is automatic: cookie, rotation and `maximum_session_age` are untouched.
  - FR-013 is one check in one place, on every request.
- **Departure from the spec's Dependencies list**: the anonymous-mode exchange is not reused. This changes no functional requirement; `/speckit-analyze` will flag the wording and the Dependencies line can be corrected then.
- **Alternatives considered**: (a) Anonymous-mode style exchange with a `TeamSwitchSession` row — rejected above. (b) Reusing the impersonation columns — rejected: impersonation is admin-only, time-limited (`experimental_impersonation_time_limit_minutes`) and suppresses last-seen and credential issuance in ways FR-038/FR-040 do not want.

## R5. Mobile app connection made while switched

- **Decision**: Add `team_manager_user_id` to `user_api_keys`. A switched manager may authorise a user API key for the team account only through the existing authorisation flow and only with scopes from a fixed allowlist (`read`, `write`, `push`, `notifications`, `message_bus`, `session_info`). `one_time_password` is never allowed, because it converts a key into a browser session. The key is stored with `user_id` = team account and `team_manager_user_id` = the manager. On every use, `Auth::DefaultCurrentUserProvider` requires the recorded manager to be an eligible manager of that team; otherwise the key is revoked and the request refused. The resolved user carries `team_switch_manager`, so posts made through the app are attributed (R9) and FR-039 restrictions apply (R18). A user API key for a team account without `team_manager_user_id` never authenticates.
- **Rationale**: FR-041. Tying the key to the manager at use time means removal takes effect on the next request even if no cleanup job has run.
- **Alternatives considered**: Sending team pushes through the manager's own key (the app could not act as the team); a new token type (duplicates the device-auth flow).

## R6. Refusing direct sign-in and standing credentials

- **Decision**: Three layers.
  1. **Session chokepoint**: `Auth::DefaultCurrentUserProvider#log_on_user` raises `Discourse::InvalidAccess` for a team account, next to the existing anonymous-shadow check. `lookup_api_user` refuses an admin API key that names a team account as its user. `UserAuthToken.generate!` refuses a team account.
  2. **Credential models**: a `TeamAccountCredentialGuard` concern, included in `UserPassword`, `UserEmail` (non-placeholder addresses and secondary addresses), `UserSecondFactor`, `UserSecurityKey`, `UserAssociatedAccount`, `SingleSignOnRecord`, `EmailToken`, `EmailChangeRequest`, `ApiKey` (user-bound), `UserApiKey` (without a team manager), `McpOauthAuthorization` and `AnonymousUser` (as master), adds a validation that fails when the owner is a team account. This is what makes FR-005 and FR-039 hold "by any route", including plugins, the admin UI and API clients.
  3. **Entry points**: session, email-login, forgot-password, OmniAuth and DiscourseConnect flows return their existing generic failure for a team account and send no mail.
- **Rationale**: Controllers are many and plugins add more; the model layer is the only place where "no route" can be asserted and tested. The feature flag is not part of these guards: turning the feature off must not reopen an account that has no credentials (spec Edge Cases).
- **Alternatives considered**: Guardian-only checks (bypassed by any code path that does not call them).

## R7. Placeholder email address

- **Decision**: On conversion the primary address becomes `team-account-<user id>@team-account.invalid`, all secondary addresses are removed, and the address is kept after revert until an admin assigns a real one. `Email::Sender` already skips any recipient ending in `.invalid`. `Email::Receiver` rejects mail whose sender resolves to a team account or to a placeholder address. No notification email is generated for a team account (`NotificationEmailer` and digest/summary jobs skip it).
- **Rationale**: FR-004, FR-047, D8. `.invalid` is reserved (RFC 2606), matches the existing `@anonymized.invalid` precedent in `UserAnonymizer`, and is already undeliverable in the mail pipeline.
- **Alternatives considered**: The group's incoming address (rejected in spec D8); a null email (the `users`/`user_emails` model requires a primary address).

## R8. What conversion removes

- **Decision**: `TeamAccount::Convert` runs inside the account's credential lock (`User#with_credential_lock`) and one transaction. It removes: password; TOTP, backup codes, security keys and passkeys; associated accounts, DiscourseConnect record and external-ID links; user API keys and their push URLs; user-bound admin API keys (revoked); MCP OAuth authorisations (via the existing `revoke_connected_apps!`); email tokens and pending email-change requests; secondary emails; all `user_auth_tokens` (through the existing `revoke_credentials!`) and push subscriptions; and any anonymous-mode shadow link. It then writes the placeholder address, creates the `team_accounts` row and logs the action.
- **Rationale**: FR-003, D12. Reusing `revoke_credentials!`/`revoke_connected_apps!` keeps conversion aligned with what a password reset already revokes in this codebase, and the credential lock serialises it against a concurrent login.
- **Alternatives considered**: Deactivating the user (`active: false`) to block login — rejected: it also blocks posting and hides the account.

## R9. Attribution storage

- **Decision**: Two tables.
  - `team_post_attributions`: one row per post (`post_id` unique, `team_user_id`, `writer_user_id`, `approved_by_user_id`, `via`).
  - `team_post_edit_attributions`: one row per revision (`post_id`, `revision_number` unique together, `team_user_id`, `editor_user_id`).
  `posts.user_id`, `posts.last_editor_id` and `post_revisions.user_id` hold the team account, so every existing public surface (post stream, history, "last edited by", profiles, activity, counts, search, feeds, emails, exports) shows the team account without any change.
- **Rationale**: FR-048 to FR-050. Because the person is stored *only* in the new tables, a surface discloses the writer only if code is written to read those tables. Leaks require a positive act; they cannot happen by forgetting a filter.
- **Alternatives considered**: Storing the person as `last_editor_id`/revision `user_id` and masking in serializers (every existing and future serializer, feed, export and plugin would have to mask correctly); post custom fields (no integrity, visible to custom-field serializers).

## R10. Posting as the team

- **Decision**: `POST /posts` accepts an optional `as_team_account_id` (the team account's user id). When the key is present in the request, at all, the controller hands the whole request to `TeamAccount::CreatePost` (a `Service::Base` service) and never falls through to the ordinary path. The service:
  1. accepts only an allowlist of parameters (`raw`, `title`, `topic_id`, `category`, `tags`, `reply_to_post_number`, `image_sizes`, typing/composer timings, `locale`); anything else, including `archetype`, `target_recipients`, `whisper`, `created_at`, `skip_validations`, `no_bump`, `shared_draft`, `is_warning` and plugin-registered parameters, makes the contract fail;
  2. checks the role (R3) — one generic 403 for "not a team account", "not on the team", "reverted", "feature off", so the response is not an oracle (FR-023);
  3. checks that the person can see the topic or category as themselves (ordinary 404 otherwise);
  4. refuses personal messages;
  5. applies the per-person rate limit (R12);
  6. runs `NewPostManager.new(team_user, args.merge(team_writer: person))`, so the team account's own guardian, rate limits, slow mode, watched words and approval rules apply unchanged (FR-021, FR-024, FR-025);
  7. advances the *person's* draft sequence, not the team account's.
- **Rationale**: Reusing the endpoint means admin and user API key scopes, CSRF, request rate limits and the composer's create flow apply as they do today (FR-026). A dedicated service with an allowlist is how FR-022 ("whatever the team account itself could do" is *not* available) is enforced. Key-presence dispatch is what prevents a refused team post from being published under the sender's name.
- **Alternatives considered**: `Guardian` branch inside `can_create_post?` (would silently widen every other caller); the existing `posts_controller_create_user` modifier (replaces the user but applies none of the limits above); a separate `/team-accounts/:id/posts` endpoint (scoped API keys and the composer would need new plumbing, for no added safety once dispatch is by key presence).

## R11. Fail-closed attribution in `PostCreator` and `PostRevisor`

- **Decision**: `PostCreator` refuses to create a post authored by a team account unless a person is known: `opts[:team_writer]` (posting as the team, approval) or `user.team_switch_manager` (switched session, team app connection). On success it writes the `team_post_attributions` row in the same transaction. `PostRevisor` does the same for an editor that is a team account: it requires a person, forces a new version (`force_new_version`), and writes `team_post_edit_attributions` with the new revision number.
- **Rationale**: FR-030, FR-043, FR-048. Putting the rule in the two classes that every posting path goes through covers plugins, email-in, automation and future controllers. A path that cannot name a person produces an error, not an unattributed team post.
- **Alternatives considered**: Recording attribution in controllers (misses every non-controller path).

## R12. Per-person rate limit

- **Decision**: `TeamAccount::CreatePost` applies `RateLimiter` buckets keyed on the *person* with the same site settings that would govern their own posts (`rate_limit_create_post`, `rate_limit_create_topic`, and the new-user daily limits when they apply to that person), under separate bucket names (`team-create-post`, `team-create-topic`). These run in addition to the team account's own limits, which `PostCreator` applies as usual, and they run even if the team account is exempt.
- **Rationale**: FR-024, D4 ("the limit that person would have for their own posts"). No new setting.
- **Alternatives considered**: A new site setting for the per-person limit (more configuration with no requirement behind it).

## R13. Editing as the team

- **Decision**: `PUT /posts/:id` accepts `as_team_account_id` with the same key-presence dispatch, handled by `TeamAccount::RevisePost`. Policies, in order: role; the post is visible to the person as themselves (404 otherwise); `post.user_id` is the team account and the post is a regular post; on a review team the person is a manager (FR-033); the team account's own guardian allows the edit (edit time limit, locked post, slow mode). Allowed fields: `raw`, `edit_reason`, `original_text`, `image_sizes`, and — only for the first post of a topic started by the team account — `title` and `tags`. `category_id`, `reply_to_post_number`, `bypass_bump`, post type, wiki, ownership and plugin parameters are refused. The revision is made with the team account as editor and always creates a version (R11).
  - No "load source text as the team" route is added. A person who can see a post can already load its raw through the ordinary routes as themselves; a person who cannot see it gets nothing new (FR-027).
  - `Guardian#can_edit_post?` is **not** widened. `PostSerializer` gains `can_edit_as_team` (the team's user id) so the client can show **Edit** and open the composer in team mode. If `can_edit_post?` returned true, the ordinary edit path would save the edit under the person's name and reveal them publicly.
- **Rationale**: FR-027 to FR-030, FR-033, D3, D5, D6.
- **Alternatives considered**: Widening `can_edit_post?` (rejected above).

## R14. Review before publish

- **Decision**: A new reviewable type `ReviewableTeamPost < ReviewableQueuedPost`. Any queued post whose author is a team account is created as this type, whatever queued it: `created_by` = the person, `target_created_by` = the team account, and `payload["team_review_only"]` is `true` only when the team's own review setting is the sole reason.
  - Order in `NewPostManager#perform`: registered handlers and the site's default handler run first. If they queue the post, it needs **staff** approval (`team_review_only` absent). Otherwise, if the team has review on and the person is not a manager, it is queued with `team_review_only`. Otherwise it publishes.
  - Visibility (`Reviewable.viewable_by`, `Guardian#can_see_review_queue?`): staff as today; current eligible managers of the team for `team_review_only` items; nobody else. The category-group-moderator branch excludes this type (FR-034). The submitting person sees their own pending item in the topic through `TopicView#pending_posts`.
  - Actions: approve and reject only. The inherited "delete user", "reject and silence/suspend" actions target `target_created_by`, which is the team account, so they are not built.
  - Approval re-checks, at approval time: the team still exists; the approver is staff or a current manager; the team account's guardian allows posting in the destination; content validation runs (not skipped). On failure nothing is published and the approver sees the reason (FR-035, US6 scenario 7). The reviewable's existing optimistic `version` guarantees the approver approved the payload they saw. Editable fields are `raw`, `title`, `tags`; the destination is fixed.
  - Approval creates the post through `PostCreator` with `team_writer` = `created_by` and records `approved_by_user_id`. The "post approved" notification and the rejection message go to the person, not the team account.
  - Turning review off leaves queued items queued. Reverting rejects them with a reason and informs each writer (FR-010).
- **Rationale**: FR-031 to FR-036. A subtype isolates visibility and actions from ordinary queued posts, and making *every* queued team post this type means the writer's identity is never serialized to category moderators. Running site rules first means a manager can never approve content that site moderation would have held.
- **Alternatives considered**: Plain `ReviewableQueuedPost` with the writer in `payload` (payload is serialized to every reviewer of the category; inherited actions would offer to delete or suspend the team account); a separate queue UI (duplicates the review queue).

## R15. Team notifications

- **Decision**: `Notification::Feed` already accepts a second guardian (`viewer:`) and returns only notifications visible to both. The Team tab uses `Notification::Feed.new(team_user)` for managers and `Notification::Feed.new(team_user, viewer: person.guardian)` plus two extra predicates for writers: the notification has a topic, and that topic is not a personal message (so message invitations, group inbox summaries and topic-less notifications are excluded). List, unread totals and mark-read all use the same relation, so a writer cannot count or mark what they cannot list (FR-045, FR-046). Mark-read calls `Notification.read(team_user, ids)` after intersecting with that relation.
  - Live updates: when the team account's notification state changes, a content-free ping is published on a MessageBus channel restricted to the team group's user ids; each client refetches its own filtered totals.
- **Rationale**: FR-044 to FR-046, D9. Reuses the audited visibility query instead of writing a second one.
- **Alternatives considered**: Copying team notifications to each member (fan-out, and copies would outlive membership); publishing counts over MessageBus (counts differ per viewer and would leak).

## R16. "Written by" display and integrations

- **Decision**: `PostSerializer` adds `team_writer` (id, username, avatar) and `PostRevisionSerializer` adds `team_editor`, each included only when `scope.can_see_team_post_writer?(post)`: the viewer is staff, or has a current role on the post's team. Attributions are preloaded once per page in `TopicView`, and only when the viewer is staff or has any team role, so ordinary and anonymous page views run no extra query. `WebHookPostSerializer` (which runs as the system user) always excludes both. `web_hooks` gains `include_team_writer` (default false, admin-set); only for hooks with the flag does the delivery job add the writer to the payload (FR-051).
- **Rationale**: FR-049 to FR-051, D10. The visibility rule is independent of the group's member-list visibility.
- **Alternatives considered**: A separate endpoint per post for the writer (N requests per page).

## R17. Second-factor requirement

- **Decision**: A manager can switch only if their own account satisfies the second-factor policy that would apply to the team account: `enforce_second_factor` = `all`, or `staff` when the team account is a moderator. The same test is part of the per-request pointer check. A switched session is exempt from the "you must set up a second factor" redirect in `ApplicationController`, because the team account cannot have one and the manager has met the requirement.
- **Rationale**: FR-042. Without the exemption a switched manager would be trapped on a page that FR-039 forbids them to complete.

## R18. What a switched session cannot do

- **Decision**: Enforced for any principal that *is* a team account (switched browser session or team app connection), at three layers: the credential-model guard (R6); Guardian (`can_issue_independent_credentials?` false except the scoped app connection in R5; no username change, email change, self-delete, self-deactivate, anonymous mode, or `as_team_account_id` posting for another team); and the UI, which hides those controls. `with_authenticated_session` refuses team accounts so the anonymous-mode toggle cannot be reached. Logging out while switched ends the manager's login (the token), including under `log_out_strict`.
- **Rationale**: FR-039, FR-015, "Manager already switched" edge case.

## R19. Guards on the account and the group

- **Decision**: While a `team_accounts` row exists: `Guardian#can_delete_user?`, `can_anonymize_user?`, `can_merge_user?` and `can_grant_admin?` return false for the account, and `UserDestroyer`, `UserAnonymizer`, `UserMerger` and `User#grant_admin!` refuse it; `Group` validation refuses `public_admission: true` and a `before_destroy` refuses deletion (FR-006, FR-011, FR-017). Granting moderator stays allowed; the staff rule in R3 then applies on the next check. Suspending, silencing or deactivating the team account stays allowed and stops all acting for it.
- **Rationale**: Model-level rules cover the admin UI, the groups API (including the JSON:API groups resource) and plugins.

## R20. Logging

- **Decision**: New `UserHistory` actions, all listed under staff actions: `convert_to_team_account`, `revert_team_account`, `change_team_account_settings` (review flag and categories, with previous and new values), `team_account_switch`, `team_account_switch_back`, `team_account_switch_ended` (with the reason). For switch entries `acting_user` is the manager and `target_user` is the team account. While switched, `StaffActionLogger` appends the manager's username to the details of any staff action logged for the team account. Group member/owner changes already go through `GroupActionLogger`.
- **Rationale**: FR-055, US3 scenario 9. `UserHistory` is where impersonation is already logged, and staff can filter it.
- **Alternatives considered**: A dedicated switch-log table (a second place for staff to look).

## R21. Metrics

- **Decision**: Four admin reports under `app/models/concerns/reports/`: team posts per week; team posts by number of distinct writers; share of teams with review on; median time from submission to approval (from `ReviewableTeamPost` timestamps). They read the attribution and reviewable tables and expose no per-person data.
- **Rationale**: FR-056 with the existing reporting framework. SC-009 and SC-010 are survey/support outcomes and are not built.

## R22. Rollout flag

- **Decision**: Two plain site settings in `config/site_settings.yml`: `enable_team_accounts` (boolean, default `false`, `client: true`) and `max_team_accounts` (integer, default `10`, min `0`). Flipping the default at general availability is a one-line change.
- **Rationale**: FR-054 asks for an admin-editable site setting and an explicit cap.
- **Alternatives considered**: The upcoming-changes framework. It suits UI changes that roll out automatically; this feature changes who can act as an account and should only ever be turned on deliberately.

## R23. Frontend approach

- **Decision**:
  - `CurrentUserSerializer` adds `team_accounts` (per team: user id, username, name, avatar, role, category ids, review flag, whether the user may switch) and, when switched, `team_switch` (the manager's username). Both are absent when the feature is off or the user has no role. The `User` model's `Fields` interface and type test are updated in the same change, as the project requires.
  - Composer: `composer.ts` gains a tracked `postAsTeamId`, serialized on create and on edit as `as_team_account_id`. A new author-picker component built from ui-kit primitives is shown only when a team's categories include the composer's category and never for personal messages. The last choice per topic is kept in the browser's key-value store only.
  - Post stream: **Edit** is shown when `can_edit || can_edit_as_team`; a "written by" line is rendered when `team_writer` is present.
  - User menu: a **Team** tab class and list component next to the existing tabs; **Switch to @Team** entries in the profile tab; a switch banner component mounted where the impersonation notice is mounted today.
  - Group page: a `group.team` route and template; settings edited with FormKit.
  - Admin: convert/revert actions and a team section on the admin user page; the conversion flow is a two-step modal (choose group and categories, then the summary of FR-008 and confirm) built with FormKit and ui-kit.
- **Rationale**: Follows `CLAUDE.md` (ui-kit primitives, FormKit, BEM, translatable sentence-case strings, TypeScript for platform code with accurate types).

## R24. JSON:API Kit

- **Decision**: No change to the JSON:API Kit (`lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/api_changes/`) and no new Kit resources. New endpoints are conventional Rails controllers backed by services, like the endpoints they sit next to (`posts`, `notifications`, `groups`, `admin/users`).
- **Rationale**: `CLAUDE.md` reserves Kit changes for its owner. Nothing in this feature needs one: the group and user guards are model-level (R6, R19) and therefore already apply to writes that arrive through the existing Kit-backed groups resource. If implementation finds a Kit behaviour that must change, the work stops there and the engineer contacts `@discourse/dev-xp`.

## R25. Chat and other bundled plugins in a switched session

- **Decision**: The chat plugin's `can_chat?` returns false for a team account in this release. Posts created by other bundled plugins on behalf of the current user go through `PostCreator` and are attributed or refused by R11.
- **Rationale**: FR-043 requires everything "sent" while switched to record the manager; chat messages have no attribution store, and team chat is out of scope in the PRD. **Confirm** with the product manager.

## R26. Constitution

- **Finding**: `.specify/memory/constitution.md` is the unfilled Spec Kit template (placeholder principle names only). There are no ratified principles to gate against.
- **Decision**: The Constitution Check in `plan.md` gates on the repository's binding engineering rules in `CLAUDE.md` instead and records this substitution. Running `/speckit-constitution` is a separate step and was not done here.

---

## Verified repository facts used above

| Fact | Where |
|------|-------|
| `UserAuthToken#user` resolves an impersonated user per request and re-checks the guardian | `app/models/user_auth_token.rb` |
| `log_on_user` is the single place a browser session is created; it already refuses anonymous shadows | `lib/auth/default_current_user_provider.rb` |
| Credential lock and revocation helpers | `User#with_credential_lock`, `#revoke_credentials!`, `#revoke_connected_apps!` in `app/models/user.rb` |
| Mail to `.invalid` recipients is skipped | `lib/email/sender.rb` |
| Viewer-aware notification query | `app/queries/notification/feed.rb` |
| Queued posts, approval and visibility | `lib/new_post_manager.rb`, `app/models/reviewable_queued_post.rb`, `Reviewable.viewable_by` in `app/models/reviewable.rb` |
| Grace-period edits can skip a revision unless forced | `PostRevisor#should_create_new_version?` in `lib/post_revisor.rb` |
| Webhook post payloads are serialized as the system user | `app/models/web_hook.rb`, `app/serializers/web_hook_post_serializer.rb` |
| User API key scopes, including `one_time_password` | `app/models/user_api_key_scope.rb`, `app/controllers/user_api_keys_controller.rb` |
| Second-factor enforcement redirect | `app/controllers/application_controller.rb` |
| JSON:API Kit ownership | `CODEOWNERS`, `CLAUDE.md` |
