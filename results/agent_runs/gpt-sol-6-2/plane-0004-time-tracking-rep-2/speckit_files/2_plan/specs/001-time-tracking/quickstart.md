# Time Tracking Validation

Run after implementation. Use the repository-pinned Node/pnpm and uv versions, Docker Compose, and a local PostgreSQL/Redis/worker stack. Use a test workspace and test feeds.

```bash
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d
pnpm dev
```

Open the web app on port 3000. Create two enabled projects with different leads and one disabled project. Seed open, closed and archived work items and accounts for a guest, contributor, project admin, billing manager, contractor and workspace admin. Give two reviewers equivalent access and one reviewer different access. Use two browsers for the same contributor. For calendar tests prepare controlled public and workspace-permitted private feeds with timed busy, free, all-day and recurring events.

## Automated checks

From the repository root run these after the feature tests are present.

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/contract
pnpm check
pnpm --filter=@plane/services test
pnpm --filter=@plane/i18n sync:check
```

Cover duration normalization, role matrix, scope, application and public API contracts, rollback, notification retries, and transactional races against PostgreSQL. Check migration graph and generated lockfile through the existing migration-check workflow.

## End-to-end scenarios

| Scenario | Expected outcome |
|---|---|
| Guest logs `1.5` on an archived enabled item. Start a timer from each browser, then test a blocked stop and repeat via integration. | Time tab shows 90 minutes. Only the latest successful timer runs; prior time saves once. Blocked changes preserve elapsed time. Disabled public creation returns the documented 400. |
| Add an empty row by each reference form and reload. Add a 60-minute grid entry over a 30-minute manual entry, then clear the grid. Import a CSV containing an unavailable item. | One durable row, 90 minutes before clear, 30 minutes after, and row-level CSV rejection with no writes. |
| Submit a cross-project week and a zero-hour week. Verify in-app/email routing. Edit one reviewed week before bulk approval. Attempt entry mutation and item deletion on an approved week, reopen an unsent one, and reject/resubmit another. | Correct lead or fallback, stale review outcome per week, activity preserved, deletion and mutation blocked until eligible reopen, routing recomputed after rejection. |
| Sync sample feeds, repeat conversion, fail ten times, manually recover, disconnect and try the private feed from self-managed. | Only eligible events and distinct occurrences appear. One entry per conversion, safe diagnostic, pause and notification, successful retry resumes, pending suggestions disappear on disconnect, entry remains. |
| Open shared reports under equal, different and revoked scopes. Add rate override and missing/mixed-currency cases. | Equal scope sees identical recent results, changes to access take immediate effect, unauthorized fields are absent, finance sees date-effective and incomplete amounts separately by currency. |
| Generate standard, Xero and payout exports for a month with approved and open time. Reopen a source before dispatch, regenerate, mark the replacement sent and attempt reopening. | Only eligible approved rows reconcile to priced amounts, currency partitions are correct, Xero draft import reconciles, stale dispatch fails, and sent records block reopen. |
| Load a workspace with two million representative entries and open a shared report with 60 concurrent viewers. Measure cold and warm opens. | Visible p95 under 1.5 seconds and no cross-scope reuse. Pilot Monday reuse exceeds 80%. |

Evaluate SC-001 and SC-003 using guided usability sessions and pilot telemetry. Verify SC-006 on both release environments using the complete journey above. Use the [API contract](contracts/api.md), [web contract](contracts/web.md), and [data model](data-model.md) for field and permission expectations.
