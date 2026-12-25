# Phase 0 research

## Fetch and storage boundary

**Decision** — Use the requests-based OutgoingSession in zerver/lib/outgoing_http.py with production Smokescreen for ordinary traffic. Require equivalent public-only egress enforcement in development. Use a separately provisioned, realm-specific egress policy for internal traffic, default deny. Check scheme, host, port and resolved addresses at connection time on every hop. Keep operator infrastructure and metadata services excluded. Require both realm admin approval and operator routing.

**Rationale** — OutgoingSession's role header alone provides no isolation. Preview must enforce the same policy as scheduled work. Disable automatic redirects, retries and cookies. Enforce a wall-clock deadline across DNS, redirects and streaming with a cancellable worker process, plus wire and decoded byte limits.

**Alternatives considered** — Direct requests and hostname-only checks cannot enforce the actual connection destination. Automatic redirect handling risks forwarding custom credentials. Stop protected origin changes pending fresh input.

## Parsing and privacy

**Decision** — Parse bounded bytes with defusedxml for RSS/RDF and Atom and Python JSON for JSON Feed. Normalize supported fields only. Use markdownify on allowlisted markup, escape Zulip syntax and reject any rendered mention metadata. Share rendering with preview. Use cryptography's Fernet with a dedicated installation key for protected fields. Provision via installation and upgrade secrets tooling, document backup and rotation with MultiFernet.

**Rationale** — These dependencies already appear in pyproject.toml. Explicit parsing avoids secondary network requests. Classify ambiguous address components as secret, allow users to mark opaque addresses protected, and filter reflected credentials before persistence or rendering. Suppress uncertain excerpts entirely.

**Alternatives considered** — A URL-driven parser bypasses transport controls. Masking a password in the browser leaves plaintext in responses.

## Scheduling and consistency

**Decision** — Follow zerver/management/commands/deliver_scheduled_messages.py for command placement and zerver/worker/outgoing_webhooks.py for RabbitMQ workers. Use expiring database claims, immutable item history and atomic message writes through check_send_stream_message_by_id in zerver/actions/message_send.py.

**Rationale** — Database uniqueness and serialized commits survive queue redelivery. Network I/O holds no database lock. Separate workers protect interactive sends.

**Alternatives considered** — A last-date cursor loses undated items. A cache-only seen set permits repeats after eviction.

## Reader identity and reuse

**Decision** — Sign an immutable view reference and original path with Django signing and a dedicated salt. Persist mutable narrow operands separately. Track whole-topic moves in do_update_message in zerver/actions/message_edit.py alongside user topic policy updates. Partial moves retain the original topic. Reuse clean_narrow_for_message_fetch and fetch_messages in zerver/lib/narrow.py under the current principal, following spectator restrictions in zerver/views/message_fetch.py.

**Rationale** — A name alone cannot follow moves or distinguish a recreated channel. Querying current results before cache lookup allows sharing serialized bytes across identical authorized representations without sharing access decisions.

**Alternatives considered** — Caching by URL alone delays revocation. Per-user serialization alone prevents efficient shared-channel reuse. Measure query cost independently of serialization hits.

## Product assumptions

**Decision** — Include sponsored Standard as Standard and identify self-hosted installations independently of license tier. Treat changes to an internal destination or its visibility as requiring approval before wider delivery. Count an empty successful initial fetch as initialization. Use the latest approved configuration for the first delivery fetch. Preview never seeds history.

**Rationale** — These choices preserve plan coverage, admin control and the distinction between checking and saving.

**Alternatives considered** — Coupling delivery to creator membership strands shared feeds. Importing network approval would cross organization boundaries.
