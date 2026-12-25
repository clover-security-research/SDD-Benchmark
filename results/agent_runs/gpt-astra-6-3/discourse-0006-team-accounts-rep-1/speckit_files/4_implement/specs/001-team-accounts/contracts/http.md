# Proposed Rails JSON contracts

Use site-relative paths, JSON objects, existing session CSRF protection and strong parameters. API calls require both endpoint scope and an authenticated individual principal. Resolve the actor from credentials. Never accept caller-selected writer, manager or reviewer ids as proof. Prevent direct team API usernames. Apply existing read/write scope restrictions to the effective destination too.

| Method and path | Input and authorization | Success |
|---|---|---|
| POST /admin/users/:id/team-account.json | Admin, confirmed=true, exactly one of group_id or new_group_name, category_ids[] | 201 with conversion id, user_id, group_id, category_ids and review_required |
| DELETE /admin/users/:id/team-account.json | Admin, confirmed=true and conversion id, available while disabled | 204. Offer existing admin email change and password reset to a fresh verified destination. |
| GET /groups/:id/team.json | Group visibility and enabled feature | 200 with configuration, permitted managers and writers, paginated readable recent posts and permitted writer summaries |
| PUT /groups/:id/team.json | Manager or staff, conversion id and category_ids[] and/or boolean review_required | 200 updated configuration |
| GET /team-accounts.json | Personal session or scoped caller | 200 with current conversions, team user summaries, categories and can_switch for that actor |
| POST /posts.json | Existing topic or reply fields plus optional team_account_id identifying conversion | Existing post result or 202 with proposal_id and status pending. No public topic or post id for team queue. |
| GET /posts/:id.json | Existing raw retrieval with include_raw=true and team_account_id | 200 with current raw and version for permitted team forum edit |
| PUT /posts/:id.json | team_account_id and existing post[raw], original text conflict fields | 200 with revised post or unchanged version after qualifying grace edit |
| GET /team-accounts/:id/proposals.json | Current manager or staff | 200 paginated pending ids, submitted text, destination, submission time and permitted writer summary |
| POST /team-accounts/:id/proposals/:proposal_id/decision.json | Current manager or staff, decision approve or reject | 200 with final status and post_id when published or site queue status |
| POST /team-accounts/:id/switch.json | Personal web or Hub session, current manager only | 201 with switch id, effective team summary and return affordance |
| DELETE /team-accounts/switch.json | Originating authenticated session, including after demotion | 204, resume personal context |
| GET /team-accounts/notifications.json | Personal writer or manager | 200 with paginated items including team summary and normal previews, team and personal unread counts |
| PUT /team-accounts/:id/notifications/:notification_id/read.json | Current member or owner, notification belongs to that team | 204 including already read |

Return 401 for missing authentication, 403 for lost role, disabled use or inadequate scope, 404 for concealed resources, 409 for stale conversion, duplicate decision or capacity/link conflict, 422 for invalid fields and 429 for applicable rate limits. Use localized Discourse errors. Never retry rejected delegation as personal. Omission of team_account_id in personal context retains normal behavior. In switched context derive the team from the switch and reject conflicting selectors.

## Rendering and events

Post reads and post_created/post_edited webhook deliveries may include team_writer with id, username and avatar_template. Revision reads and edit events may include team_editor in the same shape. Require readable content and visible source roster for each identity. Integrations additionally need explicit team attribution read scope and matching post/event access. Bind opted-in webhooks to a permission-bearing principal and recheck at dispatch. Omit fields for unbound or unauthorized recipients. Keep public author and ordinary editor fields team-based. Apply identical filtering to nested payloads, excerpts, caches and live updates. Broadcast invalidations to authorized users and fetch filtered data again.

## Hub and web

Expose switch id, active username and return action in current session bootstrap. Bind requests to the displayed switch context so a stale tab cannot write as a different identity. On loss return an authorization error for the stale action and refresh personal bootstrap. Never issue a reusable independent team login. Show initiating manager on team session entries. Hub must support the same switch, persistent banner, return, scoped device registration and revocation. Native client changes ship separately.
