# Quickstart: Validate workspace dashboards

Run after implementation, from the repository root. Have Docker Compose v2, the repository Node/pnpm versions, a test SMTP inbox with two mailboxes, an admin account and a controlled numeric HTTP fixture reachable from the worker. Use an isolated workspace.

## Start and check

```bash
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Open web on port 3000 and admin on 3001. Enable the test workspace in the rollout gate. Configure the test SMTP transport and sender. For signed-out tests, use the deployed CE or AIO proxy with web, Space and API upstreams so both prescribed root URLs are exercised.

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract -k 'dashboard or workspace_analytics_project_scope or cache_invalidation_permission_order'
pnpm check
pnpm --filter=@plane/i18n sync:check
```

## Regional review acceptance run

1. Create projects East and West with three and five high-priority open items respectively. Give Lena membership in both, and a guest and an invited editor membership in East alone. As Lena create EMEA Ops, add a high-priority count and a Table over both projects, resize them and share with the workspace. Reopen and verify eight and the saved grid. Repeat with Lena first, then with the guest first after clearing the isolated test cache.
2. Verify the guest sees three across the count, bar/slice drill-in, tabular view, CSV and PNG. Remove East membership and repeat immediately against warm results. Expect zero and no old labels. Restore membership. Change the guest's session range, open Lena's presentation and observe saved defaults, hidden controls and a refresh at five minutes.
3. Make the editor a dashboard editor and a guest a named viewer. The editor can pick both projects but preview only three items. Duplicate as the guest and edit the private copy. The original layout, grants and credentials stay independent. Remove the original viewer grant in specific-people mode and verify direct detail and widget denial. Verify an uninvited workspace admin can manage sharing without reading private results.
4. Authorize the fixture's internal host in workspace settings. Test a header-protected source, select its numeric field and save a five-minute widget. Verify a duplicate still reads successfully and all edit forms mask the secret. Change the fixture to return missing or nonnumeric data. Verify the last good number and history persist, an editor sees a redacted error, and a never-successful widget displays unavailable. Disable external metrics and verify test and periodic reads stop.
5. Create a weekly Monday 08:00 Europe/Warsaw digest to both test inboxes. In the scheduler integration fixture advance the clock through the due instant. Compare separate envelopes, identical PNGs and Table CSV bytes, inline numbers and sender name. Unsubscribe the external address and use Send now. Only the member receives it. Retry the same run and verify one delivery record per mailbox. Exercise missing month days and both DST transitions with the frozen clock.
6. Add two more matching items to reach ten, publish, and copy the iframe. Visit both URLs signed out. Inspect HTML, JSON, CSV, PNG and table actions. Each Table surface reports ten with no rows or identifiers. Rotate and repeat old page, embed and widget requests against warm storage. Expect denial. Try fresh codes, then disable local and instance publication individually, re-enable and check old codes remain invalid. Exercise expiry, deletion and transfer to an owner with narrower memberships.
7. Race two saves at the 24-widget, five-digest and 20-external-recipient boundaries. Verify the excess request fails and the existing records survive. Inspect workspace activity for creation, sharing, publication, digest trigger/count and deletion.
8. Have a design-partner lead repeat the build, Monday delivery and wiki publication using the linked help articles. Record whether they complete the review without recreating charts in a spreadsheet.

## Capacity acceptance

Use a production-like deployment, synthetic work items and isolated mail transport. Collect wall-clock latency across proxy, API and storage, plus definition-query counts, cache hit/miss, due/submit timestamps and queue depth. Separate cold and warm samples.

| Run | Pass condition |
| --- | --- |
| Open a 12-widget dashboard as 300 concurrent viewers with overlapping project scopes, then repeat at a simulated Monday 09:00 peak | p95 load <800 ms and eligible hits / widget reads ≥90% at peak. Include unequal memberships and verify values throughout. |
| Mark 20,000 dashboards opened within seven days and include older controls. Trigger one ten-minute sweep while five-minute readings and digests are due. | All eligible dashboards refreshed within 300 seconds, older controls skipped, external and mail queues remain on schedule. |
| Repeated signed-out loads with a valid warm embed, followed by rotation during traffic | p95 <300 ms, zero stored definition reads on warm hits, every request starting after revocation denied. |
| Schedule a Monday batch spanning timezones | Mail submission within two minutes of each due time. Compare accepted counts with audit events. |

See the [interface contract](contracts/dashboards.md) for payload boundaries and the [data model](data-model.md) for state transitions. Tear down the isolated test stack with `docker compose -f docker-compose-test.yml down -v`.

## Implementation verification, 24 December 2026

The isolated stack used PostgreSQL, Valkey, RabbitMQ, separate Celery workers, an SMTP capture server and synthetic East/West memberships. The release clock was advanced for the test processes. No customer data or production mail destinations were used.

| Criterion | Observation |
| --- | --- |
| SC-001 | The web dashboard requests its saved definition and authorized default results together. With 24 API processes and two threads per process, a fresh-revision single open took 418 ms. Across 300 distinct concurrent sessions, the first wave took 1,200 ms p95 and the warm wave 573 ms p95. All 600 responses had 12 widgets and the correct eight-versus-three counts. The warm run met 800 ms. The first concurrent wave exceeded the target. Instrumentation recorded zero evaluations for 3,600 warm widget reads, or 100% eligible reuse. Earlier separate definition and results requests reached 4,401 ms warm p95 on four API processes. |
| SC-002 | Four refresh processes materialized all 20,000 one-widget results in 66.93 seconds (299 dashboards per second). Verification read every expected result key and checked that the eight-day-old control had no refresh claim. A due external source sampled in 1.47 seconds during the sweep. |
| SC-003 | Across 100 successive warm embed loads the median was 27 ms and p95 was 64 ms. A burst of 100 simultaneous embed loads reached 592 ms p95 in the fresh-revision run. SQL capture confirmed zero stored dashboard or widget definition SELECTs on repeat page and embed loads. With requests in flight, rotation denied all 24 subsequently requested page, embed, widget, table, CSV and PNG URLs across both proxies. |
| SC-004 | The weekly digest finished in 1.06 seconds with two SMTP submissions. During a second cold refresh sweep the Warsaw, New York and Tokyo schedules completed within 1.04–1.33 seconds. The envelopes had distinct recipients, matching PNG and CSV attachments and the configured sender name. After signed-out unsubscribe, retrying one manual send key produced one delivery to the remaining recipient. |
| SC-005 | Chromium exercised report creation, project selection, preview, keyboard resizing, table configuration, sharing, guest access, a five-minute presentation refresh that stopped on exit, a Warsaw Monday digest and publication. The two signed-out routes worked behind both CE and AIO Caddy with their expected framing and cache headers. Authenticated tests verified eight versus three, membership removal, exports and a public table count of ten. A header-protected HTTP fixture was read through the external worker. Its duplicate sampled independently, and a failed selection preserved the last good reading. |
| SC-006 | Automated regional-review flows were exercised. No design-partner lead was available for the independent usability trial. |

Latency figures describe this shared test host and include proxy, application and storage time. The interactive figures exclude browser painting. The worker throughput describes the stated one-widget fixture. Translations were machine-assisted across the supported locales, with editorial corrections and no native-speaker acceptance review.


The unit and contract suites passed in the isolated stack. The final parallel run passed 1,739 cases, with 18 further cases passed separately because an existing parametrized test generates random IDs at collection. The 48 dashboard-specific tests also passed as a focused run. The production build (15 tasks), repository checks (56 tasks), locale synchronization and Django migration drift check passed. Chromium reported the same recoverable hydration warning on the existing Projects screen and on the dashboard screen served by the static SPA test host. The authored flows completed.
