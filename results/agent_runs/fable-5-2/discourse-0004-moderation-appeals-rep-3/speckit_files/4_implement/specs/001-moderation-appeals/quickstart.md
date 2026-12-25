# Quickstart: validating Moderation Appeals

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

How to prove the feature works end to end once it is implemented. Endpoint and
payload details are in [contracts/http-api.md](./contracts/http-api.md);
entities are in [data-model.md](./data-model.md).

## Prerequisites

- A development checkout with dependencies installed (`bundle install`,
  `pnpm install`) and PostgreSQL and Redis running.
- Migrated databases: `bin/rake db:migrate` and
  `RAILS_ENV=test bin/rake db:migrate`.
- A mail catcher for development mail (for example MailHog on the port the
  development config expects).

## Setup

1. Start the site: `bin/ember-cli -u` (or `bin/rails s` and `bin/ember-cli`).
2. As an admin, in site settings:
   - add at least one entry to `dsa_community_rules`
   - turn on `dsa_reporting_enabled`
   - turn on `dsa_appeals_enabled`
   - optionally turn on `enable_category_group_moderation` and give a category
     a moderation group
3. Create: two moderators (A takes decisions, B reviews), one ordinary member,
   and a second mailbox for a reporter and a representative.

Expected: enabling `dsa_appeals_enabled` with `dsa_reporting_enabled` off is
refused; setting `dsa_appeal_window_days` to 90 is refused.

## Scenario 1: member appeals a hidden post (User Stories 1, 3, 7)

1. As the member, post. As another member, flag it. As moderator A, agree and
   hide from the review queue, choosing a community rule.
2. Read the member's "post hidden" message.
   - Expected: a reference `DSA-<year>-<6 digits>`, a deadline 180 days out,
     an "Appeal this decision" link, a representative code, and no appeal-email
     line.
3. As the member open `/appeals/mine`, open the case, submit 49 characters.
   - Expected: refused, stating 50–20,000 characters.
4. Submit a valid explanation.
   - Expected: status open; the submission appears in the conversation.
5. As moderator A open `/review/appeals`.
   - Expected: the case is not listed; `/review/appeals/<reference>` is not
     found.
6. As moderator B open the case, reply, then Overturn with a reason.
   - Expected: the post is visible again; the case shows the outcome and
     "Outcome applied"; the member has a notification; nothing the member
     received names moderator A or B.
7. As B, try to decide again.
   - Expected: refused; the first outcome stands.

## Scenario 2: suspended member in appeal mode (User Story 2)

1. As moderator A, agree and suspend the member from a flag.
2. Sign in as the member with their usual method.
   - Expected: signed in, landing on My appeals in the appeals layout.
3. Visit `/latest`, a topic address and `/u/<username>/preferences`.
   - Expected: each redirects to My appeals.
4. With the same browser session, send direct requests (browser console or
   `curl` with the session cookie): `GET /latest.json`, `GET /t/<id>.json`,
   `GET /search.json?q=a`, `GET /notifications.json`, `GET /drafts.json`,
   `POST /posts.json`, `PUT /u/<username>.json`, `POST /uploads.json`,
   `POST /user-api-key`, and a message bus poll.
   - Expected: every one is refused.
5. File the appeal with an uploaded file and a mention of another member.
   - Expected: filed; the mentioned member gets nothing; the case appears
     nowhere else on the site.
6. As moderator B, Overturn.
   - Expected: on the member's next page load they have normal access without
     signing in again and a "Your appeal was successful" notification.
7. Repeat with a member who has no appealable decision.
   - Expected: sign-in is refused exactly as before the feature.

## Scenario 3: reporter without an account (User Stories 4, 6)

1. Signed out, submit a notice about a post from the reporter mailbox.
2. As a notice-handling group member open the notice message and choose
   **Close notice → No action**.
   - Expected: the reporter receives an outcome email with a case reference,
     deadline, link and representative code.
3. Open the link signed out; enter a different email address.
   - Expected: the same neutral confirmation as for the right address; no mail
     is sent.
4. Enter the reporter address and the emailed code; file an appeal.
   - Expected: the Decision panel shows the decision and the reported link;
     the case is in the reviewers' Appeals tab.
5. From the second mailbox, on `/appeals`, enter the reference, the
   representative code and that mailbox's address; verify; post.
   - Expected: joined as representative; the reporter sees the join and the
     post; removing the representative ends their access at once.
6. On `/appeals`, enter a reference taken from `/appeals/register` with any
   address and no code.
   - Expected: no access and no information beyond the register.
7. As a reviewer, Overturn.
   - Expected: the reported post is in the review queue with the appeal
     reference attached; the person who chose "No action" cannot act on it;
     the reporter is emailed.

## Scenario 4: sides stay separate

1. Take a decision on a post that was also reported by notice; close the
   notice with **Action taken**, linking the decision.
2. File as the member, then add a submission as the reporter.
   - Expected: each sees only their own submissions and replies addressed to
     them or to all sides; the reviewer sees both, labelled by side; the JSON
     each party receives contains no identifier of the other side or of any
     staff member.

## Scenario 5: evidence (User Story 5)

File an appeal with: a link to a post the appellant can see, a link to a post
in a category they cannot see, an upload, and an external link.

- Expected: a full card for the first; "forum link attached" and nothing else
  for the second; a download for the upload; a link preview for the last.
- Edit and delete the first post, then open the case as the reviewer.
  Expected: the card is unchanged.
- Request the evidence file address signed out. Expected: not found.
- Submit 11 items. Expected: refused, stating the limit of 10.

## Scenario 6: outcomes only undo their own decision (User Story 7)

1. Silence a member from the queue (decision A), let it expire or lift it,
   silence them again (decision B). Appeal A and Overturn.
   - Expected: A is recorded as overturned; the member is still silenced; the
     case says nothing was changed and why.
2. Modify a suspension with an end date later than the current one.
   - Expected: refused.
3. As a category moderator, request the reviewer endpoints for a suspension
   case.
   - Expected: not found; nothing changes.

## Scenario 7: register and export (User Story 9)

- Signed out, open `/appeals/register`; filter by year and outcome.
- As admin, download the export and compare.
  - Expected: identical rows; no username, email, content, link, category
    name or staff identity in either.
- Turn `dsa_appeals_public_register` off. Expected: the register is not found;
  the export still works.

## Automated checks

```bash
# Backend
bin/rspec spec/models/dsa spec/services/dsa spec/lib/dsa
bin/rspec spec/requests/dsa
bin/rspec spec/lib/auth/default_current_user_provider_spec.rb \
          spec/requests/session_controller_spec.rb \
          spec/requests/omniauth_callbacks_controller_spec.rb
bin/rspec spec/integrity/appeal_mode_allowlist_spec.rb
bin/rspec spec/system/dsa_appeals

# Frontend
bin/qunit --filter "appeals"

# Lint (once, before handing off)
bin/lint --fix --recent

# Schema
bin/rake db:dump_structure && bin/rake db:check_structure_dump
bin/rake annotate:clean
```

The suites that must exist and pass before the feature is considered safe to
enable are listed under "Security verification" in [plan.md](./plan.md).
