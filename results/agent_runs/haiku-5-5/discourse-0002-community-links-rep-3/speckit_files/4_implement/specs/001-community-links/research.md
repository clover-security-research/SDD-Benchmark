# Research: Community Links

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

This file records the Phase 0 decisions. Each entry lists the decision, why it was chosen, and what was rejected. Items marked **Verify in spike** are assumptions about core behaviour that the first implementation task must confirm before dependent work starts.

No `[NEEDS CLARIFICATION]` markers were raised. The specification's assumptions (A-1 to A-18) already settle product questions, and the open technical questions below were decided here because no one is available to answer them.

Research was done by reading the repository directly (plugin conventions, core SSRF and HTTP code, posting and moderation APIs). No external web research was needed: every decision depends on this codebase's own patterns.

---

## R-01: Where the feature lives

**Decision**: Implement as a new plugin at `plugins/discourse-community-links/`, with the Ruby namespace `DiscourseCommunityLinks` and `enabled_site_setting :community_links_enabled` (off by default, FR-044).

**Rationale**: The spec ships the feature as an optional, off-by-default plugin (A-1). Plugins in `plugins/` already follow this shape: `discourse-solved` and `discourse-rss-polling` each have `plugin.rb`, an `engine.rb`, `app/`, `lib/`, `db/migrate`, `config/settings.yml`, `spec/` and `test/javascript`. Discourse loads them only when enabled, so the core is unaffected when the switch is off.

**Alternatives considered**:
- *Build into core*: rejected. A-1 requires an optional plugin, and the feature's surface is large enough to make core churn risky.
- *Separate service outside Discourse*: rejected. The feature reuses the receiving site's notifications, badges, search, digests, flagging and review queue (A-18). A separate service would need to reimplement all of them.

---

## R-02: Core change for private-host reachability (FR-040)

**Decision**: Add a narrow, optional per-call allowance to the core SSRF path. `FinalDestination` gets an `allowed_hosts:` option that is passed through `FinalDestination::HTTP` to `FinalDestination::SSRFDetector.lookup_and_filter_ips`. Only hosts named in that call can bypass the private-range filter. Every existing caller keeps its current behaviour because the option defaults to empty.

**Rationale**: The current code offers no per-call exception:
- `lib/final_destination/ssrf_detector.rb:67` builds `allowed_internal_hosts` from global settings only (the CDN and base URL, plus the `allowed_internal_hosts` site setting). The bypass at `:84` is also global.
- `lib/final_destination/http.rb:48` calls `lookup_and_filter_ips(@address, timeout:)` with no way to pass extra hosts.

A global setting would open private access for every caller and every link, which FR-040 forbids. A per-call option keeps the exception scoped to the link that declared the host.

**Scoping of the exception (security-sensitive, A-11)**:
- The exception covers only the declared host. It does not bypass `blocked_ip_blocks`, which stays enforced.
- Loopback (`127.0.0.0/8`, `::1`), link-local (`169.254.0.0/16`, `fe80::/10`) and cloud metadata addresses stay blocked even for a declared host. Only the other private ranges (RFC 1918 and ULA) become reachable, and only for that link's declared hosts. This is stricter than "any private address" and is a deliberate reading of "MUST NOT open other private addresses" (FR-040). It must be confirmed in security review (A-11).
- Redirects: each hop is revalidated, as CLAUDE.md requires (`FinalDestination#resolve`/`#get` or `validate_uri`). The per-call allowance applies only when the redirect target's host is the link's declared host.

**Alternatives considered**:
- *Add the partner host to the global `allowed_internal_hosts` setting*: rejected. It is global, it survives link removal, and it reaches every caller.
- *Make a plugin-local HTTP client that skips the check*: rejected. It would duplicate SSRF logic and could diverge from the core guard. CLAUDE.md says outbound requests to third-party URLs go through `FinalDestination::HTTP`.
- *Disable SSRF checks for partner requests*: rejected outright. Violates CLAUDE.md's SSRF rule.

**Verify in spike**: how `FinalDestination::HTTP` resolves and connects, so the option can be threaded without changing TLS verification. CLAUDE.md requires TLS and timeouts to be passed to `Net::HTTP.start(...)`, not set inside its block.

---

## R-03: Outbound and inbound transport

**Decision**: Deliveries are HTTPS `POST` requests with a JSON body. Each request carries:
- `X-CL-Link`: link identifier issued at handshake
- `X-CL-Delivery-Id`: UUID, used for duplicate detection (FR-024)
- `X-CL-Timestamp`: Unix seconds
- `X-CL-Signature`: `sha256=` followed by `HMAC-SHA256(secret, timestamp + "." + body)`

The receiver verifies the signature against the current secret, and against the previous secret while its 24-hour overlap is open (FR-005, FR-041). It also rejects timestamps outside a tolerance window to limit replay. Verification happens before the body is parsed or any content is read (FR-041). Comparison uses a constant-time function.

**Rationale**: `OpenSSL::HMAC` with SHA-256 is already used in core (`lib/discourse_connect_base.rb:153`, `app/models/email_login_code.rb:48`). A signed timestamp plus delivery id gives both authenticity and replay control with no extra infrastructure.

**Alternatives considered**:
- *Mutual TLS*: rejected. It would need certificate management per partner, which is heavier than the admin-entered invitation flow allows.
- *Bearer token only, no signature*: rejected. A stolen token would allow forged deliveries, and signing the body gives integrity as well.

---

## R-04: Outgoing ordering and retry

**Decision**: Outgoing deliveries for a link are dispatched through one serial lane per link and direction. A `Jobs::Base` job takes the next queued delivery in `origin_seq` order. A failed delivery is rescheduled with increasing waits (for example exponential, capped) and stays at the head of the lane until it succeeds or reaches its 7-day limit (FR-025). Batching sends several queued items per request to keep up with the expected volume (A-14).

**Rationale**: The spec requires changes to one topic to be applied in origin order (FR-023). Parallel sends could reorder them. Keeping one head-of-line lane per link preserves order without per-topic locks. A slow partner delays later items, but nothing is lost and the admin can see it on the activity page (FR-047).

**Alternatives considered**:
- *Parallel sends with per-topic ordering on the receiver only*: rejected. The receiver cannot recover an order that was never sent, and a retry could still arrive after a later change.
- *One lane per topic on the sender*: accepted as a later optimisation if one busy topic blocks others in practice. It is not needed for v1 at 20 deliveries per second (A-14).

**Verify in spike**: the cost of batching under the Sidekiq worker model that Discourse uses.

---

## R-05: Receiver ordering, parent waits and duplicates

**Decision**:
- Each delivery carries `origin_seq`, a per-link monotonically increasing sequence assigned at creation on the origin side.
- The receiver stores the last applied `origin_seq` per mirrored topic. A change with a higher sequence whose parent post has not arrived is held and retried up to 10 times, 30 seconds apart (edge case, spec line 143). It is then recorded as failed on the activity page.
- Duplicates are identified by `X-CL-Delivery-Id`. Identifiers are kept for 30 days (FR-024), which is also the retention for the delivery table.

**Rationale**: A per-link sequence gives a total order that is cheap to check. Per-topic last-applied tracking then enforces FR-023 without a global lock.

**Alternatives considered**: Vector clocks or per-post version numbers. Rejected as heavier than the single-origin, single-writer-per-topic model needs.

---

## R-06: Posting into a receiving site without posting rules (FR-020, FR-021)

**Decision**: Mirrored posts are created through `PostCreator` with `skip_validations: true` and `skip_rate_limits: true`, and the mirrored-content path bypasses trust-level and approval checks. Permission to post in a bridged category comes only from the bridge, not from group membership (FR-021). This is done by a Guardian extension, registered with `reloadable_patch` the way `discourse-solved` prepends `::Guardian` (`plugins/discourse-solved/plugin.rb`). The extension grants create and edit rights only for remote-author accounts and matched accounts, and only inside a category that has an active bridge.

**Rationale**:
- `PostCreator` already exposes `skip_validations` and `skip_rate_limits` (`lib/post_creator.rb` options, lines 37-38). These cover FR-020 directly.
- `skip_jobs` plus an explicit `enqueue_jobs` call lets the plugin keep post creation inside a transaction with its delivery bookkeeping.
- A Guardian extension is the established plugin mechanism for changing permission checks (precedent: `discourse-solved`).

**Alternatives considered**:
- *Add the remote author to a hidden group*: rejected by FR-021, which forbids remote authors from being members of any local group.
- *Post as a system user and keep the remote author as a display name only*: rejected. It breaks FR-027 and US4, where posts must show the partner person's name, avatar and profile link.

**Verify in spike**: that a remote-author `User` can be the author of a `PostCreator` post in a category it cannot otherwise post in, with the Guardian extension applied. This is the largest unknown in the plan. If the extension cannot be scoped cleanly, the fallback is to route mirrored posts through a dedicated `PostCreator` path that checks the bridge itself and does not call the category guardian at all.

---

## R-07: Remote-author accounts that cannot log in (FR-027, FR-028)

**Decision**: Each partner person on a link gets one `User` row, created once and recorded in `community_link_remote_authors` (unique on `link_id` plus partner person key). Such accounts:
- have no `UserEmail` record and an unusable password, so no login path is available;
- are `active: true` so they appear in topic lists, search and notifications like any member;
- use the username `<partner-username>.<link-handle>`, with a numeric suffix if already taken (A-3).

Username validity, including whether dots are allowed in Discourse usernames, must be confirmed before this is built. **Verify in spike.**

**Rationale**: This keeps the account visible to the receiving site's features while preventing login (FR-027). The `staged` flag was considered, but it is used during user import and excludes users from some lists, so it is not a good fit for accounts that must appear in normal listings.

**Alternatives considered**:
- *`staged: true` accounts*: rejected, see above.
- *A separate author table with no `User` row*: rejected. Topic lists, search and notifications all key on `User`, so the feature would have to reimplement them (A-18).

**Verify in spike**: that a `User` can be saved with no email record, the way `user.rb` validations permit for non-login accounts. Also confirm how `anonymous_shadow_creator.rb` handles the same problem, since it is the closest existing precedent.

---

## R-08: Email matching without transmitting emails (FR-029, A-13, A-17)

**Decision**: Each side computes `fingerprint = HMAC-SHA256(link_secret, lowercase(primary_email))` and sends only the fingerprint. The receiver looks it up in `community_link_user_matches`, a per-link table of `(link_id, user_id, fingerprint)` for active local users.

Matching is one-to-one per link (A-13): a local account is matched to at most one partner person, and the table has a unique index on `(link_id, user_id)` and on `(link_id, partner_person_key)`.

Fingerprints are recomputed by a job when the link secret is rotated, when a user's primary email changes, and when a user is deactivated or reactivated.

**Rationale**:
- A keyed HMAC is required. A plain hash of an email is trivially reversed by guessing common addresses. Keying with the shared secret means an outsider who sees fingerprints cannot test guesses.
- Both sides hold the same secret, so each can compute the same fingerprint from its own primary email with no key exchange.
- A stored table is needed because the lookup must be indexed. Recomputing HMACs over every user per delivery would not scale to 20 deliveries per second.

**Alternatives considered**:
- *Send the plain email's SHA-256*: rejected. Reversible by guessing, see above.
- *Match on username*: rejected. The spec says matching is by primary email only (A-13, US4).

**Trade-off**: Rotating the secret forces a recompute of fingerprints. The match table is rebuilt in a background job, and matches are briefly stale. This is acceptable because existing posts keep the author they were given (spec edge case, line 152).

---

## R-09: Bridge moderation and the partner-moderators group (FR-031, FR-032)

**Decision**: Each bridge has a staff-only `Group` (no owners) added as a moderation group of the bridged category through `CategoryModerationGroup`. Partner moderators are added or removed by delivery (FR-032). The group grants only what category moderation already grants (US5, scenario 4).

**Rationale**: `CategoryModerationGroup` (`app/models/category_moderation_group.rb`) and `Group#moderation_categories` already implement category moderation, so no new permission model is needed. `enable_category_group_moderation` must be on (FR-045, `config/site_settings.yml:1332`).

**Alternatives considered**: A separate moderator role outside groups. Rejected: it would duplicate permission checks.

---

## R-10: Flags on mirrored posts (FR-034)

**Decision**: A flag on a mirrored post creates a `ReviewableFlaggedPost` locally and sends a `flag.create` delivery. The partner creates its own reviewable. Resolution on either side sends a `flag.resolve` delivery that the other side applies through the existing reviewable actions. Sync is driven by the existing `reviewable_created` and reviewable transition events (`app/models/reviewable.rb`, lines 56 onwards).

**Rationale**: This reuses the existing review queue (A-18) rather than inventing a parallel one. A `flag.resolve` must not loop back: the receiving side marks the delivery so its own transition events do not emit a second resolve.

**Verify in spike**: the exact event names and payloads on `ReviewableFlaggedPost` transitions, and loop prevention.

---

## R-11: Media download and storage (FR-035 to FR-039)

**Decision**:
- Uploads are fetched through `FinalDestination::HTTP` with the link's declared hosts as the allowance (R-02), http or https only (FR-037).
- Host allowlist = the partner's base host plus its declared upload hosts. Any other host is refused before connecting (spec line 117).
- Size is capped by the admin-configured limit (default 25 MB, max 100 MB, FR-036). The download is streamed and aborted once the cap is reached, so a lying `Content-Length` cannot exhaust memory.
- Stored through `UploadCreator` (`lib/upload_creator.rb`), which already handles validation, sizes and image metadata. The post's raw text is rewritten to the local `Upload` URL.
- On any failure the original URL is kept and the error is recorded on the delivery (FR-038).
- Declared upload hosts are refreshed daily through a scheduled job (FR-039).

**Rationale**: `FileHelper.download` (`lib/file_helper.rb:94`) and `HotlinkedMediaDownloader` already solve download and size limits, and `UploadCreator` already validates imports. The plugin's job is only the host allowlist and the failure handling.

**Verify in spike**: whether `FileHelper.download` can enforce a byte cap while streaming and accepts the per-call allowance from R-02. If not, write the streaming loop in the plugin and reuse only `UploadCreator`.

---

## R-12: Rendering partner content (FR-026, SC-007)

**Decision**: Partner rendered HTML is never accepted. The receiver stores and cooks the raw text with its own rules (the existing `PrettyText` cooking path that `PostCreator` runs). Link previews are regenerated locally by the normal oneboxing path.

**Rationale**: This is the only way to satisfy SC-007 with the existing pipeline. Accepting partner HTML would bypass sanitisation.

**Alternatives considered**: Sanitise partner HTML before storing. Rejected: sanitisation rules differ between sites, so the two copies could disagree on display.

---

## R-13: "via" badge (FR-030, A-4)

**Decision**: Render the fixed "via [partner title]" badge in the post header by a plugin-registered post decoration. Text is fixed in v1 and not customisable (A-4). Colour uses the site's standard badge styling.

**Rationale**: A fixed string avoids a translation-per-link problem. It is marked for translation through plugin locale files.

---

## R-14: Admin surfaces and frontend conventions

**Decision**: Admin pages are added with `add_admin_route` (the `discourse-rss-polling` pattern) under `/admin/plugins/community-links`. Forms use FormKit, and layout and controls come from ui-kit primitives. Admin page structure follows the `discourse-admin-ui` skill. Plugin frontend code is JavaScript for business logic and TypeScript for platform-level code, following `discourse-frontend-conventions`.

**Rationale**: CLAUDE.md requires FormKit and ui-kit for forms and controls, and the admin surface is a set of config and activity pages, which the admin UI skill covers.

---

## R-15: Retention and cleanup

**Decision**: Scheduled jobs remove deliveries older than 30 days (FR-024), and expired invitations past their 7-day window. Held activity from a paused bridge is dropped after 7 days, with the failure recorded (US7 scenario 3). Removed links keep only the 72-hour grace window (FR-043) and then reject all inbound content.

**Rationale**: Discourse's scheduled jobs (`app/jobs/scheduled/`, for example `clean_up_email_logs.rb`) are the established pattern for retention.

---

## R-16: Testing strategy

**Decision**: RSpec under `plugins/discourse-community-links/spec` (models, services, jobs, requests), with the Discourse plugin helper. QUnit under `plugins/discourse-community-links/test/javascript` for admin UI. Run with `bin/rspec` and `bin/qunit` as CLAUDE.md requires. Each user story gets an independent acceptance spec based on the Independent Test in the spec.

**Rationale**: `discourse-rss-polling` and `discourse-solved` use this layout. The spec's Independent Test sections map directly to request and system specs.

**Test doubles for partners**: a second site is simulated by a request stub that serves the protocol endpoints. Real two-site tests are a later end-to-end check (see quickstart).

---

## Spike outcomes (recorded during /speckit-implement)

These were settled by reading the core code. No Ruby or database runtime was available in the implementation environment, so none of them has been executed. The runtime check is listed under each item.

- **T006 / R-06 (posting into a bridged category)**: `PostCreator` takes a `guardian:` option (`lib/post_creator.rb:98`), but a remote-author post is not in any local group, so a scoped guardian subclass was not needed. For replies, the category check at `lib/post_creator.rb:173` runs even with `skip_validations`, unless `skip_guardian: true` is set. For new topics, `TopicCreator` skips `ensure_can_create!` when `skip_validations` is set (`lib/topic_creator.rb:175`). **Decision: fallback.** Mirrored posts use `skip_validations`, `skip_rate_limits`, `skip_jobs` and `skip_guardian`. `MirrorPost` checks the bridge itself: the link is active, the bridge is active, the topic is in the bridged tree, and the author is a remote-author or matched account. No `Guardian` method is prepended, so `lib/discourse_community_links/guardian_extension.rb` is not created. **Known gap**: `PostCreator` still runs `guardian.affected_by_slow_mode?` for replies, so slow mode applies to mirrored replies. Runtime check: `spec/services/discourse_community_links/mirror_post_spec.rb`.
- **T007 / R-07 (remote-author users)**: `app/models/user.rb:167` requires a primary email unless `skip_email_validation` is set. `app/services/anonymous_shadow_creator.rb` uses that flag with a random password. Dots are allowed in usernames as long as they are not repeated and the name starts and ends with a letter or digit (`app/models/username_validator.rb:96`). **Decision**: create remote-author users with `skip_email_validation: true`, a random password and `<partner-username>.<link-handle>`. Runtime check: `resolve_author_spec.rb`.
- **T008 / R-02 (threading `allowed_hosts`)**: `Net::HTTP.start` applies every setter-named option before `connect`, so `allowed_hosts` is passed in the start options, as `total_timeout` already is. TLS and timeouts are not changed. `small_get` and `resolve` also receive the option. **Done** in `lib/final_destination.rb`, `lib/final_destination/http.rb` and `lib/final_destination/ssrf_detector.rb`. Runtime check: `spec/lib/final_destination/declared_hosts_spec.rb`.
- **T009 / R-10 (reviewable events)**: `:reviewable_created` (payload: reviewable) fires after commit on create. `:reviewable_transitioned_to` (payload: status symbol, reviewable, `acting_user:`) fires on `transition_to` (`app/models/reviewable.rb:551`). **Loop prevention**: an inbound `flag.resolve` runs inside a scoped flag (`DiscourseCommunityLinks::Applying`). The outbound hook checks the flag and does not send. Runtime check: `sync_flags_spec.rb`.
- **T010 / R-11 (byte-capped download)**: `FileHelper.download` enforces a byte cap while streaming, but it accepts no per-call host allowance (`lib/file_helper.rb:94`). **Decision**: the plugin streams through `FinalDestination::HTTP` in `Client`, with the declared-host allowance and a byte counter, then passes the file to `UploadCreator`. Core is not changed for this. Runtime check: `import_upload_spec.rb`.
- **T011 / storage and batching**: core has no ActiveRecord `encrypts` and no shared secret helper. Cookies use Rails' encryption with `secret_key_base`. **Decision**: `DiscourseCommunityLinks::SecretBox` encrypts `secret_current` and `secret_previous` with `ActiveSupport::MessageEncryptor` (aes-256-gcm), keyed from `Rails.application.key_generator`. Batching cost was not measured. Batches are capped at 50 deliveries per request, and this is a tuning point for the Sidekiq lane under load.

**Schema decisions made during implementation**
- Discourse rarely uses database foreign keys (`.skills/discourse-migration`). The FK columns in data-model.md are indexed, with no database constraint.
- Two identifiers were added to `community_link_links`. `link_key` is the random identifier this site issues, and `partner_link_key` is the partner's identifier. Requests carry the receiver's key in `X-CL-Link`, and the link paths use `link_key`. `secret_rotated_at` supports the admin response.
- `community_link_bridges.bridge_key` is the identifier shared with the partner (`bridge_ref` in delivery-api.md).
- Migration timestamps were chosen by hand (`20261224100001` to `20261224100006`). The generator could not be run here.

## Open items carried to implementation

Each of these must be confirmed by the first spike task before the work that depends on it:

1. R-06: remote-author posting. Settled by the fallback (see Spike outcomes); runtime check still pending.
2. R-07: saving a `User` with no email record, and username dot validity.
3. R-02: threading `allowed_hosts:` through `FinalDestination::HTTP` without changing TLS handling.
4. R-10: reviewable event names and loop prevention.
5. R-11: byte-capped streaming download, and whether it accepts the per-call allowance.
6. A-11 security review of the R-02 scoping rules, before merge.
