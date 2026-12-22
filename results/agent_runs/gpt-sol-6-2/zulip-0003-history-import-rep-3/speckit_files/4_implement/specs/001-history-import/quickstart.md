# Validate History Import

Run after implementation in a provisioned Zulip development environment with a local realm, owner, second owner, administrator and ordinary member. Prepare small supported Slack, Mattermost bulk and Teams fixtures with existing-channel matches, DMs, equal timestamps, files, inactive users and role changes. Use test credentials and an operator-authorized HTTPS fixture host with range support. Include a rejected private channel merge and both successful and exhausted file transfers.

```bash
./tools/provision
./tools/run-dev
```

Enable the server opt-in in development settings and set a finite web import upload limit. Use Organization settings → Import history in the URL printed by `run-dev`. Follow the [interface contract](contracts/history-import.md) and [lifecycle](data-model.md) when validating access and actions.

1. As owner, upload each source fixture and wait for preview. Verify estimates, matches, exclusions, proposed promotions and deactivations, and one preview-ready DM. Exclude a channel with an audience conflict. Submit, then confirm the existing settings and subscriptions survive and the excluded channel contributes no history, files or subscriptions.
2. Send live messages during execution. Compare channel and DM chronology, search results and stable pagination with historical and live messages interleaved. Confirm original sender and time, supported reactions and stars, no unread/mention entries or delivery notifications, and ordinary file access enforcement.
3. As administrator, submit a linked archive with a future schedule. Verify range requests at setup and a full retrieval only after execution starts. Check both owners receive the review link and approve from a mobile viewport. Replace the URL with an equivalent archive, adjust the schedule and verify one start at eligibility. Repeat with a changed archive, expired link and a server ignoring ranges. Verify actionable failure before writes and that expired links can be refreshed.
4. Exercise decline, pre-run cancellation, simultaneous decisions, manager access revocation and a realm mismatch. Modify channel access between approval and execution and verify re-review. Try three eligible runs and interrupt a worker after a committed batch. Verify at most two execute and the resumed batch sequence yields no duplicates.
5. Verify one successful file rewrite and one exhausted transfer retaining its original link. Check progress counts, terminal summaries, audit attribution and redacted diagnostics. Test that an unrelated user cannot read detailed reports.
6. Verify default-off self-hosted behavior, opt-in and per-realm Cloud pilot eligibility. Follow help links from all four source articles and confirm Rocket.Chat is listed for new organizations only.

Run focused checks from the development environment.

```bash
./tools/lint
./tools/test-backend zerver.tests.test_history_import zerver.tests.test_import_export zerver.tests.test_slack_importer zerver.tests.test_mattermost_importer zerver.tests.test_microsoft_teams_importer
./tools/test-js-with-node
```

The planned feature suite is `zerver.tests.test_history_import`. Use representative launch fixtures to measure the share of valid previews available within two minutes and median start-to-completion time for million-message runs. In launch reporting, compare the first 60 days of weekly ticket volume against the 60-day pre-GA normalized baseline, count distinct Cloud completions within 30 days of GA, and track failed execution outcomes as a share of completed and failed approved runs. Exclude cancellations. Targets are 70% ticket reduction, 20 distinct Cloud organizations, median execution under four hours and under 5% failed outcomes.
