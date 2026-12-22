# History Import Validation

Run these scenarios after implementation in a provisioned Zulip development environment. Use non-production source fixtures and a clean test realm so account, channel and file counts are deterministic.

## Setup

1. Provision the development environment if needed and start the app and its workers.

   ```bash
   ./tools/provision
   ./tools/run-dev
   ```

2. Enable history import through the development deployment setting and enable the test realm. Configure the dedicated import workers and periodic due scan. Use fixture-based Slack, Mattermost and Teams archives from the existing importer suites, extended with known access and attachment cases. Use offline mocked source requests for automated coverage and an approved HTTPS fixture store for linked archive browser tests.
3. Seed the realm with two owners, a non-owner administrator and an ordinary member. Include existing channel and DM history, a matching mixed-case email, a deactivated match, and a private channel whose history must stay restricted.

## Automated verification

From the repository root after the planned tests are added:

```bash
./tools/test-backend zerver.tests.test_history_import zerver.tests.test_realm_export
./tools/test-backend zerver.tests.test_slack_importer zerver.tests.test_mattermost_importer zerver.tests.test_microsoft_teams_importer zerver.tests.test_import_export
./tools/test-js-with-node
./tools/lint
```

The new suite should assert persisted transitions, data effects and security boundaries using [the data model](data-model.md) and [interface contract](contracts/interfaces.md). Freeze the clock for schedules and test competing transitions and fenced recovery with separate DB transactions. Cover authorization after actor permission changes, invalid or expired input, changed content, archive resource limits, unsafe retrieval denials and secret redaction. Simulate a stop before and after a batch commit, including the storage/DB boundary. Assert self-hosted defaults and Cloud per-organization gating.

## Browser and end-to-end scenarios

| Scenario | Expected outcome |
| --- | --- |
| Owner previews and immediately imports each source | Ready DM, expected estimates and exclusions, no second approval, expected destinations and completion counts. Existing new-realm imports still work. |
| Manager submits, owner opens review on mobile, manager reschedules | Both owners receive a review DM. Ordinary member and another realm cannot open the import. Revised time runs once. Separate decline and cancel cases produce no import writes. |
| Change a target's access settings after approval | Stale effects require revised preview and owner approval. A private audience conflict requires exclusion. Former source members gain no subscription. |
| Replace an expired linked URL | Verified same archive retains the preview, approval and scheduled time. Different content requires a new preview and authorization. Test archives exceeding the upload limit. |
| Verify merged history while sending live messages | Interleave historical and existing timestamps and test ties. Search, channel topics and exact-participant DMs show expected content, chronology and attribution. Matched profile values, channel settings and deactivation persist. Verify no alerts, unread badges, Mentions entries or edit-history entries for historical messages. |
| Disconnect the source | Copied attachments open for authorized users and remain inaccessible to others. Missing files keep their original links and appear in the completion summary. Check supported reactions, emoji conflicts, pins and stars. |
| Interrupt a run and oversubscribe workers | Two runs can execute across distinct realms. A third waits. Restart resumes committed work without duplicates. Irrecoverable failure reports committed counts. Check audit, redacted diagnostics and terminal credential cleanup. |

Check settings and review in narrow and wide layouts, light and dark themes, with keyboard navigation and long translated labels. Confirm progress phases, errors, banners and final counts update after reload.

## Scale and rollout verification

Measure preview bytes read and elapsed time for representative archives including the 118 GB Slack and 64 GB Mattermost linked cases. Confirm preview succeeds without a full archive transfer and a majority of representative previews finish within two minutes. Measure median run duration for million-message fixtures under normal concurrent traffic, with a target below four hours and approval/wait time excluded. Check bounded resource usage. Verify weekly starts, completions, durations, message counts and categorized failure metrics. Use those metrics and support baselines to track adoption, reliability and ticket reduction during the specification's rollout windows.
