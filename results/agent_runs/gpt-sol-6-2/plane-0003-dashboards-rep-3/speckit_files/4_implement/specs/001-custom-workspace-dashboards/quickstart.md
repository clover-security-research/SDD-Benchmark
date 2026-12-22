# Dashboard Validation Quickstart

These scenarios apply after implementation. Use the repository's supported Node and pnpm versions, Docker Compose and a local mail sink. Run the setup and boot commands from the repository root.

```sh
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d
pnpm dev
```

Open Web on port 3000, Admin on 3001 and Space on 3002. Start with a workspace where dashboards are disabled and verify the sidebar and dashboard routes are unavailable. Enable dashboards for that workspace. Seed an admin, owner, editor, guest and unrelated member, with two projects and different active project memberships. Add issues with contrasting priorities, labels, assignees, cycle membership and dates. Use a test mailbox for external delivery and a controlled JSON fixture for external metrics.

| Scenario | Steps and expected outcome |
|---|---|
| Build and present | Create the five Plane widget types. Move and resize, save defaults and reload. Verify the 25th widget is rejected and the table shows at most 50 rows. Apply personal filters, check another viewer still sees saved defaults, and verify the full-screen view refreshes at five minutes. Exercise table, PNG, CSV and drill-in against seeded items. |
| Share and copy | Warm results as owner, then open as a guest with one project. Compare counts, rows and exports. Verify editor project choices use owner scope while results use viewer access. Duplicate as guest and confirm limited private ownership. Revoke a viewer and remove project membership during a warm window, then repeat reads and exports. Test admin management without read access and owner departure followed by transfer. |
| External metric | Test and save a controlled source at an allowed interval. Verify masked retain/replace, deadline/size bounds, workspace approval controls, and credential isolation through defensive transport tests. Simulate invalid data and an unavailable upstream, then verify last good value or empty unavailable state and safe editor diagnostics. |
| Digest | Save a Monday 08:00 Europe/Warsaw digest and capture two deliveries including an external recipient. Compare attachments and inline numbers, trigger Send now, unsubscribe one address and retry both paths. Verify the disclosure, caps and individual unsubscribe. Exercise repeated worker dispatch, missing monthly dates, DST gaps/folds, owner departure and schedule edits with a controlled clock. |
| Publish | Warm page, iframe and PNG for a board including Table and person groups. Inspect network payloads for aggregate-only display data. Rotate, disable, delete and toggle policies in separate runs. Verify previously warmed endpoints deny subsequent access and an expired embed can be replaced. Revoke owner and project eligibility during a refresh and verify stale jobs cannot restore access. |

Run the API suite and repository checks.

```sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Use representative seeded data and production-like worker settings for performance acceptance. Record p95 time to all 12 widgets with 300 simultaneous opens, Monday peak widget reuse, refresh duration for 20,000 recently opened dashboards, warmed embed render time and primary-store query count, and scheduled dispatch delay. Compare to SC-001 through SC-004 and repeat scope and revocation checks while results are warm. Moderate the beta build/share/schedule workflow with five workspace leads and verify at least four finish independently.

See the [model](data-model.md) and [interface contracts](contracts/dashboard.md) for validations and result shapes.

## Implementation validation

The Docker API suite passed 1,736 tests during implementation. A later run of the dashboard and affected workspace and account tests passed 44 tests. The Web, Admin, and Space production builds and type checks passed, along with the frontend dashboard tests, repository checks, Django migration checks, copyright check, and locale key synchronization.

Chromium verified creating a board, selecting projects, moving a widget with the keyboard, opening and closing presentation mode, and rendering the public page and embed. The API checks exercised all five Plane displays, mixed-access viewers, guest duplication, aggregate downloads, link rotation, owner-scoped digest dispatch, and unsubscribe. A controlled authenticated JSON fixture verified external connection testing and credential masking. Celery retained the last successful reading after the fixture began failing.

| Criterion | Result |
| --- | --- |
| SC-001 | The local Gunicorn run with eight workers, eight threads per worker, and persistent database connections completed all 300 concurrent requests for a warmed 12-widget board. Client-side API p95 was 4.14 seconds with cold connections and 1.32 seconds after warming the connection pool, exceeding the 800 ms target. Each widget read in the warmed run reused its eligible result. Monday peak traffic remains unmeasured. |
| SC-002 | Eight local Celery processes refreshed 20,000 seeded dashboards in about 18 seconds. The load fixture used one Number widget per dashboard. Representative widget mixes remain unverified. |
| SC-003 | Twenty warmed embed API requests had a 27 ms p95 in the local Gunicorn run. The warmed read still queries PostgreSQL to validate live publication policy and owner scope. The primary-store requirement remains unmet. |
| SC-004 | A seeded scheduled run dispatched two snapshots to the development email backend in 2.36 seconds from the test due time. Production provider timing remains unverified. |
| SC-005 | API and browser checks verified mixed project membership against warmed results, denied revoked links and embeds, and confirmed aggregate-only publication. Coverage includes scoped CSV output and missing projection denial. |
| SC-006 | Moderated acceptance remains pending because five workspace leads were unavailable. |
