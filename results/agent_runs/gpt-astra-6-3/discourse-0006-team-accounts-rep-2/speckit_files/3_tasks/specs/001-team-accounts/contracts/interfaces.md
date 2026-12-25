# Proposed HTTP and UI contracts

Paths are relative to the site root and accept JSON. Existing routes retain their normal envelopes. New writes use authenticated sessions with CSRF protection or explicitly scoped API credentials tied to an individual. Require the same Guardian checks for both. Never accept a claimed writer, editor or reviewer. Reject unbound team API identities. Browser switching requires the individual's completed login and required factors.

| Method and path | Input and authorization | Success |
|---|---|---|
| POST /admin/users/:id/team-account | Admin, confirmed=true, exactly one of group_id or new_group_name, category_ids[] | 201 with team_account_id, user_id, group_id, category_ids, review_required, lock_version |
| DELETE /admin/users/:id/team-account | Admin, current team_account_id, allowed while disabled | 204 |
| GET /groups/:id/team | Group and member-list visibility, management controls independently gated | 200 with settings, roles and paginated visible recent posts with credit. Managers/staff may access settings independently of roster visibility. |
| PUT /groups/:id/team | Owner or staff, lock_version, category_ids and/or review_required | 200 with updated settings and version |
| GET /team-accounts/choices | Personal session or scoped user, category_id or topic_id, optional post_id for edit | 200 with eligible team_account_id, username, avatar_template and capabilities. No unrelated profile or inbox data. |
| POST /posts | Existing fields plus optional team_account_id, delegated create scope | Normal post result with team author or 202 with reviewable_id and status pending |
| GET /posts/:id and PUT /posts/:id | Optional team_account_id and delegated source or edit scope respectively, normal edit body | 200 with current raw source for eligible edit or normal updated post |
| PUT /review/:id/perform/:action_id | Team approve or reject action, current owner of that team or staff | Normal review result, created post reference only if visible |
| POST /session/team-account | Owner, team_account_id, current device | 201 with effective user and return capability |
| DELETE /session/team-account | Original authenticated principal, including after demotion | 204 and refresh personal state |
| GET /team-accounts/notifications | Current member, cursor | 200 with team, usual title and excerpt per item, next cursor, personal and team unread totals |
| PUT /team-accounts/:id/notifications/read | Current member, notification_ids[] belonging to that team | 204, idempotent |

Use 401 for missing authentication, 403 for denied actions, 404 for invisible resources, 409 for stale selection/version, duplicate decision or conversion conflict, 422 for invalid inputs and 429 for rate limits. Preserve existing route error conventions. Never retry as Me. Return a localized reselection error and preserve draft text.

## Presentation and delivery

- Admin > Users > Team account suggests a normalized name such as support-team. Show identity privileges, joining rules including automatic enrollment, public credit risk, inbox excerpts and credential retirement before confirmation. Provide reversion and new-address reset flow.
- Group Team tab shows writer and manager roles, categories, review toggle and recent visible posts. Composer defaults to Me, remembers a valid choice per person/topic locally, refreshes on context change and displays the selected avatar. Expose the reply entry point even if only a team qualifies. Edit reloads the latest raw text.
- Queue lists only matching teams for owners and all applicable items for staff. Pending receipt is private. No public topic, search result, event or notification before approval.
- User menu offers owner switch and member Team notifications. Show effective identity and Switch back on every switched page, including mobile. Sessions identifies the manager. Hub authorization uses existing device/key flows bound to the individual and team. Refresh or clear cached identity on return or revocation.
- Post JSON may include team_writer and revision JSON team_editor, each with username and avatar_template, only after both visibility checks. Render “written by @username” with avatar. Omit absent or forbidden fields entirely, including IDs in history and activity. Never expose review metadata publicly.
- For post_created and post_edited webhook deliveries require matching event subscription, explicit team attribution scope and a bound viewer with current group, roster and content visibility. Enrich each delivery separately with team_writer and, for a new revision, team_editor. Recheck on retries. Unbound hooks receive ordinary public fields only. Apply the same omissions to API responses without attribution scope.
