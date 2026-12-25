# Quickstart: validating Embedded Conversations

A run guide for proving the feature end to end. Details of fields and endpoints are in
[data-model.md](./data-model.md) and [contracts/](./contracts/); reasons are in
[research.md](./research.md).

## Prerequisites

- A working Discourse development environment for this repository (PostgreSQL, Redis,
  `bundle install`, `pnpm install`).
- Migrations applied: `bin/rails db:migrate` (and `RAILS_ENV=test bin/rails db:migrate`).
- A static page on another origin to act as the host site, for example
  `http://localhost:8080/article-1.html`, containing the standard embed snippet
  (`DiscourseEmbed`, `#discourse-comments`, `/javascripts/embed.js`).
- OpenSSL and any JWT tool that can sign ES256, to mint reader tokens with the key the host
  page gives you. Token claims are in
  [contracts/host-integration.md](./contracts/host-integration.md).

## Setup

1. Start the app: `bin/ember-cli -u` (or the usual `bin/rails s` + `bin/ember-cli`).
2. As an admin, Admin → Embedding: create the host `localhost:8080`.
3. Enable `embed_conversations_enabled` (Admin → Embedding settings).
4. Create a group `culture-desk`, add a non-staff member (Tom). On the host, choose that group
   as the team.
5. As Tom: user menu → **Embedding** → the host. Generate the sign-in key (copy the private
   key), turn commenting on, set the sign-in URL to `http://localhost:8080/login.html`.

## Automated checks

Run the focused suites, then lint once at the end.

```bash
bin/rspec spec/lib/embed_reader spec/services/embed_reader spec/services/embed_host \
          spec/services/embed_feed spec/requests/embed_controller_spec.rb \
          spec/requests/embed/reader_controller_spec.rb \
          spec/requests/embedding_hosts_controller_spec.rb \
          spec/requests/admin/embeddable_hosts_controller_spec.rb \
          spec/lib/guardian/embed_host_guardian_spec.rb \
          spec/lib/final_destination spec/models/embeddable_host_spec.rb \
          spec/models/embed_reader_link_spec.rb spec/models/reviewable_spec.rb \
          spec/jobs/check_embed_feed_spec.rb spec/jobs/check_embed_feeds_spec.rb
bin/rspec spec/system/embed_conversations_spec.rb spec/system/embedding_host_page_spec.rb
bin/qunit --filter "/embedding|embed-host/i"
bin/lint --fix --recent
```

Expected: all green; the pre-existing embed, guardian, reviewable and `final_destination`
specs pass unchanged.

## Validation scenarios

Each scenario lists the outcome that proves it. "Visitor" means no reader token.

### 1. Feature off changes nothing (FR-001, SC-014)

Turn `embed_conversations_enabled` off and load the article with and without a token.
**Expect**: the iframe HTML equals the pre-feature output; `/embed/reader/*` and
`/embedding/hosts*` return 404; Tom has no **Embedding** menu entry and no moderation ability.

### 2. New reader comments (Story 1)

Mint a token for a new `sub` and email; set `DiscourseEmbed.readerToken`; load the article.
**Expect**: "Commenting as …"; submitting a comment shows it at once; the forum topic has the
reply under a new account whose email is unconfirmed and which belongs to no domain-based
group. The browser address bar, iframe `src` and `log/development.log` never contain the
token. Reload: same account.

### 3. Bad tokens are visitors (FR-006)

Try, one at a time: expired; `alg: HS256` or `none`; signed with another key; `host` of another
embeddable host; `exp − iat` above the maximum; `iat` in the future; missing `sub`.
**Expect**: read-only embed with **Sign in to comment**; no account, link or session created.

### 4. Comments only on the host's own articles (FR-026, SC-006)

With a valid session for host A, call `POST /embed/reader/comments` with the id of: host B's
article, an ordinary topic, a personal message, a topic in a category the reader cannot read.
**Expect**: 404 with a generic body each time; nothing posted; no topic data returned. Against
a closed article: 403 with the forum's explanation.

### 5. Reader session is embed-only (FR-008)

Send the session header to `/latest.json`, `/posts.json`, `/session/current.json`.
**Expect**: treated as anonymous everywhere.

### 6. Existing member must confirm (Story 2)

Mint a token with the email of an existing member (`ana_k`).
**Expect**: no second account; embed is read-only with a "check your email" note; a
confirmation mail is sent once; until confirmed nothing can be posted as `ana_k` and
hand-over is refused. After confirming on the forum: comments appear as `ana_k`. A later token
with a different email still maps to `ana_k` and her email is unchanged.

Repeat with an admin's email. **Expect**: no mail, no usable link; only the admin, signed in
on the forum, can connect it.

### 7. Open full discussion (FR-019, FR-020)

Click **Open full discussion** as a linked ordinary member.
**Expect**: new tab on the topic, signed in; the code does not appear in any address; replaying
the captured `POST /embed/handover` signs nobody in. Repeat with an account that has two-factor
sign-in, with a moderator, and in a browser signed in as someone else. **Expect**: topic opens
without a new sign-in and any existing session is kept.

### 8. Members-only article (Story 3, SC-005)

Move an article topic to a read-restricted category. Within one minute load it as: a permitted
reader, a non-permitted reader, a visitor — in that order.
**Expect**: only the first sees comments and the box; the others receive count and teaser
only (inspect the raw responses for comment text, usernames and avatar URLs). Remove the
permitted reader from the group and reload: teaser.

### 9. Host page access (Story 4)

As Tom: change category to one the team can create topics in; then submit the id of one it
cannot (via the API). Save `javascript:alert(1)` as the sign-in URL. Rotate the key.
**Expect**: first save succeeds and is in the staff action log with the changed field; the
other two are rejected; the old key works for one hour, the new key is shown once and
`GET /embedding/hosts/:id.json` never returns key material. Tom sees the intranet flag but
cannot change it.

As a member of another team, an ordinary member and anonymously, request the host page and
each action for this host and for a non-existent id. **Expect**: identical 404s. Remove Tom
from the group: his next request is 404.

Revoke the key with a reader signed in. **Expect**: the reader's next request is refused and
tokens signed with either old key are visitors.

### 10. Team moderation scope (Story 5, SC-009)

Flag a comment on the host's article and a post on an unrelated topic in the same category.
**Expect**: Tom sees and can act on only the first in the review queue; he can close, pin,
unlist the article and hide or delete its replies; on the unrelated topic and on another
host's article every one of those is refused. No reviewable or user payload he receives
contains an email or IP address. Change the host's category: no new abilities over the topics
already there. Delete the host or remove its team: abilities are gone.

### 11. Feed (Story 6)

Serve an RSS feed on the host with one new entry, one changed entry and one entry linking to
another site; set it as the feed URL and run `Jobs::CheckEmbedFeed` for the host from a console
(or wait one interval).
**Expect**: one new topic, the changed article's first post revised, the foreign entry ignored;
the host page shows time, status 200, entry count and a plain-text excerpt (try an excerpt
containing `<script>` — it is displayed, not run). Repeat with an Atom feed and a sitemap.

Point the feed at a URL that resolves or redirects to `127.0.0.1`, `169.254.169.254` and a
`10.x` address. **Expect**: `unreachable`, no excerpt, no request made. Serve a 6 MB feed:
`too_large`. Serve 150 new entries: 100 imported now, the rest on later checks.

### 12. Intranet host (FR-055, FR-056)

With `DISCOURSE_ALLOW_EMBED_INTRANET_HOSTS` unset, try to mark a host as intranet as an admin.
**Expect**: rejected. Set it to `true`, restart, mark the host: logged in the staff action
log. **Expect**: a feed on that host's private address is fetched; a feed URL on any other
name is rejected on save; a redirect to another internal name, to loopback or to a metadata
address is `unreachable` with no excerpt.

### 13. Reporting and commenter list (Story 7, SC-007)

With comments from several readers on two hosts, open the host page and download the list for
a period.
**Expect**: per-article counts and commenter counts for this host only; CSV columns exactly
`username,name,reader_id,comment_count,last_commented_at`; no row from the other host; the
download appears in the staff action log.

## Performance spot check (SC-012)

Request the same public article's `/embed/comments` repeatedly as a visitor and confirm from
the logs that it is rendered about once per minute. With a signed-in reader, confirm the extra
cost is the `/embed/reader/state` request and that `/embed/reader/*` responses carry
`Cache-Control: no-store`.
