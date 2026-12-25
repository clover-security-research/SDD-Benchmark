# Research: Community Links

**Feature**: `001-community-links` | **Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md)

No clarification session was held. Each decision below was made without a reviewer, using the repository code as the evidence. Items marked **VERIFY** must be confirmed in the implementation step before the code depends on them.

## Repository evidence used

| Area | Where it lives | What it gives the feature |
|------|----------------|---------------------------|
| Plugin pattern | `plugins/discourse-solved/plugin.rb`, `config/settings.yml` | `enabled_site_setting`, plugin-scoped settings, `register_asset`, `add_to_class`, `add_model_callback` |
| Plugin routes | `plugins/discourse-rss-polling/plugin.rb` (`Discourse::Application.routes.append`) | Pattern for plugin-owned HTTP endpoints |
| Background jobs | `app/jobs/base.rb` (`Jobs::Base`), `plugins/discourse-rss-polling/app/jobs/` | Regular and scheduled job pattern for deliveries and purges |
| Outbound HTTP and SSRF | `lib/final_destination.rb`, `lib/final_destination/ssrf_detector.rb` | Connect-time private-address checks and redirect handling |
| URL policy hook | `lib/final_destination.rb` (`with_url_policy`, `validate_uri`) | Thread-local lambda that can only reject a URL (see R-02) |
| Category moderation | `app/models/category_moderation_group.rb`, `enable_category_group_moderation` in `config/site_settings.yml` | Grants moderation to a group for one category |
| Staff log | `app/services/staff_action_logger.rb` (`log_custom`, `log_topic_closed`, `log_post_deletion`, `log_post_recover`, ...) | Staff action log entries for admin and moderation actions |
| Review queue | `app/models/reviewable.rb`, `plugin.rb` `register_reviewable_type` | Flags become reviewables; the flag and review events drive cross-site resolution |
| Posts | `lib/post_creator.rb` (`skip_validations`, `skip_jobs`, `skip_events`, `skip_rate_limits`, `skip_guardian`), `lib/post_revisor.rb` (`skip_validations`, `skip_revision`, `skip_staff_log`, `bypass_bump`), `lib/post_destroyer.rb` | Create, edit and delete mirrored posts without re-triggering local rules, and with a flag to suppress outbound echo |
| Events | `DiscourseEvent.trigger` in `app/` and `lib/`: `post_created`, `post_moved`, `post_recovered`, `topic_closed`, `topic_category_changed`, `topic_recovered`, `topic_trashed`, `topic_destroyed`, `flag_reviewed` | Hooks for outbound change capture |
| Remote-like users | `app/services/anonymous_shadow_creator.rb`, `app/models/user_email.rb` (`missing-primary-email.invalid`) | Precedent for a placeholder, non-deliverable email on a system-created user |
| Uploads | `lib/upload_creator.rb` (`create_for`), `register_upload_in_use` | Store fetched files as local uploads and track usage |
| Site settings | `config/site_settings.yml`, `lib/site_setting_extension.rb` | Core settings and their access pattern |

---

## R-01: Ship as a bundled plugin, off by default

**Decision**: Create `plugins/discourse-community-links` with `enabled_site_setting :community_links_enabled`. The setting defaults to `false`, is not exposed to the client, and only site administrators can change it (via the normal admin settings UI).

**Rationale**: FR-048 and the PRD say the feature ships bundled and off. Discourse plugins in `plugins/` are bundled, and `enabled_site_setting` gives a single switch that the plugin checks before any hook, route or job runs.

**Consequence**: When the master switch is off, every event hook, the partner routes and scheduled jobs must return early. Outbound queued work must not be sent while the switch is off (edge case "Plugin off").

**Alternatives considered**:
- Core feature behind an upcoming-change flag: rejected. The feature has its own schema, protocol and admin UI, which fit a plugin better than core.
- Separate gem or external service: rejected. The spec requires Discourse-to-Discourse behaviour using this codebase's services.

## R-02: Private-network reachability per link (core change)

**Decision**: Add a per-call, scoped allowance to the SSRF path. Each outbound call from a link (profile, categories list, file download) carries an allowance limited to that link's partner host and the file hosts announced for that link. The connect-time check in `lib/final_destination/ssrf_detector.rb` accepts an address for an allowed host only when the host matches that allowance. Every redirect hop is checked against the same allowance. The change is a thread-local or explicit argument, similar in shape to the existing `with_url_policy` block, but it must be able to allow an address and not only reject a URL.

**Rationale**:
- The existing policy hook (`FinalDestination.with_url_policy`) runs in `validate_uri` and can only return false. It cannot make a private address pass the connect-time check in `ssrf_detector`.
- `SiteSetting.allowed_internal_hosts` is global. Using it would make partner hosts reachable for every feature on the site, which FR-038 forbids.
- The allowance is keyed by exact host, so it does not open other internal addresses.

**VERIFY**: The exact call sites in `ssrf_detector` where `host_bypasses_checks?` and the IP range checks run, and that the allowance is applied to each redirect hop (`FinalDestination#get` loop) and not only the first request.

**VERIFY result (T129, read only)**: The range filter runs in `SSRFDetector.lookup_and_filter_ips` for each resolved IP, after the existing `host_bypasses_checks?` early return. `FinalDestination#get` enters the allowance around `safe_get`, and its redirect path calls `get` recursively (`lib/final_destination.rb`, the `get(redirects - 1, ...)` call), so each hop re-enters it. Not exercised at runtime here (no Ruby, no specs run).

**Review**: This is a security-sensitive core change. It needs a reviewer from the security or dev-xp team before merge. It does not touch the JSON:API Kit, so `CODEOWNERS` does not block it.

**Security review required before merge (T129)**: The core change (T025) must not merge until a security reviewer has signed it off. Core files it touches:
- `lib/final_destination.rb` (the per-hop allowance wrapped around `safe_get` in `get`)
- `lib/final_destination/ssrf_detector.rb` (`with_allowed_hosts`, `scoped_host_allowed?`, the `ip_allowed?` range argument and its use in `lookup_and_filter_ips`)
- `spec/lib/final_destination/http_spec.rb`
- `spec/lib/final_destination/ssrf_detector_spec.rb`

Open review points (decision D16):
1. `FinalDestination#resolve` is not covered. The allowance is entered only in `get`, so a call that only resolves a host is not admitted.
2. Loopback and link-local addresses are admitted for a scoped host, as is every other `PRIVATE_IP_RANGES` entry, because the scoped path passes an empty private range list. `blocked_ip_blocks` still applies. The reviewer should decide whether these ranges (for example the cloud metadata address) stay refused even for a scoped host.

**Alternatives considered**:
- Extend `allowed_internal_hosts`: rejected (global scope, see above).
- Connect to the partner through a proxy: rejected (adds infrastructure, and the file hosts still need the same treatment).
- Leave private partners unsupported: rejected (FR-038 and the private-network customers).

## R-03: Transport and authentication of deliveries

**Decision**:
- Every delivery is an HTTPS `POST` of a JSON body to the partner's protocol endpoint, with headers `X-Community-Links-Link`, `X-Community-Links-Delivery` (UUID), `X-Community-Links-Timestamp` (Unix seconds) and `X-Community-Links-Signature` (`v1=` plus hex HMAC-SHA256).
- The signature covers `timestamp + "." + delivery_id + "." + raw_body`, keyed by the link secret.
- The receiver accepts a signature made with the current secret, or with the previous secret while the rotation window is open (24 hours, FR-005). Timestamps outside a ±5-minute skew are refused.
- The comparison uses a constant-time comparison.
- Deliveries for an unknown, pending, removed or inactive link, or for an unknown bridge, are refused with `404`/`403` and are not applied (FR-039, SC-005).
- **Amendment (D3, T117)**: Rotation needs a message that carries the new secret. `POST /link/rotation` (partner-protocol 5.2) is signed with the current secret and carries `{ "secret": ... }`. The sender calls it synchronously with the old secret and stores its new secret only after the partner answers `200`. It is not queued, because a queued copy would be signed with whichever secret is current when it is sent, and it would keep the new secret in a `Delivery` body. Protocol owners should confirm this message.

**Rationale**: HMAC over the body with a per-link secret satisfies FR-039 and FR-002 (secret unique per link). Including the delivery identifier and timestamp in the signed string prevents reuse of a captured body under a new identifier. The skew window limits replay of old signed bodies. Duplicate detection (FR-040) then handles repeated sends within the 30-day window.

**Alternatives considered**:
- Mutual TLS: rejected (operational burden for each partner).
- Bearer token per request: rejected (does not bind the body, so it does not prevent body tampering).
- Asymmetric signatures per site: rejected for v1 (more key management than the shared-secret model in the spec, which already says the secret is shared at handshake).

## R-04: Inbound endpoints are not session-authenticated

**Decision**: Partner endpoints (`profile`, `categories`, `deliveries`, `notices`, `handshake/preview`, `handshake/accept`) live under a dedicated plugin route prefix. They skip the session cookie and CSRF token checks for these routes only, because they are machine-to-machine calls authenticated by HMAC over the body (or, for handshake preview and accept, by the single-use invite code). Rate limiting uses the existing Discourse rate limiter keyed on link.

**Rationale**: A browser CSRF token cannot be issued to another server. The HMAC is the authentication, and it covers the body that is acted on. Non-partner endpoints keep normal CSRF protection.

**VERIFY**: The exact controller mechanism for disabling forgery protection on a plugin route without affecting other routes, and whether `ApplicationController` setup (current user, locale, rate limit) must be bypassed.

**VERIFY result (T027, re-checked in T130)**: `ApplicationController` calls `protect_from_forgery` (line 23) and runs `check_xhr` as a before action (line 52). `CategoriesController` skips `check_xhr` (line 20) and `verify_authenticity_token` only for its own actions, which is the pattern followed. `check_xhr` raises for non-JSON, non-XHR requests, so a partner `GET` without a `.json` suffix would fail. `current_user` comes from the session. `CommunityLinks::BaseController` therefore skips `verify_authenticity_token` and `check_xhr` (the pattern in `app/controllers/categories_controller.rb`) and overrides `current_user` to `nil`. Only partner routes use that base class. Other `ApplicationController` filters (theme, read-only mode, logs) still run and do not authenticate. Not exercised at runtime in this sandbox.

**Alternatives considered**:
- Authenticate via API key: rejected (per-user API keys do not match a server-to-server link, and they would be visible to staff).

## R-05: Outbound work is queued, persisted and retried through Sidekiq

**Decision**: Every captured change becomes a `Delivery` row first (status `queued`), in the same database transaction as the local change where the event allows it, and then enqueues `Jobs::CommunityLinksDeliverOutbound`. The job retries with exponential backoff from 1 minute up to a 6-hour cap for up to 7 days (FR-043), then marks the delivery `failed`. A paused bridge keeps deliveries `queued` (FR-014); the scheduled job expires queued items older than 7 days and notifies the administrator (User Story 7, scenario 3).

**Rationale**: A persisted delivery row gives duplicate detection, the activity page, failure reasons and the 30-day purge (FR-053) from one table. Sidekiq retries alone would lose the state needed for those.

**Alternatives considered**:
- Sidekiq retries only: rejected (no persisted record for the activity page, duplicate detection or pause queueing).
- A separate message broker: rejected (new infrastructure for one feature).

## R-06: Secret storage and "never displayed again"

**Decision**: Store the current and previous link secrets encrypted at rest with the application's encryption support, with a rotation timestamp for the previous secret. The secret is returned once in the handshake completion response and is never returned by any read endpoint or UI. Admin screens show a rotate action, never the value.

**Rationale**: HMAC needs the raw secret on both sides, so it cannot be hashed for storage. Encryption at rest protects database dumps, and the read paths never expose the value.

**VERIFY**: That the Discourse version in this checkout provides ActiveRecord encryption configuration (`active_record.encryption` keys in the site configuration) and how the keys are provisioned for plugins. If it does not, fall back to a secret derived from `Rails.application.secret_key_base`, and record that choice in data-model.md.

**VERIFY result (T022, re-checked in T130)**: Core configures no ActiveRecord encryption keys. A search of `config/` and `lib/` finds no `active_record.encryption` setting and no `ActiveRecord::Encryption.configure` call, and `config/initializers/100-secret_token.rb` line 6 sets `secret_key_base`. Not exercised at runtime here (no Ruby, no Postgres). Nothing under `config/`, `lib/` or `config/initializers/` sets `active_record.encryption`. `secret_key_base` is set in `config/initializers/100-secret_token.rb` from `GlobalSetting.safe_secret_key_base`. Choice: keys are derived from `Rails.application.key_generator` in an `after_initialize` block of `plugins/discourse-community-links/plugin.rb`, and recorded in data-model.md `Link`. The earlier derivation ran at plugin activation, which happens in `config/application.rb` before `100-secret_token.rb` sets `secret_key_base`. Rails memoizes the key generator on first use, so the earlier code could have bound it to the wrong secret. Operators must know that rotating `secret_key_base` makes stored link secrets unreadable.

**Alternatives considered**:
- Plaintext column: rejected.
- Hashed secret with a challenge-response scheme: rejected (the HMAC construction needs the key itself).

## R-07: Handshake with a single-use code

**Decision**:
1. Invite (site A, admin): create a `Link` in `pending` status with a random invite token. Store only a hash of the token and an expiry 7 days out. Display the code once: a base64url string encoding `{ "address": <A base address>, "token": <token> }`.
2. Preview (site B, admin pastes code): B calls A's `handshake/preview` with the token. A verifies the token hash, not used, not expired, and returns its title, logo URL, base address, announced file hosts and profile version. This does not consume the token. B shows these details and asks for confirmation.
3. Accept (site B, admin confirms): B calls A's `handshake/accept` with the token. A consumes the token in a transaction that prevents double use, generates the link secret, marks its side `active`, and returns the secret and its own profile. B stores the secret encrypted, marks its side `active`, and records the partner's details.
4. If B fails after A has consumed the token, the pending link on A remains `pending` with the secret not yet delivered. A's admin can remove it. Rejected at the consume step if already used (FR-001, User Story 1 scenario 4).

**Rationale**: Showing partner details before storing anything matches User Story 1 scenario 2. Consuming the token only on accept means preview cannot be used to burn a code.

**Alternatives considered**:
- Single-step accept with no preview: rejected (spec requires the confirmation step).
- Generate the secret on B and send it to A: rejected (the secret should originate on the site that creates the link, and the spec places creation in the handshake).

## R-08: Ordering, echo suppression and duplicates

**Decision**:
- Each mirrored topic has an origin sequence number, incremented on the origin site for every change to that topic and carried in each delivery (`topic_seq`). The receiver applies a topic's deliveries in `topic_seq` order, holding gaps until the missing sequence arrives or the timeout is reached (FR-041).
- A reply whose parent post is not yet mirrored is held and retried 10 times, 30 seconds apart; then the delivery is marked `failed` with a reason (FR-042).
- Duplicate deliveries are detected by `delivery_id` within 30 days (FR-040): accepted (HTTP 200) and not re-applied.
- While the receiver applies an inbound change, a thread-local flag suppresses outbound capture for that change, so the same change is not sent back.

**Rationale**: Per-topic sequencing gives the stated "same order on both sites" guarantee without a global lock. Thread-local suppression is the lightest way to stop echo, and it covers the callbacks that the applied change triggers (for example, `PostCreator` event hooks).

**VERIFY**: That the suppression flag covers all callbacks triggered by `PostCreator`, `PostRevisor`, `PostDestroyer` and category changes in the Discourse version checked out here.

**VERIFY result (T130, read only)**: Covered for every event the plugin captures. Each trigger runs on the same thread as the change, so the thread-local `EchoGuard` is still set when the capture subscriber checks it:
- `post_created`: `PostCreator#create`, `trigger_after_events` (`lib/post_creator.rb`).
- `post_edited`: `PostRevisor#post_process_post`, called after the transaction but still synchronously (`lib/post_revisor.rb`).
- `post_destroyed` and `post_recovered`: `PostDestroyer#destroy` and `#recover` (`lib/post_destroyer.rb`).
- `topic_status_updated`: `TopicStatusUpdater` (`app/services/topic_status_updater.rb`).
- `topic_category_changed`: `Topic` (`app/models/topic.rb`).

The `DB.after_commit` blocks in these files trigger no captured event. A grep of `app/jobs` and `lib/jobs` finds no captured event trigger. Not verified: `reviewable_transitioned_to` was read only at its trigger in `app/models/reviewable.rb`, and the jobs that `PostCreator` enqueues were not traced beyond that grep. Nothing was run.

**Alternatives considered**:
- Last-writer-wins by timestamp: rejected (the spec requires origin order, and clocks differ between sites).
- Disable all event hooks globally while applying: rejected (it would silence unrelated local events on the receiving site).

## R-09: Creating mirrored content without local posting rules

**Decision**: Mirrored topics and posts are created through the existing services with `skip_validations: true`, `skip_rate_limits: true`, `skip_jobs: false`, and the service's guardian bypass only where required. Remote-author and matched-user posts are created as the author user. The bridge's category-level permissions are checked by the plugin before creation (FR-024), so mirrored posts still follow the local category's permissions. Content is stored from the raw Markdown and cooked locally (FR-022).

**Rationale**: `PostCreator` already exposes `skip_validations` and `skip_rate_limits`, which covers FR-020 (trust-level, rate limits, slow mode, approval queue, minimum length, link limits) without a core change. Using the existing service keeps search indexing, notifications and digests working as FR-019 requires.

**VERIFY**: That `skip_validations` also bypasses the approval queue and slow mode checks in this version, and that `skip_guardian` is not needed for remote authors (they are not local group members, FR-020).

**VERIFY result (T130, read only, `lib/post_creator.rb`)**: The answer is no for slow mode and for `skip_guardian`, so this is an open defect.
- `skip_validations` skips the suspended-user check, the target-recipient checks, `TopicCreator` validation for new topics, the spam-host check and the `validate_post` event. `valid?` returns early at `return true if skip_validations?`.
- `valid?` runs two checks before that early return, and `skip_validations` does not skip them. The first is slow mode for replies (`guardian.affected_by_slow_mode?`, which applies to any human non-staff user, `lib/guardian/topic_guardian.rb`). The second is `guardian.can_create?(Post, topic)`, which is skipped only with `skip_guardian`. That check calls `can_create_post_on_topic?` (`lib/guardian/topic_guardian.rb`), which refuses a user below trust level 4 on a closed or archived topic.
- `CreateMirroredPost` passes `skip_validations` and `skip_rate_limits` only. A remote author or matched user therefore cannot reply to a closed, archived or slow-mode topic on this site. The reply is refused, and the delivery fails. FR-020 says mirrored content skips local posting rules, so this needs an owner decision (decision D120).
- The approval queue is not in `PostCreator`. It is in `NewPostManager`, which only `PostsController` calls, so calling `PostCreator` directly bypasses it.
- Rate limits are skipped (`@post.disable_rate_limits! if skip_validations? || skip_rate_limits`, `lib/post_creator.rb`).

Not run here.

**Alternatives considered**:
- Create posts with raw `Post.create`: rejected (skips cooking, search, notifications and topic counters).

## R-10: Remote authors and matched users

**Decision**:
- A remote author is a `User` created by the plugin, one per (link, partner user). It has no password, `active: false` so it cannot log in, and a placeholder email on the reserved `.invalid` domain (`<random>@remote-author.invalid`), following the `missing-primary-email.invalid` precedent in `user_email.rb`. The display name and avatar are taken from the partner profile and refreshed on each post (edge case "Partner renames a remote author"). The username is `<partner-username>.<link-handle>` (spec open question 3), with a numeric suffix on collision.
- A matched user is an active local account whose primary email fingerprint equals the one sent by the partner (FR-027). Matched users are never given a remote-author profile.
- Fingerprints are kept in `community_links_email_fingerprints` (user_id, fingerprint unique), computed as SHA-256 of the lowercased primary email. Rows are created on demand and on primary-email change (edge case "Email change"). Earlier attributions are not reassigned.
- A "Member of [partner title]" card on the remote-author profile links to the home profile (FR-026). Mirrored posts from either kind of author show a "via [partner title]" badge (FR-028).

**Rationale**: Using a real `User` record means posts, notifications, mentions and search work without changes to those systems. Placing the placeholder on `.invalid` guarantees it is never deliverable, which satisfies the intent of FR-025 and the "no email shared" rule.

**Consequence for the spec**: FR-025 says "MUST have no email address". Read literally, that conflicts with the core `User` model, which requires a primary email. The plan meets the intent (no deliverable address, nothing shared), and the plan flags the wording for the spec owner. Making email optional in core is a larger change affecting signup, login and mail paths, and was rejected.

**Alternatives considered**:
- Staged users: rejected (staged-user semantics are for pre-created accounts that can be claimed, which contradicts FR-025).
- Core change to allow email-less users: rejected for v1 (broad blast radius).

## R-11: Partner moderators and per-bridge group

**Decision**: Each bridge gets a `Group` with no owners, staff-only visibility, and a `CategoryModerationGroup` row linking it to the bridged category. Membership follows the partner: when a mirrored post says the author is a partner moderator, the matching local account (by fingerprint) is added; when a later post says they are not, it is removed (FR-030). No moderation rights are granted when no matching account exists (Assumptions).

Membership changes go through `GroupUser` creation and removal, with `DiscourseEvent` user-added and user-removed triggers already used elsewhere. The membership sync runs in the inbound apply job.

**Rationale**: Category group moderation is the existing mechanism, and it gives exactly the rights the spec allows (FR-031: no greater than existing category group moderation permissions).

**VERIFY**: That a group with no owners is valid under the `Group` model validations, and whether `enable_category_group_moderation` must be checked at each add (FR-049 requires it to be on before the plugin can be enabled; it is also checked at bridge acceptance).

**VERIFY result (T130, read only)**: A group with no owners passes the `Group` validations. `app/models/group.rb` validates name, membership and visibility fields, and nothing requires an owner. `app/services/groups/create.rb` defaults `owner_usernames` to `[]`. `enable_category_group_moderation` is checked at each sync as well as at proposal and acceptance: `Moderation::SyncMembership` (line 39) returns early when it is off, and `Bridge::Propose` and `Bridge::Accept` check it too. Not run here: the group save and the `CategoryModerationGroup` row were not exercised.

**Alternatives considered**:
- Per-user category moderator flag: rejected (not a per-bridge scope; the spec asks for a group).

## R-12: Moderation actions and flags across sites

**Decision**:
- Close, pin, unlist, archive, delete, recover and move within the bridged tree are captured from the existing events and mirrored as typed deliveries. The receiver applies them through the existing services (topic status changes, `PostDestroyer`, `PostRecoverer`-equivalent, category change) and records each action in the staff action log using `log_custom` with the partner context (FR-032, FR-051). The acting user is the matched local account or the remote-author user. Without a local match, the action is recorded against the system user with the partner username in the detail.
- Flags on mirrored posts create a `Reviewable` on the local site and a `ReviewMirror` row linking it to the remote reviewable key (FR-033). Resolving a review item on one site sends a resolution delivery; the other site resolves its linked reviewable with the same action.

**Rationale**: Reusing the existing reviewable and staff log keeps moderation tooling and audit consistent with local behaviour (spec Assumptions: "existing moderation tools ... are reused").

**VERIFY**: Which existing flag and review events are available for the resolution sync, and whether `Reviewable#perform` can be invoked on the receiving site without re-triggering the outbound resolution (echo suppression, R-08).

**Alternatives considered**:
- Mirror flags as ordinary post flags on each site: rejected (resolution would not sync, FR-033).

## R-13: Media copy and host allowlist

**Decision**:
- For each mirrored post, the receiver extracts image and attachment URLs. A URL is fetched only if its host equals the partner's base host or one of the file hosts announced in the partner profile (FR-035). Other hosts are not fetched, and the link is kept.
- Fetches go through `FinalDestination::HTTP` with the per-link allowance (R-02), a 30-second timeout and at most 3 redirects (Assumptions). Each redirect hop is validated against the same allowance.
- Size limit: 25 MB default, up to 100 MB (FR-034). Files over the limit or that fail are recorded against the delivery, and the original link is kept (FR-036).
- Fetched files are stored with `UploadCreator#create_for` and marked in use with `register_upload_in_use`. The post is rewritten to the local upload before cooking.
- Files copied from a mirrored post are sent back to the partner if the post is mirrored out again (FR-037), by including the file in the delivery payload when the partner does not already have it.
- Partner profile is re-read daily, so new file hosts are picked up without re-linking (FR-054).

**Rationale**: Copying into local uploads satisfies FR-034/SC-004 (survives the origin becoming unreachable). Using the same fetch path as other outbound calls keeps SSRF controls in one place.

**VERIFY**: The `UploadCreator` entry point for an already-downloaded file, and whether it validates against the site's allowed extensions (attachments may need the same rules as local uploads).

**VERIFY result (T130, read only)**: The entry point is `UploadCreator.new(file, filename, origin:).create_for(user_id)` (`lib/upload_creator.rb`), which `Media::Fetch` calls with a tempfile. Validation runs on the `Upload` model through `validates_with UploadValidator` (`app/models/upload.rb`, `lib/validators/upload_validator.rb`). For non-theme, non-export uploads that checks `SiteSetting.authorized_extensions`, so an attachment with a disallowed extension is not saved and is reported as `fetch_failed`. Not verified: the attachment size check was not traced, and `register_upload_in_use` is not called anywhere in the plugin (see D121). Copies are protected by core's upload references and the one-hour grace period (D114). Not run here.

**Alternatives considered**:
- Lazy fetch on first view: rejected (SC-004 requires display after origin is unreachable).
- Keep origin URLs only: rejected (FR-034).

## R-14: Staff activity page and metrics

**Decision**: The activity page is computed from `Delivery` rows (deliveries per day per direction, failures with `last_error`, median delivery time = median of `applied_at - queued_at` over successful deliveries in the last 30 days). The table is indexed on `(link_id, direction, created_at)`, and the per-day counts are computed by query, not stored.

**Rationale**: The 30-day retention (FR-053) bounds the table, so on-demand aggregation is cheap enough for a staff-only page.

**Alternatives considered**:
- Precomputed daily rollup table: rejected for v1 (not needed at 150 sites, and adds a second source of truth).

## R-15: Backfill

**Decision**: On bridge acceptance, a job enqueues the most recent N topics in the bridged category (N from `community_links_backfill_topic_count`, default 30, `0` disables), including closed topics and all their posts (FR-012, Assumptions). Backfill deliveries are ordinary deliveries with `topic_seq`, so the same ordering and retry rules apply. Live capture starts when the bridge becomes active, and the backfill and live queues are ordered by `topic_seq` per topic.

**Rationale**: Reusing the normal delivery path means backfill gets the same guarantees as live sync. It also avoids a special case in the receiver.

## R-16: Partner-reported removal and grace window

**Decision**:
- Removing a link marks it `removed` locally, stops all bridges on it immediately, stops outbound deliveries immediately (FR-044), and sends a signed removal notice (FR-045). If the partner cannot be reached, the notice is retried with the same delivery rules.
- Inbound deliveries queued before removal are accepted for 72 hours after removal (FR-047). The partner's delivery includes `queued_at`, and the receiver accepts a delivery only when `queued_at` is before the removal time and the receive time is within 72 hours of removal.
- A partner response that a bridge no longer exists marks the local bridge `removed` and stops its outbound changes (FR-043).

**Rationale**: Resolves the spec's conflict between G5 ("nothing crosses from removal") and the 72-hour grace, as the spec's Assumptions already decide. The grace applies to inbound only.

## R-17: Feature flags and upcoming changes

**Decision**: No upcoming-change flag. The master switch is the plugin's own `community_links_enabled` setting (R-01).

**Rationale**: The feature is a bundled, off-by-default plugin with its own rollout, so the plugin switch is the rollout control.

## R-18: Admin UI and category settings

**Decision**:
- Staff pages under the admin plugin area: link list (FR-004), link detail with secret rotation (no value shown), activity page (FR-052). Use `DPageHeader`, `d-table`, and the admin config area card pattern (`discourse-admin-ui` guide).
- Category bridge panel in category settings, for bridge managers: choose an active link, see the partner's publicly visible categories (FR-009), choose direction, propose, and pause, resume or remove. Use FormKit for the proposal form.
- Handshake UI: a code input for accept with a preview step, and a code display (shown once) for invite.
- Strings are sentence case and translatable, with placeholders.

**Rationale**: Follows `CLAUDE.md` (ui-kit primitives, FormKit, translatable strings) and the admin UI guide.

## R-19: Protocol versioning

**Decision**: Every partner request carries `X-Community-Links-Protocol: 1`. The partner profile lists the protocol versions it supports. A receiver refuses a delivery whose version it does not support, with a clear error and no apply.

**Rationale**: Allows protocol change without breaking existing links. Spec Assumptions say the bridge protocol can add per-bridge filters later without changing the protocol, so v1 keeps the wire format minimal.

## R-20: Unresolved items carried into later steps

These are not blockers for the plan. Each has a planned check.

| Item | Where it is checked | Owner |
|------|---------------------|-------|
| Scoped SSRF allowance design and review (R-02, T129). Core files: `lib/final_destination.rb`, `lib/final_destination/ssrf_detector.rb`, `spec/lib/final_destination/http_spec.rb`, `spec/lib/final_destination/ssrf_detector_spec.rb`. Open points: `resolve` not covered; loopback and link-local admitted for scoped hosts (D16) | Security review before merge (not yet done) | Security reviewer |
| Placeholder email wording vs FR-025 (R-10) | Spec owner | Spec owner |
| Fingerprint as a privacy-sensitive identifier sent to partners (spec Assumptions) | Privacy review before beta | Privacy reviewer |
| Trust model for partner moderator rights (spec Assumptions) | Privacy and security review before beta | Security reviewer |
| Secret encryption configuration (R-06, VERIFY) | Implementation | Implementer |
| Callback coverage of echo suppression (R-08, VERIFY) | Read in T130: covered for captured events | Implementer |
| Approval queue and slow-mode bypass of `skip_validations` (R-09, VERIFY) | Read in T130: slow mode and `can_create?` are not bypassed, an open defect (D120) | Implementer |

## Decisions made without a reviewer

All decisions above were taken by the planning step without a human reviewer, as the request required. The ones a reviewer is most likely to overturn are:

1. **R-02**: The core SSRF change. A reviewer may prefer a different mechanism, but the spec's requirement cannot be met without some core change.
2. **R-10**: The placeholder email, which departs from the literal wording of FR-025.
3. **R-03**: HMAC over body with a shared secret, rather than asymmetric signatures.
4. **R-16**: The grace window applies to inbound only, as the spec's Assumptions already decided.
