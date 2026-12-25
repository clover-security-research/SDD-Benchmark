# Implementation Plan: Channel Feeds

**Feature** `001-channel-feeds` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Deliver external feed entries into Zulip topics through a realm-owned Feed Bot and expose accessible message views to ordinary Atom and JSON readers. Use Django actions for ownership, permissions and delivery, PostgreSQL for durable feed state, dedicated background workers for polling, and the existing web narrow and message-fetch machinery for readers. Ship both directions together at beta. Add administrator OPML transfer at GA.

## Technical Context

| Area | Design |
| --- | --- |
| Platform and dependencies | Existing Linux Zulip server, Python ≥3.10 and Django 5.2, PostgreSQL, RabbitMQ, Zulip's configured cache, requests/OutgoingSession, defusedxml, cryptography and existing Markdown conversion. Use TypeScript, Handlebars, CSS and translated strings in the responsive web app. |
| Inbound limits | 5/15/30/60-minute schedule, conditional GET, at most five redirects, 10 seconds total per fetch and 2 MB of decoded response across the bounded read. Preview/save use the same parser and formatter. |
| Reader targets | Newest 50 visible messages. Up to five minutes of representation reuse with authorization before every 200/304. Target greater than 90% reuse by GA + 90 days. |
| Scale gate | Benchmark 300 readers refreshing every minute and 300 sources due per 15 minutes. Topic-open p95 may increase at most 5% relative to matched baseline traffic. |
| Tests | Django action, view, migration, worker and OpenAPI tests, Node, Puppeteer, accessibility and responsive visual checks; fixture-based HTTP integration and two-reader isolation scenarios. |

## Constitution Check

**Before research:** The repository constitution is an unratified placeholder. It supplies no adopted gates. Apply the supplied Zulip contribution rules for readable atomic changes, coverage, migration safety, API versioning and user documentation.

**After design:** The design fits the existing application and queue infrastructure. The [validation guide](quickstart.md) specifies tests for delivery races, permission changes, migration, reader isolation and UI behavior. Require security review of scoped egress, secret handling and bearer URLs, and migration review before implementation rollout. No constitution exception is required.

## Project Structure

| Repository location | Implementation responsibility |
| --- | --- |
| `zerver/models/`, `zerver/migrations/` | Feed state, group setting, reader generations and topic bindings. Add tables first, initialize existing realms and bot identities idempotently, then enable producers. |
| `zerver/lib/`, `zerver/actions/` | Shared capability, access and projection functions, network and parsing code, rendering, normal message actions and transactional feed mutations. Couple topic binding moves to message edits. |
| `zerver/management/commands/`, `zerver/worker/`, `puppet/zulip/` | Due-feed dispatch, bounded worker concurrency, supervisor and scoped proxy configuration. Provision the installation key with `scripts/setup/generate_secrets.py`. Document backup/rotation and fail closed on missing keys for secret-bearing additions. |
| `zerver/views/`, `zproject/urls.py`, `zerver/openapi/zulip.yaml`, `api_docs/` | Management API, register/event schemas, reader routes and API examples. Use tools/create-api-changelog and matching ZF placeholders for each independently released API change. |
| `web/src/`, `web/templates/`, `web/styles/` | Integrate stream popover, stream settings, organization and personal settings and message view header. Reuse modal, copy-link, group-picker and channel-picker components. |
| `starlight_help/src/content/docs/`, `zerver/lib/integrations.py`, `docs/` | Document both feed directions, reader reset, eligibility, write-only replacements and GA transfer. Add the legacy replacement action on the RSS integration help surface. |
| `zerver/tests/`, `web/tests/`, `analytics/` | Regression scenarios, statistics and trial measurements. Publish only bounded metric labels without URLs or narrow contents. |

Planning artifacts live alongside the [specification](spec.md): [research decisions](research.md), [persistent state](data-model.md), [interface contracts](contracts/channel-feeds.md) and [validation guide](quickstart.md).

## Delivery design

1. **Configuration and rollout (FR-001, FR-009–012, FR-020–021).** Use the group-permission precedent of Realm.can_add_custom_emoji_group. Enforce the instance switch and realm capability on all action, worker and reader paths. Disabling stops new fetches, message commits, reader responses and UI entry points while retaining stored state for re-enable. Deploy schema, keys, proxy policies and bot backfill before enabling traffic. Support key rotation via a key identifier, decrypt/re-encrypt in batches, and retire the old key after verifying coverage.
2. **Ingestion and health (FR-002–008).** Stop automatic redirects; parse each Location, recheck scheme, service and origin before connecting and persist an approved 301/308 target only after success. Refuse credentialed redirects outside their approved origin. Enforce elapsed deadline and streaming byte limit even with compression and chunked bodies. Do not persist response bodies. Sort valid entries by dates where recency is established and use source order for ties or unreliable dates. Render bold linked title (plain bold fallback if an ID-only entry lacks a safe link), italic author and UTC time line, and at most 1,000 characters of converted summary. Use feed name and fetch time for missing display metadata. A private or indeterminate error body gets a fixed explanation in place of the 2,000/500-character preview/notice excerpts. Transaction and recovery boundaries are in the data model.
3. **Reader identity and visibility (FR-013–017).** Use the shared URL codec, strict route adapter and existing narrow query/serialization under the authenticated principal or spectator. Preserve the exact original path for signature validation before resolving aliases. Include realm, format, canonical feed metadata and a digest of every representation input in the render-cache key (including visible sender data, avatar URLs and resolved permalinks). Exclude bearer links from shared payloads. Share renderings only where byte-equivalent. Keep caches internal. A reset or deactivation takes effect on the next read even with a fresh ETag.
4. **Management and transfer (FR-010, FR-018–021).** Share permission-checked actions between web and API. Emit targeted events and audits with safe projections. GA adds OPML serialization and import using the same validators and activation path. Release the integration-page replacement entry alongside native ingestion.
5. **Acceptance.** January 26, 2027 partner check-in covers Halden, Northwind, Copperleaf and Ostara. March 29 Cloud and Server 12.0-beta1 target includes both ingestion and readers. June 7 GA adds transfer. At GA + 90 days measure active-feed adoption among eligible Cloud organizations (≥25%), reuse (>90%), and RSS ticket daily rate (≤30% of 212/365). Review benchmark and partner results before rollout.

## Complexity Tracking

No gate violations. The persistent topic binding and per-feed seen history address identity across moves and idempotence across retries respectively.
