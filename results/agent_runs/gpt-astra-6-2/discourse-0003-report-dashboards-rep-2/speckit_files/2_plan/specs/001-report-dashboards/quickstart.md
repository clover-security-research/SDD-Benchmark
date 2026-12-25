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
