# Phase 0 Research: Embedded Conversations

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-23

Nobody was available to answer questions during planning. Every open point was decided here, from a read of the codebase at `b69b9c02e63`. Decisions that product, the embedding maintainer or a code owner should confirm are collected in [Decisions to confirm](#decisions-to-confirm) at the end.

Each entry gives the decision, why, and what else was considered. Paths are relative to the repository root.

## Findings that shape the design

These facts about the current code were not obvious from the spec and drive several decisions below.

| # | Finding | Where |
|---|---|---|
| F1 | `topic_embeds` has no link to `embeddable_hosts`. The host is found at run time by matching the URL against `host` + the `allowed_paths` regexp. "An article of host X" cannot be expressed in SQL today. | `app/models/topic_embed.rb`, `EmbeddableHost.record_for_url` |
| F2 | The classic embed (`/embed/comments`) is server-rendered ERB plus a small vanilla script. There is no form, no parent → iframe message channel and no CSRF token. Replying inside an iframe exists only in "full app" mode, which depends on forum cookies. | `app/views/embed/comments.html.erb`, `public/javascripts/embed.js`, `frontend/discourse/scripts/js/embed-application.js` |
| F3 | The classic embed renders with the cookie-based `current_user` and marks the response cacheable for one minute. | `EmbedController#comments` |
| F4 | The anonymous cache stores a response only when the action calls `discourse_expires_in`; it never looks at `Cache-Control`. The lookup runs before the application and keys on the full request URI (plus a Referer hash for `/embed/`). | `lib/middleware/anonymous_cache.rb` |
| F5 | There is no way to allow one named internal hostname for one fetch. The only bypass is the site-wide `allowed_internal_hosts` setting, and a bypassed hostname skips all address filtering, including `blocked_ip_blocks`. `FinalDestination.with_url_policy` can only deny. | `lib/final_destination/ssrf_detector.rb` |
| F6 | Feed polling was removed from core in favour of the bundled `discourse-rss-polling` plugin. Core still has `FeedItemAccessor` and the `rss` gem. Nothing in the tree parses remote sitemaps. | `lib/feed_item_accessor.rb`, `Gemfile` |
| F7 | `FinalDestination#validate_uri` rejects non-standard ports and IP-literal hosts, but `EmbeddableHost#host` accepts both. | `lib/final_destination.rb`, `app/models/embeddable_host.rb` |
| F8 | Category group moderation is one predicate (`is_category_group_moderator?`) consulted in about 30 places, and several topic abilities are aliases of a single method. No plugin modifier exists on any moderation or review path, and there is no topic-level moderator concept. | `lib/guardian/topic_guardian.rb`, `lib/guardian/post_guardian.rb` |
| F9 | `Reviewable.viewable_by` returns nothing for a user who is neither staff nor a category group moderator, and review notifications hard-code category moderation groups. | `app/models/reviewable.rb`, `app/jobs/regular/notify_reviewable.rb` |
| F10 | Reviewers who are not staff already get no email or IP address, but `FlaggedUserSerializer` gives every reviewer flag statistics, silence and suspension counts and allowed custom fields. | `app/serializers/flagged_user_serializer.rb` |
| F11 | The category "create post" permission is applied to replies in exactly one place, but the method that contains it (`can_create_post?`) is reused by edit, move and topic-edit checks. `NewPostManager` builds its guardian from the user and ignores any guardian passed in. | `lib/guardian/post_guardian.rb:523-533`, `lib/new_post_manager.rb:131,164` |
| F12 | A newly created user has an unconfirmed sign-up email token, so `email_confirmed?` is false and email-domain group membership is not granted. A `SingleSignOnRecord` with a matching email makes `email_confirmed?` true. | `app/models/user.rb:1461-1464,1798-1815` |
| F13 | `log_on_user` performs no checks of its own. Suspension, activation, approval and second-factor checks are done by each caller. `must_approve_users` is not enforced by the posting guardian. | `lib/auth/default_current_user_provider.rb`, `SessionController` |
| F14 | Core has no reversible encryption for model columns. API keys are one-way hashes (unusable for HMAC); webhook secrets are stored as plain text. | `app/models/api_key.rb`, `app/models/web_hook.rb` |
| F15 | `jwt` is in `Gemfile.lock` only as a dependency of other gems. Core never decodes a JWT. | `Gemfile.lock` |
| F16 | Topics can be created with an `embed_url` through the API by any account an admin has issued an API key for. This is how publisher integrations create article topics ahead of the first visit. | `PostsController#create_params` |
| F17 | The asynchronous CSV export is limited to staff entities, a fixed argument list and delivery by personal message. One synchronous `send_data` CSV exists in core. | `ExportCsvController`, `Admin::WatchedWordsController` |
| F18 | The PRD is not in the repository. The spec treats its §9.1 (reader token) and §9.2 (embed script options) as given contracts, but their text was not available. | — |

## R1. Where the feature lives

- **Decision**: Build it in core, next to the existing embedding code, behind one site setting.
- **Rationale**: Every touch point is core: `EmbeddableHost`, `TopicEmbed`, `EmbedController`, `Guardian`, `Reviewable`, `public/javascripts/embed.js`. The moderation scope (R11) needs changes inside guardian and review code that have no plugin extension points (F8, F9).
- **Alternatives considered**: A bundled plugin — rejected because it would need new modifiers on about 20 guardian and review methods first, which is more core surface than the feature itself. Extending `discourse-rss-polling` for feeds — rejected, see R14.

## R2. Feature switch and settings

- **Decision**: A plain site setting `embedded_conversations_enabled` (boolean, default `false`, `client: true`, area `embedding`). Site settings are admin-only already. Three dependent settings: `embedded_conversations_max_reader_token_lifetime_hours` (default 24, min 1, max 168), `embedded_conversations_feed_polling_interval_mins` (default 15, min 5, max 1440), `embedded_conversations_min_trust_level` (trust-level enum, default 0). The operator permission for intranet hosts is a `GlobalSetting`, `allow_embedded_intranet_hosts` (default `false`), set only through the `DISCOURSE_ALLOW_EMBEDDED_INTRANET_HOSTS` environment variable.
- **Rationale**: FR-001 asks for a permanent, site-wide, admin-only switch. FR-048 needs something an admin cannot change from the UI; `GlobalSetting` is the established operator-only gate (`allow_impersonation`, `allowed_theme_repos`).
- **Alternatives considered**: The upcoming-changes framework — it targets gradual, per-group roll-outs that end as permanent; it does not fit an opt-in feature and its skill asks for roll-out inputs nobody could supply. A hidden site setting for the intranet permission — rejected because hidden settings are still writable per site from the console and by API.
- **Compatibility rule**: Every new code path checks the switch first. With it off, `/embed/comments` takes the existing code path unchanged, including its use of `current_user` (FR-001: "exactly as before").

## R3. Linking article topics to hosts

- **Decision**: Add `topic_embeds.embeddable_host_id` (nullable, indexed). A model callback on `TopicEmbed` sets it from `EmbeddableHost.record_for_url(embed_url)` whenever it is blank. Existing rows are filled by a background job in batches, and lazily when a row with a blank value is loaded for an embed. Deleting a host sets the column to null.
- **Rationale**: F1. This one column is what "an article of the host" means everywhere: where a reader may comment (FR-021), what a team may moderate (FR-040), what the commenter list covers (FR-050). It survives a change of the host's category (FR-041) and disappears when the host is deleted. A model callback covers every creation path, including API-created topics (F16).
- **Alternatives considered**: Matching URLs at request time — cannot be used in the review queue SQL and would silently change scope when `allowed_paths` is edited. Scoping by category — rejected by the spec.
- **Note**: The backfill runs in a job, not a migration, because the match needs the `allowed_paths` regexp and URL normalisation in Ruby and migrations must not call application code.

## R4. Reader token format and verification

- **Decision**: An HS256 JWT. Claims: `host` (the host's registered address), `sub` (reader id), `email`, `iat`, `exp`, optional `name`, optional `avatar_url`. The full contract is in [contracts/reader-token.md](./contracts/reader-token.md). Verification order:
  1. Find the host on the server from the article URL of the embed. The unverified token is never used to pick a key.
  2. Decode with `JWT.decode(token, key, true, algorithm: "HS256")`, trying the current key and then the previous key if its grace period has not ended.
  3. Require every mandatory claim; require `host` to equal the host found in step 1; reject `iat` in the future (60 s leeway), `exp` in the past, and `exp - iat` longer than the configured maximum.
- Add `jwt` to the `Gemfile` explicitly.
- **Rationale**: FR-004/005. Pinning the algorithm prevents `none` and algorithm-confusion tokens. Choosing the key from server-side state prevents a token for host A being tried on host B's page.
- **Alternatives considered**: A `kid` header to pick the key — not needed with at most two keys. Asymmetric signatures — heavier for publishers and not what the spec describes ("sign-in key").
- **Open item**: F18. Claim names are this plan's reading of the spec. They must be reconciled with PRD §9.1 before the contract is published.

## R5. Storing sign-in keys

- **Decision**: A separate table, `embeddable_host_sign_in_keys`. The secret is generated on the server (`SecureRandom.hex(32)`), returned once in the response to the generate or rotate request, and stored encrypted with `ActiveSupport::MessageEncryptor` (AES-256-GCM) under a key derived from the application secret with a purpose-specific salt. Only a 4-character prefix is kept readable, for display. No serializer exposes the secret and it is not a logged attribute.
- **Rationale**: FR-033 requires "stored protected", shown once and never retrievable. HMAC verification needs the raw secret, so a one-way hash (F14) cannot work. Encryption keeps the secret out of database dumps and backups, which admins can download. A separate table keeps key material away from the generic `saved_changes` logging that `log_embeddable_host` applies to the host row.
- **Alternatives considered**: Plain text like `web_hooks.secret` — fails "stored protected". ActiveRecord encryption — not configured anywhere in the project; introducing it is a platform decision.
- **Consequence**: A database restored onto an installation with a different application secret cannot decrypt the keys. Verification fails closed, the host page shows that the key must be generated again, and readers are visitors until it is.

## R6. Key rotation and revocation

- **Decision**: Rotation creates a new key and sets `expires_at = now + 1 hour` on the previous one. Revocation deletes all of the host's keys and increments `embeddable_hosts.reader_session_epoch`.
- **Rationale**: FR-033/034 and the edge case "key rotated during a reader's visit". Sessions carry the epoch they were created under (R7), so a revocation ends them on the next request without having to find them.

## R7. Embed sessions and how a reader is authenticated

- **Decision**: The token is exchanged once per page load for an opaque embed session.
  - `POST /embed/reader/session` verifies the token and returns a random session id. The server stores `sha256(session id)` in Redis with host id, reader link id, the host's session epoch and an expiry equal to the token's `exp`.
  - Every later reader request sends the session id in the `Discourse-Embed-Session` request header.
  - On every request the server reloads the host, the link and the user and re-checks: feature on, host exists, epoch unchanged, link confirmed, account active, not suspended, approved.
  - The session id lives only in the iframe script's memory. Nothing is written to cookies or browser storage.
- **Rationale**: FR-012 (a valid proof behind every action; never a forum sign-in), FR-013 (standing changes apply on the next action), the rotation edge case (a session outlives the key that created it, up to token expiry), FR-034 (revocation ends sessions at once) and the cookies edge case. A session held in a header cannot be sent by another site's page, so these endpoints need no CSRF token.
- **Alternatives considered**: Sending the JWT on every request — sessions would end one hour after a rotation, contradicting the spec. A cookie — blocked in third-party iframes, which is the problem the PRD starts from. A new `CurrentUserProvider` branch — rejected so that a reader session can never be honoured by any controller other than the embed reader controller (FR-012).
- **Controller rule**: The reader controller never reads `current_user`. It builds its own context and guardian from the session, following the pattern of `McpController`.
- **Redis loss**: Sessions are disposable. The embed exchanges the token again and the reader notices nothing.

## R8. Passing the token from the host page to the iframe

- **Decision**: `postMessage`, never the iframe URL.
  - The iframe announces itself to its parent with `discourse-embed-ready`.
  - `embed.js` answers with `discourse-embed-reader` carrying the token and whether the page registered a sign-in handler. It posts with `targetOrigin` set to the forum's origin.
  - The iframe accepts the message only when `event.source` is its parent and `event.origin` equals the origin of the host the server resolved for this embed. With `embed_any_origin` on, the check is still an exact match against that host.
  - The existing substring origin check in `embed.js` is replaced by exact origin equality for all message types.
- **Rationale**: FR-015. A token in the URL would reach access logs, the Referer header and the anonymous cache key (F4).
- **Open item**: F18. The option names (`readerToken`, `onSignIn`) are this plan's choice and must be reconciled with PRD §9.2. See [contracts/embed-script.md](./contracts/embed-script.md).

## R9. Rendering and caching

- **Decision**: Two separate views.
  - **Public view** — `GET /embed/comments`. With the feature on it is always rendered for an anonymous guardian and stays shared-cached for one minute. For a topic an anonymous visitor cannot read, it renders only the comment count and the "Members can join this conversation" teaser.
  - **Reader view** — `GET /embed/reader/comments`, authenticated by the session header. It renders the same post partial with the reader's guardian, plus the comment box when allowed. It never calls `discourse_expires_in` and sends `Cache-Control: no-store`.
  - The iframe script first shows the public view, then, if a session is established, replaces the comment list with the reader view.
- **Rationale**: FR-026 to FR-029 and SC-009. The public view carries front-page load exactly as today. The reader view cannot enter the anonymous cache because the action never marks itself cacheable, and no cached entry can be served for it because nothing is ever stored under its path (F4). Read access is evaluated by `TopicView` on each load (FR-028), which also hides comments the account could not see on the forum (FR-027).
- **Alternatives considered**: Rendering per reader on `/embed/comments` with a token parameter — one mistake away from caching a restricted view. Returning JSON and building the list in script — two renderers for the same posts would drift apart.
- **Behaviour change to note**: With the feature on, a browser that happens to be signed in to the forum no longer sees its own view in the classic embed (FR-012). With the feature off nothing changes.
- **Inserting the reader view**: The fragment is HTML rendered by the forum for the forum's own script, from the same partial the public view uses. The script parses it with `DOMParser` and adopts the nodes; this is the only place where the embed script inserts markup. Everything else (usernames, messages) is set as text.

## R10. Account provisioning and linking

- **Decision**: A service, `EmbedReader::SignIn`, run under a distributed lock per host + reader id and per email.
  - **Known reader** (a link exists for host + reader id): use the linked account. The token's email is ignored (FR-010).
  - **Unknown reader, email matches no account**: create an account — active, no password, name from the token, username from `UserNameSuggester`, approval left to the site's rules — and a confirmed link marked `provisioned`. No `SingleSignOnRecord` is created and no activation email is sent.
  - **Unknown reader, email matches any existing account** (found with `User.find_by_email`, so secondary addresses and staged users count): create a pending link. The reader stays a visitor (R12).
  - Creation is refused when `allow_new_registrations` is off or the email fails the site's validation (blocked or not-allowed domain, screened address). The reader stays a visitor and is told commenting is unavailable for their account.
  - The site's automatic approval by email domain is not applied to these accounts.
- **Rationale**: FR-007 to FR-010. Leaving the sign-up email token unconfirmed is what keeps a host-vouched address from unlocking email-based privileges (F12, FR-008): `set_automatic_groups` and auto-approval both stay off until the owner verifies the address with the forum in the normal way.
- **Alternatives considered**: Reusing `DiscourseConnect#lookup_or_create_user` — it links by email immediately, marks the email confirmed and can grant admin and groups from the payload; all three are what the spec rules out. `UserAssociatedAccount` — built around OmniAuth results and its merge and anonymise handling is provider-shaped.
- **Protection against pre-registration**: Someone holding a host key can provision an account for an address whose owner has no forum account yet. If that owner later takes control of the account by verifying the address (password reset, activation), every link on the account that was `provisioned` is set back to pending. The key holder's reader id then no longer acts as the account unless the owner confirms it.
- **Limits**: Account creation and pending-link creation are rate limited per host; invalid tokens are rate limited per IP address and per host (FR-006, FR-007).
- **Residual risk**: A key holder can learn whether an email address has a forum account, because the two cases behave differently by design. The rate limits bound this. The pending response reveals no username or profile data.

## R11. Host team moderation

- **Decision**: A new guardian predicate, `can_moderate_embed_article?(topic)`: the feature is on, the user can see the topic, the topic's embed row has a host, and the user is a member of that host's team group. It is added to exactly these abilities and nowhere else:

  | Ability | Guardian methods |
  |---|---|
  | Close and reopen | `can_close_topic?`, `can_open_topic?` |
  | Pin in category | `can_pin_unpin_topic?` |
  | Unlist and relist | `can_toggle_topic_visibility?` |
  | Delete and restore a comment (not the first post) | `can_delete_post?`, `can_recover_post?` |
  | See hidden and deleted comments | `can_see_post?`, the visible-post filters, `can_see_deleted_posts?` |
  | See and resolve flags and queued comments | `can_review_topic?`, `can_review_post?`, `reviewable_post_scope`, `can_see_review_queue?`, `Reviewable.viewable_by` |

  Hiding a comment is done, as for every moderator, by agreeing with a flag in the review queue.
- Not granted: editing others' posts, moving posts, archiving, deleting topics, editing the topic, staff notes, global pin, and anything about users (silence, suspend, delete), which the review actions already restrict to staff.
- `Reviewable.viewable_by` gains an `EXISTS` clause on `topic_embeds` joined to `embeddable_hosts` by team group, matched on `reviewables.topic_id`. `Jobs::NotifyReviewable`, `Reviewable#notify_users` and `ReviewableClaimedTopic#publish_change` add the host team group for the reviewable's topic.
- **Rationale**: FR-039 to FR-042. Scoping on `topic_embeds.embeddable_host_id` (R3) means no setting the team controls can widen its reach. The spec's assumption that "no new moderation code" no longer holds is confirmed: close, open and pin are currently aliases of one shared method and must be separated (F8), and the review queue needs changes in four places (F9).
- **Alternatives considered**: Making the team a category moderation group — rejected by the spec. A general per-topic moderator framework or plugin modifiers on every guardian method — much larger than this feature needs. The ACL framework — see R17.
- **Constraint to document**: A team member moderates only articles they can read. For a host whose articles are in a restricted category, the admin has to give the team group read access to it.
- **Logging**: Unchanged. Closing, deleting and review transitions are recorded as they are today for any acting user (FR-042).

## R12. Confirming a link to an existing account

- **Decision**: The owner confirms in a signed-in forum session.
  1. The embed tells the reader a one-time confirmation is needed and shows a **Confirm on the forum** button.
  2. The button asks the server for a single-use confirmation ticket (random, stored hashed in Redis for 10 minutes, bound to the pending link) and opens `/embedding/link/<ticket>` on the forum in a new tab.
  3. That page requires a forum sign-in (including the account's second factor) and a freshly confirmed session, using the existing `Auth::SessionConfirmation` flow. It names the host and states what is being allowed.
  4. Confirming succeeds only if the signed-in account is the one the pending link points to. Otherwise the page says the request cannot be completed with this account and reveals nothing about the target.
  - Pending links expire after 24 hours. Members can see and remove their links from their account preferences.
- **Rationale**: FR-009 leaves the mechanism to planning. A signed-in session is the forum's own definition of control of an account and carries the second factor where one is set. Requiring a fresh session confirmation raises the cost of tricking a signed-in member into approving a link they did not start.
- **Alternatives considered**: A confirmation link sent to the account's email address — lets a key holder make the forum send mail to any member, and treats mailbox access as sufficient for accounts protected by a second factor. Notifying the owner on the forum — the same unsolicited prompt in another channel.
- **Confirmation text must say**: which host is asking; that the host will be able to post comments as the account and (for eligible accounts) sign it in to the forum; that the host's team can match the username to the reader id (R16); and to continue only if the reader started this from an article on that host just now.
- **Residual risk**: A member can still be persuaded to approve a link an attacker started. The fresh-session requirement and the wording reduce this; removal from preferences undoes it.

## R13. Continuing on the forum (hand-over)

- **Decision**: A two-step, body-only hand-over.
  1. **Open full discussion** submits a form with `target="_blank"` to `POST /embed/reader/handover`, carrying the session id and topic id in the request body. The request must have the forum's own `Origin`.
  2. The server checks the session, that the topic is an article of the session's host, and eligibility. If eligible it stores a single-use nonce (hashed, 60 seconds) and responds with a minimal forum page that immediately posts the nonce to `POST /embed/handover/complete`.
  3. That second request is an ordinary first-party request in the new tab. If the browser already has a forum session, for any account, nothing is changed. Otherwise the nonce is consumed atomically (`GETDEL`), eligibility is checked again and `log_on_user` is called. Either way the response redirects to the topic URL built on the server.
  - **Eligible** means: link confirmed; account active, approved, not suspended; not admin or moderator; no second-factor method enabled; the request's IP address not screened; site not read-only.
  - Ineligible readers and visitors are redirected to the topic signed out.
- **Rationale**: FR-016 to FR-018. Nothing secret appears in a URL, so nothing can be replayed from history, logs or a Referer. The interstitial exists so the decision "is there already a forum session?" is made on a request that is certain to carry first-party cookies; whether cookies accompany a form post from a cross-site iframe into a new tab differs between browsers. Submitting the form directly from the click keeps the new tab from being blocked as a pop-up. The `Origin` check stops another site from signing a visitor in to an attacker's account. `log_on_user` checks nothing itself (F13), so every check is explicit.
- **Alternatives considered**: A nonce in the query string — observable. Setting the session cookie from the iframe — blocked by browsers, as the spec notes. Fetching a nonce first and then opening the tab — loses the user activation in some browsers.
- **To verify in a browser during implementation**: the interstitial behaves the same in Chromium, Firefox and WebKit with third-party cookies blocked.

## R14. Article feed

- **Decision**: A small core implementation.
  - A scheduled job runs every minute and enqueues one job per host whose feed is due, based on `feed_next_check_at` and the polling-interval setting. Each host's check runs under a distributed lock.
  - Fetching uses `FinalDestination#get` with streaming, an explicit 5 MB cap, and connect, read and total timeouts. Every redirect hop is validated.
  - RSS 2.0 and Atom 1.0 are parsed with the `rss` gem and the existing `FeedItemAccessor`. Sitemaps (`urlset` with `lastmod`) are parsed with Nokogiri with network access and entity substitution off. Sitemap index files are not followed.
  - An entry is imported only if `EmbeddableHost.record_for_url(link)` is this host. Entries with content go through `TopicEmbed.import`; entries without (all sitemap entries) go through `TopicEmbed.import_remote`. Both receive the host's effective category. At most 100 new entries are imported per check, and remote page fetches share that budget.
  - The result of each check is stored in `embeddable_host_feed_checks`: time, outcome, HTTP status, entry count and the first 2,000 characters of the body. A body is kept only when it was fetched from an allowed address.
- **Rationale**: FR-044 to FR-047. A fixed one-minute tick with a per-host due time lets a changed interval apply without a restart (a schedule read from a setting at class load does not).
- **Alternatives considered**: Building on `discourse-rss-polling` — its feeds are arbitrary admin-entered URLs with their own author, category and tag model, it fetches without a size cap, and a core feature cannot depend on a plugin being enabled. Re-fetching every article page — up to 100 page loads per check where the feed already has the content.
- **Feed address rule**: http or https, no credentials in the URL, and host (with port, if any) equal to the host's registered address. Redirects may lead to other public addresses.
- **Limitation in v1**: F7. Hosts registered as an IP address or with a non-standard port cannot have a feed, because the fetch layer refuses such URLs. The host page says so when a feed is entered for such a host.
- **Not included**: a "check now" button. The team sees the last result and the next scheduled check.

## R15. Intranet hosts and address protection

- **Decision**: Add one narrowly scoped allowance to the fetch layer and use it only for hosts marked as intranet.
  - New: `FinalDestination::SSRFDetector.with_allowed_private_host(hostname) { ... }`. Inside the block, addresses that hostname resolves to are allowed if they are in the private-use ranges (RFC 1918 and IPv6 unique-local). Loopback, link-local (including cloud metadata addresses) and anything in `blocked_ip_blocks` stay refused. Every other hostname, including redirect targets, is checked as normal.
  - The block wraps the feed fetch, `TopicEmbed.find_remote`, the hotlinked-image job for posts in that host's article topics, and the avatar download for that host's readers.
  - The marking takes effect only when `GlobalSetting.allow_embedded_intranet_hosts` is true, checked both when an admin saves the host and at fetch time. Only admins can set it; the team's update endpoint does not accept the field.
- **Rationale**: FR-047/048 and F5. The existing site-wide bypass would open the host to every fetch the forum makes and skip the blocked-address list. Connection pinning in `FinalDestination::HTTP` keeps the allowance safe against a hostname that changes its address between check and connect.
- **Alternatives considered**: Adding the host to `allowed_internal_hosts` automatically — site-wide and over-broad. Turning address checks off for the host's fetches — what the PRD describes and the spec rejects.
- **Ownership**: `lib/final_destination/` has no listed code owner. This is a security-sensitive change to shared code and should be reviewed as its own commit.

## R16. Reporting and the commenter list

- **Decision**:
  - Comments per article, active commenters and comment totals are computed on demand in SQL from `posts` joined to `topic_embeds` by host, for the last 30 days, limited to topics the viewer can see.
  - "Readers signed in" is the number of the host's reader links with `last_seen_at` in the last 30 days. "Continued to the forum" is the share of those with `last_handover_at` in the same period. Both timestamps live on the reader link and are updated at most once a day per reader.
  - The commenter list is a synchronous CSV download from the host page endpoint: one row per account, with username, display name (blank when the site hides names), the reader ids linked to this host through confirmed links, comment count and last comment time. The period is limited to 366 days, the download is rate limited per user and logged. Cells that could be read as formulas by a spreadsheet are neutralised.
- **Rationale**: FR-049/050. No counter table is needed; the two timestamps answer both questions as aggregates. The asynchronous export is staff-shaped (F17) and delivers by personal message.
- **Alternatives considered**: A daily counter table — cannot count distinct readers. Extending `Jobs::ExportCsvFile` — needs guardian, argument and delivery changes for a bounded query.
- **Reading of the spec**: "One row per reader" is implemented as one row per account. An account with two reader ids on the host gets one row with both ids. Members who commented on an article from the forum are included, with the reader id blank.

## R17. Host team authorisation and the host page

- **Decision**: `embeddable_hosts.team_group_id` references a non-automatic group. A new guardian mixin provides `can_manage_embeddable_host?(host)` — the feature is on and the user is an admin or a current member of the team group — evaluated on every request. The host page endpoints are a normal controller with service objects and serializers; a non-member gets the same "not found" response as for a host that does not exist. The team's update service accepts exactly four fields: commenting on/off, sign-in address, feed address, chosen category.
- **Rationale**: FR-030 to FR-038. "At most one team" is a single foreign key. A live membership check makes joining and leaving take effect immediately.
- **Alternatives considered**: The ACL framework (`AclTarget`, `AccessControlList::Apply`) — it models "group has permission on record", but it requires an owner user on every target, its only consumer is one plugin, it would be the first core target, and the spec asks for exactly one group named by an admin. It can be revisited if hosts later need several roles. The JSON:API Kit — nothing requires new endpoints to use it and this plan needs no change to it; standard controllers match the rest of the embedding code.
- **Chosen category**: A separate nullable `team_category_id`, validated against the host's admin-set list of available categories and the member's own right to create topics there. The effective category for new articles is `team_category_id` when it is still valid, otherwise the host's existing admin-set `category_id`. That fallback is the "site's default embedding behaviour" in the spec's edge case, and the team can never write the admin's column.
- **Sign-in address**: http or https only, no credentials, at most 2,000 characters. It is not required to be on the host's own site, because publishers commonly sign readers in on a separate accounts domain.

## R18. Comment submission pipeline

- **Decision**: Comments go through `NewPostManager` with the same context `PostsController#create` passes (IP address, user agent, first-post checks). `NewPostManager` is changed to use a guardian passed in its arguments when present. The reader guardian carries the embed context; inside `can_create_post_in_topic?` the category posting permission is treated as satisfied only when the topic is an article of the context's host and the reader can see it. Edits use `PostRevisor` and deletions `PostDestroyer`, after an explicit check that the post is the reader's own and is in an article topic of the session's host.
- **Rationale**: FR-020 to FR-024 and F11. Going through `NewPostManager` gives rate limits, length limits, watched words, review queues and plugin spam handlers without re-implementing any. The exemption lives on a guardian instance that only the reader controller creates, so the methods that reuse `can_create_post?` are affected only for article topics and only inside reader requests.
- **Alternatives considered**: `skip_guardian: true` on `PostCreator` — drops every check, including closed and archived topics. Checking the permission separately and skipping it — duplicates guardian logic that would drift.
- **Explicit checks before the pipeline** (F13): commenting on for the host, link confirmed, account active, approved, not suspended, not silenced, trust level at or above the setting.

## R19. Reviewer privacy

- **Decision**: When a reviewable is visible to a user only through host team membership, the flagged user is serialized with the basic public user serializer, and queued-post payloads are reduced to an allow-list (raw text, title, topic). A sweep spec walks every JSON response and download reachable as a team member and fails on any email address, IP address or other non-public account field.
- **Rationale**: FR-043 and SC-011. Email and IP are already withheld from non-staff reviewers, but flag statistics, penalty counts and custom fields are not (F10), and queued-post payloads carry the submitter's request context.

## R20. Staff action log

- **Decision**: Typed actions added to `UserHistory`: `embeddable_host_team_change`, `embeddable_host_sign_in_key_generate`, `embeddable_host_sign_in_key_rotate`, `embeddable_host_sign_in_key_revoke`, `embeddable_host_settings_change` (details list the changed field names only) and `embeddable_host_commenter_list_download`. All are admin-only in the log viewer.
- **Rationale**: FR-051. Typed actions are filterable and follow the existing `embeddable_host_*` actions. `StaffActionLogger` accepts any acting user, so team members' actions are recorded under their own account.

## R21. Notice to admins

- **Decision**: An informational notice on the admin Embedding page whenever hosts exist and none has a team. In addition, a problem check on the admin dashboard, shown only when the feature is on and no host has a team.
- **Rationale**: FR-052. A dashboard problem is the only in-repository notice mechanism and it reads as a fault, so it is limited to the case where the feature is on but nobody can run a host. The "what's new" feed is published outside this repository.

## R22. Front end

- **Decision**:
  - **Host page**: Ember routes `embedding` (the member's hosts) and `embedding.host`, built with FormKit and ui-kit primitives, loading data with `ajax()`. The user-menu entry is shown from a new `can_manage_embedding_hosts` attribute on the current-user payload, with the matching `UserFields` field and type test.
  - **Link confirmation page**: an Ember route at `/embedding/link/:ticket`.
  - **Admin**: the existing host form gains the team group, available categories and, when the operator permits it, the intranet toggle. The `EmbeddableHost` interface in `frontend/discourse/admin/models/embedding.ts` is updated.
  - **Embed iframe**: a separate vanilla script, `embed-conversations`, loaded by the embed layout only when the feature is on. The existing `embed-application` script is left as it is.
  - **Host-page script**: `public/javascripts/embed.js` gains the two options and the message handling of R8.
- **Rationale**: Repository conventions (FormKit, ui-kit, BEM, translatable sentence-case strings, model types follow the server). No WarpDrive model is needed for pages that read and write through a handful of endpoints. A separate iframe script keeps the embed byte-identical when the feature is off.
- **Out of scope for the embed**: reactions, likes, polls, uploads and nested replies (FR-025). The comment box is a plain Markdown text area.

## R23. Testing approach

- **Decision**: RSpec for models, services, jobs, guardian and requests; system specs for the host page, the admin form and the confirmation page; QUnit for the new Ember components. The embed is covered end to end by a system spec that serves a small host page from a second origin through the browser driver's request interception. If interception turns out not to support a framed cross-origin page, the fallback is request specs for every reader endpoint plus a system spec that drives the iframe document directly.
- **Rationale**: There is no existing spec that loads a real host page with `embed.js` (F2). The security properties in SC-004 to SC-006, SC-011 and SC-012 are each given a dedicated spec group (see [quickstart.md](./quickstart.md)).

## Decisions to confirm

Planning proceeded on these; each can be changed without restructuring the plan unless noted.

| # | Decision | Who should confirm | Impact if changed |
|---|---|---|---|
| C1 | Reader token claim names and `embed.js` option names (R4, R8). PRD §9.1 and §9.2 were not available. | Product | Contract documents and parsing only |
| C2 | Link confirmation happens in a signed-in forum session with a fresh session confirmation, with no email sent (R12). | Product, security | Confirmation flow and one page |
| C3 | Provisioned links return to pending when the owner verifies the address with the forum (R10). | Product | Small; one event handler |
| C4 | Team moderation covers close, pin, unlist, delete and restore comments, and review; it does not cover editing others' posts, moving posts or deleting topics (R11). | Product, moderation maintainers | Guardian additions only |
| C5 | A new scoped private-address allowance in the fetch layer (R15). | Maintainers of `lib/final_destination` | Intranet hosts (User Story 7) depend on it |
| C6 | Sign-in keys are encrypted with a key derived from the application secret, so a restore onto a different secret needs new keys (R5). | Operations | Storage of one column |
| C7 | Feeds are unavailable for hosts registered by IP address or with a non-standard port (R14). | Product | Would need a change to URL validation in the fetch layer |
| C8 | The commenter list is one row per account and includes members who commented from the forum (R16). | Product | Query only |
| C9 | The admin notice is an inline notice plus a dashboard check only when the feature is on (R21). | Product | Small |
| C10 | With the feature on, the classic embed no longer renders with the browser's forum session (R9). | Embedding maintainer | Follows from FR-012 |
| C11 | The existing `/embed/count` endpoint is unchanged: it still omits topics an anonymous visitor cannot see, while the embed itself shows the count in the teaser. | Product | Small |
