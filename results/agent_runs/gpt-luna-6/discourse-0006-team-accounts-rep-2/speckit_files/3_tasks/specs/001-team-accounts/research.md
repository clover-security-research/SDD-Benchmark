# Research: Team Accounts

## Repository Findings

### Account conversion, authentication, and audit

- User credentials and related records are declared in `app/models/user.rb`: `user_password`, `user_second_factors`, `user_auth_tokens`, `user_associated_accounts`, `oauth2_user_infos`, `single_sign_on_record`, and connected application credentials.
- `User#revoke_family_sessions!` and `User#revoke_credentials!` provide the credential-lock and session-revocation path. One-time email login tokens also require explicit invalidation when converting an account.
- Existing authentication is centralized in `lib/auth/current_user_provider.rb` and `lib/auth/default_current_user_provider.rb`; social and managed identity providers have separate authenticators under `lib/auth/`. A central team-account sign-in rejection must cover all entry paths.
- Admin impersonation is implemented in `app/controllers/admin/impersonate_controller.rb`, `lib/current_user.rb`, `lib/auth/default_current_user_provider.rb`, and `app/models/user_auth_token.rb`. Its guardian rules are staff-only and do not provide the required owner authorization, linked mobile session, or team lifecycle.
- Staff audit history is handled by `app/models/user_history.rb`, `app/services/staff_action_logger.rb`, and admin staff-action log endpoints. Existing group membership changes are already recorded through `GroupHistory` and `GroupActionLogger`.

### Group roles and visibility

- `GroupUser` (`app/models/group_user.rb`) stores group membership and owner status. `Group` (`app/models/group.rb`) owns membership behavior and group visibility queries.
- `Guardian#can_see_group_members?` (`lib/guardian.rb`) enforces member visibility. `GroupGuardian` owns group edit/admin permission checks.
- Group pages and posts are served by `GroupsController` and `GroupShowSerializer`/`GroupPostSerializer`; existing member and post actions explicitly enforce member visibility.
- Group category notification preferences are distinct from the team's allowed composer categories. Team category configuration therefore needs its own association and validation.

### Post creation, edits, and review

- `lib/new_post_manager.rb` makes the approval decision and creates `ReviewableQueuedPost`; `app/models/reviewable_queued_post.rb` performs approval and constructs the published post.
- Existing queued posts are authored by `target_created_by` at approval. Team review must retain the writer while publishing the approved post as the team account; the queue payload/approval path must carry both identities.
- `PostCreator` (`lib/post_creator.rb`) accepts a distinct `acting_user` option, but the option alone does not switch all permissions, rate limits, and accounting to the effective author. Review its internals and guardian context when implementing.
- `PostRevisor` (`lib/post_revisor.rb`) records editor identity in `PostRevision.user_id` and `Post#last_editor_id`. Team editing needs to authorize the acting member while applying the team's edit constraints.
- `Reviewable`/`ReviewableQueuedPost` already supply pending, approve, and reject states and staff actions. Add team manager review authorization to this flow rather than creating a parallel queue.

### Notifications and API visibility

- `Notification` rows belong to one `user_id`; feeds and mark-read operations are implemented by `Notification::Feed`, `NotificationsController`, and `Notification.read`. Storing team notices on the team user naturally provides one shared unread/read state if the new member endpoints authorize every access.
- Notification email uses the recipient user's configured email. A converted team user's email can therefore route to the group's incoming address; `SiteSetting.notification_email` is the repository's configured no-reply fallback (`config/site_settings.yml`).
- Standard post JSON is assembled by `PostSerializer`/`BasicPostSerializer`; group recent posts use `GroupPostSerializer`; external post webhooks use `WebHookPostSerializer`. Attribution must be conditionally serialized in each output path, not exposed through an unconditional base serializer field.
- Current-user notification counts and menu data are exposed by current-user/notification serializers and frontend user-menu components. Team counts need an additive team-scoped feed/count contract.

## Decisions

### 1. Keep the existing user as the team identity

**Decision**: Link a new `TeamAccount` record to the existing `User` and `Group`, with unique constraints on each foreign key. Preserve the user ID as the author for existing and future posts.

**Rationale**: The spec requires identity/history preservation. A replacement user or group-as-author would break existing user foreign keys, post history, profile data, and notifications.

**Alternatives considered**: Create a separate team principal, or use the group itself as author. Both require broader author polymorphism and migration of existing content and violate the preservation requirement.

### 2. Use the group as the only membership and role source

**Decision**: Check the current `GroupUser` membership for each team operation; treat members as writers and owners as managers. Reuse group visibility checks for attribution and Team area disclosure.

**Rationale**: This matches the approved requirements and makes removals effective without synchronizing another membership table.

**Alternatives considered**: Copy group members into a team-role table or cache capabilities. Those approaches can become stale and conflict with normal group management.

### 3. Revoke all direct-authentication paths during conversion

**Decision**: In one conversion service transaction, remove password, second factors, provider/SSO links and active sessions, expire email login tokens, replace email, and ensure every authentication entry path refuses direct login for a team user. Preserve team user app connectivity only through a manager-linked switch session.

**Rationale**: Password deletion alone does not disable email-token, social, managed identity, or existing-session access. Existing credential-lock and revocation methods should be reused.

**Alternatives considered**: Leave credentials but mark the user inactive, or remove only the password. These can interfere with posts/group ownership or leave alternate login paths open.

### 4. Extend existing post and review flows with distinct author and actor

**Decision**: Authorize the acting person through team membership, but run post permission, rate-limit, slow-mode, post-count, notification, and visible-author behavior as the team user. Carry both identities through `NewPostManager` and `ReviewableQueuedPost` so approval publishes as the team and preserves writer attribution.

**Rationale**: Existing `PostCreator` and reviewable code already implement standard posting and review lifecycle, but their default target author is a single user. The feature needs that author/actor distinction without bypassing ordinary rules.

**Alternatives considered**: A parallel team posting or moderation subsystem, or post under the writer and rewrite author later. A parallel subsystem duplicates core rules; rewriting after publication risks incorrect accounting and notifications.

### 5. Store creation attribution separately and reuse revision actor data for edits

**Decision**: Add a durable attribution row for the initial team post writer once published. Retain team/writer IDs in `ReviewableQueuedPost` payload while pending or rejected, then transfer them to the attribution row in the approval transaction. Use existing revision/editor records for subsequent edits, and expose all contributor data only when the viewer may see group members.

**Rationale**: Existing revision history records editors but does not provide a stable, queryable initial writer field for team post listings. A team-specific association keeps public authorship unchanged; the reviewable already persists pending/rejected content and can retain its private author context until approval.

**Alternatives considered**: Overload `posts.user_id` or store only a JSON/custom field for published attribution. `posts.user_id` must remain the team; opaque custom fields are harder to constrain, query, and consistently serialize.

### 6. Use a first-class switched-session record

**Decision**: Persist the manager, team user, and active authentication/session linkage for switch and switch-back. Check owner status on each request and retain session history after logout/revocation.

**Rationale**: The existing impersonation mechanism is intentionally admin-only and does not model group-owner authority or ordinary mobile session persistence.

**Alternatives considered**: Reuse admin impersonation or change only a client-side current-user selection. The first has mismatched security/expiry semantics; the second cannot securely authorize server requests or identify the initiating manager.

### 7. Use team-owned notifications for shared read state

**Decision**: Keep notifications addressed to the team user's `Notification` rows. Expose them through member-authorized team endpoints; mark reads against the same team user so all writers/managers see the shared state. Route mail to the configured team incoming address, falling back to `SiteSetting.notification_email`.

**Rationale**: This preserves existing notification generation and makes `read` state naturally shared without copying notification rows per member.

**Alternatives considered**: Duplicate notifications into each member's feed or add a second independent notification store. Both create synchronization and unread-count complexity.

### 8. Gate attribution at every serialization boundary

**Decision**: Add a shared permission predicate based on the associated group's current member visibility and apply it separately to standard post JSON, group-page post JSON, and webhook output.

**Rationale**: The same post can be rendered in multiple interfaces and sent to external consumers. A base serializer field could leak attribution in contexts that lack group visibility information.

**Alternatives considered**: Expose attribution only on the group page or return it unconditionally for signed-in users. Those options fail the visibility requirement or leave other consumers inconsistent.

## Defaults and Clarification Resolution

- Feature enablement defaults off during beta; general-availability rollout changes its default to on. Configuration and data remain intact when disabled.
- `max_team_accounts` defaults to 10 and counts team accounts rather than group members.
- A team user's email is the group's configured incoming email when present; otherwise use `SiteSetting.notification_email`.
- No unresolved technical unknowns remain for this plan. Endpoint names and detailed payload fields are proposed in [contracts/team-accounts-api.md](contracts/team-accounts-api.md) for implementation review.
