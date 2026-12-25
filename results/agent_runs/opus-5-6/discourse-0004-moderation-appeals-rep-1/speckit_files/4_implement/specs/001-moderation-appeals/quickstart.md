# Quickstart: Validating Moderation Appeals

Use this to prove the feature works end to end. Details are in [data-model.md](./data-model.md) and [contracts/](./contracts/).

## Setup

You need a working Discourse development environment (Ruby, PostgreSQL, Redis, Node 22.22 or later) and MailHog or similar for emails.

```bash
bundle install && pnpm install
bin/rails db:migrate
bin/rails s            # with bin/ember-cli running, or bin/ember-cli -u
```

In the admin settings:

1. Add at least one entry to `dsa_community_rules`.
2. Enable `dsa_reporting_enabled`, then `dsa_appeals_enabled`.
3. Set `dsa_moderation_appeal_email` to check that the fallback line disappears.

Create: admins `admin1` and `admin2`, moderators `mod1` and `mod2`, members `author` and `reporter`, and a category with its own moderation group.

## Automated checks

```bash
bin/rspec spec/models/dsa spec/lib/dsa spec/services/dsa spec/jobs spec/mailers/dsa_appeal_mailer_spec.rb
bin/rspec spec/requests/dsa_appeals_controller_spec.rb spec/requests/dsa_appeal_reviews_controller_spec.rb
bin/rspec spec/requests/dsa_appeal_mode_spec.rb spec/requests/session_controller_spec.rb
bin/rspec spec/models/reviewable_spec.rb spec/services/user_silencer_spec.rb spec/services/user_suspender_spec.rb spec/lib/post_destroyer_spec.rb
LOAD_PLUGINS=1 bin/rspec plugins/chat/spec/models/chat/reviewable_chat_message_spec.rb
bin/rspec spec/system/dsa_appeals
bin/qunit --filter "DsaAppeals"
bin/lint --recent
```

Expected: all pass, including existing DSA specs with appeals off.

## Scenarios

### 1. Appeal and overturn a hidden post (Stories 1 and 2)

1. As `reporter`, flag a post by `author`. As `mod1`, choose **Hide post**.
2. As `author`, open the message. It has a reference, deadline, code and link, and no fallback email line.
3. Follow the link and submit 49 characters: rejected, text kept. Submit 50 or more: accepted.
4. As `mod1`, open `/review/appeals`: the case is missing, and its address returns 404. Repeat with `mod1` as admin: the same.
5. As `mod2`, reply, then **Overturn** with a reason.
6. Expected: the post is visible within a minute; the case shows "Outcome applied"; `author` is notified; the staff log names `mod2`; no response to `author` contains `mod1`, `mod2` or `reporter`.

### 2. Decision without its own message (R5)

Let flags hide a post automatically, then choose **Keep post hidden**. Within about 5 minutes `author` gets the generic decision message with a link.

### 3. Appeal mode (Story 3)

1. Suspend `author` from the review queue and sign in as them: they land on My appeals.
2. With that session cookie:

   ```bash
   curl -s -o /dev/null -w '%{http_code}\n' -b "$COOKIES" -H 'Accept: application/json' "$BASE/latest.json"   # 403
   curl -s -o /dev/null -w '%{http_code} %{redirect_url}\n' -b "$COOKIES" "$BASE/latest"                       # 302 /my/appeals
   curl -s -o /dev/null -w '%{http_code}\n' -b "$COOKIES" -X POST "$BASE/message-bus/test/poll"                # 403
   ```

3. Appeal, then overturn as `mod2`. Reload as `author`: normal access, no new sign-in.
4. Repeat with a suspended moderator: no staff access.
5. Suspend someone whose windows have all closed: today's suspended message.

### 4. Only this decision's effect (FR-058)

1. Suspend under decision A, let it expire or unsuspend, then suspend under decision B. Overturn A: B stays in force and the case says nothing needed changing.
2. Modify a silence: a later or past date is refused. An earlier date is applied without a message or a new decision.

### 5. Reporter without an account (Story 4)

1. Signed out, submit a notice about a public post. As staff, use **No action** in the notice message, then **Send now**.
2. From the email, open the link in a private window and verify by code. Appeal, then overturn as another moderator.
3. Expected: the post is in the review queue with a link to the appeal. `author` was told nothing.
4. Request another case with the same code: refused.

### 6. Representative (Story 5)

1. Open the forwarded link in a private window and join with a different email. The member is notified and sees the name and email.
2. Try with the reference alone, a wrong code and an unknown reference: three identical responses.
3. Remove the representative: their next request returns 404 and the old code fails.

### 7. Evidence (Story 6)

Attach links to a public post, a deleted post, a private message, a restricted post and a missing post. As the party, the last four must be identical in the JSON apart from ids and `url`. As the reviewer, text appears only where permitted. Open a file's address signed out: 404.

### 8. Case file and register (Stories 7 and 8)

1. Download the case file from both sides. Open it offline: no scripts, no staff names, nothing from the other side.
2. Open `/appeals/register` signed out and compare a year with the admin CSV: same rows. As a moderator the CSV is refused.

### 9. Switching off

Disable `dsa_appeals_enabled`. Appeal pages return 404, suspended sign-in shows today's message, and new decision messages carry the fallback line. Re-enable: open cases are intact.
