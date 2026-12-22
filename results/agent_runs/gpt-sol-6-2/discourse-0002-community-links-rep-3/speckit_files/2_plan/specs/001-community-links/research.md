# Research for Community Links

## Plugin and staff experience

**Decision** — A bundled engine owns routes, settings, models and jobs. Admin pages follow bundled plugins such as RSS Polling and Workflows. Category controls use existing Guardian category-group moderation and expose peer category names after authorization. Use translated UI strings, FormKit and admin UI primitives.

**Rationale** — Existing plugin conventions isolate optional behavior and preserve ordinary content behavior when disabled.

**Alternatives considered** — Core feature flags and a separate service would widen the deployment or ownership surface.

## Bilateral trust and outbound connections

**Decision** — Bind invitations to both canonical site identities and confirm displayed metadata. Use separate per-direction credentials, encrypted at rest, with a key identifier and an expiring previous version. Authenticate control and data requests with versioned, request-bound signatures and replay checks. Require local approval for API and media origins. Use FinalDestination URI validation plus its connection-time protections at each permitted hop. Refresh metadata daily. Approve a private destination only through a supported local outbound-policy configuration with approved network connectivity. Use TLS by default and allow protected private HTTP only where site policy permits.

**Rationale** — Companion authorization, transport authentication and outbound policy cover different trust boundaries. A metadata refresh cannot extend local authorization.

**Alternatives considered** — Shared global secrets and trusting advertised URLs would give peer metadata authority over unrelated destinations.

## Delivery, conflicts and retention

**Decision** — Use a transactional outbox, a durable receiving ledger and Sidekiq jobs scoped by link and topic. Assign a stable origin ID per object and sequence each site's stream per topic. Hold gaps and missing parents, retry dependencies, and use stable event identifiers across backfill and live handoff. Use a logical clock advanced on receive, with stable site-ID tie-breaking, for concurrent changes to each replicated field or state. Persist delete/recover versions and keep dedupe independent of the seven-day retry window. Use a consistent link-then-bridge locking order for application and lifecycle transitions. Keep lifecycle control delivery independent of the content queue.

**Rationale** — Durable mappings and convergent updates handle retransmission, simultaneous changes and topic moves. The receiver's apply transaction establishes the local removal cutoff.

**Alternatives considered** — Sidekiq-only queues, direct synchronous callbacks and wall-clock last-writer-wins leave gaps around commit, outage or clock skew.

## Conversation ordering and native behavior

**Decision** — Persist an agreed reply ordering key built from a per-topic logical clock and stable site/object identifiers, with parent-before-child dependencies. Keep native post IDs, post numbers and references stable. For tracked topics, project the agreed order in native topic reads, pagination and cursors wherever the displayed conversation order is exposed. Exercise unread tracking, deep links and notification excerpts against reordered arrivals. Use native lifecycle operations with a delivery-only validation context and suppress outbound echo while keeping recipient-side indexing and notifications.

**Rationale** — Concurrent replies on two sites can receive different native append positions. Reassigning existing post numbers would break URLs, reply references and read state.

**Alternatives considered** — Arrival order diverges between peers. A synchronous global sequencer makes normal local posting dependent on peer availability.

## Identity and moderation

**Decision** — Use link-scoped shadow identities with no authentication eligibility. Automatically reuse a local account after each site can attest primary-email verification and an approved private equality protocol proves a unique current match. Use a reviewed, malicious-peer-resistant private matching design with proof bound to site pair, user identities and current verification state. Require independently trustworthy proof of mailbox ownership and fall back to shadows if it is absent, stale or ambiguous. Keep delegation in bridge eligibility records alongside the ownerless staff-visible group. Recheck eligibility, shared-topic membership, active bridge and current local category scope for each delegated action.

**Rationale** — A matching assertion or a hash of a guessable email cannot independently establish ownership. Ordinary group membership can grant access outside the bridge.

**Alternatives considered** — Email exchange, plain email hashes, partner-only assertions and ordinary moderation memberships violate the specified boundaries.

## Uploads and local access

**Decision** — Download only approved sources through the shared connection policy, using bounded streaming and normal upload security checks. Create a destination-owned upload through the native upload pipeline and associate it with the receiving post under destination policy. Rewrite and recook the source with a stable media mapping, retain original references on failure and record diagnostics. Keep imports outside the final delivery lock and attach them only after the transactional apply gate passes.

**Rationale** — Destination ownership preserves access after peer outage. Bounded downloads and separate preparation avoid holding transactions over network calls.

**Alternatives considered** — Hotlinks depend on the peer. Sharing raw object-store URLs can bypass receiving access checks.

## Repository integration checks

- Capture creation and revisions through `lib/post_creator.rb` and `lib/post_revisor.rb`, deletion and recovery through `lib/post_destroyer.rb`, category and tag changes through `app/models/topic.rb` and `lib/discourse_tagging.rb`, and topic states through `app/services/topic_status_updater.rb`. Verify transaction placement of each hook and add narrow generic in-transaction extension points where necessary. Export an opening post and its topic once. Keep an after-commit wakeup and periodic sweep for the outbox.
- Verify slow-mode and post-save approval separately in PostCreator. Leave ordinary recipient-side jobs enabled. Use content-free retractions when a formerly shared post becomes hidden, and send its eligible revision when it becomes visible again. Filter small actions generated by topic state updates.
- Use staged backing for shadows only with a managed marker that prevents claiming, login and unstaging through every native path. Keep per-post attribution independent of the current author mapping.
- Retain stream high-water marks beyond the delivery ledger. Use authenticated checkpoints to skip expired ranges and bounded reconciliation of still-eligible dependencies when later changes need them. Never reopen an expired delivery. Use persisted category IDs to distinguish mapped subcategories from unrelated same-name categories.
- Use `FinalDestination.with_url_policy` and `FinalDestination::HTTP` with applicable local internal-host policy. Strip origin-bound credentials on cross-origin hops. Apply equivalent policy to any preview retrieval caused by mirrored input. If the destination cannot protect media under its category access rules, record an import failure and leave the source reference.
