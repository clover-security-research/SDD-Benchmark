# Quickstart: Validating Team Accounts

Prerequisites: `bin/rails db:migrate`, dev server (`bin/ember-cli` + Rails) and, in the admin UI, `team_accounts_enabled` on. Seed: admin, moderator `@Support` with posts/badges, users `alice` (manager), `bob` (writer), `carol` (non-member), category "Help" and a closed announcements topic.

## Automated

```bash
bin/rspec spec/models/team_account_spec.rb spec/services/team_account spec/lib/guardian/team_guardian_spec.rb \
          spec/requests/team_accounts_controller_spec.rb spec/requests/admin/team_accounts_controller_spec.rb
bin/rspec spec/system/team_accounts_spec.rb
bin/qunit frontend/discourse/tests --filter "team"
bin/lint --fix <changed files>
```

## Manual scenarios (map to spec)

1. **Convert (US1)**: Admin → @Support → *Convert to team account*; choose group `support-team`, category Help; confirm the count/acknowledgement. Expect preserved attributes; password/2FA/API keys/sessions gone; password login, email login link, SSO attempts rejected (SC-002); revert yields passwordless normal account.
2. **Post as team (US2)**: As `bob` reply in a Help topic → picker *Me*/*@Support*, default *Me*; pick team → post authored by @Support, count and notifications from team; `carol` posting with `as_team_user_id` → 403; PM/other category → 403; silence `bob` → refused.
3. **Review (US3)**: Turn on review as `alice`; `bob` posts/edits → held, not public; `bob` cannot decide; `alice` approves → published as team with writer recorded; reject → nothing. Remove `bob`; item still reviewable.
4. **Edit (US4)**: `bob` edits `alice`'s team post → text updated; history shows real editors to `alice`/staff only, "team" to others; PM team post → refused.
5. **Switch (US5)**: `alice` user menu → *Switch to @Support*; banner shown; reply to a team PM; try to change password/email/add 2FA → refused; switch back without credentials; remove `alice` ownership → next request ends session.
6. **Staffing (US6)**: Add `carol` to group → she can post as team immediately; remove → refused on very next request in an open composer; attempt `public_admission` → refused; delete group/account → refused.
7. **Attribution (US7)**: `alice` sees "written by @bob" and Team tab; `carol`/anonymous/`bob` (non-manager) see no writer in page JSON, history, emails, feeds, webhooks (unless hook opted in).
8. **Notifications (US8)**: Mention @Support → Team tab and badge for writers/managers; mark read → read for all; PM notification hidden from `bob`; `carol` gets nothing; email goes to group incoming address.
9. **Setting off**: disable `team_accounts_enabled` → UI gone, acts-as/switch refused, credentials still locked.

Details: [data-model.md](./data-model.md), [contracts/http-api.md](./contracts/http-api.md).

## Walkthrough notes (implementation)

The environment used for implementation had no Ruby, PostgreSQL, Redis or `node_modules`, so scenarios could not be run end to end and no spec, lint or build was executed. Recorded deviations from the plan:

- `StaffActionLogger` lives in `app/services/staff_action_logger.rb` (not `lib/`).
- `db/structure.sql` was edited by hand to match the four migrations; regenerate it with `bin/rails db:migrate` and review the diff.
- The conversion modal is in `frontend/discourse/admin/components/modal/` (admin code), not `app/components/modal/`.
- `TeamAccount::Switch` takes a `session_provider:` dependency (the controller passes `current_user_provider`), because switching mutates the auth token.
- Held edits and new posts are enqueued from `PostsController` through `ReviewableTeamPost.enqueue_edit!` / `.hold_new_post`, not from inside `PostRevisor` / `PostCreator`.
- Edit approval records an attribution of kind `edit`; only approved new posts use kind `approved`.
- The switched session's `team_user_id` is re-validated in `UserAuthToken#user` on each request; `Jobs::EndTeamSwitchedSessions` cleans up tokens and tagged user API keys.
