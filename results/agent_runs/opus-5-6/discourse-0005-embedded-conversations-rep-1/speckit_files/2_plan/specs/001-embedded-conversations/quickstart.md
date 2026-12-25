# Quickstart: validating Embedded Conversations

Shows that the feature works end to end. Rules and formats are in the [contracts](./contracts/) and [data model](./data-model.md).

## Prerequisites

- A Discourse development environment: PostgreSQL, Redis, and the Ruby and Node versions the repository requires.
- An email catcher such as MailHog, for connection and login links.
- A second hostname for the host page, for example `news.localhost:8080`, so that the embed is cross-origin.

```bash
bundle install && pnpm install
bin/rake db:migrate
bin/rails server      # with bin/ember-cli and bin/sidekiq, as usual for development
```

## Set up

1. As admin, turn on `embedded_conversations_enabled`.
2. Create a group `culture-desk` (not public, not automatic) with one non-staff member.
3. In **Admin > Embedding**, add the host `news.localhost:8080` with that team and a public category.
4. As the team member, open **Embedding** in the user menu, turn commenting on and generate a key. Copy it. It is shown once.
5. Make a token with the key:

   ```bash
   bundle exec ruby -rjwt -e '
     now = Time.now.to_i
     puts JWT.encode({ host: "news.localhost:8080", sub: "r-1", email: "reader@example.com",
                       name: "Rae Reader", iat: now, exp: now + 3600 }, ENV.fetch("EMBED_KEY"), "HS256")'
   ```

6. Serve a page with the script from the [embed contract](./contracts/embed-script.md#page-options) and the token as `readerToken`.

## Automated checks

```bash
bin/rspec spec/requests/embed_controller_spec.rb spec/requests/embed_readers_controller_spec.rb
bin/rspec spec/requests/embed_hosts_controller_spec.rb spec/requests/embed_connections_controller_spec.rb
bin/rspec spec/lib/embedded_conversations spec/services/embedded_conversations spec/services/embed_hosts
bin/rspec spec/lib/guardian spec/models/reviewable_spec.rb spec/lib/middleware/anonymous_cache_spec.rb
bin/rspec spec/lib/final_destination spec/jobs/check_embed_feed_spec.rb
bin/rspec spec/system/embedded_conversations
bin/qunit --filter "Embed hosts"
bin/lint --recent
```

All pass, and the existing embed specs pass without edits while the setting is off.

## Scenarios to try by hand

| # | Do this | Expect |
|---|---|---|
| 1 | Open the page with the token, then comment | "Commenting as **…**". The comment appears at once in the embed and on the topic. No cookie prompt in Safari, Firefox or Chrome. |
| 2 | Repeat with an expired token, an edited one, and one signed by another host's key | Visitor view each time. No new user or link. |
| 3 | Use a token with an existing member's email | Asked to connect. The username is not shown. After approval by button, and separately by emailed link, comments are made as that member. |
| 4 | Use a token with an admin's email | Told to continue on the forum. No link is made. |
| 5 | Move the article to a private category. Load it as visitor, member and non-member, in every order, within a minute. | Only the member gets comments. Page source for the others has no title, text or author. |
| 6 | Send host A's token and session with host B's topic id | 404, the same as for a topic that does not exist |
| 7 | Rotate the key, then revoke it | After rotation the old token still works. After revocation open embeds are asked to sign in again. |
| 8 | Flag a comment on an article and one on an ordinary topic in the same category. Open the review queue as the team member. | Only the article's flag is listed. No email or IP address in the page or the JSON. |
| 9 | Set a feed with new, changed, other-host and malformed entries | Topics match the [feed rules](./research.md#r14-feed-checks). Status and excerpt appear as plain text. |
| 10 | Point the feed at a public URL that redirects to `http://127.0.0.1` or `http://169.254.169.254` | Check fails with `address_not_allowed`. No request arrives. |
| 11 | Click **Open full discussion** in a browser with no forum session | The topic opens with a prompt. The emailed link signs in and returns to the topic. |
| 12 | Set a commenter's name to `=1+1` and download the list | Six columns, and the name shown as text in a spreadsheet |
| 13 | Turn the setting off | The embed is as it was before the feature. Host pages return 404. |

## Before release

- **Load (SC-003, SC-004)**: 40,000 views a minute of one public article for five minutes, half with tokens and varied campaign parameters. Expect about one list render per minute per locale, and a 95th percentile under 300 ms for both the page and `/embed/reader/session`.
- **Account limit**: confirm the 5,000 per hour default against a design partner's launch traffic.
- **Accessibility**: complete scenarios 1, 3 and 7 using only a keyboard, then with a screen reader.
- **Names**: check the [provisional names](./research.md#r16-names-the-prd-fixes) against the PRD.
