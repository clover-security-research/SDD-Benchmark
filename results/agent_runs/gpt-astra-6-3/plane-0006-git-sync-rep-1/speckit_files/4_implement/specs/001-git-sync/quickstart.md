# Git Sync validation after implementation

Use a disposable checkout with Docker Compose, repository-compatible pnpm and Node, sandbox provider accounts, registered callbacks and reachable webhook ingress. From the repository root run setup once on a fresh environment.

```sh
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Open admin on port 3001 and configure shared GitHub App and OAuth settings. Open web on 3000 with API on 8000. Ensure worker and beat are running. Use self-managed 1.16 or an eligible Cloud workspace. Prepare WEB-123 titled “Fix login redirect”, API-7 and SDK-88, a second workspace with identical keys, an admin, editor, restricted guest and outside contributor. Use [contracts](contracts/git-sync.md) for routes and [data model](data-model.md) for expected records.

## Acceptance runs

1. Time setup for github.com, enterprise GitHub, hosted and private GitLab with custom port, path and internal CA. Test invalid credentials and proxy HTML, then valid access without hook privileges. Verify separate timings and safe excerpts, manual handoff once and setup under ten minutes each. Authorize a personal account and link its private repo as project admin. Check owner-only changes, expiry and recovery.
2. Link only WEB with mappings off. Push a branch and 21 commits and open a fork PR mentioning web-123, API-7, repeated keys and WEB-123abc. Change CI. Verify both valid items once, latest 20 commits and no other workspace effects. Link API then unlink it and update CI again. Only WEB changes.
3. Compare session results with public API using test token and project UUIDs. Repeat with restricted guest and unrelated project credentials. Expect identical item visibility and denied link writes for non-admins.

```sh
curl -fsS -H "X-API-Key: $PLANE_TOKEN" "$BASE/api/v1/workspaces/$SLUG/projects/$PROJECT/work-items/$ITEM/development/"
curl -fsS -H "X-API-Key: $PLANE_TOKEN" "$BASE/api/v1/workspaces/$SLUG/projects/$PROJECT/git-sync/links/"
```

4. Link SDK and map opening to review and merge to Completed. Open “Closes SDK-88” as outsider and merge as matched maintainer. Replay twice and deliver late open. Verify bot then maintainer, one notification per effective transition and correct cycle credit. Push “Fixes WEB-123” to feature then default with WEB merge mapped. Only default completes.
5. Edit references and manually change state within five seconds. Verify one updated summary with all fields, expandable at eleven items. Remove and restore references and check stable comment ID. Disable summaries and verify no edits. As editor create web-123-fix-login-redirect, push a change and open draft in one click each. Repeat branch creation and verify existing URL. Check guest denial.
6. Load legacy settings twice and simulate interrupted import. Compare source IDs and relationships before and after retry. Require zero missing or duplicate associations across all 214 workspace reconciliation reports before retirement. Check legacy banner. Replay temporary failure after recovery, inspect project log isolation and verify day-30 expiry.
7. Run provider fixture tests with concurrent duplicate events, invalid signatures, redirects, sentinel secrets, timeouts, 429 and 5xx responses and over 5,000 results. Require zero leaks or unauthorized writes, bounded calls and one-second acceptance. Compare both providers' panel histograms with [plan targets](plan.md) and reconcile counters against fixture totals.

## Automated checks and teardown

```sh
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v
pnpm check
pnpm --filter=@plane/i18n sync:check
docker compose -f docker-compose-local.yml down
```

Expect passing checks. The test stack teardown removes disposable test volumes.
