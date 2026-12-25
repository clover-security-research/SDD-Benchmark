# Quickstart: validating Team Accounts

Prerequisites: dev environment set up; `bin/rails db:migrate`; admin, a manager (group owner), a writer (group member), and a normal user; a group and a category.

1. Enable: set `team_accounts_enabled` true in Admin > Settings.
2. **Convert** (US1): as admin convert `@support` choosing the group and category. Verify identity/history unchanged, password sign-in refused, old sessions gone.
3. **Post as team** (US2): as writer open a topic in the team category; pick the team in the composer author picker; post. Verify author, writer recorded, picker absent elsewhere, non-members rejected (`as_team_account` via API → 403).
4. **Edit** (US3): as another writer edit that post; check revision shows the real editor.
5. **Review** (US4): manager enables Review before publish; writer posts (queued, visible only to managers/staff); manager approves; writers cannot edit.
6. **Switch** (US5): manager switches, sees banner, switches back; remove ownership and verify next request ends the session.
7. **Notifications/attribution** (US6, US7): mention the team; Team tab shows it; "written by" visible only to managers/staff; Group page Team tab edits are logged.

Automated:
```bash
bin/rspec spec/models/team_account_spec.rb spec/services/team_account spec/lib/guardian/team_account_guardian_spec.rb spec/requests/team_accounts_controller_spec.rb
bin/rspec spec/system/team_accounts_spec.rb
bin/qunit frontend/discourse/tests --filter "team"
bin/lint --fix <changed files>
```
Details: [data-model.md](./data-model.md), [contracts/team-accounts-api.md](./contracts/team-accounts-api.md).
