# Team Accounts Validation Quickstart

This guide defines the end-to-end validation expected after implementation. Run the listed specs from the repository root with the standard Discourse test environment configured. The focused test paths are proposed coverage locations and will be created during implementation.

## Prerequisites

- A working Discourse development/test environment with PostgreSQL, Redis, and required Ruby/JavaScript dependencies installed.
- The feature setting enabled and the account cap set high enough for the test data (or intentionally set low for limit validation).
- One administrator, one existing user to convert, one team group with an owner and a regular member, and at least two categories with different team-category eligibility.
- A configured group incoming email for email-routing checks; use the site notification email fallback in a separate scenario.

## Run Focused Validation

```bash
bin/rspec \
  spec/models/team_account_spec.rb \
  spec/services/team_accounts \
  spec/requests/admin/team_accounts_controller_spec.rb \
  spec/requests/team_accounts_controller_spec.rb \
  spec/requests/team_account_posting_spec.rb \
  spec/requests/team_account_attribution_spec.rb \
  spec/requests/team_account_webhooks_spec.rb \
  spec/system/team_accounts
```

Run focused frontend tests for the composer selector, switched-session notice, Team group area, and team notification UI with `bin/qunit` using their implementation test paths under `frontend/discourse/tests/`. Run `bin/lint --fix` for changed files after implementation; this plan does not execute tests or lint.

## Validation Scenarios

1. **Convert and revert an existing user**
   - Convert a user with posts, badges, profile fields, staff/group memberships, and multiple authentication methods.
   - Verify the user ID, username, public profile, memberships, badges, and posts remain unchanged; the selected group/categories are linked; password, email token, social/managed provider, and pre-existing session login paths are refused.
   - Revert the account and verify it remains passwordless, receives its recovery email, and can request a password reset.

2. **Check conversion boundaries**
   - Attempt conversion when disabled, at the site cap, with an already-linked group, and with an already-converted user.
   - Verify each request returns a useful error and leaves existing team configuration intact.

3. **Post and edit as a team**
   - As a writer and manager, submit topic/reply content in a configured category and attempt the same in an unconfigured category.
   - Verify published author, post count, notification recipient, permission checks, rate limits, and slow mode use the team identity; verify attribution records the acting person.
   - Edit a published team post, including after moving it outside a configured category; verify standard team edit limits apply and the revision records the acting editor.

4. **Review new writer content**
   - Enable review, submit a new topic and reply as a writer, then approve one and reject another as a manager.
   - Verify pending content is not public, approvers see the queue, approved content publishes under the team identity with original writer attribution, and rejected content stays unpublished.
   - Submit manager-created content and edit an already published team post; verify neither is queued.

5. **Verify role changes and switching**
   - Start a switch as a group owner and verify the team identity is active, the interface offers switch-back, and session history identifies the manager.
   - Change owner/member roles while the switched session is active; verify revoked capabilities fail on the next request. Switch back and verify personal session identity and ordinary session persistence.
   - Exercise the same session endpoints from a mobile client session.

6. **Verify shared notifications and group Team area**
   - Generate a team notification, inspect it from two current members, and mark it read from one; verify both see one shared read state and matching unread counts.
   - Verify notification email targets the group's incoming email, then remove it and verify fallback to `SiteSetting.notification_email`.
   - Inspect the Team area and recent posts as a manager, a member, a viewer allowed to see group members, and a viewer who cannot; verify group visibility rules control members, settings, recent posts, and attribution.

7. **Verify external attribution visibility**
   - Serialize a team post/edit for an authorized group-member viewer and a viewer without member visibility.
   - Verify attribution appears only for the authorized viewer in post JSON, group-page results, and webhook events; the public author remains the team in every case.

## Expected Outcome

All scenarios pass with no direct login path for the team identity, no cross-team or removed-member authorization, no public visibility of pending writer content, and no attribution leakage through web, mobile API, group-page, or webhook responses.
