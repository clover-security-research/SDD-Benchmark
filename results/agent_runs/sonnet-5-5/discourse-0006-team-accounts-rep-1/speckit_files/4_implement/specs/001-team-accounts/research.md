# Research: Team Accounts

No NEEDS CLARIFICATION remained in the spec; the items below are design decisions made without product input (to be confirmed).

## R1. Where to build: core vs plugin
- **Decision**: Core.
- **Rationale**: Touches login refusal, sessions, Guardian, `PostCreator`, composer, user menu and group page.
- **Alternatives**: Plugin — rejected; too many core hooks needed.

## R2. How "act as team" is expressed
- **Decision**: Request parameter `as_team_account` (team user id) on post create/update/show(raw) and topic create. A resolver (`lib/team_account`) loads the team, checks `team_accounts_enabled`, writer/manager status from live `group_users`, and the topic's category ∈ team categories (or a new topic's category). The post is then created with `PostCreator.new(team_user, …)` evaluated against `team_user.guardian`, so rate limits, slow mode, post counts and notifications are the team's (FR-013/14). The writer is recorded in `team_post_authors`.
- **Rationale**: Reuses existing creator/revisor paths; no change to the writer's own identity; works for session and API-key callers (FR-040).
- **Alternatives**: Impersonating via session for every post — rejected (managers-only, heavy). Per-writer user proxies — rejected.

## R3. Limiting power to posting and editing (FR-016)
- **Decision**: Team-guardian checks are used only inside the resolver for `can_create_post?`/`can_create_topic_on_category?`/`can_edit_post?`. The request's `current_user`/guardian stays the writer for everything else, so moderation actions (close, move, delete, whisper) remain under writer rules. Whisper/staff-only post types are stripped for as-team requests.
- **Alternatives**: Swap `current_user` to team user per request — rejected; hands out staff powers.

## R4. Edit rights and revision history
- **Decision**: `PostRevisor` runs with the team user as post owner and the writer as `editor`, evaluated by the team guardian (time limits, locks). Review ON ⇒ writers get no edit right (FR-022). Raw load only for posts where `post.user_id == team.user_id` and `team_user.guardian.can_see?(post)` (FR-018), never PMs.

## R5. Sign-in refusal and sessions
- **Decision**: Central guard in `log_on_user` (refuses unless `opts[:team_switch]`) plus early, friendly refusals in password, email-login, omniauth, DiscourseConnect, and password-reset flows. Conversion clears `password_hash`/salt, deletes `user_second_factors`/security keys, sets email to group incoming email or `no-reply+team-<id>@<host>` placeholder, destroys all `UserAuthToken`s. Revert leaves no password; admin sends reset to a new email via existing flow.
- **Alternatives**: Only per-flow checks — rejected as easy to miss a new login path.

## R6. Switching sessions
- **Decision**: Model on anonymous-mode exchange (`toggle_anon`, `anonymous_mode_exchange`). Add `user_auth_tokens.switched_by_user_id`. `DefaultCurrentUserProvider` on each request, for tokens with it set, verifies the manager is still an owner of the team group and the feature is on; otherwise revokes the token (FR-011, US5-7). Switch back creates/restores a session for the manager (managers' own token kept alongside; `log_on_user` for manager). Audit via `UserAuthTokenLog`-style action plus `StaffActionLogger` entry "team_account_switch". Banner data comes from `current_user` serializer (`switched_by`). Sessions list serializer exposes who switched.
- **DiscourseHub**: Reuse the user API key/push subscription registration so the app re-registers its push subscription for the team user on switch (FR-028). Exact app hand-off is **open risk**: verify against the existing user-api-key flow during implementation; if the flow needs app changes, note as external dependency.

## R7. Review before publish
- **Decision**: With review on and writer (non-manager, non-staff) posting as team, create a `ReviewableQueuedPost` through existing `NewPostManager` queue hooks with payload `team_account_id` and `writer_id`; approval runs `PostCreator` as the team user at approval time and writes `team_post_authors`. Visibility restricted to the team's owners and staff (FR-024) by a team-specific visibility rule in the reviewable scope/guardian (not the default category-moderator rule). Open risk: confirm Reviewable visibility API supports group-owner scoping; fallback is `reviewable_by_group_id` + owner filter.
- **Alternatives**: New reviewable type — rejected unless the queued-post type cannot carry the payload.

## R8. Notifications
- **Decision**: New endpoint returns notifications for the team user (`GET /team-accounts/:id/notifications`), Team tab registered in the user menu for writers/managers; PM-derived notifications filtered to managers (FR-031); mark-read acts on team notifications. Emails: team user's email = group incoming email, used by the existing mailer.

## R9. Attribution
- **Decision**: `written_by` attribute on the post serializer using preloaded `team_post_authors`, via `include_written_by?` (managers of the post's team and staff only). Webhook/API payloads include the writer only for consumers holding a dedicated scope (exact name chosen at implementation); otherwise it is omitted.

## R10. Feature flag
- **Decision**: `team_accounts_enabled` (default false; flip to true at GA) and `max_team_accounts` (default 10, min 1). Follow `discourse-site-settings`.

## R11. API surface
- **Decision**: Classic Rails controllers; document in `contracts/`. JSON:API Kit is not used (owner approval needed for Kit changes; none required).

## R12. Staff action log
- **Decision**: New `UserHistory` actions: `convert_team_account`, `revert_team_account`, `change_team_review_setting`, `change_team_categories`, `team_account_switch`.

## Implementation notes

### R6 follow-up: DiscourseHub hand-off (external dependency)
- Switching creates a normal `UserAuthToken` for the team user (`switched_by_user_id` set) and replaces the app's session cookie. Push subscriptions (`app/models/push_subscription.rb`) and user API keys (`app/controllers/user_api_keys_controller.rb`) are both bound to a single user, so nothing in the server re-targets them on switch.
- Needed from the app: after `POST /team-accounts/:id/switch` succeeds, it must run the existing user API key authorization flow again as the team user and register its push subscription for that user, and do the reverse on `POST /team-accounts/switch-back`. No server change was found to be required, but this has not been verified against the app. Treat as an external dependency owned by the app team.

### Decisions made during implementation
- Edit rules (task T039) live in `TeamAccountGuardian#can_edit_as_team_account?` and `#can_edit_team_post?`. `PostGuardian#can_edit_post?` is deliberately unchanged so an edit sent without `as_team_account` is still judged by the writer's own permissions. The post serializer's `can_edit` ORs in `can_edit_team_post?` so the Edit button shows.
- Topic creation goes through `POST /posts` (there is no separate topic-create endpoint), so only `PostsController` accepts `as_team_account`.
- Edits send `as_team_account` nested under `post` (the composer nests update properties); creates, show and raw send it at the top level. The controller accepts both.
- Queued team posts: the `reviewables.reviewable_by_group_id` column is ignored by the model, so the fallback in R7 was not available. Visibility is a team-specific clause in `Reviewable.viewable_by` (payload `team_account_id` in the viewer's managed teams), and managers get `can_see_review_queue?`. Category moderation groups do not reach queued team posts.
- API and webhook payloads: `written_by` is never sent to API-key requests or webhooks. The dedicated scope for FR-034 is still undefined (open decision); until it exists the safe default is to omit the writer.
- Admin screen needed a list endpoint (`GET /admin/team-accounts`), added to the contract.
- The group Team tab uses the existing group route layout (`routes/group/team.js`, `templates/group/team.gjs`) rather than the flat names in tasks.md.
