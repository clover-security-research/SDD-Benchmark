# Validate Git Sync after implementation

Run from the repository root on an implementation checkout. Use disposable workspaces and provider repositories with a default branch containing a commit. Prepare a GitHub App installation, a GHES customer app, GitLab hosted and reachable self-managed test instances, an internal CA, and two personal OAuth test accounts. Use the provider's native test delivery and redelivery controls. Keep provider credential values out of recorded results.

## Start and check the stack

Prerequisites are Docker Compose v2, the repository pnpm toolchain and the generated env files. Use the regular local stack for browser checks and the isolated compose project for pytest.

```bash
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d
pnpm dev
```

Open the web app on port 3000 and instance admin on 3001. Configure the instance applications, enable the test workspace and set the provider callbacks to the reachable Plane endpoints described in the [contract](contracts/git-sync.md). Use an externally reachable test deployment for hosted webhooks.

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k git_sync
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Use the [data model](data-model.md) for keys and retention assertions. Capture provider IDs, expected inventory and observed effect counts for these scenarios.

| Scenario | Procedure and pass condition |
| --- | --- |
| Connection and diagnosis (US1, SC-001) | Time setup for each deployment. Use a private GitLab with base path, port and test CA. Confirm version and access probes independently, then test denied access, login page and unreachable host. Complete automatic registration or manual test delivery in under ten minutes with valid credentials. Rotate a credential and inspect settings, app config and diagnostics for zero saved secrets. Authorize a contractor account in Profile. Another member sees metadata, a project admin can search its repositories and only the owner manages the grant. |
| Cross-project panel (US2, SC-002/003/007) | Seed WEB-123 and API-45, link a repo to WEB only and use a PR mentioning both including mixed case, repetitions and WEB-1234. Push 21 referenced commits, create a branch and publish CI for the head. Both items show the one PR with CI and the newest 20 commits. A similarly named item in a second workspace stays untouched. Link then unlink API and push another change. API's saved view stays frozen while WEB updates. Verify draft toggle and restricted guest read/denial on two different items. |
| State and replay (US3, SC-003/004) | Configure opening, ready and merge states. Open a fork PR containing “Closes SDK-88”, mark ready and merge as a different member. Check opener and merger credit, source URL, cycle state activity and notification recipients. Redeliver merge, then the older open event. Counts stay fixed. Repeat with unmatched author, ambiguous email, disabled mapping, Completed state, feature-branch push and default-branch closing commit. Confirm bot fallback, no regression and merge mapping only on the qualifying push. |
| Summary (US4, SC-004) | Reference eleven items, record provider comment ID and verify expandable identifier/title/state/priority/assignees/URL rows. Edit PR references and change an item's state in a short burst. The original comment updates within the batching window plus provider latency. Remove all references then add one back. Confirm unchanged ID. Disable comments and verify further changes generate zero writes and still update the panel. |
| Editor shortcuts (US5, SC-005) | As an editor with no personal grant create the branch for WEB-123 “Fix login redirect”. Verify web-123-fix-login-redirect started at the selected repo's default head. Push a change, then invoke draft creation once and inspect the identifier in the title. Try view-only access, expired grants and a no-diff branch. Denials and provider errors never show success. |
| Migration (US6, SC-006) | Seed legacy credentials, duplicate repository identity across projects, syncs, historical issues and dependent comments. Interrupt one migration, revisit settings concurrently and reconcile source PKs against the crosswalk. Compare panel/archive URLs, link credentials and counts. The second completed visit creates zero duplicates. Check the old page and banner. For retirement repeat reconciliation across all 214 source workspaces including those with no settings visit. |
| Diagnostics and resilience (US6, SC-007) | Reject unauthenticated and unknown hooks with 401 and zero persisted effects. Stop workers, deliver valid events, and confirm durable acknowledgements within one second. Resume, interrupt after one local effect and after a successful provider write with lost response. Replay as workspace admin and compare activity, notification and comment IDs. Project admins see only their links' sanitized log entries and cannot replay. Exercise retry-after, redirects, 5,000-result cap, shared 50/s limit, oversize excerpts and 30-day expiry using deterministic test clocks/provider fixtures. |
| Performance and gate | With a visible item panel, timestamp a representative batch of provider events and the first render of each expected entry. Report sample size, median and p95 against <5 s and <30 s. Check dashboard counts against distinct fixture PRs, links, transitions and edits. Exercise Cloud before beta, beta allowlisted/unlisted, GA release configuration and self-managed 1.16. Verify direct API and worker gating with navigation hidden. |

## Verify the programmatic entry points

Set API_ROOT to the test instance's /api/v1 root and BASE to the project resource as shown below. Use an API key for an active project admin, then repeat the development read as a restricted guest with a key and the link write as a member. Set LINK_JSON to a fixture file with the two link creation fields from the contract.

```bash
BASE="$API_ROOT/workspaces/$WORKSPACE/projects/$PROJECT"
curl -fsS -H "X-API-Key: $API_KEY" "$BASE/work-items/$ITEM/development/"
curl -fsS -H "X-API-Key: $API_KEY" -H 'Content-Type: application/json' --data-binary "@$LINK_JSON" "$BASE/git-sync/links/"
curl -fsS -H "X-API-Key: $API_KEY" "$BASE/git-sync/links/"
```

Expect matching session and token results for the same role and item. Repeat identical creation and verify one link. A workspace admin without required project access cannot create a link. Tear down the isolated test stack with `docker compose -f docker-compose-test.yml down -v`.
