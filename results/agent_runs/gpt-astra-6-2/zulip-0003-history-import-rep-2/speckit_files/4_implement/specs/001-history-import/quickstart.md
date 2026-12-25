# Validate history import into an existing organization

Run this guide against the implemented feature in a disposable Zulip development
organization. The existing importer suites run on the baseline checkout. The
history import tests and settings page below are planned acceptance checks.

## Set up

From the repository root inside a supported Zulip development environment, run:

```sh
./tools/provision
./tools/test-backend zerver.tests.test_slack_importer \
    zerver.tests.test_mattermost_importer zerver.tests.test_microsoft_teams_importer \
    zerver.tests.test_import_export
./tools/run-dev
```

Open `http://localhost:9991/devlogin`. Enable the proposed history import feature
for the test organization and set `MAX_WEB_DATA_IMPORT_SIZE_MB` to a small
positive size. Keep the development workers and scheduler running. Use separate
browser profiles for two owners, a migration manager, and an ordinary member.
Create a second organization to check isolation. Have an owner grant the
manager's group **Who can import history**.

For a small Mattermost upload, package the existing fixture:

```sh
archive_dir=$(mktemp -d)
(cd zerver/tests/fixtures/mattermost_v11.1.0_fixtures/raw_mmctl_output && \
    zip -qr "$archive_dir/mattermost.zip" .)
ls -lh "$archive_dir/mattermost.zip"
```

Set the upload cap above the size printed for this trial. Use the Slack ZIP and
directory responses in `zerver/tests/fixtures/slack_fixtures/` and the Teams
directory in `zerver/tests/fixtures/microsoft_teams_fixtures/` for the other
source trials. Use offline service responses for Slack and Graph in the
automated tests. Keep approval, workflow and message assertions on the normal
public endpoints. See the [contracts](contracts/) and [data model](data-model.md).

## Planned automated checks

Run these once the acceptance tests, UI and migrations are in place:

```sh
./tools/test-backend --coverage zerver.tests.test_history_import
./tools/test-js-with-node
./tools/test-js-with-puppeteer
./tools/test-api
./tools/test-migrations
./tools/test-help-documentation
./tools/lint
```

Exercise the following cases in the feature suite with a fixed clock and two
independent worker connections. Serve fixture archives through an instrumented
HTTPS test origin supporting byte ranges and immutable versions. Count requested
bytes, record credential presence by destination using dummy credentials, and
allow the fixture to return transient failures or change versions.

| Trial | Action | Expected observation |
| --- | --- | --- |
| Selective preview | Submit a linked archive larger than the upload cap, close the tab, then open the creator's ready notification. Repeat with expired, non-selectively-readable, and over-limit uploaded archives. | Only listing and metadata bytes transferred for the preview, with no complete retained link copy. Errors identify a valid next action. |
| Approval and capacity | Exclude one channel, submit a future run, then race two owner decisions. Repeat with approval after the due time, a creator cancellation before approval, and an owner cancellation before start. Submit three due, approved imports. | One decision per submission. No early or cancelled start. At most two active runs server-wide. A queued run starts when a slot frees. |
| Identity and scope | Renew the link to the same version and reschedule after approval. Separately present a different archive and change the origin after approval. Change a destination match to widen the reviewed access. | Same content retains the approval and revised schedule. Different content or newly expanded access cannot be written under the old approval. |
| Authorization | Repeat protected list, detail and mutation actions through the browser and authenticated `/api/v1/realm/history_imports` interface as each role, including a user from another organization. | Owners can configure permission and decide. An ordinary member cannot manage imports. A manager cannot approve, change permissions, or manage another creator's job. Cross-organization records and secrets remain inaccessible. |
| Files | Return an accessible protected file, a permitted customer-hosted file, a file shared by excluded and included messages, and a file that repeatedly returns a transient error. Deny an unapproved destination. | Up to eight simultaneous file transfers per import. After the initial failure and up to three retries, the original link remains and the summary identifies the failed file. Credentials reach only their intended service. Only included references claim files. |
| Recovery | Interrupt a worker after a committed batch. Restart it, redeliver the job, then import another workspace with overlapping source-local identifiers. | Native and already-written rows retain identity. No duplicate messages, reactions, subscriptions, copies, or completion DMs. The second workspace imports independently. Audit and final counts reconcile with committed rows. |

## Verify the member and owner experience

1. For each source, seed a pilot with a case-variant destination channel and
   email, a private source channel matching a public destination, a deactivated
   account, and native messages before and after a known legacy message. Include
   a one-to-one DM, a group DM with overlapping participants, threads, a
   retrievable attachment and an unavailable file. Record settings, subscriptions,
   unread counts, Mentions and native message links before importing.
2. As manager, open **Organization settings → Import history**, start the import,
   and compare the preview with the fixture. Check date range, account matches,
   new accounts, created and merged channels, destination audiences, added
   access, role changes, and estimated messages/files. Exclude a channel and
   verify the revised scope. Every owner should receive a Notification Bot DM.
3. On a phone-width browser, follow the DM, review that exact scope and approve
   it. Observe the download, conversion, file and writing counts. Send ordinary
   pilot messages while the run proceeds. Repeat an owner-created trial to
   verify that owner submission authorizes it. Check keyboard focus, long names,
   light/dark themes and the decision banner at phone and desktop widths.
4. As a participant, search for the legacy message. Page in both directions in
   its channel/topic and DM, reopen a native permalink, and check recent
   conversations. Verify original author, timestamps, chronological order,
   read state, thread topics and the unthreaded source topic. Check preserved
   emoji, reactions, stars or pins where supported. Historical messages must
   generate zero email/push deliveries, new unread counts, mention entries and
   edits. Verify the offboarded account still cannot sign in.
5. Disconnect the source. Open a successfully copied file as a participant,
   confirm its mapped sender owns it, then try the same DM and file as a
   nonparticipant. Compare actual totals and failed-file details in the
   completion DM with the fixture. Confirm both owners and the creator received
   it once and that sending a welcome announcement requires a separate action.
   Inspect audit records, phase timings, failure status and terminal secret
   cleanup using the test suite. Inspect logs and summaries for the dummy
   credential and signed-link values.

## Rollout and scale trials

In staging, run repeated one-million-message trials during normal pilot traffic.
Record median execution time (target under four hours), preview time (target
median under two minutes), and separate approval, scheduling and capacity wait.
Run a linked 118 GB Slack trial with 2,300 people, 3.1 million messages and
410,000 files. Check selective preview traffic at the origin, bounded transfer
concurrency, progress after worker restart, final totals, and successful native
sends and searches throughout.

Test Cloud partner access on 2027-02-01 and the Cloud default on 2027-03-16
with a controlled clock. Check Server 13.0 default off, explicit opt-in, and the
13.1 default. Follow links from the Slack, Mattermost, Teams and Rocket.Chat
help guides and check their supported destinations. During rollout, reconcile
weekly start/completion totals, runtime, message totals and failure reasons.
Compare distinct completing Cloud organizations (at least 20 within 30 days),
failures among started approved runs (under 5%), and equivalent ticket rates
before and within 60 days of launch (at least 70% deflection).

## Local validation results

On the development PostgreSQL installation, the three source importer suites and
the existing import/export suite passed before and after implementation (142
tests each time). The migrations applied through `0821`, and
`tools/test-migrations` reported no model drift.

The local end-to-end provider tests imported files from Slack, Mattermost and
Teams. Authorized members could download the copied files after disconnecting
the source. The feature and tus regression run passed all 55 tests, and
`tools/test-api` passed against a running development server.

Three local Mattermost preview trials used a generated upload containing one
million historical messages, one matched account and one new channel, with no
attachments. From normalized indexing through destination review planning,
the trials took 16.029, 14.871 and 15.942 seconds (median 15.942 seconds). Each
trial counted exactly 1,000,000 messages and used 168,214,528 bytes for its
temporary SQLite index. These timings exclude archive transfer, worker queue
wait, and destination writes.

An instrumented local TLS origin served an 8,000,263-byte ZIP. Preview made
seven range requests totaling 241 bytes. The subsequent staged download matched
the source byte-for-byte.

The ZIP64 range test placed a review index beyond byte 118,000,000,000 of a
sparse file. The reader verified the directory and read the index with less
than 100,000 bytes of range traffic. The sparse fixture exercises large offsets;
the populated Slack pilot trial still requires its archive, directory credentials
and staging deployment.

Both chronological indexes were also built concurrently on a disposable local
PostgreSQL table with 3,100,000 synthetic message rows. The realm index took
3.04 seconds and the realm/recipient index took 2.75 seconds. A concurrent
writer committed 42 additional rows. PostgreSQL used a backward index-only
scan on the recipient index for the latest 100 messages (0.603 ms execution).

The staging execution median for the four-hour target, pilot mail/push and traffic
observations at scale, and post-launch support and adoption metrics are pending.
