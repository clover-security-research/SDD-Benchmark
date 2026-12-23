# Research: Team Accounts

## Decisions

### Keep the existing `User` as the team identity and store team configuration separately

**Decision**: Add a one-to-one team configuration record linked to the converted user and its group. Keep the account itself as the public post author and retain its existing identifier, profile, community roles, and history.

**Rationale**: Discourse post ownership, user history, badges, staff status, and profile are already attached to `User`. Converting in place avoids rewriting existing content or references. A separate configuration record gives the optional feature its own uniqueness and validation rules without overloading common user fields.

**Alternatives considered**: Create a new team/group identity independent of `User` (conflicts with the requirement to preserve existing identity/history); place group, categories, and review configuration directly on every user (adds feature-specific nullable fields to the common account model); represent conversion as suspension (changes moderation and posting behavior and prevents the account from acting as a team).

### Derive team roles from live group membership

**Decision**: Treat a current `GroupUser` row as writer access and its `owner` flag as manager access. Use the linked group's existing membership, join, request, automatic membership, visibility, and owner-management behavior. Re-check role at every protected server action.

**Rationale**: `GroupUser` and the group manager lifecycle already represent membership and ownership. Deriving roles avoids stale duplicated team membership and lets membership changes take effect on the next request. Use `Guardian#can_see_group_members?` for attribution and Team-page visibility.

**Alternatives considered**: Copy writers/managers into a team-specific membership table (duplicates group state and can drift); cache role on the user's session (does not promptly honor removal or owner demotion).

### Use a team account service for safe conversion and reversion

**Decision**: Perform convert/revert as admin-authorized, transactional service operations. Validate feature enablement, account/group uniqueness, and site maximum under concurrency-safe database constraints. Clear all usable credentials and revoke account sessions, push subscriptions, and API/session credentials using the existing credential and session mechanisms. Add a persistent team-account marker that every direct authentication route checks. Never restore the old credentials on reversion.

**Rationale**: `User#revoke_family_sessions!` is the existing family-wide revocation seam. Direct password, email-link, social, SSO, and passkey paths do not share one generic team-disabled check, so the marker must be checked across authentication entry points and current-user resolution. The normal password-removal helper has intentional associated-account/passkey and OTP constraints and should not be assumed to perform a complete conversion. Conversion must not merely hide login controls or suspend the account.

**Alternatives considered**: Only clear the password (leaves other login providers and sessions usable); only revoke sessions (allows new sign-in); suspend the account (affects normal user behavior and does not encode team state); treat current feature disablement as permission to sign in (violates the persistent security boundary).

### Separate effective author from the authenticated writer in shared post flows

**Decision**: Extend the shared post create/update authorization and creation path with an explicit team account/effective author while retaining the authenticated writer as actor. Validate role and configured category server-side. Evaluate posting permission, rate limits, slow mode, count, and notifications as the team user. Apply the same policy to REST and supported integration paths, including MCP, and keep edits available outside currently configured categories when the post is team-authored.

**Rationale**: `PostsController` converges web and API posting into `NewPostManager` and `PostCreator`; post validation and accounting depend on the effective `User`. `PostCreator` already distinguishes an actor from the created post's `user`, but current APIs do not let users choose another author. MCP has a separate write tool and must use the same authorization policy rather than bypass it. Client-provided user IDs alone are not authority.

**Alternatives considered**: Create as the writer and swap `posts.user_id` afterward (bypasses the team's permissions/accounting and can leave side effects under the wrong user); perform only a UI-level author switch (not secure for API/mobile/integrations); allow team identity only while editing in configured categories (contradicts the edit-after-move requirement).

### Persist private attribution for team post creation and edits

**Decision**: Persist a team attribution event for initial creation and each edit, tied to the team configuration, post, individual actor, event kind, and corresponding revision when present. Use `PostRevision.user_id` as the existing revision editor source where useful, but make the team attribution contract explicit and durable. Public post author remains the team user. Serialize attribution only for viewers allowed to see the group's members, including revision and post-event payloads.

**Rationale**: Post revisions already record the editor (`PostRevision.user_id`); the initial creation actor is not retained as a public post field. `Post#acting_user` is transient. `PostSerializer`, `PostRevisionSerializer`, and event serializers are separate exposure points, and ordinary post visibility does not grant permission to see group membership.

**Alternatives considered**: Store only a single creator field (does not preserve each editor); expose ordinary revision usernames to all post readers (leaks writer identity); infer creator from `Post#acting_user` (not persisted).

### Reuse `ReviewableQueuedPost` for writer posts awaiting approval

**Decision**: Route only new writer-created team topics/replies with review enabled through the existing queued-post reviewable. Preserve team effective author and writer attribution in the queue payload, publish under the team user at approval time, and retain existing manager/staff moderation actions. Managers publish new posts directly; edits continue through the normal revision flow and do not enter the queue.

**Rationale**: `NewPostManager` and `ReviewableQueuedPost` already handle post queues, notifications, approval/rejection, and publication. Their default flow uses the queued writer as the post author, so the team effective author must be represented explicitly and applied when approval creates the post.

**Alternatives considered**: Add a parallel team-only moderation queue (duplicates review UI and moderation lifecycle); create a hidden ordinary post and later reveal it (risks exposing content and changes moderation semantics); queue all team edits (contradicts FR-020).

### Add a team-aware notification feed with shared read state

**Decision**: Keep notifications owned by the team `User`, and extend the notification query/read path to include team notifications for each currently authorized writer/manager. Use the notification's existing shared read state, dynamically authorize access on every request, include its unread count in the menu, and deliver email only to the team's configured group incoming address.

**Rationale**: Existing notifications and unread counts are user-owned and feed-scoped. Group message summaries do not represent a team's account notifications. `Group.incoming_email` is an inbound routing field, so sending outbound team mail must explicitly use it as a destination through existing delivery facilities.

**Alternatives considered**: Duplicate each team notification for every member (multiplies records and produces inconsistent per-member read state); expose all group content to any logged-in member (violates current membership access); fall back to personal email addresses (explicitly prohibited by the spec).

### Provide a manager-only team switch using session context, not admin impersonation

**Decision**: Add a switch action that requires current manager role and records the manager as the session actor while resolving ordinary work as the team `User`. Provide a persistent return-to-manager action and preserve standard session expiry and remember-me semantics. Reuse auth-token/session plumbing where compatible, but do not reuse admin impersonation authorization as-is.

**Rationale**: Existing impersonation demonstrates resolved-user/session plumbing but is admin-only and records a different actor relationship. Team account session history must identify the manager. The repository exposes shared API behavior but no separate mobile UI, so mobile consumes this session contract.

**Alternatives considered**: Share the team's password (violates the goal and sign-in boundary); use admin impersonation (wrong authorization policy); issue a separate, longer-lived team credential (breaks ordinary session lifetime and creates another secret to manage).

### Use the site's member-list visibility rule for all private team surfaces

**Decision**: Gate writer attribution, roster, recent-post writer details, and team notification contents using `Guardian#can_see_group_members?` or a narrower authorization derived from that policy. Apply the same check to REST responses, revision history, webhooks/events, and MCP responses that expose attribution.

**Rationale**: Group serializers and member endpoints already centralize visibility around this Guardian predicate. Writer identity is private team membership information even when its post is public.

**Alternatives considered**: Use public post visibility (too permissive); allow only managers (unnecessarily restrictive compared with the spec); check only the Team page (leaves API/event leaks).

## Repository Patterns Consulted

- `app/models/user.rb`: credential and session lifecycle, including `revoke_family_sessions!`.
- `app/models/group.rb`, `app/models/group_user.rb`, and `lib/guardian.rb`: group ownership, membership, and member-list visibility.
- `app/services/staff_action_logger.rb` and `app/models/user_history.rb`: staff audit history.
- `app/controllers/posts_controller.rb`, `lib/new_post_manager.rb`, and `lib/post_creator.rb`: shared creation paths and writer/effective-author separation.
- `lib/post_revisor.rb`, `app/models/post_revision.rb`, `app/serializers/post_serializer.rb`, and `app/serializers/post_revision_serializer.rb`: edit attribution and exposure points.
- `app/models/reviewable_queued_post.rb`: approval and rejection lifecycle.
- `app/queries/notification/feed.rb`, `app/models/notification.rb`, and `app/controllers/notifications_controller.rb`: user-scoped notification access and unread counts.
- `app/controllers/admin/impersonate_controller.rb`, `app/models/user_auth_token.rb`, and `lib/auth/default_current_user_provider.rb`: session switching precedent and its admin-specific boundary.
- `lib/discourse_mcp/tools/topic_writes.rb`: separate integration write path requiring shared team authorization.

## Resolved Assumptions

- The site setting defaults off for beta; general availability changes the configured default to on. Disabling the setting hides team actions but never restores direct login for converted accounts.
- The initial creator and each editor are retained as private attribution events. Existing non-team posts and edits are unchanged.
- Existing group settings remain authoritative, and no team-specific shadow membership list is created.
- The shared REST API is the mobile interface contract in this repository; the mobile UI itself is outside this checkout.
- Team notifications have no personal-email fallback when the group has no incoming address.
- Proposed route names and exact response envelopes in the API contract are design contracts for implementation; they can follow nearby Discourse conventions while preserving the listed semantics.
