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
