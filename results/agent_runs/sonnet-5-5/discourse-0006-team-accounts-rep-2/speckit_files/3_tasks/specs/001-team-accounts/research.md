# Phase 0 Research: Team Accounts

No `NEEDS CLARIFICATION` markers remain in the Technical Context. Decisions below were made without stakeholder input (none available) and are open to product/engineering review.

## R-01 Governing principles

- **Decision**: Treat `CLAUDE.md` and `docs/developer-guides` as the constitution, because `.specify/memory/constitution.md` is an unfilled template.
- **Rationale**: It is the only binding rule set in the repo (services, Guardian, ui-kit, FormKit, BEM, migrations, JSON:API Kit ownership).
- **Alternatives**: Invent a constitution (out of scope for this step); ignore gates (rejected).

## R-02 JSON:API Kit

- **Decision**: Do not use or change the Kit. Build endpoints with regular controllers + serializers.
- **Rationale**: `CODEOWNERS` assigns `lib/json_api_kit/`, its controllers, initializer, `config/api_changes/` and specs to `@Flink`; `CLAUDE.md` forbids framework changes without the owner's approval. The feature needs only ordinary CRUD/action endpoints already expressible in classic controllers. Existing consumers (e.g. `Api::GroupsController`) are unaffected.
- **Alternatives**: Expose teams via the Kit (rejected: would likely need Kit capabilities, requiring owner approval; if wanted later, ask the engineer to contact `@discourse/dev-xp`).

## R-03 Core vs plugin

- **Decision**: Implement in core.
- **Rationale**: Requires changes to sign-in paths, Guardian, `PostCreator`/`PostRevisor`, `UserAuthToken`, notification menu and composer; plugin APIs cannot cover these safely.
- **Alternatives**: Plugin with `modify_class` (rejected: auth lockout must be non-bypassable).

## R-04 Where to store the writer (FR-047/048, SC-006)

- **Decision**: Dedicated `team_post_attributions` table (`post_id`, nullable `post_revision_id`, `team_account_id`, `writer_id`, `kind` = create/edit/approved) instead of post custom fields.
- **Rationale**: Custom fields are loaded by `Post` serializers/plugins and exported in data dumps/webhooks by default; a separate table is exposed only by code that calls `can_see_team_writer?`. Edits that are folded within the grace period create no `PostRevision`, so attribution rows must hang off the post with a timestamp, satisfying FR-029.
- **Alternatives**: `post_custom_fields` (leak-prone), column on `posts` (hot table, wide migration), `PostRevision` only (misses grace-period edits).

## R-05 Acting as the team

- **Decision**: Param `as_team_user_id` on `POST /posts`, `PUT /posts/:id`, `GET /posts/:id/raw-for-team-edit`, resolved in `TeamAccount::Actor`; permission and limits evaluated via `team_user.guardian` and `RateLimiter` keyed to team user; the real user is passed as `acting_user`/writer.
- **Rationale**: Reuses the existing creator/revisor, giving FR-022/024/027 for free; one choke point enforces FR-018/019/023/025/028 (live membership, not suspended/silenced, enabled setting, team category, not PM, post authored by team).
- **Alternatives**: Temporarily swapping `current_user` (rejected: unsafe, leaks capabilities to unrelated checks); granting writers the team's staff status (rejected by spec).
- **Narrowness**: Actor returns a restricted result; no other controller reads the param, so no capability beyond posting/editing/loading team posts (FR-025).

## R-06 Review before publish (FR-030–035)

- **Decision**: New `ReviewableTeamPost < Reviewable` storing a `create` or `edit` payload (post params, or post_id + raw/edit reason), `target_created_by` = team user, `created_by` = writer, `team_account_id` in `payload`. Visibility via `Reviewable.viewable_by` extension limited to managers (live group owners) and staff; approval runs `PostCreator`/`PostRevisor` as the team at approval time with attribution to the writer (`TeamPostAttribution`).
- **Rationale**: Reviewable framework gives queue UI, history, claim, notifications. Modelled on `ReviewableQueuedPost` (`approve_post`, `reject_post`), but with a distinct type so ordinary queued-post logic/permissions are untouched, and writer leaving the team does not orphan it (FR-035: reviewability depends on manager status, not writer).
- **Edge**: approval failing (topic closed/deleted) returns a `Reviewable::PerformResult` error shown to the reviewer; a manager lacking category access does not see the item (`Reviewable.viewable_by` already filters by category).
- **Alternatives**: Reusing `ReviewableQueuedPost` (rejected: cannot express edits, and its visibility is by category moderators/staff, so writers-as-moderators and manager visibility would be wrong).

## R-07 Credential lockout (FR-003/005/013)

- **Decision**: `User#team_account?` (via `has_one :team_account`) and enforcement in: password login and `Users::PasswordsController` reset/`email-login`, `SessionController#create/email_login/become/second_factor`, omniauth/`Auth::Result` completion, DiscourseConnect SSO, user API key authorize, second-factor/passkey enrolment, password/email change (`UsersController#change_email`, `#update`), and admin `log_out`/`generate_api_key`. `TeamAccount::Convert` destroys `user_passwords`-equivalent (`password_hash`, `salt`), `UserSecondFactor`, security keys, passkeys, `UserAssociatedAccount`, `UserApiKey`, `ApiKey` rows for the user, and `UserAuthToken`s.
- **Rationale**: Defence in depth; one predicate, tested via a shared request example run against every entry point.
- **2FA enforcement exemption (FR-013)**: `enforce_second_factor` checks skip team accounts; switched sessions skip the prompt because the token is created from an already-authenticated manager session.
- **Alternatives**: Mark user `active: false` (rejected: breaks posting/notifications/visibility).

## R-08 Switching (FR-036–042)

- **Decision**: Reuse the auth-token mechanism that impersonation uses, adding `user_auth_tokens.team_user_id` and a separate `Auth::DefaultCurrentUserProvider#start_team_switch`/`stop_team_switch`. Unlike impersonation there is no `impersonation_expires_at`; lifetime is the token's. Per request the provider reloads the team user only if `guardian.can_switch_to_team?` (live owner check, not suspended/deactivated, setting on) — otherwise the token's `team_user_id` is cleared and the request continues as the manager.
- **Rationale**: Per-request check gives FR-018/041 for web immediately; a background job `EndTeamSwitchedSessions` runs on group-user removal/ownership change/suspension/deactivation/revert to clear tokens and revoke tagged API keys (covers mobile app connections).
- **Credential blocks (FR-038)**: a `before_action` on password/email/2FA/passkey/login-method/API-key endpoints rejects when `current_user.team_account?`. Staff-log hooks use `acting_user` = the real manager (`UserAuthToken#acting_user`), satisfying FR-042.
- **Mobile**: user API key created while `team_user_id` is present is tagged `switched_by_user_id`; revoked by the same job; request-time check in `UserApiKey` authentication re-validates the manager.
- **Alternatives**: Reuse impersonation directly (rejected: has time limit, hides acting user, admin-only guardian).

## R-09 Group protections (FR-012/015–017, Story 6)

- **Decision**: Validations/guards: `Group` refuses `public_admission = true` while `team_account` present; `Guardian#can_delete_group?`/`User` destroy/anonymize services refuse while team exists; automatic/system groups (`automatic: true`) rejected in `TeamAccount::Convert` contract; unique indexes on `user_id` and `group_id`. Email-domain automatic membership (`Group.automatic_group_membership_email_domains` in `User#set_automatic_groups`/email-confirm path) is limited to verified emails for team groups.
- **Rationale**: Closes the "anyone who asks becomes a writer" hole while keeping approval-based requests.

## R-10 Notifications (FR-043–046)

- **Decision**: `GET /team-accounts/:id/notifications` re-using `NotificationsController` scoping; exclude notifications whose topic is a PM (`archetype = private_message`) for non-managers; mark-read via `PUT /team-accounts/:id/notifications/mark-read`. Client badge = personal + team unread from a `team_notification_counts` field on the current-user serializer. Email: `UserNotifications`/`Email::Sender` uses the group's `incoming_email` when team account; incoming mail handler ignores mail from the team's own address generated by the site (`Auto-Submitted`/`X-Discourse-*` headers already used for loop detection).
- **No-reply placeholder** address uses the existing `no_reply_email` setting domain pattern; emails to it are suppressed (not delivered to people).

## R-11 Exposure control (FR-048/049, SC-006)

- **Decision**: One policy method `Guardian#can_see_team_writer?(post_or_team)` (staff, or live manager of that team). Serializers add `team_writer`/`team_editor` only under `include_*?` with this check; `PostRevision` serializers likewise; for the community, revisions show the team. `WebHook` gets a boolean `include_team_writer` (default false) per hook.
- **Anonymized writers**: attribution serializer uses `User#username` of the anonymized record; foreign key `ON DELETE` not used; handled because anonymize keeps the row.
- **Typing**: Update TS `Fields` for Post/Group/User models and type tests (per CLAUDE.md).

## R-12 Frontend patterns

- **Decision**: Composer author picker as a ui-kit based dropdown (`d-*`/select-kit single select if ui-kit has none) set on the composer model per draft only (`team_author_id`, not persisted in drafts of other topics, default *Me*); Team tab on group page via the existing group route tabs registration; conversion as a modal (`DModal`) with FormKit; banner via the app-wide `above-site-header`-style outlet in the application template; use `discourse-warpdrive-models` skill for the `team-account` model; BEM CSS; all strings in `client.en.yml` with placeholders.
- **Alternatives**: Persist last choice (rejected by spec assumptions).

## R-13 Site settings and rollout

- **Decision**: `team_accounts_enabled` (bool, default false, client, area `users`), `max_team_accounts` (integer, default 10, min 1). Disabling hides UI and refuses acts-as/switch; data kept; `User#team_account?` lockout remains active regardless of setting (spec edge case).
- **GA**: flip default or move to upcoming-changes (`discourse-upcoming-changes` skill) in 2027.4 — separate change.

## R-14 Logging (FR-052)

- **Decision**: New `UserHistory` action types `team_account_convert`, `team_account_revert`, `team_account_review_setting` via `StaffActionLogger`; group membership already logged by `GroupHistory`.

## R-15 Concurrency and edit conflicts

- **Decision**: Rely on existing `PostRevisor` version conflict handling; attribution row written inside the same transaction as the revision/edit.

## R-16 Metrics

- **Decision**: No new analytics tables; `team_post_attributions` and `reviewables` (created/approved timestamps) are sufficient to derive team posts per week, distinct writers, review share and time-to-approval.
