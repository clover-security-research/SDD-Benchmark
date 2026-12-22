# History Import Validation

Run these checks after implementation in a provisioned Zulip development environment. Use disposable realms, fixture archives and mock provider endpoints. Use an active owner, a second owner, an authorized manager, an ordinary member and a user outside the realm.

```bash
./tools/provision
./tools/run-dev
```

Enable history import for the test realm, assign the manager through **Who can import history**, and start from **Organization settings → Import history**. See the [interface contract](contracts/history-import.md) for equivalent API operations and the [data model](data-model.md) for states.

1. **Each source** — Upload small Slack, Mattermost and Teams fixtures with accounts, channels, threads, DMs and files. Include a case-insensitive match, inactive account, role change, unresolved email and existing private channel. Correct unresolved source data, exclude a channel and approve disclosed effects. Check preserved profiles, status, owner minimum, subscriptions and existing channel settings. Verify excluded content is absent.
2. **Delegation and time** — Submit as manager, open the owner DM on a mobile browser, and verify ordinary and cross-realm users cannot open the preview. Exercise decline and cancellation on separate jobs. Approve a scheduled run, move its time, and replace its link with an equivalent one. Race cancellation, approval and claim using API requests. Check that one transition wins and that stale destination changes invalidate the review.
3. **Live history** — Send messages before and during the import. Check interleaving across several pages, same-time ties, exact DM membership, topic/recent ordering, permalinks, search and protected history with users on both sides of each permission boundary. Check new messages and events continue to work. Verify no import-created unread badges, Mentions, push, email, edit history or labels. Check supported reaction, emoji and star/pin conversion.
4. **Large archive and files** — Use an authorized HTTPS range fixture with instrumented byte counts and partner-scale ZIP64 archives for performance runs. Verify preview reads index/metadata only, then force link expiry and confirm no writes. For successful retrieval, verify copied file access after removing source access. Simulate transient and permanent errors, denied destinations and redirects with local test doubles. Check bounded attempts/time/concurrency, original-link fallback, sanitized summaries, and global execution capacity using three due jobs across test realms.
5. **Recovery and rollout** — Interrupt a multi-batch run after a commit and resume it using fresh credentials. Check no duplicate messages, uploads or notices, and verify audit actor/counts and terminal secret cleanup. Test Cloud partner and GA settings, server defaults/overrides and legacy new-realm import regression. Record preview duration, active execution duration, failure categories and completed realm counts for the specified rollout measurements.

Run focused automation as modules are added:

```bash
./tools/test-backend zerver.tests.test_slack_importer zerver.tests.test_mattermost_importer zerver.tests.test_microsoft_teams_importer zerver.tests.test_import_export zerver.tests.test_realm_export
./tools/test-backend zerver.tests.test_history_import
./tools/test-js-with-node
git diff --check
```

`test_history_import` is the planned feature test module. Run `./tools/lint` on the changed implementation and documentation files. Verify the new help article and its four source-guide links in the development help center.
