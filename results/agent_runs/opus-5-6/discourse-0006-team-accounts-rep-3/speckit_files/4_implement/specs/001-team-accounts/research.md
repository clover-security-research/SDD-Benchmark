# Research: Team Accounts

**Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Findings come from reading this checkout (Rails 8.1, Ruby 4.0, Ember/Glimmer). Nobody was available for questions, so every unknown was decided here. Decisions marked ★ should be confirmed by an engineering lead before implementation.

## R1. Core or plugin

- **Decision**: Build in core, behind `enable_team_accounts` (default `false`).
- **Rationale**: The feature changes authentication (`lib/auth/default_current_user_provider.rb`), `Reviewable.viewable_by`, `PostCreator`, `PostRevisor`, `Email::Receiver` and automatic group membership. None has a plugin hook strong enough for a security boundary.
- **Alternatives considered**: A bundled plugin. It would need monkey patches in the login path, and disabling the plugin would make team accounts sign-in-able again (the spec requires them to stay closed when the feature is off).

## R2. Who owns a switched session ★

- **Decision**: The team account never owns a credential. Switching attaches a `team_account_sessions` row to the **manager's own** `user_auth_tokens` row. `UserAuthToken#user` resolves to the team account while that session is live. This is the pattern `impersonated_user_id` already uses.
- **Rationale**:
  - It gives a testable invariant: no active row in any credential table has the team account as its owner (FR-004, FR-006).
  - Password reset, "sign out everywhere", suspension and token expiry already act on the manager's rows, so they end the switched session for free (FR-043). Lifetime and "remember me" are identical.
  - Switching back clears one column. A copied cookie then resolves to the manager, never the team.
- **Alternatives considered**:
  - A second token owned by the team account plus a stored "return" token (as `AnonymousModeSession` does). Revocation would have to be linked by hand across two users, and one missed path leaves a removed manager signed in.
  - Reusing admin impersonation. It is time-limited, admin-only and has different audit rules.

## R3. Ending a session when the role is lost

- **Decision**: Evaluate the role on every request that carries a `team_account_session_id`, in the current-user provider, with one query. If it fails, stamp `ended_at` and resolve **no user** for that request. Do not fall back to the manager.
  - XHR, API and MessageBus requests get 403 with `error_type: "team_session_ended"`. The cookie is kept.
  - A full HTML page load detaches the session and renders as the manager, with a notice.
  - `DELETE /team-accounts/session` works in the ended state.
- **Rationale**: Falling back silently would publish a reply typed in a stale `@Support` tab under the manager's own name, which is the exposure G2 exists to prevent. Stamping `ended_at` stops a re-added manager from reviving an old session.
- **Residual risk**: A MessageBus long poll already open when the role is lost can deliver for up to `long_polling_interval` (25 s). The role-change hook publishes to the session's channel so normal clients disconnect at once. The next poll is refused.
- **Alternatives considered**: Only deleting sessions from group-change callbacks. `GroupManager#remove` uses `delete_all` and `GroupOwnerManager` uses `update_all`, so model callbacks do not run. Hooks are used only for prompt cleanup, never as the control.

## R4. Stale tabs

- **Decision**: The client sends `Discourse-Acting-User-Id` with every logged-in XHR. If it differs from the resolved user and either one is a team account, the server refuses with 409 `acting_user_changed`, and the client offers a reload.
- **Rationale**: The cookie is shared by all tabs. After switching in one tab, another tab would otherwise post under the wrong identity. The header is a safety check, not an authorization input, and its absence is allowed.
- **Alternatives considered**: Broadcasting a reload to other tabs only. It is racy and fails for suspended tabs.

## R5. Blocking every sign-in method

Every issuer of access was listed. Two layers are used.

**Layer 1: login and lookup choke points**

| Path | Guard |
|---|---|
| `DefaultCurrentUserProvider#log_on_user` and `CurrentUser#log_on_user` | Raise `InvalidAccess` for a team account, next to the existing `anonymous_shadow?` check. Covers password, email link, login code, passkey, OAuth, SSO, invite, activation and OTP logins. |
| `UserAuthToken` lookup (`with_login_id`) | Left join to active `team_accounts` in the compiled statement. A token whose *owner* is a team account never resolves. This closes the race between a login in flight and conversion, with no extra round trip. |
| Admin API key with `Api-Username: support` (or id, or external id) | Refuse after `lookup_api_user`. Callers must act as a person and use the team endpoints (FR-024). |
| User API key, shared session key | Refuse if the owner is a team account. The shared-session binding includes the team session id, and is re-validated on read. |

**Layer 2: credential creation**. A `RejectsTeamAccountOwner` model concern adds an `on: :create` validation to `UserPassword`, `UserSecondFactor`, `UserSecurityKey`, `UserAssociatedAccount`, `SingleSignOnRecord`, `Oauth2UserInfo`, `ApiKey`, `UserApiKey`, `McpOauthAuthorization`, `EmailToken`, `EmailChangeRequest`, `EmailLoginCode` (by email) and secondary `UserEmail`. `UserPassword` also refuses updates.

- **Rationale**: Layer 1 stops sessions. Layer 2 stops credentials from being planted that would work after a revert.
- **Note**: `Developer.configured_email?` can grant admin at login. Conversion replaces the email and logins are blocked, so this cannot apply. `User` also validates that a team account is not `admin` (FR-003), and `Guardian#can_grant_admin?` returns false.

## R6. Credentials in a switched session

- **Decision**: Treat `team_session?` like `is_impersonating` in every place that manages credentials: `Auth::SessionConfirmation.browser_token`, `UsersController` (confirm session, second factor, passkeys, email, password, associated accounts, delete), `UsersEmailController`, `McpOauthAuthorizationsController`, `UserApiKeysController`, `toggle_anon`, and impersonation. Also refuse `SessionController#sso_provider`: vouching for the team to another site would outlive the role.
- **Exception**: The mobile app connection (R7).

## R7. Mobile app

- **Decision**: From a switched browser session, `UserApiKeysController#create` may issue a key only when the requested scopes are a subset of `notifications, session_info, push, one_time_password`, and the redirect or push URL is one the site already allows. The key's `user_id` is the **manager**, with a `team_account_session_id` of kind `app`. The provider resolves it to the team account after the R3 check.
  - Replacing a client's old key is scoped to the same session kind, so connecting the team does not disconnect the manager's personal app connection.
  - `UserApiKey.push_clients_for(team_user)` selects keys through live team sessions and re-checks the role at delivery.
  - A one-time password issued this way records the team session. Redeeming it logs on the **manager** and attaches a new switched session, or fails if the role is gone.
  - `UserApiKey::DeviceAuth` (the device-code flow) is refused while switched.
- **Dependency**: A DiscourseHub release. The server contract is in [contracts/sessions.md](./contracts/sessions.md). Web work does not wait for it.

## R8. Moderator powers in a switched session

- **Decision**: When the manager is not staff and the team account is a moderator, the `User` instance built for the request is marked `suppress_staff`. On that instance only:
  - `moderator` and `moderator?` return `false` (so `staff?` does too).
  - `belonging_to_group_ids`, `secure_category_ids`, `whisperer?` and `category_group_moderator?` ignore the automatic `moderators` and `staff` groups.
  - The database row and other loaded instances are untouched, so the public badge remains (FR-041).
- **Raw SQL**: Several queries join `group_users` on the user id and would bypass this. Each must use a shared `GroupUser.effective_for(user)` helper, which adds nothing for ordinary users:
  - `app/models/topic.rb` (`PRIVATE_MESSAGES_SQL_GROUP`, the allowed-group `EXISTS` near line 367, and message archived)
  - `app/models/user_action.rb` (126, 482), `app/models/topic_tracking_state.rb` (431), `app/models/private_message_topic_tracking_state.rb` (56), `app/models/category.rb` (521)
  - `lib/topic_query/private_message_lists.rb` (258, 305), `lib/topic_query.rb` (167, 1256)
  - `lib/guardian.rb` (`category_group_moderator_scope`), `lib/guardian/user_guardian.rb` (350), `app/queries/notification/feed.rb` (`visible_group_inbox`)
  - Found by the search in T143 and changed too: `app/models/group.rb` (visible, members visible, mentionable and messageable groups), `app/models/tag.rb` (`pm_tags`), `app/models/post.rb` (`private_posts_for_user`), `app/models/topic.rb` (`allows_user?`, used by `can_see_topic?`), `lib/guardian/group_guardian.rb` (`can_see_group_messages?`), `lib/guardian.rb` (group membership checks), `lib/latest_posts_query.rb`, `lib/topics_bulk_action.rb`, `lib/group_directory_query.rb`, `app/serializers/group_show_serializer.rb`, `app/controllers/presence_controller.rb`, and the bundled plugins `discourse-ai` (semantic search), `discourse-assign` (assigned messages, assignable groups), `discourse-data-explorer` (bookmarkable queries) and `discourse-events` (private events, livestream channels)
  - `AccessControlList.matching_user` reads `user.belonging_to_group_ids`, which is already suppressed on the instance, so it needs no change
  - `User#group_ids` is overridden as well, because it does not go through `User#groups`
- **Users loaded again by id**: Code that only receives a user id would bring the powers back. During a request, `TeamAccount::Current.load_user(id)` loads the current user with the suppression (oneboxes, hashtags and mentions), and `Hijack` carries `TeamAccount::Current` over to the thread that finishes the response. Work that goes on after the request, such as the replies of AI agents, cannot tell which manager asked, so it calls `User#suppress_staff_powers_of_team!` and does without the powers for everyone. Found by the security review (T179).
- **Verification**: A sweep spec signs in as a suppressed manager and requests messages to `@moderators`, a staff-only category, a whisper, deleted posts, flags and `/review`.
- **Alternatives considered**: Removing the moderator flag at conversion (breaks FR-002), or refusing to switch for non-staff managers (breaks User Story 7).

## R9. Posting and editing as the team without switching

- **Decision**: New endpoints and services, not a `post_as` parameter on `POST /posts`.
  - `TeamAccounts::Posts::Create` and `TeamAccounts::Posts::Update` check the **person's** right to read first, then run `NewPostManager` or `PostRevisor` with the **team user**.
  - Parameters are an allowlist: `raw`, `title`, `category_id`, `tags`, `topic_id`, `reply_to_post_number`, `locale`, `image_sizes`, `edit_reason`, typing durations, `draft_key`. Whisper, `no_bump`, `is_warning`, `shared_draft`, `visible`, `archetype`, recipients, `created_at`, `skip_validations`, `import_mode`, `embed_url` and plugin parameters are rejected with 400.
- **Rationale**:
  - `PostsController#create_params` consults `current_user` and `guardian` for staff-only options. Mixing two identities there invites a confused-deputy bug.
  - A new route is not matched by any existing granular admin API scope, so existing narrow keys gain nothing (FR-024). A `write` user API key works, a `read` one does not. The `GET` source endpoint also explicitly requires a write-capable credential.
  - Topic edits in the composer are two requests today (`PUT /t/...`, then `PUT /posts/...`). A held edit must be one unit, so one endpoint takes text, title, tags and category together.
- **Order of checks** (each failure before step 4 is an indistinguishable 404):
  1. Feature on, person's role on this team, person eligible (R10).
  2. Target is not a personal message.
  3. The person can see the topic, the post being edited or replied to, and the category.
  4. Create: category is a team category. Edit: post's author is the team account.
  5. The team account may create or edit (its own guardian).
- **Clarification of FR-025**: "any team post in a team category" still requires that the person can read it, because FR-023 forbids conferring visibility of private, hidden or deleted content.

## R10. One eligibility rule

- **Decision**: `TeamAccount::Policy` answers `writer?(user)`, `manager?(user)` and `switchable_by?(user)`. All callers use it: endpoints, provider, serializers, feeds, publishers. It requires: feature enabled; account active, not reverted, not suspended or silenced; `group_users` row (with `owner` for managers); the person human, active, approved, not staged, suspended or silenced, not impersonated, not an anonymous shadow, and not itself a team account; site second-factor requirement met.
- **Second factor**: `should_enforce_2fa?` skips JSON and API requests, so it cannot be relied on. The policy checks `enforce_second_factor` against `has_any_second_factor_methods_enabled?` directly, keeping only the documented external-login exemption for browser sessions. In a switched session `should_enforce_2fa?` evaluates the manager.
- **Caching**: `TeamAccount` ids are cached per process for display (is this author a team?). Authorization always queries.

## R11. References that could leak content through the team account

- **Decision**: Before accepting text, `TeamAccounts::Action::CheckReferences` resolves local topic and post links, category and tag hashtags, and secure uploads. If the team account can see the target and the person cannot, the submission is refused with a generic message naming only what the person typed.
- **Rationale**: Cooking uses `last_editor_id` (`Post#markdown_options`) and `Oneboxer.local_topic` checks the cooking user's access. A writer could otherwise paste a link to a topic only the team can read and see its title and excerpt in the result.
- **Alternatives considered**: Cooking as the writer. Posts are re-cooked later as the last editor, so the leak would return on rebake.

## R12. Attribution

- **Decision**: A separate `team_account_contributions` table. `posts.user_id`, `posts.last_editor_id` and `post_revisions.user_id` always hold the **team account**.
- **Rationale**: Every existing surface (history, last editor, notifications, search, exports, feeds, plugins) then shows the team by default. The writer is visible only where code deliberately reads the new table. This is safer than hiding a real id in dozens of serializers (FR-052).
- **Recording**: `PostCreator` and `PostRevisor` write the row inside their own transaction from `TeamAccount::Current.actor` (an `ActiveSupport::CurrentAttributes`, already used in this codebase). It is set by an `ApplicationController` around-action in switched sessions, and by the services for delegated posts and approvals. This covers every path, including small actions and title edits.
- **No actor**: If a team post is created outside a request (automation, scheduled job), a row is stored with `source: automated` and no person. `PostMover` copies the original rows when it recreates a first post.
- **Site moderation**: If ordinary rules queue a team post (`NewPostManager#enqueue`), the row is stored with `reviewable_id` and no `post_id`, then completed on approval. The writer is never put in the reviewable payload, which category moderators and webhooks can see.
- **Visibility**: `Guardian#can_see_team_attribution?(team_account)` is true for human staff and current managers, and for staff only after a revert. The system user is excluded because webhooks and jobs serialize with its guardian. A writer sees `written_by_you` on their own posts.
- **Deleted users**: `user_id` has no foreign key and is kept, displayed as "deleted user". `UserMerger` rewrites it.

## R13. Holding submissions for review

- **Decision**: New `team_account_submissions` table, with a `ReviewableTeamSubmission` whose `target` is the submission. Submissions are immutable.
- **Rationale**:
  - `ReviewableQueuedPost` cannot be reused: it handles only new posts, offers penalty and delete-user actions, lets reviewers edit the text, shows items to category moderators, and lists them on the author's activity page.
  - `reviewables` has a unique `(type, target_id)` index, so targeting the post directly would allow only one held edit per post, ever.
- **Review check**: The hold happens in the service, before `NewPostManager`, so the moderator exemption (`exempt_user?`) and the edit grace period cannot bypass it (FR-030).
- **Queue access**: `Reviewable.viewable_by` and `can_see_review_queue?` gain a "manages this team" branch limited to this type. The category-moderator branch excludes this type. Visibility of the destination is tested with the **team account's** guardian, since a manager can read everything the team can. Non-staff managers get no filters by user, notes, claiming or score explanation.
- **Actions**: `approve_submission` and `reject_submission` only. `validate_action!` already re-derives permitted actions on the server.
- **Self-approval**: Refused when the real person deciding is the writer and is not a manager. In a switched session the real person is the manager.
- **Approval**: Lock the reviewable (existing `version` check), then the post and topic. For edits, compare the locked text, title, category and tags with the stored base. Any difference leaves the item pending and reports a conflict. Then re-check the destination and the team account's permission, and publish through `PostCreator` or `PostRevisor` (`expected_raw`, `skip_rate_limits`). Time-limited edit rules were checked at submission and are not repeated.
- **Site moderation rules**: If ordinary rules would queue the content (for example a "require approval" watched word), only staff may approve it. Otherwise two non-staff people could bypass site moderation.

## R14. Automatic membership

- **Decision**: For team groups, both automatic paths (`Jobs::AutomaticGroupMembership` and `User#set_automatic_groups`) go through one `TeamAccounts::Action::AutomaticMembers` filter: active, not staged, not a team account, no exclusion row, and a **confirmed `EmailToken` for the matching primary address**.
- **Rationale**: `email_confirmed?` returns true when a user has no email tokens, and the job matches any address, not just the confirmed one. Confirmed tokens are never purged (`CleanUpEmailTokens` deletes only unconfirmed ones), so the stricter test is reliable. Imported users without a token are not auto-joined; a manager can add them.
- **Sticky removal** (FR-017): `team_account_exclusions` is written by the actor-aware removal paths (`GroupMemberRemover`, `Admin::UsersController#remove_group`) when the actor is not the person. It is cleared by any explicit addition. Leaving voluntarily does not create one.
- **Domains** (FR-016): `GroupUpdater`, the MCP group tool and the admin endpoint require an admin for team groups, even with `moderators_manage_groups`.
- **Free joining** (FR-015): A `Group` model validation, so every writer (UI, API, MCP, import) is covered. `Group` also refuses to be destroyed or become automatic while it backs a team.

## R15. Team notifications

- **Decision**: Reuse `Notification::Feed`.
  - Managers: `Feed.new(team_user)`, with staff suppressed when they are not staff (same as a switched session).
  - Writers: `Feed.new(team_user, viewer: writer.guardian)`, which already requires both to see each item, plus an **allowlist** of public-content types, a non-null `topic_id`, and a non-message topic. Unknown and plugin types are hidden.
  - Marking read filters ids through the same feed before `Notification.read`.
- **Counts**: Unread, not "unseen", because the seen marker is one value on the team user.
- **Live updates**: On change, publish an empty "refresh" message to `/team-account-notifications/:id` with explicit `user_ids`. Writers are included only when the notification passes the allowlist. The recipient list is computed at publish time, so removed people are not addressed. Counts are never broadcast.

## R16. Team email

- **Decision**: In `Jobs::UserEmail`, a team account takes a separate path: allowlisted public notification types only, sent to the first incoming email of the team group, otherwise skipped with a new `SkippedEmailLog` reason. A dedicated mailer template has the title, excerpt and a link. No reply key, no `Reply-To` for replies, no unsubscribe key (it changes preferences without login), no digests. Because everyone in the group can read the inbox, posts in a restricted category are only mailed when the team group itself can read the category, and whispers never are.
- **Inbound**: `Email::Receiver` refuses any message whose sender resolves to a team account, and any reply key owned by one. The team's address is the group inbox, so a forged `From` would otherwise post as the team. `X-Discourse-Team-Account` marks outgoing mail and is dropped on receipt, which prevents a loop even if `block_auto_generated_emails` is off.

## R17. Account email on conversion

- **Decision**: Set the primary email to the group's first incoming address, or `team-<id>@team-account.invalid`. If another user already has that address, refuse with an explanation. Update it if the group's incoming email changes.
- **Rationale**: `.invalid` is reserved and never deliverable. `UserAnonymizer` already uses this approach.

## R18. Conversion and revert atomicity

- **Decision**: Conversion runs in one transaction inside `user.with_credential_lock`, locking the group row too. The confirmation screen's data has a digest, sent back on submit; if owners, members, entry routes or moderator status changed meanwhile, it returns 409 with a fresh preview. MessageBus logout and push cleanup run after commit.
- **Revert**: Keep the `team_accounts` row with `reverted_at`. Attribution, sessions and submissions still reference it. Partial unique indexes allow a later re-conversion.
- **Protecting the account**: `Guardian` refuses delete, anonymise and merge (as source or target) for a team account. `CleanUpInactiveUsers` and `purge_unactivated` exclude them.

## R19. Webhooks

- **Decision**: `web_hooks.include_team_attribution`, default `false`, editable by admins. The shared payload never has attribution; `WebHook.enqueue_hooks` adds `team_written_by` only for hooks that opted in. This applies to post, topic and reviewable events.

## R20. Audit

- **Decision**: `team_account_sessions` rows are kept after they end. `user_histories` and `group_histories` gain a nullable `team_account_session_id`, filled in `before_create` from `TeamAccount::Current`. New `UserHistory` actions cover conversion, revert, review setting, categories, and session start and end. A daily job stamps sessions whose token or key no longer exists.

## R21. Reports (FR-061)

- **Decision**: Four `Reports` concerns: team posts per week, share of posts by number of distinct writers, percentage of teams with review on, median time to approval. They return aggregates only.

## R22. Frontend

- **Composer**: `postAs` on the composer model, saved in the draft. A picker component next to `ComposerActionTitle`. Drafts stay on the writer's own account; the service advances the writer's sequence itself (`advance_draft: false`, `keep_existing_draft: true`), so a refused submission never loses text. Optimistic posts are staged with the team user.
- **Presence**: The presence plugin's composer component does not enter a channel while `postAs` is set, and leaves if the author changes.
- **Remembering the choice**: Derived on the server from the person's latest contribution, submission or own post in that topic. It follows the person across devices without a new store.
- **Banner**: A `TeamSessionNotice` modelled on `impersonation-notice.gjs`.
- **User menu**: One tab per team. The tab list is static classes today, so `UserMenu` will also build tabs from `currentUser.team_accounts`.
- **New topic default**: The first use in any topic defaults to *Me*. Editing a team post defaults to the team.

## R23. Performance

- Ordinary requests gain no query: the token column is loaded with the row, and the join is on a tiny indexed table inside the compiled lookup.
- `TopicView` preloads contributions for the posts on the page only when the viewer may see them.
- `currentUser.team_accounts` is skipped when the feature is off or the site has no team accounts.
- Member lists on the Team tab are paginated (SC-011: 140 people).

## R24. JSON:API Kit

- **Decision**: Use ordinary Rails controllers and serializers. `CLAUDE.md` forbids changing the Kit without its owner's approval, and nothing here needs it.
