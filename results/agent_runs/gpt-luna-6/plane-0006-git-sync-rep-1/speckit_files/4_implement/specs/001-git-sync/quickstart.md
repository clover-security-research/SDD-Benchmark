# Git Sync Quickstart Validation

This guide validates the completed Git Sync implementation. It covers migration and backend contracts, provider delivery processing, authorization, and the principal web flows. See [the API contract](contracts/git-sync-api.md) for endpoint details and [the data model](data-model.md) for persisted records and lifecycle rules.

## Prerequisites

- Docker and Docker Compose v2 for API tests.
- Node.js/pnpm versions supported by the repository for web checks.
- A disposable Plane workspace with workspace-admin, project-admin, member, and restricted-guest accounts.
- Provider test credentials for GitHub.com and GitLab; optionally a reachable GitHub Enterprise Server or self-managed GitLab test instance with a test CA bundle.
- A provider test repository with a default branch. Configure no production repository or credential in test environments.

For self-managed installations, Git Sync is enabled by default. Set `GIT_SYNC_ENABLED=false` to make it unavailable at the instance level. Cloud deployments must set both `GIT_SYNC_ENABLED=true` and `GIT_SYNC_CLOUD_BETA_ENABLED=true`, then enable the feature for eligible workspaces. Configure `GIT_SYNC_GITHUB_WEBHOOK_SECRET` with the GitHub App webhook secret; GitHub Enterprise and GitLab connections use the one-time secret returned by the connection prepare route.

Generate local app environment files once from the repository root:

```bash
./setup.sh
```

## Automated validation

Run the focused Git Sync security and reference parsing tests:

```bash
cd apps/api
uv run pytest plane/tests/unit/services/test_git_sync_security.py
```

These tests cover canonical provider URL validation, payload redaction, work-item identifier parsing, and raw-body webhook signatures. Provider integration and authorization scenarios should also be exercised in an isolated Docker API stack.

Run repository-wide type and lint checks after the focused tests:

```bash
pnpm check:types
pnpm check:lint
```

## End-to-end scenarios

### Implemented route surface

- Workspace settings and connection management: `/api/workspaces/{slug}/git-sync/`, `/connections/`, `/connections/test/`, `/connections/prepare/`, and `/available-connections/`.
- Personal connections: `/api/workspaces/{slug}/git-sync/personal-connections/`.
- Project repository links: `/api/workspaces/{slug}/projects/{project_id}/git-sync/repositories/` and the equivalent `/api/v1/` route.
- Work-item Development reads: `/api/workspaces/{slug}/projects/{project_id}/work-items/{issue_id}/development/` and the equivalent `/api/v1/` route.
- Provider webhooks: `/api/integrations/git-sync/webhooks/github/` and `/api/integrations/git-sync/webhooks/{setup_id}/`.
- Diagnostics and replay: `/api/workspaces/{slug}/git-sync/logs/`, the project-scoped log route, and `/deliveries/{delivery_id}/replay/`.

### 1. Connect, test, and link a repository

1. As a workspace admin, enable Git Sync and run the connection test for GitHub.com or GitLab. Confirm each identity/version result has its status, elapsed time, and bounded response excerpt.
2. Repeat with self-managed provider credentials and a test CA bundle. Confirm the provider can be reached without an instance-level host change and that a bad certificate fails with verification enabled.
3. Save the connection and confirm connection lists/details show provider, account, host where applicable, connecting member, and status, but no token/private key/webhook secret.
4. As a project admin, browse repositories available from both a workspace connection and a member's personal connection; link the same repository to two projects. Verify the new links inherit workspace event-to-state-group defaults and each project can map to its own exact states.

### 2. Process activity and enforce access

1. Deliver a signed push, branch, pull/merge request, and commit event whose branch/title/body/message includes a case-insensitive work-item identifier. Confirm records appear on the expected item's Development panel, including provider links, request state/CI, and no more than the 20 newest commits.
2. Repeat one delivery and then replay it from the workspace sync log. Confirm the event is de-duplicated and activity/state changes are not repeated.
3. Link a repository to one project and reference a work item from another project in the same workspace. Confirm it resolves; unlink the source project and confirm subsequent events stop associating through that link while recorded history remains.
4. As a user who cannot view a restricted guest's work item, request the Development panel through both UI and API v1. Confirm no Git details are returned. Confirm a project admin sees only log entries associated with their project's repository links.

### 3. Verify state automation and summaries

1. Configure opened, ready-for-review, merged, closed-without-merge, and default-branch commit mappings. Deliver each supported event and a closing-keyword request/commit. Confirm actor resolution follows personal connection, matching member email, then workspace Git Sync identity.
2. Confirm completed items are never moved back to non-completed states and that repeated/out-of-order provider events do not duplicate activity or state changes.
3. Enable summaries, open a request that references multiple work items, then change a referenced item state. Confirm one provider comment is updated with current item context. Disable summaries and confirm later changes do not create or edit it.

### 4. Start code work and inspect diagnostics

1. From an editable work item, create a branch and draft pull/merge request through its linked repository. Confirm identifier and readable slug appear in the branch/title, and the selected link's connection performs both actions.
2. Inspect workspace and project sync logs. Confirm the 30-day view, project scoping, request/response status and headers, duration, and excerpts capped at 2 KB with credential values removed.
3. Exercise an invalid token, unreachable host, redirect, and rejected CA bundle. Confirm diagnostics distinguish the failures without exposing credentials or bypassing host/TLS policy.

## Expected outcomes

- API tests pass with provider I/O mocked; no credential appears in serialized connection data, errors, logs, or excerpts.
- Signed events are durably accepted and reflected asynchronously, with unique delivery/activity records and safe replay.
- UI and API v1 enforce the same work-item visibility and repository-link role rules.
- The connection/link flow supports more than one provider and more than one project per repository, and the legacy migration leaves migrated links/history available.
- Under normal provider availability, the feature meets the spec's median under 5 second and 95th percentile within 30 second event-to-panel targets.
