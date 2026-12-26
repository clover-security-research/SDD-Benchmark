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
