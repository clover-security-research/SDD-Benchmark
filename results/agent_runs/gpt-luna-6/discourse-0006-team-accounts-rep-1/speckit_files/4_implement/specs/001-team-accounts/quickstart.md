# Team Accounts Quickstart Validation

This guide describes end-to-end checks for the planned implementation. The DiscourseHub client is maintained separately; validate its compatibility by exercising the same server JSON contracts described in [team-accounts-api.md](contracts/team-accounts-api.md).

## Prerequisites

- A local Discourse checkout with database, Redis, and assets configured using the repository's normal development setup.
- One staff user, one ordinary member, and one existing group with the member assigned as a writer and another user assigned as an owner/manager.
- Two categories available to the team and a second category outside the configured team authoring categories.
- Existing test fixtures or seeded data for password, external sign-in, session, notifications, and category-review behavior.

## Validation flow

1. Enable Team Accounts and set the site maximum. Convert a seeded existing user to a team account through the staff operation in the API contract.
   - Confirm the same user ID, username, avatar, badges, trust level, memberships, staff status, and post history remain.
   - Confirm the former password, sign-in link, external provider/SSO path, direct API credential, and active sessions no longer authenticate as that user.
   - Attempt a duplicate group association and a conversion over the site maximum; both should return a validation error and leave both accounts unchanged.
2. Sign in as a group writer and create a topic and reply using `team_account_id` in a configured category.
   - Confirm public author, post count, notifications, rate limits, and permissions belong to the team account.
   - Confirm the author picker is absent outside configured categories, for nonmembers, and when the feature is disabled.
   - Remove/demote the writer and retry with a fresh request; the operation must be denied immediately.
3. Enable review-before-publish. Submit new content as a writer, as a manager, and edit an already-published team post.
   - Confirm only the writer's new content enters the reviewable queue; manager posts and edits publish immediately.
   - Approve and reject queued submissions, then disable review while another submission is pending and confirm the pending item remains queued.
4. Switch as a group owner into the team account and back.
   - Confirm a persistent active-account indicator, working return action, and session history naming the initiating manager.
   - Confirm a writer cannot switch and a revoked/demoted manager cannot continue team-only access.
5. Create team notifications and inspect them as two current team members.
   - Confirm both see the same notifications and unread count; reading as one marks the team notification read for the other.
   - With a group incoming email configured, confirm team email is addressed there. With it unset, confirm no individual writer receives team notification email.
6. Inspect a team post and its revision history as (a) an authorized group-member-list viewer and (b) a viewer without member-list access.
   - The authorized viewer sees the contributor/editor; the other viewer sees only the team identity.
   - Confirm the group's Team area shows members/roles, categories, review status, and recent team posts subject to group visibility.
7. Revert the team account as staff.
   - Confirm history and public identity remain, association and team-only access are removed, and the account remains passwordless until staff assign a new email and initiate password reset.

## Automated validation commands

After implementation adds the corresponding specs, run the focused suites (adjust filenames to the final spec placement):

```bash
bin/rspec spec/requests/team_accounts_spec.rb
bin/rspec spec/requests/posts_controller_spec.rb spec/requests/notifications_controller_spec.rb
bin/qunit frontend/discourse/tests/acceptance/team-account-test.js
bin/lint --fix <changed-files>
```

Expected outcomes are successful conversion/reversion, current-role authorization across HTML and JSON paths, correct published author and private contributor fields, review queue behavior, typed session switching, shared notification read state, and no regression to existing group/post/notification contracts.
