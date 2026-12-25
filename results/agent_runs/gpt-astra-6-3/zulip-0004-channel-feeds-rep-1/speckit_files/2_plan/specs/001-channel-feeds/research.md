# Phase 0 research

The constitution contains unfilled examples only. The initial gate passes under the repository guidance. These decisions resolve the design questions for planning.

## Fetching and parsing

- **Decision** Use a bounded adapter around OutgoingSession in `zerver/lib/outgoing_http.py` with explicit public and operator-configured company egress policies. Require enforcement at connection time in every environment. Disable implicit redirects, cookies, ambient credentials and retries. Check each resolved destination through the selected policy. Deny company access if policy is absent.
- **Rationale** Production uses Smokescreen. A role argument alone provides no isolation. A single monotonic deadline across resolution, redirects and streamed decoding plus wire and decoded byte bounds covers slow and compressed responses.
- **Alternatives considered** URL validation alone misses changes at connection time. A general private-network exception would exceed administrator authority.

- **Decision** Use existing defusedxml for bounded RSS, Atom and OPML trees without external references, standard JSON decoding with version checks, and BeautifulSoup for a small allowlist of formatting. Reject excessive nesting and invalid roots. Resolve dates to UTC. Sort dated entries newest first with stable ties, retaining undated positions in source order.
- **Rationale** Only a small set of fields is rendered. Preview and delivery need identical output.
- **Alternatives considered** A parser that retrieves URLs independently would bypass transport controls. Raw HTML would allow unintended formatting.

## Persistence and delivery

- **Decision** Use cryptography AES-GCM as in `zerver/views/auth.py`, with a separate installation key ring. Treat full source URLs and validators as confidential. Require positive identification of portable public URLs before export.
- **Rationale** Token paths can look ordinary. A separate explicit public-address designation at setup, defaulting to confidential when uncertain, supplements automatic withholding of suspicious components.
- **Alternatives considered** Query stripping loses valid addresses and misses path credentials. Hashes cannot supply authentication to a source.

- **Decision** Adapt `zerver/management/commands/deliver_scheduled_messages.py` scheduling and `zerver/lib/queue.py` dispatch. Use leased work and transactional internal_send_stream_message in `zerver/actions/message_send.py`.
- **Rationale** PostgreSQL can commit messages and deduplication together. External I/O stays outside locks.
- **Alternatives considered** A send queue independent of seen records leaves a crash window. Running as the creator ties delivery to their account.

## Reader identity and freshness

- **Decision** Store immutable validated view paths and mutable targets. Use opaque personal IDs with Django signing and a per-user generation. Follow `zerver/lib/url_decoding.py` and `zerver/views/message_fetch.py` for narrow validation and repeatable-read selection.
- **Rationale** UserMessage flags and history grants differ even within a channel. Cache rendered representations after selecting current matches. In `zerver/actions/message_edit.py`, moved_all_visible_messages alone cannot establish a full move. Check for remaining messages across the original topic transactionally.
- **Alternatives considered** Signing a raw search URL exposes private terms. A five-minute authorization cache can serve revoked content. Resolving topic names on every read loses renamed topics.

## Client and release integration

- **Decision** Mirror can_create_bots_group and the staged group migrations in `zerver/models/realms.py` and `zerver/migrations/`. Use scoped invalidation events and refetch filtered lists. Detect legacy use through active bot identity or recorded zulip_rss client activity linked to an active realm bot.
- **Rationale** Group membership changes independently of feed configuration. The PythonAPIIntegration entry in `zerver/lib/integrations.py` does not provide external script settings.
- **Alternatives considered** Broadcasting complete records risks leaking private channel details. Automatic script shutdown is outside server control. Treat the spec’s Server 12.0-beta1 as a milestone label and use the checkout’s actual API feature-level process.
