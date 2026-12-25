# Phase 0 research

## Ownership and import

**Decision** Use EmbeddableHost.record_for_url semantics including port and encoded or decoded path plus query. Enumerate matches to detect ambiguity. Persist ownership independently of category. Serialize visit and feed discovery by canonical TopicEmbed.embed_url_key, resolving scheme variants and TopicEmbedAlias again under lock.

**Rationale** The current matcher returns the first match and TopicEmbed lacks a host reference. Shared categories and changing paths make either a poor authority. TopicEmbed.parse_html and import already support first post revisions and creation defaults. Require successful article responses before parsing because find_remote alone does not guarantee this.

**Alternatives considered** Category delegation leaks across desks. Separate feed creation would duplicate topics and revision behavior.

## Identity and delivery

**Decision** Exchange a short publisher assertion over a checked frame channel for a server session. Require a second assertion from an admin-approved identity provider binding the same subject and verified email independently of desk keys. Without it use explicit first-party forum confirmation tied to that subject and email. Require fresh proof on each exchange, including returning links.

**Rationale** A desk can generate valid publisher signatures. Independent identity assurance protects both email matching and later impersonation. A memory bearer works with storage blocked. EmbedController skips authenticity checks so isolate writes in new controllers.

**Alternatives considered** Cookie login fails in restricted browsers. Revalidating the publisher signature per action would truncate sessions after rotation. Never auto-link by unverified email.

## Replies and caching

**Decision** Supply a server-built topic-bound Guardian through NewPostManager including its direct user.guardian check and both PostCreator paths via the guardian option. Bypass only Category.post_create_allowed in PostGuardian#can_create_post_in_topic? for the exact regular reply. Cache only anonymous public projections internally.

**Rationale** Ordinary creation preserves review and abuse controls. TopicView can vary by reader. Full-response caching risks serving the wrong identity or visibility.

**Alternatives considered** skip_guardian and temporary group grants widen rights. Per-reader caching cannot absorb hot anonymous traffic safely after revocation.

## Network and reporting

**Decision** Use FinalDestination URI validation and FinalDestination::HTTP with a dedicated admin-operated HTTPS gateway for approved private resources. Gateway maps approved origin IDs to internal destinations and enforces DNS and connection policy per hop. Use PostgreSQL scoped reply aggregates plus daily participation records.

**Rationale** Default SSRF filtering rejects private IPs. A controlled gateway keeps global protections intact. Replies alone cannot measure non-posting readers or completed transfers.

**Alternatives considered** Global network exceptions expose unrelated fetches. Click counts include unsuccessful handoffs. No external analytics dependency is needed.
