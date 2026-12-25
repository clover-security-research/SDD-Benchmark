# Research: Embedded Conversations

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)
**Date**: 2026-12-24

This file records the Phase 0 decisions. No `NEEDS CLARIFICATION` items were
raised by the spec; where a choice was open, the decision below was taken without
asking and is listed so it can be redirected.

## Baseline in this repository

Facts established by reading the code (paths relative to repo root):

- Embed comments are server-rendered ERB, not Ember:
  `app/controllers/embed_controller.rb` (`#comments`, `#count`, `#status`,
  `#info`, `#topics`), views in `app/views/embed/`, the host-side script in
  `public/javascripts/embed.js` and `public/javascripts/count.js`.
- Host configuration already exists: `app/models/embeddable_host.rb` (host,
  `category_id`, `user_id` used as import author, `allowed_paths`, `class_name`,
  tags via `embeddable_host_tags`), admin API in
  `app/controllers/admin/embeddable_hosts_controller.rb`, admin UI in
  `frontend/discourse/admin/components/admin-embedding-host-form.gjs`.
- Article import already exists: `TopicEmbed.import` in `app/models/topic_embed.rb`
  creates a topic + first post, and on re-import updates the first post and
  owner/title/tags while keeping the topic. It already applies
  `EmbeddableHost.record_for_url` for category, tags and author.
- Staff logging for hosts exists: `log_embeddable_host` in
  `app/services/staff_action_logger.rb`.
- Moderation by group is centralised: `Guardian#category_group_moderator_scope`
  and `Guardian#is_category_group_moderator?` in `lib/guardian.rb`, consumed by
  `lib/guardian/post_guardian.rb`, `lib/guardian/topic_guardian.rb` and
  `lib/topics_filter.rb`. Groups are attached to categories via
  `CategoryModerationGroup` (`app/models/category_moderation_group.rb`).
- Posting permission is in `Guardian#can_create_topic_on_category?` and
  `can_create_post?`; `PostCreator` accepts `guardian:` and `skip_guardian:`
  options (`lib/post_creator.rb`).
- `FinalDestination` (`lib/final_destination.rb`) has `validate_uri` and redirect
  handling, but no option to allow private-network addresses.
- The anonymous page cache (`lib/middleware/anonymous_cache.rb`) caches responses
  marked cacheable for logged-out requests. Its key is built from request
  attributes and does not include a custom reader header.
- No ActiveRecord encryption is configured (no `encrypts` in models), and there
  is no existing per-host signed-token mechanism. The closest precedent is
  DiscourseConnect (`lib/discourse_connect_base.rb`), which uses an HMAC-signed
  payload and provides the account lookup/create path reused for reader linking.
- A `discourse-rss-polling` plugin exists under `plugins/`, but core embedding
  must not depend on a plugin.
- `.specify/memory/constitution.md` is still the unfilled template: no ratified
  principles exist, so there are no constitution gates. The de facto gates are
  `CLAUDE.md` and the repository's documented conventions.

## Decision 1: Build in core, behind one admin setting

- **Decision**: Implement in core Rails and core Ember/ERB. Gate everything with
  a single site setting `embedded_conversations_enabled` (default `false`,
  FR-038).
- **Rationale**: Host records, the embed controller, `TopicEmbed` import and the
  admin embedding UI are all core. The permission exception (FR-009), the
  anonymous-cache rule and the category-moderation extension all touch core
  guardians and controllers; a plugin would need many extension points that do
  not exist.
- **Alternatives considered**:
  - Plugin (`plugins/discourse-embedded-conversations`): rejected because the
    core guardian and embed paths would need invasive hooks, and the feature
    must be dormant with the setting off (FR-038), which core settings handle
    directly.

## Decision 2: Reader token is an HMAC-signed compact token with per-host keys

- **Decision**: Token format is `base64url(header_json).base64url(payload_json).base64url(hmac_sha256)`
  with a `kid` header naming the signing key. Verification uses
  `OpenSSL::HMAC` and `ActiveSupport::SecurityUtils.secure_compare`. Payload
  fields are defined in `contracts/reader-token.md`.
- **Rationale**: The spec says the sign-in key is shown once and that rotation
  keeps the previous key valid for 1 hour (FR-020, FR-021). That is a shared
  secret model, so HMAC is the matching primitive. It is also the model
  DiscourseConnect already uses, which keeps the verification code familiar.
- **Alternatives considered**:
  - Asymmetric signing (host holds a private key, forum stores a public key):
    stronger, because nothing sensitive is stored on the forum. Rejected for v1
    because the spec's "key shown once, copyable" flow fits a shared secret, and
    the design partners' WordPress/host snippets are expected to sign with a
    string key. Revisit in a later version.
  - Stateless JWT library: rejected; adds a dependency and a broader algorithm
    surface than needed.

## Decision 3: Key storage encrypted at rest, derived from `secret_key_base`

- **Decision**: Store each key in table `embeddable_host_keys` with its secret
  encrypted via `ActiveSupport::MessageEncryptor`, using a key derived from
  `Rails.application.key_generator` with a fixed purpose string. Only a key
  identifier and the encrypted secret are stored. The plaintext is returned once
  in the generate/rotate response (FR-020).
- **Rationale**: Verification needs the raw secret, so a one-way hash is not
  possible. Discourse does not configure ActiveRecord encryption, so deriving
  from the existing app secret adds no new operational secret.
- **Consequence**: Changing `secret_key_base` makes all stored keys unreadable;
  hosts must regenerate keys. This is documented in `quickstart.md`.
- **Alternatives considered**: Plaintext column (rejected: a database read would
  expose all signing keys).

## Decision 4: Embed "session" is per-page-load, carried in memory, not in a cookie

- **Decision**: The host page passes the reader token to the embed iframe with a
  `postMessage` handshake. The iframe keeps it in memory and sends it on each
  request as the header `X-Embed-Reader-Token`. No cookie is set.
- **Rationale**: The iframe is third-party to the host site. Third-party cookies
  are blocked or prompted in current browsers, which breaks SC-002 ("no browser
  cookie prompt in 100% of supported browsers"). A header-carried token avoids
  that. The token's own `exp` bounds its life (FR-003), matching "Embed Session
  lasts for the life of the token" in the spec.
- **Alternatives considered**: A `SameSite=None; Secure` cookie on the forum
  domain: rejected because of the browser prompts described above.

## Decision 5: "Open full discussion" uses a single-use handoff code

- **Decision**: The iframe calls `POST /embed/handoff` with the reader token
  header. The server verifies the token, stores a random code bound to the
  linked forum user in Redis with a 60-second TTL, and returns a URL
  `/embed/handoff/:code`. The iframe opens the new tab first, then sets its
  location to that URL, to avoid popup blocking. The GET consumes the code once,
  logs the user in (existing session creation path) and redirects to the topic.
- **Rationale**: A top-level forum session is needed for "signed in on the
  forum" (FR-007, US2), and a cookie cannot be set from the iframe. Putting the
  token in the URL would leak it into logs and history; the single-use short-TTL
  code avoids that. The POST requires the token header, so a third-party page
  cannot trigger login CSRF.
- **Alternatives considered**: Token in the query string (rejected: logs,
  history, referrers). Asking the reader to sign in again on the forum (rejected:
  violates US2).

## Decision 6: Reader-specific responses are never anonymously cached

- **Decision**: Any `EmbedController` response that depends on the reader token
  or on a restricted topic's visibility sets `Cache-Control: private, no-store`
  and is not marked cacheable for the anonymous cache. Visitors' views of
  restricted articles render the same teaser for everyone, so that teaser can
  keep the existing public caching.
- **Rationale**: The anonymous cache key does not include custom headers. Without
  this rule, one reader's comment page could be served to visitors (FR-014,
  SC-008). SC-004/SC-005 require that the public path stays cacheable.
- **Verification step**: A request spec must prove a token-bearing request is
  not served from the anonymous cache and that a following visitor request gets
  the teaser.
- **Verification result (T003)**: The cache key is built in
  `Middleware::AnonymousCache::Helper#cache_key` from mobile, crawler, locale,
  theme, colour-scheme and (for `/embed/` paths) the referer. No request header
  is part of it, so a header cannot split entries. `Helper#cacheable?` gates both
  `cached(env)` (read) and `cache(...)` (write) in `AnonymousCache#call`, so a
  header check there covers both. Rule adopted: `cacheable?` is false whenever
  `HTTP_X_EMBED_READER_TOKEN` is present
  (`Middleware::AnonymousCache::EMBED_READER_TOKEN_ENV`). The controller also sets
  `Cache-Control: private, no-store` for those requests and does not call
  `discourse_expires_in`.

## Decision 7: Commenting bypasses the category-group create rule, narrowly

- **Decision**: A dedicated service `EmbeddedComments::Create` (Service::Base, per
  `.skills/discourse-service-authoring`) verifies: feature enabled, token valid,
  host has commenting on, topic belongs to the host's category, the linked
  account can see the topic, and the reader meets the minimum trust level
  (FR-039). It then calls `PostCreator` with the linked user and a guardian that
  skips only the category-group create check. Rate limits, length, spam and
  watched-word validators still run.
- **Rationale**: FR-009 makes this the only permission exception. Using
  `skip_guardian: true` would also skip trust-level and other checks, so the
  narrower option is preferred.
- **Verification step**: Before implementation, confirm in `lib/post_creator.rb`
  and `lib/guardian/post_guardian.rb` which checks each option skips. The task
  list must include that check.
- **Implementation note (service names)**: the comment services live in
  `app/services/embedded_comments/` (`create.rb`, `edit.rb`, `delete.rb`, classes
  `EmbeddedComments::Create|Edit|Delete`), not in `embedded_conversations/`. See tasks.md
  "Decisions Taken Without Clarification" 3.
- **Verification result (T002)**: `skip_guardian` is read in one place only,
  `lib/post_creator.rb` (reply branch, around line 173). It skips
  `guardian.can_create?(Post, topic)`, which runs `can_create_post_in_topic?`
  (`lib/guardian/post_guardian.rb`). That check covers system-message replies,
  private-message visibility, auto-silence (`SpamRule::AutoSilence.prevent_posting?`)
  and the category create-permission check (`Category.post_create_allowed`).
  The trust-level, length, spam, watched-word and rate-limit checks are not in
  that call. They run in the post validators and are skipped only by
  `skip_validations`, which the service never sets (`lib/post_creator.rb` around
  lines 181 and 614-615).
  **Correction to the rationale above**: `skip_guardian` does not skip trust
  levels. Its real side effects are wider than the category rule, because it also
  drops the private-message and auto-silence checks. Decision kept: pass
  `skip_guardian: true`, and have `EmbeddedComments::Create` re-check everything
  `skip_guardian` drops (private topics, auto-silence, closed or archived topics,
  reader visibility, trust level) before calling `PostCreator`.

## Decision 8: Host teams moderate through the existing group-moderator scope

- **Decision**: Do not write `CategoryModerationGroup` rows. Extend
  `Guardian#category_group_moderator_scope` so it also includes the categories of
  hosts whose `group_id` the user belongs to. Changes to a host's team or
  category take effect on the next check (FR-026), and removing a host removes
  the right.
- **Rationale**: Writing join rows would need ownership tracking, because admins
  may have created the same category+group pair by hand, and deleting such rows
  on a host change would break admin configuration. Deriving the scope from
  hosts avoids that and reuses every moderation check, since they all go through
  this scope (verified by grep).
- **Alternatives considered**: Syncing `CategoryModerationGroup` rows (rejected:
  ownership ambiguity, see above).
- **Risk**: The scope is on a hot path (`moderated_category_ids` is memoised per
  guardian). The change must add the host join without N+1 and must be covered by
  a spec that compares the scope with and without the feature setting.

## Decision 9: Feed checks reuse `TopicEmbed.import`; intranet hosts need a security-reviewed exception

- **Decision**: A scheduled job checks every host whose `feed_next_check_at` is
  due, runs at a 5-minute tick (FR-029 minimum), parses RSS 2.0, Atom 1.0 and
  sitemap XML with Nokogiri, caps the response at 5 MB and at 100 new entries per
  check, and imports through `TopicEmbed.import`. That method already updates an
  existing topic's first post and keeps its comments (FR-030).
- **Fetching**: Non-intranet hosts use `FinalDestination::HTTP` with redirects
  followed and every hop validated (`FinalDestination.new(url).validate_uri`), as
  `CLAUDE.md` requires. Intranet hosts (FR-033) need a private-network allowance
  that `FinalDestination` does not have today.
- **Decision for intranet**: Add an explicit, narrowly scoped option to
  `FinalDestination` that allows private addresses only when the caller passes it
  and the host is an admin-configured intranet host, keeping per-hop validation
  for all other hosts. This is a security-sensitive change in shared
  infrastructure, so the plan requires security review before merge.
- **Alternatives considered**: Calling `Net::HTTP` directly for intranet hosts
  (rejected: bypasses the existing SSRF checks entirely); not supporting intranet
  feeds in v1 (rejected: the spec's US6 scenario 5 requires it).
- **Backfill**: Per the spec's assumption, the first run imports only entries the
  feed currently lists, with no pagination follow-up.

## Decision 10: Commenter export reuses admin user-export columns minus contact fields

- **Decision**: Build the CSV from the same column list the admin user export
  uses, with the email and IP columns removed, plus `comment_count` and
  `last_comment_at`. Restrict rows to readers who commented on the host's
  articles in the chosen period. Stream the response, capped at a fixed row
  limit; log the download in the staff action log (FR-040).
- **Rationale**: Matches the spec's "same columns as the admin user export"
  and the privacy rule in FR-036, which is enforced by excluding the columns, not
  by hiding them in the UI.
- **Open point for implementation**: If the admin export is an asynchronous job
  that emails a file, a host team download needs its own path. The plan chooses
  a synchronous capped download for v1; large periods will need a follow-up.

## Decision 11: Host page is a new Ember route; comment box stays in the ERB embed

- **Decision**: The host page is a new core Ember route reachable from the user
  menu ("Embedding"), built from ui-kit primitives and FormKit
  (`CLAUDE.md`, `docs/developer-guides/docs/03-code-internals/02-ui-kit.md`,
  `22-form-kit.md`). The comment box and comment list stay in the existing
  server-rendered embed. The embed's JavaScript (`public/javascripts/embed.js`)
  handles the handoff and posting.
- **Rationale**: The embed is deliberately light and framework-free for host
  pages. Moving it to Ember would change its loading cost, which SC-004 and
  SC-005 constrain. The host page is an authenticated app page, which fits Ember.
- **Alternatives considered**: An Ember embed app (rejected: bundle size on
  third-party pages and a larger SC-004 risk).

## Decision 12: Reporting metrics come from posts, not a new analytics table

- **Decision**: "Comments per article" and "active commenters, last 30 days" are
  queries over posts in the host's category (non-deleted, not the first post,
  created in the window). No new table.
- **Rationale**: Keeps the write path unchanged. Indexing needs review in
  implementation (see `data-model.md`).

## Open risks carried into tasks

1. Anonymous-cache leakage (Decision 6): must have a regression spec.
2. Guardian scope change (Decision 8): hot path, needs an N+1 check.
3. `FinalDestination` intranet allowance (Decision 9): security review gate.
4. `PostCreator` option semantics (Decision 7): verify before coding.
5. `secret_key_base` rotation invalidates stored keys (Decision 3): document.
