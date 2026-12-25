# Team Accounts validation guide

Run after implementation in a disposable Discourse development checkout with repository Ruby and Node versions, Bundler, pnpm, PostgreSQL, Redis, browser test dependencies, a mail catcher and a paired Hub device. From the repository root run:

```bash
bundle install
pnpm install --frozen-lockfile
bin/rake db:migrate
RAILS_ENV=test bin/rake db:migrate
bin/rake admin:create
bin/dev
```

In a second terminal run the planned focused suites:

```bash
bin/rspec spec/services/team_accounts spec/requests/team_accounts_spec.rb spec/system/team_accounts_spec.rb
bin/qunit frontend/discourse/tests/acceptance/team-accounts-test.js
```

Use [interface contracts](contracts/team-accounts.md) for requests and [data model](data-model.md) for invariants. Repeat management and posting cases with scoped individual keys and verify missing scopes fail.

1. Enable beta on a test site. Create moderator Support, save its profile and history, open two sessions and create older answers. Set up a restricted roster with one owner and two writers. Preview a public open group first and verify both warnings. Race duplicate links and the last available slot. Verify losing requests change nothing. Lower the limit and confirm existing teams still work.
2. Convert Support. Compare all FR-003 attributes and verify both sessions end. Check password, link, social and Connect login denial. Add and remove a writer using ordinary group controls and confirm access changes on refresh and stale draft submission fails.
3. In a readable closed topic where Support can reply, choose its avatar and post. Check author, totals, slow mode and exhausted limits. Compare Me, multiple teams and a connected submission outside picker categories. Move an older post and edit as a colleague. Verify current raw, locks, grace behavior and revision credit. Compare guest, roster viewer and staff results on posts, group page, history and scoped versus unscoped events.
4. Enable review. Submit a writer topic and reply. Verify no reader alerts or posts. Disable review, race two approvals of one item and reject the other as staff. Expect one publication dated at approval with original credit. Re-enable and verify immediate manager posts and writer edits.
5. On web and Hub switch as owner, navigate, reply to a PM, change avatar and notification preferences, check device listing and push, then return. Verify writer denial. Repeat with simultaneous devices and demote owner. Team actions and push stop everywhere while personal return remains available.
6. Mention Support. Compare both writers' totals and PM previews, deny inbox access and mark one alert read. Refresh the second menu and verify personal alerts remain unchanged. Check mail destination with and without an incoming address.
7. With 140 members inspect query counts. For two teams publishing two and three posts with one and two writers respectively, expect 40% and 60% shares. Enable review on one team and verify 50%. Approval delays of two and six minutes yield a four-minute median.
8. Leave a proposal pending. Disable the feature and verify suspended access, blocked direct login and admin reversion. Revert, verify cancellation and staff-only history, then reset using a new email.

Record conversion and reply outcomes at Ridgeline Games, Kestrel Robotics, Northfield Credit Union and Larkspur Language Academy. Require four successful conversions, zero leaked or duplicate publications and successful manager returns with zero writer switches. By 2027-07-01 survey beta sites for at least 60% stopping password sharing including at least three original partners. Compare January–June 2027 tickets against January–June 2026 for a 50% reduction. Exclude the full-year 186 figure from that comparison.

## Implementation record, 2026-12-23

Development and test migrations ran on disposable PostgreSQL databases. The local build, type checks, lint, Chromium acceptance tests and system tests passed with plugins disabled. The scoped key tests exercise the server side of Hub switching. The attribution query test compares a growing page and rosters up to 140 members. Local query plans used the posts and notification ordering indexes. These results do not establish production latency.

The group Team controls and user menu alerts use expandable sections. Group data comes from TeamAccountsController. The beta setting remains off by default. Before enabling any site, deploy the authentication guards on every node and verify disabled recovery. Native Hub menu, device pairing, push delivery and return require a matching Hub client and physical device validation.

### Release evidence

| Beta site | Conversion | Reply | Manager return | Writer switch denied | Leaks or duplicates |
| --- | --- | --- | --- | --- | --- |
| Ridgeline Games | Pending | Pending | Pending | Pending | Unmeasured |
| Kestrel Robotics | Pending | Pending | Pending | Pending | Unmeasured |
| Northfield Credit Union | Pending | Pending | Pending | Pending | Unmeasured |
| Larkspur Language Academy | Pending | Pending | Pending | Pending | Unmeasured |

SC-003 through SC-005 await observed partner trials for the February 22 beta. At the April 5 GA decision, check explicit site overrides before changing the default. SC-001 and SC-002 require the July 1 survey and matched January–June ticket counts. No partner, deployment, survey or ticket data was available in the checkout.
