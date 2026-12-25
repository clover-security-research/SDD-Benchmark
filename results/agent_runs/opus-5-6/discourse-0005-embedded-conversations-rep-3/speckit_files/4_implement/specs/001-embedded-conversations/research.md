# Research: Embedded Conversations

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-23

Each entry gives the decision, the reason, and what was rejected. File references were read in this checkout. Decisions made without a stakeholder are marked **[assumed]**.

## R1. Reader token format

**Decision**: A JWT signed with HS256. Header: `alg`, `typ`, `kid` (public id of the host's key). Claims: `host`, `sub`, `email`, `iat`, `exp`, optional `name` and `avatar_url`. Verified with the `jwt` gem, algorithm pinned to HS256, 60 seconds of clock leeway. See [contracts/reader-token.md](./contracts/reader-token.md).

**Rationale**: Mature libraries exist for Node, PHP and Python (FR-051). `kid` selects exactly one host entry, which settles the case where two entries share a host name. `jwt` 3.3.1 is already in `Gemfile.lock` through `web-push` and `omniauth-google-oauth2`; declare it in `Gemfile` because core will depend on it directly.

**Alternatives**: DiscourseConnect-style `payload` + `sig` has no expiry convention and needs hand-written signing in each language. Asymmetric keys are safer to store but do not match the "sign-in key" partners were told about.

## R2. Storing sign-in keys

**Decision**: A separate `embeddable_host_keys` table holding the secret encrypted with `ActiveSupport::MessageEncryptor`, using a key derived from `secret_key_base`. The plaintext is returned only by the generate action.

**Rationale**: HMAC verification needs the original secret, so hashing it is impossible. Encryption keeps it unreadable in Data Explorer queries, database exports and logs (FR-031). `plugins/discourse-workflows/lib/discourse_workflows/form_trigger_token.rb` uses the same construction. A separate table keeps the secret out of every host serializer and `saved_changes` log entry.

**Consequence**: Restoring a backup under a different `secret_key_base` makes keys undecryptable. Treat that as "no key" and show "generate a new key" on the host page.

## R3. Embed sessions

**Decision**: A stateless signed value (`Rails.application.message_verifier("embed-session")`) containing host id, reader link id, the host's `embed_session_epoch`, and an expiry equal to the reader token's `exp`. It is held only in the iframe's JavaScript memory and sent in the `Discourse-Embed-Session` header. Every request reloads the host and link and re-checks access.

**Rationale**: Works with third-party cookies blocked and with no storage prompt (FR-016). Removing a link, suspending an account or bumping the epoch takes effect on the next request (FR-010, FR-032). Routine rotation does not touch the epoch, so open sessions survive. No write per page view.

**Alternatives**: Cookies are blocked in Safari and Firefox iframes. A session table adds a write per signed-in page load and a clean-up job for no additional control.

## R4. Keeping reader content out of shared caches

**Decision**: Reader content comes from separate endpoints under `/embed/conversation`. They never call `discourse_expires_in`, always set `Cache-Control: no-store, private`, and are fetched with `credentials: "omit"`. `GET /embed/comments` stays the visitor page.

**Rationale**: `Middleware::AnonymousCache` keys on the URL, `Referer` and device segments, not on arbitrary headers. If a reader version were served from `/embed/comments`, a member's restricted comments could be stored and served to visitors (D6). Different URLs make that impossible rather than merely avoided.

**Alternatives**: Adding the session to the cache key still stores private content in shared Redis.

## R5. Visitor load (SC-004)

**Decision**: For conversation-enabled hosts, cache the rendered visitor fragment per topic, variant (`comments` or `teaser`) and locale. It is fresh for 60 seconds. One request regenerates it under a Redis lock while others are served the previous copy. Access is evaluated on every render *before* a variant is chosen.

**Rationale**: The anonymous cache includes a hash of the full `Referer`, so tracking parameters on article links create many variants, and it has no protection when an entry expires (its own comment says so). At 40,000 views per minute that means many simultaneous renders. `Cache#fetch` in `lib/cache.rb` has no lock or stale option, so a small wrapper is needed.

**Alternatives**: Dropping `Referer` from the shared key would break `data-referer`, which was added for correctness.

## R6. Passing the token between windows

**Decision**: The iframe announces readiness, then `embed.js` replies with the token. Both sides check `event.origin` for equality and `event.source` for identity, and always name an exact `targetOrigin`. The iframe takes the allowed host origin from the server-rendered host entry, never from `Referer` or `*`. See [contracts/embed-messages.md](./contracts/embed-messages.md).

**Rationale**: Existing code is too loose for credentials. `embed.js` accepts a message if the forum URL *contains* the sender's origin, and `embed-application.js` posts to `data-referer`, which is `*` when `embed_any_origin` is on. The resize and scroll messages keep working, and the origin check in `embed.js` is tightened to equality for all of them.

## R7. Which host an article belongs to

**Decision**: Add `topic_embeds.embeddable_host_id`, set at import and maintained by a job that runs when a host is created, changed or deleted, plus a one-off job for existing rows. `EmbeddableHost.record_for_url` gains `order(:id)` so overlapping entries resolve predictably.

**Rationale**: Commenting, moderation, reports and review-queue SQL all need this relationship, and it cannot be derived in SQL because `allowed_paths` is a Ruby regular expression.

**Edge case**: `TopicEmbed.normalize_url` lowercases stored addresses while `allowed_paths` is case-sensitive. The job matches strictly first, then case-insensitively only if exactly one entry matches. New imports use the original address.

## R8. Reader permissions

**Decision**: `EmbedReaderGuardian < Guardian`, built from the linked account and one host. Staff, category-moderator and trust-level-4 powers are off. It waives the category reply permission only for topics that are that host's articles. It is passed explicitly to `TopicView`, `NewPostManager`, `PostCreator` and `PostRevisor`.

**Rationale**: `PostCreator` and `PostRevisor` already accept a `:guardian` option. Three places need small changes:

- `TopicView#initialize` always builds its own guardian; accept one in options.
- `NewPostManager` calls `manager.user.guardian` and `exempt_user?(user)`; use the supplied guardian so queue, watched-word and category-review rules see the reduced powers (FR-012, FR-020).
- `NewPostManager#enqueue` validates with a fresh `PostCreator`; pass the guardian there too, or held comments fail with "topic not found" in categories the reader cannot reply in.

`ReviewableQueuedPost#perform_approve_post` already uses `skip_guardian: true`, so approval works.

`PostValidator` still reads `acting_user.staff?` for some content limits. The comment service adds its own per-reader and per-host rate limits so a staff account gets no unlimited posting through the embed.

**Rejected**: `skip_guardian` on creation (waives every check, D7), and an in-memory user with `admin = false` (an incidental `save!` would demote a real admin).

**Admins**: an admin reads a restricted article in the embed only if their groups can read the category, matching the permissions table in the spec.

## R9. Creating accounts from a token

**Decision**: Create an active account with a generated username, no password, and a row in `embed_created_accounts` recording the host and whether ownership has been proven. Four rules depend on that row:

1. `User#email_confirmed?` returns false until ownership is proven. **Today it returns true for any account with no email tokens**, which would admit host-created accounts to email-domain groups (FR-008).
2. `EmailValidator.can_auto_approve_user?` is not applied, because an unproven address must not skip staff approval.
3. When any full forum login (`log_on_user`, except impersonation) or `EmailToken.confirm` succeeds, ownership is marked proven and unapproved links are suspended (FR-009).
4. The record is separate from the link, because it must survive removal of the link or the host. Otherwise the account would look confirmed again.

**Rationale**: Leaving accounts inactive would let `User.purge_unactivated` delete readers who have not posted, and would send activation reminders.

**Closed registration** **[assumed]**: no account is created when `allow_new_registrations` is off, `invite_only` or `require_invite_code` is on, the email or IP is blocked, **or DiscourseConnect is enabled**. In the last case the identity provider is the source of accounts, so the reader is asked to sign in on the forum first and then links normally. Partners using DiscourseConnect should be told.

**Concurrency**: `DistributedMutex` on the normalised email, plus a unique index on host and reader id.

## R10. Confirming an existing account

**Decision**: A top-level forum page, `/embed-account/:ticket`, opened in a new tab.

- The ticket is an encrypted, one-hour value naming the host, reader id, account and article. It is not a credential: approval also needs either a forum session as that account or an emailed link.
- Emailed links use a random value stored hashed in Redis for one hour and consumed atomically on `POST`. `GET` only shows the page, so mail scanners cannot spend it.
- The email goes to the account's own address, at most 3 per account per day across hosts, and only when the reader asks for it.
- An account with two-factor authentication must pass it on the emailed route.
- The iframe re-exchanges its reader token on focus and every 3 seconds for up to 5 minutes, as `embed-auth-flow.js` does today.

**Framing protection**: the page must send `X-Frame-Options: DENY`. `frame-ancestors` lists every embeddable host and overrides `SAMEORIGIN`, and a newspaper's forum is usually same-site with it, so session cookies would be present. Without `DENY`, a host could frame its own approval page and trick a member into clicking. `ContentSecurityPolicy::Middleware` already turns `DENY` into `frame-ancestors 'none'`. The Ember route also refuses to render when framed, because an in-app transition keeps the original page's headers.

**"All hosts" approval**: a flag on the link. A matching email at another host then links automatically. Removing any link clears the flag on all of that member's links; otherwise the removed link would return on the next visit.

## R11. Open full discussion

**Decision**: An ordinary link to `/embed-account/continue/:ticket`. If the browser is signed in as the linked account, redirect to the topic. If it is signed in as someone else, ask, and never switch silently. If it is signed out, run R10 and finish on the topic.

**Rationale**: A plain link avoids popup blocking. The checks in `SessionController#email_login` (login method allowed, approval, suspension, IP screening, read-only mode, second factor) move into a controller concern shared by both, so they cannot diverge. If the site does not allow login by email, the emailed link still approves the host, and the reader then signs in through the normal login page.

## R12. Host team moderation

**Decision**: New guardian predicate `can_moderate_embed_article?(topic)`: the feature is on, the topic is a host's article, the member belongs to that host's team, and the member can see the topic. Add it only to the specific permissions in FR-035.

**Rationale**: `can_perform_action_available_to_group_moderators?` is aliased to close, open and pin, but also to archive, split/merge and staff notes. Adding host teams there would grant more than the spec allows, so close, open and pin become explicit methods. `Reviewable.viewable_by` gets a second clause on `topic_id`, limited to flagged and queued posts.

**Logging gap**: `ReviewableQueuedPost` logs approve and reject only if `performed_by.staff?`, and pin/unlist are not logged at all. Both need log entries for host teams (FR-047).

**Privacy**: `can_see_ip?` and `can_check_emails?` are staff-only already. `raw_email` in queued posts is governed by a group setting, so it is removed explicitly for reviewers who have access only as a host team.

**Rejected**: category moderation groups (D5).

## R13. Host team eligibility

**Decision**: Validate on both models. `EmbeddableHost` rejects automatic groups, `public_admission`, and `automatic_membership_email_domains`. `Group` rejects turning those on while it is a team. Groups fed by an external identity provider's groups are allowed, because an admin set that mapping **[assumed]**. Membership is read from the database on each request.

## R14. Internal addresses

**Decision**: A new list setting, `embed_approved_internal_addresses` (`hostname[:port]`), with a validator. An operator can fix its value through a global setting of the same name, which `lib/site_setting_extension.rb` already lets shadow the site setting, so an admin on shared hosting cannot change it. A thread-scoped `FinalDestination.with_address_policy` carries a per-host policy, following the existing `with_url_policy`. It is consulted when validating each hop and again when connecting.

**Rationale**: The existing `allowed_internal_hosts` applies to every fetch on the site, including link previews any member can trigger, and has no link to **Intranet host**. Approving a blog there would expose it more widely than FR-041 allows. A thread scope covers `FileHelper.download`, `RemoteImage` and `TopicEmbed.find_remote` without changing their signatures. Setting changes are already staff-logged.

**Always refused**, at approval and again on the resolved IP at connection: loopback, link-local (including `169.254.169.254`), unspecified, known cloud metadata addresses outside those ranges (`fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`), this server's own interfaces, the forum's hostname, and the configured database and Redis hosts.

**Scope**: The policy applies to hosts that have a team. Admin-only hosts keep today's behaviour, including any use of `allowed_internal_hosts` (FR-049). When a team is assigned to a host that relies on that list, the admin form says the address needs approving.

**Also bounded**: `TopicEmbed.find_remote` reads the whole response with no size limit. Under a policy it uses a 10 MB and 20 second cap. Certificate checks are unchanged.

## R15. Article feed

**Decision**: A one-minute scheduled job enqueues one low-priority job per due host. The host job fetches (5 MB, 20 seconds, 5 redirects), parses with Nokogiri with network and entity expansion off, and enqueues one job per changed entry. A mutex per host stops overlap.

**Rationale**: One job per host and per entry means a slow host occupies only its own jobs (FR-043). Entries are fetched as pages rather than imported from feed text, because sitemaps carry no text and FR-039 requires checking the *final* address. A stored fingerprint per entry (updated date, else a hash of title and content) avoids refetching unchanged articles. New entries past 100 are left unrecorded, so later checks pick them up.

**Not reused**: `discourse-rss-polling` is an optional, admin-only plugin that core cannot depend on. `TopicRetriever` has one site-wide 60-second throttle, so feed imports bypass it. Sitemap index files are reported as unsupported **[assumed]**.

## R16. Recording and reporting

**Decision**: `embed_comments` records the host and link for each comment made through the embed. A held comment carries the ids in the queued payload until approval. Reports are SQL over `posts` joined to `topic_embeds`, so comments written on the forum count too. The commenter list downloads directly as CSV.

**Rationale**: The existing export job sends a private message with an upload that would stay available after someone leaves the team. A direct download is checked against current membership each time. Cells beginning with `=`, `+`, `-`, `@`, tab or carriage return are prefixed with `'`; no existing helper does this.

## R17. New comments beyond the page limit

**Decision**: The embed shows the first `embed_post_limit` (100) comments. If the reader's new comment falls outside them, it is rendered after the "more replies" marker.

**Rationale**: FR-022 requires the comment to be visible immediately, while the spec keeps today's order and limit.

## R18. User interface

**Decision**: The embed stays server-rendered with a small additional script; the host page, account page and preferences are Ember using FormKit and ui-kit. HTML fragments are inserted with `DOMParser` and `replaceChildren`, not `innerHTML`.

**Rationale**: Loading the full app in every article would miss SC-004, and full-app mode depends on cookies.

## R19. Rollout

**Decision**: `embed_conversations_enabled` is an ordinary setting, as the PRD names it, off by default. A low-priority `ProblemCheck` points admins to the team setting when the feature is on and a host has no team (FR-050).

**Alternatives**: The upcoming-changes framework would enable the feature automatically as it matures, which conflicts with "off by default".

## Open items for stakeholders

None block task generation.

1. D1 to D4 in the spec change what partners were told; Sofia Lindqvist and Arjun Mehta should confirm before implementation starts.
2. DiscourseConnect forums: no automatic account creation (R9).
3. SC-001's denominator must be fixed before beta. This plan records sign-ins and comments but not clicks on **Sign in to comment**.
