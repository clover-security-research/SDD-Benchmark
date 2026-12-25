# Quickstart: Validating Team Accounts

Run from the repository root. Details: [data-model.md](./data-model.md), [contracts/team-accounts-api.md](./contracts/team-accounts-api.md).

## Prerequisites
- A dev DB set up (`bin/rails db:migrate`, plus `LOAD_PLUGINS=1` for test DB as usual).
- Site setting `team_accounts_enabled` on.
- Fixtures: an admin, a non-admin `support` account with posts and badges, a group `support-team` with a writer, a manager (owner) and a non-member, and a category set as the team category.

## Automated validation
```bash
bin/rspec spec/models/team_account_spec.rb spec/services/team_account \
          spec/lib/guardian/team_account_guardian_spec.rb spec/requests/team_accounts_controller_spec.rb
bin/rspec spec/system/team_accounts   # post-as, edit, switch, review, notifications, team tab
bin/qunit frontend/discourse/tests --filter "/team/i"
bin/lint --fix <changed files>
```

## Manual scenarios (map to spec stories)
1. **US1 Convert**: As admin, convert `support` choosing `support-team` and the team category. Expect identity, badges and trust level preserved. Password, email-link, social and SSO sign-in are refused, old sessions are ended, and the email is the group's incoming email or the placeholder. A second conversion, an admin account and exceeding the max are refused with reasons.
2. **US2 Post as team**: As the writer in a team category topic, the picker offers Me and Team, and posting shows the team as author and increments the team's post count. A topic outside team categories shows no picker. A non-member's API call gets 403. A suspended writer is refused.
3. **US3 Edit**: The writer edits a team post written by someone else; raw text loads, and the revision shows the real editor to managers only. A non-team post is refused.
4. **US4 Switch**: As manager, "Switch to @Team", banner shown, read a team PM, change the avatar, switch back. The team's Sessions list shows the manager via Switch. Remove the manager from the group, and the switched session ends within 1 minute.
5. **US5 Review**: With review on, a writer's reply and edit are held and invisible to the community. A manager approves, and it publishes as the team at that time. A reject never publishes. A manager's own post publishes directly. Repeat through an API key.
6. **US6 Notifications**: Mention the team. The Team tab shows it to members, writers do not see PM notifications, and the badge is combined.
7. **US7 Team page**: Add and remove a member, and the capabilities follow on the next request. "Written by" is visible only to managers and staff. Category and review changes are saved and appear in the staff action log.

## Expected outcome
All specs pass, every item in SC-001..SC-009 that is testable in-product is demonstrated, and the staff action log shows convert, revert, review change and switch entries.
