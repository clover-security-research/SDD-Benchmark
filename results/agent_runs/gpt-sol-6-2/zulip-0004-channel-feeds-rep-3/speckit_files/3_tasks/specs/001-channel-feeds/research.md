# Research: Channel Feeds

## Inbound ingestion and delivery

- **Decision** — Use a dedicated adapter around Zulip's outbound HTTP policy, with bounded streaming, a ten-second total deadline, at most five redirects, and a 2 MB decoded body limit. Independently authorize every destination and redirect under the same policy for preview, save and polling. Use explicit operator destination approvals for company-network mode. Scope credentials to the authorized origin, reject HTTPS downgrade for authenticated fetches, and clear validators on source or authorization changes.
- **Rationale** — `zerver/lib/outgoing_http.py` is the starting point for proxy and outbound request policy. The server fetches user-supplied URLs in both interactive and background contexts. Address validation, DNS resolution and the connection target must agree, including when the outbound proxy resolves addresses. Deployment review must verify enforcement at the connecting hop before enabling company-network traffic.
- **Alternatives considered** — Generic requests sessions with automatic redirects and blanket intranet access. Both would bypass feature-specific destination or credential checks.

- **Decision** — Normalize formats into one item representation using the existing `defusedxml` and Python JSON tooling. Support RSS 0.9x variants, RSS 2.0, Atom 1.0 and JSON Feed 1.0/1.1 with explicit fixtures. Parse embedded HTML through a bounded HTML-to-text/Markdown conversion, disable external entity resolution, and render untrusted text and links without triggering mentions, previews or other fetches.
- **Rationale** — A narrow parsing and formatting layer needs only the spec's fields. Identical rendering for preview and delivery makes preview a reliable representation of what Feed Bot will send.
- **Alternatives considered** — Introduce a universal feed parser or preserve arbitrary source HTML. The former adds a dependency and needs the same feature-level validation. The latter complicates safe formatting.

- **Decision** — Use durable due times with bounded workers and generation checks. Fetch outside transactions and serialize finalization per subscription. In one database transaction, record item identities, write Feed Bot messages, update the failure state and advance the schedule. Use the existing message send/edit actions and commit-time events.
- **Rationale** — Overlap, worker restarts and edits can occur mid-fetch. Keeping fetches outside transactions limits lock duration, while coupling seen records to message writes prevents a failed finalization from silently losing delivery.
- **Alternatives considered** — One timer per subscription or per-item jobs without atomic seen tracking. Neither provides the needed consistency with edits and retries.

- **Decision** — Encrypt address query/userinfo and authentication values using deployment-supplied, versioned authenticated encryption keys. Keep request and response representations distinct. Initially omit all remote diagnostic body excerpts when safety cannot be established, including for authenticated or internal sources. Return status and a controlled error explanation.
- **Rationale** — A response can echo confidential request data. Secret handling needs to cover URLs, queue arguments, audit, event and exception paths as well as database storage. The spec explicitly permits withholding uncertain excerpts.
- **Alternatives considered** — Store full addresses with ordinary settings, or redact matching strings from arbitrary bodies. Either can leak transformed or unexpected secrets.

## Reader links and authorization

- **Decision** — Issue opaque random links referencing a canonical narrow and server-side authority. Store only the token digest. Bind the format, realm and scope at issuance. Use a per-user generation for reset and deactivation. Resolve anonymous public authority independently of sessions.
- **Rationale** — Existing message-fetch queries in `zerver/views/message_fetch.py` already distinguish personal and web-public narrows. Server-side records allow revocation and reference updates while keeping private narrow contents out of URLs.
- **Alternatives considered** — Signed self-contained narrows and permanent URL slugs. These complicate revocation, confidentiality or continuity.

- **Decision** — Use channel IDs and rewrite durable topic references in the existing full-topic edit path. Preserve aliases across merges by repointing all links to the resulting topic. Store structured operands and track explicit topic references in searches as well as topic-view links.
- **Rationale** — Zulip topic names are mutable. An old name can be reused and a moved topic may lose its original anchor messages. The edit action already has the context to distinguish complete topic operations from selected-message moves.
- **Alternatives considered** — Resolve a single anchor message on each read, or follow historical string aliases globally. Anchors can be deleted or moved independently. String aliases can bind a newly created topic to an old link.

- **Decision** — Resolve live eligibility and select current visible message IDs on each read before evaluating cached content or conditional requests. Cache serialized bodies by realm, public/user scope, canonical view, format and eligible message IDs with representation revision information. Coalesce equivalent rendering and use private revalidation for bearer URLs.
- **Rationale** — Conditional responses must honor access changes. Shared public rendering can meet the hot-channel load target without serving one user's private view to another.
- **Alternatives considered** — Cache by URL alone or extend a TTL on every hit. These approaches can retain stale permissions or content.

## Transfer and rollout

- **Decision** — Parse OPML with the same safe XML library and explicit size and entry bounds. Export only safe addresses and reconfiguration markers. Start imports with fresh seen state and keep unresolved entries paused. Gate beta and GA separately through server policy, including API and background paths.
- **Rationale** — Portable settings have a different trust boundary from local secrets and operator approvals. Separate availability gates preserve beta scope without introducing a parallel deployment.
- **Alternatives considered** — Transfer full database records or restore network authorizations from imported metadata. Both would carry organization-specific state across trust boundaries.
