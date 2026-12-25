# Phase 0 research

All design choices below are proposals for this checkout. No open clarifications remain.

## Article ownership and compatibility

- **Decision** — Store an explicit host on TopicEmbed. Match new URLs with EmbeddableHost.record_for_url including port, path and query. Reject ambiguous matches for delegation. Resolve aliases with TopicEmbed.topic_embed_by_url and verify the final association.
- **Rationale** — app/models/topic_embed.rb has a unique embed_url and no host key. app/models/embeddable_host.rb selects the first path match. A category can contain multiple desks. Require a unique match for legacy backfill and admin resolution for conflicts.
- **Alternatives considered** — Deriving rights from the current destination or dynamically rematching old articles would transfer authority when settings change.

## Browser identity

- **Decision** — Use the bundled jwt gem with a fixed HS256 algorithm and per-host random keys. Exchange publisher assertions inside the forum iframe for opaque, short-lived server state. Require independent forum approval for existing identities, using a first-party confirmation page. Accept preauthorized mappings from independently verified forum identities only.
- **Rationale** — public/javascripts/embed.js can pass messages without third-party storage. EmbedController#comments uses current_user and #status has shared caching. Separate authenticated routes prevent ambient login and cached responses crossing viewers.
- **Alternatives considered** — Cookie sessions fail in blocked browsers. Email equality grants a desk authority over existing accounts. A reusable publisher token as a forum credential cannot enforce the explicit handoff.

## Posting and moderation

- **Decision** — Inject a narrowly scoped Guardian at the category check in lib/guardian/post_guardian.rb. Pass it through lib/new_post_manager.rb for queue checks and both creation paths. lib/post_creator.rb accepts a guardian. Rebuild authority from stored provenance at approval.
- **Rationale** — This keeps normal validations and review. Use a separate host predicate for individual review and moderation actions, including collection filtering.
- **Alternatives considered** — Group category grants affect unrelated topics. Direct Post writes would bypass moderation.

## Discovery and network policy

- **Decision** — Use scheduled and regular Sidekiq jobs, strict non-network Nokogiri parsing and a durable pending set. Extend TopicEmbed.import_remote through find_remote, parse_html and import with explicit fetch context. Share article locking with on-demand creation.
- **Rationale** — lib/topic_retriever.rb skips existing topics. A feed can lose older entries between checks. lib/final_destination.rb and lib/final_destination/http.rb require separate URL and connection checks.
- **Alternatives considered** — A cursor alone loses entries on reorder. Global internal exceptions broaden unrelated fetches. Use operator configuration per host plus the existing network safeguards, denying unsupported destinations.

## Measurement and delivery

- **Decision** — Aggregate current visible Post rows and daily distinct reader activity in PostgreSQL. Use Redis for sessions and optional public fragments only. Start with uncached responses and measure before enabling fragments.
- **Rationale** — Deletions, hidden comments and membership changes must take effect immediately. Daily presence supports distinct counts without retaining a browsing event stream.
- **Alternatives considered** — Summed daily uniques double-count readers. Shared rendered pages risk exposing personalized content.
