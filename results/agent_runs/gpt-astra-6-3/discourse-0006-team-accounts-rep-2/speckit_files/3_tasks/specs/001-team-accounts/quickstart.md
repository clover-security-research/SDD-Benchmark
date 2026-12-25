# Team Accounts validation guide

Run after implementation in an isolated Discourse development checkout with supported Ruby and Node versions from [the plan](plan.md), PostgreSQL, Redis, a test mail sink, webhook receiver and Hub-capable HTTPS test site. Use separate browser profiles. Never convert a production account for a trial.

```bash
bundle install
pnpm install --frozen-lockfile
bin/rails db:migrate
RAILS_ENV=test bin/rails db:migrate
bin/rails admin:create
bin/dev
```

In another terminal run the planned focused suites and existing posting regressions.

```bash
bin/rspec spec/services/team_accounts spec/requests/team_accounts_spec.rb spec/system/team_accounts_spec.rb
bin/rspec spec/requests/posts_controller_spec.rb
bin/qunit --filter "Team Accounts"
pnpm lint:types
```

Use the [interface contract](contracts/interfaces.md) for requests and [state model](data-model.md) for database assertions. Seed through test fabricators or admin UI. Prepare an admin, unrelated staff, two writers, an owner, an outsider, a populated moderator with an active session, a group, two categories and a closed topic visible to writers where only the moderator may reply.

1. **Convert.** Verify beta automatic off, GA automatic on and explicit choices unchanged in release configuration tests. Enable the feature, select one category and confirm disclosures. Compare all FR-03 attributes and posts before and after. Check prior sessions and every FR-04 login route fail. Race two requests for one group and again for the last slot using separate database connections. Expect one commit and intact losing credentials. Repeat with inline group creation and a forced rollback.
2. **Publish.** Join through existing group controls. Reply to the closed topic as the team, verify avatar, badge, count and notification sender. Alternate writers to exercise shared slow mode. Try Me and an excluded category. Remove a writer with an open draft and verify rejection without fallback. Move a legacy FAQ and edit as the second writer. Check locked, expired, grace and new-revision cases.
3. **Review.** Enable review, submit a topic and reply and inspect the queue as owner, unrelated staff and outsider. Verify no public effects. Disable review, approve twice concurrently and reject the other item. Expect one approval-time publication with original credit. Repeat after withdrawing team permission and expect zero publications. Check direct manager posts and immediate edits.
4. **Switch.** On web and Hub verify writer denial, owner identity indicator, Sessions, message reply, avatar change, phone alert and return. Repeat with remember-me, renewal, logout and demotion during a shift. Check revoked devices receive no push and retained members can still write.
5. **Coordinate.** Trigger a mention and PM. Compare two members' previews and personal counts before and after marking read. Verify mail only reaches configured incoming mail and stops when removed. Compare post, history, group activity, source and webhook JSON with public and hidden rosters, invisible posts and missing integration scopes. Expect no unauthorized credit even on retry.
6. **Pause and revert.** Lower the cap, pause with pending items, verify blocked delegation and direct login, then revert while paused. Confirm cancellation, staff and group histories, old credential denial and reset to a new address. Re-enable and confirm no stale grants.
7. **Measure.** Seed a week with one writer producing two posts for one team and two writers producing three for another. Expect shares of 40% and 60%, review share 50% with one enabled, and median 15 minutes for delays of 10 and 20 minutes. Compare page query counts with 140 members and verify no enrollment work.

Record SC-03–05 with all four partners, including identity preservation, complete review and disclosure checks, and at least 90% unaided confident completion. By July 1, 2027 collect SC-01 survey results (at least 60%, three of four partners) and compare January–June support tickets against 2026 for SC-02 (at least 50% fewer).
