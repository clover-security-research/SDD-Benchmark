# Quickstart: Git Sync validation

**Feature**: 001-git-sync-integration | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

This is a run-and-verify guide. It does not repeat the design. For endpoints see
[contracts/app-api.md](contracts/app-api.md), for webhooks [contracts/inbound-webhooks.md](contracts/inbound-webhooks.md),
for outbound behaviour [contracts/provider-calls.md](contracts/provider-calls.md), and for entities
[data-model.md](data-model.md).

## Prerequisites

- Docker and Docker Compose, pnpm, and `uv` pinned to the version in `apps/api/pyproject.toml` (`required-version`).
- A Plane workspace with at least two projects, a workspace admin account, and a project admin account.
- For GitHub: a test organisation, a repository, and either a fine-grained token or a GitHub App installed on it.
- For GitLab: a self-managed test instance reachable on a private hostname or a gitlab.com test group, and a group access
  token with `api` scope.
- A way for the provider to reach Plane's webhook URL (a tunnel such as `ngrok` or a staging host). Self-managed
  test instances on a private network need the Plane API host reachable from the provider, or the provider reachable
  from Plane (for outbound calls, Plane must reach the instance).
- Feature enabled for the test workspace: `GitSyncWorkspaceSettings.enabled = true` (set by the staff command in
  research R8).

## Setup

```bash
./setup.sh                          # once: generates apps/api/.env
pnpm install
pnpm dev                            # web :3000, admin :3001, space :3002, live :3100
docker compose -f docker-compose-local.yml up -d   # API on :8000, Celery worker and beat, Redis, RabbitMQ, Postgres
cd apps/api && uv sync              # local Python env for linting and unit tests
```

Git Sync uses a dedicated Celery queue, `git_sync`. The `worker` service in `docker-compose-local.yml` must consume
it, so add `git_sync` to that service's queue list (plan.md, Celery routing), then restart it:

```bash
docker compose -f docker-compose-local.yml up -d --force-recreate worker
```

Enable the feature for the test workspace (staff command; name fixed in the implementation):

```bash
docker compose -f docker-compose-local.yml exec api python manage.py git_sync_enable --workspace <slug>
```

## Automated checks

Run these before the manual scenarios.

```bash
# Backend: unit and contract tests for Git Sync (full suite is slower)
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit -k git_sync
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/contract -k git_sync

# Full backend suite before merge
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests

# Backend lint and migration lockfile
cd apps/api && uv run ruff check . && uv run python manage.py makemigrations --check --dry-run
# Migration rule (AGENTS.md): new migration must be created with
#   uv run python manage.py makemigrations db -n git_sync_models
# and migrations_lockfile.txt committed with it.

# Frontend
pnpm check:lint && pnpm check:types && pnpm check:format
pnpm --filter=@plane/i18n sync:check --ci      # only if locale strings were added
```

Teardown the test stack when finished: `docker compose -f docker-compose-test.yml down -v`.

## Scenario 1: Self-managed GitLab on a private hostname (US1, SC-001)

1. Sign in as the workspace admin and open **Settings → Integrations → Git Sync**.
2. Add a connection: provider GitLab, base URL `http://gitlab.internal:8080` (private hostname, HTTP, non-default port),
   auth method token, paste the group token.
3. Expected: the connection is saved with status `error`, and the webhook URL is displayed together with the
   webhook secret once. Copy the secret now.
4. Run **Test connection**. Expected: two checks (`version`, `groups`), each with HTTP status, elapsed time and body
   excerpt; status becomes `connected`.
5. Reopen the connection. Expected: the token, CA bundle contents and webhook secret are not shown; only
   "credentials stored" appears (FR-007, Story 1 scenario 3).
6. Replace the token from the same screen. Expected: status returns to `error` until re-tested.

Negative checks (SC-002):
- Point the base URL at a host returning an SSO HTML page. Expected: test shows HTTP 200 with a `<html>` excerpt and the
  connection is not `connected`.
- Use a wrong token. Expected: 401 shown for the failing check, and status `error`.
- Log in as a non-admin member and open the Git Sync page. Expected: no create, edit or delete actions (FR-002).

## Scenario 2: Link a repository to two projects and see references (US2, SC-003, SC-010)

1. As a project admin of WEB, open **Project settings → Git Sync**, choose the connection, search for `acme/web` in the
   repository browser, and link it with `pr_opened` and `pr_merged` mapped to a state in WEB.
2. As a project admin of API, link the same repository to API. Expected: one `Repository` row, two `RepositoryLink` rows
   (verify with the admin shell or the links list).
3. Push a branch `web-123-fix-login` to the repository. Expected: WEB-123's Development panel lists the branch within
   30 seconds (check the `GitSyncLogEntry` inbound entry for the push).
4. Open a PR titled `Fix login redirect (WEB-123, API-7)`. Expected: WEB-123 and API-7 both show the PR, with title, author,
   state and CI status (contract: Development panel response).
5. Open a PR referencing `MOB-5`, where MOB-5 belongs to a project not linked to the repository. Expected: MOB-5 shows the PR
   (FR-016).
6. Negative identifier checks: a branch `web-1234-x` and a title containing `XWEB-123` must not match WEB-123 (Edge Cases).
7. Unlink WEB from the repository. Expected: a new push does not appear under WEB; existing entries remain (FR-013).

## Scenario 3: Attribution and automation (US3, SC-004, SC-005)

Set mappings: PR opened → In Review, PR merged → Done.

1. Make sure a workspace member's Plane email equals the public email of a GitHub test account (or the commit author email).
2. Open a PR referencing WEB-123 as that account. Expected: WEB-123 moves to In Review within 30 seconds. The activity
   record names the member as actor and links the PR.
3. Merge the PR. Expected: WEB-123 moves to Done.
4. Redeliver the merge event from the provider's delivery page. Expected: the inbound log shows `ignored`/duplicate handling,
   and no second activity or `AutomationTransition` row exists (SC-005).
5. Repeat with a PR author whose email does not match any member. Expected: the actor is the *Git Sync* bot user.
6. Move WEB-123 into a Completed-group state, then merge a referencing PR. Expected: WEB-123 is not moved (FR-025).
7. Push a commit `Fixes WEB-9` to the default branch. Expected: WEB-9 moves to the merged-mapped state.

## Scenario 4: PR summary comment (US4, SC-007)

1. Open a PR referencing WEB-123 and API-7. Expected: exactly one comment from the connection's account, listing both items
   with identifier, title, state, priority, assignees and links.
2. Edit the PR description to add a third identifier. Expected: the same comment is edited (same external comment id), with
   three items, and no second comment exists.
3. Change one item's state in Plane. Expected: the comment is updated within 5 seconds of the change (batched, FR-041).
4. Turn the summary comment off in workspace settings and repeat step 2. Expected: no comment is posted or edited.
5. Reference 12 items. Expected: the list is collapsed by default and readable when expanded (FR-031).

## Scenario 5: Create branch and draft PR from a work item (US5, SC-008)

1. As a project member who can edit WEB-123, open the work item and click **Create branch**. Expected: branch
   `web-123-<slugified-title>` exists on the repository from the default branch, and it appears in the Development panel.
2. Click **Open draft PR**. Expected: a draft PR from that branch with WEB-123 in the title appears in the Development panel,
   badged as Draft.
3. As a user who can only view WEB-123, confirm the two actions are not shown (FR-033, FR-034).
4. Make the provider reject the request (for example, a token without write scope). Expected: the provider's reason is shown,
   no Development entry is created, and the sync log records the failed call.

## Scenario 6: Personal connections (US6)

1. As a member, open **Profile → Connections** and connect a personal GitLab account through the OAuth flow. Expected: a
   personal connection with provider, account name and status.
2. As a project admin, open the repository picker. Expected: the personal connection is listed with "connected by".
3. Link a repository through it. Open a MR from that account whose Plane email differs from the provider email. Expected:
   the member is the actor.
4. As a different workspace admin, try to edit or remove the personal connection. Expected: refused (403).

## Scenario 7: Sync log and replay (US7, SC-006)

1. As a workspace admin, open the Git Sync log. Expected: entries for inbound deliveries (event type, delivery id,
   repository, result, payload) and outbound calls (method, URL without query, request headers, status, response headers,
   duration, body excerpt up to 2 KB).
2. Confirm no token, PRIVATE-TOKEN, webhook secret or `X-Gitlab-Token` value appears in any entry. Search the table:
   `SELECT count(*) FROM git_sync_log_entries WHERE request_headers::text ILIKE '%<token-prefix>%';` must return 0.
3. Simulate a proxy error (point a test instance at a proxy returning 502). Expected: the failed attempt is logged with
   status 502 and the excerpt, and retries are visible as separate entries.
4. Replay a stored inbound delivery. Expected: `202`, reprocessing, and no duplicate references or transitions.
5. As a project admin of one project, open the log. Expected: only that project's entries are shown (FR-043).

## Scenario 8: Legacy GitHub migration (US8, SC-009)

Use a copy of a database that has a legacy GitHub integration with at least one `github_repository_syncs` row.

1. Open the Git Sync settings page as a workspace admin. Expected: the migration runs once; the response reports
   `migrated_at` and per-row counts in `GitSyncMigration.summary`.
2. Confirm each legacy repository mapping is now a `RepositoryLink` on the same project, with the same repository
   (SC-009: row count equal before and after).
3. Confirm the connection is listed with account login and no credentials shown.
4. Open the legacy GitHub integration page as a member. Expected: a read-only notice pointing to Git Sync.
5. Reload the Git Sync page. Expected: no second migration and no duplicate links (idempotency).

## Scenario 9: Security checks (FR-003, FR-036, FR-049)

- Send a webhook with a wrong signature. Expected: `401`, nothing stored, rejection logged without payload.
- Send a webhook to an unknown path token. Expected: `404`.
- Point a workspace connection at `http://169.254.169.254/`. Expected: rejected before any request (link-local blocked, R3).
- Point a workspace connection at a private-network host. Expected: allowed (FR-003), and the request is pinned to the validated IP.
- Disable the feature for the workspace. Expected: all Git Sync endpoints return 404 and webhooks return 404.

## Known gaps (from spec assumptions)

- Draft PRs always appear in the Development panel (open question 2).
- Branch-name templates are not customisable in v1 (open question 3).
- The legacy integration is still in the database until the release after v1 (1.17).

## Operational notes

- **Rotating `SECRET_KEY`** makes stored credentials undecryptable. Affected connections move to `needs_reauthorization`.
  Admins must re-enter credentials. This is the same risk as existing encrypted instance settings.
- **Retention**: a Celery beat task removes log entries older than 30 days and unlinked commit records older than 90 days.
  Check that `django_celery_beat` schedules are present after deploy.
- **Rate limits**: per-connection 50 calls per second. Watch for 429 entries in the sync log.
