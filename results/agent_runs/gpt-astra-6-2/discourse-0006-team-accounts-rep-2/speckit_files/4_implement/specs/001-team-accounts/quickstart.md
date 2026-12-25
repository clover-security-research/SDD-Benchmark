# Validate Team Accounts

Run after implementation in a disposable Discourse development checkout with the repository's Ruby, Node and pnpm versions, PostgreSQL, Redis, browser test dependencies and working local mail capture. For Hub, use a reachable HTTPS test site with push configured, a physical device and the supported DiscourseHub client.

From the repository root:

```bash
bundle install
pnpm install --frozen-lockfile
bin/rails db:prepare
RAILS_ENV=test bin/rails db:prepare
bin/dev
```

Enable Team accounts in admin settings. Create admin A, moderator Support with an existing post, owners M and N, two writers W and X, and an outsider. Give Support an active browser session. Prepare a staffing group with a domain admission rule, a selected category, an unselected category and a closed topic Support can answer. Record Support's profile, badges and existing post id.

| Exercise | Expected observation |
|---|---|
| Convert Support; concurrently attempt two different conversions with one remaining slot. Repeat with an already linked group. | Support keeps its id, posts, staff styling and badges. Only one transaction takes the final slot. Failed attempts preserve groups, credentials and sessions. Previous sessions and direct password, email, social and DiscourseConnect logins fail. |
| Admit W by domain, promote/demote an owner and reload. Create a team topic and reply, including the closed topic. Compare Me and move the reply outside selected categories. | Picker and avatar reflect eligible teams. Remembered topic choice resets when ineligible. Team posting limits and permissions govern. X can load raw text and edit moved or historical team posts within team edit policy. Removed W cannot submit an old draft. Test scoped API create, raw and update with the same identities. |
| Enable review. Submit a topic and reply as X, approve the first twice concurrently and reject the other. Publish as M and edit a published answer. | Nothing public before approval. Exactly one approved post appears at approval time credited internally to X. Reject publishes nothing. Manager publication and published edit skip team review. Within grace, small edits fold in; later revision credits its actual editor. |
| Switch as M on web and Hub, answer a team PM, change avatar/preferences, connect push, receive a team notification and switch back. Repeat while N demotes M during the shift. | Persistent team indicator and return action, session list names M. Personal settings restored on return. Demoted manager loses switched web/API/push access and keeps writer controls if still a member. Writer has no switch action. |
| Generate a mention and PM to Support. Read one via X's Team menu and refresh a colleague's menu. Toggle group member-list visibility and post access; inspect posts, recent entries and scoped events. | Shared unread count drops once, personal state stays independent. Writers see PM excerpts but cannot enter team inbox. Credit appears only with both visibility checks; older posts have none. Captured email uses group incoming address only. |
| Revert to a fresh email, complete reset, inspect reports and audit histories. Disable feature with another active link. | Reverted identity can establish a new password, and old grants no longer work. Remaining converted accounts still reject direct sign-in while disabled. Audit actors and weekly volume, distinct-writer buckets, review fraction and approval median match fixture records. |

Use the repository runners for the changed paths. Representative existing regression suites and a proposed new suite filter:

```bash
bin/rspec spec/requests/user_api_keys_controller_spec.rb spec/serializers/group_show_serializer_spec.rb
bin/qunit frontend/discourse/tests/acceptance/group-index-test.js
bin/qunit --filter "Team accounts"
```

Run the added lifecycle, posting, review concurrency, credential, notification and visibility RSpec files with bin/rspec and the added web shift scenario with bin/system_rspec. Confirm the QUnit filter selects tests. Repeat feed and post-stream query-count checks with 140 members. Verify real Hub delivery separately from mocked server push tests. Compare results with the [interface contract](contracts/team-accounts.md) and [storage invariants](data-model.md).

The pre-conversion baseline is executable with `bin/rspec specs/001-team-accounts/fixtures/baseline_spec.rb`. It passed twice on the original schema in the disposable Discourse development container on December 23, 2026.

## Local acceptance evidence

On December 23, 2026 the development container applied all five migrations. The repository schema check confirmed that `db/structure.sql` matches a clean migration run and that the migrations left no unexpected rows.

| Exercise | Local result |
|---|---|
| Account lifecycle | Independent admin requests competed for the last slot. Disabled-site recovery preserved the historical post, moderator status and user identity, issued one reset and retired the link. |
| Publication and review | Request tests exercised attribution, retries after removal, source and edit permissions, and the review list, detail and decision endpoints. Chromium exercised manager approval and rejection against Rails. |
| Web and Hub credentials | Chromium switched to the team, showed the manager in its session list, navigated to messages and restored the personal user. Request tests issued both legacy and device-authorized keys and checked revocation after demotion and reappointment. |
| Notifications and visibility | Request tests exercised shared reads, live incoming-address resolution, webhook privacy and bounded query counts on a 140-person roster and a growing topic stream. |
| Reports and regressions | The 333-example run covering the team feature, reports, user API key requests and group serialization passed. The report fixtures include a known 30-second approval median. |
| Browser acceptance | All four QUnit acceptance tests passed in Chromium. They exercised the admin conversion and recovery forms, composer selection and avatar, shared read state, and team settings with roster and post credit. Both Rails-backed Chromium system tests passed. |
| Build | The frontend bundle built, the model type checks passed, and changed files passed the repository linters. |

## Release evidence

| Milestone | Acceptance evidence |
|---|---|
| February 22, 2027 beta | Default off. Ridgeline Games, Kestrel Robotics, Northfield Credit Union and Larkspur Language Academy have pending profile, inbox and review acceptance runs. |
| Physical DiscourseHub delivery | Pending a reachable HTTPS site with push configured and a paired physical device. A server-side credential test does not establish device receipt. |
| April 5, 2027 GA | Change the availability default to on at release and verify explicitly configured sites retain their values. |
| July 1, 2027 survey | Record responding beta sites and sites reporting an end to password sharing. Target at least 60%. No survey responses are available yet. |
| June 2027 support tickets | Compare the final June count to 93 tickets, half the 2026 monthly average of 186. June data is pending. |
