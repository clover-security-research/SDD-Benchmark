# Research: Embedded Conversations

**Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Every decision below was made from the code in this repository. Nobody was available to confirm any of them. The PRD is not in the repository, so [R16](#r16-names-the-prd-fixes) lists names that must be checked against it.

## What exists today

| Area | Current behaviour | Consequence |
|---|---|---|
| Comments page | `EmbedController#comments` renders ERB (`app/views/embed/comments.html.erb`) in an iframe made by `public/javascripts/embed.js`. The page script is `frontend/discourse/scripts/js/embed-application.js`. No Ember. | The comment box is plain HTML and JS. |
| Full-app embed | `embed_full_app` redirects the iframe to the Ember topic page and relies on cookies. | Unchanged and outside this feature. |
| Page cache | `Middleware::AnonymousCache` keys on URL, `Referer`, locale, theme and so on, and only skips requests with an *auth cookie* or API key. | A reader identified any other way on a GET would be served, or could store, the shared copy. |
| Host lookup | `EmbeddableHost.record_for_url` compares the hostname, then a Ruby regexp on the path, with no defined order. | Article ownership cannot be computed in SQL today. |
| Moderation | Guardian and `Reviewable.viewable_by` grant rights by `category_id`. | Host rights need a separate, topic-based rule. |
| Outbound fetching | `FinalDestination` and `FinalDestination::HTTP` filter addresses at connect time. `SSRFDetector.host_bypasses_checks?` exempts the forum's own hostname and `allowed_internal_hosts`. | Feeds chosen by non-staff must not get that exemption. |
| Feed import | Only in the optional `discourse-rss-polling` plugin. | Core cannot depend on it. |

## R1. Core or plugin

- **Decision**: Build in core, under an `EmbeddedConversations` namespace, extending `EmbeddableHost` and `TopicEmbed`.
- **Rationale**: Embedding, the guardians, the review queue and the anonymous cache are all core, and each needs a change that plugins cannot make cleanly.
- **Alternatives considered**: A bundled plugin. It would have to monkey-patch guardian and cache methods where a mistake leaks restricted content.

## R2. Feature switch

- **Decision**: One ordinary site setting, `embedded_conversations_enabled`, default `false`. Every entry point asks `EmbeddedConversations.enabled?`.
- **Rationale**: FR-057 asks for one admin setting that is off by default.
- **Alternatives considered**: An upcoming change. These can be enabled per group and are switched on automatically as their status advances. Visitors in an iframe have no group, and the feature must stay off until an admin chooses it.

## R3. Deciding which host an article belongs to

- **Decision**: Store the answer in `topic_embeds.embeddable_host_id`, computed from `embed_url` by `record_for_url`, which gains `ORDER BY id` so overlapping entries resolve predictably.
  - When a host is created, deleted, or changes hostname or paths, the same transaction sets the column to null for every article of the entries that share the old or new hostname. A job then reassigns them in batches.
  - A single-article request that finds null computes and saves the value at once. Null grants nothing.
  - Both writers take a transaction-level advisory lock on the hostname, so an old answer cannot be saved after a change.
  - Turning the feature on enqueues the same job for existing articles.
- **Rationale**: Tokens, team rights, the review queue, reports and feeds all need the same answer, and the last four need it in SQL. Rights disappear immediately on a change and return when the job confirms them.
- **Alternatives considered**: Matching on each request (cannot filter the review queue in SQL); a data migration (it would have to run application regexps, which the migration rules forbid).

## R4. Token format and signing keys

- **Decision**: JWT with `HS256` only, verified with the `jwt` gem. The gem is already locked through other gems and is added to the `Gemfile` as a direct dependency. Keys are 32 random bytes shown as hex, stored in `embeddable_host_keys` encrypted by `ActiveSupport::MessageEncryptor` (AES-256-GCM) with a key derived from `Rails.application.secret_key_base`.
- **Rationale**: Every publisher platform has a JWT library. An HMAC key must be recoverable, so it is encrypted and not hashed. `DiscourseWorkflows::FormTriggerToken` already uses this encryptor pattern. A separate table keeps ciphertext out of the host's serializer, `saved_changes` and staff log.
- **Consequences**: If `secret_key_base` changes, for example after a restore on another server, stored keys cannot be read. Tokens are then refused and the host page asks for a new key.
- **Alternatives considered**: RS256 (safer for the forum, harder for hosts to set up, and still trusts the host for identity); the DiscourseConnect payload format (no expiry or audience); plaintext site settings (FR-036 forbids it).

## R5. Embed session

- **Decision**: A stateless, encrypted `session_token` value returned after the token is verified. It holds the token's SHA-256, host id, reader link id, the host's `session_epoch` and the token's expiry. The page keeps the token and session in memory and sends both, in the request body, on every call. Every call reloads the link, user, host and topic.
- **Rationale**:
  - A stolen session is useless without the token, and no cookie is involved (FR-001, FR-013).
  - Sessions outlive ordinary rotation because the signature is not checked again (FR-037). Raising `session_epoch` ends them all on revocation.
  - Nothing is stored per page view. At 40,000 views a minute, a Redis entry living 24 hours for each view would reach tens of millions.
- **Alternatives considered**: Redis sessions (above); a partitioned cookie (browser support varies, and cookies would mix with forum sessions); sending only the token (sessions would end when the previous key lapsed).

## R6. Reader requests are never GET

- **Decision**: All signed-in calls are `POST`, `PUT` or `DELETE` under `/embed/reader/`, in a new `EmbedReadersController`. It overrides `current_user` to return nil, ignores forum cookies, never calls `discourse_expires_in`, sends `Cache-Control: no-store`, and rejects an `Origin` other than the forum's own.
- **Rationale**: `AnonymousCache#cacheable?` requires a GET, so these responses cannot be stored in or served from the shared cache. Values stay out of addresses and access logs. CSRF does not apply because no ambient credential is used. `reader_token` and `session_token` are hidden in logs by the existing `token` parameter filter.
- **Alternatives considered**: GET with a custom header, which the cache would treat as anonymous and answer with the public copy.

## R7. One shared list, personal parts added separately

- **Decision**: `GET /embed/comments` stays the only shared page and is rendered as an anonymous visitor when commenting is on.
  - **Article a visitor can read**: the list, plus an empty, hidden comment box. The page script calls `POST /embed/reader/session` and fills in the account name and edit controls.
  - **Recorded article a visitor cannot read**: count and teaser only, with no `<title>`. A permitted reader receives the list as HTML in the session response.
  - **Anything else**: today's error.
  - The list HTML is cached in `Discourse.cache` for one minute per topic and locale, behind a lock, so one process renders while others serve the previous copy. The anonymous permission check runs before that copy is read.
  - After a comment, the public list is rendered once, replaces the shared copy and is returned. Restricted lists are rendered per request and never cached.
  - The session response also returns the list when the reader commented in the last two minutes, so a reload cannot hide their own comment.
- **Rationale**: Meets FR-023 to FR-028 and SC-004. The list cache is needed as well as the page cache because the page key includes the full `Referer`, so campaign parameters currently cause repeated renders.
- **Login-required forums**: treated like a restricted article. For hosts with commenting on, the login redirect is skipped and visitors get the teaser. Otherwise the feature could never work on such a forum.
- **Existing readers with forum cookies**: hosts with commenting off keep today's behaviour exactly (FR-058).

## R8. Permission changes and the one-minute page cache

- **Decision**: Add an `embed_access_epoch` segment to the `/embed/` part of the anonymous cache key, next to the existing referer segment. It is a `DistributedCache` value raised when category permissions, an article's category, archetype or deletion state, `login_required`, the feature switch or a host's settings change.
- **Rationale**: FR-025 requires access to be re-evaluated on every load. Without this, an article moved to a private category would stay public for up to a minute. These events are rare, so the cost is negligible. Propagation takes milliseconds over MessageBus.
- **Alternatives considered**: No page cache (every view reaches Rails); accepting one minute (breaks FR-025 for restricted content).

## R9. Creating and linking accounts

- **Decision**:
  - One `DistributedMutex` per host and reader id, a second per email, and a unique index on `(embeddable_host_id, reader_id)`.
  - New accounts are saved `active: true` with their signup `EmailToken` left unconfirmed. `User#email_confirmed?` is therefore false and `set_automatic_groups` adds no email-domain groups. Any later email login or password reset confirms the address through the existing path.
  - Creation is refused when `allow_new_registrations` is off, `invite_only` is on, `SpamHandler.should_prevent_registration_from_ip?` says so, or model validation fails (blocked domains, screened emails). With `must_approve_users`, the account is created unapproved and `create_reviewable` runs. Approval by email domain is not applied, because the email is unproven.
  - Emails in `Developer.configured_email?` are treated like staff, because such an account becomes admin at its first login.
  - Matching includes secondary and normalised emails, so a variation of a member's address does not create a second account.
- **Rationale**: Uses existing account rules and adds no second definition of "confirmed".
- **Alternatives considered**: Staged users (they cannot be mentioned or log in normally, and count differently); `active: false` (blocked from posting); reusing `DiscourseConnect#lookup_or_create_user` (links on email and can set admin and groups).

## R10. Connecting an existing account

- **Decision**: `embed_connection_requests` holds a hashed, single-use token that expires in one hour. The embed opens `/embed-connections/:token` on the forum in a new tab. The page names the host and what is allowed.
  - A browser signed in to the matching account confirms with a button.
  - Any other browser can request an emailed link, which carries a *different* secret. Opening it shows the same confirmation page.
  - Only a CSRF-protected POST completes the link. A GET changes nothing, so mail scanners cannot approve.
  - The page keeps `X-Frame-Options`, so it cannot be framed.
  - Staged accounts can be connected only by email, which also claims them. Inactive, suspended and staff accounts cannot be connected.
- **Rationale**: A key holder can create the request but cannot sign in or read the email. The embed never says which account matched. Staff, developer and unusable accounts give one shared answer, so the reply does not identify staff.
- **Alternatives considered**: `EmailToken` with a new scope. Confirming one activates the user and sets the email, which is more than approval should do.

## R11. Waiving only the category reply rule

- **Decision**: `EmbeddedConversations::CommentGuardian < Guardian` overrides only the category clause of `can_create_post_in_topic?`, and only for one topic. `NewPostManager#default_handler` uses `args[:guardian]` when present, as `PostCreator` already does. Before that, the service checks that the topic is a regular, open, unarchived article of the host.
  - A held comment records its host in the reviewable payload. Approval already uses `skip_guardian`, so it is not blocked by the category rule, and the resulting post gets its `embed_comments` row.
- **Rationale**: `skip_guardian` or `skip_validations` would also drop silencing, suspension, archive or content checks (FR-019).
- **Trust level 4 and moderators of a category** may reply in closed topics on the forum. FR-018 requires an open topic, so the embed refuses them too.

## R12. Host team rights

- **Decision**: One guardian method, `can_moderate_embed_article?(topic)`: feature on, regular topic, an article of a host whose team includes the user, and `can_see_topic?` true. It is added to a named list of permissions in [contracts/permissions.md](./contracts/permissions.md) and nowhere else. `Reviewable.viewable_by`, `can_see_review_queue?` and `NotifyReviewable` get the equivalent SQL. It does not depend on `enable_category_group_moderation`.
- **Rationale**: Several existing methods share one alias, `can_perform_action_available_to_group_moderators?`, which also covers archiving, splitting, merging and staff notes. Extending the alias would grant all of them. Extending `is_category_group_moderator?` would also allow editing others' posts and moving topics (FR-044).
- **Found while reading**: `PostMerger` relies only on `can_moderate_topic?` and rewrites other people's posts, so it needs its own exclusion. `take_action` on flags is staff-only today and is the only way to hide an unflagged post, so it is extended for articles. `ReviewableQueuedPost` lets reviewers edit held text, so its editable fields are withheld from host teams.

## R13. Continuing on the forum

- **Decision**: **Open full discussion** submits a small form to `POST /embed/reader/continue` with `target="_blank"`. The server stores a random reference in Redis for five minutes and redirects to `GET /embed-continue/:ref`, which uses it once.
  - Same account signed in: redirect to the topic.
  - No session: the topic opens with a prompt offering an emailed login link or usual sign-in. If the topic is not public, the login page shows the prompt. The suggestion is kept in `server_session`.
  - Different account: the topic opens with a notice naming the active account, and nothing is replaced.
  - The emailed link uses the existing `email_login` token, page and second-factor check. It carries the topic id, so it returns there even in another browser.
- **Rationale**: A form submission is not blocked as a pop-up. The reference holds no authority, and a session is only ever created by existing login code.
- **Alternatives considered**: `window.open` after a request (blocked by Safari); a login token in the link (FR-031).

## R14. Feed checks

- **Decision**: A scheduled job runs every minute, claims hosts that are due by moving `next_check_at` in one update, and enqueues one low-priority job per host.
  - The download goes through `FinalDestination#get`, counts decompressed bytes, stops at 5 MB and has a 30-second total limit. The whole check stops after four minutes or 100 new entries.
  - Parsing uses `Nokogiri::XML` with `NONET`, no entity substitution and no DTD loading. Documents that declare entities are refused. RSS 2.0, Atom 1.0 and `<urlset>` are supported; a sitemap index is reported as unsupported.
  - Each entry has a `source_digest`: title, content and dates for feeds, `lastmod` for sitemaps. Unchanged entries need no request. For new or changed entries the link is resolved, and both the link and the final address must resolve to *this* host.
  - Imports use `TopicEmbed.import`, under a mutex on the normalised address that `TopicRetriever` also takes, so a first visit and a feed check cannot both create a topic.
- **Rationale**: The plugin's fetcher uses `RSS::Parser`, has no size limit, and does not read sitemaps. Per-host jobs keep a slow host from delaying others (FR-048).
- **Alternatives considered**: Moving the plugin's code into core. It has different ownership rules (admin feeds, any category) and its own settings.

## R15. Private networks

- **Decision**: `FinalDestination.with_address_policy(policy)`, a block-scoped policy next to the existing `with_url_policy`, read by `SSRFDetector.lookup_and_filter_ips` and `validate_uri_format`.
  - **Every host-controlled fetch** (feed, article, article image, reader avatar) runs under a strict policy that removes the usual exemption for the forum's hostname and `allowed_internal_hosts`.
  - **Intranet hosts** may also reach private addresses, only when the hostname and port equal the host entry's. Every redirect and every connection is checked again.
  - **Never allowed**: loopback, link-local, unspecified and multicast addresses, known metadata addresses including `fd00:ec2::254` and `100.100.100.200`, `blocked_ip_blocks`, and any address of the forum server's own interfaces or hostname.
  - The operator permits this with a global setting, `allow_intranet_embeddable_hosts`, default `false`. Self-hosted operators set `DISCOURSE_ALLOW_INTRANET_EMBEDDABLE_HOSTS=true`. Without it the mark has no effect, even if already stored.
  - For images, `PullHotlinkedImages` uses the policy only for the article's first post.
- **Rationale**: Checks made at connection time are the only ones that hold against DNS changes. Adding hosts to `allowed_internal_hosts` would open them to every user's links.
- **Also needed**: `ContentSecurityPolicy` allows framing only by `https://` hosts. Many intranet blogs use plain HTTP, so intranet hosts also add an `http://` entry to `frame-ancestors`.

## R16. Names the PRD fixes

The specification says these follow the PRD, but only the page address and list columns are quoted in it. The names used in this plan are provisional. **Compare them with the PRD before release, because hosts will code against them.**

| PRD section | Provisional names |
|---|---|
| §9.1 token claims | `host`, `sub`, `email`, `name`, `avatar_url`, `iat`, `exp` |
| §9.2 embed options | `readerToken`, `onSignIn` |
| §11 settings | `embedded_conversations_enabled`, `embedded_conversations_max_token_lifetime_hours`, `embedded_conversations_feed_interval_minutes`, `embedded_conversations_min_trust_level` |
| §12 log entries | listed in [data-model.md](./data-model.md#staff-action-log) |

Claims, options and log names are each defined in one place, so a rename is a small change before release.

## R17. Host pages and forms

- **Decision**: Ember routes `/embed-hosts/:id` in the main app, not the admin bundle, because team members are not staff. Forms use FormKit and tables use `d-table`. JSON endpoints live in `EmbedHostsController` and use `Service::Base` services. Hosts are listed in the user menu's profile tab from a `current_user` attribute.
- **Comment box**: a textarea with server-rendered translated strings. ui-kit and FormKit are Ember components and cannot be used in the classic embed page. Loading the Ember app there would also put SC-002 and SC-003 at risk.

## R18. Commenter list

- **Decision**: A streamed CSV response from the host page, limited to a 366-day range. Values starting with `=`, `+`, `-`, `@`, tab or carriage return get a leading apostrophe. The query selects only the six columns.
- **Rationale**: The existing `ExportCsvFile` job sends a private message with a stored upload, which leaves a copy that outlives team membership.
- **Reader id**: taken from the live link, so it is blank for forum-only commenters and for members who removed the connection.

## R19. Account merges and anonymising

- **Decision**: Merging deletes the source account's links and does not move them. Anonymising or deleting an account deletes its links and pending requests.
- **Rationale**: Moving a link would give a host access to an account whose holder never approved it.
