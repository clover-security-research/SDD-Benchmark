# Research: Community Links

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-25

Every decision below was made without a reviewer available. Those marked **(confirm)** have a product, hosting or security consequence that a named person should agree to; they are collected in [Items to confirm](#items-to-confirm).

Repository facts were checked by reading the code at commit `b69b9c02e63`. Nothing was executed: the planning environment has no Ruby, PostgreSQL or Redis.

## Repository facts that shape the design

| # | Fact | Where | Consequence |
|---|------|-------|-------------|
| F1 | `skip_validations: true` skips the suspension check and `PostValidator`, but the slow-mode check still runs. | `lib/post_creator.rb` `valid?` | We need our own checks before, and our own guardian during, post creation (R7). |
| F2 | `PostValidator` returns early for `staged` users, and sign-up with a matching email takes over a `staged` account. | `lib/validators/post_validator.rb`, `app/controllers/users_controller.rb` | Shadow accounts must not be `staged` (R9). |
| F3 | `upload://<base62>` is the file's SHA1. Any post containing it resolves to the local upload with that hash. | `app/models/upload.rb`, `app/controllers/uploads_controller.rb` | Incoming text must have every upload reference rewritten or removed (R8, R10). |
| F4 | `allowed_internal_hosts` makes a host skip **all** address filtering, including `blocked_ip_blocks`. | `lib/final_destination/ssrf_detector.rb` `lookup_and_filter_ips` | It cannot be used for partners (R4). |
| F5 | `FinalDestination::HTTP#connect` skips its own lookup when `ipaddr` is already set, and `FinalDestination#resolve` uses a separate Excon path. | `lib/final_destination/http.rb`, `lib/final_destination.rb` | A subclass can pin a vetted address without changing core. `resolve`/`get` must not be used for partner traffic (R4). |
| F6 | Core blocks an IP above 50 requests per 10 seconds or 200 per minute. | `config/global_settings.yml` | One request per change cannot reach 20 changes per second. Deliveries must be batched (R5). |
| F7 | nginx limits request bodies to 10 MB. | `config/nginx.sample.conf` | Files are fetched by the receiver, not posted by the sender (R10). |
| F8 | The category edit page needs `can_edit_category?` (admins, and moderators if configured). | `frontend/discourse/admin/routes/edit-category.js`, `lib/guardian/category_guardian.rb` | Category group moderators need a separate page (R13). |
| F9 | `CategoryModerationGroup` membership gives access to the review queue, deleted topics and all topics in the category. | `lib/guardian/*`, `app/models/reviewable.rb` `viewable_by` | The partner-moderator group must never be a category moderation group (R11). |
| F10 | The `can_close_topic?` family are `alias`es, bound to the original method. | `lib/guardian/topic_guardian.rb` | Overriding the shared method has no effect on them; each is overridden by name (R11). |
| F11 | Group names are limited to `max_username_length` (default 20) unless the group is `automatic`. `automatic` groups also cannot be edited in the admin UI. discourse-ai already creates custom `automatic` groups. | `app/models/group.rb`, `plugins/discourse-ai/lib/ai_bot/user_flair.rb` | The partner-mods group is `automatic: true` (R11). |
| F12 | `TopicCreator#setup_tags` falls back to creating any tag when `skip_validations` is set. | `lib/topic_creator.rb` | Tags are filtered before calling it (R7). |
| F13 | `Jobs.enqueue` waits for commit; `DiscourseEvent.trigger` does not, and `post_created` fires after the post's own commit. | `app/jobs/base.rb`, `lib/post_creator.rb` | Applying in one transaction is safe for jobs. Capturing outgoing changes needs a reconciler (R5, R7). |
| F14 | `Post#hide!` triggers `post_hidden`; `unhide!` triggers nothing. | `app/models/post.rb` | Hidden state is captured with a model callback (R5). |
| F15 | Mail to `*.invalid` addresses is dropped. | `lib/email/sender.rb` | Shadow accounts use such an address (R9). |
| F16 | `GlobalSetting` values are shared by every site in a multisite process. Hidden site settings are per site but live in the site's own database. | `app/models/global_setting.rb` | Permitted ranges are a global setting keyed by site (R4). |
| F17 | `db/structure.sql` includes bundled plugins' tables. | `db/structure.sql` | It must be regenerated with the migrations. |

## R1. Packaging

- **Decision**: a bundled plugin, `plugins/discourse-community-links`, module `CommunityLinks`, with ordinary Rails controllers, `Service::Base` services and FormKit/ui-kit front end. No core behaviour is changed; only registration files (`.gitignore`, `config/official_plugins.json`, `translator.yml`, `tsconfig.json`, `pnpm-workspace.yaml`, lockfile, `.github/labeler.yml`, `db/structure.sql`) are touched.
- **Rationale**: the spec fixes the plugin name. Every needed extension point exists (table in [plan.md](plan.md#extension-points-used)).
- **Alternatives considered**: core feature (larger blast radius, no need); JSON:API Kit endpoints (the Kit is under separate ownership and offers nothing this needs).

## R2. Link handshake and secrets

- **Decision**:
  - The link code holds the issuer's address, an invitation id and a random 256-bit key. It is shown once. The issuer keeps only a derived proof key, encrypted.
  - The accepting site proves knowledge of the key by signing its requests with the proof key. The issuer checks this **before** it stores or requests anything (FR-005).
  - The issuer then calls back the address **it typed in** when inviting. Only a site controlling that address can finish (FR-003).
  - The link secret comes from an X25519 exchange, authenticated by the proof key, passed through HKDF-SHA256. It is never transmitted (FR-007).
  - Callbacks run in background jobs on both sides; the UI polls.
- **Rationale**: deriving the secret straight from the code would let anyone who later finds the code decrypt or forge traffic. A synchronous callback could deadlock two small sites that are each waiting for the other's web worker.
- **Alternatives considered**: code used as the shared secret (code is pasted through chat and email); public-key signatures per site (sound, but departs from the existing signing format and makes "rotate the secret" less direct); OAuth (no central authority).

**Rotation.** The initiator asks the partner to rotate. The partner fetches the new public key from the initiator's **stored address** and returns its own. A thief holding only the old secret therefore cannot rotate either side. The old secret stays valid for 24 hours, or is dropped immediately on "revoke now", in which case inbound traffic is refused until the exchange completes (FR-008).

**At rest.** Secrets are encrypted with `ActiveSupport::MessageEncryptor` (AES-256-GCM) and a key derived from the application secret, as `plugins/discourse-workflows/lib/discourse_workflows/form_trigger_token.rb` does. If the application secret changes, decryption fails; the link is shown as "needs linking again" and sends nothing.

## R3. Request authentication

- **Decision**: every partner request is a `POST` with a JSON envelope, signed with the webhook format (`X-Discourse-Event-Signature: sha256=<hex HMAC of the raw body>`). The envelope includes sender, recipient, endpoint, a request id and `sent_at`. JSON responses are signed too, over the request id and body.
- **Rationale**: the existing format signs only the body, so everything that must be protected goes in the body. Naming sender and recipient defeats reflection (FR-032). Signed responses matter for approved private hosts using plain HTTP.
- **Freshness**: `sent_at` must be within 10 minutes; each change also carries `occurred_at`, which must be within 7 days. Change ids are unique per link and kept 30 days, so a replay always meets either the id check or the age check.
- **Alternatives considered**: signing headers (new format); a nonce store alone (unbounded, or replayable after expiry).

## R4. Network reach

- **Decision**: `CommunityLinks::PartnerHttp`, a subclass of `FinalDestination::HTTP`, used for every request made for a link. `connect` resolves the name, applies `CommunityLinks::AddressPolicy`, and pins one vetted address through `ipaddr`. Order of rules:
  1. Refuse always: loopback, unspecified, link-local, multicast, documentation and reserved ranges, known metadata addresses (including `169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`, `192.0.0.192`), and `blocked_ip_blocks`. IPv4-mapped and NAT64 addresses are unwrapped first.
  2. Refuse private addresses (RFC 1918, `100.64.0.0/10`, `fc00::/7`) unless an admin approved that exact host for this link **and** the address is in a range permitted by the operator.
  3. Allow the rest, if the host is the partner's address or a listed file host.
- `allowed_internal_hosts` is never consulted (F4). Proxy environment variables are ignored, since a proxy would do its own lookup.
- Each URL and redirect hop also passes `FinalDestination.new(url).validate_uri` plus our host and scheme rules. Signed requests never follow redirects. File requests follow at most 3, dropping the body and signature. As in core, only ports 443 and 80 are supported.
- **Permitted ranges**: `GlobalSetting.community_links_permitted_private_ranges` (environment variable `DISCOURSE_COMMUNITY_LINKS_PERMITTED_PRIVATE_RANGES`), empty by default. On multisite, entries must be written `<database>=<range>`; an entry without a database is ignored there, so one customer's range never applies to another (F16).
- **Rationale**: checking at connection time and pinning the result closes DNS rebinding. Neither a partner nor a site admin can widen the reach alone (FR-012).
- **Alternatives considered**: `FinalDestination.with_url_policy` (URL only, does not cover the address); a hidden site setting for ranges (an admin with database or backup access could change it).

## R5. Sending

- **Decision**: a database outbox (`community_links_outbound_changes`) that stores **references, not content**.
  - Event handlers add a row when an eligible post or topic changes. Rows for the same post that are still waiting are merged.
  - One sender runs per link. It takes waiting rows in order, asks `SharingPolicy` again for each, builds the payload from current data, and posts batches of at most 50 changes or 1.5 MB, no more often than once per second.
  - The receiver answers per change: `accepted`, `duplicate`, `refused` or `retry`. A `retry` holds later changes to the same topic only.
  - Failure of the whole request backs off for the link: 1 minute, doubling to 6 hours, for up to 7 days per change. Any valid request from the partner ends the wait at once.
  - A reconciler runs every 15 minutes and adds rows for eligible posts that have none. It covers a crash between a post's commit and its event (F13).
- **Rationale**: building at send time is what makes FR-030 true on every retry, and keeps post text out of delivery records (FR-066). Batching keeps a link at about 60 requests a minute (F6).
- **Alternatives considered**: core webhooks (4 retries, store payloads, one request per event, act as an administrator-level view); a job per change (no order, breaches F6).

**Echo.** Applying a change runs inside a thread-scoped marker that the capture handlers check. A second guard is structural: a post whose recorded home is another site is never sent, except its own connected author's edit (FR-024, FR-034).

## R6. What may be sent

- **Decision**: one class, `CommunityLinks::SharingPolicy`, answers "may this be sent on this bridge now?". It is used by capture, sender, reconciler, backfill, file endpoint and flag code. No other code decides.
- **Audience**: a category's audience is either "everyone" or its set of reading groups, with `login_required` noted. Category X is at least as wide as Y if X is readable by everyone, or every group reading Y also reads X, counting the fixed nesting of trust-level groups and admins/moderators within staff. Anything not provable this way counts as narrower.
- **Narrowing (FR-023)**: the audience agreed by each side is stored. A narrower current audience, including turning on `login_required`, pauses the bridge. This is checked on category and group events **and** at every send, so a missed event cannot leak.
- **Alternatives considered**: comparing actual members (correct today, wrong tomorrow when a group gains a member; expensive); `read_restricted` alone (treats all private categories as equal).

**Content written while sharing was stopped (FR-031).** When a topic comes back, posts created in the gap are recorded as `withheld` and are never sent. A shared post *edited* during the gap is marked `text_withheld`: its later text is not sent, because any later version may contain the restricted text. Deletion and hiding still are. Staff see a marker on such posts. The same applies to a topic's title.

**References to unshared posts.** A reply to a whisper or other unshared post is sent without its parent, and a quote of an unshared post loses its author, post and topic reference, so its existence is not revealed (FR-029).

## R7. Applying

- **Decision**: the receive endpoint verifies, stores and returns; a `low` queue job applies, one per topic at a time. For each change, in **one transaction**: lock the link and bridge rows `FOR SHARE`, re-check status, direction and mapping, apply, record the result, and clear the stored payload.
- Removal and pausing take the same rows `FOR UPDATE`. They therefore wait for a change in progress and no later one can start, which gives SC-009.
- Posts are created with `PostCreator` using `skip_validations`, `skip_guardian`, `skip_jobs`, `skip_events`, `reviewed_queued_post` and a `MirrorGuardian`; `enqueue_jobs` and `trigger_after_events` (both public) run after commit.
- `InboundPostPolicy` runs first and checks what the skipped validation would have: suspended or silenced local account, maximum length, blocking watched words (post and title), tag rules, and media/embed limits. Censoring happens when text is rendered and needs nothing extra.
- `MirrorGuardian` is a `Guardian` with every staff, group and trust-level power removed, no slow mode, and permission to move only within the mirrored tree. Edits pass it to `PostRevisor` through its `guardian` option (FR-047).
- **Convergence**: each topic status, title, tags and category keeps the time and site of its last change; the later one wins, ties go to the lower site id, and times more than 10 minutes ahead are refused. Without this, simultaneous close and reopen would leave the sites different for good (SC-004).
- **Backfill** uses `import_mode`, keeps original dates, sends no notifications, and runs on `ultra_low`.
- **Alternatives considered**: applying within the request (slow, and blocks web workers); posting as system and changing owner (wrong notifications and revision history).

## R8. Text conversion

- **Decision**: `raw` is sent with side tables for mentions, quotes and files. The receiver (`InboundText`) rewrites outside code blocks:
  - `@name` becomes the local counterpart's name if there is one, otherwise a zero-width character is inserted after `@` so it stays plain text. Group mentions and `@here` are always made plain.
  - Quotes are pointed at the local post through the mapping.
  - **Every** upload reference (`upload://`, `/uploads/`, `/secure-uploads/`, `/secure-media-uploads/`, `data-base62-sha1`, and absolute URLs to our own hosts' upload paths) not covered by this delivery's file list is replaced with plain text (F3, FR-060).
  - `#hashtags` are made plain, since they would resolve to unrelated local categories.
  - Polls, events, policies and other interactive blocks become a static quote with a link to the original.
- Rendered HTML is never accepted. An unexpected `cooked` field is ignored.
- **Alternatives considered**: an HTML entity for `@` (does not work: mentions are matched on decoded text in `frontend/discourse-markdown-it/src/features/mentions.js`).

## R9. Shadow accounts

- **Decision**: an ordinary, active, non-`staged` user with no password, a random `@community-links.invalid` address, trust level locked at 1, all email off and personal messages off. The record of being a shadow is the `community_links_remote_users` row.
  - Sign-in is refused at every route: no usable password or address, plus explicit refusals for impersonation, API keys, associated accounts, email change, staff grants and messages.
  - Names use `<partner-username>.<handle>`; the username part is shortened first so the handle survives the 20-character default limit, then a numeric suffix is added if taken.
- **Rationale**: `staged` looks like the natural fit but skips validation and is designed to be claimed (F2). Bots (negative ids) are excluded from review items, statistics and flags.

## R10. Files

- **Decision**: the post is created at once with a plain link where each file will be. A job then fetches the file and swaps in the real reference as a silent system edit, without a bump, revision or notification. A failed file simply stays a link (FR-061).
  - The receiver asks the partner's signed file endpoint for `{post, file}`. The partner checks that the post is shared and sendable now and that the file belongs to it; a secure upload must have that post as its `access_control_post` (FR-059). It returns the bytes, or redirects to a short-lived storage address on a listed host.
  - Downloads stop at the size limit as they stream, then go through `UploadCreator` with normal validation.
- **Rationale**: text stays fast (SC-002), and the sender never makes a private file public.
- **Alternatives considered**: waiting for files before posting (one slow file delays a conversation); sending bytes in the delivery (F7).

## R11. Partner moderators

- **Decision**: authority comes from `community_links_partner_moderators` rows only, valid when the bridge is active and `confirmed_at` is under 48 hours old. The group exists for staff to see, as the spec requires, and grants nothing.
  - The partner sends its complete list whenever it changes and every 6 hours. A list replaces the previous one, so a missed removal corrects itself.
  - The list contains the category's moderation group members, site moderators who can see the category, and admins. Suspended people are left out.
  - Local checks: a `Guardian` prepend that overrides `can_close_topic?`, `can_open_topic?`, `can_pin_unpin_topic?`, `can_toggle_topic_visibility?`, `can_delete_topic?`, `can_delete_post?`, `can_recover_topic?`, `can_recover_post?` and `can_move_topic_to_category?`, only for topics actively shared on that bridge which the person can already see. `is_category_group_moderator?` is **not** overridden (F9, F10).
  - Model validation refuses the group in category permissions and category moderation, and it is excluded from group settings.
  - Actions arriving from the partner run as the system user with an explicit context, and the staff log names the remote person and partner.
  - Flags are handled from the topic page through a plugin endpoint that offers agree, disagree, ignore and delete, never account penalties. `/review` stays closed to partner moderators.
- **Actions by others**: automatic changes (such as a closing timer) are sent as the site's own action and need the same permission. A trust level 4 member's action on a topic that began on the other site stays local.

## R12. Connecting accounts

- **Decision**: a browser round trip. Site A creates a request bound to the member's session; site B asks the signed-in member to confirm, naming the other account; the browser returns to A, which requires the **same session and user** and a final confirmation. The sites exchange the details through signed requests. The URL carries only a random single-use id, valid for 10 minutes.
- **Rationale**: the return check stops an attacker from sending a victim a link that would join the victim's account to the attacker's.
- Transferring earlier shadow posts uses `PostOwnerChanger` in batches with `skip_revision`. If the member cannot read the category, those posts stay with the shadow account (FR-047).
- **Alternatives considered**: matching emails (ruled out by the spec); codes pasted by the member (slower, and open to phishing).

## R13. Bridge management page

- **Decision**: one component used in two places. Admins see it as a tab in the category editor (`registerEditCategoryTab`). Other bridge managers reach it at `/community-links/categories/:id` from a "Community links" item in the category's navigation bar (F8).
- **Rationale**: giving group moderators `can_edit` would open every category setting (FR-017).

## R14. Removal, pausing and disabling

- **Decision**: removal sets the status in one short transaction, then clears waiting work, connections, partner moderators, approved hosts and groups in a job. Everything re-checks status, so cleanup speed does not matter for safety. The secret is kept only until the removal notice is delivered or 7 days pass, then erased; a small record of the link remains for notices on topics.
- A partner contacting a removed link gets `410` with `link_ended`. This is the only answer that ends a link; other errors, including a bare `410` from a proxy, are retried.
- With the feature off, plugin routes return `404` and handlers and jobs do nothing.
- **Copied site**: the site identity is stored with its address. If they no longer match (for example, a backup restored to staging), all link traffic stops until an admin confirms. Otherwise the copy would post to live partners.

## R15. Re-linking with the same partner

- **Decision**: if the same site identity and the same two categories are bridged again, existing copies are matched by home site and home id and reused. Posts written while unlinked are withheld, as in R6.
- **Rationale**: otherwise backfill would create duplicates of the 30 most recent topics.

## R16. Metrics

- **Decision**: five admin reports through `add_report`, computed from local tables. Nothing is added to public site statistics, because that would publish more than FR-010 allows. The cross-site figure in SC-011 is collected by hosting from the reports. **(confirm)**

## R17. Testing two sites

- **Decision**: three levels.
  - Most specs act as a scripted partner: they sign requests with a test helper.
  - Round-trip specs use the existing multisite support (`spec/support/multisite_helpers.rb`) with a test transport that hands requests to the other database's app.
  - A two-instance manual check is in [quickstart.md](quickstart.md).
- A `hostile_partner` spec directory covers SC-007 and SC-008: one example per attack listed in [contracts/partner-api.md](contracts/partner-api.md#refusals).

## Items to confirm

| Item | Who | Needed by |
|------|-----|-----------|
| The nine changes from the PRD in spec.md | PM, engineering lead, infrastructure | Before implementation of US1 |
| Permitted-range setting and Northwind's VPN range (R4) | Hosting | Before beta, 8 Feb 2027 |
| Partners on one hosting network share an outgoing address, so they share the 200 per minute limit (R5) | Hosting | Before beta |
| Partner moderator list includes site moderators and admins, not only the category's groups (R11) | PM | Before US6 |
| Text edited while a topic was private stays frozen on the partner (R6) | PM | Before US3 |
| How hosting collects SC-011 (R16) | PM, hosting | Before GA, 22 Mar 2027 |
| Security review of R2 to R4 and R12 | Security | Before beta |
