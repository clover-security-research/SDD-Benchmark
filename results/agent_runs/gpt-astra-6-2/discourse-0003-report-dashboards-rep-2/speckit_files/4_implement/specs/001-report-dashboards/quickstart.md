# Validate report dashboards

Run this guide on the implemented feature in a disposable Discourse development checkout. Use PostgreSQL, Redis, the pinned Ruby/Node/pnpm toolchain, a running job worker and a local SMTP capture service. Use two isolated sites or groups for transfer tests and two HTTPS origins for the intranet test. Use synthetic rows and addresses.

## Prepare and run

From the repository root, install dependencies and prepare the local database.

```sh
bundle install
pnpm install --frozen-lockfile
bin/rails db:prepare
bin/rails runner 'SiteSetting.data_explorer_enabled = true; SiteSetting.data_explorer_dashboards_enabled = true'
bin/dev
```

Run the plugin suites in a second terminal. Use the existing group request and system report specs as compatibility checks.

```sh
LOAD_PLUGINS=1 bin/rspec plugins/discourse-data-explorer/spec
bin/qunit plugins/discourse-data-explorer/test/javascripts
```

Create Support and Support Leads, an owner, a designated manager who belongs to both groups, an ordinary Support member and a nonmember. As admin, save a safe daily-count query accepting a days parameter, a numeric count and a table with synthetic topic references. Share the first two with Support and the third only with Support Leads. Configure the delivery sink, approved embedding host and the admission backend described in [the interface contract](contracts/interfaces.md).

## Exercise the workflows

1. Open Support → Reports. Verify Dashboard first and List available at zero tiles. As manager, find the Leads report under other reports. Attempt to save it to Support and expect a share-required error. As admin grant the share, then save a 14-day bar chart, number and table. Reorder and resize with the keyboard. Open as an ordinary member and check titles, period and order; management stays owner/manager-only. Try invalid typed input, an oversized title, duplicate placements and one over the configured tile limit.
2. Observe pending before the first worker pass, then success and refresh age. Request Refresh now twice in one minute and check throttling. Force a refresh error in the test harness and verify only matching authorized prior success remains. Change SQL or parameters and expect pending with old data absent. Compare cards, CSV, PM and email using a referenced topic visible only to the editor. Verify no restricted row, excerpt, link or attachment reaches the member or external audience.
3. Freeze time in the job specs. Schedule a weekday 08:30 Europe/Madrid Table + CSV PM and a monthly board email for five test addresses. Advance through a weekend, DST gap/fold and a short month. Check PM history, mail capture and email history for format, ordering, ages, first 100 inline rows, attachments and footer. Retry the same occurrence concurrently and check one dispatch; simulate ambiguous SMTP acceptance and verify reconciliation without blind retry. Age a snapshot past 15 minutes and verify deferral. Check partial and all-empty packs with skip-empty on and off.
4. Fetch a recipient manage URL twice as a mail scanner. Verify no state change. Use the form to change time and format, add an assistant, pause, resume and unsubscribe. Inspect the assistant's separate delivery and credentials. Check other recipients retain their preferences, unsubscribed credentials stop working, and concurrent additions at the limit admit at most one new distinct address. Convert an external address to a nonmember account before dispatch and verify withholding.
5. Open a share URL signed out, rename and move the tile, then download CSV from the same URL. Check expiry and revocation for page and download. With third-party cookies blocked, load a frame on an approved page after its backend admits the viewer. Try an unapproved origin, an unauthenticated restricted page and a shell with only the tile ID. Each must withhold content. Demote the publisher while a delivery is queued, then retry reads, downloads, delivery and admission. Verify zero withdrawn disclosures while former managers who remain members can still read ordinary group reports.
6. Export, preview and confirm on the second site/group with matching shared definitions. Compare layout/parameters, new identities, pending state and disabled publication. Preserve a dashboard subscription, and check that old tile links and schedules have ended. Preview an unmatched report as manager and verify no partial change. Repeat as admin to create/tag/share it. Test unsupported version, invalid references and a destination share changed between preview and confirmation.
7. Disable the dashboard setting with jobs queued. Exercise direct URLs, public links, downloads, embeds and due delivery. Verify legacy List, manual runs and existing recurring automation still work. Inspect group activity history for the required actions and verify logs omit private credentials.

## Measure acceptance

Seed 12 populated tiles. Warm ordinary application caches and issue at least 100 member dashboard reads under representative concurrent load. Record end-to-end p95, response sizes and SQL/query-run instrumentation. Require p95 below 400 ms and zero Data Explorer executions during those reads. Seed more than 200 due tiles and inspect successive quarter-hour sweeps for cap, ordering and eventual refresh. Repeat with two sites to check site independence.

Compare weekly distinct group viewers and manual runs of the same reports against the design partner's pre-beta baseline. Use monthly admin time logs for the recurring-request measure. Capture partner workflow completion and revocation results alongside these measurements; the local suite alone cannot establish adoption. See the [plan](plan.md) for thresholds and the [data model](data-model.md) for persistence expectations.

### Connect an approved embedding backend

An admin registers the HTTPS host and allowed page paths in Discourse embedding settings. Authenticated admin requests to `PUT /admin/reports/embed/hosts/:id/credential.json` return a backend credential once. Store it on that host's server. Repeating the PUT rotates it and cancels outstanding tickets. DELETE on the same URL revokes it.

Place the Sharing snippet on the approved page. On iframe load, the parent sends `{type: "dashboard-connect"}` to the iframe window with the exact forum origin as the target. Accept `dashboard-nonce` only from that iframe's window and forum origin. Send its nonce to a CSRF-protected endpoint on the parent backend. The backend checks the current viewer's access to the actual page, derives the canonical HTTPS page URL and allowed tile from server-side configuration, and POSTs JSON containing `page_url`, `tile_id` and `nonce` to the forum's `/reports/embed/admissions` with `Authorization: Bearer <credential>`. Keep this credential on the server. Return the short-lived ticket only to the admitted viewer, with no-store caching.

Send `{type: "dashboard-ticket", nonce, ticket}` to the same iframe window and exact forum origin. The frame verifies the parent's window and origin and redeems the ticket once. Reload the frame for a fresh handshake after ticket expiry. Change the snippet query to `?scheme=dark` for dark mode.

Discourse masks the credential segment of share and recipient-management paths before Rails request tracking. Configure the same redaction on reverse proxies, CDNs, and the intranet backend, which receive the original URLs or admission requests before the application. For both credential paths, retain the route prefix and response status in access logs.

The Chromium system spec in `spec/system/view_a_published_dashboard_tile_spec.rb` exercised the cross-origin exchange in a credentialless iframe. Playwright supplied the intranet page and forwarded its backend admission request to Rails. The browser loaded the real shell, script and projected result. The publication and recipient request specs also checked path redaction and form authenticity. All nine examples passed on a freshly migrated, seeded test database on 25 December 2026.

## Local implementation verification

On 25 December 2026, the full Data Explorer RSpec suite passed on a freshly migrated PostgreSQL database with an isolated Redis instance (904 examples, seed 54486). The plugin QUnit suite compiled the plugin assets and passed all 152 tests in Chromium. Repository lint passed on the changed implementation files.

The local exercises covered Dashboard and legacy List navigation, saved periods, typed values, layout conflicts, cached reads, refresh throttling and withdrawal. Delivery tests covered local recurrence, per-recipient changes, PM and multipart email, protected CSV downloads and uncertain email handoff. Publication tests covered revocation, demotion and regrant, signed-out CSV and the two-origin frame. Transfer tests copied a two-tile layout between groups as an owner, refused a missing destination share, required explicit admin approval for report creation and preserved board subscriptions through replacement.

## Partner release decision

The default remains off. As of 25 December 2026, the repository contains no Lumen pre-beta run counts, partner admin time logs, or signed partner workflow results. GA remains gated. The target dates in the plan are 25 January 2027 for beta and 16 March 2027 for GA.

For the same group and report IDs, retain the pre-beta weekly sums of `data_explorer_dashboard_usage.manual_runs`. Compare them with post-adoption weekly sums and `tile_views`. The weekly viewers report counts distinct accounts per group. Calculate the manual-run reduction as `1 - post_runs / baseline_runs`. For admin hours, use the same partner cohort and recurring-request categories in both months and calculate `1 - post_hours / baseline_hours`. A missing or zero baseline leaves the corresponding gate open. Record partner completion of the four workflows and their withdrawal checks before enabling GA.

## Parameter choices and scalar approval

An admin can constrain values saved to a tile by adding a dashboard choices block after the report's Data Explorer declarations. Each entry is a JSON array. Scalar parameters take one choice and every element of a list parameter must be an allowed value. An ordinary run from List still accepts the underlying Data Explorer parameter type.

```sql
-- [params]
-- int :days = 14
-- [dashboard-allowed-values]
-- days: [7, 14, 30]
SELECT day, day * 3 AS requests FROM generate_series(1, :days) AS day
```

For a reviewed scalar report such as the synthetic series above, an administrator can record the review in the Rails console with `DiscourseDataExplorer::DashboardReview.approve_scalar!(reviewer: admin, query: query, group: group, external: false)`. Review the output across every allowed input and use `external: true` only for output suitable for external recipients. Changes to SQL or declarations require a new review. Simple numeric reports and recognized ID projections have built-in handling. For example, `SELECT id AS topic_id, title FROM topics ORDER BY id` rebuilds titles and checks group and reader permissions at read time.

## Local workload measurements

On December 25, 2026, two isolated PostgreSQL site databases in the Discourse development container each served 100 measured authenticated dashboard GETs with two concurrent Rack integration sessions after four warm-ups per session. Each board had four number tiles, four 14-row series tiles and four topic tables with linked resources. A worker populated each snapshot before timing. The session used a member-scoped API key and disabled the test process's global request rate limiter. The timings include Rails processing and JSON serialization. They exclude browser rendering and network transit.

| Site database | 12-tile GET p95 | Largest response | Foreground report executions |
| --- | ---: | ---: | ---: |
| dashboard_workload_one | 315.15 ms | 35,854 bytes | 0 |
| dashboard_site_b | 162.70 ms | 35,842 bytes | 0 |

Execution counts instrumented the Data Explorer SQL runner. A 213-tile due backlog on each site claimed the oldest 200 IDs in due-time order. A repeat sweep in the same quarter hour obtained zero additional claims. Advancing by 15 minutes reached every overflow tile on both sites, including when the first batch's leases expired. These results are local test-environment measurements.
