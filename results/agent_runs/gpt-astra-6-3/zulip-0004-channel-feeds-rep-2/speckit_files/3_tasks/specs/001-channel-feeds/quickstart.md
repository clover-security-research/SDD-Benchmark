# Channel feeds validation

Run after implementation in a disposable provisioned Zulip development checkout. The proposed backend test module and feature routes are future deliverables. Use two realms, an admin, a member, a second subscriber and a guest. Configure the installation key, minute dispatcher, dedicated queue worker, a controlled public fixture host and an isolated internal fixture approved only for the first realm. Use synthetic credentials and a test clock.

```bash
./tools/provision
./tools/test-backend zerver.tests.test_channel_feeds
./tools/test-js-with-node
./tools/lint
./tools/run-dev
```

Use the development URL printed by run-dev. In a second terminal set READER_URL to a disposable copied link without saving it in shell history. Check the [contract](contracts/channel-feeds.md) and [state transitions](data-model.md).

```bash
curl -sS -D - "$READER_URL"
curl -sS -D - -H "If-None-Match: $ETAG" "$READER_URL"
```

Set ETAG to the first response's quoted ETag before the second request. Expect 200 then 304 without cookies.

1. **Incoming.** Preview five dated items in each supported format. Compare the three previews with the first three posts after save. Refresh twice, then add twelve items. Expect ten posts and one “and 2 more” notice. Replay concurrent jobs and return omitted items after disappearance. Expect no repeats. Exercise empty, undated, missing ID/link, hostile markup, missing author and disallowed topic fixtures.
2. **Maintenance.** Deactivate the creator and verify continued delivery and attribution. Pause during fetch, replace the source, move to a private channel and resume as another subscriber. Check bot membership, retained history and old/new list events in separate sessions. Archive, restore, remove the destination and reassign. Delete during a pending fetch. Verify no stray sends. Simulate three failures, seven days and recovery. Expect one edited notice and a fresh streak after success.
3. **Protection.** Compare member and admin preview against the internal fixture. Verify the building icon, destination approval and denial in the other realm. Test redirects, conditional refresh, missing key, oversized, slow and login responses. Inspect forms, diagnostics, messages, audit, logs and OPML for synthetic secrets. Check 2,000/500 character limits. Verify protected replacements require new input.
4. **Readers.** Compare Atom and JSON with the newest 50 in each view, including guest searches, mentions, stars and both DM forms. Repeat with another user. Edit and delete messages, rename and move a topic, archive and restore, then revoke access while reusing the ETag. Expect fresh authorized output or empty personal results. Reset links and expect 404 even with cookies. Test partial signatures and deactivation. A public link survives reset and fails immediately on privacy change. Disable the server feature and verify both directions stop, then restore configuration.
5. **Transfer.** Export as admin and import into the other realm alongside nested reader OPML. Check unique matches, required fallback, per-row errors, paused protected entries and renewed internal approval. Repeat as member and expect denial. Compare API and web outcomes and check audit field names. Verify RSS help opens setup.
6. **Release evidence.** Run the UI checklist in .claude/rules/ui-testing.md including narrow screens, keyboard, themes and translations. Time ten independent add-and-follow trials. At least nine must finish within five minutes and confirm preview fidelity. Reject any duplicate, leaked secret or unauthorized result.
7. **Load and adoption.** Compare identical ordinary send workloads before and during a run with 300 active feeds and 300 readers polling one shared channel every minute across multiple cache expirations. Include cold starts. Measure due-to-start p95 ≤60 seconds, send p95 increase <5% and prepared-result hits divided by reader requests >90%. At GA+90 days require ≥25% of Standard/Plus realms with an enabled, unpaused feed successful in the last day and ≥70% fewer zulip_rss tickets than the preceding comparable pre-GA 90 days.
