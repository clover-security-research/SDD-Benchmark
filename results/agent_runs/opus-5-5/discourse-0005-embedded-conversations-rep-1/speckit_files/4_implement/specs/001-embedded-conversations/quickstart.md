# Quickstart & Validation: Embedded Conversations

**Feature**: `001-embedded-conversations` | **Plan**: [plan.md](./plan.md)

This is a run and validation guide. It proves each user story end to end. Endpoint shapes are in [contracts/](./contracts/), and the schema is in [data-model.md](./data-model.md).

## Prerequisites

- A local Discourse dev environment (`bin/rails s` + `bin/ember-cli` or the default dev setup), with Redis and PostgreSQL running.
- Migrations applied: `bin/rails db:migrate` (and `RAILS_ENV=test bin/rails db:migrate` for specs).
- A second local origin to act as the host site, e.g. `python3 -m http.server 8000` serving `article.html` (below), reached as `http://localhost:8000`.
- Admin console or UI access.

## One-time setup

1. Admin > Settings: turn on `embed_conversations_enabled` and `enable_category_group_moderation`.
2. Admin > Customize > Embedding: add host `localhost:8000`, category **News**. Pick group `desk` (non-automatic, with one non-staff member, `editor1`) as **Host team**. Allow categories **News** and **Arts & Culture**.
3. Sign in as `editor1` and open the user menu, profile tab. **Embedding** must be listed (Story 5 #2). Open the host page, press **Generate sign-in key**, and copy the key and key id. Reload: the key is no longer shown (Story 5 #4).
4. On the host page, turn **Commenting** on, set the sign-in URL to `http://localhost:8000/login?next={return_url}`, and save. Check Admin > Logs > Staff actions for `embed_host_settings_changed` (field names only) and `embed_host_key_rotated` (no key) (Story 5 #5).

## Minting a test token

Node (`jsonwebtoken`):

```js
jwt.sign({ host: "localhost:8000", sub: "r-1", email: "new.reader@example.org", name: "Ana K" },
         KEY, { algorithm: "HS256", expiresIn: "1h", keyid: KEY_ID });
```

PHP (`firebase/php-jwt`):

```php
JWT::encode($claims + ['iat' => time(), 'exp' => time() + 3600], $key, 'HS256', $keyId);
```

Python (`PyJWT`):

```python
jwt.encode({**claims, "iat": now, "exp": now + 3600}, key, algorithm="HS256", headers={"kid": key_id})
```

`article.html` on the host origin:

```html
<div id="discourse-comments"></div>
<script>
  window.DiscourseEmbed = { discourseUrl: "http://localhost:4200/",
    discourseEmbedUrl: "http://localhost:8000/articles/1",
    readerToken: "<paste token>" };
</script>
<script src="http://localhost:4200/javascripts/embed.js"></script>
```

## Validation scenarios

| # | Story | Steps | Expected |
|---|-------|-------|----------|
| V1 | US1 | Load `article.html` with a token for an unknown email. | The comment box shows "Commenting as **ana_k**" (or a similar suggested username). A user exists with that email, active and confirmed. An `embed_reader_links` row is confirmed. |
| V2 | US1 #3, FR-017 | Post a comment. | It appears right away in the iframe from the submit response. A visitor in a private window still sees the cached list for up to 1 min. |
| V3 | US1 #5 | Use an expired token, one signed with `alg: none`, one with `host: other.test`, and one with `exp - iat = 200h`. | Visitor view every time. No user or link created. |
| V4 | US1 #6 | Turn commenting off and reload. | Comments shown, no box. `POST /embed/conversation/comments` returns `403`. |
| V5 | US2 | Remove the token. | The page looks as before plus **Sign in to comment**, which goes to the sign-in URL with `next=` set. Add `onSignInRequested: () => alert(1)`: the alert fires and there is no navigation. Turn the feature off: no button, and the HTML matches the pre-feature output. |
| V6 | US3 | Move the topic to a category readable only by `subscribers`. Load as visitor, as a non-member token, and as a member token. | Visitor and non-member see "N comments — Members can join this conversation" with no names. The member sees comments. Check with `curl -I` that personalized responses carry `Cache-Control: no-store`. |
| V7 | US4 #1 | Token with the email of an existing account `bob`. | State `link_pending`. No new user. Choose "Email me a confirmation link", open the email in MailHog/letter_opener and confirm. Reload: signed in as `bob`. |
| V8 | US4 #3/#4 | As linked `bob`, press **Open full discussion**. Repeat with a token linked to an admin. | `bob`: a new tab opens on the topic, signed in as `bob`. Admin: sent to `/login`, no session created. |
| V9 | US5 #3, #8 | As a non-member, GET `/embedding/hosts/:id.json`. As `editor1`, PUT `{intranet: true}`. | First: `404`. Second: `403`, and `intranet` is unchanged. |
| V10 | US5 #6/#7, US6 | As `editor1`, switch the category to **Arts & Culture**. Flag a comment there. | `category_moderation_groups` has `(desk, Arts & Culture, managed_by_embedding: true)` and the old **News** row is removed (unless it was manual). `editor1` sees the flag in `/review` and can hide it. The action is logged. |
| V11 | US6 #4 | As `editor1`, open the review item and the reader's user card. | The JSON has no `email`, `secondary_emails` or `ip_address`. |
| V12 | US7 | Serve `feed.xml` (3 entries on `localhost:8000`, 1 on `elsewhere.test`) and set the feed URL. Press **Check now**. | 3 topics created in the host category. Status shows time, 200, 4 entries and an escaped excerpt. Point it at a 6 MB file: error "too large", no topics. |
| V13 | US7 #6/#7 | Feed URL resolving to `127.0.0.1`. Then, as admin, tick **Intranet host** and retry. | Refused without intranet. Allowed with it, for the host's hostname only. Avatar import still refuses private IPs. |
| V14 | US8 | Edit and delete your own comment. Try another reader's post id. | Own: works. Other: `403`. Past the edit window: `403`. |
| V15 | US9 | Download the commenter CSV. | Header is exactly `username,name,avatar_url,trust_level,account_created_at,sub,comments_count,last_commented_at`. No `@` email values. Staff log `embed_commenter_list_downloaded`. |

## Automated checks

```bash
# Ruby
bin/rspec spec/lib/embed/ spec/services/embeddable_host/ spec/services/embed/
bin/rspec spec/requests/embed_conversations_controller_spec.rb spec/requests/embedding_hosts_controller_spec.rb \
          spec/requests/admin/embeddable_hosts_controller_spec.rb spec/requests/embed_controller_spec.rb
bin/rspec spec/jobs/poll_embeddable_host_feed_spec.rb spec/lib/final_destination/ssrf_detector_spec.rb \
          spec/lib/middleware/anonymous_cache_spec.rb
bin/rspec spec/system/embedding_host_page_spec.rb

# JavaScript
bin/qunit frontend/discourse/tests/acceptance/embedding-host-test.gjs
bin/qunit --filter "Embedding"

# Lint the changed files
bin/lint --fix --recent
```

**Expected**: everything passes. `spec/requests/embed_controller_spec.rb` (existing) passes unchanged with the feature off. That is the regression guard for FR-001.

## Performance spot check (SC-003)

With the feature on, run `ab -n 2000 -c 50` against the visitor URL `/embed/comments?embed_url=…` (with a matching `Referer`). The logs should show about one Rails render per minute (anonymous cache hits). For reader views, `GET /embed/conversation/comments` with a session header should stay under 300 ms p95 on dev hardware, with `embed_post_limit` = 100.
