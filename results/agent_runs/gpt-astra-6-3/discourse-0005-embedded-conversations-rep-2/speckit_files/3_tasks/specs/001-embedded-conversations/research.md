# Phase 0 research

All design choices below are proposals for this checkout. No open clarifications remain.

## Transport and identity

**Decision** — Extend public/javascripts/embed.js and frontend/discourse/scripts/js/embed-application.js with a frame handshake and exchange an HS256 JWT using the bundled jwt gem for an opaque Redis grant. Separate the new API from EmbedController. Use a first-party interstitial for explicit continuation.

**Rationale** — EmbedController skips authenticity verification and caches status. Ambient cookies can be blocked or belong to another user. A grant with fixed expiry also survives key rotation.

**Alternatives considered** — Query credentials leak into logs. Revalidating the publisher key on every action breaks established sessions. Automatic linking based on possession of a team key would delegate account access. Require separate admin trust for the host and its current key custodians, default off. Clear trust on reassignment, require fresh keys for the new team and reconfirm previously unconfirmed links. For untrusted publishers require first-party account authentication and explicit binding for existing users, and fresh forum proof for continuation as those users. Never treat an unconfirmed email collision as a new account.

## Ownership and permissions

**Decision** — Persist the host on TopicEmbed. Require matching EmbeddableHost.record_for_url, canonical URL or recorded alias and topic on every operation. Isolate the final Category.post_create_allowed decision in PostGuardian#can_create_post_in_topic? behind a server-created reply context. Propagate the scoped Guardian through NewPostManager including review and PostCreator.

**Rationale** — The existing topic link has no host foreign key. Shared destinations and moves make category inference incorrect. NewPostManager can reconstruct user.guardian and lose context.

**Alternatives considered** — Category moderation grants affect unrelated topics. Skipping validations bypasses sanctions. Use narrow ReviewableFlaggedPost actions instead.

## Retrieval and scheduling

**Decision** — Use Sidekiq scheduled dispatch, bounded strict Nokogiri XML and TopicEmbed.import_remote/import. Require an operator-controlled HTTPS fetch gateway for approved private origins, with per-host origin, port, path and address limits enforced at connection and every redirect. Revalidate each logical hop in core, disable automatic gateway redirects and send requests to the fixed gateway through FinalDestination::HTTP with validate_uri. Fail closed without configuration.

**Rationale** — FinalDestination.with_url_policy can narrow access but cannot alone enable private connections. The gateway is an explicit deployment dependency for intranets only. Apply the same policy to deferred images and revisions. The importer checks existence before its creation transaction, so serialize visitor and poll imports around canonical lookup and write.

**Alternatives considered** — A global internal allowlist widens unrelated fetches. A latest-date cursor loses overflow. Keep pending revisions by URL.

## Performance and privacy

**Decision** — Cache only anonymous rendered fragments behind fresh access checks. Use PostgreSQL for host-scoped activity and separate public projections for delegated tools.

**Rationale** — Cached whole responses could survive membership changes. Post counts alone cannot identify readers who never wrote. Existing staff payloads can include private fields.

**Alternatives considered** — Rendering every request misses the render budget. Client-only analytics cannot prove successful continuation. Use server events and measure browser latency separately.
