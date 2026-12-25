# Validation after implementation

Use an isolated Discourse development checkout with repository Ruby and Node versions, PostgreSQL, Redis, local mail capture, a running job worker and a coordinated Hub test build. From the repository root run the following with development and test databases configured.

```bash
bundle install
pnpm install --frozen-lockfile
bin/rails db:prepare
RAILS_ENV=test bin/rails db:prepare
bin/rake admin:create
bin/dev
```

In a second shell run the planned suites and existing regressions.

```bash
bin/rspec spec/services/team_accounts spec/requests/team_accounts_spec.rb spec/system/team_accounts_spec.rb
bin/qunit --filter "Team accounts"
pnpm lint:types
```

Use [HTTP contracts](contracts/http.md) for scoped API repeats and [state transitions](data-model.md) for persistence checks. Capture mail, jobs, events and timestamps alongside browser results.

1. Enable the beta setting. Create a moderator Support with history, two sessions and factors, a separate admin, a custom group with a manager and two writers, a visitor and two readable categories. Restrict posting in one to the team. Snapshot profile, counts and old post styling. Convert in admin and compare every FR-003 attribute. Both sessions end. Password, link, social, DiscourseConnect and previous keys fail. Race two conversions at the final slot and against one group. Only one succeeds and the losing account stays intact.
2. Exercise domain joining, requests, manual and free membership and promotion. With two teams select Support, reply in the restricted category and reload. Verify avatar, remembered choice, team counts and personal session. Select Me and check personal restrictions. Move the topic outside picker categories. Verify another writer can load raw and edit, subject to locks and edit window. Repeat via scoped API including posting outside picker categories. Remove membership before send and expect denial. Alternate writers under slow mode.
3. Enable review. Submit a topic and reply. Check no announcements or public posts. Disable review and verify both remain. Race approvals, then reject the other as staff. Verify one publication at approval time with original writer. Check direct manager posting, immediate large edits and small grace corrections with retained editor history.
4. On web and Hub switch as a non-staff owner, inspect banner and session list, reply to a PM, update preferences, connect alerts and return. Repeat and demote during the switch. Verify pending actions and further device deliveries stop. Retain personal and writer access. Confirm writers see normal PM previews but cannot open the inbox. Mark a mention read and compare both menus and personal counts. Change then remove the group address and verify delivery destination then suppression.
5. Toggle roster visibility and compare visitor, member, scoped and unscoped event outputs, revisions and group activity. Confirm unreadable posts stay hidden. Seed two teams with three posts by two writers and one by one writer in one week. Expect four posts, 75% and 25% shares, 50% review if one enabled and a five-minute median for approvals at two and eight minutes. Check bounded query counts with 140 members.
6. Lower capacity, disable delegation and verify sign-in remains blocked. Revert while disabled with pending proposals. Check cancellation, released group, staff and group histories, new-address admin reset and invalid old password.

For SC-003–005 run all four partner trials named in [the specification](spec.md). Require complete preservation, zero old access, correct decisions and attribution for every sample, and at least 90% unaided completion and identity awareness separately per role. By 2027-07-01 survey all beta sites for at least 60% password retirement including three named partners. Compare January–June ticket totals in 2027 and 2026 for at least a 50% drop.

## Deployment and recovery

Keep the beta disabled on 2027-02-22. Back up the site database and run the six additive migrations before deploying application code. Drain old web and worker processes before enabling the setting. Verify that every process rejects direct team login, including while delegation is disabled. Never roll back to code without that protection while conversions remain active.

To pause the pilot, disable delegation, drain in-flight work and confirm that pending proposals remain unpublished. For permanent recovery, revert the specific conversion as an administrator, verify that downstream work is cancelled and confirm control of a new address before using the normal administrative email change and password reset. Never restore shared credentials.

Keep the default off on 2027-04-05 unless all four partner trials meet SC-003 through SC-005 and the native Hub parity run passes. Preserve explicit site overrides. Record each trial's retained attributes, failed login attempts, publication timestamps, attribution and unassisted completion rates separately. Results are pending. On 2027-07-01 compare the survey with the three-of-four target and January through June ticket counts with the same months in 2026, targeting a reduction of at least half.
