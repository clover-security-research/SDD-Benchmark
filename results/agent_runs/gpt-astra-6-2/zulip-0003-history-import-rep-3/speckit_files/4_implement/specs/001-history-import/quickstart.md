# Validate an existing-organization history import

Run these trials on a disposable, provisioned Zulip deployment once the planned feature is implemented. Use a populated realm with live traffic. Use a second realm for isolation tests. The [API and settings contract](contracts/history-import.md) defines actions and the [data model](data-model.md) defines expected transitions.

## Set up and run

1. From the checkout root, run `./tools/provision`. For the disposable writer trial, enable `HISTORY_IMPORT_WRITERS_ENABLED`. Set `HISTORY_IMPORT_ENABLED = True` in local development settings and configure a positive `MAX_WEB_DATA_IMPORT_SIZE_MB` for uploads. Configure private staging, the history-import queue consumer and due-run dispatcher as for production. Start the development server with `./tools/run-dev`.
2. Seed an owner, a non-owner import manager, a second manager, a member outside the permission group, an inactive account and a second owner. Set **Who can import history** to the managers' group. Create a private Design channel, send a recent pilot message and create a group DM. Save the pilot permalink.
3. Prepare authorized test workspaces for each source, with current and former channel members, older and interleaved messages, same-second messages, threads, group DMs, reactions and one working and one missing attachment. Include a case variant of Design, a channel to exclude and a source email matching the inactive account. Use a test Slack bot token or test Graph credentials as appropriate. For repeatable backend runs use provider stubs and fixtures from `zerver/tests/fixtures/{slack_fixtures,mattermost_fixtures,microsoft_teams_fixtures}`. Supply the trusted source evidence described in [research](research.md).
4. Run existing converter and new-realm regression tests before and after implementation. Run the proposed integration suite after it lands.

```bash
./tools/test-backend zerver.tests.test_slack_importer zerver.tests.test_mattermost_importer zerver.tests.test_microsoft_teams_importer zerver.tests.test_import_export
./tools/test-backend zerver.tests.test_history_import
./tools/test-js-with-node
./tools/test-api
./tools/test-help-documentation
```

## Acceptance trials

| Trial | Actions | Expected evidence |
| --- | --- | --- |
| Preview | As manager open Organization settings → Import history, submit a direct link, leave the page and follow the ready DM. Compare counts and mappings against the fixture manifest. Exclude a channel and submit for yesterday. Repeat with capped upload, expired URL, renewed URL and a server ignoring range requests. | Estimates update, excluded-only files disappear, listed people remain. Range-server request log shows only listing and metadata bytes before execution. Invalid links show recovery instructions. No run starts while awaiting approval. |
| Decisions | Follow each owner's DM in a mobile browser. Reschedule an approved run, renew the same bytes, then cancel before dispatch. Try the detail URL as an outsider, another manager and a user in the second realm. Submit a second run as owner. Race duplicate decisions against dispatch. | Only authorized actors can mutate. Creator cannot cancel after approval. Owner-created run needs one decision. At most one start event per run. A changed archive or new access grant requires fresh review. |
| Merge and search | Approve one run per source. During the run send native messages. Follow the pilot permalink, paginate both directions in channel, topic, search and DM views and inspect recents as a participant and outsider. Repeat with a client using legacy pagination. | Native IDs resolve. Each expected message appears once with its mapped sender and date. Private DMs have exactly the reviewed audience. Settings, memberships, roles and inactive sign-in match the review. No historical delivery notifications, mention entries, edit history or unread increments. |
| File outcomes | Observe the progress page, finish with the missing file, revoke access to the source, then open the copied file as sender, participant and outsider. Inspect the terminal DMs, audit log, file report and credential store. | Copied file remains available to authorized readers. Missing file retains its source link after four total attempts. The report displays the safe failure reason. Actual counts agree with database records, secrets have been removed and an announcement requires an explicit send. |
| Recovery | Use the backend worker harness to stop after committing a write batch and after staging an object. Redeliver the job. Start three eligible jobs in separate realms. Change a reviewed channel destination or increase the access delta before its batch commits. | At most two execution slots and eight file transfers per run. Resumed counts, IDs, files and bot notices match a clean run. Drift pauses affected writes, and previously committed work is recognized on reapproval. |
| Rollout | Test effective settings immediately before/on both Cloud dates as partner and ordinary realms. Test Server 13.0 defaults and opt-in, then the 13.1 default. Visit each source help article. | UI and API agree on availability. All four guides distinguish supported destinations. Existing new-organization import still works. |

## Capacity and release evidence

Run multiple one-million-message trials plus the 118 GB partner-shaped fixture on representative hardware with a bounded-range HTTPS origin, monitoring resident memory, staging disk, DB lock waits, phase counters and normal send/search requests. Record archive bytes read during preview and execution separately. Confirm the two-minute preview and four-hour runtime median targets, report sample size, and verify the large job completes while live messages remain sendable and searchable. Reconcile final counts and weekly metrics with the fixture and run audit trail. The estimated eleven hours for the large case is a planning reference.

### Local directory-scale measurement

A ZIP64 fixture contained 410,000 empty attachment entries and one two-byte
metadata member. Its total size was 54,940,196 bytes. Across three cold reader
instances a local range-response stub served eight ranges totaling 30,750,197
bytes per preview. Directory validation and reading the metadata member took
2.68, 2.43, and 2.86 seconds (median 2.68 seconds). Peak process RSS was
401,128 KiB including fixture generation. This measures central-directory
processing. Network latency, native writes and concurrent send/search latency
require separate release trials on representative infrastructure.

A 65-message PostgreSQL test database provided a query-plan smoke test. An authorized chronological window of 100 rows took 0.517 ms, the same query narrowed to a recipient took 0.182 ms, and a private-message recents query took 0.099 ms. These sample sizes do not support a production index decision.
