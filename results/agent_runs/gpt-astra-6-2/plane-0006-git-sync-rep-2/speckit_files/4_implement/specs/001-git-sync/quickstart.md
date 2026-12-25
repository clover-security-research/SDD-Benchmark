# Git Sync validation guide

Run these scenarios after implementation. The [contracts](contracts/git-sync.md) define the API shapes and [data model](data-model.md) defines the invariants to inspect after replay.

## Start a local validation environment

Use Node 22.22 or later, Corepack, Docker with Compose v2 and two terminals at the repository root. For a fresh checkout:

```sh
./setup.sh
docker compose -f docker-compose-local.yml up --build
```

In the second terminal run `pnpm dev`. Open the web app on port 3000 and instance administration on port 3001. Use a disposable Cloud-beta-enabled workspace or a self-managed environment with Git Sync enabled. Configure the hosted App and personal authorization apps in instance settings. Provide a webhook callback reachable from each test provider and provider URLs reachable from the API and worker. For private HTTPS use the test instance’s CA bundle.

Create WEB and API projects in workspace A and a project also called WEB in workspace B. Use actual item identifiers wherever WEB-123 and API-45 appear below. Prepare a workspace admin, project admin, contractor, editor, restricted guest, matched maintainer, unmatched contributor and repositories where branch creation, comments and draft PRs are permitted. Make one WEB item visible to the guest and one inaccessible. Link a shared repository in both workspaces through separate authorizations.

## Run the acceptance scenarios

| Journey | Action | Expected observation |
| --- | --- | --- |
| Connect (SC-001, SC-007) | Time setup separately for github.com, GHES, GitLab.com and private GitLab with a path, custom port and CA. Test valid access, denied group access and an HTML login response. Save and inspect webhook details, settings responses and logs using distinctive disposable test credentials. | Each successful setup takes under ten minutes. Both checks show status, duration and redacted excerpts. Registration or manual instructions are visible. Only provisioning reveals the generated secret. Saved credentials have zero occurrences in UI, responses and logs. |
| Delegate | Authorize a contractor’s account from Profile. As project admin search and link its second repository. Try settings as the guest and link creation as a workspace admin outside the project. | Picker identifies the contractor and host. Only an authorized project member can manage links. Ownership and test rights remain scoped. |
| Resolve and display (SC-002, SC-003) | From a fork open a non-draft change against the linked repository mentioning both items, repeat one in lowercase, include an unknown identifier and report CI. Push 21 referenced commits. Then repeat with a draft. | Each accessible item shows one change with title, URL, actor, state and CI. Latest 20 commits appear newest first. Draft toggle reveals drafts. Workspace B is unaffected by A’s delivery. Compare provider event timestamp to first successful panel observation over repeated runs; p50 <5 s and p95 <30 s. |
| Apply mappings (SC-003) | Map WEB open, ready, merged and closed events to distinct project states. Leave API without a mapping. Open as outsider, mark ready, then merge as the matched maintainer with “Closes WEB-123”. Replay; try a late open on the completed item. Push a closing commit first to a topic branch and then to default. | A workspace bot receives outsider credit, maintainer receives merge credit, activity includes origin and source URL. API stays unchanged. Only the default-branch closing push is eligible for its merged transition. Check state, activity, notification and cycle results after replay and late arrival. |
| Review (SC-004) | Edit references, change an item state twice in five seconds, remove all references, then restore eleven distinct items. Disable comments and repeat an edit. | Same comment ID throughout; final content has current fields and Plane links. Empty list clears details, eleven items collapse with a count, disabled comments receive no edits. |
| Start work (SC-005) | As an editor without provider authorization select a linked repository for WEB-123 “Fix login redirect”. Create its branch, attempt again, add a commit, then open a draft. Revoke the selected connection and try a new action. | First action starts web-123-fix-login-redirect at the captured default tip. Second reports conflict and preserves contents. Draft targets default with WEB-123 in title. Revocation reports reauthorization without a false success. |
| Unlink and diagnose | Unlink WEB while another project still links the repository. Send a new event, replay an older retained event, inspect logs as workspace and project admins. Simulate a temporary provider failure and replay after recovery. | WEB history stays visible and unchanged. Other eligible projects still receive updates. Project log and replay stay within authorized links. Verified receipts are acknowledged within one second. Recovery completes pending effects once. |
| Migrate (SC-006) | In a disposable copy of a legacy workspace record repository, sync, issue and comment IDs and relationships. Open Git Sync settings twice, including simultaneous opens. Compare migration mappings and original relationships. | All source rows reconcile, duplicate legacy repositories may share a canonical target, no duplicate links appear and legacy controls are read-only. Collect the same counts and unresolved IDs per workspace for all 214 before signing off migration. |

## Verify API-key parity

Set `PLANE_API` to the API origin (locally http://localhost:8000), and set `WORKSPACE`, `PROJECT_ID`, `ITEM_ID` and `PLANE_KEY` for the caller. Use a visible item first and then substitute the inaccessible item and restricted guest key.

```sh
project_api="$PLANE_API/api/v1/workspaces/$WORKSPACE/projects/$PROJECT_ID"
curl -i -H "X-API-Key: $PLANE_KEY" "$project_api/work-items/$ITEM_ID/development/"
curl -i -H "X-API-Key: $PLANE_KEY" "$project_api/git-sync/repository-links/"
```

Expect the readable panel for the visible item and 404 for the inaccessible one. Use the contract’s create-link body with a project-admin key, then list again and compare the returned link ID with project settings. Repeat with a guest key; link creation must be denied.

## Automated checks

```sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Include concurrency and recovery fixtures for duplicate deliveries through different connections, stale CI, failed enqueue after commit, uncertain comment creation, retry timing and the distributed rate limit. Advance a controlled clock across the 30-day retention boundary and confirm diagnostics expire while historical commits remain. Run frontend checks and the role matrix against both session and API-key routes. Tear down the isolated test environment with `docker compose -f docker-compose-test.yml down -v`.

## Implementation validation

The final focused Docker run passed 66 Git Sync unit and contract tests in 65.75 seconds. The broader unit and contract run passed 1,757 tests in parallel and 18 in a separate serial run. The serial module generates a UUID at collection time, so its test IDs differ across parallel workers. The production build passed all 15 targets, the repository checks passed all 56 targets, and all 22 locales matched the 3,958 English keys. Django applied migrations through `0134_git_sync_panel_latency` and found no pending model changes.

| Criterion | Evidence from the implementation run | Remaining release evidence |
| --- | --- | --- |
| SC-001 | Connection setup contract tests exercised all four host types through the settings API with controlled provider responses. | Time an administrator on each live host. The under-ten-minute setup target still needs a reachable installation, group credentials and a callback for each host. |
| SC-002 | On ten sequential GitLab push fixtures, the Docker PostgreSQL/RabbitMQ worker trial measured 0.330 s median and 0.372 s p95 from HTTP submission to the commit appearing in the item panel. The slowest durable acknowledgment took 0.198 s. | This sample measures the local integration path. It excludes provider-side dispatch and public network transit. |
| SC-003 | Automated cases covered multiple workspaces, edited references, stale CI, optional mappings, the event actor, idempotent effects and recovery of a missed enqueue. | Repeat the monorepo and contributor flows with live provider events. |
| SC-004 | Renderer and writer tests exercised 0, 10 and 11 items, a fork target, recovery of an uncertain create, edits and revocation. | Have a reviewer identify each item's purpose, assignees, priority and state from a live comment. |
| SC-005 | Session tests created a branch and a draft as an editor using another member's linked connection on both provider adapters, including conflict and uncertain-write recovery. | Confirm the one-action flow in the browser with live repositories. |
| SC-006 | PostgreSQL fixtures exercised repeat and concurrent visits, rollback, credential overrides, repository collisions and preserved issue/comment associations. | Run the read-only command against authorized data for all 214 customer workspaces. No customer dataset was available in this checkout. |
| SC-007 | Automated checks exercised stored credential encryption, the one-time handoff, redaction before truncation and credential-free settings responses. | Repeat the credential search in member-visible surfaces during the live host trials. |

Run `uv run python manage.py reconcile_git_sync` from `apps/api` against the authorized database to obtain one JSON report per workspace. The command only reads data. Review missing, unexpected and mismatched relationships, and distinguish shared canonical repository targets from duplicate active project links.
