# Team Accounts Validation Guide

Run these checks in a configured Discourse development checkout with the test database migrated.

## Focused automated checks

```bash
bin/rake db:migrate
bin/rspec spec/models/team_account_spec.rb \
  spec/models/team_post_attribution_spec.rb \
  spec/services/team_accounts/authoring_spec.rb
bin/rspec spec/serializers/post_serializer_spec.rb \
  spec/serializers/post_revision_serializer_spec.rb
pnpm lint:types
```

The focused feature specs cover live group role changes, current membership and configured-category author resolution, creation/edit attribution, and append-only event behavior. Serializer specs cover the existing post and revision response paths that now conditionally include writer identity.

## End-to-end scenarios

Prepare an admin, group owner, group member, unrelated user, one group, and two categories. Enable `enable_team_accounts` and configure one category for the linked team.

1. Convert an existing account through **Admin → Configure → Team accounts**. Confirm its profile, badges, staff status, memberships, and existing posts remain; verify the account cannot sign in directly. Revert it and verify the old password and external credentials are not restored.
2. As a group member, open a new-topic composer and a reply composer in the configured category. Select the team, submit, and reopen the reply composer to confirm the team choice is remembered for that topic. Confirm unrelated members and unconfigured categories do not offer the team.
3. As a writer and as a manager, create and edit team posts. Confirm the team is the public author, each accepted edit has an internal revision attribution, ordinary team-account edit limits apply, and a moved post remains editable.
4. Enable review. Confirm writer topics and replies queue, manager submissions publish directly, and managers and staff can approve or reject pending team posts. Confirm approval publishes as the team and records the original writer.
5. Switch into the team as a group owner, use a team account capability, then return to the personal account. Confirm a writer cannot switch and a demoted owner loses manager-only access on their next request.
6. As a current group member, view and mark the team's notifications read. Confirm the unread count is shared with other current members. Configure an incoming email and confirm team notification email goes there; clear it and confirm no email is sent to the team's no-reply address or a member's personal address.
7. View the Team page and team posts as someone who can see group members and as an unrelated viewer. Confirm roster, categories, review setting, and writer attribution are present only for eligible viewers.
8. Exercise `POST /posts` and MCP topic/reply/edit writes with a current writer and a forged or removed team membership. Confirm authorized writes use the team account and unauthorized requests fail.

## Build and lint

```bash
bin/lint --fix --recent
pnpm lint:types
```

The Ruby runtime and migration generator are required to apply the database changes and run the RSpec commands. The migration files are the three timestamped migrations under `db/migrate/`.
