# Data Model: Embedded Conversations

This design extends the existing `EmbeddableHost` model and reuses the existing `Topic`, `TopicEmbed`, `Post`, `User`, and `Group` records. Field names below are proposed implementation names; migrations must follow current repository migration conventions.

## Embeddable host

Existing table/model: `embeddable_hosts` / `EmbeddableHost`.

Additional fields:

| Field | Type | Rules and purpose |
|---|---|---|
| `team_group_id` | nullable FK to groups | At most one team per host; a group can be referenced by many hosts. Only admins can assign it. |
| `sign_in_url` | nullable string | Host's configured sign-in destination; validated as a URL and only serialized to authorized host managers/embed sign-in UI. |
| `commenting_enabled` | boolean, default false | Per-host write switch. Existing embeds remain read-only unless explicitly enabled. |
| `reader_public_key` | nullable text | Current public verification key; matching private key is generated and shown once to the host. |
| `previous_reader_public_key` | nullable text | Prior public key retained for the rotation transition. |
| `previous_reader_key_valid_until` | nullable timestamp | Previous key is accepted only through the one-hour rotation window. |
| `feed_url` | nullable string | Configured RSS, Atom, or sitemap source. |
| `intranet_enabled` | boolean, default false | Explicit host-scoped opt-in to private destination retrieval. |
| `last_feed_checked_at` | nullable timestamp | Latest check completion time. |
| `last_feed_status` | nullable enum/string | Bounded status such as success, partial, or failed. |
| `last_feed_entry_count` | nullable integer | Number of entries accepted/processed in the most recent check. |
| `last_feed_excerpt` | nullable text | Sanitized/truncated response diagnostic, maximum 2,000 characters. |

Relationships: optional `belongs_to :team_group`; existing `belongs_to :category` and tag/user relationships remain. Host row deletion cascades or clears the dependent `HostReader` links and host feed metadata according to existing retention policy; imported topics remain ordinary forum topics unless normal deletion behavior applies.

Validation and invariants:

- Host's existing normalized domain/path rules continue to identify eligible article URLs.
- Team assignment references one ordinary group; group reuse across hosts is allowed.
- Host signing uses an asymmetric keypair. The private key is returned only on generation/rotation and is never persisted by Discourse; the current public key is persisted for verification. A credential may verify with the current public key or the still-valid previous public key.
- `commenting_enabled` defaults false, including for existing hosts.
- Team managers may only select categories where the assigned group can create topics; administrators retain their existing host administration authority.
- Feed response diagnostics are sanitized, bounded to 2,000 characters, and contain no credential or secret values.

## Host reader

New table/model: `embeddable_host_readers` / `EmbeddableHostReader`.

| Field | Type | Rules and purpose |
|---|---|---|
| `embeddable_host_id` | FK | Owning host. |
| `external_id` | string | Stable identifier supplied by that host; unique only within a host. |
| `user_id` | FK | Forum account used for comments and full-discussion continuation. |
| `first_continued_at` | nullable timestamp | Set on the first successful full-discussion continuation; supports unique-reader continuation reporting. |
| timestamps | timestamps | Standard record lifecycle metadata. |

Constraints: unique index on `(embeddable_host_id, external_id)`; indexes on `user_id` and `embeddable_host_id`. Link a host reader to exactly one forum account. Matching/creating accounts uses verified email transiently under a distributed lock; do not store a duplicate email on this table. Update optional name/avatar details from each valid assertion through existing profile mechanisms. The external ID must be treated as sensitive host data and excluded from reader-facing public responses; it is available only in the explicitly allowed team export.

## Embedded reader session

Transport/value object rather than a persistent database row. The exchange service issues an expiring signed token with `audience`, `host_id`, `host_reader_id`, issue time, and expiry. The server resolves the forum user through the mapping rather than placing the account ID in the token. It contains no email, raw host key, or IP address. Its signature is made with a Discourse-managed signing secret independent of the host key, so key rotation does not revoke sessions already issued. The token is sent in an authorization header for embed endpoints and accepted only for the matching host/topic context and until its expiry.

Session lifecycle: absent/invalid credential -> anonymous embed; valid signed assertion -> resolve or create `HostReader` -> issue embed session; expired embed session -> refresh using a current/transition-valid host assertion. A valid embed session can be exchanged only through the explicit full-discussion continuation flow for an ordinary forum sign-in session. The continuation handoff uses an opaque random code stored by digest in Redis with a short TTL and atomically consumed once, preventing replay while keeping the forum sign-in cookie top-level.

## Article conversation

Existing records: `Topic` + `TopicEmbed` + ordinary `Post` rows. `TopicEmbed.embed_url` and URL aliases remain the canonical article-to-discussion mapping. Add no parallel conversation table. Add a nullable `embeddable_host_id` FK to `TopicEmbed`, backfill where an existing embed URL maps unambiguously to one host, and populate it for future host imports. Keep it nullable for legacy embeds and unresolved/ambiguous mappings. Do not infer host ownership from category alone.

Access rules:

- Read content only when the resolved user/anonymous guardian can see the topic/category.
- Restricted viewers receive only the permitted count/notice representation; author identities and post content are omitted.
- Host team authority is scoped to `TopicEmbed` topics belonging to the host while their topic category matches that host's current destination category; it does not imply category-wide moderator rights. A group assigned to multiple hosts keeps authority over each eligible host's own topics.
- Replies are ordinary posts and retain normal ownership, edit/delete windows, and forum safety validation.

## Feed check snapshot

Represent the latest check as the bounded fields on `EmbeddableHost`, rather than an unbounded per-check log. Status is updated after each completed check, including failed checks. `last_feed_excerpt` is limited to the first 2,000 sanitized characters. Check diagnostics are visible only to host managers and administrators. The host's configured poll interval is global (site setting), not per-host.

## Commenter activity

Derived from existing topic/post data joined to host article conversations and `EmbeddableHostReader` mappings. Do not persist a second comment count or activity ledger in the initial design. Count distinct host-reader mappings as readers signed in and distinct mappings with `first_continued_at` set as readers who continued. Query outputs are host-scoped and include only the requested public profile details, host reader ID where available, number of comments, last comment time, and 30-day activity. CSV output must omit email and IP at query construction and serialization boundaries.

## Site settings

Add administrator-managed settings in `config/site_settings.yml`:

| Setting | Type/default | Validation |
|---|---|---|
| `embedded_conversations_enabled` | boolean, false | Global feature gate; all new behavior is inactive while false. |
| `embedded_conversations_max_reader_credential_lifetime_hours` | integer, 24 | Range 1–168 hours. |
| `embedded_conversations_feed_polling_interval_minutes` | integer, 15 | Minimum 5 minutes. |
| `embedded_conversations_min_trust_level` | trust-level choice, TL0 | Existing trust-level enum; controls comment box and submission. |

