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
