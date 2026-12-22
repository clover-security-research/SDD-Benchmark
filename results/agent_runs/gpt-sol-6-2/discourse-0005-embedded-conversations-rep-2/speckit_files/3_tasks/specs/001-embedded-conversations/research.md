# Research decisions

## Reader transport and identity

- **Decision**. Exchange a versioned, fixed-algorithm HS256 publisher assertion for a short-lived opaque iframe bearer via a same-origin POST in the iframe. The publisher server signs, the publisher page delivers the assertion by origin- and window-checked messaging, and the iframe keeps the bearer in memory. Use a unique assertion ID for single-use exchange and request a fresh assertion when the iframe is restarted. Limit session expiry to the assertion expiry and apply the configured lifetime ceiling.
- **Rationale**. The existing loader and iframe script provide a natural messaging boundary. This path is independent of third-party cookies and keeps assertions out of the URL. Resolve links by stable host subject before consulting email. For unlinked existing accounts, require the forum's first-party login and explicit link confirmation before binding. For new accounts, use existing registration validations and handle concurrent link/email creation without silently taking over an account.
- **Alternatives considered**. Storage Access API and the full-app embed login flow require different browser/session assumptions. Email-only auto-linking grants publisher signing authority access to existing forum accounts.

## Full discussion

- **Decision**. Use a one-time, short-lived, topic-bound grant submitted by top-level POST to a forum confirmation endpoint. Bind consumption to the same verified account and current read eligibility, then establish a normal forum session and redirect to the canonical topic. If a different account has an active session, require an explicit first-party account switch.
- **Rationale**. First-party cookies work after a top-level navigation. A grant stays out of the URL, and a server-selected destination prevents arbitrary redirects. Reuse core session issuance and account restriction checks.
- **Alternatives considered**. A direct link offers no session transfer. Passing the iframe bearer as a redirect parameter exposes it to URL handling.

## Visibility and rendering

- **Decision**. Preserve legacy embed URLs and styling. Render a public-only shell with an anonymous comment fragment and a short shared cache. Load reader-specific content from private endpoints, checking current Guardian access before selecting posts or returning mutation payloads. Serve restricted teasers with a count of published visible replies for an eligible article mapping.
- **Rationale**. `EmbedController` and `TopicView` already support limited rendering and a one-minute cache. A cache key based on article and presentation inputs plus visibility invalidation prevents stale public content after a permission change.
- **Alternatives considered**. Shared HTML that varies by authenticated reader is costly to partition safely. A full Ember boot on every article page adds work to the public render budget.

## Ownership and delegated authority

- **Decision**. Persist the matched host on TopicEmbed at import. Attribute legacy rows using current matching only where a unique, verifiable owner exists. Keep uncertain rows in legacy read-only mode until staff explicitly resolve them. Keep this ownership across topic moves and destination changes, revoke it on host deletion, and evaluate current group membership and read access at action time.
- **Rationale**. Category membership and current URL matching can change. Immutable article attribution supports two hosts in one category and preserves normal moderator permissions.
- **Alternatives considered**. Category moderator grants reach unrelated topics. Dynamic URL reassignment would transfer authority implicitly. A dedicated capability per host adds machinery to the existing ordinary-group model.

## Polling and fetch scope

- **Decision**. Schedule a small due-host dispatcher with per-host poll jobs, single-flight coordination, durable latest status and fair capped progress through entries. Parse RSS, Atom and sitemap documents with external entity expansion disabled and bounded content. Share canonical article lookup/create and changed-first-post update with the existing import path. Apply admin-scoped private fetch policy to every hop, for feed, article and image ingestion.
- **Rationale**. Due polling and per-host work isolate failures. Durable deduplication and fair progress protect concurrent first visits and later batches. Existing FinalDestination and image handling are the integration points for destination policies and transport validation.
- **Alternatives considered**. Re-scanning only the leading 100 entries can starve later entries. A global private-address allowance expands access beyond the approved destination.

## Reporting and audit

- **Decision**. Aggregate published replies by host/topic and forum account. Record deduplicated daily reader and completed continuation activity and use distinct accounts across the selected period. Apply current article readability to team reporting, stream CSV from an explicit public-field projection, and log downloads and mutations using staff action logging and review history.
- **Rationale**. Counts of requests or token exchanges overstate engagement. Durable activity supports both dashboard denominators and the beta participation metric while avoiding retention of assertions.
- **Alternatives considered**. Raw request logs contain private fields and lack reliable host and reader attribution. Summing daily unique counts double-counts returning readers.

## Implementation seams

- `Middleware::AnonymousCache` runs before controller authorization. Bypass it and downstream shared HTTP caches for feature-enabled shell/data routes with mutable visibility. Check live anonymous Guardian access and topic state before reading an internal cooked-fragment cache. Coordinate expensive misses per article for a 60-second window and invalidate rendered content on relevant post/visibility changes. Preserve existing legacy caching on the disabled path.
- `NewPostManager` rechecks authorization on queued submissions. Carry a server-created embed context through both direct creation and pending review. Limit the exception to the category reply-group predicate and preserve native account, topic and post checks. Use `PostRevisor` and `PostDestroyer` with ownership and immutable source checks.
- Integrate review listing, counts, direct lookup and action execution through `Reviewable.viewable_by`, `ReviewablesController` and action-specific Guardian checks. Provide a team-safe projection of the native queue. Broad group-moderator predicates also grant unrelated powers and are unsuitable as an extension point.
- Use `TopicRetriever`, `TopicEmbed.import_remote` and `TopicEmbedAlias` as the shared import path. Recheck the canonical URL against the originating host/path. Combine shared locking with database uniqueness to protect publication. Reuse bounded streaming via the FinalDestination stack and reject stale poll writes with a host config revision.
