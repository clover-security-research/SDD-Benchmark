# Quickstart: Validating Embedded Conversations

A run guide for proving the feature works end to end. Details of data and endpoints are in [data-model.md](./data-model.md) and [contracts/](./contracts/).

## Prerequisites

- A working development checkout (`bundle install`, `pnpm install`, database migrated).
- The forum running locally (`bin/ember-cli -u` or the usual dev server) at `http://localhost:4200`.
- A second origin to act as the host site, for example a static page served at `http://localhost:8080`.

## One-time setup

1. As an admin, in Admin > Embedding, create a host for `localhost:8080` and a category for its articles.
2. Turn on `embed_conversations_enabled`.
3. Create a closed group (not automatic, not freely joinable), add a non-staff member, and name the group as the host's team.
4. Sign in as that member, open **Embedding** in the user menu, open the host, generate the sign-in key and copy it. Turn commenting on and set a sign-in address.
5. On the host site, serve a page that sets `DiscourseEmbed = { discourseUrl, discourseEmbedUrl, readerToken }` and loads `/javascripts/embed.js`. Create `readerToken` on the server following [contracts/reader-token.md](./contracts/reader-token.md).

## Scenarios

| # | Story | Do | Expect |
|---|-------|----|--------|
| 1 | US1 | Load the article with a token for a new email | Account created, "Commenting as" shown; a submitted comment appears in the embed and in the forum topic |
| 2 | US1 | Load with an expired token, a token signed with another host's key, a token with `alg: none`, a token whose lifetime is over the maximum | Visitor view each time; no user, link or session created |
| 3 | US1 | With a valid session for host A, post to a topic of host B, an ordinary topic, a message | 403, nothing posted |
| 4 | US2 | Load with a token carrying an existing member's email | No second account, visitor view plus explanation, one email to the member; after confirming, the member comments as their own account |
| 5 | US2 | Load with a token carrying an admin's email | Same "account exists" message; admin never signed in; no link created |
| 6 | US2 | Create a group with automatic membership for the token's email domain, then sign a new reader in | Reader is not added to the group until they confirm their email with the forum |
| 7 | US3 | Put the article's topic in a read-restricted category; load as member, non-member reader and visitor, alternating quickly | Only the member sees comment content; the others see count and teaser |
| 8 | US4 | As a member of another team, and as an ordinary member, request `/embed-hosts/:id.json` | 404, same as an unknown id |
| 9 | US4 | Rotate the key; use the old key within the hour, then after it; revoke | Old key works for an hour, then fails; after revoke both fail and open reader sessions end |
| 10 | US5 | Flag a comment under a host article; as a team member open the review queue and hide it; close the topic | Both succeed and appear in the staff action log and review history |
| 11 | US5 | As the same team member, try to close or review flags on another topic in the same category | Refused |
| 12 | US6 | Set a feed on the host's domain with one new entry; run the feed check | Topic created in the host's category; host page shows time, status, count and excerpt |
| 13 | US6 | Set a feed address on another domain; make the feed redirect to `127.0.0.1` | Save rejected; check recorded as blocked with no excerpt |
| 14 | US7 | Click **Open full discussion** as an eligible reader; repeat as an account with a second factor; replay the redeem request | Signed in on the topic; not signed in; replay refused |
| 15 | US8 | Download the commenter list | Rows per commenter, no email or IP column, formula-leading values quoted |
| 16 | FR-001 | Turn the setting off and reload the article with a token | Embed behaves as before the feature; new routes answer 404 |

## Automated checks

Run from the repository root.

```bash
# Backend
bin/rspec spec/requests/embed_controller_spec.rb
bin/rspec spec/requests/embed_hosts_controller_spec.rb
bin/rspec spec/requests/embed_reader_links_controller_spec.rb
bin/rspec spec/lib/embed_conversations
bin/rspec spec/services/embeddable_host
bin/rspec spec/lib/guardian/embed_host_guardian_spec.rb
bin/rspec spec/models/reviewable_spec.rb spec/models/embeddable_host_spec.rb spec/models/topic_embed_spec.rb
bin/rspec spec/jobs/check_embed_feed_spec.rb spec/jobs/poll_embed_feeds_spec.rb
bin/rspec spec/lib/final_destination

# System (browser) tests
bin/rspec spec/system/embed_conversations_spec.rb spec/system/embed_host_page_spec.rb

# Frontend
bin/qunit --filter "embed-host"
pnpm lint:types

# Before hand-off
bin/lint --fix --recent
```

Expected outcome: all pass. The request specs for the host page, stats, commenter list and review queue include assertions that no response body seen by a team member contains a member's email or IP address (SC-006), and the members-only specs interleave visitor and member requests against the same article with the anonymous cache enabled (SC-005).
