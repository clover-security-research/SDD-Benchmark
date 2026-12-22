# Community Links research

## Bundled integration and permissions

**Decision** — Use a bundled plugin with settings, admin navigation and category management entry points. Use Guardian and the existing `enable_category_group_moderation` setting. Partners discover opaque category IDs and offered names after link authentication. Local admins approve concrete audience scopes.

**Rationale** — `plugins/discourse-assign` shows bundled registration, category-aware access and the plugin test layout. Core already owns user and category access. Mirrored topic membership and partner grants must be checked on every moderation action, including native routes.

**Alternatives considered** — A core feature would couple federation infrastructure to core behavior. Broad membership in a category moderation group would grant access to unrelated content.

## Delivery, ordering and lifecycle

**Decision** — Use a PostgreSQL transactional outbox and inbox with Sidekiq dispatch. Assign each conversation one sequencer at its originating site. Both sites accept local actions provisionally, and the sequencer assigns a canonical order once causal dependencies exist. Use shared identities and the existing post sort order where supported to preserve stable local post numbers and links. The sequencer accepts the first valid flag resolution by atomic state transition. Peers reconcile provisional state from the committed stream.

**Rationale** — Local create/edit hooks in `lib/post_creator.rb` and `lib/post_revisor.rb` and review events in `app/models/reviewable.rb` provide integration points. A single authority per conversation avoids conflicting final order or competing flag winners. Durable mappings outlive the 30-day delivery ledger. A partition can leave provisional replies or moderation intents pending until the origin is reachable.

**Alternatives considered** — Redis-only queues cannot serve as durable event or identity storage. Wall-clock ordering and local-first flag resolution can disagree between sites. Renumbering native posts would invalidate links and read state.

## Local materialization

**Decision** — Project into native topics, posts, reviewables and uploads. Use narrow authenticated import options for duplicate posting restrictions. Map tags through valid local tags and tag rules. Bind each topic once, choose the most specific eligible bridge initially, and evaluate current audience permissions independently of location alignment.

**Rationale** — Native models support lists, search, notifications and local cooking. Serialized destination writes and uniqueness constraints prevent overlapping creation from backfill, retries and live activity.

**Alternatives considered** — Remote iframes and a parallel content store would bypass ordinary local presentation and access checks. An unrestricted import bypass would skip required policy.

## Identity and authority

**Decision** — Use independent, explicit ownership confirmation from both home sessions for account linking plus a privacy-preserving equality proof over current verified primary emails. Use a reviewed private-equality protocol and bind its transcript to both identities, link and a fresh challenge. Keep shadow authorship as the default until both checks are complete. Revalidate on email, account, link or role changes. Keep partner moderator authority separate and check current home-site authority for each moderation intent.

**Rationale** — Author metadata and shared digests alone do not establish ownership. Session confirmation and private comparison meet the ownership and raw-email boundaries. Grant revocation limits access to current shared items and leaves durable attribution.

**Alternatives considered** — Sending email addresses or reusable email fingerprints exposes identity data. Automatically transferring local privileges from an author match exceeds the consent scope.

## Network and uploads

**Decision** — Centralize outbound policy for handshake, control, delivery and media. Use `FinalDestination` URL checks and guarded connection policy, with link-scoped destination authorization for explicitly approved private routes. For media, check advertised sources and local approvals at every redirect and against the address actually connected. Use `UploadCreator` and destination secure-upload behavior.

**Rationale** — `lib/final_destination.rb` and `lib/final_destination/http.rb` separate URL and connection checks. Metadata refresh can stage proposed destinations without granting access. Streaming and byte ceilings bound resource usage independently of reported content length.

**Alternatives considered** — A global private-address exception expands unrelated outbound access. Permanent hotlinks would depend on partner availability and access.
