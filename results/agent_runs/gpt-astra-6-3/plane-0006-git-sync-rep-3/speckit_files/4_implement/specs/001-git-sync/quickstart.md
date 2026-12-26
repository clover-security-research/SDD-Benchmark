# Git Sync validation guide

Run after implementation from the repository root in a disposable checkout. Use Node ≥22.22, repository pnpm, Docker Compose and the uv version pinned in apps/api/pyproject.toml. Prepare test organizations on GitHub.com, GitHub Enterprise Server, GitLab.com and private GitLab, callback reachability, private CA, instance app and OAuth registrations, and test accounts with repository, comment, branch, draft and hook rights.

```bash
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit -k git_sync
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/contract -k git_sync
docker compose -f docker-compose-test.yml down -v
pnpm --filter @plane/services test
pnpm --filter @plane/i18n sync:check
pnpm check
docker compose -f docker-compose-local.yml up -d
pnpm dev
```

Use admin on port 3001 for instance credentials and web on 3000 with API on 8000. Enable the test workspace flag. Use [interfaces](contracts/interfaces.md) for routes and [data model](data-model.md) for expected records. Seed WEB, SDK and OPS projects with matching items, a second workspace with duplicate identifiers, admins, editor, restricted guest and viewer.

1. **Connect (SC-001, SC-005)**. Time each host from settings to working hook with prerequisites ready. Require under ten minutes each. Test private path and port with and without CA, expired token, HTML sign-in, unreachable endpoint, pagination to 5,000 and redirects. Confirm separate redacted probes, automatic and manual hook paths and no credential crossing origins. Consent as member, browse as lead and verify owner-only management. Search responses, exports, logs and monitoring for test credential values.
2. **Link and observe (SC-002)**. Create WEB and SDK links to one repository via UI and v1. Push a branch, PR and 21 relevant commits mentioning all three projects plus duplicate, mixed-case and unknown IDs. Verify OPS appears, other workspace stays unchanged, newest 20 display and missing checks differ from failures. Compare guest UI and API for visible and hidden items. Unlink SDK and repeat with new events and replay. SDK history stays frozen while WEB advances.
3. **Automate (SC-003)**. Map open to In Review and merge to Done. Open a fork draft with “Closes SDK-88” after relinking SDK. Merge as a matched maintainer. Expect bot then maintainer in activity, notifications and cycle attribution. Replay concurrently and send stale open after merge. Require exactly two transitions and no regression. Push “Fixes WEB-123” on a feature branch then default. Only default closes. Repeat with missing mapping and ambiguous identity.
4. **Review (SC-004)**. Edit references and change state within five seconds. Verify one updated comment with all contracted fields, no duplicate items, collapse at 11, no unchanged writes, clearing and reuse on removal and return. Disable summaries and verify panel-only updates.
5. **Act (SC-005)**. As editor create web-123-fix-login-redirect for WEB-123 titled Fix login redirect, push changes and open a draft. Require one click each and working URLs. Repeat with existing branch, multiple targets, revoked connection and viewer. Verify no overwrite, silent fallback or unauthorized write.
6. **Recover and measure**. Reject invalid hooks with 401. Measure durable acknowledgement within one second. Interrupt queue publication, restore worker and replay failed delivery as admin. Verify only missing effects, scoped project logs and expiry after 30 days using test clock. Simulate 429 and 503 with retry delays and parallel discovery. Assert at most 50 calls in any second per connection. Compare reported counts against fixtures and beta render samples against median <5 s and p95 <30 s.
7. **Upgrade (SC-006)**. On a sanitized legacy copy visit settings twice and concurrently, interrupt and resume import, then reconcile unvisited tenants. Compare source and destination identity sets and multiplicities for all 214 workspaces including issue and comment associations. Require zero missing or duplicate links and a read-only legacy banner before retirement.

Stop development servers and run `docker compose -f docker-compose-local.yml down` after validation.

## Local implementation notes

Use Node 22.22.1 and uv 0.12.21. Set the same environment for Django, Celery workers and beat. For an isolated test deployment set `GIT_SYNC_MODE=self-managed`. The default is enabled for `PLANE_VERSION=1.16.x` and otherwise off. Setting `GIT_SYNC_MODE=off` pauses processing without deleting history or queued work. Cloud mode honors a workspace GitPolicy opt-in from March 15, 2027. General availability additionally requires May 3, 2027 and `GIT_SYNC_GA_ACCEPTED=1`. An explicit workspace policy takes precedence.

`GIT_SYNC_BASES` is a comma-separated deployment allowlist of normalized provider installation URLs, without trailing slashes. The default contains https://github.com and https://gitlab.com. Add approved private installation bases including their port and path. HTTP sends credentials without TLS. Prefer HTTPS with a connection-local PEM trust bundle.

Instance Authentication contains the Git Sync credentials form. For the shared GitHub App enter workspace installations as a JSON map from workspace slug to installation ID string. Configure the shared hook at `/api/git-sync/hooks/github/`. Personal callbacks use `/auth/git-sync/github/callback/` and `/auth/git-sync/gitlab/callback/`. Personal consent is available in Profile → General → Git Sync. Project link and state controls live under Automations. Workspace Integrations contains Git Sync connections, defaults and import progress. Use the settings API to obtain the generated dedicated hook URL and secret once. For manual setup select JSON and the push, create, delete, pull_request, status and check_run events for GitHub, or Push, Merge Request and Pipeline events for GitLab.

Run `uv run python manage.py reconcile_git_sync` from apps/api against a sanitized upgrade copy. It imports unvisited tenants and fails closed on inconsistent identities or a population other than 214. Existing links retain disabled status. Imported credentials require reconnection before new remote writes.

## Implementation validation, 2026-12-26

The disposable stack used PostgreSQL and Redis. Provider calls and provider identities were simulated. Django system checks reported no issues and the migration dry run detected no pending schema changes. The Docker feature suite passed 49 tests in 27.24 seconds. The local rerun with additional attribution assertions passed 49 tests in 17.37 seconds. Ruff passed. Service Vitest passed 41 tests across three files. All 56 pnpm checks passed, both production apps built and the locale check found 3,950 matching keys in every locale.

| Scenario | Local evidence | External evidence still needed |
|---|---|---|
| Connect | Private port, CA isolation, redirect rejection, 5,000 results per provider, token rotation and single-use consent tests passed. Canary assertions covered configuration, connection, probe, import and export data. | Four live registrations, permission grants, hook reachability, host setup times and production monitoring scan |
| Link and observe | Signed push, duplicate receipt, session and v1 reads, restricted roles, edited sources, current-head CI and frozen project history passed. | Browser refresh during real pushes |
| Automate | Cross-project fork merge, stale revision, receipt count, bot credit and matching notification and cycle actor assertions passed. | Real maintainer identity and delivery of notifications |
| Review | GitHub and GitLab comment mocks covered batching, unchanged hashes, clearing, marker recovery and the disabled switch. | Live edit permissions and rendering |
| Act | Existing branch reuse, slug generation, no-change handling, role checks, action identity and polling passed. | Remote branch and draft creation |
| Recover and measure | Local request times for a signed fixture and retry were 75 ms and 68 ms. Redis admitted 50 of 70 concurrent reservations. Lease recovery, retention, scoped export, replay expiry and percentile fixtures passed. | Production queue disruption, beta latency samples and population-level metrics |
| Upgrade | Two concurrent visits converged on five ledger rows including two preserved associations. Repeated import kept the disabled link. | The sanitized 214-workspace population was unavailable. Retirement remains unverified. |

These checks do not establish live-provider acceptance, beta performance or eligibility for general availability. No production rollout or legacy deletion was performed.
