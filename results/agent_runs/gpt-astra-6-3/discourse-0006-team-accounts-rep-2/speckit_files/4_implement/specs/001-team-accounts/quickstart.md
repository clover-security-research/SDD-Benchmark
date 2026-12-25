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

## Local execution record — 2026-12-23

The initial posting baseline and the focused RSpec, system, QUnit and repository lint commands could not start. The image has no Ruby executable. PostgreSQL and Redis clients, an isolated database, delivery sinks and an HTTPS Hub test site were unavailable. No migration, runtime authorization check, timing measurement or delivery trial is recorded as passed.

Node 22.20.0 failed the engine check. A temporary Node 22.22.0 installation outside the checkout allowed a frozen pnpm install, TypeScript checking, ESLint on changed frontend files and the Discourse production frontend build to complete successfully. Ruby tree-sitter parsing, YAML parsing and git whitespace checks succeeded. These checks do not validate database behavior.

Implementation decisions include resolving the automatic rollout at midnight UTC on April 5, 2027, keeping the existing group as the sole roster and retaining a separate conversion period for each relink. The team HTTP actions share a controller. The device key model binds both grant flows. Group role revocation uses a PostgreSQL trigger so bulk updates and deletions also end bindings.

## Deployment and rollback checks

1. Keep the mode explicitly disabled. Apply the additive migrations on every site, then deploy direct-login and credential guards on every application and worker node. Verify every node rejects credentials for a test link even while disabled.
2. Enable only in staging. Exercise the seven scenarios above, including browser and Hub sessions, retries against an isolated webhook receiver, and mail routing to a test sink. Verify the losing transaction leaves no group or credential changes.
3. Pause and verify active bindings end, pending reviews stay private and existing team users still cannot log in. Re-enable and verify fresh grants are required.
4. To roll back, keep the guards deployed and pause. Revert each active link through the admin action, verify cancellation, set a fresh address and use normal password reset. Check for zero active periods and bindings before removing guards. Preserve audit and credit tables.

## External validation schedule

| Exercise | Target | Status |
|---|---|---|
| Real-device Hub access, notifications, logout, expiry and revocation | Before beta and again before GA | Pending devices and isolated HTTPS site |
| SC-03–05 partner 1 | Identity comparison, review, disclosure and unaided completion | Pending |
| SC-03–05 partner 2 | Same protocol | Pending |
| SC-03–05 partner 3 | Same protocol | Pending |
| SC-03–05 partner 4 | Same protocol | Pending |
| SC-01 survey | July 1, 2027 | Planned, no survey sent |
| SC-02 ticket comparison | July 1, 2027, January–June 2027 versus January–June 2026 | Planned, no production data accessed |

Record successful unaided completions and confidence separately for each partner. Use the targets above and leave missing measurements blank.
