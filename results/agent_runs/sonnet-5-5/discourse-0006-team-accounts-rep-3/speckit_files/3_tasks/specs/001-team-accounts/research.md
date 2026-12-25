# Research: Team Accounts

All unknowns from the Technical Context are resolved here. Codebase findings refer to files in this repository.

## R1. Where does the feature live?
- **Decision**: Core Discourse.
- **Rationale**: It must hook the current-user provider, Guardian, `PostCreator`, `PostRevisor`, `NewPostManager`, the user menu and the composer.
- **Alternatives**: A plugin (rejected: too many core hook points). Changing the JSON:API Kit (rejected and prohibited by CLAUDE.md without `@Flink`'s approval; none is needed).

## R2. Switching into the team account (FR-026..029)
- **Decision**: On switch, exchange the manager's `UserAuthToken` for a token on the team user. Record it in `team_account_sessions` (token id, manager user id, team account id). This mirrors `AnonymousModeSession.exchange!`. Switch back exchanges again. A banner is driven by a `switched_from` field in the current-user payload.
- **Rationale**: The existing exchange pattern already handles cookie rotation, retired tokens and push subscriptions. Normal token expiry and "remember me" then apply for free (FR-028/SC-008).
- **Alternatives**: An impersonation-style session flag (rejected: impersonation is admin-only, skips audit and has different lifetime rules). A parallel cookie (rejected: duplicates session security).
- **Ending sessions (D5)**: `TeamAccount::EndSessions` destroys the `team_account_sessions` rows plus their tokens and user API keys created through a switch. It is called synchronously from `GroupUser` destroy / owner change / revert, with a Sidekiq sweep as a backstop.

## R3. Making the team account un-loginable (FR-003/004)
- **Decision**: Convert clears `password_hash`/`salt`, deletes `user_second_factors` and security keys, destroys all `user_auth_tokens` and user API keys, and sets the primary email to the group's `incoming_email` (or `no-reply+team-<id>@<host>`). A Guardian/authenticator-level check (`team_account?`) refuses password, email-login, OAuth and SSO paths in `UserAuthenticator`, `SessionController` and `DiscourseConnect`. The only token creator for a team account is `TeamAccount::Switch`.
- **Rationale**: Removing credentials alone is insufficient (email login links and SSO can recreate access), so an explicit deny is added at the shared choke points.
- **Alternatives**: A suspended-like flag (rejected: breaks posting and public presentation).

## R4. Post as the team (FR-013..017)
- **Decision**: The composer sends `team_account_id` (plus the real writer as the current user). `PostsController#create` validates it via `Guardian#can_post_as_team?(team, topic)`. This checks: feature on, role derived from current `group_users`, actor not suspended or silenced, topic is in a team category, writer can see the topic, and the topic is not a PM. `NewPostManager`/`PostCreator` then run with the team user as author. A `TeamPostAuthor` row is created in the same transaction. The team user's rate limiters and slow mode apply because the team user is the creator.
- **Rationale**: Running as the team user satisfies "created in every respect" (FR-014). The explicit Guardian check limits the borrowed power per D2, so the team's staff status is never passed on as general moderation power. Only `can_create_post_in_topic?` for the team user is evaluated.
- **Alternatives**: `Guardian.new(team)` for the whole request (rejected: leaks staff power, violates D2/FR-017). A new "group as author" concept (out of scope).
- **API keys**: The same controller path is used, and `Guardian#can_post_as_team?` is evaluated for the API key's user (FR-016).

## R5. Edit as the team (FR-018..020, FR-023)
- **Decision**: `PostsController#update` accepts `as_team`. The guardian checks that `post.user` is the team account, the actor is a writer or manager, the post is not in a PM, and the actor can see the topic. `PostRevisor` is invoked with the team user as `editor` for rule evaluation, and the real editor is stored on the revision. The revision's `user_id` is the team user (editor under the team's rules), and the real editor is recorded in `team_post_authors` with `post_revision_id` set (see data-model).
- **Raw text**: `PostsController#show raw` and the composer loader permit writers and managers to read raw text for team posts they can see.
- **Review on**: the edit is stored in a `ReviewableTeamPost` payload (kind `edit`) and the post is untouched until approval (D3).

## R6. Review before publish (FR-021..025)
- **Decision**: A new `ReviewableTeamPost` STI type (kinds `post` and `edit`), scoped to the team's managers and staff through `Reviewable.viewable_by` (category-moderation-style scoping by `team_account_id` in `reviewables.reviewable_by_group_id` = the team group, and manager-only filtering in the type's visibility hook). Approve calls `PostCreator`/`PostRevisor` as the team user at approval time, preserving the writer in `TeamPostAuthor`. Reject records the reason and notifies the writer.
- **Entry points**: The hold sits in `NewPostManager` (handlers) and in `PostsController#update`, which covers web, mobile and API keys (FR-005/SC-004).
- **Closed or deleted topic at approval**: the approve action returns a clear error and leaves the item pending.
- **Alternatives**: Reuse `ReviewableQueuedPost` (rejected: its visibility rules and its payload do not handle edits or team scoping; extending it risks regressions for core moderation).

## R7. Notifications (FR-030/031)
- **Decision**: A new endpoint lists the team's `Notification` rows with a manager/writer filter (writers exclude PM types). Mark-read flows through `Notification` update scoped to the team. The user menu adds a Team tab, and the current-user serializer adds `team_unread_notifications` for the badge. Emails go to the group's `incoming_email` via the primary email set at conversion plus an update hook when the group's `incoming_email` changes.
- **Alternatives**: Duplicating notifications per member (rejected: read state must be shared).

## R8. Attribution visibility (FR-032/033, D7)
- **Decision**: `TeamPostAuthor` is serialized only when `Guardian#can_see_team_post_author?` (team manager or staff). The check also covers revisions, the team page, web hooks and `PostSerializer`. Anonymous or ordinary payloads omit the field entirely (not null).
- **Alternatives**: Show to everyone who can see the group's members (rejected per D7).

## R9. Group safeguards (D1, FR-009/011)
- **Decision**: Conversion is refused for admins and for a staff-status team account whose group has `public_admission`, `allow_membership_requests` that auto-approve, or `automatic_membership_email_domains`. A `Group` validation and `GroupGuardian` refuse later changes that would break this, with a reason. Conversion never writes to group settings (FR-009). Group destroy and account destroy/anonymize are blocked while a `TeamAccount` row exists.

## R10. Audit (FR-008, SC-009)
- **Decision**: Extend `StaffActionLogger` with `team_account_convert`, `team_account_revert`, `team_account_review_toggle`, `team_account_categories_update`, `team_account_switch` and `team_account_switch_back`. These use new `UserHistory` action ids, with i18n keys.

## R11. Frontend
- **Decision**: The composer author picker is a ui-kit-based select shown only when the model's category is a team category and the user has teams in `currentUser.team_accounts`. `post-as` is sent on create and edit. The Edit button's visibility comes from a post-serializer `can_edit_as_team`. A banner is added to the application layout. The Team tab is a group route and tab. Strings are sentence case and translatable with placeholders. Use FormKit on the admin convert form and the Team settings form.

## R12. Settings
- **Decision**: `team_accounts_enabled` (bool, default false) and `max_team_accounts` (integer, default 10, min 1), both in `config/site_settings.yml`, admin area "users". Planning uses the site-settings skill's conventions.

## Stakeholder confirmation needed
D1–D7 remain assumptions awaiting product confirmation. The constitution is an empty template, so the repository CLAUDE.md is used as the governing standard.
