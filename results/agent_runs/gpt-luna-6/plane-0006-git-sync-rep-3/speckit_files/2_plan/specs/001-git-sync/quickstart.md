# Git Sync Quickstart Validation

This guide describes manual end-to-end checks for an implementation of the Git Sync contract. It validates the feature from Plane's UI and provider webhook delivery without prescribing implementation code. Data relationships are detailed in [data-model.md](data-model.md); route behavior and safe response fields are in [contracts/git-sync-api.md](contracts/git-sync-api.md).

## Prerequisites

- A local Plane checkout with dependencies installed and `.env` prepared. If needed, run `./setup.sh` from the repository root.
- A local development stack started with `pnpm dev` (API and infrastructure follow the repository's local Docker setup; the web app is available on port 3000).
- A test workspace with workspace-admin and project-admin users, one project with at least three states including a Completed-group state, and at least one editable issue.
- A test GitHub.com app installation or GitLab group/token. For self-managed validation, also have a reachable test instance and its optional CA certificate bundle. Use a disposable repository.
- For webhook checks, the Plane callback URL must be reachable from the provider. If local ingress is not exposed, perform that scenario against a reachable staging environment.

## 1. Create and diagnose a connection

1. Sign in as workspace admin and open the Git Sync workspace settings.
2. Create a GitHub.com or GitLab connection using the flow documented in [git-sync-api.md](contracts/git-sync-api.md). Repeat on a test self-managed host using its exact base URL and, if needed, CA bundle.
3. Run **Test connection** and inspect each diagnostic result, HTTP status, elapsed time, and response excerpt.
4. Open connection details and inspect the browser network response.

**Expected**: The connection shows provider, account, owner, host when applicable, and health status. Diagnostics distinguish credential/permission/address failures and bound response content to 2 KB. Saved credentials never appear in list/detail/test responses. The generated webhook secret appears only in the initial setup or rotation response.

## 2. Link a repository to multiple projects and unlink

1. As project admin, open project Git Sync settings and select a repository through a workspace connection.
2. Link the same repository to a second project.
3. Confirm each project's settings list the repository and its associated connection.
4. Unlink it from the first project and inspect its prior Development history.

**Expected**: One canonical repository is linked to two projects. Unlink removes only the first project association; existing history remains visible and a subsequent delivery applies only through the remaining active project link.

## 3. Receive activity, resolve references, and automate state

1. Configure the event mappings for branch creation, PR/MR opened, ready, merged, and closed without merge.
2. In the provider repository, create a branch with a case-varied Plane identifier, then open a PR/MR with one issue identifier in its title and another in its description. Include a supported closing keyword for one reference.
3. Deliver the provider's webhook test or produce the corresponding repository events. Inspect the sync log and the relevant Plane items.
4. Merge the PR/MR and deliver the merge event. Repeat delivery through the provider or the Plane replay endpoint.
5. Repeat once for an issue already in a Completed-group state.

**Expected**: Branch and PR/MR appear in Development; each case-insensitive identifier resolves workspace-wide, including a different project. Mapped transitions use the target issue project's active repository link and record a matched member or Git Sync bot actor. A closing keyword acts only after merge. The completed item stays completed. Repeated delivery/replay produces no duplicate activity or transition. Valid events meet the spec's delivery objective: 95% within 30 seconds and median below 5 seconds.

## 4. Verify Development visibility and personal attribution

1. Connect a personal GitHub or GitLab account from profile settings.
2. Link a repository available through that connection and create provider activity from the connected identity.
3. Open the item as its member, a restricted guest with item access, a user without item access, and a different member who is not the personal-connection owner.

**Expected**: The Development panel shows branches, PRs/MRs with author/state/CI, and at most the 20 latest commits with provider links. The connected Plane member receives attribution. Development data follows the same visibility rules as the issue. A non-owner cannot manage the personal connection.

## 5. Verify summary comments and item actions

1. Enable summaries (the default) and open a PR/MR referencing at least one issue.
2. Change its references or a referenced issue's state and allow processing to refresh the comment. Repeat with more than ten references, then disable summaries and process a new PR/MR.
3. From an editable issue, create a branch and draft PR/MR using a linked repository. Repeat as a user without edit permission.

**Expected**: One Plane-authored comment contains each issue's identifier, title, state, priority, assignees, and Plane link, then edits in place after changes. More than ten entries are collapsible; disabled summaries are neither created nor updated. Branch starts from the default branch and follows `<identifier>-<slugified-title>`; draft title contains the identifier. A user without edit access cannot perform these actions.

## 6. Inspect logs, redaction, replay, and retention

1. Cause one failed provider request (for example, use a revoked test token) and one valid webhook delivery.
2. Inspect logs as workspace admin and project admin. Inspect connection diagnostics and error-reporting breadcrumbs in the configured monitoring environment.
3. Replay the inbound delivery as workspace admin; attempt replay as project admin.
4. In a test database, create expired and unexpired log entries and run the normal cleanup task.

**Expected**: Workspace admins see workspace entries; project admins see only entries for their linked repositories. Logs show inbound event/delivery/repository/result/error/payload and outbound method/URL/redacted headers/status/duration/response headers/2 KB response excerpt. Saved credentials are absent. Payload details do not enter error-reporting breadcrumbs. Workspace admins can replay; project admins cannot. Cleanup removes expired logs after 30 days and eligible orphaned activity after 90 days.

## 7. Validate legacy migration and rollout gate

1. On a copy of a legacy database, run generated migrations and the Git Sync data migration.
2. Compare legacy repository, project-link, issue-sync, and comment-sync counts with migrated records for the 214-workspace launch cohort; inspect unmigrated credentials and mark affected connections for reconnection.
3. Verify the old settings page is read-only and explains the new Git Sync location.
4. Verify workspace availability gating under Cloud beta configuration and default enablement for the self-managed 1.16 target.

**Expected**: Repository links and historical synchronization records reconcile without source-row deletion. Migration is restartable, logs discrepancies, and does not silently drop invalid records. Legacy settings do not permit conflicting writes. Rollout follows the dates/targets in FR-021.

## Automated checks for implementation

Run the API test workflow described in `apps/api/tests/RUNNING_TESTS.md` and the repository's relevant web package checks after implementation. At minimum, cover adapter normalization, token redaction, authorization scopes, signature verification, duplicate delivery, cross-project identifier lookup, Completed-state protection, comment upsert, provider actions, cleanup retention, and migration restartability. This plan step does not execute tests.
