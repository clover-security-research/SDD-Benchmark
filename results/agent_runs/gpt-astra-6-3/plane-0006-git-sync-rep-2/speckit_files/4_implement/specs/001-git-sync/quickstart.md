# Validation after implementation

Use an isolated checkout with Docker Compose, repository Node/pnpm and pinned uv. Prepare reachable test providers, disposable credentials, webhook ingress, worker and scheduler, two workspaces and admin, member, restricted guest and read-only identities. Enable the test workspace and configure instance app/OAuth callbacks. Keep production data out of fixtures.

From repository root on first setup:

```bash
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v
pnpm --filter=@plane/services test
pnpm --filter=@plane/i18n sync:check
pnpm check
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Require green checks. Open web on port 3000 and admin on 3001. Use [HTTP contracts](contracts/api.md), [provider events](contracts/providers.md) and [record invariants](data-model.md) as expected results.

1. Time setup on github.com, Enterprise, gitlab.com and private GitLab with port, prefix and CA. Test before and after save, exercise manual and automatic hooks and deliver a real event in under ten minutes each. Authorize a personal account, search as project admin and reject non-owner changes. Inspect logs, tests and errors for seeded secret values. Require zero leaks and zero mutations from invalid signatures or unknown installations.
2. Link one repository to four projects with distinct mappings. Repeat creation via v1 and expect 409. Push web-123-fix-login and 21 commits. Open a fork PR mentioning WEB-123 twice and api-9 in an unlinked project. Verify one PR each, newest 20 commits, unavailable then updated CI and guest visibility via UI and v1. Repeat IDs on another host and workspace and verify isolation.
3. Exercise all five rules, including an unset close. Merge as a matched maintainer, resend and deliver delayed open. Push Fixed WEB-123 twice with unmatched author to a feature branch then default on fresh work. Verify one completion by bot only on default. Compare activity, notifications and cycle actor for every expected transition. Confirm no Completed regression.
4. On both providers remove a reference and change remaining state. Verify one current comment with priority and owners, then clear last reference. Disable summaries and verify no writes. Create branch and draft in one click each with changes pushed between actions. Verify default target, identifier and returned URLs. Deny guest/read-only actions.
5. Simulate throttling, worker interruption, comment timeout and partial two-link failure. Restore access and replay twice. Verify missing effects only, one comment, link-scoped logs and expiry after 30 days using a test clock. Unlink one project and confirm its history stays fixed through subsequent changes.
6. Load settings twice and concurrently on legacy fixtures including missing access. Repair and resume. Before retirement compare mapped source IDs across all 214 authorized workspace inventories with zero omissions or duplicates. Verify read-only banner. During beta compare receipt and panel timestamps to plan thresholds and review all rollout counters.

Stop local services with `docker compose -f docker-compose-local.yml down` after stopping pnpm dev.

## Deployment and rollback

Use the same stable Django SECRET_KEY on the API, worker and scheduler. Configure the hosted app and OAuth credentials in instance General settings. Set WEB_URL to the externally reachable Plane origin. Register /api/git-sync/hooks/github/ and the provider-specific /api/git-sync/oauth/{provider}/callback/ URLs on that origin. Keep access logging off for Git Sync routes at every reverse proxy and APM collector. Never record callback query strings, bodies, request headers or Celery arguments containing provider data.

The local Compose API and worker bind Git sockets to git0 on the git_egress bridge. For private hosts, supply GIT_SYNC_PRIVATE_ROUTES as a comma-separated set of routed customer CIDRs shared by both services. Use narrow customer networks and a separate egress interface or network namespace in production. At the egress firewall deny platform and cluster networks, the host and bridge gateways, loopback, link-local, cloud metadata including vendor-specific addresses, and database, message broker, cache and control-plane endpoints. Permit only routed customer and public provider destinations. Do not grant unrestricted private ranges. Prefer HTTPS and supply a private CA when needed. An HTTP base exposes credentials to network observers.

Self-managed 1.16 defaults to enabled. Set GIT_SYNC_116=0 to disable. For Cloud set GIT_SYNC_MODE=cloud and supply selected workspace UUIDs in GIT_SYNC_BETA. The beta opens on 2027-03-15. Leave GIT_SYNC_VALIDATED unset until the evidence below passes. The earliest GA date is 2027-05-03. The 1.17 release may retire the read-only page and old storage only after source-to-target reconciliation and a tested restore.

Before rollback pause webhook ingress at the provider, stop the scheduled Git tasks and drain active workers. Snapshot both schemas, encrypted configuration and pending delivery, result, effect, outbox and summary rows. Keep the same encryption key. Match source UUIDs in each workspace against the ledger in both directions, resolve conflicts and compare current state, comment markers and outstanding writes before enabling either writer. Keep one writer active at a time. Resume verified pending deliveries through the sweeper and replay retained partial failures from the workspace log. Keep original rows through reconciliation.

## Local evidence and release gates

The disposable PostgreSQL and Redis stack used synthesized events and mocked provider responses. Both generated migrations applied, and the migration drift check reported no changes. Docker passed 44 focused Django tests. The subsequent pinned-uv run passed 45 including the rollout gate. The synthetic Django client measured 29 ms for the first signed request and 26 ms for its duplicate, both HTTP 202. These figures exclude ingress, outer transaction commit and broker delivery. The complete backend suite passed 1,756 tests with pinned uv against the disposable Compose services. Run the deploy-board identity file separately when using xdist because it parameterizes tests with a randomly generated UUID. The services suite passed 29 tests. The repository check passed all 56 tasks, both web and admin production builds succeeded, and the locale check covered all 22 locales.

| Exercise | Local evidence | Evidence still pending |
|---|---|---|
| 1 · SC-001, SC-007 | Four API roots, signed GitHub and token-authenticated GitLab, rejected credentials, persistence failure, sanitization and OAuth binding tested. | Timed live onboarding and end-to-end receipt latency at all four hosts, enterprise CA routing and deployment log leak audit. |
| 2 · SC-002, SC-003 | Four direct projects plus discovery, deduplicated references, matching and mismatched CI, 21 commits capped at 20, v1 read, restricted guest and frozen history tested. | Beta coverage, median below 5 seconds and p95 below 30 seconds. No beta events were supplied. |
| 3 · SC-003 | Four applied transitions with matched actors, delayed open, forced replay, repeated outbox flush and four Git activities verified. Keyword variants and Completed guard tested. | Production notification delivery, cycle analytics and concurrent provider exercise. |
| 4 · SC-004, SC-005 | Both comment endpoint families, marker reconciliation, duplicate ownership, escaping, collapse, draft/ref request bodies, no-change conflict and denied guest action tested. | Live reviewer exercise, remote fork comments and browser click counts. |
| 5 · SC-007 | Retained delivery IDs survive payload expiry. Project log payload exclusion, duplicate receipt, retry-delay parsing and provider failure tests passed. | Fault injection with real provider throttling, worker termination and network timeouts. |
| 6 · SC-006 | A synthetic legacy grant stayed incomplete without provider access, recovered with a verified grant, preserved the source and produced one ledger row across repeated loads. | All 214 authorized inventories remain pending. No production inventory was available. |

Collect workspace counters with plane.git_sync.metrics.report(workspace) in an authorized Django shell. Record only aggregate counts, timing percentiles, coverage and clock anomalies. No external beta or inventory result is inferred from synthetic fixtures. The new translated strings are machine_translated and await native-language review.
