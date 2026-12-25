# Quickstart: Validating Git Sync

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Data model**: [data-model.md](./data-model.md) | **Contracts**: [contracts/](./contracts/)

This guide proves the feature works end to end. It covers setup, automated checks, and manual scenarios that map to the spec's independent tests. Implementation details live in `tasks.md` and the implementation phase, not here.

## Prerequisites

- Docker and Docker Compose; pnpm and Node per the root `package.json`; uv (version per `apps/api/pyproject.toml`).
- Once: `./setup.sh` (generates `apps/api/.env`).
- Test accounts on GitHub and GitLab (gitlab.com is enough for the hosted path). For self-managed checks, a GitLab or GHES instance reachable only from a private network, or a simulated one (see Setup B).

## Setup A — Local stack

```bash
pnpm install
docker compose -f docker-compose-local.yml up -d     # API on :8000
pnpm dev                                             # web:3000, admin:3001, space:3002, live:3100
```

Migrations for the new tables:

```bash
cd apps/api && uv sync
uv run python manage.py migrate
# Check the lockfile and graph agree (mirrors CI migration-check)
uv run python manage.py makemigrations --check --dry-run
```

Enable Git Sync for a workspace: set the instance configuration variable used for the default, or flip `GitSyncWorkspaceSettings.enabled` in the Django shell for the test workspace.

## Setup B — Self-managed simulation

Run a local GitLab CE or GHES container on a Docker network that the Plane API container can reach but the browser cannot. Use an internal hostname such as `gitlab.internal:8080` (plain HTTP is allowed; FR-002). Optional: a reverse proxy that returns an HTML error page, to exercise the proxy-error category.

## Automated checks

Backend unit and contract tests (Docker, isolated):

```bash
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
# Subset
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit -k git_sync
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract -k git_sync
docker compose -f docker-compose-test.yml down -v
```

Expected: all `git_sync` tests pass. Key suites: reference parsing, resolution, verification, attribution, automation idempotency, summary-comment fingerprinting, redaction, rate limiting, legacy migration, provider adapters (recorded fixtures), and endpoint contracts.

Frontend and repo checks:

```bash
pnpm turbo run test --filter=web          # vitest, added by this feature (D9)
pnpm check                                # format, lint, types
pnpm --filter=@plane/i18n sync:check      # locale keys in sync
```

## Manual scenarios

Each scenario maps to a spec user story. Expected results are the acceptance criteria.

### S1 — Self-managed connection without host change (US1)

1. As a workspace admin, open Settings → Git Sync → Add connection.
2. Choose GitLab, base address `http://gitlab.internal:8080`, paste a token.
3. Run **Test connection**. Expect one row per check with HTTP status, elapsed time, and a body excerpt (≤ 2 KB).
4. Point the address at a path that returns an SSO page; re-run. Expect category `sso_interstitial`. Use a wrong token; expect `auth`.
5. Save. Expect the webhook address and secret shown once. Reload; the secret is gone and the token shows as "credential set".

Verify: `GET connections/` response contains no token, no secret, no CA bundle body (SC-007).

### S2 — Link one repository to two projects (US2)

1. As project admin of WEB, open Project → Git Sync → Link repository. Choose the workspace connection, search, pick `acme/web`.
2. Repeat for project API using the same repository.
3. In the database, expect one `GitRepository` row and two `GitRepositoryLink` rows.
4. Unlink from API. Push a branch named `api-7-x`. Expect no activity in API; WEB still receives activity.
5. As a non-admin project member, open the settings page. Expect link actions to be refused (FR-015).

### S3 — Development panel (US3)

1. In WEB, create work item WEB-123.
2. Push branch `web-123-fix-login`. Within 30 s, open WEB-123 → Development. Expect the branch listed.
3. Open a PR in `acme/web` whose description mentions `API-45`. Expect API-45 (in project API, not linked to the repo) to list the PR within 30 s (SC-003).
4. Edit the PR description to remove the mention. Expect the item to drop the description source; the reference is kept as history with `removed_at` set.
5. Post the same webhook twice (same `X-GitHub-Delivery`). Expect the second response `200 duplicate` and one entry.
6. Mention `FOO-99` where no such item exists. Expect no reference and no error (US3 AS6).
7. Mention `WEB-123` only inside a fenced code block. Expect no reference (Reference rules).

### S4 — State automation and attribution (US4)

1. In project WEB, map "pull request opened" → In Review and "pull request merged" → Done.
2. Open a PR whose description says `Closes WEB-123`. Expect WEB-123 to move to In Review, and the activity to name the PR author (matched by personal connection or public email) (AS1).
3. Merge it. Expect WEB-123 to move to Done with the activity credited to the merger or author as mapped (AS2).
4. Push a commit to the default branch with `Fixes WEB-123`. Expect the merged state (AS3). Re-deliver the push; expect no second change (AS8).
5. Use a commit whose author email matches exactly one workspace member; expect that member as actor (AS5). Use an unknown email; expect the Git Sync bot (AS6).
6. Move WEB-123 into a completed-group state, then re-deliver an earlier PR-opened event. Expect no change (AS7, FR-025).

### S5 — Summary comment (US5)

1. Open a PR referencing WEB-123 and API-45. Expect exactly one comment listing both (identifier, title, state, priority, assignees, link).
2. Change WEB-123's state in Plane. Within about 5 s, expect the same comment edited in place, no second comment (SC-006).
3. Edit the PR to remove API-45. Expect it removed from the comment.
4. Turn off the summary comment in workspace settings. Open a new PR referencing an item. Expect no comment (FR-032).

### S6 — Create branch and draft PR (US6)

1. On WEB-123 titled "Fix login redirect", click **Create branch**. Expect `web-123-fix-login-redirect` from the default branch, visible in the Development panel.
2. Click **Open draft PR**. Expect a draft PR on the provider with `WEB-123` in its title, listed in the panel.
3. Click **Create branch** again. Expect a conflict message and no duplicate (AS4).
4. Use a token without write access. Expect the reason shown and no success recorded (AS5).

### S7 — Personal connection (US7)

1. As a member, open Profile → Connections → Connect GitHub. Complete sign-in.
2. Expect the connection listed with provider and login.
3. As a project admin, link a repository through that connection; expect the owner shown in the picker.
4. Cancel the provider sign-in midway. Expect no connection and a clear message (AS3).
5. As a different member, try to edit the connection. Expect refusal (AS4).

### S8 — Sync log and replay (US8)

1. As a workspace admin, open the Git Sync log. Expect inbound entries with event type, delivery id, repository, result, error, payload.
2. Force a failing outbound call (for example, revoke the token). Expect the entry with method, URL, redacted request headers, status, response headers, duration, and ≤ 2 KB body.
3. Search the log for the token string. Expect no match (FR-043).
4. As a project admin of WEB only, open the log. Expect only entries for WEB links.
5. Click **Replay** on a stored push. Expect the effects to be re-applied idempotently and a `replayed` log entry to be recorded (FR-044).

### S9 — Legacy migration (US9)

1. In a workspace with a legacy GitHub integration and repository mappings, open Git Sync settings for the first time.
2. Expect each mapping shown as a repository link for its project; `legacy_migration_completed_at` set.
3. Open the legacy integrations page. Expect read-only fields and a banner linking to Git Sync.
4. Simulate a failure midway (kill the worker), then reopen settings. Expect resumption with no duplicate links (FR-047). Confirm legacy rows still exist.

### S10 — Public API (US10)

```bash
curl -s -H "X-API-Key: $PLANE_API_KEY" \
  "http://localhost:8000/api/v1/workspaces/$SLUG/projects/$PROJECT_ID/work-items/$ISSUE_ID/development/"
```

Expect branches, pull requests and commits, and no credential fields. Create a link with a key that lacks edit access; expect `403`.

## Performance check (SC-002, FR-039)

- Push 50 branches in a burst to a linked repository. Measure time from provider event to panel visibility; the 95th percentile should be ≤ 30 s and the median < 5 s.
- Trigger more than 50 outbound calls per second on one connection (for example, many summary-comment edits). Expect calls throttled to 50/s and no provider 429 loop.

## Troubleshooting

| Symptom | Check |
|---|---|
| Deliveries return `401` | Webhook secret mismatch; regenerate and update the provider. Check raw-body handling (no proxy re-encoding) |
| Deliveries stored but no panel update | Worker running? `pending` rows in `GitSyncDelivery`; retry sweep interval |
| Decrypt failures after restart | `SECRET_KEY` changed; re-enter credentials (D3) |
| Summary comment duplicated | Check `SummaryCommentRecord` for the PR; should be unique per PR |
| Self-managed host fails with TLS error | Upload the CA bundle on the connection (FR-003) |
