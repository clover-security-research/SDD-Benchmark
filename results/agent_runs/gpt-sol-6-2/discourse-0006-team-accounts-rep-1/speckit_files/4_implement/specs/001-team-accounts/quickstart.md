# Validation quickstart — Team Accounts

Run after implementation on a disposable development site with the repository's Ruby, Node/pnpm, PostgreSQL and Redis setup. See [local setup](../../docs/developer-guides/docs/02-development-environments/08-local-setup.md). Use a mail catcher, a local webhook receiver and a DiscourseHub device connected to a reachable test site. Use a separate browser profile for each identity.

```sh
bundle install
pnpm install --frozen-lockfile
bin/rake db:migrate
bin/rake admin:create
bin/dev
```

## Fixtures and checks

Create an admin, a moderator with credentials and existing posts, a backing group with an owner and two members, a staff reviewer and an outsider. Configure an incoming email alias. Create a public and a restricted category, and a closed public topic. Set the moderator's existing team identity to be permitted to reply to the closed topic. Enable Team Accounts in site settings.

| Scenario | Run | Expected |
| --- | --- | --- |
| Conversion and recovery | Convert from the admin user page, test both group choices on separate users, then exercise duplicate/cap and failure cases. Try old sessions, credentials, reset/login links, social login and DiscourseConnect. Revert via admin and reset to a new address. | Same user, profile, staff presentation and post history. Old access ends. Failed conversion preserves existing access. Reversion ends delegation and only the new reset restores direct login. |
| Publishing and edits | As writer select the team, reply to the closed topic, and create a topic in scope. Move a team post out of scope and edit it. Exercise limits, stale selections, locks and inaccessible destinations. | Public author and limits belong to the team. Eligible moved posts remain editable. Denied actions preserve the draft and create no personal post. |
| Review | Turn review on. Submit a topic and reply as writer. Race two approval requests against one submission, reject the other and publish directly as manager. Toggle review off with another item pending. | One team post and normal publication notifications on approval, original writer preserved. Rejection and pending items create no public post or publication notification. |
| Staffing and attribution | Join using group enrollment, open Team tab and compare post and revision details across writer, manager, staff and outsider. Remove membership and refresh. Repeat with a group of 140. | Existing membership works, the roster and posts respect visibility, authorized viewers see attribution and outsiders cannot get it through public roster access. Removed delegates lose options and actions. |
| Inbox and switch | Switch as manager in browser and Hub, read/reply to a PM and update avatar and preferences. Remove ownership and try actions and push with the previously switched contexts. With a current manager, verify explicit return. | Active team and return action are visible. Personal secrets and team sign-in controls are inaccessible. Ownership loss terminates delegated operations and team push. |
| Notification and email | Send a public reply and email a new private message to the configured team address. Read the public notification as one writer and inspect the other writer's badge. Check mail routing, Hub push and direct PM URL as writer. | Shared read state updates and counts match visibility. Writers see no private notification metadata or content. Eligible manager receives team push and email goes to the configured group address. |
| Integrations and reporting | Repeat lifecycle/settings/post calls with scoped personal integration credentials. Subscribe authorized and ordinary webhook recipients, then revoke attribution access before redelivery. Inspect staff logs and reports. | UI and integration authorization agree. Only entitled deliveries have attribution. Logs show actions and four aggregate values reconcile to fixture events. |
| Rollout and usability | Start clean beta and GA configurations, test explicit setting overrides, and time first replies in the design-partner workflow. | Beta default off, GA default on, explicit choices preserved, default cap ten. At least 90% of assigned writers complete their first reply in two minutes. |

Use the [interface contracts](contracts/interfaces.md) for requests and the [data model](data-model.md) for expected state transitions. For approval races and revocation between enqueue and delivery, run deterministic request/job specs alongside the browser checks. Run the feature files added during implementation with `bin/rspec path/to/spec.rb` and `bin/qunit path/to/test.js` from the repository root. Run `bin/lint --fix` against the changed implementation files before handoff.

Track shared-password retirement through the beta survey and compare shared-account ticket counts across the specified equal 12-month windows by July 1, 2027. These outcomes require survey and support data.

## Release operations

| Date | Action | Evidence to record |
|---|---|---|
| February 22, 2027 | Keep the shipped default off. Set `team_accounts_enabled` to true on Ridgeline Games, Kestrel Robotics, Northfield Credit Union, and Larkspur Language Academy. | Record the four site setting changes and confirm the cap defaults to ten on a clean site. |
| April 5, 2027 | Change the shipped default to true in the GA release. Exercise clean sites and sites with explicit enablement overrides in both directions before rollout. | Record the GA commit and the observed settings before and after the release. |
| July 1, 2027 | Survey beta sites and count sites who retired at least one shared password. Compare shared-account support ticket counts across July 1, 2025–June 30, 2026 and July 1, 2026–June 30, 2027 UTC using the same classification and deduplication rules. | Record the survey numerator, response denominator, and retirement percentage. Record both ticket counts and the percentage change. |

For the first-reply usability check, record the number of assigned writers, each unassisted completion time from task start to publish or submission, and the share completed within two minutes. Use the 90% threshold in the specification. Production site changes, device tests, usability observations, and survey outcomes require the corresponding sites, device, participants, or data.

## Local verification

- Loaded the generated schema into a fresh PostgreSQL 16 database and applied the new migrations on the development test database.
- Ran the Team Accounts request, lifecycle, reports, incoming mail, Hub delivery, and webhook tests along with the existing authentication and session regression suites. The 140-member roster test verified pagination through the final 40 records.
- Built the frontend, checked TypeScript, and ran QUnit in Chromium. The browser tests verified the Me default, remembered topic selection, team avatars, delegated edit loading, draft retention after denial, writer pending feedback, review settings, and the approve and reject controls.
- Device verification, production beta opt-ins, the April default change, and design-partner measurements are pending.
