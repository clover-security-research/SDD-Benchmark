# Phase 0 research

## Repository and product context

The approved feature spec controls scope. The upstream request describes moving the legacy RSS setup into Zulip and handling varied content and repeated identifiers. Its suggested behavior for updated items is outside the spec's unseen-only delivery rule. [Zulip issue #36824](https://github.com/zulip/zulip/issues/36824)

## Feed retrieval and parsing

- **Decision**: Use Zulip's requests-based HTTP stack and review the destination-validation patterns in `zerver/lib/outgoing_http.py` and `zerver/lib/url_preview/`. Use the installed `defusedxml` and Python JSON parser for bounded, format-specific normalization. Separate transport, parsing, and rendering. Use Zulip's Markdown renderer for the preview and normal sends for delivery.
- **Rationale**: Transport can enforce one policy across preview, create, redirects and worker fetches. A parser that consumes bytes can have network and entity resolution disabled by construction. Use the installed markdownify package with a conversion policy limited to safe formatting, inert text, and safe links, with a final 1,000-character Markdown summary budget.
- **Alternatives considered**: A parser that fetches URLs itself, relying on content type alone, and embedding remote HTML. These complicate request controls or render untrusted content directly.

## Destination and credential policy

- **Decision**: Default to public destinations and require both an admin designation and an operator-defined allowlist for company-network sources. Enforce destination approval at connection time on every hop. Store sensitive source components and authentication data with authenticated encryption using the installed cryptography package and operator-managed keys. Expose only explicit safe projections.
- **Rationale**: Scheduled work runs independently of the initiating user. Derive approved origin from scheme, host and effective port. Forward credentials and conditional validators only where authorized. Persist approved permanent targets atomically with the successful result when the chain is entirely permanent and keep the original credential-origin binding. On a cross-origin permanent move that requires credentials, require replacement at the new origin before authenticated requests there. Omit diagnostic bodies when sanitization cannot establish that display is safe.
- **Alternatives considered**: Administrator-only URL validation, automatic redirects, and masking stored values in generic serializers. The same execution policy must hold on retries, DNS changes and background runs.

## Scheduling and delivery

- **Decision**: Use an indexed due-feed scan and dedicated work on Zulip's existing queue infrastructure. Use expiring per-feed leases and a configuration revision, with a short atomic result transaction and a unique per-feed seen identity. Use the existing bot identity and message actions as patterns for a dedicated realm-local managed bot subject to normal posting permissions.
- **Rationale**: Use the existing cron template and queue processor registration. Network I/O stays outside the transaction. A stale result after a configuration edit, pause, delete or lease takeover cannot commit. Message rows, seen identities, and health updates commit together, with downstream events after commit. Mark older initial entries and overflow as seen. For a temporarily non-postable channel, skip delivery and retain history and configuration. Invalidate validators on suppression so recovery can fetch the latest full snapshot.
- **Alternatives considered**: Per-feed cron jobs and a transaction held open while downloading. These add operational cost or contention. Fetch succeeds on 304 and clears the failure streak.

## View identity and access

- **Decision**: Use a durable view descriptor and distinguish explicit topic views from arbitrary search expressions. Resolve explicit topic links by following stable references updated transactionally by the whole-topic move and rename actions. Canonicalize channel selectors to IDs and DM selectors to participant IDs. Store a personal-link generation per user and rotate it on reset and deactivation.
- **Rationale**: The message fetch path already expresses search semantics and current history access. Share the repeatable-read selection and hydration pattern in `zerver/views/message_fetch.py` and `zerver/lib/narrow.py`. Keep that authorization path for personal reads and its web-public constraints for anonymous reads. Whole-topic merges move existing references to the destination. Individual-message moves leave the original topic reference in place. Canonical search terms preserve query semantics and viewer-relative filters.
- **Alternatives considered**: Mutable channel/topic slugs in bearer links, tracking a topic by an arbitrary message, and using the user's API key. Slugs can be reused, anchor messages can be deleted or moved individually, and existing API credentials grant unrelated access.

## Conditional reads

- **Decision**: Authorize and select up to 50 currently accessible matching messages before checking representation cache or ETag. Reuse serialized bytes keyed by resolved view, format, visibility scope and the ordered snapshot fingerprint, including all serialized fields and renderer version.
- **Rationale**: Caching rendering can reduce repeated work while live selection handles permission revocations, deleted entries and user-dependent narrows. Surface edits, deletions and metadata changes through the fingerprint. Use private revalidation headers and prohibit shared caching of bearer responses. Measure actual representation cache reuse and total request latency.
- **Alternatives considered**: Caching complete responses by URL and relying on invalidation by TTL. A warm response must respect live access, including when a reader submits an old ETag.

## GA transfer and migration

- **Decision**: Use OPML 2.0 standard outlines and namespaced Zulip attributes for route, interval, auth mode and approval requirements. Import configurations only, resolve destinations in the target realm, and hold unresolved subscriptions pending. Start ready imports at the next scheduled poll with the initial three-item policy.
- **Rationale**: A file can reproduce routing without carrying secrets, links, credentials, delivery history or runtime state. Identify eligible legacy installations using a recorded active legacy RSS integration signal. Where installation provenance is unavailable, offer an administrator-confirmed setup entry alongside the documented legacy instructions.
- **Alternatives considered**: Taking a database export, treating arbitrary bots named RSS as verified installations, and automatically disabling the former integration. The legacy integration runs externally and migration is a guided setup.
