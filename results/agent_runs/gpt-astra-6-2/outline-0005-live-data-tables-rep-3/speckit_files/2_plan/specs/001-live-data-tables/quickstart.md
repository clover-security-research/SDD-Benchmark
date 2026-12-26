# Validate Live Data Tables

Use this guide on a checkout containing the implementation. Run commands from the repository root. For expected API and persistence behavior, see the [interface contracts](contracts/) and [data model](data-model.md).

## Start a development workspace

Use Node and Yarn versions allowed by `package.json`, Docker Compose, mkcert and the existing local Outline sign-in setup. The Compose file creates the development database. On a fresh installation, configure instance secrets and a sign-in provider as described in `.env.sample`. Enable the workspace’s `dataTables` rollout flag in the test cohort.

```sh
docker compose up -d redis postgres
yarn install --immutable
yarn install-local-ssl
NODE_ENV=development yarn db:migrate
DATA_TABLES_ENABLED=true yarn dev:watch
```

Open the URL from `.env.development`. Set up Warehouse and Finance collections, an admin, two editors with separate Google test accounts, a viewer, and a guest limited to a single document. Use a second workspace to check isolation. Configure a share on both its standard address and a test custom domain. For Sheets, enable the Google Sheets API for the development OAuth client and register the implemented integration callback.

## Provide test data

Generate two small files and serve them from a test HTTP host reachable through the workspace’s authorized network or via a public test URL. Use this directory alone as the server root. Choose a unique host or route per run so counters and cache entries start clean.

```sh
fixture_dir="$(mktemp -d)"
awk 'BEGIN {print "region,stock"; for (i=1; i<=75; i++) printf "region-%02d,%d\n", i, i}' > "$fixture_dir/stock.csv"
echo '{"inventory":{"regions":[{"region":"east","stock":10},{"region":"west","stock":20}]},"unrelated":[{"code":"x"}]}' > "$fixture_dir/inventory.json"
python3 -m http.server 8081 --bind 127.0.0.1 --directory "$fixture_dir"
```

Point the test gateway or public test host at this fixture. The source log counts GETs. For automated cases use the existing `server/test/msw.ts` handlers and test factories to vary status, pages, headers, delays and account-specific responses. Record source-call counts before and after each action. Use a controlled clock for expiry, scheduling and retention.

## Exercise the five user stories

| Scenario | Actions | Expected evidence |
| --- | --- | --- |
| Warehouse runbook | Admin tests and saves a connection restricted to Warehouse. An editor inserts `inventory.json` via **/data → From a connection**, selects `inventory.regions`, renames stock to “On hand”, and changes column order. Move the document to Finance. Change 10 to 11 at the source and force refresh. | Test GET reports status. The guest sees both published columns and the new quantity. The moved block still works. Finance editors cannot choose or preview a new binding to Warehouse. A viewer cannot preview, inspect or force refresh. |
| Public file | Select **From a link** for `stock.csv`. Preview and insert it. Repeat with the nested JSON fixture, then sort and filter in one of two browser sessions. Download CSV with an authorized reader. | CSV preview has 50 data rows and headers. Insertion has 75. Nested JSON shows only selected fields. Sort and filter affect only one session. CSV matches its displayed labels, order and filter. A reader lacking download permission cannot download it. Check small-screen scrolling and keyboard access. |
| Private Sheet | Give editors A and B read access to a test spreadsheet. A connects in Settings → Integrations → Google Sheets and inserts `KPIs!A1:H40`. B narrows the range, then asks for a larger range. Disconnect A, read as a viewer, and let B select **Use my Google account**. | Narrowing uses A. The larger range issues no read with A until A approves it. Disconnect stops A’s reads and gives editors “Reconnect Google”. Eligible dated rows remain visible to readers. A successful transfer reads with B only after checking B’s range access. A failed access check leaves ownership intact. |
| Publication and export | Share the runbook at both addresses. Read after stopping its source. Export to HTML, Markdown and JSON, and save the print view as PDF (also check native PDF export where installed). Import authorized JSON and Outline Markdown copies. Repeat with a never-loaded block and a personalized table. | Source GET count stays fixed throughout share reads and exports. Both addresses display eligible rows and update age, or “Data not loaded yet”. Static exports retain row and column order. Markdown remains a readable table in another renderer. Outline imports restore configuration subject to current authorization. Personalized rows never appear in shared content. |
| Diagnose a failure | Give an editor a wrong path returning 404, then a valid JSON response with a missing selected array. Have the editor identify each problem, repair it and refresh without assistance. Compare a preview with the published block throughout. | Inspector distinguishes HTTP status from a parse failure on a successful response. Sample, method, timing, URL, headers and sanitized cURL are available to the editor. A failed refresh dates the last success accurately. A preview leaves that success unchanged. The next successful refresh replaces both the published result and the latest attempt. |

## Run focused regressions

Create the test database once if absent, then migrate it. Use a dedicated development Redis and test database. Run the following baseline and feature-file filters after implementation. Vitest must discover the new feature tests for the latter filter.

```sh
NODE_ENV=test yarn db:create
NODE_ENV=test yarn db:migrate
yarn test server/utils/fetch.test.ts server/routes/api/documents/documents.test.ts
yarn test DataTable dataTable
yarn tsc --noEmit
```

Exercise the following assertions in collocated suites with two independent sessions or workers where relevant.

- **Freshness and concurrency.** Create 30 eligible documents, expire their common result and open them together. Count one source read sequence, then fresh cache hits. Mixed five-minute and hourly intervals follow the shortest active schedule. Remove only the isolated ephemeral result cache and confirm PostgreSQL still serves the last success. Advance the clock past seven days without a visit and check that the five-minute scan skips the table. Manual-only copies trigger reads on insertion and explicit refresh only.
- **Bounded source reads.** Supply empty data, repeated next links and each advertised pagination form. Assert headers with zero rows for empty data and a truncation notice on a loop or row/page cap. Exercise both sides of the 20-page, five-redirect, 5,000-row, 15-second and 10 MB limits. Count bytes as chunks arrive and confirm cancelled streams close. Verify a denied destination receives zero requests across test, preview, refresh and pagination.
- **Audience and diagnostics.** Enable identity on a test connection and return a different rota for each of two readers. Verify separate results and inspection histories, anonymous sign-in placeholders, and correct identity headers only at the authorized source. Echo synthetic credential and identity values in headers, query and body. Check the inspector, cURL, exported configuration, metrics and logs for disclosure. Bound the sample at 64 KB. The 21st preview or forced refresh within a minute is rejected independently for each action.
- **Block lifecycle.** Paste a block twice, duplicate a document, create one from a template, restore a revision and import into the second workspace. Check unique block addresses, unchanged configuration and isolated edits. No copied authority, deleted credential or former owner may authorize a fetch. An unrelated share cannot retrieve the block by ID.
- **Offboarding.** Delete a connection. In a separate fixture suspend or remove a Sheets owner during an in-flight read. Check disabled fetching and dated authorized rows on day 29. Bulk reassign to a consenting owner with range access and include one inaccessible range. Successful transfers recover, inaccessible ranges retain their prior state. At 30 days all unreassigned or source-removed entries lose row access on signed-in, share and export surfaces even before cleanup runs.
- **Rollout and measurements.** Switch off each gate separately while an expired read is queued. Confirm foreground and scheduled work produce no source GET. Compare repeated matched loads of ordinary and warm live-table pages on the same device and data volume. Report median difference (target at most 50 ms), percent of lookup hits (at least 90%), source-specific failure rates and p95 fetch duration. Check connection and network changes identify workspace and actor in audit history. Evaluate adoption and support-ticket outcomes after launch using the windows in the [success criteria](spec.md#success-criteria-mandatory).
