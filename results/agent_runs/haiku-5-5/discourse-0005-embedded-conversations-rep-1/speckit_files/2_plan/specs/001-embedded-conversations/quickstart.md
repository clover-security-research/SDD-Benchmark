# Quickstart: Embedded Conversations

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data**: [data-model.md](./data-model.md)

A validation guide: how to run the feature locally and check each user story end to end. It does not describe implementation. Expected behaviour is in the spec; this file says how to see it.

## Prerequisites

- A local Discourse development environment that runs (`bin/rails s`, Ember dev server via `pnpm`, Redis and PostgreSQL running).
- Two local origins: the forum (for example `http://localhost:4200`) and a host site (for example `http://culture.localhost:8000`) serving a page that loads `public/javascripts/embed.js`. The host origin must be registered as an embeddable host on the forum.
- The `jwt` gem installed (`bundle install`; already in `Gemfile.lock`).
- Admin account on the forum, plus two non-admin users: a team member (`desk-editor`) and an outsider (`other-desk`), with a group named `culture-desk` containing `desk-editor`.

## 1. Enable the feature

1. Admin → Settings → `embed_conversations_enabled` → on.
2. Confirm no feed checks run while off: enable `embed_conversations_enabled` only after the host is created, then check the scheduler log (see step 8).

Expected: the embed behaves as before (FR-037, SC-010).

## 2. Create a host and name its team (Story 3, admin part)

1. Admin → Customize → Embedding → add host `culture.localhost:8000`, category `Culture`.
2. Set team to `culture-desk`.

Expected: `culture-desk` gains moderation rights on `Culture` (FR-023). Admin → Logs → Staff action shows `embeddable_host_team_change` with the old and new group names and no secret values (FR-041).

## 3. Team member self-service (Story 3)

1. Log in as `desk-editor`. Open the user menu → **Embedding** → the host appears (Story 3 AC1).
2. Open the host page. Generate a sign-in key. It is shown once in full; reload and only the "key present" state remains (contracts/host-api.md, FR-021).
3. Rotate the key. The old key is still accepted for 1 hour (see step 5).
4. Turn commenting on. Set the sign-in URL. Pick `Culture`. Confirm the category list contains only categories `desk-editor` can create topics in (Story 3 AC5).
5. Log in as `other-desk` and open `/embeddable-hosts/<id>` directly. Expected: `404` (Story 3 AC6).

## 4. Reader token contract (Story 2 and FR-001 to FR-005)

Generate a token with the key from step 3 (illustrative shell, adjust paths):

```bash
ruby -rjwt -e 'puts JWT.encode({host:"culture.localhost:8000", sub:"reader-1", email:"reader@example.com", name:"Ada Reader", iat:Time.now.to_i, exp:Time.now.to_i+3600}, ENV.fetch("KEY"), "HS256")'
```

Check the refusal cases with the same key:

| Variant | Expected |
|---|---|
| Valid token | `201` from `POST /embed/reader-session` |
| `alg: none` | `401 invalid_reader_token` |
| `exp` more than 24 hours after `iat` (default setting) | `401` |
| `iat` in the future | `401` |
| `host` different from the embedded host | `401` |
| Signature from the previous key after 1 hour | `401` |

Confirm that the response sets no cookie and that `GET /session/current.json` on the forum still reports no signed-in user after the embed session is created (FR-007).

## 5. Commenting in the embed (Story 1)

1. Open an article on the host page while signed in on the host site. The comment box shows the forum username the reader will comment as (FR-008).
2. Post a comment. It appears immediately with the forum identity; no new tab, no cookie prompt (FR-011, SC-002).
3. Open the same article signed out. The comment box is replaced by **Sign in to comment**, which navigates to `signin_url` (FR-006). Register an `onSignInRequested` callback in the host page to confirm it is called instead of navigating.
4. Let the token expire, then submit. The visitor view appears and the draft is kept (Story 1 AC7).
5. Turn commenting off. The comment box disappears; submission returns `403 commenting_off` and the text is kept (Edge Cases).

## 6. Identity (Story 2)

1. Create a forum account with the same email as the token. Post a comment from the embed. The comment belongs to the existing account, and `embed_reader_links` has one row (FR-003).
2. Use a new email `sub` `reader-2`, then create the account. A new account is created with the suggested username and a confirmed email (FR-003).
3. Change the token's `email` but keep `sub`. The same account is used; no duplicate (FR-004).
4. Suspend the linked account, then comment. Expected: `403` with the forum's suspension message (FR-015).
5. Click **Open full discussion**. The forum tab opens already signed in as the linked account (FR-014).

## 7. Moderation (Story 4)

1. A reader flags a comment under a Culture article. It appears in the review queue for `culture-desk` members and not for `other-desk` (Story 4 AC1, Independent Test).
2. `desk-editor` hides the comment. The staff action log records it (FR-025).
3. `desk-editor` closes the topic. A reader comment now returns `403 cannot_comment` (Story 4 AC3).
4. Remove the team from the host (admin). `desk-editor` loses moderation on `Culture`. If another host still uses `Culture` with the same team, the rights are kept (FR-023).

## 8. Feeds (Story 6)

1. Set `feed_url` on the host to an RSS 2.0 feed. Wait for the next poll (at most `embed_feed_poll_minutes`, default 15). Lower it to 5 for local testing.
2. Add an item with a link on the host. A topic appears (FR-027). An item linking to a different domain creates nothing (Story 6 AC2).
3. Edit an item's title or body in the feed. The topic's first post is updated (FR-028).
4. Break the feed (unreachable address). The host page shows the failure time, HTTP status and the start of the response (FR-030).
5. Serve a feed over 5 MB or with more than 100 new items. The check stops at the limit and the host page says so (Story 6 AC5).
6. Mark the host intranet with the admin setting off. The option is unavailable with an explanation (FR-026).

## 9. Members-only articles (Story 5)

1. Put the article's topic in a category readable only by group G.
2. A member of G sees comments and can comment. A visitor and a host reader outside G see the count and the teaser only (FR-016).
3. Add the outside reader to G. On the next load they see comments (FR-017).
4. Remove them again. On the next load the comments are gone, even though they loaded the page earlier (Story 5 AC4).
5. Check caching: load the restricted article as a member of G, then as a visitor. The visitor response must contain no comment text (FR-018, SC-006). Responses to embed sessions must carry `Cache-Control: private, no-store`.

## 10. Reporting and privacy (Story 7)

1. Generate comments from three readers within 30 days. The host page counts match (FR-032).
2. Download the commenter CSV for the period. Expected header and no other columns: `username,name,avatar_url,comments_count,last_commented_at`. No email or IP (FR-034, SC-009).
3. Check the staff action log for `embed_commenter_export`, with the period and host but no rows (FR-036).

## Test commands

```bash
# Ruby specs for the new and changed behaviour
bin/rspec spec/requests/embed_controller_spec.rb
bin/rspec spec/models/embeddable_host_spec.rb
bin/rspec spec/requests/admin/embeddable_hosts_controller_spec.rb
bin/rspec spec/system/admin_embeddable_hosts_spec.rb
bin/rspec spec/system/topic_embed_spec.rb
bin/rspec plugins/discourse-rss-polling/spec   # only if a regression check on shared helpers is needed

# New specs added by this feature (paths to be created during tasks)
bin/rspec spec/services/embed_conversations
bin/rspec spec/requests/embeddable_hosts_controller_spec.rb
bin/rspec spec/lib/embed_reader_token_spec.rb

# Frontend
bin/qunit --filter "embeddable host"
bin/qunit --filter "embed"

# Lint once the change is complete
bin/lint --fix --recent
```

## Performance checks (SC-004, SC-005)

- Load a comment page for an article with 200 comments as a signed-in reader. The 95th percentile must be under 300 ms.
- Run a local load test against a public article at 40,000 requests per minute. Confirm one full render per minute through the anonymous cache and no increase in database queries compared with the current embed.

## Rollback

1. Turn `embed_conversations_enabled` off. Comment boxes disappear, feed polling stops, and team and key data is kept (Assumptions).
2. Team settings and keys can be removed by an admin. Moderation grants are removed by `EmbeddableHosts::SyncModerationRights` on host save or destroy.
