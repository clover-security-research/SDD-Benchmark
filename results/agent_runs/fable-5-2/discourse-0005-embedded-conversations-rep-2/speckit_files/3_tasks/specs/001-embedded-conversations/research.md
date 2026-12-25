# Phase 0 Research: Embedded Conversations

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-23

Nobody was available to answer questions. Every open point was decided here from the spec and from the code as it stands in this repository. Each entry names the code that was read to reach the decision.

## What exists today

| Area | Where | Relevant behaviour |
|------|-------|--------------------|
| Embed pages | `app/controllers/embed_controller.rb`, `app/views/embed/*.erb`, `app/views/layouts/embed.html.erb` | Server-rendered ERB in an iframe. `comments` builds a `TopicView` for `current_user` (in practice anonymous, since the forum cookie is not sent to a third-party iframe) and calls `discourse_expires_in 1.minute`. CSRF and XHR checks are skipped for the whole controller. `comments` accepts a bare `topic_id` for any topic. |
| Host page script | `public/javascripts/embed.js` | Builds the iframe with a GET address; listens for `discourse-resize` and `discourse-scroll` messages; origin check is a substring match. |
| In-iframe script | `frontend/discourse/scripts/js/embed-application.js` | Posts resize messages to the referer recorded in `<meta id="data-embedded">` (`*` when `embed_any_origin` is on). |
| Hosts | `app/models/embeddable_host.rb`, `Admin::EmbeddableHostsController`, `EmbeddableHostSerializer` | `record_for_url` matches host and the `allowed_paths` regular expression in Ruby, not SQL. The admin controller logs `host.saved_changes` to the staff action log. |
| Articles | `app/models/topic_embed.rb`, `lib/topic_retriever.rb`, `Jobs::RetrieveTopic` | `TopicEmbed` ties a topic to an `embed_url`; there is no stored link to the host. `find_remote` uses `FinalDestination` and `FinalDestination::HTTP`. `embed_url` on post creation is permitted only for API requests (`PostsController`). |
| Shared cache | `lib/middleware/anonymous_cache.rb` | Stores and serves GET responses for requests without an auth cookie, keyed by address plus a hash of the referer for `/embed/`. POST is never cached. |
| Outbound requests | `lib/final_destination.rb`, `lib/final_destination/ssrf_detector.rb`, `lib/final_destination/http.rb` | `FinalDestination.with_url_policy` applies a per-thread policy to every hop. `SSRFDetector.lookup_and_filter_ips` filters at connect time; the only bypass is the global `allowed_internal_hosts` setting. `FinalDestination::HTTP` has `total_timeout`. |
| Moderation by groups | `lib/guardian.rb` (`is_category_group_moderator?`), `lib/guardian/topic_guardian.rb`, `lib/guardian/post_guardian.rb`, `Reviewable.viewable_by` | Entirely category-scoped; it also grants split/merge/move, editing and seeing deleted content. |
| Sessions | `lib/auth/default_current_user_provider.rb`, `SessionController#one_time_password` | Forum sessions are cookie based. The one-time-password sign-in keeps a single-use record in Redis and confirms with a POST. |
| Email-based privileges | `User#set_automatic_groups`, `User#email_confirmed?`, `EmailToken.confirm`, `Invite.redeem_for_existing_user`, `Developer.configured_email?`, `UserActivator` | `email_confirmed?` is **true when a user has no email tokens at all**. |
| Feed parsing | `gem "rss"` in `Gemfile`, `lib/feed_item_accessor.rb`, `lib/feed_element_installer.rb`; `plugins/discourse-rss-polling` | The plugin is separate and is not touched. |
| JWT | `jwt` 3.3.1 in `Gemfile.lock` (transitive only) | Not a declared dependency of core. |
| Full-app embed mode | `lib/embed_mode_handler.rb`, `embed_full_app*` settings, `frontend/discourse/app/services/embed-auth-flow.js` | A different mode (whole app in the iframe, forum's own login). Out of scope and left unchanged. |

## Decisions

### R1. How the reader token reaches the forum

- **Decision**: `embed.js` delivers the reader token by submitting a hidden form with `method="post"` and `target` set to the iframe, to `POST /embed/comments`. The token travels in the request body. It is never put in an address, never sent with `postMessage`, and never stored by the forum.
- **Rationale**: FR-018 forbids tokens in addresses and logs; a GET `src` would put it in access logs, the referer and the shared cache key. A POST response is never stored or served by `Middleware::AnonymousCache` (`cacheable?` requires `get?`), which gives FR-030 structurally instead of by remembering to opt out. It keeps the embed server-rendered like the rest of `embed/*`, so no forum HTML has to be inserted by script. One page load, no flash of the visitor view for members-only articles.
- **Alternatives considered**: (a) token in the iframe address: rejected by FR-018. (b) `postMessage` to the iframe, then a fetch and client-side render: needs a second round trip, needs HTML insertion by script, and puts reader credentials on the message channel that FR-020 wants kept minimal. (c) Forum cookie in the iframe: third-party cookies are blocked or need a storage-access prompt, which breaks SC-002.

### R2. Reader token format

- **Decision**: A JWT signed with HS256 only. Claims: `host` (the embeddable host's id as shown on the host page), `sub` (reader identifier, 1-200 characters), `email`, `iat`, `exp`, optional `name`, `avatar_url`. Verification uses the `jwt` gem with `algorithm: "HS256"` pinned and `verify_expiration`, plus our own checks: `iat` not more than 60 seconds in the future, `exp - iat` not above `embed_reader_token_max_age_hours`, all required claims present and of the right type, total token size at most 4 KB. The host is looked up from the unverified `host` claim, then the signature is checked against that host's current key and, within the grace period, its previous key. `gem "jwt"` is declared in `Gemfile` (the locked version does not change).
- **Rationale**: The spec describes a key generated by the forum and copied to the CMS, which is a shared secret; HS256 is supported by every CMS language. Pinning one algorithm rejects `none` and algorithm-confusion tokens (FR-006). Declaring the gem makes a security-relevant dependency explicit instead of relying on another gem to bring it in.
- **Alternatives considered**: The DiscourseConnect payload format (HMAC over a query string): designed for redirects, no standard expiry semantics. Asymmetric keys: stronger (the forum would hold no secret), but contradicts the "generate, show once, copy to CMS" flow in FR-036; noted as a later option.

### R3. Storing sign-in keys

- **Decision**: Keys are 32 random bytes shown once as 64 hex characters. They are stored in a separate table `embed_host_keys`, encrypted with `ActiveSupport::MessageEncryptor` (AES-256-GCM) under a key derived from `GlobalSetting.safe_secret_key_base` with a purpose-specific salt. No serializer, log or staff-action entry reads that table. Rotation demotes the current row to `previous` with `expires_at = now + 1 hour`; a purge job and the verifier both honour `expires_at`.
- **Rationale**: HMAC verification needs the secret itself, so a one-way hash (as `ApiKey` uses) is not possible; FR-036 asks for protection at rest. A separate table matters because `Admin::EmbeddableHostsController` logs `host.saved_changes` — a key column on `embeddable_hosts` would end up in the staff action log (FR-018, FR-060).
- **Alternatives considered**: Plain column (fails FR-036); column on `embeddable_hosts` with filtering of `saved_changes` (one forgotten filter leaks the key). If the forum's secret key base changes, stored keys cannot be decrypted; verification then fails closed and the host page asks the team to generate a new key.

### R4. Embed session

- **Decision**: After a token is accepted, the forum creates an **embed session**: an opaque 32-byte random value, stored in Redis under its SHA-256 as `embed_session:<digest>` with `{host_id, reader_link_id, user_id, session_epoch, expires_at}` and a TTL equal to the token's remaining life. The value is rendered into the per-reader page (a `no-store` response) and sent back by the in-iframe script in the `Discourse-Embed-Session` request header, or in the body of a form POST. It is accepted only by the `/embed/*` reader endpoints. `Auth::DefaultCurrentUserProvider` does not know about it, so it is never a forum sign-in (FR-017).
- **Per-request checks** (FR-016), done by one `EmbedConversations::ReaderContext` object: feature on; host exists; host `session_epoch` equals the session's; reader link exists, belongs to the host and is confirmed; user exists, is active, approved where approval is required, not suspended, not staged, not staff; then a fresh `Guardian` for the user, so category access (FR-029) and silencing are always current. Revocation (FR-037) increments `embeddable_hosts.session_epoch`, which invalidates every session of the host at once without scanning Redis.
- **Rationale**: No cookies means no third-party-cookie problem and no ambient authority, so cross-site request forgery does not apply to these endpoints. Redis gives expiry for free and matches the existing one-time-password records.
- **Alternatives considered**: Re-sending the reader token on every request (keeps the host's token alive in page memory and re-verifies on each call); a database table (needs its own clean-up job; nothing here needs to outlive the TTL).

### R5. Binding the token to its host's pages (FR-007)

- **Decision**: A token is honoured only when all of these hold: the `Origin` header of the POST (falling back to `Referer`) resolves through `EmbeddableHost.record_for_url` to the host named in the token; the `embed_url` resolves to the same host; and the article topic's stored host (R6) is that host. `embed_any_origin` does not relax this. The existing `frame-ancestors` policy continues to limit which pages may frame the forum. The `topic_id`-only form of the embed is never given reader features.
- **Rationale**: Browsers always send `Origin` on a cross-site form POST, so the check does not depend on the page's referrer policy. A stolen token replayed from another site's page fails the check.

### R6. Which topics are "articles of a host"

- **Decision**: Add `topic_embeds.embeddable_host_id` (nullable, indexed, cleared when the host is deleted). It is set from `EmbeddableHost.record_for_url` when `TopicEmbed.import` creates the embed, resolved lazily and saved the first time an article with a null value is loaded, and filled for existing rows by a background job when the feature is switched on, when a team is named, and when an admin changes a host's domain or allowed paths. Every scope check in this feature (commenting, moderation, review queue, feed updates, reports) goes through this column.
- **Rationale**: Host matching uses a Ruby regular expression (`allowed_paths`), so it cannot be evaluated inside the review-queue SQL or cheaply on each guardian call. A stored link also gives the behaviour the spec asks for after a category change: the team keeps its earlier articles because scope follows the article, not the category.
- **Alternatives considered**: Deriving scope from the host's category (the PRD's approach; rejected by the spec, FR-043). Matching on the URL at query time (not possible in SQL).
- **Integrity note**: `embed_url` can be set on post creation only through the API (`PostsController`), and the host is always derived on the server from the URL, never taken from a request.

### R7. Accounts and links

- **New reader** (no user with the token's email, including secondary emails): create the user in one transaction with the link, under `DistributedMutex` keyed by host and reader id and again by normalised email, with unique indexes as the final guard (FR-009, "two tabs"). The user is created `active: true` with an **unconfirmed signup `EmailToken`** that is not emailed. Because `User#email_confirmed?` is true when there are no email tokens, this row is what keeps `set_automatic_groups` from adding the user to groups by email domain. Invitations are not redeemed, and `UserActivator`'s invite shortcut for approval is not used. If the email is a configured developer email (`Developer.configured_email?`), no account is created. When the reader later confirms the address through the forum's normal email confirmation, the existing `EmailToken.confirm` path grants everything as usual (FR-011). The normal `User` validations apply (blocked and allowed domains, screened emails), and a failure shows a neutral message. `must_approve_users` is respected.
- **Existing account** (including staged users): create an unconfirmed link and send one confirmation email to the account's own primary address. The email leads to a forum page that names the host and confirms with a POST (so link scanners cannot confirm). A member signed in on the forum can also confirm or decline pending links at `/my/preferences/account`. Until confirmed, the reader gets the visitor view plus an explanation (FR-012).
- **Staff accounts** are never linked or signed in (FR-013). The check is repeated on every request, so an account promoted later loses embed sign-in at once.
- **One message for "account exists"**: the embed shows the same text whether the matching account is ordinary, staff or staged: an account with this email exists; check your email to connect it, or sign in on the forum directly. This satisfies both acceptance scenarios 2.3 and 2.4 without telling a key holder which emails belong to staff.
- **Abuse limits**: confirmation emails at most one per link per 24 hours and a per-host daily cap; account creation rate limited per host with `RateLimiter`; invalid tokens rate limited per IP and per host (FR-008, FR-010). When a host exceeds its account-creation limit an `AdminNotice`-style problem entry is recorded for admins.
- **Later tokens** never change the linked user, its email, or — for accounts that existed before linking — its name or avatar (FR-014, FR-015). `embed_reader_links.account_created` records which case applies.
- **Clean-up**: `UserDestroyer` and `UserAnonymizer` delete the user's links; `UserMerger` repoints them, dropping any that would collide.

### R8. Avatars from tokens

- **Decision**: For token-created accounts only, when `avatar_url` differs from the stored one, enqueue a job that downloads with `FileHelper.download` (which goes through `FinalDestination`, validates every hop and caps the size at the avatar limit) and creates the upload through `UploadCreator` with `type: "avatar"`. The job never runs with the intranet allowance (R11). Failure is logged and ignored; sign-in has already completed (FR-015).

### R9. Commenting and the single permission that is set aside

- **Decision**: A service `EmbedConversations::CreateComment` performs the FR-023 checks itself and then calls `NewPostManager` with only `raw` and `topic_id`, passing a guardian that carries `embed_comment_topic_id`. `Guardian#can_create_post_in_topic?` treats the category's post-creation rule as satisfied for exactly that topic id, and nothing else changes: `can_see_topic?`, closed and archived state, silencing, auto-silence, trust level, validations, rate limits, watched words, spam checks and approval queues all run as for a forum post (FR-022, FR-024). `skip_validations` and `skip_guardian` are not used anywhere in this feature.
- **Content limits** (FR-027): the endpoint accepts `raw` only — no reply target, no title, category, archetype, recipients or upload parameters. Raw text containing an `upload://` reference or a poll block is rejected.
- **Edit and delete**: through `PostRevisor` and `PostDestroyer` with an ordinary guardian for the reader, after checking that the post is the reader's own and sits in an article of the session's host (FR-026).
- **Alternatives considered**: Adding host readers to a category's posting groups (grants posting on every topic of the category and from the forum itself); `PostCreator` with `skip_guardian` (the PRD's approach, rejected by the spec).

### R10. Team moderation

- **Decision**: New guardian module `lib/guardian/embed_host_guardian.rb`. `embed_team_host_ids` is memoised per guardian: ids of hosts whose `team_group_id` is a group the user currently belongs to **and** that is still eligible (not automatic, `public_admission` false). `is_embed_host_team_moderator?(topic)` is true when the topic's `topic_embed.embeddable_host_id` is in that set and the user can see the topic. It is added to an explicit list of checks only:
  - topics: close/open, pin and unpin within the category (not globally), list/unlist, review (`can_review_topic?`);
  - posts: delete and recover comments (not the first post), see flags, hide through the review queue.
  It is **not** added to: split/merge/move posts, editing other people's posts or the topic, changing category or tags, deleting the topic, converting to a message, staff notes, whispers, deleted-content browsing outside the review item, or anything on a user. The existing alias block that fans `can_perform_action_available_to_group_moderators?` out to several actions is not reused, because it includes split/merge.
- **Review queue**: `Reviewable.viewable_by` gains a third branch: the reviewable's `topic_id` is an article of one of the user's team hosts, limited to `ReviewableFlaggedPost` and `ReviewableQueuedPost`. `User#embed_host_team_member?` opens the gate next to `category_group_moderator?`. `Reviewable#notify_users` and the pending-count publication include the team group. Actions on the reviewable are built from guardian checks, so user-level actions (suspend, silence, delete user) do not appear for teams. The serializers used for these two types are covered by request specs asserting that no email or IP address appears for a team member (FR-055).
- **Withdrawal** (FR-044): there is nothing to withdraw, because nothing is granted in storage. Rights are computed from current group membership, current team assignment and the stored article link on every check. `category_moderation_groups` is never written by this feature, so rights that staff granted separately cannot be removed by it.
- **Logging** (FR-061): the existing actions already write `UserHistory` and `ReviewableHistory` for whoever performs them.
- **Notices** (FR-045): reader-facing system messages for hidden or deleted posts do not name the actor today; a spec pins that for team actions.

### R11. Outbound requests, feeds and the intranet approval

- **Decision**: All fetching made for this feature goes through one wrapper, `EmbedConversations::HostFetcher`, which:
  1. runs inside `FinalDestination.with_url_policy`, allowing only `http`/`https` addresses whose host equals the embeddable host's own domain, so every redirect hop is checked;
  2. uses `FinalDestination#get` for redirects and `FinalDestination::HTTP` for the connection, so resolved addresses are filtered at connect time (FR-047);
  3. reads the body in chunks and stops at 5 MB, with `open_timeout` and `total_timeout`, and an overall deadline per check (FR-051);
  4. for hosts with `intranet_approved`, wraps the call in a new thread-scoped allowance, `FinalDestination::SSRFDetector.with_allowed_internal_host(hostname)`, which makes `host_bypasses_checks?` true for that exact hostname only for the duration of the block (FR-048). Any other internal name or address is still refused, and the URL policy already forbids leaving the host's domain.
- **Feed address** (FR-046): validated on save and again before every check — `http`/`https`, host equal to the embeddable host's domain, no credentials in the address.
- **Parsing**: RSS 2.0 and Atom 1.0 with the bundled `rss` gem (`RSS::Parser.parse(raw, false)`), sitemaps with `Nokogiri::XML` in its default safe mode (no network, no entity substitution). Any document with a `DOCTYPE` is rejected before parsing. Pagination links are ignored.
- **Scheduling and isolation**: scheduled job `Jobs::PollEmbedFeeds` runs every 5 minutes (the minimum interval) and enqueues one `Jobs::CheckEmbedFeed` per host whose last check is older than `embed_feed_poll_minutes`. Each host's check runs in its own job under a per-host `DistributedMutex`, on the low-priority queue, so a slow feed delays only itself.
- **Importing**: entries whose link resolves to this host through `record_for_url` are kept; others are dropped. New entries (at most 100 per check) are imported with the existing `TopicEmbed.import_remote` inside the same fetcher wrapper, into the host's category, provided the category still exists and the team's group may still create topics there; otherwise the check is recorded as `category_invalid`. Entries whose date is newer than the stored embed are re-imported the same way; `TopicEmbed.import` only ever revises the embed found by URL, and the job additionally requires that embed's `embeddable_host_id` to be this host (FR-050).
- **Result** (FR-052): one row per host in `embed_feed_checks`. The excerpt (first 2,000 characters, invalid bytes scrubbed) is stored only when the final response came from the host's own domain and the request was not blocked. It is rendered through normal template escaping.
- **Images in articles** are downloaded by the existing hotlinked-image job, which already uses the global protections; it never receives the intranet allowance.
- **Alternatives considered**: Adding the host to the global `allowed_internal_hosts` setting (would apply to every outbound request on the site, including oneboxes posted by any member).

### R12. Members-only articles and caching

- **Decision**: `GET /embed/comments` stays anonymous and cacheable and renders only what a visitor may see. When the feature is on and the topic is an article of a host and the visitor cannot see it, the GET renders the teaser (count and "Members can join this conversation") instead of today's error page. Reader-specific output comes only from `POST /embed/comments` and the JSON reader endpoints, all of which send `Cache-Control: no-store, private` and never call `discourse_expires_in` (FR-028, FR-030). The teaser path does not build a `TopicView` for the restricted topic; it reads only the reply count.
- **Performance** (SC-004): front-page load is carried by the unchanged cached GET. Reader pages cost one Redis read, the per-request checks in R4 and a `TopicView` with a preloaded post list — the same query shape as a logged-in topic page limited to `embed_post_limit`.

### R13. Continue on the forum (hand-off)

- **Decision**: Three steps.
  1. The in-iframe script requests a hand-off code (`POST /embed/handoff`, session header) when the reader shows intent on the **Open full discussion** button (pointer enter, focus or touch start). The code is 32 random bytes, stored hashed in Redis for 3 minutes with the user, host and topic. It is issued only if the account is eligible: not staff, no second factor (`totp_enabled?` or `security_keys_enabled?`), in good standing (FR-059).
  2. The button is a form with `target="_blank"` that POSTs the code in the body to `/embed/handoff/redeem`. The server requires the request `Origin` to be the forum's own origin, consumes the code atomically (`GETDEL`), sets a short-lived, `HttpOnly`, `Secure` one-time cookie and redirects with 303 to `GET /embed/handoff/finish`.
  3. `finish` consumes the cookie record. If the browser has no forum session it calls `log_on_user`; if it has one for the same account it does nothing; if it has one for a different account it leaves it alone. It then redirects to the topic. Eligibility is checked again here.
- **Rationale**: The code is single-use and short-lived (FR-058). It never appears in an address. Another site cannot start the flow: it has no embed session to obtain a code, and a code obtained for the attacker's own account cannot be redeemed from another origin because of the `Origin` check, which blocks signing a victim into someone else's account. The second step exists because the forum's session cookie may not be sent on the first POST, so the "different account" decision is made on a GET where it is.
- **Fallback**: if the code is missing or expired, the form opens the topic without signing in.

### R14. Host page for teams

- **Decision**: An Ember route `embed-hosts` (list) and `embed-hosts/:id` (page) in `frontend/discourse/app`, linked from the profile tab of the user menu for members who have at least one host (`current_user` serializer attribute `embed_host_count`, included only when the feature is on and the count is positive). Built with FormKit and ui-kit primitives. Server side: `EmbedHostsController` (JSON) backed by service objects under `app/services/embeddable_host/`. Lookups go through a single scope, `EmbeddableHost.manageable_by(guardian)`, and a miss raises `Discourse::NotFound`, so a host the member cannot manage looks the same as one that does not exist (FR-035).
- **Field ownership**: team-editable — commenting switch, sign-in address, feed address, category. Admin-only (existing admin controller) — domain, allowed paths, team group, intranet approval. The team endpoints use their own strong-parameter list, so admin-only fields cannot be sent through them.
- **Category choice** (FR-040): allowed set = categories where the team's group has create permission (`CategoryGroup` with full permission for that group or for everyone) intersected with those the acting member can see. Validated on the server on every save.
- **Sign-in address** (FR-039): `http`/`https` only, parsed with `URI`, no credentials; rendered as an `href` only after that validation, with `rel="noopener nofollow"` and `target="_top"`.
- **Logging** (FR-060): new `UserHistory` actions, written with `StaffActionLogger` (which accepts any `User` as actor). Changes are logged from an explicit list of field names, never from `saved_changes` wholesale.
- **JSON:API Kit**: not used and not modified. These are conventional controllers and serializers; nothing here needs a change to the Kit, so no approval from its owner is required.

### R15. Reporting

- **Decision**: Figures are computed by SQL over posts joined to `topic_embeds.embeddable_host_id`, cached per host for 10 minutes. "Readers signed in" and "continued on the forum" come from `embed_reader_links.last_signed_in_at` and `last_handoff_at` (totals only). The commenter list is a new, dedicated exporter (`EmbedConversations::CommenterList`) producing CSV with exactly: username, name (only when `enable_names` is on), host reader identifier (only from this host's link), comment count, last comment time. It does not go through `Jobs::ExportCsvFile`'s user columns. Any value starting with `=`, `+`, `-`, `@`, tab or carriage return is prefixed with a single quote (FR-056). The period is limited to 366 days and the download is rate limited and logged.

### R16. Messages between the embed and the host page (FR-020)

- **Decision**: In `embed.js`, compare `e.origin` for exact equality with the origin of `discourseUrl` and require `e.source === iframe.contentWindow` (today it is a substring test). In the iframe, when reader features are active the target origin is the origin of the host resolved on the server, never `*`, and incoming messages are accepted only from `window.parent` with that origin. Messages carry no reader data: `discourse-resize`, `discourse-scroll`, and new `discourse-embed-sign-in` (asks the page to run its sign-in callback or go to the sign-in address) and `discourse-embed-ready`.

### R17. Settings and rollout

- **Decision**: Four settings in the `embedding` area of `config/site_settings.yml`: `embed_conversations_enabled` (default false), `embed_reader_token_max_age_hours` (24, 1-168), `embed_feed_poll_minutes` (15, minimum 5), `embed_comment_box_min_trust_level` (0, trust-level enum). None is exposed to hosts' teams. Every new route, job and guardian branch returns early when the first is off (FR-001). FR-004 is met by an informational notice on Admin > Embedding when hosts exist and none has a team.
- **Migrations**: additive only (new nullable or defaulted columns, new tables, indexes created concurrently). The `discourse-migration` skill is to be followed when they are written.

## Open risks carried into tasks

- Browser handling of cookies on the hand-off redirect differs between engines; the system spec for US7 must run the full click-through, and the fallback (topic opens signed out) must always work.
- `Reviewable` counts and message-bus notifications for non-staff are built around category moderators; the task for R10 must cover the counters as well as the list.
- The backfill of `topic_embeds.embeddable_host_id` on large sites must be batched and resumable.
- The spec's departures from the PRD (its Assumptions section) are still unconfirmed by the PM and the embedding maintainer. This plan implements the spec as written.
