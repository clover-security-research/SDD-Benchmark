# Quickstart: Validating Git Sync

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide proves the feature works end to end. It lists prerequisites, the commands to run, and the expected outcome for each scenario. Implementation details belong in `tasks.md`.

## 1. Prerequisites

- Repository checked out on the feature branch with the Git Sync migrations applied.
- Backend setup as in `AGENTS.md`: `cd apps/api && uv sync` for local tooling; `./setup.sh` once for the test stack (generates `apps/api/.env`).
- Local stack: `pnpm dev` (web on 3000, admin on 3001, space on 3002, live on 3100) with the API in Docker through `docker-compose-local.yml` on port 8000.
- Feature enabled for a test workspace: `GitSyncWorkspaceSettings.is_enabled = true` (self-managed default is on).
- Test hosts:
  - A GitHub.com test repository and a GitHub App installation for the instance (FR-060).
  - A GitHub Enterprise Server or self-managed GitLab instance reachable only on a private address, to validate FR-002.
  - Two Plane members: an admin, and an engineer whose Plane email matches a PR author's public email.

## 2. Automated checks

```bash
# Once
./setup.sh

# Full backend suite (includes Git Sync tests)
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests

# Git Sync unit tests only
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit -k git_sync

# Contract tests for the Git Sync endpoints
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract -k git_sync

# Smoke test: webhook -> Development panel -> state change -> summary comment
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m smoke -k git_sync

# Migration lockfile consistency (run locally)
cd apps/api && uv run python manage.py makemigrations --check --dry-run

# Lint, format and types
pnpm check
```

Teardown: `docker compose -f docker-compose-test.yml down -v`.

**Expected**: All Git Sync tests pass. No test fixture contains a real token; recorded payloads are scrubbed. `makemigrations --check` reports no changes.

## 3. Manual validation by user story

Run each scenario on the local stack. Expected outcomes are listed under each.

### US1: Connect a private-network GitLab and link a repository (P1)

1. As a workspace admin, open **Workspace settings → Integrations → Git Sync**.
2. Add a self-managed GitLab connection with the private base address and a valid token. Run **Test connection**.
3. Confirm each provider call shows HTTP status, elapsed time and up to 2 KB of the response.
4. Enter a wrong token and run the test again. Confirm the result says *authentication failed*, not *sign-in page* or *unreachable*.
5. Save the connection after confirming. Confirm the webhook secret is shown once and that the connection list shows only *configured* for the token and secret.
6. As a project admin, open the project's Git Sync settings, pick the connection, search for a repository, and link it with `PR opened → In Review` and `PR merged → Done`.

**Expected**: the repository appears in the project's settings with those mappings. Reloading the page never shows the token or the webhook secret (FR-007, SC-003). The connection works without changes to the Plane host's network (SC-001).

### US2: Development panel (P1)

1. Push a branch named `web-123-fix-login-redirect` to a linked repository.
2. Open a PR whose title references an item in a different project from the linked one (for example `API-45`).
3. Open `WEB-123` and `API-45` and look at the Development panel.

**Expected**: Both appear within 30 seconds of the event (median under 5 seconds in the sync log duration). The panel lists the branch and PR with title, author, state and CI status. A reference to an identifier that does not exist changes nothing and shows no error (FR-018).

### US3: State automation (P1)

1. Open a PR titled `WEB-123 add redirect` with the description `Closes SDK-88`, as the engineer whose email matches the author's public email.
2. Confirm `WEB-123` moves to *In Review*.
3. Merge the PR.
4. Confirm `WEB-123` (via `pr_merged`) and `SDK-88` (via the closing keyword) move to the mapped merged state.
5. Re-deliver the merge webhook from the provider's delivery page, or use the sync log's **Replay**.

**Expected**: The activity names the engineer for `WEB-123`. `SDK-88` is credited to the Git Sync bot because the PR author has no Plane account. The re-delivery produces no new state change or activity (FR-026, SC-006). An item in a Completed-group state is not moved back (FR-025).

### US4: Summary comment (P2)

1. Open a PR referencing `SDK-88` and `WEB-123`.
2. Confirm one summary comment lists both items with title, state, priority, assignee(s) and a link.
3. Change the state of `SDK-88` in Plane.
4. Confirm the same comment is edited in place (no second comment).
5. Turn the summary comment off in workspace settings and open a new referencing PR.

**Expected**: One comment per PR, updated within 30 seconds. With the switch off, no comment is created (FR-037). Edits to one PR never occur more often than once every 5 seconds.

### US5: Create branch and draft PR (P2)

1. As a member who can edit `WEB-123` titled *Fix login redirect*, click **Create branch**.
2. Click **Create branch** again.
3. Click **Open draft PR**.
4. As a member who can only view the item, check the actions.

**Expected**: The branch `web-123-fix-login-redirect` exists on the host from the default branch. The second attempt reports that the branch exists and overwrites nothing. The draft PR appears in the panel labelled as a draft. The view-only member sees neither action (FR-054).

### US6: Personal connection (P2)

1. As a member, open profile **Connections** and connect a personal GitHub account through the provider flow.
2. As another member, view the connection list.
3. As the project admin, link a repository through the personal connection.
4. Merge a PR authored by that account.

**Expected**: The personal connection appears with the account name and status. The other member sees provider, account, connected-by and status, but no credential. The merge is credited to the member (FR-030). Removing the connection marks the link *connection removed* and the admin is told which links need a new connection (FR-015).

### US7: Sync log and replay (P2)

1. As a workspace admin, open **Git Sync → Sync log**. Confirm inbound deliveries and outbound calls appear, newest first.
2. As a project admin, confirm only the entries for their projects' links appear.
3. Find an outbound call made with a token. Confirm the token is absent from the recorded request headers.
4. Replay an inbound delivery.

**Expected**: The replay creates a new log entry with result `replayed` and no duplicate activity. Entries older than 30 days no longer appear (FR-051).

### US8: Legacy GitHub migration (P2)

1. In a workspace with a legacy GitHub integration and at least one linked repository, open Git Sync settings as an admin.
2. Open the legacy integration page.

**Expected**: A connection and links equal to the legacy ones exist, with the same repository and project. The legacy page is read-only and points to Git Sync (FR-058). If one repository fails, the others migrate and the failure appears in the sync log with the reason (User Story 8 scenario 3).

## 4. Security checks

- Confirm that no API response, error body or screen includes a credential, webhook secret or payload (SC-003, FR-049). Covered by contract tests and a manual search of the sync log.
- Send an unsigned or wrongly signed webhook. Expected: rejected (401), logged as `rejected`, no change to any work item (FR-041).
- Rotate `SECRET_KEY` in a test instance. Expected: stored credentials can no longer be decrypted, and connections are marked *needs reauthorization*. Document this in release notes (research R5).
- Run the `security-review` skill on the branch before release (research R4).

## 5. Rollback

- Turn off `GitSyncWorkspaceSettings.is_enabled` for the workspace. New events stop and the panel is hidden. Data is kept.
- Migrations are reversible through `manage.py migrate git_sync zero` only on an empty test database; do not run it on production data.
