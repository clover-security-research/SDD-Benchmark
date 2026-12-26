# Implementation Plan: API Tokens & Connected Apps

**Feature** `001-api-tokens-apps` · **Checkout** detached HEAD · **Date** 2026-12-26 · [Feature specification](spec.md)

## Summary

Issue scoped credentials to existing Zulip users and bots. Preserve the account as the actor while carrying the credential's additional restrictions through authentication, resource selection and Tornado delivery. Use the same grant for personal tokens and browser-approved connections. Keep legacy key regeneration and mobile sign-in independent.

## Technical Context

| Area | Implementation baseline |
| --- | --- |
| Server and platform | Existing Linux Zulip deployment, Python ≥3.10, Django 5.2 and Tornado 6.5 as pinned in uv.lock. |
| Web and API | TypeScript, Handlebars, existing settings and profile UI, translated strings, Django REST dispatch and Zulip OpenAPI. |
| Storage and jobs | PostgreSQL for credentials, proposals, delivery state and analytics. RabbitMQ and supervised workers for notifications and delivery. Use existing PyNaCl for encrypted retry material. |
| Operational bounds | 50 active credentials per person, 10 per bot. Indexed secret lookup and due scans, set-based predicates before pagination, minute-resolution last-use updates, hourly use sampling. Check due work at least every ten minutes. |
| Verification | Django ZulipTestCase and independent PostgreSQL transactions, Tornado queue tests, node tests, Puppeteer, OpenAPI tests and localized help checks. See [quickstart](quickstart.md). |

## Constitution Check

**Before research — pass.** The constitution in `.specify/memory/constitution.md` has no ratified principles. Apply AGENTS.md requirements for maintainability, reviewable migrations, compatibility, tests and documentation. The feature requires review of authentication, migrations and multiple subsystems before deployment.

**After design — pass for planning.** The design keeps existing account checks and route dispatch, uses additive schema changes with no legacy-key backfill, and specifies API, browser and concurrency checks. Review schema/index costs, operation coverage, outbound recipient policy and sampled-write load on representative data before enabling the feature in production.

## Project Structure

| Repository area | Planned responsibility |
| --- | --- |
| `zerver/models/`, `zerver/migrations/`, `zerver/actions/` | Token/proposal lifecycle, account revocation, realm group policy and transactional outbox. |
| `zproject/urls.py`, `zerver/decorator.py`, `zerver/lib/`, `zerver/views/`, `zerver/webhooks/` | Credential and route metadata, REST contracts, resource checks and webhook authentication. |
| `zerver/tornado/` | Scoped registration, durable queue identity, long-poll filtering and invalidation. |
| `zerver/management/commands/`, `zerver/worker/`, `puppet/zulip/`, `analytics/` | Scheduling, delivery, retention, receipts, notifications and metrics. |
| `web/src/`, `web/templates/`, `templates/`, `web/tests/`, `zerver/tests/` | Settings, browser consent, emails and regression coverage. |
| `zerver/openapi/zulip.yaml`, `api_docs/`, `starlight_help/src/content/docs/` | Operation grants, key and zuliprc guidance, connected-app help and double-entry changelog. |

Feature design documents are [research](research.md), [data model](data-model.md), [API contract](contracts/api.md) and [validation guide](quickstart.md).

## Implementation sequence and review boundaries

1. **Credential foundation (FR-001–006, FR-015).** Add schema and indexes, separate token verifier lookup and session-only management. Issue `zt_` plus 40 uniformly sampled base62 characters using Python secrets. Carry token identity in RequestNotes. Preserve existing Basic email/realm, webhook bot type and account checks, including uploads and tusd. Keep legacy format rules wherever the operation specifically issues or regenerates the Full access key. Couple each publicly supported method/operation to a declared grant or explicit intrinsic token operation. Deny unclassified handlers. Audit webhook aliases and multiplexed methods individually.
2. **Resource enforcement (FR-003–005).** Apply allowed recipients before fetch, search, narrow matching, counts and pagination. Reuse account access checks on direct lookup and writes. Validate final send target, reaction, edit, delete, and both ends of a move. Limit channel listings, subscribers and topics to accessible grant channels. Deny restricted channel creation because the new channel falls outside the grant. Gate downloads on uploads:read and attachment association with a currently visible permitted message, including previews and storage redirects. Preserve existing upload ownership checks for unrestricted grants. Keep uploads subject to messages:send and validate their eventual message destination.
3. **Live delivery (FR-004–006).** Bind every registered queue and subsequent fetch/delete to credential identity, including serialized queues after restart. Intersect requested events/narrows and initial state with authorized scope and resources. Filter historical backlog and held polls immediately before delivery against current grant, membership, expiry and revocation. Invalidate/wake queues on changes. For moves, bulk IDs, edits and deletes, retain enough routing metadata to project only authorized records. Suppress ambiguous payloads. Keep ordinary callback shapes for bindings.
4. **Consent and settings (FR-001–002, FR-007–011, FR-014–015).** Implement versioned review and one-time claim per the contract. Notify each eligible approver on referral and requester on decision using Notification Bot after commit. Register personal and organization panels in settings_sections.ts and settings_panel_menu.ts. Reuse owned-bot selectors, copy/download zuliprc and profile modal patterns. Show 7/30/90/365-day presets and custom local dates within policy. Consent shows acting identity, plain-language grants, channel limits, exact expiry and recipient. Display Needs approval per excess grant. Preserve sign-in return path, and render latest proposal on either surface. Both participants can manage the same connection. Organization and profile inventories include activity, revocation and deactivation impact.
5. **Automation and accountability (FR-012–018).** Supervise a periodic scanner for due jobs. Enqueue IDs after durable commit, lease and recover abandoned deliveries, and compare generation, expiry, recipient consent and revocation before each attempt. Deliver only to validated endpoints using realm-bound egress controls including DNS resolution at the actual connection. Keep production and sample paths identical, escape and bound sample feedback. Send individual creation/approval receipts with placeholder zuliprc and distinct seven-/one-day reminders. Keep the digest schedule unchanged. Record lifecycle activity and source-aware hourly samples separately from the ordinary organization's audit entries. Increment aggregate creation counts by realm, successful scoped/full authentications by kind, approvals and elapsed time from proposal creation, and completed/failed scheduled rotations. Report approval rate per proposal cohort, mean approval latency for approved proposals and success per completed rotation generation. Exclude test sends and retries from outcome denominators.
6. **Release and compatibility.** Add per-operation changes and a generated unmerged changelog entry sharing the same feature-level marker. Document default-enabled server switch, policy, destination configuration, recovery and retention. Disablement rejects token auth, proposals, issuance and deliveries including open polls; keep inventory and revocation available. Stage migration before dependent workers and web code. Validate plans/query counts, queue restore and legacy client suites. Treat Python 0.10 and JavaScript 0.6 auto-channel selection as external binding release gates. Schedule the four-partner comprehension review Jan 19, 2027, dogfood and bindings Feb 8, Cloud/Server beta Mar 15 and GA May 24 per spec. Use the actual checkout's release tooling for API version labels.
