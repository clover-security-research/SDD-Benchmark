# Team Accounts Validation Guide

This guide is for validating the completed implementation in a normal Discourse development checkout. It describes expected test coverage and end-to-end outcomes; it does not create implementation code or invoke tests during planning.

## Prerequisites

- Complete the repository development setup and prepare the test database.
- Enable the team-account site setting for the test site. Use a low team maximum in the relevant setting specs to exercise the limit.
- Have test users for a site admin, group owner/manager, group member/writer, and unrelated community member; prepare one linked group, one unlinked group, and two categories.
- For notification-email scenarios, configure a group's incoming email address and use the repository's email test delivery capture.

## Server and Database Validation

Run the focused service, model, and request specs added for the feature:

```bash
bin/rspec spec/services/team_account_conversion_spec.rb \
  spec/models/team_account_spec.rb \
  spec/requests/admin/team_accounts_controller_spec.rb
```

Expected outcomes:

- Conversion preserves the existing user identity, history, roles, and group memberships; replaces/removes authentication credentials; revokes sessions; and records staff history.
- Feature-disabled conversion, duplicate account/group linking, and the configured team maximum fail without partial changes. Concurrent conversion cannot exceed the maximum.
- Password, email-link, social, SSO, passkey, and existing-session access are denied for a converted account, including when team features are disabled. Reversion leaves the account without its former credentials.
- Member/owner role changes are reflected on the next request. Category, review, and membership authorization is checked server-side.

Run focused posting, review, attribution, notification, and session request/service specs:

```bash
bin/rspec spec/requests/posts_controller_spec.rb \
  spec/models/reviewable_queued_post_spec.rb \
  spec/requests/notifications_controller_spec.rb \
  spec/requests/team_account_sessions_controller_spec.rb
```

Expected outcomes:

- Writer and manager posts are publicly authored by the team and use team permissions, rate limits, counts, notifications, and slow-mode eligibility. Invalid or forged team IDs do not change the author.
- Writers' new posts enter the existing queue only when review is enabled; managers publish directly. Approval publishes as the team at approval time, rejection does not publish, and edits never enter review.
- Initial writer and every editor are retained in attribution. Viewers who cannot see group members do not receive writer identity through post serializers, revision history, event payloads, or MCP output.
- Current writers/managers see and can mark the team's notifications read; unrelated or removed members cannot read or mark them. Shared read state and unread count update for all current team members. Outbound team mail targets only the group incoming address.
- Only current managers switch; the manager can return; the team's session history identifies the manager; normal expiry and remember-me behavior remain in effect.

## Web and Composer Validation

Run the feature system spec and focused QUnit files added for the composer, notifications, Team page, and account switch:

```bash
bin/rspec spec/system/team_accounts_spec.rb
bin/qunit frontend/discourse/tests/integration/components/composer-container-test.gjs
bin/qunit frontend/discourse/tests/integration/components/team-account-test.gjs
```

Expected outcomes:

1. As admin, convert an existing account, select categories, and verify its profile, badges, staff presentation, group memberships, and post history remain intact.
2. As a writer, open a composer in a configured category, choose the team, submit a reply, reopen that topic's composer, and confirm the last author choice is restored. Verify the team identity is absent for an unrelated user and outside configured categories.
3. Move the team post outside its configured categories and verify a writer can still edit it within ordinary edit rules.
4. Enable review, submit as writer, approve and reject queued items as manager/staff, submit a manager-authored post, and edit a published post. Verify only new writer posts wait for review.
5. View the post and Team page as someone who can see group members and as someone who cannot. Verify writer attribution and roster visibility follow group member-list permissions.
6. Switch to the team as manager, change a team preference, review its notifications, then return to the personal account. Verify writers cannot switch and the team account's notification read state is shared.

## Shared API and Integration Validation

Use request specs to exercise the contracts in [team-accounts-api.md](contracts/team-accounts-api.md) as admin, manager, writer, unrelated user, and authenticated integration client. Include a web/mobile-compatible session round trip and the MCP post-write path. Assert both positive and denied responses; in particular, verify that forged team IDs, stale roles, and inaccessible writer-attribution fields are rejected or omitted at the server boundary.

## Full Focused Regression

After the focused checks pass, run the aggregate feature specs:

```bash
bin/rspec spec/models/team_account_spec.rb spec/services/team_account_conversion_spec.rb spec/requests/admin/team_accounts_controller_spec.rb spec/requests/team_account_sessions_controller_spec.rb spec/system/team_accounts_spec.rb
bin/qunit --filter "/team account|team-account/i"
```

Expected result: all feature specs pass, no unrelated post/group/notification behavior regresses, and tests cover each acceptance scenario in [spec.md](spec.md). The implementation phase should adjust the example paths to the final spec organization if it follows existing neighboring files instead.
