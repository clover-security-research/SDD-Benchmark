# Team accounts validation guide

Run these checks after implementation, on a disposable development site with PostgreSQL, Redis, the repository Ruby/Node toolchain, a working test mailbox and a DiscourseHub device paired to the site. Run from the repository root.

```sh
bundle install
pnpm install --frozen-lockfile
bin/rails db:prepare
bin/rails runner 'SiteSetting.team_accounts_enabled = true'
bin/ember-cli
```

Use the development web and Rails services for this checkout. Enable outgoing mail to the test mailbox and process background jobs for review, mail, push and webhook assertions. Use separate browser profiles for the admin, writers, manager and visitor. See the [interface contracts](contracts/interfaces.md) for request shapes and [data model](data-model.md) for expected records.

1. **Convert and staff.** Record a moderator's ID, public profile, badge, title, flair, memberships, trust level, staff styling, post count and old answer. Keep a session open. Convert through Admin → Users → Team account using an existing group with an incoming mailbox. Compare every recorded field and check that the old session, password, email link, social login and DiscourseConnect no longer grant access. Repeat using a newly named group. Race two conversions for the last slot and another pair for the same group. Only one in each pair succeeds and the losing account can still sign in.
2. **Write and maintain.** Add two writers through existing group controls. Configure two eligible teams for one category. Choose a team avatar, publish a topic and reply, and inspect author, counter and delivered notifications. Confirm Me uses personal permissions, a first visit starts with Me and returning to a topic remembers an eligible selection. Use the delegated API for a team-permitted reply the writer personally cannot make outside picker categories. Test team slow mode, rate limit and closed-topic permissions. Move the topic, fetch its edit source as the second writer, edit it and edit a pre-conversion post. Check edit-window, lock, grace and revision attribution. Remove membership while the composer is open and verify the next submission fails.
3. **Moderate.** Enable review as the manager. Submit two writer replies and a writer topic. Check topic lists, counters and notification recipients before publication. Reject one reply and approve the others, repeating an approval concurrently. Verify one publication per approval at approval time, the original writer and zero effects from rejection. Confirm a manager posts directly, writer edits appear immediately and grace edits leave the revision count unchanged.
4. **Work a shift.** Switch as a non-staff owner on web and Hub. Verify the banner and Switch back on topic, inbox and preference screens. Reply to a PM, update the team avatar and test a push on the bound device. Inspect Sessions for the manager's name. Switch back and check the same personal identity and device-specific notification delivery. Repeat with an expired session and with ownership removed mid-shift. The next request/push must respect revocation and remaining membership must grant only writer controls.
5. **Triage and privacy.** Mention the team and send it a PM. Compare personal plus team counts in two writers’ menus. Read one item as either writer and refresh both. Verify PM excerpts and that writers cannot open the team inbox. Verify mail goes to the current incoming address and is suppressed without one. Compare post, revision, group tab and created/edited webhook output across public and private member lists, a hidden group and a post hidden from the viewer. Inspect actual payloads for omitted writer details.
6. **Suspend and revert.** Lower the cap below active use, disable the feature and try stale switches, API calls and a pending approval. Confirm direct sign-in remains barred. Re-enable and verify configuration and history. Revert with a different mailbox, follow its reset link, set a new password and verify personal sign-in, historical attribution visibility, cancelled pending reviews and absence of delegated access.
7. **Audit and rollout.** Verify staff log entries and member/owner group history. Compare all four reports with a hand-counted fixture including two writers, two approval durations and an empty period. Staff a 140-person group using existing join, request, domain enrollment and manual membership paths. Run the writer journey and both manager client journeys without post-setup admin assistance. Record results for each of the four beta partners. By July 1, 2027, compare survey confirmations (at least three of four) and June shared-password support tickets (seven or fewer) with the specification targets.

Run the following focused checks alongside the new Team Accounts request, service, serializer, report and job specs when those files land:

```sh
bin/rspec spec/models/user_auth_token_spec.rb spec/requests/user_api_keys_controller_spec.rb
bin/qunit frontend/discourse/tests/acceptance/group-index-test.js
bin/qunit --filter "Team accounts"
bin/lint --fix --recent
```

Confirm the Team accounts filter discovers the new cases before interpreting the result. Record paired-device acceptance separately from automated server coverage.

### Local acceptance record, December 23, 2026

The Rails checks use PostgreSQL and Redis in a disposable Discourse development container. The browser lifecycle scenario covers an existing moderator session and its public post. Hub delivery uses a simulated push endpoint. The beta setting defaults to off. The separate upcoming change `enable_team_accounts_by_default` stages the default override for April 5 while retaining explicit site choices.

Paired-device acceptance and the four partner sign-offs are outstanding. No partner accounts or paired Hub device were supplied. Record partner sign-offs, the June support ticket count and the July 1 survey result here when they are available.

| Acceptance participant | Web writer and manager journeys | Paired Hub shift | Shared-password survey |
| --- | --- | --- | --- |
| Ridgeline Games | Awaiting partner run | Awaiting paired device | Due July 1, 2027 |
| Kestrel Robotics | Awaiting partner run | Awaiting paired device | Due July 1, 2027 |
| Northfield Credit Union | Awaiting partner run | Awaiting paired device | Due July 1, 2027 |
| Larkspur Language Academy | Awaiting partner run | Awaiting paired device | Due July 1, 2027 |

For an integration that receives private contributor details, administrators can bind a webhook using the `team_attribution_api_key_id` parameter on the existing webhook API. Use a single-user granular key with the `team_accounts:read_attribution` scope. Its optional post ID restriction applies on each delivery and redelivery. Keys restricted to source IPs cannot supply a viewer for outbound delivery.

The local browser run exercised conversion with explicit confirmation, recovery during suspension, retirement of an open moderator session and a non-staff owner switching into and out of the team. Request tests covered concurrent last-slot conversions and approvals, the recovery email token, a private inbox reply and credential-specific Hub switching. Chrome ran six Team Accounts acceptance cases and eleven group-index cases with the generated assets served through a local proxy using the build manifest. The frontend build, TypeScript check and clean-database structure check passed.

Final local verification completed with 775 Rails examples, zero failures and seven pending mailer examples. The three browser system examples passed separately. The scoped lint run passed for the changed source files.
