# Research

## Reader authentication and forum continuation

**Decision** — Use the bundled JWT library with a fixed HS256 algorithm and per-host encrypted key material. Exchange the publisher credential through an origin-checked iframe message for an opaque, expiring, host-scoped bearer held in iframe memory. Use a distinct one-use continuation grant redeemed by top-level form POST, followed by standard Rails/Discourse login and a canonical topic redirect. Require a prior authenticated, reverified forum linking flow for privileged accounts and recheck current eligibility at exchange and redemption.

**Rationale** — The existing embed script and layout already exchange iframe messages. A bearer avoids third-party cookies. Top-level login can issue the ordinary first-party cookie after an explicit action. Keep external assertions, embed sessions, and full forum sessions separate in scope, storage and audit treatment.

**Alternatives considered** — Third-party cookies require browser cooperation. Query credentials can spill into logs and referrers. A full forum session in the iframe would exceed the host scope.

## Article scope, commenting and delegated review

**Decision** — Extend `TopicEmbed` with durable ownership and use its URL/alias normalization. Bind each reader action to the host and canonical article resolved on the server. Use a dedicated reply authorization path through Guardian and normal post creation, with the category reply permission waived only for that operation. Extend ordinary review and moderation through a shared topic-to-host predicate and matching query scope.

**Rationale** — `EmbedController#comments` permits legacy topic-ID lookups, and `EmbeddableHost.record_for_url` resolves host and path. The interactive path needs an article plus host binding. Existing review actions and post pipelines preserve moderation history and content checks. Category-level moderation would also cover unrelated topics.

**Alternatives considered** — Category group moderator assignments and temporary trust or staff elevation exceed scope. Independent post and review implementations duplicate enforcement.

## Cache and participation

**Decision** — Keep a shared one-minute anonymous presentation cache with per-key regeneration coalescing. Fetch reader state separately with private, no-store responses. Derive comments from scoped post queries and store deduplicated user/article or user/host participation observations as needed for distinct counts. Use a successful same-user continuation redemption as the continuation event.

**Rationale** — The existing comments controller has a one-minute expiry and filtered TopicView. Separating personalized state permits shared caching at partner traffic levels. User IDs inside the reporting store support deduplication without retaining credentials or contact data in telemetry.

**Alternatives considered** — Caching per reader has poor cardinality and disclosure risk. Measuring button clicks includes failed continuations.

## Feed and private retrieval

**Decision** — Use a scheduled due-host dispatcher and per-host background jobs. Parse RSS, Atom and sitemap XML with external entities and network resolution disabled. Integrate with `TopicEmbed.import` and `Jobs::RetrieveTopic` conventions. Extend the FinalDestination retrieval path with request-scoped destination policy for approved self-hosted hosts, carried through feed, article and deferred image fetches. Match approved origins and operator-defined address ranges, with protected service addresses excluded. Validate each URL and its resolved addresses before connecting, pin a validated address, and preserve TLS hostname and certificate verification.

**Rationale** — The existing TopicEmbed fetch path follows redirects and canonicals. Its fetch, fallback, image and refresh paths must carry the same policy. FinalDestination's existing internal host configuration is site-wide, whereas the new approval belongs to a specific host.

**Alternatives considered** — Site-wide exemptions grant broader access. Requiring visits to trigger import misses publishing latency. A plugin dependency would prevent Core from delivering the complete feature.

## Existing data and operations

**Decision** — Preserve legacy rendering behind the disabled flag. On enablement, attribute legacy articles only when normalized URL and aliases identify one unambiguous host with consistent scope. Leave uncertain rows legacy-only pending admin resolution. Keep the feature flag admin-only and default off through initial rollout. Use protected test hosts and operator-approved private fixtures for beta.

**Rationale** — Host paths may overlap and existing topics lack durable ownership. Assigning by current destination category would grant incorrect moderation and reporting access.

**Alternatives considered** — First-match attribution can grant the wrong team access. Moving existing topics when a host changes category would change existing discussion permissions and history.
