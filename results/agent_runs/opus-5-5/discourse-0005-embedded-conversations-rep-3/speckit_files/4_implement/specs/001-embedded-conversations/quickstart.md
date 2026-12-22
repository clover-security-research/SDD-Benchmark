# Quickstart: Validating Embedded Conversations

**Feature**: `001-embedded-conversations` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end to end. Contracts: [reader-token](./contracts/reader-token.md), [embed-js](./contracts/embed-js.md), [embed-endpoints](./contracts/embed-endpoints.md), [host-page-api](./contracts/host-page-api.md), [guardian](./contracts/guardian.md). Schema: [data-model.md](./data-model.md).

## Prerequisites

- A local Discourse dev environment (`bin/rails s`, `bin/ember-cli` or the unified dev server, Redis, PostgreSQL, Sidekiq).
- Migrations applied: `bin/rails db:migrate` (and `RAILS_ENV=test bin/rake db:migrate` for specs).
- A second local origin to act as the host site, e.g. `python3 -m http.server 8081` serving a test page at `http://localhost:8081/article-1.html`.

## Setup

1. Admin → Settings → Embedding: turn on `embed_conversations_enabled`.
2. Admin → Customize → Embedding:
   - Add host `localhost:8081` with category *Culture*.
   - Set its team to a new group `culture-desk` (not automatic).
   - Allow categories *Culture* and *Culture Archive*.
3. Add a non-staff user `tom` to `culture-desk`.
4. Log in as `tom` → user menu → **Embedding** → `localhost:8081`:
   - **Generate sign-in key** (copy it),
   - turn **Commenting** on,
   - set the sign-in URL to `http://localhost:8081/login`.
5. Mint a reader token with the key (see the example in [reader-token.md](./contracts/reader-token.md)): `host: "localhost:8081"`, a new `sub`/email, `exp` = now + 1 h.
6. Put the embed snippet on `article-1.html` with `DiscourseEmbed = { discourseUrl, discourseEmbedUrl, readerToken: "<jwt>" }`.

## Validation scenarios

| # | Scenario (spec ref) | Steps | Expected |
|---|---------------------|-------|----------|
| V1 | New reader comments (US1 #1–2) | Open `article-1.html` in a browser with third-party cookies blocked | "Commenting as <username>". Posting shows the comment at once. The forum topic shows it under the new account |
| V2 | Invalid token (US1 #3, edge cases) | Change one character of the signature; separately, use `host: "other.example"` and `exp − iat` = 200 h | Visitor view. No user or link created (`EmbedReaderLink.count` unchanged) |
| V3 | Commenting off / TL (US1 #4–5) | Turn commenting off; separately set `embed_comment_box_min_trust_level` = 2 | No box; `POST /embed/comments` → 403 |
| V4 | Existing account (US2 #1–2) | Token with the email of an existing user | "Confirmation sent" notice, still a visitor. Confirm through the emailed link (POST page) → reload → posts as the existing account. No second account |
| V5 | Staff/2FA account (US2 #2, FR-009) | Repeat V4 for a moderator | After confirming, the embed can post, but **Open full discussion** opens the topic signed out |
| V6 | Hand-off (US2 #3) | Click **Open full discussion** as the V1 reader | A new tab is signed in as that account. Re-opening the same hand-off URL does not sign in |
| V7 | Members-only (US3) | Move the article topic to a restricted category; load as a visitor, a non-member reader, and a member reader, then as a visitor again within 60 s | The visitor and non-member see count + teaser only. The member sees comments. The final visitor still sees only the teaser |
| V8 | Cross-host / non-article posting (edge case, FR-016) | With the V1 session, `POST /embed/comments` with the id of a regular topic, a PM, and another host's article | 403/404 for each |
| V9 | Host team page (US4) | As `tom`: rotate the key; use a token signed with the old key within 1 h, then **Revoke immediately** | Old-key token accepted before the revoke and refused after. Existing sessions get 401. The staff log has entries without the key |
| V10 | Non-member refused (US4 #8) | As a user not in `culture-desk`, GET `/embedding/hosts/:id.json` | 404 |
| V11 | URL validation (US4 #6, US6 #6) | Set the sign-in URL to `javascript:alert(1)`, then `https://evil.example/login` | 422 both times |
| V12 | Scoped moderation (US5) | Flag a comment in the article topic and a post in a regular *Culture* topic; log in as `tom` → `/review` | Only the article flag is visible. Hide, close, pin and unlist work on the article topic and are refused on the regular topic. Reviewable JSON has no `email`/`ip_address` |
| V13 | Team removal (US5 #5) | Admin clears the team | `tom` loses the review items and the host page. Reader sessions for the host get 401 |
| V14 | Feed (US6) | Serve `feed.xml` (RSS) with 3 entries on `localhost:8081` and 1 on another domain; set the feed URL; click **Check now** | 3 topics are created in *Culture*. The off-domain entry is ignored. The host page shows time, `200`, `4` entries and an excerpt |
| V15 | SSRF (US6 #7, US7) | Without intranet: a feed URL whose host resolves to `10.0.0.5` (stub DNS). As admin, mark intranet with range `10.0.0.0/24`, retry; then point to `169.254.169.254` | Status `blocked` with no excerpt, then success, then `blocked` again |
| V16 | Reporting (US8) | Download the commenters CSV for the last 30 days | Columns are exactly as in [host-page-api.md](./contracts/host-page-api.md), with no `@` emails and no IPs. The staff log has `embed_commenter_list_downloaded` |
| V17 | Flag off (FR-001) | Turn `embed_conversations_enabled` off | The embed is read-only as before. `/embedding/*` → 404. Data is kept |
| V18 | Caching (FR-023) | `curl -I` the comments URL twice without the header, then once with the header | The first two show the anonymous cache hit header on the second request. The header request has `Cache-Control: private, no-store` and no cache hit |

## Automated checks

```bash
bin/rspec spec/lib/embed_conversations spec/lib/guardian/embed_host_guardian_spec.rb \
  spec/lib/final_destination/ssrf_detector_spec.rb spec/lib/middleware/anonymous_cache_spec.rb
bin/rspec spec/models/embeddable_host_spec.rb spec/models/embed_reader_link_spec.rb \
  spec/models/embed_reader_session_spec.rb spec/models/topic_embed_spec.rb
bin/rspec spec/services/embed_conversations spec/services/embeddable_hosts
bin/rspec spec/requests/embed_controller_spec.rb spec/requests/embedding_hosts_controller_spec.rb \
  spec/requests/admin/embeddable_hosts_controller_spec.rb
bin/rspec spec/jobs/embed_feeds_poll_spec.rb spec/jobs/embed_poll_host_feed_spec.rb
bin/rspec spec/system/embed_conversations_spec.rb
bin/qunit frontend/discourse/tests/integration/components/embedding-host
bin/lint --fix --recent
```

Expected: all green. The security-focused specs (V2, V7, V8, V12, V15, V16 equivalents) must exist and must fail when their guard is removed.
