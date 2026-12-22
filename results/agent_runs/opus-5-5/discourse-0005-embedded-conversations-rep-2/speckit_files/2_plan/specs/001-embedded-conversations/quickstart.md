# Quickstart: Validating Embedded Conversations

This guide shows how to prove that the feature works end to end once it is implemented. It lists scenarios and expected outcomes, not implementation. Endpoint and field details are in [contracts/](./contracts/), and the tables are described in [data-model.md](./data-model.md).

## Prerequisites

- Local Discourse dev environment (`bin/rails s`, `bin/ember-cli` or the configured dev server, Redis, Postgres).
- Migrations applied: `bin/rails db:migrate`. For tests: `RAILS_ENV=test bin/rails db:migrate`.
- An admin account and a non-staff account, `tom`.
- A local "publisher" page that loads `embed.js` and can mint ES256 tokens. Any static server on another hostname works. For example, add `publisher.localhost` to `/etc/hosts` and serve a page with `DiscourseEmbed = { discourseUrl, discourseEmbedUrl, getReaderToken }` that fetches a token from a small local signer using the private key from the host page (see [contracts/reader-token.md](./contracts/reader-token.md)).

## Setup

1. Admin → Settings: turn on `embed_conversations_enabled` and `enable_category_group_moderation`.
2. Admin → Embedding: create host `publisher.localhost:8080`, category *Articles*, approved categories *Articles* and *Culture*, team group `culture-desk` with `tom` as a member. Confirm the "other topics in category" warning if it appears.
3. As `tom`: user menu → **Embedding** → the host → **Generate sign-in key**. Copy the private key into the local signer. Turn on **Commenting** and set **Sign-in URL**.

## Automated checks (must all pass)

```bash
bin/rspec spec/models/embeddable_host_spec.rb spec/models/embed_reader_link_spec.rb
bin/rspec spec/services/embed_conversations/ spec/services/embedding_host/
bin/rspec spec/lib/final_destination/ssrf_detector_spec.rb spec/lib/middleware/anonymous_cache_spec.rb
bin/rspec spec/requests/embed_controller_spec.rb spec/requests/embed_reader_controller_spec.rb \
          spec/requests/embed_continue_controller_spec.rb spec/requests/embedding_hosts_controller_spec.rb \
          spec/requests/admin/embeddable_hosts_controller_spec.rb
bin/rspec spec/jobs/poll_embed_host_feed_spec.rb spec/jobs/embed_feeds_scheduler_spec.rb
bin/rspec spec/system/embed_conversations_spec.rb spec/system/embedding_host_page_spec.rb spec/system/admin_embedding_host_team_spec.rb
bin/qunit frontend/discourse/tests/integration/components/embedding-host/
bin/lint --fix --recent
```

## Manual scenarios and expected outcomes

| # | Scenario (spec ref) | Steps | Expected |
|---|---|---|---|
| 1 | Master switch off (FR-001, Story 8.4) | Turn off `embed_conversations_enabled`, then load the publisher page | Comments as today. No sign-in button. `/embed/reader/session` and `/embedding/hosts/1.json` return 404 |
| 2 | New reader comments (Story 1.1–1.3) | Token for a new email; post "Hello" | Box says "Commenting as @<name>". The comment appears immediately and as a reply on the forum topic |
| 3 | Bad tokens (Story 1.4) | Expired token, token signed with a random key, `host` of another site, `exp − iat` = 200 h | Visitor view each time. No user is created (`User.count` unchanged) |
| 4 | Commenting off (Story 1.5) | Team turns commenting off | No box. A direct `POST /embed/reader/comments` returns 422 |
| 5 | Existing member (Story 2.1–2.2) | Token with the email of an existing non-staff user | "Connect your existing forum account". Posting is refused until the code from the email (MailHog/letter_opener) is entered. After that, comments are authored by the existing user, with no duplicate account |
| 6 | Staff email (Story 2.3, SC-009) | Token with the admin's email | `staff_refused`, no session. The staff log shows `embed_reader_staff_refused` |
| 7 | Open full discussion (Story 2.4) | Click as a linked reader in a private window | The new tab asks "Continue as @user". After confirming, you are on the topic signed in. Reusing the URL or waiting > 2 min gives "expired" |
| 8 | Members-only (Story 3) | Move the article to a category readable only by group `subscribers`; load as a visitor, as a non-member and as a member | Visitor and non-member see only the count and "Members can join this conversation". The member sees the comments and the box. A visitor loading right after a member never sees member content |
| 9 | Cache isolation (FR-020/021) | `curl -I` the visitor URL twice, and the reader comments URL with the header | Visitor: `Cache-Control: max-age=60, public`, served from the anonymous cache on the second hit. Reader: `private, no-store` |
| 10 | Team access (Story 4.6/4.7) | A non-member requests `/embedding/hosts/1.json`; remove `tom` from the group and retry | 404 both times |
| 11 | Key rotation (Story 4.2) | Rotate; sign with the old key at +30 min and at +61 min (time travel in console/spec) | Accepted, then refused. The private key is shown once. The log has no key value |
| 12 | Category boundary (Story 4.4, D6) | `tom` tries to set an unapproved category through the API | 422 |
| 13 | Intranet read-only (Story 4.8, D4) | `tom` sends `intranet: true` to `PUT /embedding/hosts/1` | The value is unchanged |
| 14 | Moderation (Story 5) | Flag a comment as another user | `tom` sees the flag in `/review`, hides the comment and closes the topic. The staff log records the actions |
| 15 | Moderation sync (Story 5.3/5.4, FR-032) | Change the host category; delete the host; repeat with a hand-made moderation group | Managed grant moves or is removed. The hand-made grant is kept |
| 16 | Feed (Story 6) | Point `feed_url` at a local RSS with 3 entries (one on another domain); poll | Two topics are created. The status panel shows 200, `entry_count` 3 and an excerpt. A 6 MB feed shows `too_large` |
| 17 | SSRF (Story 6.4/6.5) | Feed host resolving to `10.20.1.5` without intranet; then with admin intranet `10.20.0.0/16`; then an article URL resolving to `169.254.169.254` | Refused, then fetched, then refused |
| 18 | Report and CSV (Story 7) | Open the host page; download the CSV | Counts match. The header is exactly the FR-040 columns. There is no email, IP or staff column. The log shows `embed_commenter_list_downloaded` |
| 19 | Rollout notice (FR-041) | Enable the setting on a site with existing hosts and no teams | An admin dashboard notice points to the host team setting. Existing embeds still work, read-only |
