# Quickstart: validating Moderation Appeals

**Feature**: `001-moderation-appeals` | **Plan**: [plan.md](./plan.md)

How to prove the feature works end to end once it is implemented. Details of payloads and rules are
in [contracts/http-api.md](./contracts/http-api.md),
[contracts/access-and-disclosure.md](./contracts/access-and-disclosure.md) and
[data-model.md](./data-model.md).

## Prerequisites

- A working Discourse development environment for this checkout (database migrated, `pnpm install`
  and `bundle install` done).
- Local mail capture (MailHog or the `/rails/mailers`-style dev mail viewer the environment uses).
- Accounts: one admin, two moderators (`mod_a`, `mod_b`), one category team member (`cat_mod`) in a
  group that moderates a category `Team`, and two members (`alice`, `bob`).

## Setup

```bash
bin/rails db:migrate
bin/rails runner '
  SiteSetting.dsa_reporting_enabled = true
  SiteSetting.dsa_community_rules = [{ ground: "Be civil", explanation: "No personal attacks" }].to_json
  SiteSetting.dsa_appeals_enabled = true
  SiteSetting.enable_category_group_moderation = true
'
```

Expected: enabling `dsa_appeals_enabled` while `dsa_reporting_enabled` is off is refused with a
validation message.

## Automated checks

```bash
bin/rspec spec/models/dsa spec/services/dsa spec/requests/dsa spec/jobs/dsa \
          spec/lib/guardian/dsa_appeal_guardian_spec.rb spec/lib/dsa
bin/rspec spec/system/dsa_appeals
bin/qunit --filter "dsa-appeals"
bin/lint --fix --recent
```

Expected: all green. The request specs under `spec/requests/dsa/appeals/` include the isolation
suites named below.

## Scenario 1 — Member appeals, reviewer overturns (US1, US2)

1. As `mod_a`, flag-review a post by `alice` in the review queue and choose "hide", classifying it.
2. **Expect**: `alice`'s message contains `DSA-<year>-000001`, a last day to appeal about 180 days
   out, an "Appeal this decision" link and an invitation code; no "contact <email>" line.
3. As `alice`, open **My appeals**. **Expect**: one decision, status "can appeal".
4. Submit an explanation of 49 characters. **Expect**: refused with the allowed length.
5. Submit a valid explanation. **Expect**: status "open".
6. As `mod_a` (the decision-maker), open `/review/appeals`. **Expect**: the case is not listed, and
   posting a decision for its reference returns `403`.
7. As `mod_b`, open the case, reply once, then **Overturn** without a reason. **Expect**: refused.
8. Overturn with a reason. **Expect**: within a minute the post is visible, the case shows "Outcome
   applied", `alice` has a notification signed "<site> moderation team", and the staff action log
   has one "appeal decided" and one "outcome applied" entry.
9. As `alice`, download the case file. **Expect**: no username of `mod_a`, `mod_b` or any flagger
   anywhere in it.
10. Submit the decision again as the admin. **Expect**: `409`, nothing applied twice.

## Scenario 2 — Appeal mode (US3)

1. As `mod_a`, suspend `bob` from a flagged post for 30 days.
2. In a fresh browser, sign in as `bob`. **Expect**: landing on My appeals in the stripped-down
   layout, not the suspension error.
3. Navigate to `/latest`, `/u/bob/preferences`, `/admin`. **Expect**: sent back to My appeals.
4. With the same browser cookies, send direct requests: `POST /posts`, `GET /notifications.json`,
   `PUT /u/bob.json`, `POST /uploads.json`, `GET /session/current.json`, and a request with a user
   API key for `bob`. **Expect**: each behaves exactly as for a signed-out visitor or is refused.
5. File an appeal with one uploaded file. **Expect**: accepted; the file downloads for `bob` and
   returns `404` in a signed-out browser.
6. As `mod_b`, modify the suspension to end tomorrow. **Expect**: a date later than the original is
   refused; an earlier one is applied.
7. As `mod_b`, in a second run, overturn instead. Reload as `bob`. **Expect**: a normal signed-in
   session.
8. Suspend a member who has no decision in the window (for example from the admin user page, which
   records no statement). **Expect**: sign-in refused with today's message.

## Scenario 3 — Notice submitter and representative (US4, US5)

1. Signed out, submit a notice about one of `alice`'s posts from `reporter@example.com`.
2. As a notice group member, open the notice message and close it with **No action**.
   **Expect**: an outcome email to the reporter with a new reference, link and invitation code.
3. In a fresh browser open the link, enter `reporter@example.com`, read the code from the mail
   viewer, enter it. **Expect**: the case opens as notice submitter.
4. Request access for the same reference with `stranger@example.com`, and for
   `DSA-<year>-999999`. **Expect**: identical responses to step 3's request; no email sent; entering
   any code fails with the same message.
5. In the reporter's browser, request another case's reference. **Expect**: not found.
6. File the appeal. As `mod_b`, overturn. **Expect**: the post is back in the review queue with a
   note linking the case, and the reporter gets an outcome email.
7. In a third browser, use the reference, the invitation code and `rep@example.com`.
   **Expect**: joined as representative; the reporter is told; the reviewer page marks the
   representative's posts as such.
8. As the reporter, remove the representative. **Expect**: the representative's next request is
   treated as no access.

## Scenario 4 — Evidence cards (US6)

1. As `alice`, on an open case add: a file, a link to another website, a link to a public post, and
   a link to a post in a category `alice` cannot read.
2. **Expect**: file, link preview, a card with the public post's author, date, category and text,
   and "a link to unavailable content was submitted" for the fourth.
3. Edit, then delete, the public post. **Expect**: the card is unchanged for `alice` and the
   reviewer.
4. As `cat_mod` (who cannot read the restricted category) open the case. **Expect**: the fourth item
   shows no content and offers "ask for a second look". As the admin: content shown.
5. Add items until 10 exist; add one more. **Expect**: refused with an explanation.

## Scenario 5 — Routing and independence

1. Hide a post in category `Team` as `cat_mod`; appeal as its author.
   **Expect**: with only `cat_mod` on the team, the case is routed to the appeals group.
2. Add a second member to the team and file another appeal on a new decision.
   **Expect**: routed to the category team; the second member can decide; `cat_mod` cannot.
3. Suspend a member from a post in `Team` and appeal. **Expect**: routed to the appeals group, not
   visible to the category team.
4. Remove the second member from the team group. **Expect**: their next request for the case is
   `403`.

## Scenario 6 — Two decisions, one restriction

1. Silence `alice` for a day from the review queue (decision A); let it expire (or travel time in a
   spec); silence her again (decision B).
2. Appeal A and overturn it. **Expect**: `alice` is still silenced; the case reads "nothing to
   apply: the restriction now in place comes from a different decision"; the notification says the
   same.

## Scenario 7 — Register and export (US7)

1. Signed out, open `/appeals/register`. **Expect**: one row per decision with seven fields; no
   usernames, addresses, content or links.
2. Filter by year and by outcome. **Expect**: only matching rows.
3. Turn `dsa_appeals_register_enabled` off. **Expect**: not found.
4. As the admin, export from the admin page. **Expect**: a CSV with the same rows and columns. As
   `mod_b`. **Expect**: refused.
5. Open the admin dashboard. **Expect**: appeals filed, share overturned and median days to
   decision, by decision type.

## Isolation suites that must exist (SC-007 to SC-010)

| Suite | Asserts |
|---|---|
| Party payload scan | For every party endpoint, email, notification, live update and the case file: the serialized output contains none of the fixture's flagger, decision-maker, assignee or reviewer usernames, ids or addresses, nor another party's |
| Decision-maker lockout | Every reviewer endpoint refuses the decision-maker as moderator, as admin and as category team member |
| Appeal-mode surface | A table of representative endpoints across core (posting, messaging, uploads, profile, invites, flags, admin, user API, MessageBus) answers as for a signed-out visitor when only an appeal-mode cookie is presented; and `log_on_user` never creates an auth token for a suspended user on any sign-in path |
| Reference-only access | Every party endpoint returns the same not-found for a real reference without a grant, a real reference with a grant for another case, and a non-existent reference |
| Evidence disclosure | For each kind of non-visible post, capture stores no party-visible detail and the party payload is byte-identical across kinds |
