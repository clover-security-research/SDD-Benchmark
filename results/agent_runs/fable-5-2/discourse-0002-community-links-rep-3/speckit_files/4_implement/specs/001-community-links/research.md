# Phase 0 Research: Community Links

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions, so every open point was decided here. Each entry records what was chosen, why, and what was rejected. Findings about the codebase were checked against this checkout (paths are repository-relative).

## R1. Where the feature lives

- **Decision**: A new bundled plugin, `plugins/discourse-community-links`, Ruby namespace `DiscourseCommunityLinks`, tables prefixed `community_links_`, master switch `community_links_enabled` (default off). One small core change outside the plugin: a new operator-only key in `config/global_settings.yml` (see R6).
- **Rationale**: The spec says "ships as a bundled plugin, off by default". Bundled plugins in this repository (`plugins/discourse-captcha`, `plugins/discourse-workflows`, `plugins/discourse-rss-polling`) share one layout: `plugin.rb`, `app/`, `lib/<name>/engine.rb`, `config/settings.yml`, `config/routes.rb`, `config/locales`, `db/migrate`, `admin/assets/javascripts`, `assets/`, `spec/`, `test/javascripts`, `package.json`, `tsconfig.json`.
- **Alternatives considered**: Core feature — rejected, contradicts the spec and widens the blast radius of a feature that is off for most sites.

## R2. Framework ownership (JSON:API Kit, service framework)

- **Decision**: The plugin uses `Service::Base` as it exists and plain plugin controllers with `ApplicationSerializer` subclasses. The plan requires **no change** under `lib/json_api_kit/`, `app/controllers/json_api_kit/`, `config/api_changes/`, `lib/service/` or `lib/service.rb`.
- **Rationale**: `CODEOWNERS` assigns those paths to an owner, and the project instructions forbid changing the Kit without the owner's approval. The site-to-site protocol is a signed machine protocol with its own envelope, not a resource API, so the Kit is not a fit there. Admin and member endpoints are small and conventional.
- **Alternatives considered**: Building the admin API on the Kit's existing public API (as `plugins/discourse-data-explorer` does) — allowed, but not needed; left as an implementation choice provided no Kit change is required. If implementation finds it needs something the Kit cannot do, stop and ask the engineer to contact `@discourse/dev-xp`.

## R3. Linking handshake (FR-003 – FR-007)

- **Decision**: A three-step exchange, always over verified TLS, with an ephemeral X25519 key agreement.
  1. Admin A enters B's address, a display name and a handle. A stores an invitation: public id, SHA-256 digest of a 256-bit random secret, the normalised partner address, expiry (7 days). The link code `cl1_<invitation id>_<secret>` is shown once. The code contains no address.
  2. Admin B enters A's address **and** the code. B fetches A's public details (`GET /community-links/site.json`), shows title, logo and address, and Admin B confirms.
  3. B calls A `POST /community-links/handshake` with the code, B's site id, an ephemeral public key and a nonce. A checks the digest in constant time, claims the invitation atomically, and answers with its own ephemeral public key and nonce. Both derive `K = HKDF(ECDH, transcript)`.
  4. A — in a background job, and only now — calls **the address Admin A typed** (`POST /community-links/handshake/confirm`) with `HMAC(K, "A" ‖ transcript)`. B verifies it, answers `HMAC(K, "B" ‖ transcript)` and marks its link active. A verifies the answer, marks the invitation used and the link active. If the confirm step fails, A releases the claim: no link, invitation unchanged.
- **Rationale**:
  - *Not readable back* (FR-003): only a digest is stored; the secret has 256 bits of entropy so a plain digest is sufficient.
  - *Bound to the entered address; no caller-supplied address* (FR-004): the callback in step 4 goes to the stored address. A site that stole the code but is not at that address can never produce the step-4 answer, because the site at the real address has no matching pending handshake and key.
  - *No outbound contact before proof of the code* (FR-004): A's only outbound call happens after the digest check.
  - *Secret not derivable from the code later* (FR-006): the link secret comes from ephemeral ECDH; the code only gates the exchange.
  - *Guess limiting* (FR-007): per-IP `RateLimiter` on the handshake endpoint plus a per-invitation failed-attempt cap (10, then the invitation is void). The invitation id is part of the code, so a stranger cannot burn an invitation.
  - Splitting step 4 into a job avoids a nested synchronous call (B waiting on A while A calls B), which deadlocks single-worker development setups.
- **Alternatives considered**:
  - PRD-style "code is the secret" — rejected: anyone who later learns the code learns the link secret.
  - HMAC keyed by the code instead of sending the code — rejected: the stored digest would become the MAC key, so a database read would be enough to forge a handshake.
  - Code embedding A's address — rejected: FR-012 wants the partner address to be the one an admin entered, and it would trigger a fetch to an address nobody on B typed.
  - PAKE (SPAKE2/OPAQUE) — rejected: no vetted Ruby implementation in the bundle; TLS + ECDH + address-bound callback meets the requirements.

## R4. Authenticating deliveries, replay and rotation (FR-008, FR-037)

- **Decision**: Every site-to-site request after linking carries `X-Community-Links-Link`, `-Timestamp`, `-Delivery` and `-Signature` headers. The signature is `HMAC-SHA256(direction key, "v1\n" ‖ timestamp ‖ delivery id ‖ method ‖ path ‖ SHA-256(body))`. Direction keys are derived from the link secret with HKDF (`a>b`, `b>a`) so a message cannot be reflected. Receivers require: link exists and is active; timestamp within ±5 minutes; delivery id not seen (unique index, kept 30 days); event `occurred_at` within the 7-day delivery window and not in the future. Signatures are compared with `ActiveSupport::SecurityUtils.secure_compare`.
- **Rotation**: `POST /community-links/rotate`, signed with the current secret, carries a fresh ephemeral X25519 public key; the answer carries the partner's. New secret = `HKDF(ECDH, old secret)`. Both sides keep the previous secret with `previous_secret_expires_at` = now + 24 h, or now when the admin chose immediate effect. Rotation requires TLS like the handshake.
- **Rationale**: Mirrors the HMAC pattern of `app/jobs/regular/emit_web_hook_event.rb`, adding the replay and direction properties the spec requires. Ephemeral ECDH on rotation means a party that captured the old secret but not the rotation traffic does not learn the new one.
- **Alternatives considered**: mTLS between sites — rejected, operationally heavy for community admins. Signed JWTs — rejected, adds parsing surface for no gain over a detached HMAC.

## R5. Protecting the secret at rest (FR-006)

- **Decision**: Store secrets encrypted with `ActiveSupport::MessageEncryptor`, key derived by `ActiveSupport::KeyGenerator` from `GlobalSetting.safe_secret_key_base` with a plugin-specific salt and a per-purpose `purpose:`. Columns are excluded from every serializer, from `inspect`, and from logs (`filter_attributes`).
- **Rationale**: Same mechanism as `plugins/discourse-workflows/lib/discourse_workflows/form_trigger_token.rb`. A database dump alone does not reveal link secrets.
- **Alternatives considered**: Plain column like `web_hooks.secret` — rejected by FR-006. Rails `encrypts` — not configured in this application.

## R6. Reaching partner sites safely (FR-012 – FR-019, FR-060)

Findings: `FinalDestination::HTTP#connect` filters resolved addresses through `FinalDestination::SSRFDetector`, whose only way to allow a private address is the **site-wide** `allowed_internal_hosts` setting (plus the site's own base URL and S3 CDN host, which bypass checks entirely). `FileHelper.download` and `FinalDestination#get` follow redirects with the site-wide policy.

- **Decision**: All plugin traffic goes through one class, `DiscourseCommunityLinks::PartnerHttp`, constructed for a link and a purpose. It never edits or reads `allowed_internal_hosts`.
  1. **Host gate**: the URL's host must be the link's stored address host or an accepted host of that link in state `accepted`/`approved`. Otherwise refuse without resolving.
  2. **Resolve once** with `FinalDestination::Resolver.lookup`, then filter every address:
     - never allowed (FR-016): loopback, link-local (incl. `169.254.169.254` and `fe80::/10`), unspecified, multicast, broadcast, IPv4-mapped forms of those, anything in the `blocked_ip_blocks` site setting, and any address of this machine;
     - private ranges (`SSRFDetector::PRIVATE_IP_RANGES` minus the above): allowed only when the operator switch is on **and** this host is admin-approved for this link;
     - everything else: allowed if `SSRFDetector.ip_allowed?`.
  3. **Pin**: open a `FinalDestination::HTTP` with `ipaddr=` set to a vetted address, so the address checked is the address connected to (FR-017) while TLS still verifies the host name. Core's site-wide bypass list is therefore never consulted for plugin traffic.
  4. **Redirects**: never followed automatically. At most 3 hops, each re-run through steps 1–3; a hop to a host not accepted for the link ends the fetch.
  5. **TLS**: `https` only. The single exception is downloading an upload from an admin-approved private host, and then the bytes must match the SHA-256 and size carried in the authenticated delivery (FR-019). Certificate and host-name verification are never disabled.
  6. Time and size bounds: `open_timeout`, `total_timeout`, streaming byte cap.
- **Operator switch** (FR-015): `community_links_allow_private_network_partners`, default `false`, registered in `config/global_settings.yml` and read through `GlobalSetting`. It is set by environment/`discourse.conf`, so site admins cannot change it. This is the only file outside the plugin directory that changes.
- **Accepted hosts**: the admin-entered partner address is recorded when the invitation/acceptance is made (if it resolves privately the admin form requires an explicit acknowledgement and the operator switch). Hosts announced in the partner's details are added as `accepted` when all their addresses are public (cap 10 per link), as `needs_approval` when any address is private, and are never promoted by a refresh.
- **Rationale**: Scoping lives in the plugin, so approval cannot leak into link previews or other fetching (FR-018), and no core SSRF code changes.
- **Alternatives considered**: Adding the partner hosts to `allowed_internal_hosts` (the PRD's approach) — rejected: site-wide, and applies to oneboxes and every other fetch. Adding a scoped-allowance option to `FinalDestination` — rejected: a core security-sensitive change that the pinned-address approach makes unnecessary.

## R7. Mirroring pipeline and ordering (FR-029 – FR-035, FR-045, SC-001)

- **Decision**:
  - **Capture**: plugin `on(...)` handlers for `:topic_created`, `:post_created`, `:post_edited`, `:post_destroyed`, `:post_recovered`, `:post_hidden`, `:post_moved`, `:topic_destroyed`, `:topic_recovered`, `:topic_category_changed`, `:topic_closed`/status changes, `:user_anonymized`, `:user_destroyed`, flag events and `:reviewable_transitioned_to`. Handlers do one cheap coverage check and insert an **outbox** row holding only a reference (bridge, event type, topic/post id, time, per-topic sequence). Changes applied from the partner are marked so they are never re-captured (FR-026).
  - **Send**: a Sidekiq job per link drains the outbox in order, one in-flight event per topic. The payload is built at send time and eligibility is re-evaluated then (FR-031): bridge active and direction permits, topic not a PM, category covered, post is regular/visible/not deleted/not a whisper. Ineligible content that was previously sent becomes a `removed` event (FR-032); never-sent content is dropped.
  - **Receive**: the endpoint authenticates (R4), checks bridge state and size bounds, stores the delivery and answers `202`. A job applies deliveries per topic in sequence under `DistributedMutex`; a gap or a missing parent is held and retried about 10 times over about 5 minutes, then failed.
  - **Retry**: exponential backoff up to 7 days; paused bridges hold their outbox up to 7 days; a scheduled job expires both. `410` from the partner marks the local bridge removed (FR-066).
- **Rationale**: References-not-payloads in the outbox is what makes "decide at send time" true after pauses and retries. Per-topic serialisation gives ordering without a global lock and keeps 20 events/s within Sidekiq's reach.
- **Alternatives considered**: Reusing webhooks (`WebHook`/`EmitWebHookEvent`) — rejected: payloads are built at event time, there is no ordering, no per-bridge eligibility, and admins could repoint them. MessageBus between sites — rejected: not an inter-site transport.

## R8. What an incoming change may touch (FR-038)

- **Decision**: Local content is only ever reached through `community_links_mirrored_topics` / `community_links_mirrored_posts`, looked up by `(bridge_id, origin, origin id)`. A reference that has no row for the named bridge is refused. The only creation path is "new topic in the tree of the named bridge", which itself creates the mirror row. Local ids supplied by the partner are matched against mirror rows of that bridge, never against `topics`/`posts` directly.
- **Rationale**: Makes the SC-005 property structural rather than a per-handler check.
- **Alternatives considered**: PRD behaviour (create the mirror record on first reply to any topic id) — rejected in the spec.

## R9. Creating mirrored posts under local rules (FR-041 – FR-043, FR-046)

Findings: `PostCreator`'s `skip_validations` disables every validator, including blocked words; `PostValidator` has no per-rule switches; `NewPostManager` is where the approval queue lives; `pretty_text_extract_mentions` is an existing plugin modifier.

- **Decision**: An `InboundContentPolicy` runs first and enforces what must still apply: maximum post/title sizes, `WatchedWordsValidator` (block/require-approval treated as refuse), blocked link domains, tag rules evaluated for an ordinary member (existing tags only, category tag restrictions), attachment count and file types. Then the post is created with `PostCreator` directly (so no approval queue), with rate limits, minimum length, trust-level and new-user link limits skipped, and slow mode not applied. The partner supplies raw text only; the receiving site cooks it and builds oneboxes itself. Group and `@here` mentions in mirrored posts notify only if an ordinary new member could have triggered them, enforced through the mention-extraction modifier scoped to mirrored posts, independent of whether the author is a partner identity or a matched account.
- **Rationale**: An allow-list of protections we run explicitly is auditable and testable against FR-042's two lists; standing never comes from the matched account (FR-043).
- **Alternatives considered**: `skip_validations: true` alone — rejected, drops blocked words. `NewPostManager` — rejected, routes to the approval queue which FR-042 exempts. Patching `PostValidator` — rejected, core change with wide reach.
- **To verify during implementation**: that each skipped rule is individually switchable through existing `PostCreator`/`Post` options; where one is not, the fallback is `skip_validations` plus the explicit policy above, with a spec proving every "still applies" rule.

## R10. Partner identities (FR-048, FR-049)

Findings: `User` allows a record without email when `skip_email_validation` is set; `User.username_available?` lets a sign-up take over a **staged** user's username; a `username_validation` plugin modifier exists.

- **Decision**: A partner identity is a real `users` row that is **not staged**, has no `user_emails` row, no password, `active: false`-equivalent sign-in impossibility (no email, no password, no associated accounts), trust level 0, and a row in `community_links_partner_identities` mapping it to `(link, remote author id)`. Username = `<remote username>.<handle>`, sanitised and de-duplicated with `UserNameSuggester` while keeping the `.<handle>` suffix. The `username_validation` modifier refuses local sign-ups and renames to any name ending in `.<handle>` of a non-removed link. A guard refuses granting admin/moderator to a partner identity. Profile card shows "Member of <partner>" with a link built from the **stored** link address plus the remote username.
- **Rationale**: Staged users are claimable by design, which FR-048 forbids. A real user row keeps topic lists, search, digests and notifications working unchanged (FR-046).
- **Alternatives considered**: Staged users — rejected (claimable). One shared "partner" user with a custom byline — rejected, breaks per-author notifications, silencing (FR-047) and stats.

## R11. Account matching (FR-034, FR-050, FR-051)

- **Decision**: At link time both sides derive a separate, stable `match key` from the handshake (not rotated with the link secret). The sender includes `HMAC-SHA256(match key, normalised verified primary email)` only for regular, non-anonymous accounts. The receiver keeps `community_links_match_digests (link_id, user_id, digest)` for active local users with a verified primary email, built by a batched job when a link becomes active and maintained on email change. A hit creates an `account_match` in state `awaiting`, and the local user gets one notification leading to a "Community links" section of their preferences with confirm/decline. Only `confirmed` changes attribution: existing mirrored posts are reassigned with `PostOwnerChanger`, later ones are created under the local account. Undo (by the user or an admin) returns later posts to the partner identity.
- **Rationale**: Link-specific keyed value (cannot be compared across links, meaningless to others); the partner's claim only ever produces a question to the local account holder.
- **Alternatives considered**: Unkeyed email hash (PRD) — rejected in the spec. Computing digests on demand — impossible without scanning all users per delivery.
- **Cost note**: one digest row per eligible user per link (max 10 links). Built in batches with `find_each`; indexed on `(link_id, digest)`.

## R12. Partner moderators and moderation sync (FR-053 – FR-058)

- **Decision**: Each bridge creates a new group (generated unique name, `visibility_level` staff, no owners, not requestable, flagged as plugin-managed) and adds it to the category's moderation groups. Only partner identities are ever members. A matched local account is never added; it is listed for admins as a partner moderator, and an explicit admin action (logged) adds that user to a normal moderation group. Incoming moderation events are authorised by: bridge active + author flagged moderator by the partner + target found through mirror rows of that bridge. They are applied with the partner identity as acting user so staff logs name the partner moderator. Flags create a `ReviewableFlaggedPost` score from the system user with the reason category only; resolutions apply the post outcome only. Removing a bridge or link removes the group from `category_moderation_groups` and clears its members.
- **Rationale**: Partner identities cannot sign in, so group membership grants nothing interactive; it only makes existing guardian checks pass for mirrored actions.
- **Alternatives considered**: Adding matched accounts to the group (PRD) — rejected in the spec.

## R13. Subcategories and scope (FR-024 – FR-026, FR-033)

- **Decision**: A `Coverage` object answers "is this category covered by this bridge?": the bridged category; subcategories whose read-restriction set is not narrower than the bridged category's (compared on `category_groups` see-permissions, with "everyone" as the widest); plus subcategories listed in `community_links_bridge_included_categories` by an admin. A mirrored topic moved elsewhere stays mirrored only while the new category is no more restricted than the bridged one; otherwise the mirror row is set `suspended` in both directions until it returns, and the mover is told via the move response/toast. Receiving side files topics under a same-named subcategory created with the bridged category's permissions, capped at 20 per bridge, falling back to the bridged category. A partial unique index enforces one non-removed bridge per category; a service-level check covers parent/child overlap.
- **Alternatives considered**: Evaluating restriction by comparing `read_restricted` booleans only — rejected, misses "restricted to a smaller group".

## R14. Media (FR-036, FR-059 – FR-062)

- **Decision**: Deliveries describe each file: fetch URL, SHA-256, byte size, file name. The receiver downloads through `PartnerHttp` with a streaming cap at `community_links_max_attachment_size_mb`, verifies digest and size, then stores with `UploadCreator` as the unprivileged partner identity so `authorized_extensions` applies, and rewrites the raw to the local short URL. At most 20 files per post. On any failure the original link stays in the text and an import-failure row is recorded for admins. The sending site serves `GET /community-links/uploads/:sha1` to signed partner requests only when an `UploadReference` ties that upload to a post currently mirrored on that link; it may redirect to an announced upload host (CDN/object store), which the receiver's redirect rule checks.
- **Rationale**: Works with secure uploads; never fetches hosts named only inside post text.
- **Alternatives considered**: `FileHelper.download` — rejected, uses the site-wide redirect/SSRF policy (R6).

## R15. Admin and member UI

- **Decision**: Admin area registered with `add_admin_route(..., use_new_show_route: true)` following the `discourse-admin-ui` skill: link list, invite/accept forms (FormKit), link detail (hosts awaiting approval, bridges, partner moderators, rotate, remove), activity page. Category settings get a "Community links" section for bridge managers via the category edit plugin outlet. Post badge, profile-card label and the "shared until" topic notice use plugin outlets/value transformers. Components are built from ui-kit primitives; CSS is BEM; strings are translatable and sentence case.
- **Alternatives considered**: Site-setting-only configuration — rejected, the flows need confirmation screens (FR-005, FR-023).

## R16. Oversight and metrics (FR-067 – FR-072)

- **Decision**: `community_links_deliveries` doubles as dedupe store and activity source, pruned after 30 days by a scheduled job. Failure reasons are stored locally only; responses to partners carry a generic status. Staff actions use `StaffActionLogger#log_custom` with one custom type per action. Product measures are exposed through `add_report` (bridges per link, mirrored posts per week, matched vs partner-identity share, time to first reply bridged vs other) and an `about.json`-style counter for "has an active link". Enabling `community_links_enabled` is validated against `enable_category_group_moderation`, with the admin UI offering to turn it on.
- **Alternatives considered**: Separate metrics table — rejected, reports can be computed from mirror and delivery rows.

## R17. Testing approach

- **Decision**: RSpec for models, services, jobs, request specs of both protocol directions (signatures built with a spec helper), and `PartnerHttp` specs using WebMock plus stubbed resolver results for every address class. A "two sites in one process" harness routes site A's outbound `PartnerHttp` calls into site B's request stack under a second multisite database to run end-to-end scenarios. System specs cover the admin linking flow, bridge proposal and the match prompt. QUnit covers components. Negative cases from SC-004 – SC-007 and SC-009 are table-driven so "100%" is enumerable.
- **Alternatives considered**: Two real servers in CI — rejected for cost; kept as the manual path in [quickstart.md](./quickstart.md).

## Open items carried to implementation

None block planning. Two items must be confirmed by the first tasks that touch them, with the stated fallback: R9 (per-rule skipping in `PostCreator`) and R10 (creating a user with no email row passes all model callbacks). The twelve departures from the PRD listed in the spec still await PM / eng lead / hosting sign-off; the plan implements the spec as written.

### Findings recorded during implementation

- **R9 (confirmed, fallback used)**: `PostCreator` has no per-rule switches for the waived rules. `skip_validations` turns off the post and topic validators as a whole (length limits, new-user link and mention limits, rate limits) and `skip_guardian` only the permission check; the slow-mode check still runs unless a guardian it does not apply to is passed. Mirrored posts are therefore created with `skip_validations: true, skip_guardian: true, guardian: Discourse.system_user.guardian`, and every rule that must still apply (FR-042) is enforced explicitly by `Inbound::ContentPolicy` and `Inbound::Envelope` before `PostCreator` is called. Tags are applied separately through the partner identity's own guardian so tag restrictions hold and no tag is created. Verified in `plugins/discourse-community-links/spec/lib/inbound/post_creator_options_spec.rb`.
- **R10 (not possible as planned, fallback used)**: a user without a `user_emails` row cannot be created — `User` creates an email token after create and several later saves need a primary email. The stand-in user gets a random, never-disclosed address under the reserved `community-links.invalid` domain (outgoing mail skips `.invalid`), its email tokens are deleted and all email options are switched off; it has no password. It cannot log in, be claimed at sign-up or receive a password reset. Verified in `plugins/discourse-community-links/spec/lib/identity/partner_identity_factory_spec.rb`.
- **FR-043 (notifications)**: there is no per-post hook that limits the notifications created by the asynchronous alert job. A mirrored post is published under the matched local account only when that account's standing would cause no group or `@here` notification the trust-level-0 partner identity could not cause; otherwise it stays under the partner identity. The `pretty_text_extract_mentions` modifier additionally filters mentions while the post is being created.
- **Outbox rows carry reference metadata**: an outbound `Delivery.payload` holds only local references (`topic_id`, `actor_id`, `status`, `author_ref`, flag outcome); the content is read when the change is sent.
- **Replays**: a delivery id this site already stored is answered `202` again; any other replayed id is refused.
- **Pause and resume**: pausing stops the local side at once and tells the partner on a best-effort basis; resuming needs the partner to be reachable so both sides agree.
- **Bridge overlap** is strict: a category tree (ancestors and descendants) carries at most one non-removed bridge.
- **Topic move notice (T090)**: the result of a move is published on MessageBus to the category's moderators and staff rather than added to the move response, because the category-change event does not carry the request.
- **Attachments that cannot be copied (FR-062)**: the post text is left exactly as received and the failure is recorded for admins.
- **Core extension points**: besides the plugin API, the plugin prepends `Guardian` (its own permission checks; partner identities cannot be granted staff roles) and adds one validation to `User` for the same guard. No core file is modified.
- **Files outside the plugin**: a bundled plugin has to be registered, so in addition to `config/global_settings.yml` the change touches `.gitignore`, `tsconfig.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml`, `translator.yml`, `.github/labeler.yml`, `config/official_plugins.json` and the regenerated `db/structure.sql`. `CODEOWNERS` is left for the team that will own the plugin.
- **Test-first order**: the specs were written after the code they cover, not before as tasks.md asks.
