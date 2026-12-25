# Implementation Plan: Directory Sync

**Feature** 001-directory-sync · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Add an inbound SCIM 2.0 service to Outline 1.16. A workspace connection authenticates each request. User changes can reach directly related workspaces, while group ownership, roles, delegation and diagnostics stay local. Commit lifecycle changes before replying and preserve user content and assigned groups through suspension.

## Technical Context

Use the repository’s TypeScript 7, supported Node engines from package.json, Koa 3, Sequelize 6, PostgreSQL, Bull and Redis. The responsive client uses React 19, MobX, React Router and styled-components. Use Yarn 4 and collocated Vitest tests against real PostgreSQL and Redis for locking, auth and cache behavior. Target cloud and self-hosted web, worker, cron, WebSocket and collaboration services.

Size for 1,000-member atomic writes, 50 requests/second per bearer and 9,000-user imports. Budget under five seconds median and under 60 seconds p99 to suspension. Close established sessions within 60 seconds, reflect provider tests within one second and apply mapping/default edits within one minute.

## Constitution Check

Before research, .specify/memory/constitution.md contained an unratified template with no enforceable principles. The repository gates apply: strict types, authorized routes, bounded inputs, migrations and transactional commands, post-commit side effects, existing UI conventions and focused tests. Design review after Phase 1 passes these gates at planning scope. Implementation verification is specified in [quickstart.md](quickstart.md).

## Project Structure

| Repository area | Planned integration |
|---|---|
| server/services/web.ts, server/routes/scim/ (new), server/middlewares/, server/presenters/ | Mount the SCIM subapp ahead of the SPA and workspace routing. Keep provider parsing, authentication, error format and discovery separate from RPC conventions. |
| server/models/, server/migrations/, server/commands/ | Persist connection, links, membership, delegation and handover. Implement locked multi-model operations and deterministic scope resolution. |
| server/routes/api/, server/routes/auth/, server/policies/ | Operator settings, logs, assignment transfer, managed-field guards and recipient entry point. Use existing cancan-style abilities for both server and client. |
| server/queues/, server/emails/templates/, server/collaboration/, server/services/websockets.ts | Delivery, role reconciliation, retention, integration expiry and cross-node session termination. |
| shared/types/, app/routes/, app/hooks/useSettingsConfig.ts, app/scenes/Settings/, app/stores/ | Shared provider/role types, lazy-loaded settings, Members and Authentication changes, observable operator state. |
| server/env.ts, server/logging/, shared/utils/PlanHelper.ts | Deployment switch, server rollout/entitlement checks, operational and adoption metrics. |

## Implementation sequence and acceptance boundaries

1. **Storage and service boundary (FR-001–005, FR-013, FR-017).** Deploy additive migrations before readers and writers. Register models, provision scoped bearer verification and Redis.ephemeralClient rate limiting, then mount discovery and resource handlers. Validate provider dialects at ingress. On a list miss read scope, revision vector, rows and total from one database snapshot. Include every visible team’s revision and current scope in the key, and advance revisions in *all* mutation paths affecting the results, including manual changes to unmanaged records. Fetch by ID directly. Paginate roots before joining memberships.
2. **Profiles, groups and roles (FR-005–009).** Apply multi-account changes using the [transaction rules](data-model.md). Reuse model hooks, permission cache invalidation and events. Resolve explicit role first, then highest mapped membership (admin > member > viewer > guest), then connection default Member. Apply role and membership changes in resource transactions. For mapping/default edits, reconcile in bounded indexed batches keyed by current generation; retry pending batches, serialize with incoming writes, measure oldest pending age. Reject configuration changes that would remove the last active admin before accepting them.
3. **Joiners and leavers (FR-010–013).** Issue version-bound welcome access for create/reactivate and replacement sign-in access on email change. Reuse normal verified SSO linking. Emit users.suspend with SCIM provenance; invalidate web sessions and fan out disconnects to Socket.IO and Hocuspocus on every node after commit. Revalidate active socket identities at least every 60 seconds to bound missed notifications. Preserve normal checks on new sessions. Inventory existing integrations in the suspension transaction. Apply narrow credential-specific exceptions in API-key/OAuth access, refresh and suspension/demotion cleanup. Run daily per-team admin reminders and idempotent expiry cleanup; request-time expiry is authoritative.
4. **Delegation and diagnostics (FR-014–018).** Implement the [management contract](contracts/management.md). Capture each exchange once around the entire router, including parser, auth and limiter errors. Record operational metadata even when no team is attributable. Capture bounded input while reading, redact before asynchronous dispatch, preserve unexpected non-secret JSON shapes and mask credential-bearing headers, URL parameters and PATCH path/value operations. After the response, persist sanitized exchanges idempotently by request UUID. Make delivery failures observable. Delete records older than 30 days and exclude expired rows at read time. Emit counters by provider/status, request and suspension latency histograms, cache hits/misses and reconciliation lag without identity or token labels. Attribute resource audit events to Directory sync with connection/source and operator changes to the human actor.
5. **Release (FR-019, SC-001–006).** Centralize directorySync eligibility for routes, token use, workers and settings. Self-hosted 1.16 defaults on unless SCIM_ENABLED=false. For cloud, configure the verified workspace IDs of Halvorsen, Arcadia and Pinecrest on 15 March 2027, freeze 7 May, then enable Business and Enterprise at GA on 1 June subject to provider and load acceptance. Do not infer eligibility from a workspace display name. An emergency deployment switch suppresses provisioning and UI; an explicit workspace disable performs the state transition in the data model. Retain enforcement of previous suspensions and expiry even when provisioning stops. Track connected share among eligible cloud teams over 100 members against 30% at GA+90 days; compare offboarding-tagged support ticket counts quarter over quarter against a 60% reduction.

## Design artifacts

[Research and assumptions](research.md) · [Data model](data-model.md) · [Provider contract](contracts/scim.md) · [Operator and recipient contract](contracts/management.md) · [Validation guide](quickstart.md)
