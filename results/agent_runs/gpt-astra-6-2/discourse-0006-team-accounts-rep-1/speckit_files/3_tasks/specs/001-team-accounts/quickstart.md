# Validating team accounts

Use a disposable Discourse development site with PostgreSQL, Redis, the repository Ruby and Node versions, pnpm, and mail capture. Have a compatible DiscourseHub device for the mobile shift check. These scenarios apply after implementation.

```sh
bundle install
pnpm install --frozen-lockfile
bin/rails db:prepare
RAILS_ENV=test bin/rails db:prepare
bin/dev
```

In Admin, enable team accounts. Prepare an admin, a moderator identity with historical posts, a group with two writers and one non-staff owner, a nonmember, and two categories. Give the moderator access to a topic where the writers cannot personally reply. Keep a logged-in moderator browser and record profile and post URLs. Use separate browser profiles for the admin, owner and writers.

| Exercise | Expected observation |
| --- | --- |
| Convert the moderator in Admin > Users > Team account with one selected category. Try the old session, password, social login, passkey and email link. Repeat conversion using the same group and race two conversions for the last slot. | Same profile and post IDs, badge and staff styling. Old sessions and direct login fail. At most one final slot is consumed and failed conversions preserve credentials. |
| Post a topic as writer A, reply on the restricted topic, then post personally. Edit an old team FAQ outside selected categories as writer B. Test locked posts, expired edit window and consecutive grace-period corrections. | Correct team avatar and author for delegated posts, personal byline otherwise. Shared limits across writers. Team edit rules apply, folded edits create no revision, original writer stays fixed. |
| Turn on review. Submit a writer topic and reply, reject one and approve the other twice concurrently. Open as an ordinary reader before and after. Have the owner publish and writer edit. | No public post or notification before approval. A single approved post has approval timestamp and submitting writer. Rejection stays private. Owner publication and permitted edits bypass team review. |
| Switch as owner on web and Hub, reply in team inbox, change avatar, connect push, inspect Sessions and switch back. Demote the owner while switched, then attempt another request and push delivery. Try switching as writer. | Banner and return control persist. Team owns messages, avatar and eligible device deliveries. Sessions identifies owner. Demotion ends team device access, preserves writer ability, and personal sessions resume as the operator. |
| Enroll a domain-matched user and open a composer. Remove membership before submit. Read a team mention as one member and refresh another member's menu. Trigger a PM notification and test email delivery with and without an incoming address. | Stale submission is denied. Both team menus show the same read state and corrected badge. Writer sees usual excerpt and cannot open team-only PM. Mail goes only to configured group recipients. |
| Toggle roster visibility and compare a post, revision history, group Team tab and scoped integration payload as member and outsider. Include an old post and a restricted topic. | Team byline persists. Individual attribution follows current roster visibility, pre-conversion posts lack invented writers, and invisible posts never appear in activity. |
| Disable the feature, re-enable, then revert to an unused email and redeem its reset. Inspect staff/group logs and weekly reports. | Delegation suspends, history survives, direct login stays blocked until reversion and recovery. Conversion, review changes and reversion identify actors. Counts reconcile with published posts and completed approvals. |

From a second shell, run the existing integration suites together with the new team-specific specs added during implementation.

```sh
bin/rspec spec/requests/posts_controller_spec.rb spec/requests/session_controller_spec.rb spec/requests/notifications_controller_spec.rb spec/requests/reviewables_controller_spec.rb
bin/qunit frontend/discourse/tests/integration/components/user-menu
```

For partner sign-off, repeat moderator posting at Ridgeline with a 140-person group, shared replies at Kestrel, review at Northfield and domain enrollment at Larkspur. Record sampled permalinks, reader observations and approval timestamps against SC-003 and SC-004. See the [interface contract](contracts/team-accounts.md) and [state transitions](data-model.md) for API and concurrency expectations.
