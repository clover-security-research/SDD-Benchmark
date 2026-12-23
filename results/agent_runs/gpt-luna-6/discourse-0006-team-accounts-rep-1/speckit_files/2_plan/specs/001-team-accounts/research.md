# Research: Team Accounts

## Existing Discourse patterns

### Team association and group settings

- **Decision**: Add a first-class `TeamAccount` association that links one existing user and one existing group; store configured categories through a normalized join model. Keep group membership and ownership in `GroupUser` as the authoritative role source.
- **Rationale**: `Group` already owns membership and management behavior, while `GroupUpdater` allowlists edits and `GroupActionLogger` records group setting changes. A unique association record can enforce one-to-one team/group relationships and can be changed atomically with account credentials.
- **Alternatives considered**: Group or user custom fields would avoid schema work, but they do not enforce uniqueness or provide reliable foreign-key-backed category associations. A separate team membership list would duplicate group semantics and violate the requirements.
- **Repository references**: `app/models/group.rb`, `app/models/group_user.rb`, `lib/group_updater.rb`, `app/controllers/groups_controller.rb`, `app/serializers/group_show_serializer.rb`, `lib/guardian/group_guardian.rb`, `lib/guardian.rb`.

### Post authorship and authorization

- **Decision**: Introduce a shared server-side team-authoring context at the existing `PostsController#create` / `NewPostManager` boundary. The request actor remains the logged-in group member; the effective public author is the team user. Revalidate team membership, configured-category eligibility for new posts, and the team's own category/post limits before creation. For edits, authorize current group membership and the team's normal edit rules even when the topic was moved out of a configured authoring category.
- **Rationale**: Web and API post creation already converge through `NewPostManager` and `PostCreator`. `PostCreator` uses its supplied user for permissions and limits, and the create parameter allowlist intentionally does not accept arbitrary user IDs. A single context prevents separate web/API authorization behavior and prevents a client from impersonating an arbitrary author.
- **Alternatives considered**: Reusing the `posts_controller_create_user` plugin modifier by itself is too broad and does not provide the complete authorization contract. Replacing the creator's author with the member would publish under the wrong identity and apply the wrong post limits.
- **Repository references**: `app/controllers/posts_controller.rb`, `lib/new_post_manager.rb`, `lib/post_creator.rb`, `lib/guardian/post_guardian.rb`, `lib/guardian/topic_guardian.rb`.

### Post attribution and revision history

- **Decision**: Persist the initial human contributor in a `TeamPostAttribution` record keyed to the published post. Keep `Post.user_id` as the team account. Use existing `PostRevision.user_id` and `Post.last_editor_id` for edit attribution, passing the human actor (including the manager initiating a switched session) to revision creation. Add serializer fields only when the viewer passes `Guardian#can_see_group_members?`. Carry the initial contributor through the pending reviewable payload and create the attribution record on approval.
- **Rationale**: Public authorship and the contributing member are distinct identities. Existing revisions already record editors, while review approval creates the final post later and therefore needs the contributor carried across queueing.
- **Alternatives considered**: Reassigning `Post.user_id` to the member leaks contributor identity and changes public authorship. Storing contributor data only in an in-memory field loses it after creation. Exposing it unconditionally in post JSON violates group member visibility.
- **Repository references**: `app/models/post_revision.rb`, `lib/post_revisor.rb`, `app/models/reviewable_queued_post.rb`, `app/controllers/reviewables_controller.rb`, `app/serializers/post_serializer.rb`, `lib/guardian.rb`.

### Review-before-publish

- **Decision**: Extend the existing `ReviewableQueuedPost` workflow for writer-created new topics/replies under a team's review setting. Managers and staff bypass this team-specific hold; edits to already-published posts remain immediate. Turning review off does not auto-publish already queued submissions.
- **Rationale**: `NewPostManager` already detects category review requirements and constructs queued reviewables. The team policy needs a distinct predicate because it is based on team role and must not be confused with category-level posting review.
- **Alternatives considered**: A second independent moderation queue would fragment staff review and notifications. Automatically publishing the queue on policy change contradicts the feature assumption and creates an unsafe implicit approval.
- **Repository references**: `lib/new_post_manager.rb`, `app/models/reviewable_queued_post.rb`, `app/controllers/reviewables_controller.rb`, `app/models/category_posting_review_group.rb`.

### Team account conversion and authentication

- **Decision**: Implement conversion/reversion as an atomic service with a credential lock. On conversion, set the team's designated email (group incoming email or a no-reply address), remove password and second-factor credentials and associated login identities, revoke direct API credentials and all account sessions/tokens, and add a central authentication guard that rejects direct login as a team user across password, email-link, external-provider, SSO, and API-key paths. Reversion removes the team association and leaves the account passwordless; the admin then sets a new email and sends the ordinary reset flow.
- **Rationale**: `User#with_credential_lock`, `revoke_family_sessions!`, and existing credential removal are the lifecycle mechanisms for preventing stale credentials and sessions. Removing stored credentials alone is insufficient where SSO or API authentication can resolve an identity without a password, so the team-account state must be checked in the common authentication boundary as well as provider callbacks. Conversion must not partially alter the account if the group or site limit checks fail.
- **Alternatives considered**: Merely hiding login controls or removing passwords would leave external-provider/SSO/API entry paths usable. Deleting/recreating the user would break history, group memberships, staff status, and public identity.
- **Repository references**: `app/models/user.rb`, `app/models/user_auth_token.rb`, `lib/auth/default_current_user_provider.rb`, `app/controllers/users/omniauth_callbacks_controller.rb`, `app/controllers/session_controller.rb`.

### Manager account switching

- **Decision**: Add an explicit typed team-account target to the authenticated session token while retaining the manager as the initiating actor. Resolve the effective account through the shared auth provider, authorize only a current group owner, and expose the manager in the team's session history. Use the existing session lifetime/rotation behavior and a persistent frontend indicator with a return action.
- **Rationale**: Existing impersonation already illustrates effective-user sessions and a persistent notice, but `Guardian#can_impersonate?` is staff-restricted and impersonation has separate security semantics. Team switching should not widen admin impersonation or allow writers to switch.
- **Alternatives considered**: Reusing `/admin/impersonate` would require weakening admin-only checks and could unintentionally grant privileged impersonation semantics. A second independent cookie/session system would duplicate lifetime, rotation, and revocation behavior.
- **Repository references**: `app/models/user_auth_token.rb`, `lib/auth/current_user_provider.rb`, `lib/auth/default_current_user_provider.rb`, `app/controllers/admin/impersonate_controller.rb`, `frontend/discourse/app/components/impersonation-notice.gjs`, `app/models/user_auth_token_log.rb`.

### Notifications and email delivery

- **Decision**: Keep notifications owned by the team `User` and extend the notification feed/query, unread totals, realtime state, and read mutation so current team members see a combined personal/team view. A read against a team notification updates the canonical team notification, making it read for all current members. Send team notification email only to the configured group incoming email; when unset, suppress email to any individual writer.
- **Rationale**: `Notification` rows, `Notification::Feed`, `User#notification_feed`, and `NotificationsController` are currently user-scoped. The group's members are dynamic and can change, so storing copies per member would create stale duplicates and inconsistent read state. The current user-level feed, counts, serializers, and mobile API all need the same extension.
- **Alternatives considered**: Copying team notifications to each member would duplicate records and create competing read states. Falling back to each member's personal email contradicts the privacy requirement. No group/email-specific notification path currently provides the required shared-read behavior.
- **Repository references**: `app/models/notification.rb`, `app/queries/notification/feed.rb`, `app/controllers/notifications_controller.rb`, `app/serializers/notification_serializer.rb`, `app/mailers/user_notifications.rb`, `app/controllers/groups_controller.rb`.

### External API and mobile boundary

- **Decision**: Define team behavior through existing JSON endpoints plus narrowly scoped team conversion/settings/session operations. Keep mobile parity at the server contract level in this repository and coordinate client UI changes in DiscourseHub separately.
- **Rationale**: Posts, groups, notifications, and review already have JSON contracts. The mobile client is not in this checkout, but its session and notification behavior must be supported by the same authenticated server operations as web.
- **Alternatives considered**: Web-only behavior would fail FR-025/FR-027. Adding a mobile client module here is not possible because the client source is outside the repository.
- **Repository references**: `config/routes.rb`, `app/controllers/posts_controller.rb`, `app/controllers/groups_controller.rb`, `app/controllers/notifications_controller.rb`, `app/controllers/reviewables_controller.rb`.

## Resolved planning choices

- Use a normalized association and category join table with database uniqueness and foreign-key constraints; serialize concurrent conversions against the configured site limit.
- Start the site-level `team_accounts_enabled` setting disabled during beta and change its default to enabled at general availability; use a default maximum of 10 accounts, which admins may adjust. This is a conservative beta default consistent with the specification's rollout assumption and configurable site limit.
- Do not introduce a numeric latency target absent from the spec. Preserve existing endpoint pagination and query characteristics, and measure query behavior in implementation.
- Keep team categories as author-picker/new-post eligibility. Existing team posts remain governed by the team's normal edit permissions after category moves.
- Use the group's existing member visibility predicate for contributor disclosure; do not add a separate attribution visibility setting.
- Treat the group's configured incoming email as the only destination for team notification email. If it is blank, do not email individual contributors.
