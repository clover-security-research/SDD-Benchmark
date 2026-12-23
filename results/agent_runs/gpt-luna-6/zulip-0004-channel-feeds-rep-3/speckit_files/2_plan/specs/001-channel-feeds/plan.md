# Implementation Plan: Channel Feeds

**Branch**: `001-channel-feeds` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-channel-feeds/spec.md`

## Summary

Implement channel feeds as an organization-owned integration with bounded, scheduled fetches, normalized feed items, deduplication records, and delivery through Zulip's existing message actions. Add feed administration and organization policy to the web app. Separately, issue durable private view links and web-public channel/topic links that serialize the current 50 newest matching messages as Atom or JSON Feed. Keep OPML import/export behind the general-availability rollout stage described in the spec.

The design uses a dedicated feed model and worker path, the existing outgoing HTTP proxy, existing message narrow and rendering code, and explicit write-only encryption for upstream credentials. See [research.md](research.md) for decisions and alternatives, [data-model.md](data-model.md) for persistence, and [contracts/feed-output.md](contracts/feed-output.md) for feed-reader contracts.

## Technical Context

**Language/Version**: Python 3.10+ with Django 5.2; TypeScript/JavaScript for the web app.

**Primary Dependencies**: Existing Zulip stack; `requests` through `zerver.lib.outgoing_http.OutgoingSession`; `feedparser` for RSS/Atom normalization and Python's standard JSON parser for JSON Feed; existing `defusedxml` for hardened OPML parsing; existing `cryptography` AES-GCM support for encrypted values.

**Storage**: PostgreSQL via Django models and migrations; existing cache for short-lived feed response caching.

**Testing**: Django backend tests in `zerver/tests/`, web app Node tests in `web/tests/`, browser integration tests in `web/e2e-tests/`, and repository linters.

**Target Platform**: Zulip Cloud Standard and Plus organizations, plus self-hosted Zulip where the instance operator enables the feature and configures any required network access.

**Project Type**: Multi-tenant Django web service with a TypeScript/JavaScript web application and external Atom/JSON Feed endpoints.

**Performance Goals**: Meet SC-002: at least 99% of fetches for reachable valid sources complete within 10 seconds, and deliver new items by the next configured interval. Meet SC-005: at least 95% of reader refreshes return within five seconds under expected use. Feed item edits and deletions must appear within five minutes.

**Constraints**: Use bounded request timeouts, response sizes, redirect count, polling batches, and per-fetch message counts. User-supplied URLs must use `OutgoingSession` and remain subject to Smokescreen ACLs; a tenant flag must not bypass operator network policy. Credentials and credential-bearing URLs must not appear in responses, audit events, logs, or exports. Private view links are bearer credentials and must be unguessable, resettable, and excluded from logs.

**Scale/Scope**: Multi-tenant hosted and self-hosted installations; channels may have hundreds of feed readers. The spec sets no per-organization feed ceiling, so the design uses due-time indexing, bounded worker batches, and backpressure rather than assuming a fixed global count.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is the unfilled Spec Kit template and contains no ratified project principles. This plan therefore uses the repository contribution requirements supplied in `AGENTS.md` and documented Zulip conventions.

| Gate | Status | Evidence |
|---|---|---|
| Fit existing project structure | PASS | Models, actions, views, workers, migrations, tests, and web UI remain within the established Zulip layout documented in `docs/subsystems/directory-structure.md`. |
| Preserve message, access, and API conventions | PASS | Delivery reuses message actions; outbound views reuse narrow/access and message rendering code; new browser-facing endpoints require the repository's API design and documentation process. |
| Security and operational controls | PASS WITH IMPLEMENTATION PREREQUISITES | Fetching remains behind Smokescreen; credential encryption requires an explicitly configured key; authenticated feeds stay unavailable until key protection is configured. Verify key provisioning, rotation, URL redaction, and operator network policy before enabling the feature. |
| Testability and maintainability | PASS | The design separates normalization, scheduling/fetching, delivery, link resolution, and serialization, with backend, UI, and protocol-level validation. |

No constitution violations are identified. The security implementation prerequisites are acceptance gates, not exceptions to the repository's contribution standards.

## Project Structure

### Documentation (this feature)

```text
specs/001-channel-feeds/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── feed-output.md
└── tasks.md              # Phase 2 output; not created by this plan
```

### Source Code (repository root)

```text
zerver/
├── actions/channel_feeds.py       # Authorized CRUD, policy, audit, and send actions
├── lib/channel_feeds.py           # Fetching, parsing, normalization, and delivery helpers
├── lib/user_feeds.py              # Stable view resolution and Atom/JSON serialization
├── management/commands/poll_channel_feeds.py
├── models/channel_feeds.py        # ChannelFeed, FeedItemRecord, UserFeedLink
├── tests/test_channel_feeds.py
├── tests/test_user_feeds.py
├── views/channel_feeds.py         # Web app management and preview endpoints
├── views/user_feeds.py            # External reader endpoints and link creation/reset
└── worker/channel_feeds.py        # Bounded asynchronous fetch jobs

web/
├── src/                           # Feed management, policy, and view-menu controls
├── templates/                     # Feed panel, forms, and menu entries
└── tests/                         # UI unit coverage

puppet/zulip/manifests/
└── app_frontend_once.pp           # Enable the due-feed scheduler command

zerver/migrations/                 # New model fields/tables and indexes
```

**Structure Decision**: Use Zulip's existing single Django server and web application. Put database writes and audit logging in `zerver/actions/`, HTTP request handling in `zerver/views/`, parsing and serialization in `zerver/lib/`, and scheduled work in a Django management command plus a dedicated queue worker. Keep feed-reader serializers separate from upstream feed parsing to avoid mixing untrusted source data with outbound view access rules.

## Implementation Design

1. **Persistence and policy**: Add organization-owned channel feed records, per-item deduplication records, and durable user feed-link records. Add the organization allowed-group setting using the existing realm permission-setting pattern. Include indexes for due feeds and unique item identities.
2. **Safe source access**: Validate HTTP(S) URLs at preview and save. Fetch through `OutgoingSession`, cap response bytes and time, follow at most five redirects, and rely on Smokescreen/operator ACLs for private destinations. A `company_network` marker records admin intent and appears in the panel; it never relaxes Smokescreen policy. Encrypt Basic/header credentials and any credential-bearing source URL using a dedicated optional `CHANNEL_FEED_CREDENTIALS_KEY`; reject authenticated or credential-bearing-source operations if the key is unavailable. Persist only ciphertext and safe host/display metadata.
3. **Fetch and delivery**: A once-per-minute due-feed scheduler claims bounded work and enqueues IDs to a dedicated worker queue. The worker parses RSS/Atom/JSON Feed into one normalized item shape, uses source change validators when present, and records every observed identity transactionally. Convert untrusted title/author/summary content into bounded safe message text, render through Zulip Markdown, and limit summaries to 1,000 characters. First save posts only the newest three; later fetches post unseen items, capped at ten plus one omitted-items summary. Use the standard message action path with a stable Zulip integration sender, not the creator's identity; validate the feed's channel association before any internal access-check bypass needed for private-channel delivery. Record status transitions and emit one failure notice after three failures; pause and update that notice after seven days.
4. **Team management and audit**: Add channel feed list/create/preview/edit/pause/resume/delete controls and organization settings for allowed group/feature availability. Authorize mutations as the creator, a destination channel member, or organization administrator, with the same permission checks in backend actions. Log creation, changes, deletion, network designation, and user link reset without secrets or full sensitive URLs.
5. **Outbound links**: Add web-app controls to create private links for supported views and public links only for web-public channels/topics. Store canonical, ID-based view descriptors and a digest of each random private token; never store the presented token. Resolve private links as bearer credentials until reset or account deactivation. Preserve their target through channel/topic renames and moves by updating descriptors in the corresponding actions; keep their intended scope across subscription changes as required by the spec. Resolve message visibility against the link owner's permitted view, and use existing narrow and message-rendering helpers. Return newest 50 messages and cache for at most one minute so edits/deletions meet the five-minute freshness requirement.
6. **OPML general availability**: Add export of non-secret settings and import with secure XML parsing, channel-name matching, and an explicit fallback channel. Never export credentials or URL userinfo/query components. Imported authenticated feeds remain paused or incomplete until credentials are re-entered.
7. **Rollout and documentation**: Gate by operator feature setting and Cloud plan availability; show an actionable unavailable state. Keep OPML behind the general-availability rollout. Document endpoints with Zulip's API documentation and changelog process, update user-facing help content, and include configuration/key-rotation instructions before release.

## Complexity Tracking

No constitution violations or additional projects are proposed. The separate fetch worker and feed-link model are justified by the feature's independent polling lifecycle and bearer-link revocation requirements.

### Post-Design Constitution Recheck

| Gate | Status | Design recheck |
|---|---|---|
| Existing structure and operational patterns | PASS | The final design remains within Zulip's Django models/actions/views/workers and its existing web app. |
| Least-privilege access and compatible interfaces | PASS | Inbound and outbound operations enforce server-side permissions; public links use the existing web-public guard; external protocols are specified separately from Zulip API changes. API design review and double-entry documentation remain required before shipping. |
| Secret handling and SSRF controls | PASS WITH IMPLEMENTATION PREREQUISITES | Credentials and credential-bearing source URLs require dedicated encryption; no tenant flag bypasses Smokescreen. Key provisioning/rotation and redirect ACL behavior are release gates. |
| Scope and complexity | PASS | OPML remains GA-only as assumed by the spec; no separate service or new project is introduced. |
