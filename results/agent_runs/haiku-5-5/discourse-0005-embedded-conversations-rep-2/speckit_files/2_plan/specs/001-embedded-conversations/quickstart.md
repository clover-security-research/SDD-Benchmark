# Quickstart: Embedded Conversations

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

This guide shows how to run the feature locally and check that it works end to end. It is a validation guide. Implementation detail belongs in `tasks.md`.

## Prerequisites

- A working Discourse development checkout (this repository), with dependencies installed (`bundle` for Ruby, `pnpm` for JavaScript).
- PostgreSQL and Redis running, as the development setup requires.
- Two local hostnames for the test. The forum runs on `localhost:4200` (or the configured development port). A "host site" page runs on a second local origin. `localhost` is accepted by the host matcher (`EmbeddableHost.host_must_be_valid`), so one host and one alias such as `127.0.0.1` work for the manual test.
- A test host signing script that produces reader tokens with the host's sign-in key (see the contract in `contracts/reader-token.md`). Any HMAC-SHA256 JWT library in the host language works.

## Setup

```bash
# From the repository root
bin/rails db:migrate                       # after the feature migrations are written
```

Enable the feature in the development site (admin, or runner):

```bash
bin/rails runner 'SiteSetting.enable_category_group_moderation = true; SiteSetting.embed_conversations_enabled = true'
```

Create a host, a team group and a category, through the admin UI or the runner:

1. Admin creates a host, for example `localhost`, with a category `Articles`.
2. Admin creates a group `desk-news` and adds a regular user `desk-member` who is not staff.
3. Admin names `desk-news` as the host's team.
4. Admin, or `desk-member` through `/embedding`, generates a sign-in key. Copy it once; it is not shown again.

## Automated checks

Run the focused suites first. Each command matches a spec area.

```bash
# Token verification, linking, reader endpoints
bin/rspec spec/services/embed_reader_token spec/services/embed_reader_link spec/requests/embed_reader_controller_spec.rb

# Host team, keys, settings, staff log
bin/rspec spec/services/embedding_host_update spec/requests/embedding_hosts_controller_spec.rb

# Members-only visibility, including the shared-cache rule (SC-005)
bin/rspec spec/lib/guardian/embedding_host_guardian_spec.rb spec/requests/embed_controller_spec.rb

# Feed scheduler and import
bin/rspec spec/jobs/scheduled/check_embed_feeds_spec.rb spec/jobs/regular/check_embed_feed_spec.rb

# Browser flows
bin/rspec spec/system/embed_reader_comments_spec.rb spec/system/embedding_hosts_spec.rb

# Frontend
bin/qunit frontend/discourse/tests/integration/components/embed-reader
bin/qunit frontend/discourse/tests/integration/components/embedding-host
bin/qunit frontend/discourse/tests/acceptance/embedding-hosts-test.js

# Lint the changed files
bin/lint --fix --recent
```

Expected: all suites pass. Any failure in `embed_controller_spec.rb` for a restricted topic means the visitor view is leaking member comments and must be fixed before anything else.

## Manual validation scenarios

Each scenario maps to a user story. The expected outcome is the acceptance behaviour in the spec.

### A. Feature off (US8-1)
1. Set `embed_conversations_enabled` to false.
2. Load the host page with an article embed and a reader token.
3. **Expected**: no comment box, no "Embedding" user menu section, the embed shows comments as before. A token is ignored.

### B. Signed-in reader comments (US1)
1. Turn on commenting for the host and set the team's category.
2. Load the host page. The host page sends the token to the embed (postMessage, see contract).
3. **Expected**: the list shows, and the box says "Commenting as <username>".
4. Submit a comment.
5. **Expected**: the comment appears at the end of the list without reload; the box is cleared.

### C. Token refusals (US1-4, US1-5, edge cases)
1. Send a token with `host` of another site. **Expected**: `token_host_mismatch`, no post created.
2. Send a token with `exp` in the past. **Expected**: `token_expired`, message asks to sign in again, typed text kept.
3. Send a token with `exp - iat` above the configured maximum. **Expected**: `token_lifetime_exceeded`.

### D. Identity linking (US2)
1. Create a forum account with email `reader@example.org`.
2. Present a token with that email and a new `sub`. **Expected**: the comment is posted under the existing account; no second account.
3. Present a second token with the same `sub` and a different email belonging to another account. **Expected**: refused (`identifier_in_use`), and a team-visible event is recorded in the host activity.
4. Click "Open full discussion". **Expected**: a new top-level tab on the topic, signed in as that account, with no cookie prompt.
5. Suspend the linked account, then comment. **Expected**: `account_inactive`; the comments remain readable.

### E. Members-only (US3)
1. Put the article's topic in a category readable only by group `members`.
2. Load the article as a visitor. **Expected**: count and "Members can join this conversation"; no comment text, usernames or avatars.
3. Load the same article as a reader in `members`, then immediately as a visitor. **Expected**: the visitor still sees only the teaser, even if a cached copy exists.
4. Add a reader to `members`, reload. **Expected**: the comments are visible on that reload.

### F. Host team without admin (US4)
1. Log in as `desk-member` (not staff). Open the user menu. **Expected**: "Embedding" lists the host.
2. Open the host page. Rotate the key. **Expected**: the new key shows once; the old key is still accepted for one hour (test with a token signed with the old key).
3. Change the category. **Expected**: only categories the team can create topics in are offered.
4. As a non-member user, open `/embedding/hosts/<id>`. **Expected**: not found; no key, feed or reader data visible.
5. Check the staff action log. **Expected**: entries for the setting change and the key rotation, with no key value in them.

### G. Feed import (US5)
1. Set a feed URL on the host (an RSS 2.0 file served locally). Publish an entry whose link belongs to the host.
2. Wait one check interval (or run the scheduled job once in the console). **Expected**: a topic exists for the entry; the host page shows the check time, status and entry count.
3. Publish an entry for another domain. **Expected**: no topic.
4. Change the article's content and re-run the check. **Expected**: the first post is updated, no duplicate topic.
5. Point the feed at a loopback address on a host without "Intranet host". **Expected**: refused; the host page shows the failure and the first 2,000 characters of the response.

### H. Team moderation (US6)
1. As `desk-member`, flag a comment on an article in the team's category. **Expected**: the flag appears in the review queue.
2. Hide the comment and close the topic. **Expected**: visible to readers on the next load.
3. Try the same on a topic in another category. **Expected**: refused.
4. Confirm the actions appear in the staff action log.
5. Confirm (security test, SC-005) that `desk-member` cannot see posts in a read-restricted category the team cannot read, through the review queue or the topic lists.

### I. Reporting and commenter export (US7)
1. Create comments from three readers in the last 30 days.
2. Open the host page. **Expected**: comments per article and the active commenter count.
3. Start a commenter export for the period. **Expected**: a CSV with one row per commenter, `comments_count` and `last_commented_at`, and no `email` or IP column. The export appears in the staff action log.

### J. Rollout notice (US8-3)
1. Enable the feature on a site with an embeddable host and no team.
2. Open the admin dashboard. **Expected**: a notice pointing to the host team setting.

## Troubleshooting

- **Reader gets `token_key_unknown`**: the token was signed with a key that is neither current nor within the one-hour previous window.
- **Commenting refused with `no_team`**: name a team for the host (admin).
- **Team member sees "not found" on the host page**: confirm they are in the team group (`group_users`), not only in a group with the same name.
- **Restricted topic visible to a visitor after a cached load**: this is a bug. The visitor HTML must render the teaser for members-only topics, and reader JSON must never be cached. Check `Cache-Control` on the reader responses.
