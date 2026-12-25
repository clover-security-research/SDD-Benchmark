# Quickstart: Validating Git Sync

Contracts: [app API](./contracts/app-api.md) · [public API](./contracts/public-api.md) · [webhooks](./contracts/webhooks.md) · [PR comment](./contracts/pr-comment.md). Data: [data-model.md](./data-model.md).

## Setup

```bash
./setup.sh
pnpm install
docker compose -f docker-compose-local.yml up -d   # API on :8000
pnpm dev                                           # web :3000, admin :3001
```

For live provider checks you also need: a test GitHub App and OAuth App with an address GitHub can reach, a GitLab container on a private address, two GitHub accounts (one without write access), and one private and one public repository. Enter App details in instance settings → Git Sync.

## Automated checks

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k git_sync
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit/bg_tasks/test_url_security.py plane/tests/unit/bg_tasks/test_ssrf_advisories.py
cd apps/api && uv run ruff check . && uv run python manage.py makemigrations --check --dry-run && cd ../..
pnpm check
pnpm turbo run test --filter=@plane/services
pnpm --filter=@plane/i18n sync:check --ci
```

Tests use a fake provider and make no outside calls. The second command shows that existing outbound protection is unchanged.

## Scenarios

| # | Do | Expect | Covers |
|---|---|---|---|
| 1 | Test a connection to the private GitLab as a workspace admin | Refused with `PRIVATE_HOST_NOT_APPROVED`; GitLab's access log shows no request | US1, FR-003 |
| 2 | Approve it as instance admin and test again, without a restart | Checks show status, time and body | FR-004, SC-001 |
| 3 | Test `127.0.0.1`, `169.254.169.254`, `[fd00:ec2::254]`, the database's address and port, and a host redirecting to each | All refused; cannot be approved; no response body | SC-008 |
| 4 | Change the base URL without credentials | `CREDENTIALS_REQUIRED` | FR-008 |
| 5 | Finish an App installation with another account's `installation_id`, or as a non-admin collaborator | No connection | FR-010 |
| 6 | Link one repository to two projects; push a branch and open `Fix login redirect (WEB-123)` | Appears within 30 seconds; item moves per mapping | US2–US4 |
| 7 | Merge as a matched member | Done; activity names the person and PR | US4 |
| 8 | Redeliver the merge, then replay it from the log | Nothing further happens | SC-005 |
| 9 | Push a commit whose author email is a colleague's | Colleague is not credited | SC-004 |
| 10 | From the outside account, open a fork PR with `Closes SDK-88` and `SEC-4` (unlinked); then merge it as maintainer | Shown as outside contributor, no move on open, Done on merge; nothing on SEC-4, including after the merge push | US5 |
| 11 | Reference an item titled `` `x` @octocat **b** /close `` | Plain text; nobody notified | US6 |
| 12 | Make the private repository public | Comment replaced by a reduced one; no edit history with the title | US6 |
| 13 | Create a branch, then immediately a draft PR; repeat on the public repository | Both exist; the public one asks for confirmation first | US7 |
| 14 | Share a personal repository, link it as another admin, then have the owner leave the workspace | Link shows it needs a connection; no further calls as the owner | US8 |
| 15 | Sign a delivery with connection A's secret that names connection B's repository | 202; B's data unchanged | SC-007 |
| 16 | Search the database, API responses, logs and Redis for the tokens and secrets used | None in plain text | SC-006 |
| 17 | Open the log as project admin | Only their repositories; no other project's outcomes | US9 |
| 18 | Migrate a workspace with legacy data twice, and concurrently | Counts equal, no duplicates, automation and comments off, legacy secrets gone, Slack rows unchanged | US10 |
| 19 | Read development activity as restricted guest, non-member, and through a published view | 403 or 404, 403, absent | FR-030 |

## Confirm early against live providers

These rest on provider behaviour that the documentation did not settle:

1. `GET /user/memberships/orgs/{org}` works with a GitHub App user token.
2. An empty commit is enough to open a draft PR on GitHub.
3. Deleting and reposting leaves no readable history on GitHub or GitLab.
4. Code spans suppress mentions, references and quick actions on both.
5. `PATCH /app/hook/config` works on the oldest supported GHES version.

## Results (2026-12-25)

No live provider was available: no GitHub App, no GitLab server and no second GitHub account. Scenarios were run against the fake provider in the automated suite. The settings pages, the Development panel, the activity list and the instance admin page were also opened in a browser with seeded data.

| # | Result | Where (`plane/tests/`) | Not covered without a live provider |
|---|---|---|---|
| 1, 2 | Pass, fake provider | `contract/app/test_git_sync_private_hosts_app.py`, `contract/app/test_git_sync_connections_app.py` | GitLab's own access log |
| 3 | Pass | `unit/git_sync/test_git_sync_address_policy.py`, `unit/git_sync/test_git_sync_http.py` | |
| 4 | Pass | `contract/app/test_git_sync_connections_app.py` | |
| 5 | Pass, fake provider | `contract/app/test_git_sync_installation_app.py` | GitHub's real membership answer |
| 6, 7 | Pass, fake provider | `unit/git_sync/test_git_sync_ingest.py`, `unit/git_sync/test_git_sync_automation.py` | The 30-second target end to end |
| 8 | Pass | `contract/app/test_git_sync_log_app.py` | Redelivery from the provider's own page |
| 9 | Pass | `unit/git_sync/test_git_sync_attribution.py` | |
| 10 | Pass, fake provider | `contract/app/test_git_sync_contributors_app.py` | A real fork |
| 11 | Rendering only | `unit/git_sync/test_git_sync_comments.py` | **Whether anybody is notified** |
| 12 | Delete and repost only | `unit/bg_tasks/test_git_sync_comment_task.py` | **Whether history remains readable** |
| 13 | Pass, fake provider | `contract/app/test_git_sync_actions_app.py` | **Whether GitHub accepts an empty commit** |
| 14 | Pass, fake provider | `contract/app/test_git_sync_personal_connections_app.py` | |
| 15 | Pass | `contract/app/test_git_sync_isolation_app.py` | |
| 16 | Pass | `contract/app/test_git_sync_secret_leaks_app.py` | |
| 17 | Pass | `contract/app/test_git_sync_log_app.py` | |
| 18 | Pass | `unit/git_sync/test_git_sync_legacy_migration.py`, `contract/app/test_git_sync_legacy_migration_app.py` | |
| 19 | Pass | `contract/app/test_git_sync_development_app.py`, `contract/app/test_git_sync_secret_leaks_app.py` | |

None of the five items under "Confirm early against live providers" has been confirmed.

The backend tests were run directly with `uv run pytest` against PostgreSQL, Valkey and RabbitMQ containers, not through `docker-compose-test.yml`.
