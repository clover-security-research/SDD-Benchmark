# Phase 0 Research: Community Links

**Feature**: `001-community-links` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every choice below was made by the planner from the spec and from reading this repository, and is recorded here so it can be reviewed and reversed. Section 1 lists the decisions that most need a human look.

## 1. Decisions that need confirmation

### 1.1 Open risks carried from the PRD

The spec ("Carried from the PRD as written") says planning should not proceed past eight risks without a decision from the PRD owners and a security review. Neither was available. The planner's rule was: build what the approved PRD says, add a mitigation only when it is one the spec itself proposes, is cheap, and leaves the user stories and success criteria achievable; and make **security review of this section a release gate for the beta** (see plan.md, "Release gates").

| # | Risk (spec reference) | Planning decision | Deviates from spec? |
|---|---|---|---|
| R1 | Partner decides which local account a post belongs to (FR-035) | Build matching as specified, with two limits: **(a) local staff accounts (admins and moderators) are never matched** — a remote author whose fingerprint equals a staff member's gets a shadow user; **(b) the sending side only includes a fingerprint for an account whose primary email is confirmed.** A hidden site setting `community_links_match_staff_accounts` (default `false`) restores the PRD's literal behaviour if the owners want it. | **Yes — (a) narrows FR-035.** Regular members can still be impersonated by a malicious or compromised partner; that residual risk is accepted as PRD intent and listed for security review. |
| R2 | Email fingerprints are reversible (FR-035) | Built as written: unsalted SHA-256 of the lowercased primary email on the wire. Fingerprints are sent only inside author objects of post deliveries, never in bulk, and never exposed by any other endpoint. | No. Residual risk stays open. A per-link keyed fingerprint was not adopted because it changes the wire format the PRD fixes and does not stop the partner itself (who holds the key) from testing addresses. |
| R3 | Partner grants local moderation rights (FR-042) | Built as written. Reduced by R1(a) (a partner cannot make a local staff identity act), by FR-041 (no bridge management), and by logging every partner-mods membership change to the staff action log. | No. A matched regular member can still be made a category moderator by the partner. |
| R4 | Partner chooses private-network hosts we fetch from (FR-050 to FR-052) | **Private-network reachability is granted per host, per link, by a site admin.** Hosts that resolve to public addresses take effect automatically (US5 scenario 4 holds). A host that resolves to a private-network address is fetched only once an admin has approved that host for that link (at invite/accept time for the partner's own address, later from the link's detail page for newly announced hosts). | Partly. FR-051 forbids requiring a *site-wide* setting change; a per-link approval is not one. US5 scenario 4 holds unchanged for public hosts; a newly announced *private* host needs one click. |
| R5 | Shared topics keep flowing after leaving the bridged tree (FR-027) | Built as written, plus an always-visible "Shared with <partner title>" marker on every actively shared topic (the same notice component that shows the "was shared until" text of FR-060). | No (additive). |
| R6 | Bridges cover all subcategories, present and future (FR-015) | Built as written. The bridge proposal and acceptance forms state this in their help text. | No. |
| R7 | Category moderators decide what leaves the site (FR-011) | Built as written. Every bridge action is in the staff action log (FR-063). | No. |
| R8 | Plain transport for attachment downloads (FR-050) | Built as written: `http` is accepted for attachment and avatar downloads only; everything else requires `https`. Downloaded files go through the normal upload pipeline (type allow-list, size limit, re-hash). | No. |

### 1.2 Other planner decisions worth a second look

- **Bridge managers who are not staff cannot open the category edit page in core** (`Guardian#can_edit_category?` is admin, or moderator with `moderators_manage_categories`). The spec puts bridge management on "the community-links tab of a category". Decision: register the tab with `api.registerEditCategoryTab` for people who can reach the edit page, and render the same component on a plugin-owned route `/community-links/category/:category_id` reachable from a button on the category page for every bridge manager. No core permission is widened.
- **FR-023's exhaustive skip list has no matching switch in core.** `PostCreator`'s `skip_validations` skips everything (including watched words and the author-suspended check). See §6 for how the retained protections are enforced.
- **Shadow users have no email row at all.** Core supports creating a user without email validation (`skip_email_validation`), but an account with no `UserEmail` is unusual. The implementation must cover this with specs (mailers, digests, user serializers, admin user page). If a blocker is found, stop and report rather than adding a placeholder address, because the spec says "no email address".
- **The constitution file is an unfilled template.** Gates were taken from the repository's `CLAUDE.md` instead (see plan.md, Constitution Check).

## 2. Packaging and conventions

**Decision**: A bundled plugin at `plugins/discourse-community-links`, module `DiscourseCommunityLinks`, Rails engine mounted at `/community-links`, gated by `enabled_site_setting :community_links_enabled` (default `false`).

**Rationale**: The spec requires "a bundled plugin, off by default". Layout follows the bundled plugins already in the tree (`plugins/discourse-data-explorer`, `plugins/discourse-solved`): `plugin.rb`, `lib/<module>/engine.rb`, `app/{controllers,models,serializers,services,jobs}/<module>/`, `config/{settings.yml,routes.rb,locales}`, `db/migrate`, `assets/javascripts/discourse`, `admin/assets/javascripts`, `spec/`, `test/javascripts/`.

**Alternatives considered**: Building in core (rejected: spec says plugin; core changes would touch security-critical code such as `FinalDestination`).

**Stack facts read from the repo**: Rails 8.1 (`Gemfile.lock`), Ember 7.3 with `.gjs` components (`frontend/discourse/package.json`), Node 22/24, pnpm 12, PostgreSQL, Redis, Sidekiq jobs under `app/jobs/{regular,scheduled}`, RSpec + QUnit, `bin/rspec`, `bin/qunit`, `bin/lint`.

**No core changes are planned.** Everything uses existing extension points: `DiscourseEvent` hooks, `add_to_serializer`, `register_modifier`, `add_admin_route`, `StaffActionLogger#log_custom`, plugin outlets, `api.registerEditCategoryTab`, `api.registerValueTransformer`.

## 3. HTTP API style (and the JSON:API Kit)

**Decision**: Browser-facing endpoints are ordinary plugin controllers that call `Service::Base` services and render `ActiveModel` serializers, the long-standing plugin convention. Site-to-site endpoints are a separate, versioned JSON protocol (see `contracts/federation-protocol.md`). The plan uses **no** JSON:API Kit features and requires **no** change to it.

**Rationale**: `CLAUDE.md` says the Kit is being developed to a shared plan and must not be changed without its owner's approval (`CODEOWNERS`: `/lib/json_api_kit/` → `@Flink`). The site-to-site protocol has needs (raw-body HMAC signatures, uniform unauthenticated errors, no session, no CSRF) that are a fixed wire contract between two installations, not a resource API. Keeping the browser endpoints conventional avoids coupling a security-sensitive feature to a framework that is still moving. The service framework (`lib/service/`, same owner) is used through its public API only.

**Alternatives considered**: JSON:API Kit resources for links/bridges (as `discourse-data-explorer` does) — viable later; rejected now to avoid any chance of needing a Kit change mid-feature. If the implementer finds the Kit is the required style for new plugin APIs, they should use its existing API as-is and, if something is missing, stop and ask the engineer to contact `@discourse/dev-xp`.

## 4. Linking handshake and secret handling (FR-001 to FR-006, FR-009)

**Decision**:

- Each site has a stable random **site id** (UUID), generated on first use and kept in `PluginStore`.
- A **link code** is `cl1.` + base64url of `{ "u": <inviter base URL>, "i": <invitation id>, "s": <32 random bytes> }`. It is rendered once in the response to the invite action and never stored.
- From `s` both sides derive, with HKDF-SHA256 (salt = invitation id): a **handshake key** (info `community-links/v1/handshake`) and the **link secret** (info `community-links/v1/signing`). The inviter stores only the two derived keys (encrypted, see below) on the pending link row, so the code itself cannot be recovered.
- **Accept flow**: the accepting admin pastes the code → our server decodes it locally, fetches the inviter's manifest over `https` and returns a preview (title, logo, address); nothing is stored. On confirm, our server `POST`s the handshake to the inviter with our site id, address, and an HMAC over the transcript using the handshake key. The inviter checks, in this order and with one uniform failure answer: rate limit, invitation exists / unused / unexpired, HMAC, claimed address equals the invited address, then fetches the manifest **at the invited address** and requires its `base_url` to equal that address and its `site_id` to equal the claimed one, not be the inviter's own, and not belong to an existing non-removed link (FR-005). It answers with its own HMAC over the transcript (mutual proof), and both sides mark the link active.
- **Guess resistance (FR-006)**: `RateLimiter` per IP and globally on the handshake endpoint; every failure returns the same `404 {"error":"invalid_link_code"}` with constant-time comparisons.
- **Secret at rest (FR-004)**: secrets are encrypted with `ActiveSupport::MessageEncryptor` (AES-256-GCM) using a key derived from `GlobalSetting.safe_secret_key_base`, which is not in the database. No serializer exposes them.
- **Rotation (FR-009)**: the rotating side sends a `link.rotate` delivery, signed with the current secret, carrying a random nonce; both sides compute the new secret as HKDF(current secret, salt = nonce, info `community-links/v1/rotate`). The old secret moves to `previous_secret` with `previous_secret_expires_at = now + 24h`; verification tries current then unexpired previous.
- **Link handle** (used in shadow usernames): derived from the partner title's initials/slug, lowercased, 2–8 characters, unique among the site's links, editable by the admin at invite/accept time, fixed afterwards.

**Rationale**: Mutual HMAC proofs mean neither side trusts the other on the strength of the URL alone; the manifest check at the *invited* address is what binds the secret to the community the admin meant to invite. Deriving separate keys keeps the handshake proof from being usable as a delivery signature. Nonce-based rotation never puts a secret on the wire.

**Alternatives considered**: Public-key signatures per site (rejected: the PRD specifies a shared secret derived from the code; more moving parts). Storing a digest of the code and sending the code in the handshake (rejected: puts the secret on the wire). Storing secrets in a site setting marked `secret` (rejected: readable from a database dump).

## 5. Delivery transport, ordering, retries, replay (FR-029, FR-053 to FR-057)

**Decision**:

- One inbound endpoint, `POST /community-links/deliveries`. Authentication is an HMAC-SHA256 over `v1 \n timestamp \n method \n path \n sha256(raw body)` in a header, with the sender's site id in another header. Unknown site, bad signature, or timestamp outside ±5 minutes all return the same `401` body (FR-053).
- The controller verifies, enforces size (hidden setting, default 1 MB) and a per-link `RateLimiter` (hidden setting, default 1,800/minute — headroom over SC-007's 20/s), checks link and bridge state and direction (FR-054), refuses `queued_at` older than 7 days (FR-055), inserts the delivery row (unique index on link + direction + delivery id gives at-most-once), enqueues an apply job and returns `202`. A duplicate returns `200` with `duplicate: true`.
- **Ordering**: the sender stamps each content delivery with a per-shared-topic sequence number and sends a topic's deliveries one at a time in sequence (the send job takes a per-topic `DistributedMutex`). The receiver applies a topic's pending deliveries in sequence order under a per-topic mutex. A delivery that is waiting for an earlier sequence number or for a parent post waits up to 5 minutes (re-enqueued with short delays); after that it is applied if its real prerequisites exist, otherwise marked `failed` with the reason. Nothing is half-applied: each delivery is applied in one database transaction.
- **Retries (FR-056)**: the plugin owns the schedule in the deliveries table (`next_attempt_at`, `attempts`): 1 min, 5 min, 15 min, 1 h, 3 h, then every 6 h, until 7 days after `queued_at`, then `failed`. A minutely scheduled job picks up due rows; new rows are also enqueued immediately. `410 bridge_gone` marks the local bridge removed and discards its queue; `403 link_removed` marks the link removed.
- **Pause (FR-017)**: outbound rows for a paused bridge are `held`; resume releases them in order; a scheduled job marks rows held longer than 7 days as `dropped`.
- **Retention**: deliveries are pruned after 30 days by a daily job; because anything queued more than 7 days ago is refused, a replay cannot outlive its duplicate record.
- **Echo suppression (FR-030)**: inbound application runs inside a thread-local "applying delivery" scope that the outbound event handlers check; in addition each shared post stores the digest of the last content synced in either direction and an outbound edit whose digest equals it is not sent.

**Rationale**: Sidekiq's built-in retry cannot express "7 days, visible per delivery, cancel on unlink"; a table-driven queue gives the activity view (FR-064) for free. Sender-side serialisation plus receiver-side sequence checks is the simplest design that meets FR-029 without a global order.

**Alternatives considered**: Reusing core web hooks (`WebHook` / `Jobs::EmitWebHookEvent`) — rejected: no inbound side, no ordering, payloads are serializer output that includes cooked HTML, retry policy differs. MessageBus between sites — rejected: not designed for cross-site authenticated delivery. Synchronous apply in the request — rejected: SC-007 and attachment downloads.

## 6. Applying mirrored content (FR-022 to FR-028, FR-032)

**Decision**:

- Posts and topics are created with `PostCreator` under the author's local account with `skip_guardian: true`, `skip_validations: true`, `skip_jobs: false`, and edited with `PostRevisor` (`skip_validations: true`, `bypass_bump` as on the origin). `NewPostManager` is not used, so the approval queue is not entered.
- Because `skip_validations` skips more than FR-023's list, an explicit **inbound policy** object runs first and enforces what must still apply: the author's local account is not suspended or silenced (edge case "shadow user sanctioned locally" → refused and recorded); blocked watched words (`WatchedWordsValidator`) refuse the post; tags are filtered through the author's guardian with `DiscourseTagging` and disallowed tags dropped; attachments go through `UploadCreator` (allowed types, secure-upload handling). Protections that act after creation (censor/replace watched words at cook time, group-mention permission in `PostAlerter`, flag-on-watched-word) keep working because cooking and alerting run normally.
- **Authorisation comes only from the bridge (FR-024, FR-026)**: the delivery must name a bridge on the authenticated link that is active for the inbound direction, and the target must resolve through the shared-topic / shared-post tables for *that bridge*. A local topic id in a delivery is looked up as "shared topic on this bridge whose origin is us and whose origin id is N"; if there is no such row the delivery is refused with `not_shared` and recorded. Inbound deliveries never create a sharing row for a topic that originated locally; rows for locally-originated topics are created only when we send. New-topic deliveries create a mirrored topic and its row in the bridged tree.
- **Only raw text is accepted (FR-028)**: payloads carry `raw`, title, tag names and category path; any `cooked` field is ignored. Cooking, oneboxes and link previews are produced locally by the normal post-processing jobs.
- **Subcategories (FR-015)**: the payload carries the category path relative to the sender's bridged category (slugs and names). The receiver walks/creates the same path under its bridged category, capped at `max_category_nesting`, copying the bridged category's `CategoryGroup` permissions to anything it creates.
- **Moves (FR-027)**: sharing is tracked per topic, not per category. A category change inside the bridged tree is mirrored as a category change; a move outside the tree is not mirrored as a category change on the other side, and the topic stays shared. Conversion to a personal message ends sharing of that topic (`shared_topic.ended_at`) and sends a `topic.unshare` delivery.
- **Timestamps and position**: posts carry their origin `created_at`; per-topic ordering (§5) keeps post order identical on both sides (SC-004).

**Rationale**: `PostValidator` has no per-rule switches (only a wholesale skip, or skips keyed on `staged` users which would also grant trust-level bypass in `User#has_trust_level?`), so an explicit allow-list of retained checks is the only way to honour "this list is exhaustive" without changing core.

**Alternatives considered**: Marking shadow users `staged` to reuse validator exemptions — rejected: staged accounts pass every trust-level check and can be claimed at sign-up by email. Adding a core modifier to `PostValidator` — rejected for v1 to keep the change inside the plugin; worth proposing upstream later. Import mode (`import_mode: true`) — rejected: suppresses notifications and stats that FR-022 and FR-035 require.

## 7. Capturing local changes to send (FR-020, FR-021, FR-043)

**Decision**: `DiscourseEvent` handlers registered in `plugin.rb` create outbound delivery rows when the topic is (or becomes) shared on a bridge that sends:

| Change | Hook |
|---|---|
| New topic / reply | `:topic_created`, `:post_created` |
| Edit of text, title, tags, category | `:post_edited` (with the revisor's topic-change flags), `:topic_category_changed` |
| Closed / archived / unlisted / pinned | `:topic_status_updated` (from `TopicStatusUpdater`); pin changes that bypass it are caught by an `after_commit` on `Topic` for `pinned_at` |
| Post delete / recover | `:post_destroyed`, `:post_recovered` |
| Topic delete / recover | `:topic_trashed` / `:topic_destroyed`, `:topic_recovered` |
| Flags | `:flag_created`, `:reviewable_transitioned_to` |
| Converted to personal message | `after_commit` on `Topic` when `archetype` changes |

Eligibility filter (FR-021): regular posts only (`Post.types[:regular]`), not hidden, not whisper, topic archetype regular. A hidden post that is later unhidden is sent then as a new post. The exact event names and arguments must be re-checked against the code at implementation time; where an event is missing, use a model `after_commit` in a plugin-side extension module rather than patching core.

**Alternatives considered**: Polling for changes — rejected: cannot meet "within seconds" (SC-003).

## 8. Identity: shadow users and matching (FR-033 to FR-039)

**Decision**:

- A **remote author** row maps (link, partner user id) to a local user. First sight creates either a match or a shadow user; the mapping is then stable for that link.
- **Shadow user**: a normal `User` with no `UserEmail`, no password, `staged: false`, trust level 0, created only by the delivery applier. Username is `<partner-username>.<handle>` passed through `UserNameSuggester` rules with a deterministic numeric suffix on collision; name and avatar come from the payload (avatar downloaded under the media host rules, FR-039).
- **Cannot log in or be claimed**: no email means no password reset, no email login and no sign-up takeover (takeover needs a staged user with the same email). The plugin also adds model-level guards for users that have a remote-author row of kind `shadow`: adding an email, setting a password, granting admin/moderator, creating API keys, or impersonation are rejected (FR-038); the admin user page hides those actions for them.
- **Matching (FR-035, FR-036, R1)**: a plugin table holds SHA-256(lowercased primary email) per user, filled by a batched post-deploy job when the plugin is enabled and kept current from `UserEmail` commit callbacks. A payload fingerprint is matched only to a user who is `active`, not suspended, not silenced, not staged, not a shadow user, and (R1) not staff. The sender includes a fingerprint only when the author's primary email is confirmed.
- **Display**: `add_to_serializer` adds a small `community_link` object to post and user-card serializers; the frontend renders the "via <partner title>" badge beside the poster name and "Member of <partner title>" with a profile link built from the link's stored address plus `/u/<partner-username>` on the user card.

**Alternatives considered**: Storing the fingerprint in a core column on `user_emails` — rejected: core schema change for a plugin feature. Staged users — rejected (see §6).

## 9. Moderation and flags (FR-040 to FR-046)

**Decision**:

- Activating a bridge creates group `<category-slug>-partner-mods` (suffix on collision), `visibility_level: staff`, `members_visibility_level: staff`, no owners, not mentionable/messageable, and adds a `CategoryModerationGroup` row for the bridged category. Ending the bridge or link removes that row and clears membership in the same transaction (FR-046); the empty group is kept for audit.
- "Bridge manager" is checked by a plugin guardian extension: admin, or member of a moderation group of the category **excluding** groups recorded as a bridge's partner-mods group (FR-012, FR-041).
- Author objects carry `moderator: true|false` for the partner side of that bridge; the applier adds/removes the local account to/from the group and logs it.
- Inbound moderation deliveries are applied only if the payload's actor is flagged as moderator, or the action is delete/recover of the actor's own post (FR-044). They are applied with the core primitives (`Topic#update_status`, `Topic#update_pinned(status, false)` — never global, `PostDestroyer`) acting as the actor's local account or the system user.
- **Flags**: a local flag on a shared post sends `flag.create` without the flagger. The receiver creates a `ReviewableFlaggedPost` score via `PostActionCreator` as the system user, tagged in a plugin table so the pair is known. When either side's reviewable leaves `pending`, a `flag.resolve` delivery sets the other side's to the equivalent status with `perform` as the system user, using the "no penalty" variants so account penalties stay local.

## 10. Media import and fetching hosts (FR-047 to FR-052, R4)

**Decision**:

- Core's `FinalDestination::SSRFDetector` only has a global bypass (`allowed_internal_hosts`), which FR-051 forbids relying on. The plugin therefore has its own small fetcher used **only** for link fetches (manifest, categories, uploads, avatars, outbound deliveries):
  - It accepts a URL only if its host is in the link's host list (site host + announced upload hosts) and the scheme is allowed for that purpose.
  - It resolves the host with `FinalDestination::Resolver`, then filters addresses: public addresses must pass `FinalDestination::SSRFDetector.ip_allowed?` (so `blocked_ip_blocks` still applies); private-network addresses (10/8, 172.16/12, 192.168/16, 100.64/10, fc00::/7) are accepted only when that host row is admin-approved for private access; loopback, link-local and every other reserved range are always refused.
  - It connects with `FinalDestination::HTTP` to the vetted address by setting `ipaddr` before `start` (so core does not re-resolve; TLS verification stays on and uses the hostname), with timeouts passed to `start`.
  - It follows at most 3 redirects itself, re-running the full check on each hop (FR-050), and enforces the byte limit while streaming.
- Attachments are imported inside the apply job before the post is created: upload references in `raw` (`upload://`, absolute URLs on link hosts) are downloaded, stored with `UploadCreator#create_for(author_id)`, and rewritten to local `upload://` short URLs. Failures leave the original reference and append a note to the delivery's `media_errors` (FR-049).
- **Daily refresh (FR-052)**: a scheduled job re-reads each active link's manifest, updates title, logo and upload hosts only, and writes a staff action log entry (as the system user) when the host set changes. New hosts start unapproved for private access.
- **Outbound**: `raw` is sent with upload references expanded to absolute URLs on the sender's site or CDN host; the manifest's `upload_hosts` is built from the base URL host, `GlobalSetting.cdn_url`, and S3 CDN / bucket hosts in use.

**Alternatives considered**: Temporarily adding hosts to `allowed_internal_hosts` — rejected: site-wide and visible to every feature. Adding a per-call allow-list to `FinalDestination` — rejected for v1: change to security-critical core; could be proposed upstream. `FileHelper.download` — rejected: follows redirects to any host and cannot scope a private-address allowance.

## 11. Ending links and bridges (FR-058 to FR-060)

**Decision**: Removing a link runs in one service transaction: link → `removed` with `removed_at`; all its bridges → `removed`; partner-mods rows cleared; outbound rows discarded; then a single `link.remove` delivery is sent with its own retry schedule. Inbound checks read link status on every request, so the cut-off is immediate (no 72-hour grace, per the spec). `link.remove` for an already removed link is acknowledged with `200`. Shared-topic rows are kept with `ended_at`; the topic notice reads from them. Remote authors lose the ability to post because the only path that creates their posts is the applier, which requires an active bridge.

## 12. Admin and category UI

**Decision**:

- Admin page registered with `add_admin_route` (new plugin show route) with tabs **Links**, **Activity** and **Settings**, built per `.skills/discourse-admin-ui` with `DPageHeader`, `d-table`, `AdminConfigAreaCard` and FormKit forms. Invite and accept are sub-routes; the code is shown once in a modal with a copy button.
- Enabling: a setting validator on `community_links_enabled` refuses when `enable_category_group_moderation` is off, with a translated message; the plugin's admin page shows a banner with a button that switches that setting on (FR-062).
- Category bridge UI: one Glimmer component used by the edit-category tab and by the plugin route (see §1.2).
- Topic notice via the `topic-above-post-stream` outlet; post badge via `post-meta-data-poster-name`; user-card line via `user-card-after-metadata`.
- All strings in `config/locales/{client,server}.en.yml`, sentence case, with placeholders (FR-066). Styles in BEM under `assets/stylesheets`.
- Frontend code is JavaScript `.gjs` (business logic); if any serializer addition lands on a model that has a typed `Fields` interface, update the interface and its type test in the same change, per `CLAUDE.md`.

## 13. Oversight and measurement (FR-063 to FR-065)

**Decision**: Staff action log via `StaffActionLogger#log_custom` with custom types `community_links_link_invited|accepted|removed|secret_rotated`, `community_links_bridge_proposed|accepted|paused|resumed|removed`, plus system-authored entries for upload-host changes and partner-mods membership changes. The activity view is computed from the deliveries table (per link, per day, in/out counts, failures with last error, median of `applied_at - queued_at`). FR-065 measures are all derivable from plugin tables (links, bridges, shared posts with their `credited_as` kind, shared topics) and are exposed through an admin-only stats endpoint used by the Activity tab; no external telemetry is added.

## 14. Testing approach

**Decision**: RSpec for models, services, jobs and request specs (both protocol endpoints and browser endpoints), following `.skills/discourse-writing-rspec-tests`; QUnit component tests for the admin and category components; system specs for the link and bridge flows. Two-site behaviour is tested in one process by stubbing the partner with WebMock using the real signing code, plus a "loopback" helper that feeds a site's outbound deliveries into its own inbound endpoint under a second link identity. A dedicated security spec file attempts each prohibited action in SC-008 and each refusal in FR-026, FR-044, FR-050, FR-051, FR-053 to FR-055 and FR-059.

## 15. Unknowns

No `NEEDS CLARIFICATION` items remain in the Technical Context. The items in §1 are decided for planning purposes and flagged for human confirmation.
