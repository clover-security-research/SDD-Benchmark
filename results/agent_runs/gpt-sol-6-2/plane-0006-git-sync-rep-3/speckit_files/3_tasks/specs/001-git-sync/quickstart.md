# Git Sync validation guide

Run after implementation in a test deployment and dedicated provider repositories. Prepare a workspace admin, two project admins, an item editor, a restricted guest, a public API integration token, and two projects with mapped states including Completed. Have installations for GitHub Cloud and GHES, plus GitLab Cloud and self-managed test accounts. Configure instance app and OAuth settings, workspace rollout and approved test network reachability. Use a private CA for the self-managed TLS case.

From the repository root, prepare the test environment and run the existing suites.

```sh
./setup.sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
pnpm check
pnpm --filter=@plane/i18n sync:check
```

For interactive validation start the API using the local Docker stack and run `pnpm dev`. Open the web app at `http://localhost:3000`. That stack needs an HTTPS callback/intake URL reachable by the provider. Use the routes and expected status codes in the [interface contract](contracts/interfaces.md).

| Scenario | Steps and expected outcome |
| --- | --- |
| Setup and bounds | Time test and save on each provider variant. Inspect per-probe elapsed time and status, successful setup within 10 minutes, and one-time webhook secret display. Exercise private CA and authorized network access. Verify denied destinations, off-origin redirects, revoked credentials, pagination cap, and throttled recovery in provider fixtures. |
| Shared links | Share a member connection, discover repositories and link one repo to both projects. Revoke sharing and check operations require renewed authorization. Unlink one project and deliver another event. Verify its previous history remains and new entries appear only for eligible items. |
| References and automation | Push a mixed-case reference in a branch and commit. Open a cross-project PR, update CI, edit its text, then merge a fork PR with closing keywords. Push a closing commit to the default branch. Verify per-source removal, latest 20 commits, one mapped transition per eligible event/item, actor or bot attribution, origin and provider URL, and Completed protection. |
| Summaries | Authorize publication for two items and include a restricted third item. Check all six fields and omission of the third. Edit references, change state and revoke audience authorization. Verify the same comment is reconciled and bursts coalesce. Link from another workspace and verify only the elected workspace publishes. |
| Development actions and API | From an editable item initiate branch and draft with a single repository, then repeat with multiple links and select explicitly. Verify naming, base, draft title, branch reuse rules and denial for a viewer. Compare scoped web and public link/development responses with eligible and ineligible credentials. |
| Recovery and latency | Deliver a burst of signed provider fixtures with duplicates and out-of-order revisions. Force transient provider failure and replay as workspace admin after recovery. Verify acknowledgement within one second, median visible latency under five seconds and p95 under 30 seconds for valid events that produce panel updates. Compare project and workspace log visibility, check redaction and 30-day expiry, and confirm no duplicate effect. |
| Migration and rollout | Seed legacy connections, links, issue associations and comment pointers. Trigger first-visit migration, interrupt and retry, and compare source and destination counts and associations. Verify the legacy banner and read-only page. Before 1.17 retirement, reconcile the PRD's 214 workspaces using privileged rollout records. Verify beta workspace isolation and the self-managed 1.16 default. |
| Analytics | Compare counts and timings from the acceptance fixture to emitted connection, repository, PR reference, automation, latency and summary edit metrics. Verify payloads carry no credentials or private provider content. |

Tear down the isolated test stack with `docker compose -f docker-compose-test.yml down -v` when its test data is no longer needed.
