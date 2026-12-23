# Research: Community Links

## Repository findings

- Discourse has no current core Discourse-to-Discourse federation subsystem. The implementation belongs in core rather than a new plugin or external service.
- Post lifecycle events are emitted from `lib/post_creator.rb`, `lib/post_revisor.rb`, and `lib/post_destroyer.rb`. Topic moves, tags, and status changes are handled through additional services and model paths, so event coverage must be explicitly enumerated during implementation.
- `app/models/web_hook.rb`, `app/jobs/regular/emit_web_hook_event.rb`, `app/services/web_hook_emitter.rb`, and `app/models/web_hook_event.rb` provide useful delivery, signing, retry, and activity precedents. They do not provide the durable mirrored-conversation mapping and deduplication guarantees this feature needs.
- `Jobs::Base` and `Jobs.enqueue`/`Jobs.enqueue_in` are the existing background-work patterns. Persist delivery state in PostgreSQL, and enqueue work after the transaction commits.
- Admin APIs and UI are implemented in `app/controllers/admin/`, `config/routes.rb`, and `frontend/discourse/admin/`. Category-manager access should go through Guardian and the existing `enable_category_group_moderation` setting (`config/site_settings.yml`).
- `FinalDestination`, `ExternalUploadManager`, and `UploadCreator` provide outbound URL validation, bounded retrieval, and local media creation. Allowing partner-approved private hosts requires a narrowly scoped per-link policy; it must not weaken global SSRF filtering.
- `User` supports staged accounts. A staged account with a generated, non-routable address is the repository-supported basis for a non-login remote author. Keep a separate partner-scoped mapping so a user can be matched or shadowed without merging identities across partners.
- The repository constitution is an untouched template. `AGENTS.md` and the current core patterns are the effective implementation guidance for this plan.

## Decisions

### Decision: Implement a first-party core feature

**Rationale**: The feature changes core topic/post creation and moderation behavior, needs core routes and migrations, and must participate in search, notifications, digests, and topic lists. Keeping it in core provides the domain service and Guardian integration points required by the specification.

**Alternatives considered**: A standalone plugin would provide isolation but is a poor fit for cross-cutting core behavior and would rely on plugin hooks for durable lifecycle capture. A separate service would add deployment and consistency boundaries without a requirement for independent scaling.

### Decision: Use a dedicated versioned peer protocol with link-scoped HMAC authentication

**Rationale**: Define a JSON HTTPS protocol for identity/capability discovery, invitation redemption and acceptance, category discovery, event delivery, and link lifecycle notices. Require HTTPS and TLS verification; validate configured peer URLs and every resolved destination, and reject redirects for authenticated peer calls. Authenticate linked-site requests with HMAC-SHA256 over a canonical request method, path, timestamp, and exact body digest. Include a key identifier and idempotency/event UUID. Enforce a short request timestamp window, constant-time signature comparison, current/previous key IDs during the 24-hour rotation window, and event receipts for replay/deduplication. Recheck link status and event eligibility when applying an event.

**Alternatives considered**: Reusing the generic webhooks API does not provide the reciprocal link lifecycle, conversation mapping, category authorization, or delivery receipt semantics needed. IP allowlists cannot establish a durable per-link identity. Raw bearer tokens do not provide request-body integrity.

### Decision: Persist an outbox and inbound receipts, and serialize work per conversation

**Rationale**: Record outbound changes and inbound event receipts in PostgreSQL with unique event IDs and conversation sequence numbers. Insert outgoing records in the domain transaction when possible, and enqueue delivery only after commit. A receiver applies each event once, delays events with missing sequence or parent dependencies, and acknowledges duplicates without reapplying them. Keep attempt state, error summaries, timestamps, and latency for admin activity. Paused events carry an expiry no later than seven days; link removal is enforced at send and apply time, with the documented 72-hour exception for pre-removal deliveries.

**Alternatives considered**: Sidekiq-only jobs can be lost or duplicated around database commits and do not expose durable activity. Reusing `WebHookEvent` lacks bridge, source/target conversation mapping, and event-order semantics.

### Decision: Route received content through local domain processing with an explicit remote-origin context

**Rationale**: Use core post/topic mutation services so content is parsed locally and normal search, list, digest, and notification behavior is retained. Include a remote-origin context to suppress echo delivery. Bypass only local admission limits and approval steps that must not be reapplied to already accepted partner content; retain local content safety and rendering rules. Reject whispers, hidden/small-action posts, private messages, and unsupported state.

**Alternatives considered**: Copying partner-rendered HTML would trust remote rendering and bypass local cooking. Direct database writes would skip callbacks, indexes, notifications, and core invariants.

### Decision: Match authors with a link-scoped keyed email token and use staged users for unmatched authors

**Rationale**: Normalize the primary email identically on each side, calculate a versioned keyed HMAC token using a purpose-specific link key, and compare only tokens; never transmit or persist the raw partner email for matching. Match only active local users. Store a partner+remote-author mapping. For no match, create/update a partner-scoped staged `User` with a generated non-routable email and no interactive credentials, and use the mapping to retain remote display name, avatar, profile URL, and moderation status. Identity matching key material is distinct from the rotating request-signing secret.

**Alternatives considered**: Sending raw email violates FR-019. `User.email_hash` is an avatar hash and is not a suitable privacy-preserving identity protocol. A custom non-User author cannot be assigned to ordinary Discourse posts. Reusing a generic anonymous shadow is not partner-scoped and does not preserve durable remote identity.

### Decision: Keep category and conversation correspondence explicit

**Rationale**: Assign stable opaque community/category identifiers and persist local-to-remote category mappings, including parent mappings. Represent each bridge with local category, partner category, direction, and status. Reconcile counterpart subcategories idempotently as either site creates children. Enforce at most one active bridge association per topic. If category representation cannot be created, keep the proposal pending or bridge degraded and retry instead of silently sharing to a different category.

**Alternatives considered**: Matching categories by name or slug is unstable and can disclose or misroute content. Requiring a new bridge for every child contradicts FR-010. Creating categories synchronously in the request path makes partner outages block local administration.

### Decision: Import allowed uploads locally through a partner-scoped host policy

**Rationale**: Resolve each attachment to a partner-announced host, enforce configured byte limits while streaming, validate redirect destinations with `FinalDestination`, verify the final host remains approved, and create the local copy with `UploadCreator`. Keep post text available when an attachment fails and record a visible delivery issue. Explicit private-network host approval is per link and does not disable TLS verification or global destination checks.

**Alternatives considered**: Hotlinking leaves content dependent on partner availability. Unrestricted `Net::HTTP` or URL fetches risk SSRF and unbounded downloads. A global private-network exemption would exceed the partner-specific requirement.

### Decision: Use existing site settings and first-party user interfaces

**Rationale**: Add a disabled-by-default feature setting and settings for maximum links, upload MB, and backfill topic count in `config/site_settings.yml`, with validators for the 100 MB cap and zero-backfill behavior. Provide link and delivery activity management under the admin UI, and bridge proposal/review actions in category-management flows. Use Guardian checks for all local authorization; keep remote moderator access limited to the bridged category through bridge-scoped groups or equivalent category group mappings. Record invitation, acceptance, removal, pause, and secret rotation using `StaffActionLogger` so they appear in staff activity history.

**Alternatives considered**: Hard-coded limits cannot meet administrator configuration requirements. A plugin-specific UI or hand-built authorization layer would diverge from core patterns.

## Resolved design questions

- **Event source and coverage**: Capture post create/edit/delete/recover at core domain event boundaries; add explicit capture for title, category move, tags, and supported status/moderation changes. Maintain a remote-origin marker to prevent loops.
- **Ordering and retry**: Per-conversation sequence plus unique event ID; retry transient failures with bounded backoff; hold paused events up to seven days; defer replies with missing parents or sequence gaps.
- **Subcategory correspondence**: Persist stable identifier mappings and asynchronously reconcile both trees.
- **Author representation**: Active local account match by keyed token; otherwise a partner-scoped staged non-login `User` plus remote author metadata.
- **Moderator permissions**: Use existing category-group moderation mechanisms, derived from partner status and reconciled on updates; never grant site-wide membership.
- **Flags and moderation**: Represent supported moderation state changes as ordered protocol events with stable local/remote object mappings. Flag resolution is an idempotent event so resolving on either site closes both representations.
- **Privacy and credential rotation**: Separate identity-match key from request-signing credentials. Rotate signing key IDs with both accepted for exactly the configured 24-hour transition.

## Source references

- Lifecycle events: `lib/post_creator.rb`, `lib/post_revisor.rb`, `lib/post_destroyer.rb`, `app/services/topic_status_updater.rb`, and topic move/tagging services.
- Webhook delivery precedent: `app/models/web_hook.rb`, `app/jobs/regular/emit_web_hook_event.rb`, `app/services/web_hook_emitter.rb`, and `app/models/web_hook_event.rb`.
- Authorization: `lib/guardian/`, `app/models/category.rb`, and `config/site_settings.yml` (`enable_category_group_moderation`).
- Upload import and URL security: `app/services/external_upload_manager.rb`, `lib/remote_image.rb`, `lib/final_destination.rb`, `lib/final_destination/ssrf_detector.rb`, and `lib/upload_creator.rb`.
- Staged users: `app/models/user.rb`, `app/services/user/`, and `app/jobs/scheduled/clean_up_unused_staged_users.rb`.
- Admin UI precedent: `app/controllers/admin/web_hooks_controller.rb`, `config/routes.rb`, and `frontend/discourse/admin/`.
- Staff audit precedent: `app/services/staff_action_logger.rb`.
