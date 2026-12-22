# Research decisions

## Fetch, parse and protect source settings

**Decision** — Use one source fetch service around Zulip's outgoing HTTP policy. Keep ordinary traffic under the existing outbound restrictions. Permit company-network traffic only with the saved administrator mark and an operator policy scoped to the organization and destination. Validate each attempt and redirect through the same policy. Require explicit proxy policy for internal destinations, with no direct-connection fallback. Use defusedxml for safe XML parsing for RSS and Atom and schema-aware JSON parsing for JSON Feed.

**Rationale** — Preview, save, edit and worker runs must observe identical network and parser limits. Keep Basic credentials, named header tokens and opaque source URLs in a dedicated encrypted payload using deployment-managed keys. Treat URL query strings, user info and opaque token paths as private unless demonstrably portable. Use allowlisted diagnostic fields and omit response text when safe redaction cannot be established. Forward credentials only to the origin for which they were supplied. Revalidate before persisting a verified permanent redirect.

**Alternatives considered** — A separate HTTP client or unrestricted administrator override would duplicate or bypass deployment policy. Storing the source as an ordinary settings URL would place its tokens in serializers and diagnostics.

## Scheduling and delivery

**Decision** — A minute dispatcher selects indexed due subscriptions and sends bounded work to dedicated RabbitMQ workers using Zulip's management command and worker infrastructure. Use expiring claims with a revision fence and reconcile abandoned work through the due scan. Stagger due times across feeds and provision worker concurrency against the timeout and target load.

**Rationale** — Save and worker delivery use row serialization and a unique per-feed item identity. Commit seen records, message delivery and fetch state together, with message events emitted after commit. Discard results for stale revisions, including after a pause or destination change. A 304 is a successful check. Retain seen identities through URL edits and keep validators scoped to the verified source and credentials.

**Alternatives considered** — A queue timer per subscription complicates recovery and interval changes. Holding a database lock across a fetch consumes connections and delays settings edits.

## Permissions and continuity

**Decision** — Apply the existing realm group membership and stream access checks to the actor. Use the Feed Bot only as delivery identity. Scheduled delivery checks the saved destination's current eligibility and bot access independently of the creator. For signed topic links, issue an opaque topic reference with the original narrow path. Update references on whole-topic move, rename and merge in the existing message-edit transaction. Preserve the original reference through destination topic merges and keep partial moves with the original topic.

**Rationale** — Zulip topics are identified by channel and subject. A durable reference disambiguates renamed topics from newly created topics reusing an old name and survives deletion of an individual anchor message. A current visibility check after resolution protects the moved destination.

**Alternatives considered** — Name-only aliases can attach an old link to a new topic. Existing `with/<message_id>` anchor links lose continuity when the anchor is deleted.

## Account-bound output and caching

**Decision** — Sign the realm, uid, canonical narrow, optional topic reference and current revocation generation using a feed-specific signing purpose. Authenticate by link parameters even when a session cookie is present. Reuse the existing narrow and message query with the current account or spectator context. Cache the serialized representation for up to five minutes after selecting the current authorized result.

**Rationale** — Use a fingerprint of the ordered authorized message IDs and projection versions or values (rendered content, sender display and avatar, timestamps and permalink). Include realm, reader scope and format in the cache key and validator. Apply revocation and visibility before comparing a request validator. An ETag derived from the currently authorized representation avoids stale 304s after access changes. Reuse can occur on each reader's repeated request without cross-user caching.

**Alternatives considered** — A TTL-only cache leaks after permissions change. Cross-account sharing adds equivalence checks and can be deferred.

## Rollout and portability

**Decision** — Apply a shared server and realm entitlement predicate, including sponsored Standard through the existing Standard entitlement, with a separate GA switch for OPML. Use bounded, prevalidated OPML parsing, case-insensitive channel mapping under Zulip name rules, and administrator-selected fallback. Import in a paused setup state when a source or credentials are missing. Import valid ready entries with their first poll due on schedule using the initial three-item delivery limit.

**Rationale** — OPML preserves portable configuration while requiring a new local approval for company-network access. RSS migration is a reviewed handoff and leaves the external polling job under the user's control. Aggregate traffic and outcome counters by realm and bounded failure category using existing analytics and service metrics.

**Alternatives considered** — Copying bot credentials or disabling the old bot automatically would disrupt other integrations. Immediate network calls in a bulk import add latency and partial-side-effect cases.

The RSS help entry point uses `zerver/views/documentation.py` and `templates/zerver/integrations/doc.html`. Use an active same-realm webhook bot with the conventional RSS identity and current viewer visibility. Source configuration generally lives in the external integration, so leave unknown fields blank. Suppress bearer URLs and referrers in Nginx logging and error reporting for reader routes.
