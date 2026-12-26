# Contract: Event Inventory

The published inventory will be `docs/audit-events.md`: every action, when it is recorded, its target and its metadata. A unit test keeps it equal to the registered actions. All actions in `models/audit/action.go` today remain, with the same names.

This document lists what must be added. New actions are recorded in compliance mode only. File locations are starting points from a code review and must be confirmed during implementation.

## New actions

`{owner}` stands for the `repository`, `organization`, `user` or `system` variants that apply.

### Authentication

| Action | Recorded when | Where |
|---|---|---|
| `user:authentication:fail:password` | Wrong password or prohibited sign-in for an existing account, by any source and entry point | `services/auth/signin.go` |
| `user:authentication:fail:passkey` | Failed or cloned passkey | `routers/web/auth/webauthn.go` |
| `user:authentication:fail:policy` | Basic authentication refused because WebAuthn is enrolled | `services/auth/basic.go` |
| `user:authentication:fail:ssh` | A known key or its account is refused | `routers/private/serv.go` |
| `user:authentication:token:reuse` | Reuse of a remember-me or OAuth2 refresh token | `routers/web/auth/auth.go`, `oauth2_provider.go` |
| `user:twofactor:scratch` | Recovery code used | `routers/web/auth/2fa.go`, `password.go` |

### User accounts

| Action | Recorded when | Where |
|---|---|---|
| `user:block:add`, `:remove`, and `organization:block:…` | Blocking | `services/user/block.go` |
| `user:password:mustchange` | Password change required or waived | `services/user/update.go`, `models/user/must_change_password.go` |
| `user:rights:update` | Git hook, local import, organization creation, repository limit or login name changed | `services/user/update.go` |
| `user:serviceaccount:update` | Service-account mark changed | new |

### Repositories

| Action | Recorded when | Where |
|---|---|---|
| `repository:units:update` | Features or merge settings changed | `services/repository/setting.go` |
| `repository:publicaccess:update` | Anonymous or signed-in access changed | `routers/web/repo/setting/public_access.go` |
| `repository:template:update` | Template flag changed | API `repo.go`, `hook_post_receive.go` |
| `repository:branch:remove`, `:rename`, `:forcepush` | | `services/repository/branch.go`, `push.go` |
| `repository:branch:protection:reorder` | | `models/git/protected_branch.go` |
| `repository:githook:update`, `:remove` | Contents are not recorded | web and API Git hook handlers |
| `repository:lfs:remove`, `:unlock` | Object deleted, lock forced | `routers/web/repo/setting/lfs.go` |
| `repository:mirror:pull:settings` | Interval, credentials (changed only) | web and API mirror settings |
| `repository:attachment:remove` | | `models/repo/attachment.go` callers |
| `issue:history:delete`, `pr:history:delete` | | `routers/web/repo/issue_content_history.go` |

A visibility change that cascades to forks records one event per fork. Orphan removal by `doctor` records `repository:delete`.

### Organizations and teams

| Action | Recorded when | Where |
|---|---|---|
| `organization:invite:add`, `:remove` | Address recorded | `services/org/team_invite.go`, `routers/web/org/teams.go` |
| `organization:member:visibility` | | `models/organization/org.go` callers |
| `organization:email:update` | | `services/org/org.go` |

Removing a member also records one `organization:team:member:remove` per team left.

### Packages

| Action | Recorded when | Where |
|---|---|---|
| `{owner}:package:rule:add`, `:update`, `:remove` | Cleanup rules | `routers/web/shared/packages/packages.go` |
| `{owner}:package:link`, `:unlink` | | `services/packages/package_update.go` |
| `{owner}:package:file:remove` | File deleted, version kept | `services/packages/packages.go` |
| `{owner}:package:yank` | Cargo yank and unyank | `routers/api/packages/cargo` |
| `user:package:key:regenerate` | Chef key | `routers/web/user/setting/packages.go` |

Automated cleanup, user purge and Terraform state deletion record the existing `…:package:remove`.

### Actions

| Action | Recorded when | Where |
|---|---|---|
| `actions:run:approve`, `:cancel`, `:delete` | | `services/actions` |
| `actions:artifact:delete` | Deletion by a person, not expiry | `models/actions/artifact.go` callers |
| `{owner}:actions:permissions` | Token permissions, cross-repository access, collaborative owners | `routers/web/repo/setting/actions.go`, `routers/web/shared/actions/general.go` |
| `{owner}:actions:scopedworkflow:update` | Required or scoped workflows | `routers/web/shared/actions/scoped_workflows.go` |
| `{owner}:runner:register` | Runner is the actor | `routers/api/actions/runner/runner.go` |

### Site administration

| Action | Recorded when | Where |
|---|---|---|
| `system:cron:run` | Task started by a person, who is also the actor of what it does | `services/cron/tasks.go` |
| `system:queue:update`, `:clear` | | `routers/web/admin/queue.go` |
| `system:notice:remove` | | `routers/web/admin/notice.go` |
| `system:process:cancel` | | `routers/web/admin/stacktrace.go` |
| `system:logging:update` | Logging paused, resumed, SQL logging switched | `routers/private/manager.go` |
| `system:regenerate` | Hooks or keys regenerated | `cmd/admin_regenerate.go` |

### Audit log

| Action | Recorded when |
|---|---|
| `system:audit:compliance` | Mode turned on or off |
| `system:audit:stream:add`, `:update`, `:enable`, `:disable`, `:remove`, `:finalfail`, and `organization:audit:stream:…` | Destination changed, or its last event could not be sent |
| `system:audit:retention:update`, `:cancel` | |
| `system:audit:hold:add`, `:lift`, `:cancel` | |
| `system:audit:redaction:add`, `:remove`, and `organization:audit:redaction:…` | |
| `system:audit:export`, `organization:audit:export` | Filters and count recorded |
| `system:audit:verify` | |
| `system:audit:purge` | Count, range, policy and undelivered events |
| `system:audit:checkpoint` | |
| `system:audit:gap` | Events could not be recorded |
| `system:audit:tamper` | A record inserted outside Gitea, or a policy digest mismatch |

## Existing events to complete

| Problem | Events |
|---|---|
| Only the new value | Authentication source, user type, active, admin, restricted, sign-in prohibition, primary email, repository visibility, organization visibility through the API, default branch, collaborator and team permission, mirror address, trust model, OAuth2 grant scope |
| No changed fields | System settings, branch and tag protection, webhooks, OAuth2 applications, projects, authentication sources, teams (also recorded when nothing changed) |
| Value must not be recorded | Variables: only that the value changed |
| Missing detail | Two-factor failures: method. Password change: by the user, an admin or recovery. User deletion: whether content was purged. |
| Wrong attribution | First user made admin has actor "Unknown". Organization visibility through the API uses `user:visibility:update`. A rejected transfer looks cancelled: add `outcome`. |
| Can be lost on an error path | User, repository, wiki and issue deletion, repository rename, mirror address, push mirror, release deletion |

## Not recorded

Reads (except audit exports), ordinary pushes and package uploads, OAuth2 token refreshes, successful sign-ins, appearance settings such as avatars and themes, and failed sign-ins with an unknown name. Successful sign-ins are not privileged actions under the specification's definition.

## Confirmed during implementation

| Question | Outcome |
|---|---|
| `doctor` fixes | Only `delete-orphaned-repos` removes something people could still care about; it records `repository:delete` with `reason`. The other fixes delete rows whose repository, issue or owner is gone, correct counters and wrong owner columns, collect unreferenced files, or restore hooks that Gitea generates. They change nobody's access and are not recorded. |
| `cmd/migrate_storage.go` | Copies files to another storage and changes nothing in Gitea. The switch itself happens in `app.ini`. Not recorded. |
| Repositories generated from templates | One `repository:create` with `template` and the list of what was `copied` |
| Wrong current password on the account page | `user:authentication:fail:password` with `reason` |
| Package registries | Every deletion of a version records `…:package:remove`, and of a single file `…:package:file:remove`: registry APIs, web, container manifests and blobs, Terraform state, cleanup rules and owner purge. Not recorded: undoing a failed upload, overwriting a file or container tag by an upload, expired uploads, and generated indexes. |
